#!/usr/bin/env python3
"""Vectorized procedural audio generator synced to saas_launch act beats."""
import json, sys, pathlib
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SR = 44100
TAU = 2.0 * np.pi
cfg_path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "config.json")
out_path = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "build/audio.wav")
cfg = json.loads(cfg_path.read_text())
DUR = float(cfg.get("duration", 16))
N_SAMPLES = int(round(DUR * SR))
rng = np.random.default_rng(7)

# Act fractions match scene.html identically.
A1, A2, A3 = DUR * 0.22, DUR * 0.54, DUR * 0.81
mix = np.zeros((2, N_SAMPLES), dtype=np.float64)

span = lambda d: np.arange(max(1, int(round(d * SR)))) / SR
midi_hz = lambda m: 440.0 * (2.0 ** ((m - 69.0) / 12.0))

def filt(x, fc, btype="low", order=2):
    wn = np.clip(fc / (0.5 * SR), 1e-4, 0.99)
    b, a = butter(order, wn, btype=btype)
    return lfilter(b, a, x)

def put(sig, t0, g=1.0, pan=0.5):
    i = max(0, int(round(t0 * SR)))
    n = max(0, min(len(sig), N_SAMPLES - i))
    if n:
        mix[0, i:i + n] += sig[:n] * g * (1.0 - pan) * 1.414
        mix[1, i:i + n] += sig[:n] * g * pan * 1.414

def pad_chord(notes, dur, amp=0.12):
    t = span(dur)
    env = np.minimum(1.0, t / 0.35) * np.minimum(1.0, (dur - t) / 0.45)
    env = np.clip(env, 0.0, 1.0)
    s = np.zeros_like(t)
    for m in notes:
        f = midi_hz(m)
        s += 0.65 * np.sin(TAU * f * t) + 0.25 * np.sin(TAU * f * 2.0 * t + 0.4) + 0.1 * np.sin(TAU * f * 0.5 * t)
    s = filt(s / max(1, len(notes)), 920.0, "low")
    return s * env * amp

def kick(dur=0.22):
    t = span(dur)
    f = 48.0 + 115.0 * np.exp(-26.0 * t)
    ph = np.cumsum(TAU * f / SR)
    return np.sin(ph) * np.exp(-11.0 * t)

def hat(dur=0.055):
    t = span(dur)
    return filt(rng.standard_normal(len(t)), 6800.0, "high") * np.exp(-48.0 * t)

def key_click(pitch=1.0):
    t = span(0.028)
    n = filt(rng.standard_normal(len(t)), 2800.0 * pitch, "high") * np.exp(-160.0 * t)
    body = np.sin(TAU * (190.0 * pitch) * t) * np.exp(-90.0 * t)
    return 0.65 * n + 0.35 * body

def whoosh(dur=0.45):
    t = span(dur)
    u = t / dur
    env = np.sin(np.pi * u) ** 1.8
    raw = rng.standard_normal(len(t))
    lo = filt(raw, 420.0, "low")
    hi = filt(raw, 1800.0, "high")
    return (lo * (1.0 - u) + hi * u) * env

def chime(m, dur=1.15):
    t = span(dur)
    f = midi_hz(m)
    s = np.sin(TAU * f * t) * np.exp(-3.6 * t)
    s += 0.38 * np.sin(TAU * f * 2.0 * t) * np.exp(-6.5 * t)
    s += 0.14 * np.sin(TAU * f * 3.0 * t) * np.exp(-9.5 * t)
    return s * np.minimum(1.0, t / 0.008)

def sub_drop(dur=0.75):
    t = span(dur)
    f = 42.0 + 78.0 * np.exp(-8.0 * t)
    return np.sin(np.cumsum(TAU * f / SR)) * np.exp(-3.4 * t)

# Harmonic progression: Dm9 -> Bbmaj7 -> Fmaj7 -> Cadd9/D glow
chords = [
    (0.0, A1, [50, 57, 60, 64, 69], 0.24),
    (A1, A2 - A1, [46, 53, 57, 62, 65], 0.22),
    (A2, A3 - A2, [53, 57, 60, 64, 69], 0.24),
    (A3, DUR - A3, [50, 57, 62, 64, 69, 74], 0.27),
]
for t0, d, ns, amp in chords:
    put(pad_chord(ns, d + 0.15, amp), t0, 1.0, 0.48)
    put(pad_chord([n + 0.08 for n in ns], d + 0.15, amp * 0.55), t0, 1.0, 0.62)

# Subtle 120 BPM pulse (0.5s beat grid)
beat = 0.5
t_b = 0.0
step = 0
while t_b < DUR - 0.5:
    if t_b < A3 - 0.2:
        if step % 2 == 0:
            put(kick(), t_b, 0.34 if t_b >= A1 else 0.22, 0.5)
        if step % 1 == 0 and t_b >= A1 - 0.05:
            put(hat(), t_b + 0.25, 0.055 if t_b >= A2 else 0.04, 0.58 if step % 2 else 0.42)
    t_b += beat
    step += 1

# Act 1 intro chime + soft opening lift
put(sub_drop(0.65), 0.0, 0.28, 0.5)
put(chime(62, 1.2), 0.12, 0.16, 0.42)
put(chime(69, 1.3), 0.28, 0.14, 0.58)

# Transitions
for tx, g in [(A1 - 0.32, 0.22), (A2 - 0.32, 0.24), (A3 - 0.34, 0.26)]:
    put(whoosh(0.55), tx, g, 0.5)
    put(sub_drop(0.55), tx + 0.32, 0.30, 0.5)

# Act 2 terminal typing bursts (matches scene.html typing window)
cmd = cfg.get("terminal_cmd", "npx pulsedb deploy")
type_start = A1 + (A2 - A1) * 0.08
type_end = A1 + (A2 - A1) * 0.36
for k in range(len(cmd)):
    if cmd[k] != " ":
        tk = type_start + (type_end - type_start) * (k / max(1, len(cmd)))
        put(key_click(0.92 + 0.22 * rng.random()), tk, 0.11, 0.42 + 0.16 * (k % 2))
# Output line arrival ticks
for idx, frac in enumerate([0.42, 0.51, 0.60]):
    put(chime(74 + idx * 3, 0.45), A1 + (A2 - A1) * frac, 0.10, 0.52)
# CodeDiff reveal ping
put(chime(76, 0.65), A1 + (A2 - A1) * 0.66, 0.13, 0.6)

# Act 3 KPI card chimes
for idx, frac in enumerate([0.07, 0.16, 0.25]):
    put(chime([69, 72, 76][idx], 0.85), A2 + (A3 - A2) * frac, 0.14, 0.36 + idx * 0.14)

# Act 4 hero lockup chord + smooth fadeout
for idx, m in enumerate([62, 69, 74, 78]):
    put(chime(m, max(0.8, DUR - A3 - 0.15)), A3 + 0.04 + idx * 0.04, 0.15, 0.35 + idx * 0.1)

# Gentle master fade in/out to avoid edge clicks
fade_in = int(0.03 * SR)
fade_out = int(0.45 * SR)
mix[:, :fade_in] *= np.linspace(0.0, 1.0, fade_in)
mix[:, -fade_out:] *= np.linspace(1.0, 0.0, fade_out)

# Soft saturation + peak normalization + hard safety floor
mix = np.tanh(mix * 1.15)
peak = float(np.max(np.abs(mix)))
assert np.isfinite(peak) and peak > 1e-3 and mix.shape == (2, N_SAMPLES), f"Bad audio: peak={peak}, shape={mix.shape}"
pcm = np.clip(mix.T / max(peak, 1e-6) * 0.87, -1.0, 1.0)
out_path.parent.mkdir(parents=True, exist_ok=True)
wavfile.write(str(out_path), SR, (pcm * 32767.0).astype(np.int16))
print(f"audio: {out_path} ({N_SAMPLES} samples, {DUR:.2f}s, peak={peak:.3f})")
