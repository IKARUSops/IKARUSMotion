#!/usr/bin/env python3
"""Generate exact 16.0s 120-BPM soundtrack for Story-Driven Ad (zero synthetic pop/chime SFX)."""
from __future__ import annotations

import argparse
import pathlib
import subprocess
import sys
import wave

import numpy as np
from scipy import signal

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
SR = 48000
DUR = 16.0
N = round(DUR * SR)
CUT_TIMES = [4.0, 8.0, 12.0]
CHORD_TIME = 12.0


def _filtered_swoosh(rng: np.random.Generator, dur_s: float = 0.30) -> np.ndarray:
    m = round(dur_s * SR)
    noise = rng.standard_normal(m)
    sos = signal.butter(4, [280.0, 2900.0], btype="bandpass", fs=SR, output="sos")
    w = signal.sosfilt(sos, noise)
    t = np.linspace(0.0, 1.0, m, endpoint=False)
    env = np.sin(np.pi * t) ** 1.8
    peak = float(np.max(np.abs(w))) or 1.0
    return (w / peak) * env * 0.21


def _low_sub_hit(dur_s: float = 0.36, f0: float = 92.0, f1: float = 41.0) -> np.ndarray:
    m = round(dur_s * SR)
    t = np.arange(m) / SR
    freqs = f0 * ((f1 / f0) ** (t / dur_s))
    phase = 2.0 * np.pi * np.cumsum(freqs) / SR
    env = np.exp(-t * 9.0)
    return np.sin(phase) * env * 0.29


def build_soundtrack(out_wav: pathlib.Path, vo_path: str | None = None, seed: int = 19) -> None:
    rng = np.random.default_rng(seed)
    t = np.arange(N) / SR
    left = np.zeros(N, dtype=np.float64)
    right = np.zeros(N, dtype=np.float64)

    # 120 BPM editorial bass pulse aligned exactly to 4.0s cuts
    beat = 0.5
    freqs_prog = [55.0, 49.0, 65.41, 43.65]  # A1, G1, C2, F1
    n_beats = int(DUR / beat)
    for bi in range(n_beats):
        start = int(bi * beat * SR)
        seg_n = min(round(0.38 * SR), N - start)
        if seg_n <= 0:
            break
        lt = np.arange(seg_n) / SR
        f = freqs_prog[(bi // 8) % len(freqs_prog)]
        tone = 0.68 * np.sin(2.0 * np.pi * f * lt) + 0.24 * np.sin(4.0 * np.pi * f * lt)
        env = np.minimum(1.0, lt / 0.015) * np.exp(-lt * 6.8)
        gain = 0.21 if bi % 2 == 0 else 0.14
        pulse = tone * env * gain
        left[start : start + seg_n] += pulse
        right[start : start + seg_n] += pulse

    # Soft high-passed shaker bed for continuous energy (zero silence gaps)
    step = 0.25
    n_steps = int(DUR / step)
    sos_hat = signal.butter(4, [4800.0, 11200.0], btype="bandpass", fs=SR, output="sos")
    for si in range(n_steps):
        start = int(si * step * SR)
        seg_n = min(round(0.06 * SR), N - start)
        if seg_n <= 0:
            break
        noise = rng.standard_normal(seg_n)
        hat = signal.sosfilt(sos_hat, noise)
        env = np.exp(-np.arange(seg_n) / SR * 68.0)
        gain = 0.04 if si % 2 == 1 else 0.022
        val = (hat / (float(np.max(np.abs(hat))) or 1.0)) * env * gain
        pan = 0.60 if si % 2 == 0 else 0.40
        left[start : start + seg_n] += val * pan
        right[start : start + seg_n] += val * (1.0 - pan)

    # Warm A minor add9 pad bed
    pad = (
        0.046 * np.sin(2.0 * np.pi * 110.0 * t)
        + 0.032 * np.sin(2.0 * np.pi * 164.81 * t)
        + 0.024 * np.sin(2.0 * np.pi * 220.0 * t)
        + 0.018 * np.sin(2.0 * np.pi * 261.63 * t)
    )
    fade_in = np.minimum(1.0, t / 0.5)
    fade_out = np.minimum(1.0, np.maximum(0.0, (DUR - t) / 1.1))
    pad *= fade_in * fade_out
    left += pad * 0.96
    right += pad * 1.04

    # Filtered swooshes + low sub hits on section cuts
    sub = _low_sub_hit()
    for ct in CUT_TIMES:
        sw = _filtered_swoosh(rng)
        s_idx = max(0, int((ct - 0.15) * SR))
        s_end = min(N, s_idx + len(sw))
        left[s_idx:s_end] += sw[: s_end - s_idx] * 0.92
        right[s_idx:s_end] += sw[: s_end - s_idx] * 1.0

        h_idx = max(0, int(ct * SR))
        h_end = min(N, h_idx + len(sub))
        left[h_idx:h_end] += sub[: h_end - h_idx]
        right[h_idx:h_end] += sub[: h_end - h_idx]

    # Single warm resolving chord on CTA lockup (12.0s)
    c_start = int(CHORD_TIME * SR)
    c_len = N - c_start
    ct_arr = np.arange(c_len) / SR
    chord = (
        0.10 * np.sin(2.0 * np.pi * 110.0 * ct_arr)
        + 0.072 * np.sin(2.0 * np.pi * 164.81 * ct_arr)
        + 0.056 * np.sin(2.0 * np.pi * 220.0 * ct_arr)
        + 0.044 * np.sin(2.0 * np.pi * 277.18 * ct_arr)
    )
    c_env = np.minimum(1.0, ct_arr / 0.08) * np.exp(-ct_arr * 0.54)
    left[c_start:] += chord * c_env
    right[c_start:] += chord * c_env

    music_mix = np.stack([left, right], axis=0)

    # Optional voiceover ducking via shared studio mixer
    if vo_path:
        if str(REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(REPO_ROOT))
        from voiceover.mixer import mix_voiceover

        cfg = {"voiceover": vo_path, "vo_polish": True, "duck_db": -8.5}
        music_mix = mix_voiceover(music_mix, cfg, out_wav, sr=SR)

    stereo = music_mix.T
    stereo = np.tanh(stereo * 1.15)
    peak = float(np.max(np.abs(stereo))) or 1.0
    stereo = stereo / peak * (10.0 ** (-2.0 / 20.0))

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw_wav = out_wav.with_suffix(".pre.wav")
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(raw_wav),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=9",
            "-ar", str(SR), "-ac", "2",
            "-t", f"{DUR:.6f}",
            str(out_wav),
        ],
        check=True,
    )
    raw_wav.unlink(missing_ok=True)
    print(f"audio: {out_wav} ({N} samples, {DUR:.2f}s target)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build 16.0s Story-Driven Ad soundtrack.")
    parser.add_argument(
        "out_wav",
        nargs="?",
        default=str(pathlib.Path(__file__).parent / "assets" / "soundtrack.wav"),
        help="Destination WAV path",
    )
    parser.add_argument("--vo", default=None, help="Optional voiceover file to mix with sidechain ducking")
    args = parser.parse_args()
    build_soundtrack(pathlib.Path(args.out_wav), vo_path=args.vo)


if __name__ == "__main__":
    main()
