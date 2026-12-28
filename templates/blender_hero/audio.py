#!/usr/bin/env python3
"""Vectorized 12-second cinematic audio bed synced to blender_hero reveal."""
import json, pathlib, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SR = 44100
TAU = 2.0 * np.pi
cfg_path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "product.json")
out_path = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "build/audio.wav")
cfg = json.loads(cfg_path.read_text())
DUR = float(cfg.get("duration", 12))
N_SAMPLES = int(round(DUR * SR))
rng = np.random.default_rng(11)
mix = np.zeros((2, N_SAMPLES), dtype=np.float64)

span = lambda d: np.arange(max(1, int(round(d * SR)))) / SR
midi_hz = lambda m: 440.0 * (2.0 ** ((m - 69.0) / 12.0))

def filt(x, fc, btype="low", order=2):
    b, a = butter(order, np.clip(fc / (0.5 * SR), 1e-4, 0.99), btype=btype)
    return lfilter(b, a, x)

def put(sig, t0, g=1.0, pan=0.5):
    i = max(0, int(round(t0 * SR)))
    n = max(0, min(len(sig), N_SAMPLES - i))
    if n:
        mix[0, i:i + n] += sig[:n] * g * (1.0 - pan) * 1.414
        mix[1, i:i + n] += sig[:n] * g * pan * 1.414

def swell(dur, freqs, amp=0.22):
    t = span(dur)
    u = t / dur
    env = np.sin(np.pi * np.clip(u, 0, 1)) ** 1.4
    s = sum(np.sin(TAU * f * t) + 0.25 * np.sin(TAU * f * 2 * t) for f in freqs) / len(freqs)
    return filt(s, 650.0, "low") * env * amp

def impact(dur=1.9):
    t = span(dur)
    f = 38.0 + 95.0 * np.exp(-9.0 * t)
    body = np.sin(np.cumsum(TAU * f / SR)) * np.exp(-2.1 * t)
    air = filt(rng.standard_normal(len(t)), 2200.0, "low") * np.exp(-6.5 * t) * 0.22
    return body + air

def resolve_chord(notes, dur=2.2):
    t = span(dur)
    env = np.minimum(1.0, t / 0.025) * np.exp(-2.1 * t)
    s = np.zeros_like(t)
    for m in notes:
        f = midi_hz(m)
        s += 0.65 * np.sin(TAU * f * t) + 0.25 * np.sin(TAU * f * 2.0 * t + 0.2) + 0.10 * np.sin(TAU * f * 3.0 * t)
    return filt(s / max(1, len(notes)), 1800.0, "low") * env

# Deep cinematic drone + rising harmonic swell
put(swell(DUR * 0.65, [midi_hz(38), midi_hz(45), midi_hz(50)], 0.28), 0.0, 1.0, 0.5)
put(swell(DUR * 0.55, [midi_hz(41), midi_hz(48), midi_hz(53), midi_hz(57)], 0.24), DUR * 0.38, 1.0, 0.52)

# Metallic reveal rise into the hero lockup (~78% of duration)
lock_t = DUR * 0.78
rise = span(min(2.2, lock_t))
u = rise / rise[-1]
put(filt(rng.standard_normal(len(rise)), 1400.0, "high") * (u ** 2.4) * 0.22, lock_t - rise[-1], 1.0, 0.5)

# Impact + single clean resolving chord at lockup (no staggered ping arpeggio)
put(impact(max(1.2, DUR - lock_t)), lock_t, 0.45, 0.5)
put(resolve_chord([50, 57, 62, 69, 74], max(1.0, DUR - lock_t - 0.05)), lock_t + 0.02, 0.26, 0.5)

# Optional voiceover + automatic sidechain music ducking
has_vo = bool(cfg.get("voiceover"))
if has_vo:
    root_dir = str(pathlib.Path(__file__).resolve().parents[2])
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)
    from voiceover.mixer import mix_voiceover
    mix = mix_voiceover(mix, cfg, cfg_path, SR)

fade_out = int(0.45 * SR)
mix[:, -fade_out:] *= np.linspace(1.0, 0.0, fade_out)
mix = np.tanh(mix * (1.08 if has_vo else 1.1))
peak = float(np.max(np.abs(mix)))
assert np.isfinite(peak) and peak > 1e-3 and mix.shape == (2, N_SAMPLES), f"Bad audio: peak={peak}, shape={mix.shape}"
out_path.parent.mkdir(parents=True, exist_ok=True)
wavfile.write(str(out_path), SR, (np.clip(mix.T / peak * 0.87, -1.0, 1.0) * 32767.0).astype(np.int16))
print(f"audio: {out_path} ({N_SAMPLES} samples, {DUR:.2f}s, peak={peak:.3f})")
