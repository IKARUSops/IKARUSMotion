#!/usr/bin/env python3
"""Shared voiceover loader, broadcast vocal polish, and sidechain music ducking."""
import pathlib
import subprocess
import sys

import numpy as np
from scipy.signal import butter, lfilter, sosfilt

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


def _resolve_audio_path(raw_path: str, cfg_path: pathlib.Path) -> pathlib.Path:
    """Resolve a voiceover audio path relative to config directory, then repo root."""
    p = pathlib.Path(raw_path).expanduser()
    if p.is_absolute():
        if p.exists():
            return p
        raise FileNotFoundError(f"Voiceover file not found: {p}")

    tried = [
        (cfg_path.resolve().parent / p).resolve(),
        (REPO_ROOT / p).resolve(),
    ]
    for candidate in tried:
        if candidate.exists():
            return candidate
    tried_str = ", ".join(str(t) for t in tried)
    raise FileNotFoundError(f"Voiceover file '{raw_path}' not found (tried: {tried_str})")


def load_audio_mono(path: pathlib.Path, sr: int = 44100) -> np.ndarray:
    """Decode any audio file (.wav, .mp3, .m4a, .flac, .ogg) to mono float64 via FFmpeg."""
    cmd = [
        "ffmpeg",
        "-v", "error",
        "-i", str(path),
        "-ac", "1",
        "-ar", str(sr),
        "-f", "f32le",
        "pipe:1",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=False)
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"FFmpeg failed decoding '{path}': {err}")
    if not proc.stdout:
        raise RuntimeError(f"FFmpeg decoded empty audio stream from '{path}'")
    return np.frombuffer(proc.stdout, dtype=np.float32).astype(np.float64)


def trim_edges(
    sig: np.ndarray,
    sr: int,
    thresh_db: float = -42.0,
    pre_pad: float = 0.025,
    post_pad: float = 0.06,
) -> np.ndarray:
    """Strip leading and trailing dead air while keeping short natural breath pads."""
    if sig.size == 0:
        return sig
    peak = float(np.max(np.abs(sig)))
    if peak <= 1e-7:
        return sig
    thresh = peak * (10.0 ** (thresh_db / 20.0))
    idx = np.flatnonzero(np.abs(sig) >= thresh)
    if idx.size == 0:
        return sig
    start = max(0, int(idx[0]) - int(round(pre_pad * sr)))
    end = min(len(sig), int(idx[-1]) + 1 + int(round(post_pad * sr)))
    out = sig[start:end].copy()
    fi = min(int(round(0.008 * sr)), len(out) // 4)
    fo = min(int(round(0.015 * sr)), len(out) // 4)
    if fi > 1:
        out[:fi] *= np.linspace(0.0, 1.0, fi)
    if fo > 1:
        out[-fo:] *= np.linspace(1.0, 0.0, fo)
    return out


def _peaking_eq(sig: np.ndarray, sr: int, freq: float, gain_db: float, q: float) -> np.ndarray:
    """RBJ Audio EQ Cookbook peaking biquad filter."""
    w0 = 2.0 * np.pi * freq / sr
    alpha = np.sin(w0) / (2.0 * q)
    amp = 10.0 ** (gain_db / 40.0)
    cos_w0 = np.cos(w0)

    b0 = 1.0 + alpha * amp
    b1 = -2.0 * cos_w0
    b2 = 1.0 - alpha * amp
    a0 = 1.0 + alpha / amp
    a1 = -2.0 * cos_w0
    a2 = 1.0 - alpha / amp

    b = np.array([b0 / a0, b1 / a0, b2 / a0], dtype=np.float64)
    a = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)
    return lfilter(b, a, sig)


def _frame_rms(sig: np.ndarray, hop: int, n_frames: int) -> np.ndarray:
    """Compute RMS energy per fixed-size hop frame."""
    padded_len = n_frames * hop
    if len(sig) < padded_len:
        padded = np.pad(sig, (0, padded_len - len(sig)))
    else:
        padded = sig[:padded_len]
    frames = padded.reshape(n_frames, hop)
    return np.sqrt(np.mean(frames * frames, axis=1) + 1e-12)


def _smooth_envelope(curve: np.ndarray, hop_s: float, attack_s: float, release_s: float) -> np.ndarray:
    """One-pole attack/release envelope follower over frame-rate gain or energy curves."""
    atk = float(np.exp(-hop_s / max(1e-4, attack_s)))
    rel = float(np.exp(-hop_s / max(1e-4, release_s)))
    out = np.empty_like(curve)
    cur = float(curve[0]) if len(curve) else 1.0
    for i, target in enumerate(curve):
        t = float(target)
        coef = atk if t < cur else rel
        cur = coef * cur + (1.0 - coef) * t
        out[i] = cur
    return out


def polish_voice(sig: np.ndarray, sr: int = 44100) -> np.ndarray:
    """Apply broadcast vocal EQ (85 Hz HPF, -1.8 dB 260 Hz, +2.2 dB 3 kHz) and gentle RMS compression."""
    if sig.size == 0:
        return sig
    sos_hp = butter(2, 85.0 / (0.5 * sr), btype="high", output="sos")
    x = sosfilt(sos_hp, sig)
    x = _peaking_eq(x, sr, freq=260.0, gain_db=-1.8, q=1.2)
    x = _peaking_eq(x, sr, freq=3000.0, gain_db=2.2, q=1.1)

    hop_s = 0.005
    hop = max(1, int(round(hop_s * sr)))
    n_frames = int(np.ceil(len(x) / hop))
    rms = _frame_rms(x, hop, n_frames)
    rms_db = 20.0 * np.log10(np.maximum(rms, 1e-8))

    thresh_db = -16.0
    ratio = 2.8
    over_db = np.maximum(0.0, rms_db - thresh_db)
    gain_db = -over_db * (1.0 - 1.0 / ratio)
    target_gain = 10.0 ** (gain_db / 20.0)
    smooth_gain = _smooth_envelope(target_gain, hop_s, attack_s=0.012, release_s=0.14)

    centers = (np.arange(n_frames) + 0.5) * hop
    sample_gain = np.interp(np.arange(len(x)), centers, smooth_gain)
    return x * sample_gain


def _normalize_active_rms(vo: np.ndarray, sr: int, target_rms: float = 0.21) -> np.ndarray:
    """Normalize mono speech track using active frames (> -34 dB of peak) with soft peak protection."""
    peak = float(np.max(np.abs(vo)))
    if peak <= 1e-7:
        return vo
    hop = max(1, int(round(0.005 * sr)))
    n_frames = int(np.ceil(len(vo) / hop))
    rms = _frame_rms(vo, hop, n_frames)
    gate = float(np.max(rms)) * (10.0 ** (-34.0 / 20.0))
    active = rms[rms >= gate]
    active_rms = float(np.sqrt(np.mean(active * active))) if active.size else float(np.sqrt(np.mean(vo * vo)))
    if active_rms <= 1e-7:
        return vo

    out = vo * (target_rms / active_rms)
    out_peak = float(np.max(np.abs(out)))
    if out_peak > 0.92:
        out = np.tanh(out / 0.92) * 0.92
    return out


def compute_duck_curve(
    vo_mono: np.ndarray,
    sr: int = 44100,
    duck_db: float = -8.5,
    thresh_db: float = -34.0,
    lookahead_s: float = 0.035,
    attack_s: float = 0.035,
    hold_s: float = 0.09,
    release_s: float = 0.26,
) -> np.ndarray:
    """Compute smooth sample-rate sidechain ducking envelope from a mono voiceover track."""
    n_samples = len(vo_mono)
    if n_samples == 0:
        return np.ones(0, dtype=np.float64)
    peak = float(np.max(np.abs(vo_mono)))
    if peak <= 1e-7:
        return np.ones(n_samples, dtype=np.float64)

    hop_s = 0.005
    hop = max(1, int(round(hop_s * sr)))
    n_frames = int(np.ceil(n_samples / hop))
    rms = _frame_rms(vo_mono, hop, n_frames)
    thresh = float(np.max(rms)) * (10.0 ** (thresh_db / 20.0))
    active = rms >= thresh

    # Apply lookahead (duck slightly before first syllable) and hold (avoid pumping between words)
    look_f = int(round(lookahead_s / hop_s))
    hold_f = int(round(hold_s / hop_s))
    padded = np.zeros(n_frames, dtype=bool)
    active_idx = np.flatnonzero(active)
    for i in active_idx:
        s = max(0, int(i) - look_f)
        e = min(n_frames, int(i) + hold_f + 1)
        padded[s:e] = True

    duck_gain = 10.0 ** (duck_db / 20.0)
    target = np.where(padded, duck_gain, 1.0)
    smooth = _smooth_envelope(target, hop_s, attack_s=attack_s, release_s=release_s)
    centers = (np.arange(n_frames) + 0.5) * hop
    return np.clip(np.interp(np.arange(n_samples), centers, smooth), duck_gain, 1.0)


def _place_cue(
    track: np.ndarray,
    sig: np.ndarray,
    sr: int,
    at_s: float,
    gain: float,
    label: str,
    max_dur: float | None = None,
) -> None:
    """Place a cue onto the mono voiceover timeline, warning on max_dur or timeline overrun."""
    dur_s = len(sig) / sr
    if max_dur is not None and dur_s > max_dur + 0.02:
        print(
            f"warning: cue '{label}' is {dur_s:.2f}s (exceeds max_dur {max_dur:.2f}s by {dur_s - max_dur:.2f}s)",
            file=sys.stderr,
        )
    start = max(0, int(round(at_s * sr)))
    if start >= len(track):
        print(f"warning: cue '{label}' starts at {at_s:.2f}s past track end", file=sys.stderr)
        return
    avail = len(track) - start
    if len(sig) > avail:
        print(
            f"warning: cue '{label}' trimmed at track end ({len(sig) / sr:.2f}s -> {avail / sr:.2f}s)",
            file=sys.stderr,
        )
        chunk = sig[:avail].copy()
        fo = min(int(round(0.06 * sr)), len(chunk))
        if fo > 1:
            chunk[-fo:] *= np.linspace(1.0, 0.0, fo)
    else:
        chunk = sig
    track[start:start + len(chunk)] += chunk * gain


def mix_voiceover(
    music_mix: np.ndarray,
    cfg: dict,
    cfg_path: pathlib.Path,
    sr: int = 44100,
) -> np.ndarray:
    """Overlay single or multi-cue voiceover onto stereo music_mix with automatic sidechain ducking."""
    vo_spec = cfg.get("voiceover")
    if not vo_spec:
        return music_mix

    n_samples = music_mix.shape[1]
    vo_track = np.zeros(n_samples, dtype=np.float64)
    do_polish = bool(cfg.get("vo_polish", True))

    if isinstance(vo_spec, str):
        path = _resolve_audio_path(vo_spec, cfg_path)
        sig = load_audio_mono(path, sr)
        if do_polish:
            sig = polish_voice(sig, sr)
        offset = float(cfg.get("vo_offset", 0.0))
        _place_cue(vo_track, sig, sr, offset, 1.0, path.name, max_dur=None)
    elif isinstance(vo_spec, list):
        for idx, cue in enumerate(vo_spec):
            if not isinstance(cue, dict) or not cue.get("file"):
                raise ValueError(f"Invalid voiceover cue at index {idx}: expected dict with 'file'")
            path = _resolve_audio_path(str(cue["file"]), cfg_path)
            sig = load_audio_mono(path, sr)
            if cue.get("trim_silence", True):
                sig = trim_edges(sig, sr)
            if do_polish:
                sig = polish_voice(sig, sr)
            at_s = float(cue.get("at", 0.0))
            gain = float(cue.get("gain", 1.0))
            max_dur = float(cue["max_dur"]) if cue.get("max_dur") is not None else None
            label = str(cue.get("id") or path.name)
            _place_cue(vo_track, sig, sr, at_s, gain, label, max_dur=max_dur)
    else:
        raise ValueError("cfg['voiceover'] must be a file path string or a list of cue dicts")

    vo_track = _normalize_active_rms(vo_track, sr, target_rms=0.21)
    duck_db = float(cfg.get("duck_db", -8.5))
    music_gain = float(cfg.get("music_gain_with_vo", 0.78))
    vo_gain = float(cfg.get("vo_gain", 1.0))

    music_peak = float(np.max(np.abs(music_mix)))
    if music_peak > 1e-7:
        music_ref = music_mix / music_peak * 0.85
    else:
        music_ref = music_mix.copy()

    duck_curve = compute_duck_curve(vo_track, sr, duck_db=duck_db)
    vo_stereo = np.vstack([vo_track, vo_track])
    out = music_ref * (music_gain * duck_curve)[None, :] + vo_stereo * vo_gain

    min_duck = float(np.min(duck_curve))
    print(
        f"vo mix: duck_db={duck_db:.1f} (min_gain={min_duck:.3f}), "
        f"music_gain={music_gain:.2f}, vo_gain={vo_gain:.2f}, polish={do_polish}"
    )
    return out
