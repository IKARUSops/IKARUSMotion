#!/usr/bin/env python3
"""Generate exact 25.0s beat-locked soundtrack for Variety Showreel (zero synthetic pop/chime SFX)."""
from __future__ import annotations

import math
import pathlib
import subprocess
import sys
import wave

import numpy as np
from scipy import signal

SR = 48000
DUR = 25.0
N = round(DUR * SR)
CUT_TIMES = [2.8, 5.6, 8.4, 11.2, 14.0, 16.8, 20.4]
CHORD_TIME = 20.4


def _filtered_swoosh(rng: np.random.Generator, dur_s: float = 0.28) -> np.ndarray:
    m = round(dur_s * SR)
    noise = rng.standard_normal(m)
    sos = signal.butter(4, [320.0, 3200.0], btype="bandpass", fs=SR, output="sos")
    w = signal.sosfilt(sos, noise)
    t = np.linspace(0.0, 1.0, m, endpoint=False)
    env = np.sin(np.pi * t) ** 1.8
    peak = float(np.max(np.abs(w))) or 1.0
    return (w / peak) * env * 0.22


def _low_sub_hit(dur_s: float = 0.34, f0: float = 96.0, f1: float = 42.0) -> np.ndarray:
    m = round(dur_s * SR)
    t = np.arange(m) / SR
    freqs = f0 * ((f1 / f0) ** (t / dur_s))
    phase = 2.0 * np.pi * np.cumsum(freqs) / SR
    env = np.exp(-t * 9.5)
    return np.sin(phase) * env * 0.30


def build_soundtrack(out_wav: pathlib.Path, seed: int = 42) -> None:
    rng = np.random.default_rng(seed)
    t = np.arange(N) / SR
    left = np.zeros(N, dtype=np.float64)
    right = np.zeros(N, dtype=np.float64)

    # Warm pulsing bass groove locked to 2.8s phrase (approx 107.1 BPM -> 0.56s quarter, 0.7s eighth-bar)
    beat = 0.7
    freqs_prog = [55.0, 55.0, 65.41, 49.0]  # A1, A1, C2, G1
    n_beats = int(DUR / beat)
    for bi in range(n_beats):
        start = int(bi * beat * SR)
        seg_n = min(round(0.42 * SR), N - start)
        if seg_n <= 0:
            break
        lt = np.arange(seg_n) / SR
        f = freqs_prog[(bi // 4) % len(freqs_prog)]
        # Tight warm saw-filtered bass pulse (no ping/chime)
        tone = 0.65 * np.sin(2.0 * np.pi * f * lt) + 0.25 * np.sin(4.0 * np.pi * f * lt)
        env = np.minimum(1.0, lt / 0.014) * np.exp(-lt * 6.5)
        pulse = tone * env * 0.20
        left[start : start + seg_n] += pulse
        right[start : start + seg_n] += pulse

    # Subtle rhythmic shaker bed for continuous energy (zero silence!)
    step = 0.35
    n_steps = int(DUR / step)
    sos_hat = signal.butter(4, [4500.0, 11000.0], btype="bandpass", fs=SR, output="sos")
    for si in range(n_steps):
        start = int(si * step * SR)
        seg_n = min(round(0.065 * SR), N - start)
        if seg_n <= 0:
            break
        noise = rng.standard_normal(seg_n)
        hat = signal.sosfilt(sos_hat, noise)
        env = np.exp(-np.arange(seg_n) / SR * 65.0)
        gain = 0.045 if si % 2 == 1 else 0.025
        val = (hat / (float(np.max(np.abs(hat))) or 1.0)) * env * gain
        pan = 0.62 if si % 2 == 0 else 0.38
        left[start : start + seg_n] += val * pan
        right[start : start + seg_n] += val * (1.0 - pan)

    # Filtered pad bed (A minor add9) for fullness
    pad = (
        0.045 * np.sin(2.0 * np.pi * 110.0 * t)
        + 0.032 * np.sin(2.0 * np.pi * 164.81 * t)
        + 0.026 * np.sin(2.0 * np.pi * 220.0 * t)
        + 0.018 * np.sin(2.0 * np.pi * 261.63 * t)
    )
    fade_in = np.minimum(1.0, t / 0.6)
    fade_out = np.minimum(1.0, np.maximum(0.0, (DUR - t) / 1.2))
    pad *= fade_in * fade_out
    left += pad * 0.96
    right += pad * 1.04

    # Filtered swoosh + low sub hit on each cut (NO tao-tao pop/chime!)
    sub = _low_sub_hit()
    for ct in CUT_TIMES:
        sw = _filtered_swoosh(rng)
        s_idx = max(0, int((ct - 0.14) * SR))
        s_end = min(N, s_idx + len(sw))
        left[s_idx:s_end] += sw[: s_end - s_idx] * 0.9
        right[s_idx:s_end] += sw[: s_end - s_idx] * 1.0

        h_idx = max(0, int(ct * SR))
        h_end = min(N, h_idx + len(sub))
        left[h_idx:h_end] += sub[: h_end - h_idx]
        right[h_idx:h_end] += sub[: h_end - h_idx]

    # Single warm resolving chord on finale (20.4s)
    c_start = int(CHORD_TIME * SR)
    c_len = N - c_start
    ct_arr = np.arange(c_len) / SR
    chord = (
        0.10 * np.sin(2.0 * np.pi * 110.0 * ct_arr)
        + 0.07 * np.sin(2.0 * np.pi * 164.81 * ct_arr)
        + 0.055 * np.sin(2.0 * np.pi * 220.0 * ct_arr)
        + 0.045 * np.sin(2.0 * np.pi * 277.18 * ct_arr)
    )
    c_env = np.minimum(1.0, ct_arr / 0.08) * np.exp(-ct_arr * 0.52)
    left[c_start:] += chord * c_env
    right[c_start:] += chord * c_env

    stereo = np.stack([left, right], axis=1)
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

    # Master to -14 LUFS / -1.5 dBTP with exact N_SAMPLES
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


if __name__ == "__main__":
    dest = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).parent / "assets" / "soundtrack.wav"
    build_soundtrack(dest)
