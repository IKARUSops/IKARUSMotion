#!/usr/bin/env python3
"""Friendly upbeat 18s soundtrack for whiteboard stickman explainer (no synthetic chime/click SFX)."""
import json, pathlib, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SR = 44100
TAU = 2.0 * np.pi
cfg_path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).with_name("config.json"))
out_path = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else pathlib.Path(__file__).with_name("assets") / "soundtrack.wav")
cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
DUR = float(cfg.get("duration", 18))
N_SAMPLES = int(round(DUR * SR))
rng = np.random.default_rng(7711)

# Scene cuts match index.html: problem [0, 4.5), aha [4.5, 9.0), solution [9.0, 14.0), outro [14.0, 18.0)
CUTS = (4.5, 9.0, 14.0)
OUTRO_T = 14.0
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
        mix[0, i:i + n] += sig[:n] * g * np.sqrt(1.0 - np.clip(pan, 0.0, 1.0)) * 1.414
        mix[1, i:i + n] += sig[:n] * g * np.sqrt(np.clip(pan, 0.0, 1.0)) * 1.414


def soft_kick(dur=0.19):
    t = span(dur)
    f = 52.0 + 98.0 * np.exp(-26.0 * t)
    return np.sin(np.cumsum(TAU * f / SR)) * np.exp(-13.5 * t)


def brush_snare(dur=0.11):
    t = span(dur)
    n = filt(filt(rng.standard_normal(len(t)), 900.0, "high"), 4200.0, "low")
    return n * np.exp(-34.0 * t) * 0.55


def shaker(accent=False):
    t = span(0.055 if accent else 0.035)
    n = filt(rng.standard_normal(len(t)), 6200.0, "high")
    return n * np.exp(-(42.0 if accent else 68.0) * t)


def warm_pluck(m, dur=0.34):
    t = span(dur)
    f = midi_hz(m)
    s = 0.72 * np.sin(TAU * f * t) + 0.22 * np.sin(TAU * 2 * f * t) + 0.08 * np.sin(TAU * 3 * f * t)
    env = np.minimum(1.0, t / 0.01) * np.exp(-7.8 * t)
    return filt(s, 1450.0, "low") * env


def warm_pad_chord(notes, dur=1.6, decay=1.8):
    t = span(dur)
    env = np.minimum(1.0, t / 0.05) * np.exp(-decay * t)
    s = np.zeros_like(t)
    for m in notes:
        f = midi_hz(m)
        s += 0.65 * np.sin(TAU * f * t) + 0.25 * np.sin(TAU * 2 * f * t + 0.2) + 0.1 * np.sin(TAU * 3 * f * t)
    return filt(s / max(1, len(notes)), 1500.0, "low") * env


def paper_swoosh(dur=0.32):
    t = span(dur)
    u = t / dur
    env = np.sin(np.pi * u) ** 1.5
    raw = rng.standard_normal(len(t))
    return (filt(raw, 650.0, "low") * (1.0 - u) + filt(raw, 2100.0, "high") * u) * env


# Warm G major / C / Em / D acoustic feel at 112 BPM (beat = 0.5357s)
BEAT = 60.0 / 112.0
prog = [
    (43, [59, 62, 67]),  # G
    (48, [60, 64, 67]),  # C
    (40, [59, 64, 67]),  # Em
    (50, [62, 66, 69]),  # D
]

# Intro pad
put(warm_pad_chord([55, 59, 62, 67], 1.8, decay=1.6), 0.0, 0.22, 0.5)

n_beats = int(DUR / BEAT)
for b in range(n_beats):
    tb = b * BEAT
    if tb >= OUTRO_T:
        break
    bar = (b // 4) % len(prog)
    beat_in_bar = b % 4
    root, chord = prog[bar]

    if beat_in_bar in (0, 2):
        put(soft_kick(), tb, 0.34 if tb >= CUTS[0] else 0.26, 0.5)
    if beat_in_bar in (1, 3) and tb >= 0.4:
        put(brush_snare(), tb, 0.20, 0.52)

    # Gentle swung shakers
    put(shaker(accent=(beat_in_bar % 2 == 0)), tb, 0.036, 0.44)
    if tb + BEAT * 0.52 < OUTRO_T:
        put(shaker(accent=False), tb + BEAT * 0.52, 0.025, 0.58)

    # Warm plucked bass + light off-beat acoustic chord
    if beat_in_bar == 0:
        put(warm_pluck(root, 0.52), tb, 0.32, 0.48)
        put(warm_pad_chord(chord, 1.35, decay=2.4), tb, 0.14, 0.5)
    elif beat_in_bar == 2:
        put(warm_pluck(root + 7, 0.40), tb, 0.22, 0.52)
    elif beat_in_bar in (1, 3):
        for idx, m in enumerate(chord):
            put(warm_pluck(m, 0.26), tb + idx * 0.012, 0.095, 0.36 + idx * 0.12)

# Clean paper-swoosh scene transitions (zero synthetic chimes/pops)
for tx in CUTS:
    put(paper_swoosh(0.32), tx - 0.16, 0.19, 0.5)
    put(soft_kick(0.26), tx, 0.30, 0.5)

# Single warm resolving chord at outro
end_dur = max(1.2, DUR - OUTRO_T - 0.08)
put(warm_pluck(43, min(1.5, end_dur)), OUTRO_T + 0.02, 0.36, 0.5)
put(warm_pad_chord([55, 59, 62, 67, 74], min(2.2, end_dur), decay=1.4), OUTRO_T + 0.02, 0.25, 0.5)

has_vo = bool(cfg.get("voiceover"))
if has_vo:
    root_dir = str(pathlib.Path(__file__).resolve().parents[2])
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)
    from voiceover.mixer import mix_voiceover
    mix = mix_voiceover(mix, cfg, cfg_path, SR)

fi = int(0.02 * SR)
fo = int(0.45 * SR)
mix[:, :fi] *= np.linspace(0.0, 1.0, fi)
mix[:, -fo:] *= np.linspace(1.0, 0.0, fo)
mix = np.tanh(mix * (1.08 if has_vo else 1.12))
peak = float(np.max(np.abs(mix)))
assert np.isfinite(peak) and peak > 1e-3 and mix.shape == (2, N_SAMPLES), f"Bad audio: peak={peak}, shape={mix.shape}"
pcm = np.clip(mix.T / peak * 0.87, -1.0, 1.0)
out_path.parent.mkdir(parents=True, exist_ok=True)
wavfile.write(str(out_path), SR, (pcm * 32767.0).astype(np.int16))
print(f"audio: {out_path} ({N_SAMPLES} samples, {DUR:.2f}s, peak={peak:.3f})")
