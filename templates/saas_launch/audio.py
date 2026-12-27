#!/usr/bin/env python3
"""Vectorized upbeat 120 BPM funky-electro soundtrack synced to 5-act launch video."""
import json, pathlib, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SR = 44100
TAU = 2.0 * np.pi
cfg_path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "config.json")
out_path = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "build/audio.wav")
cfg = json.loads(cfg_path.read_text())
DUR = float(cfg.get("duration", 24))
N_SAMPLES = int(round(DUR * SR))
rng = np.random.default_rng(2026)

# Act boundaries match scene.html identically (fractions of DUR)
A1, A2, A3, A4 = DUR * 0.12, DUR * 0.36, DUR * 0.60, DUR * 0.86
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
    f = 46.0 + 135.0 * np.exp(-32.0 * t)
    ph = np.cumsum(TAU * f / SR)
    click = filt(rng.standard_normal(len(t)), 2400.0, "high") * np.exp(-190.0 * t) * 0.25
    return np.tanh((np.sin(ph) * np.exp(-12.5 * t) + click) * 1.25)

def clap(dur=0.14):
    t = span(dur)
    n = rng.standard_normal(len(t))
    env = (np.exp(-42.0 * t) + 0.55 * np.exp(-110.0 * np.maximum(0.0, t - 0.011)) * (t >= 0.011))
    body = filt(n, 1150.0, "high")
    snap = filt(body, 5200.0, "low")
    tone = np.sin(TAU * 210.0 * t) * np.exp(-55.0 * t) * 0.22
    return (snap * env * 0.85 + tone)

def hat(open_hat=False):
    dur = 0.12 if open_hat else 0.042
    t = span(dur)
    n = filt(rng.standard_normal(len(t)), 7400.0, "high")
    return n * np.exp(-(24.0 if open_hat else 78.0) * t)

def bass_note(m, dur=0.19):
    t = span(dur)
    f = midi_hz(m)
    # Punchy saw-ish bass via odd+even harmonics with fast filter pluck feel
    s = 0.68 * np.sin(TAU * f * t) + 0.36 * np.sin(TAU * 2 * f * t) + 0.18 * np.sin(TAU * 3 * f * t) + 0.09 * np.sin(TAU * 4 * f * t)
    env = np.minimum(1.0, t / 0.006) * np.exp(-9.5 * t)
    return filt(np.tanh(s * 1.4), 720.0, "low") * env

def stab_chord(notes, dur=0.22):
    t = span(dur)
    env = np.minimum(1.0, t / 0.006) * np.exp(-10.5 * t)
    s = np.zeros_like(t)
    for m in notes:
        f = midi_hz(m)
        s += 0.55 * np.sin(TAU * f * t) + 0.30 * np.sin(TAU * 2 * f * t + 0.3) + 0.15 * np.sin(TAU * 3 * f * t)
    s = filt(s / max(1, len(notes)), 2400.0, "low")
    return s * env

def swoosh(dur=0.34, hi=3200.0):
    t = span(dur)
    u = t / dur
    env = np.sin(np.pi * u) ** 1.6
    raw = rng.standard_normal(len(t))
    return (filt(raw, 520.0, "low") * (1.0 - u) + filt(raw, hi, "high") * u) * env

def mouse_click():
    t = span(0.03)
    return (np.sin(TAU * 1350.0 * t) * np.exp(-180.0 * t) + filt(rng.standard_normal(len(t)), 3600.0, "high") * np.exp(-220.0 * t) * 0.7)

def key_tap(pitch=1.0):
    t = span(0.024)
    n = filt(rng.standard_normal(len(t)), 2900.0 * pitch, "high") * np.exp(-190.0 * t)
    b = np.sin(TAU * (240.0 * pitch) * t) * np.exp(-120.0 * t)
    return 0.65 * n + 0.35 * b

def pop_chime(m, dur=0.38):
    t = span(dur)
    f = midi_hz(m)
    s = np.sin(TAU * f * t) * np.exp(-7.2 * t) + 0.34 * np.sin(TAU * 2.0 * f * t) * np.exp(-12.0 * t)
    return s * np.minimum(1.0, t / 0.004)

def sub_hit(dur=0.55):
    t = span(dur)
    f = 40.0 + 95.0 * np.exp(-11.0 * t)
    return np.sin(np.cumsum(TAU * f / SR)) * np.exp(-4.5 * t)

# 120 BPM groove grid: beat = 0.5s, 16th = 0.125s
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
swing = 0.014

# Intro title impact + bright pickup at 0.0s
put(sub_hit(0.65), 0.0, 0.52, 0.5)
put(stab_chord([62, 65, 69, 72], 0.6), 0.02, 0.24, 0.45)
put(stab_chord([62, 65, 69, 74], 0.55), 0.18, 0.18, 0.55)

n_beats = int(DUR / BEAT)
for b in range(n_beats):
    tb = b * BEAT
    bar_idx = (b // 4) % len(prog)
    beat_in_bar = b % 4
    b_notes, c_notes = prog[bar_idx]
    in_end = tb >= A4 + 0.05

    if not in_end:
        # 4-on-the-floor kick enters hard after tiny intro lift (beat 2)
        if b >= 2 or tb >= 0.5:
            put(kick(), tb, 0.44 if tb >= A1 else 0.34, 0.5)
        # Snappy clap on beats 2 & 4
        if beat_in_bar in (1, 3) and tb >= 0.9:
            put(clap(), tb, 0.22 if tb >= A1 else 0.14, 0.5)

        # Crisp swung 16th hi-hats + bouncy bass + rhythmic chord stabs
        for s in range(4):
            idx = beat_in_bar * 4 + s
            ts = tb + s * S16 + (swing if s % 2 == 1 else 0.0)
            if ts >= A4:
                continue
            if s == 2:
                put(hat(open_hat=True), ts, 0.068 if tb >= A1 else 0.045, 0.62 if b % 2 else 0.38)
            elif s in (0, 1, 3) and tb >= 0.95:
                put(hat(open_hat=False), ts, 0.038 if s == 0 else 0.026, 0.42 + 0.18 * (s % 2))

            bp = bass_pat[idx]
            if bp >= 0 and tb >= 0.95:
                put(bass_note(b_notes[bp], 0.17), ts, 0.24 if tb >= A1 else 0.17, 0.5)

            if idx in stab_steps and tb >= A1 - 0.1:
                put(stab_chord(c_notes, 0.19), ts, 0.14 if tb >= A2 else 0.11, 0.38 if s == 2 else 0.62)

# Act transition swooshes & sub hits
for tx, g in [(A1 - 0.18, 0.22), (A2 - 0.18, 0.24), (A3 - 0.18, 0.25), (A4 - 0.18, 0.26)]:
    put(swoosh(0.36), tx, g, 0.5)
    put(sub_hit(0.45), tx + 0.18, 0.36, 0.5)

# Act 2 wipe accent ping when curtain settles
t2_len = A2 - A1
put(pop_chime(74, 0.42), A1 + t2_len * 0.22, 0.14, 0.6)
put(pop_chime(79, 0.42), A1 + t2_len * 0.58, 0.12, 0.4)

# Act 3 mouse click + typing bursts + zoom lift
t3_len = A3 - A2
click_t = A2 + t3_len * 0.24
put(mouse_click(), click_t, 0.32, 0.48)
cmd = cfg.get("terminal_cmd", "ikarus render --preset launch")
type_s = A2 + t3_len * 0.28
type_e = A2 + t3_len * 0.58
for k, ch in enumerate(cmd):
    if ch != " ":
        tk = type_s + (type_e - type_s) * (k / max(1, len(cmd)))
        put(key_tap(0.9 + 0.28 * rng.random()), tk, 0.12, 0.44 + 0.14 * (k % 2))
# Camera zoom lock chime
put(swoosh(0.45, 2400.0), A2 + t3_len * 0.63, 0.18, 0.5)
put(pop_chime(76, 0.5), A2 + t3_len * 0.72, 0.15, 0.56)

# Act 4 bento card pops + 4K toggle + checklist ticks
t4_len = A4 - A3
for i, frac in enumerate([0.04, 0.10, 0.16, 0.22, 0.28]):
    put(pop_chime([67, 69, 72, 74, 76][i], 0.32), A3 + t4_len * frac, 0.12, 0.35 + i * 0.08)
# 4K switch snap
put(mouse_click(), A3 + t4_len * 0.48, 0.26, 0.52)
put(pop_chime(81, 0.42), A3 + t4_len * 0.49, 0.14, 0.55)
# Checklist ticks
for i in range(4):
    put(pop_chime(74 + i * 2, 0.24), A3 + t4_len * (0.42 + i * 0.085), 0.10, 0.64)

# Act 5 clean final chord hit + tail
end_dur = max(1.0, DUR - A4 - 0.1)
put(sub_hit(min(1.1, end_dur)), A4 + 0.02, 0.46, 0.5)
for i, m in enumerate([50, 57, 62, 69, 74]):
    put(pop_chime(m, end_dur), A4 + 0.03 + i * 0.025, 0.14, 0.34 + i * 0.08)

# Edge fades & clean loudness ceiling
fi = int(0.015 * SR)
fo = int(0.45 * SR)
mix[:, :fi] *= np.linspace(0.0, 1.0, fi)
mix[:, -fo:] *= np.linspace(1.0, 0.0, fo)
mix = np.tanh(mix * 1.18)
peak = float(np.max(np.abs(mix)))
assert np.isfinite(peak) and peak > 1e-3 and mix.shape == (2, N_SAMPLES), f"Bad audio: peak={peak}, shape={mix.shape}"
pcm = np.clip(mix.T / peak * 0.87, -1.0, 1.0)
out_path.parent.mkdir(parents=True, exist_ok=True)
wavfile.write(str(out_path), SR, (pcm * 32767.0).astype(np.int16))
print(f"audio: {out_path} ({N_SAMPLES} samples, {DUR:.2f}s, peak={peak:.3f})")
