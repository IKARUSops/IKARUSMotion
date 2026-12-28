#!/usr/bin/env python3
"""Vectorized 18s 120 BPM groove synced to templates/hyperframes_launch/ scenes (zero synthetic chime/click SFX)."""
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
rng = np.random.default_rng(202612)

# Scene cuts match index.html: hook [0, 3.5), screens [3.5, 9.0), metrics [9.0, 14.5), cta [14.5, 18.0)
CUTS = (3.5, 9.0, 14.5)
CTA_T = 14.5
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


def kick(dur=0.22):
    t = span(dur)
    f = 46.0 + 130.0 * np.exp(-32.0 * t)
    ph = np.cumsum(TAU * f / SR)
    snap = filt(rng.standard_normal(len(t)), 2300.0, "high") * np.exp(-190.0 * t) * 0.22
    return np.tanh((np.sin(ph) * np.exp(-12.5 * t) + snap) * 1.2)


def clap(dur=0.14):
    t = span(dur)
    n = rng.standard_normal(len(t))
    env = np.exp(-42.0 * t) + 0.52 * np.exp(-110.0 * np.maximum(0.0, t - 0.011)) * (t >= 0.011)
    snap = filt(filt(n, 1150.0, "high"), 5000.0, "low")
    tone = np.sin(TAU * 205.0 * t) * np.exp(-55.0 * t) * 0.2
    return snap * env * 0.8 + tone


def hat(open_hat=False):
    dur = 0.11 if open_hat else 0.04
    t = span(dur)
    n = filt(rng.standard_normal(len(t)), 7600.0, "high")
    return n * np.exp(-(25.0 if open_hat else 80.0) * t)


def bass_note(m, dur=0.18):
    t = span(dur)
    f = midi_hz(m)
    s = 0.68 * np.sin(TAU * f * t) + 0.34 * np.sin(TAU * 2 * f * t) + 0.16 * np.sin(TAU * 3 * f * t)
    env = np.minimum(1.0, t / 0.006) * np.exp(-9.8 * t)
    return filt(np.tanh(s * 1.35), 690.0, "low") * env


def stab_chord(notes, dur=0.22, decay=10.0):
    t = span(dur)
    env = np.minimum(1.0, t / 0.008) * np.exp(-decay * t)
    s = np.zeros_like(t)
    for m in notes:
        f = midi_hz(m)
        s += 0.58 * np.sin(TAU * f * t) + 0.28 * np.sin(TAU * 2 * f * t + 0.25) + 0.14 * np.sin(TAU * 3 * f * t)
    return filt(s / max(1, len(notes)), 2200.0, "low") * env


def swoosh(dur=0.34, hi=3000.0):
    t = span(dur)
    u = t / dur
    env = np.sin(np.pi * u) ** 1.6
    raw = rng.standard_normal(len(t))
    return (filt(raw, 480.0, "low") * (1.0 - u) + filt(raw, hi, "high") * u) * env


def sub_hit(dur=0.55):
    t = span(dur)
    f = 42.0 + 92.0 * np.exp(-11.0 * t)
    return np.sin(np.cumsum(TAU * f / SR)) * np.exp(-4.6 * t)


# Opening impact
put(sub_hit(0.6), 0.0, 0.5, 0.5)
put(stab_chord([50, 57, 62, 65, 69], 0.55, decay=5.5), 0.02, 0.22, 0.5)

BEAT = 0.5
S16 = 0.125
prog = [
    ([38, 50], [57, 60, 64, 67]),  # Dm7
    ([41, 53], [57, 60, 64, 69]),  # Fmaj7
    ([34, 46], [53, 57, 60, 62]),  # Bbmaj7
    ([36, 48], [55, 59, 62, 64]),  # Cmaj7
]
bass_pat = [0, -1, 1, 0, -1, 0, 1, -1, 0, -1, 1, 0, -1, 1, 0, -1]
stab_steps = {2, 6, 10, 14}
swing = 0.013

for b in range(int(DUR / BEAT)):
    tb = b * BEAT
    if tb >= CTA_T + 0.02:
        break
    bar_idx = (b // 4) % len(prog)
    beat_in_bar = b % 4
    b_notes, c_notes = prog[bar_idx]

    if b >= 1:
        put(kick(), tb, 0.42 if tb >= CUTS[0] else 0.34, 0.5)
    if beat_in_bar in (1, 3) and tb >= 0.9:
        put(clap(), tb, 0.20 if tb >= CUTS[0] else 0.14, 0.5)

    for s in range(4):
        idx = beat_in_bar * 4 + s
        ts = tb + s * S16 + (swing if s % 2 == 1 else 0.0)
        if ts >= CTA_T:
            continue
        if s == 2:
            put(hat(open_hat=True), ts, 0.062 if tb >= CUTS[0] else 0.04, 0.60 if b % 2 else 0.40)
        elif s in (0, 1, 3) and tb >= 0.9:
            put(hat(open_hat=False), ts, 0.036 if s == 0 else 0.024, 0.42 + 0.16 * (s % 2))
        bp = bass_pat[idx]
        if bp >= 0 and tb >= 0.9:
            put(bass_note(b_notes[bp], 0.17), ts, 0.24 if tb >= CUTS[0] else 0.17, 0.5)
        if idx in stab_steps and tb >= CUTS[0] - 0.1:
            put(stab_chord(c_notes, 0.19), ts, 0.13 if tb >= CUTS[1] else 0.10, 0.38 if s == 2 else 0.62)

# Clean filtered swooshes + low sub hits on scene cuts (no synthetic clicks/chimes)
for tx, g in [(CUTS[0] - 0.18, 0.22), (CUTS[1] - 0.18, 0.24), (CUTS[2] - 0.18, 0.25)]:
    put(swoosh(0.36), tx, g, 0.5)
    put(sub_hit(0.45), tx + 0.18, 0.34, 0.5)

# Final resolving chord + sub hit at CTA
end_dur = max(1.0, DUR - CTA_T - 0.08)
put(sub_hit(min(1.1, end_dur)), CTA_T + 0.02, 0.46, 0.5)
put(stab_chord([50, 57, 62, 69, 74], min(1.5, end_dur), decay=2.4), CTA_T + 0.02, 0.24, 0.5)

# Optional voiceover + automatic sidechain music ducking
has_vo = bool(cfg.get("voiceover"))
if has_vo:
    root_dir = str(pathlib.Path(__file__).resolve().parents[2])
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)
    from voiceover.mixer import mix_voiceover
    mix = mix_voiceover(mix, cfg, cfg_path, SR)

fi = int(0.015 * SR)
fo = int(0.45 * SR)
mix[:, :fi] *= np.linspace(0.0, 1.0, fi)
mix[:, -fo:] *= np.linspace(1.0, 0.0, fo)
mix = np.tanh(mix * (1.08 if has_vo else 1.15))
peak = float(np.max(np.abs(mix)))
assert np.isfinite(peak) and peak > 1e-3 and mix.shape == (2, N_SAMPLES), f"Bad audio: peak={peak}, shape={mix.shape}"
pcm = np.clip(mix.T / peak * 0.87, -1.0, 1.0)
out_path.parent.mkdir(parents=True, exist_ok=True)
wavfile.write(str(out_path), SR, (pcm * 32767.0).astype(np.int16))
print(f"audio: {out_path} ({N_SAMPLES} samples, {DUR:.2f}s, peak={peak:.3f})")
