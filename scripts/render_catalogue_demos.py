#!/usr/bin/env python3
"""Render 3 commercial-safe Tier 1 proof demos + poster JPEGs for the IKARUS Motion catalogue.

Outputs (all 1280x720, 30 fps, exact A/V parity, no -shortest, zero synthetic chime/click SFX):
  1. docs/assets/demo_photo_to_25d.mp4   (10.0s, 300 frames) + poster_photo_to_25d.jpg
  2. docs/assets/demo_3hook_makeover.mp4 (12.0s, 360 frames) + poster_3hook.jpg
  3. docs/assets/demo_shorts_styles.mp4  (12.0s, 360 frames) + poster_shorts_styles.jpg
"""
from __future__ import annotations

import math
import pathlib
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from playwright.sync_api import sync_playwright
from scipy import ndimage, signal

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "docs" / "assets"
W, H = 1280, 720
FPS = 30
SR = 48000

FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

RED = (230, 30, 50)
WHITE = (255, 255, 255)
OBSIDIAN = (7, 7, 9)
MUTED = (168, 168, 179)
PAPER = (254, 254, 252)
INK = (22, 22, 22)


def ease_out_cubic(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 1.0 - (1.0 - u) ** 3


def ease_in_out(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def make_audio_wav(out_wav: pathlib.Path, dur: float, swoosh_times: list[float], chord_time: float, seed: int = 7) -> None:
    """Clean 120 BPM bass/kick groove + filtered air swooshes + single warm resolving chord."""
    n = round(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    stereo = np.zeros((n, 2), dtype=np.float64)

    # Warm sub pad bed (C2 + G2) softly pulsing
    pad = (
        0.055 * np.sin(2.0 * np.pi * 65.41 * t)
        + 0.030 * np.sin(2.0 * np.pi * 98.00 * t)
        + 0.015 * np.sin(2.0 * np.pi * 130.81 * t)
    )
    fade_in = np.clip(t / 0.28, 0.0, 1.0)
    fade_out = np.clip((dur - t) / 0.55, 0.0, 1.0)
    pad *= fade_in * fade_out
    stereo[:, 0] += pad
    stereo[:, 1] += pad

    # Subtle 120 BPM soft kick & low plucked bass groove (no chimes/pops/clicks)
    beat_sec = 0.5
    bass_notes = [65.41, 65.41, 73.42, 82.41, 98.00, 82.41, 73.42, 65.41]
    beat_idx = 0
    bt = 0.0
    while bt < chord_time - 0.15:
        s0 = int(bt * SR)
        # Soft low kick thump
        klen = min(int(0.18 * SR), n - s0)
        if klen > 0:
            kt = np.arange(klen, dtype=np.float64) / SR
            kfreq = 48.0 + 78.0 * np.exp(-kt * 26.0)
            kphase = 2.0 * np.pi * np.cumsum(kfreq) / SR
            kick = 0.24 * np.sin(kphase) * np.exp(-kt * 16.0)
            stereo[s0 : s0 + klen, 0] += kick
            stereo[s0 : s0 + klen, 1] += kick
        # Warm muted bass note
        bfreq = bass_notes[beat_idx % len(bass_notes)]
        blen = min(int(0.42 * SR), n - s0)
        if blen > 0:
            bt_arr = np.arange(blen, dtype=np.float64) / SR
            env = np.clip(bt_arr / 0.012, 0.0, 1.0) * np.exp(-bt_arr * 5.2)
            tone = 0.11 * (np.sin(2.0 * np.pi * bfreq * bt_arr) + 0.32 * np.sin(2.0 * np.pi * 2.0 * bfreq * bt_arr)) * env
            pan = 0.08 * math.sin(beat_idx * 0.9)
            stereo[s0 : s0 + blen, 0] += tone * (1.0 - pan)
            stereo[s0 : s0 + blen, 1] += tone * (1.0 + pan)
        # Off-beat airy brush hat (bandpass noise, very gentle)
        hs0 = int((bt + 0.25) * SR)
        hlen = min(int(0.065 * SR), n - hs0)
        if hs0 < n and hlen > 16 and bt + 0.25 < chord_time - 0.1:
            ht = np.arange(hlen, dtype=np.float64) / SR
            hn = rng.standard_normal(hlen)
            sos_h = signal.butter(3, [4200, 9500], btype="bandpass", fs=SR, output="sos")
            hf = signal.sosfilt(sos_h, hn) * np.exp(-ht * 46.0) * 0.032
            stereo[hs0 : hs0 + hlen, 0] += hf * 0.95
            stereo[hs0 : hs0 + hlen, 1] += hf * 1.05
        bt += beat_sec
        beat_idx += 1

    # Filtered air swooshes at scene transitions
    for st in swoosh_times:
        half = 0.28
        s0 = max(0, int((st - half) * SR))
        s1 = min(n, int((st + half) * SR))
        slen = s1 - s0
        if slen < 64:
            continue
        wt = np.linspace(-1.0, 1.0, slen)
        noise = rng.standard_normal(slen)
        sos_lo = signal.butter(3, [220, 1100], btype="bandpass", fs=SR, output="sos")
        sos_hi = signal.butter(3, [550, 2400], btype="bandpass", fs=SR, output="sos")
        lo = signal.sosfilt(sos_lo, noise)
        hi = signal.sosfilt(sos_hi, noise)
        sweep = 0.5 * (wt + 1.0)
        sw = ((1.0 - sweep) * lo + sweep * hi) * np.exp(-(wt ** 2) * 5.0) * 0.20
        pan_l = np.sqrt(1.0 - 0.35 * sweep)
        pan_r = np.sqrt(0.65 + 0.35 * sweep)
        stereo[s0:s1, 0] += sw * pan_l
        stereo[s0:s1, 1] += sw * pan_r

    # Single warm resolving chord + soft low sub hit at outro
    cs0 = max(0, int(chord_time * SR))
    clen = n - cs0
    if clen > 32:
        ct = np.arange(clen, dtype=np.float64) / SR
        cenv = np.clip(ct / 0.035, 0.0, 1.0) * np.exp(-ct * 1.35)
        tail_fade = np.clip((dur - chord_time - ct) / 0.4, 0.0, 1.0)
        sub = 0.22 * np.sin(2.0 * np.pi * (49.0 + 42.0 * np.exp(-ct * 18.0)) * ct) * np.exp(-ct * 4.5)
        freqs_l = [130.81, 196.00, 246.94, 329.63]
        freqs_r = [130.95, 195.80, 247.15, 329.25]
        cl = np.zeros(clen)
        cr = np.zeros(clen)
        for f_l, f_r, amp in zip(freqs_l, freqs_r, [0.09, 0.075, 0.055, 0.048]):
            cl += amp * np.sin(2.0 * np.pi * f_l * ct)
            cr += amp * np.sin(2.0 * np.pi * f_r * ct)
        stereo[cs0:, 0] += (cl * cenv * tail_fade) + sub
        stereo[cs0:, 1] += (cr * cenv * tail_fade) + sub

    # Gentle soft limiter & normalize peak to -1.8 dBFS
    stereo = np.tanh(stereo * 1.15)
    peak = float(np.max(np.abs(stereo))) or 1.0
    target = 10.0 ** (-1.8 / 20.0)
    stereo = stereo / peak * target

    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def encode_mjpeg_pipe(frames_iter, wav_path: pathlib.Path, out_mp4: pathlib.Path, n_frames: int) -> None:
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(FPS), "-i", "-",
        "-i", str(wav_path),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21", "-preset", "medium",
        "-r", str(FPS), "-frames:v", str(n_frames),
        "-c:a", "aac", "-b:a", "128k", "-ar", str(SR),
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for jpg_bytes in frames_iter:
            proc.stdin.write(jpg_bytes)
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed ({rc}) for {out_mp4}")


def pil_to_jpg(img: Image.Image, quality: int = 92) -> bytes:
    from io import BytesIO
    buf = BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=quality)
    return buf.getvalue()


def render_demo_photo_to_25d(tmp: pathlib.Path) -> None:
    dur = 10.0
    n_frames = round(dur * FPS)
    out_mp4 = ASSETS / "demo_photo_to_25d.mp4"
    poster_jpg = ASSETS / "poster_photo_25d.jpg"
    wav = tmp / "a_25d.wav"
    make_audio_wav(wav, dur, swoosh_times=[2.8, 7.8], chord_time=7.8, seed=11)

    src_img = Image.open(ASSETS / "studio_hardware.jpg").convert("RGB")
    # Overscan 1.12x so parallax shifts never reveal border edges
    sw, sh = int(W * 1.14), int(H * 1.14)
    src_img = src_img.resize((sw, sh), Image.Resampling.LANCZOS)
    src_arr = np.asarray(src_img, dtype=np.float32)

    # Smooth pseudo-depth map: tilted tabletop plane + radial foreground mound around hero device
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx / W) * 2.0 - 1.0
    ny = (yy / H) * 2.0 - 1.0
    hero_mound = np.exp(-(((nx - 0.05) / 0.56) ** 2 + ((ny - 0.14) / 0.50) ** 2))
    ground_plane = np.clip((ny + 0.35) / 1.35, 0.0, 1.0)
    depth = np.clip(0.68 * hero_mound + 0.32 * ground_plane, 0.0, 1.0)

    # Static cropped frame for left side of split-screen
    off_x = (sw - W) // 2
    off_y = (sh - H) // 2
    static_arr = src_arr[off_y : off_y + H, off_x : off_x + W]
    static_img = Image.fromarray(static_arr.astype(np.uint8), "RGB")

    f_badge = ImageFont.truetype(FONT_MONO, 19)
    f_head = ImageFont.truetype(FONT_BOLD, 42)
    f_sub = ImageFont.truetype(FONT_REG, 24)
    f_brand = ImageFont.truetype(FONT_BOLD, 62)

    def warp_frame(shift_x: float, shift_y: float, zoom: float, light_pos: float) -> Image.Image:
        cx = (W - 1) * 0.5
        cy = (H - 1) * 0.5
        sx = (xx - cx) / zoom + cx + off_x - shift_x * (depth - 0.35)
        sy = (yy - cy) / zoom + cy + off_y - shift_y * (depth - 0.35)
        sx = np.clip(sx, 0, sw - 1)
        sy = np.clip(sy, 0, sh - 1)
        out = np.empty((H, W, 3), dtype=np.float32)
        for ch in range(3):
            out[:, :, ch] = ndimage.map_coordinates(src_arr[:, :, ch], [sy, sx], order=1, mode="nearest")
        # Subtle warm key-light sweep across foreground hardware
        sweep = np.exp(-(((nx - light_pos) / 0.34) ** 2)) * (0.35 + 0.65 * depth)
        out[:, :, 0] += sweep * 19.0
        out[:, :, 1] += sweep * 11.0
        out[:, :, 2] += sweep * 9.0
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB")

    def frames():
        for i in range(n_frames):
            t = i / FPS
            if t < 2.8:
                # Split-screen Frame-0 hook: Static Photo vs 2.5D Moving Film
                u = t / 2.8
                moving = warp_frame(
                    shift_x=math.sin(u * math.pi * 1.4) * 34.0,
                    shift_y=math.cos(u * math.pi * 1.1) * 14.0,
                    zoom=1.01 + 0.065 * u,
                    light_pos=-0.7 + 1.4 * u,
                )
                comp = moving.copy()
                split_x = W // 2
                # Slight desaturate on static side so the contrast reads instantly on mute
                left = static_img.crop((0, 0, split_x, H)).convert("RGB")
                left_arr = np.asarray(left, dtype=np.float32)
                gray = left_arr.mean(axis=2, keepdims=True)
                left_muted = np.clip(left_arr * 0.55 + gray * 0.45, 0, 255) * 0.86
                comp.paste(Image.fromarray(left_muted.astype(np.uint8)), (0, 0))

                draw = ImageDraw.Draw(comp)
                draw.rectangle([split_x - 2, 0, split_x + 2, H], fill=RED)
                # Clean dark bottom gradient scrim for legible labels
                scrim = Image.new("RGBA", (W, 130), (0, 0, 0, 0))
                sd = ImageDraw.Draw(scrim)
                for y in range(130):
                    a = int(190 * (y / 130.0))
                    sd.line([(0, y), (W, y)], fill=(7, 7, 9, a))
                comp = comp.convert("RGBA")
                comp.alpha_composite(scrim, (0, H - 130))
                draw = ImageDraw.Draw(comp)
                # Top-left / Top-right pills
                draw.rounded_rectangle([32, 28, 224, 68], radius=20, fill=(14, 14, 18))
                draw.text((52, 37), "STATIC PHOTO", font=f_badge, fill=(210, 210, 220))
                draw.rounded_rectangle([split_x + 30, 28, split_x + 258, 68], radius=20, fill=RED)
                draw.text((split_x + 50, 37), "2.5D DEPTH FILM", font=f_badge, fill=WHITE)
                draw.text((34, H - 92), "Turn product photos into moving ads.", font=f_head, fill=WHITE)
                jpg = pil_to_jpg(comp, quality=92)
                if i == 34:
                    poster_jpg.write_bytes(jpg)
                yield jpg
            elif t < 7.8:
                u = ease_in_out((t - 2.8) / 5.0)
                moving = warp_frame(
                    shift_x=-26.0 + 62.0 * u,
                    shift_y=-10.0 + 22.0 * math.sin(u * math.pi),
                    zoom=1.02 + 0.085 * u,
                    light_pos=-0.85 + 1.7 * u,
                )
                comp = moving.convert("RGBA")
                scrim = Image.new("RGBA", (W, 196), (0, 0, 0, 0))
                sd = ImageDraw.Draw(scrim)
                for y in range(196):
                    a = int(218 * (y / 196.0))
                    sd.line([(0, y), (W, y)], fill=(7, 7, 9, a))
                comp.alpha_composite(scrim, (0, H - 196))
                draw = ImageDraw.Draw(comp)
                alpha_u = ease_out_cubic(min(1.0, (t - 2.8) / 0.45))
                y_off = int(18 * (1.0 - alpha_u))
                draw.text((48, H - 134 + y_off), "Photo to 2.5D Moving Film", font=f_head, fill=WHITE)
                draw.text((48, H - 78 + y_off), "3 to 5 photos in  |  16:9 + 9:16 out  |  From $35", font=f_sub, fill=(214, 214, 224))
                # Thin red progress indicator
                pw = int(W * (t / dur))
                draw.rectangle([0, H - 5, pw, H], fill=RED)
                yield pil_to_jpg(comp, quality=92)
            else:
                u = ease_out_cubic((t - 7.8) / 0.65)
                img = Image.new("RGB", (W, H), OBSIDIAN)
                # Subtle radial vermilion glow
                gx = np.exp(-(((nx) / 0.52) ** 2 + ((ny) / 0.58) ** 2))
                arr = np.zeros((H, W, 3), dtype=np.float32)
                arr[:, :, 0] = 7.0 + gx * 36.0
                arr[:, :, 1] = 7.0 + gx * 6.0
                arr[:, :, 2] = 9.0 + gx * 10.0
                img = Image.fromarray(arr.astype(np.uint8), "RGB")
                draw = ImageDraw.Draw(img)
                # Brand wordmark centered
                w1 = draw.textlength("IKARUS ", font=f_brand)
                w2 = draw.textlength("MOTION", font=f_brand)
                sx = (W - (w1 + w2)) * 0.5
                yy_txt = int(286 + 16 * (1.0 - u))
                draw.text((sx, yy_txt), "IKARUS ", font=f_brand, fill=WHITE)
                draw.text((sx + w1, yy_txt), "MOTION", font=f_brand, fill=RED)
                sub_txt = "Send 3 product photos  |  Free 8s preview first"
                sw_t = draw.textlength(sub_txt, font=f_sub)
                draw.text(((W - sw_t) * 0.5, yy_txt + 86), sub_txt, font=f_sub, fill=MUTED)
                draw.rectangle([int((W - 140) * 0.5), yy_txt + 132, int((W + 140) * 0.5), yy_txt + 136], fill=RED)
                yield pil_to_jpg(img, quality=92)

    encode_mjpeg_pipe(frames(), wav, out_mp4, n_frames)
    print(f"rendered {out_mp4} ({out_mp4.stat().st_size // 1024} KB)")


def render_demo_3hook_makeover(tmp: pathlib.Path) -> None:
    dur = 12.0
    n_frames = round(dur * FPS)
    out_mp4 = ASSETS / "demo_3hook_makeover.mp4"
    poster_jpg = ASSETS / "poster_3hook.jpg"
    wav = tmp / "a_3hook.wav"
    make_audio_wav(wav, dur, swoosh_times=[4.0, 8.0], chord_time=10.0, seed=23)

    html = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1280px; height: 720px; overflow: hidden;
    background: #070709; color: #FFFFFF;
    font-family: 'Liberation Sans', 'DejaVu Sans', sans-serif;
    -webkit-font-smoothing: antialiased;
  }
  .mono { font-family: 'DejaVu Sans Mono', monospace; }
  .scene {
    position: absolute; inset: 0; width: 1280px; height: 720px;
    display: none; padding: 54px 68px;
  }
  .scene.active { display: flex; flex-direction: column; justify-content: center; }
  .tag {
    position: absolute; top: 34px; left: 68px;
    font-size: 18px; font-weight: 700; letter-spacing: 0.08em;
    color: #FF5B6B; text-transform: uppercase;
  }
  .prog {
    position: absolute; left: 0; bottom: 0; height: 6px; background: #E61E32;
  }
  /* Hook 1: Split comparison */
  .split { display: grid; grid-template-columns: 1fr 1fr; gap: 28px; margin-top: 24px; }
  .card {
    border-radius: 18px; padding: 40px 36px; min-height: 360px;
    display: flex; flex-direction: column; justify-content: center;
  }
  .card.flat {
    background: #1C1C22; border: 1px solid rgba(255,255,255,0.12); color: #9A9AA6;
  }
  .card.live {
    background: #140D10; border: 2px solid #E61E32; color: #FFFFFF;
    box-shadow: 0 24px 60px rgba(230,30,50,0.22);
  }
  .card .lbl { font-size: 16px; font-weight: 700; letter-spacing: 0.07em; margin-bottom: 18px; text-transform: uppercase; }
  .card.live .lbl { color: #FF5B6B; }
  .card h2 { font-size: 40px; line-height: 1.12; margin-bottom: 16px; }
  .card p { font-size: 22px; line-height: 1.4; opacity: 0.85; }
  /* Hook 2: Counter + animated curve */
  .proof-grid { display: grid; grid-template-columns: 1.02fr 1fr; gap: 44px; align-items: center; margin-top: 16px; }
  .big-num { font-size: 92px; font-weight: 700; color: #E61E32; letter-spacing: -0.04em; line-height: 1.0; margin: 12px 0; }
  .proof-sub { font-size: 28px; color: #D4D4DE; line-height: 1.35; }
  .chart-box {
    background: #121217; border: 1px solid rgba(255,255,255,0.14); border-radius: 18px; padding: 26px;
  }
  /* Hook 3: Direct pain -> offer */
  .h3-title { font-size: 72px; font-weight: 700; letter-spacing: -0.035em; line-height: 1.06; max-width: 1020px; }
  .h3-accent { color: #E61E32; display: block; margin-top: 10px; }
  .h3-meta {
    margin-top: 38px; display: flex; gap: 22px; font-size: 24px; font-weight: 700; color: #E2E2EC;
  }
  .h3-pill {
    padding: 12px 24px; border-radius: 10px; background: #18181F; border: 1px solid rgba(255,255,255,0.16);
  }
  .h3-pill.red { background: #E61E32; border-color: #E61E32; color: #FFFFFF; }
</style></head>
<body>
  <div class="scene active" id="s1">
    <div class="tag mono">HOOK 1 OF 3  |  SPLIT-SCREEN CONTRAST</div>
    <div class="split">
      <div class="card flat" id="flatCard">
        <div class="lbl mono">Static Ad Post</div>
        <h2>We offer video services. DM for info.</h2>
        <p>Low contrast. No proof. Viewers scroll past in 0.8 seconds.</p>
      </div>
      <div class="card live" id="liveCard">
        <div class="lbl mono">Kinetic Launch Hook</div>
        <h2>Your offer in motion from frame zero.</h2>
        <p>Bold outcome, clear price, and proof before the first swipe.</p>
      </div>
    </div>
    <div style="margin-top:28px;font-size:24px;color:#A8A8B3;">Stop paying for ads that get ignored in the first 3 seconds.</div>
  </div>

  <div class="scene" id="s2">
    <div class="tag mono">HOOK 2 OF 3  |  LIVE NUMBER PROOF</div>
    <div class="proof-grid">
      <div>
        <div style="font-size:26px;color:#B8B8C6;font-weight:700;">Annual software spend saved</div>
        <div class="big-num mono" id="counter">$0</div>
        <div class="proof-sub">Real numbers hook busy founders faster than generic slogans.</div>
      </div>
      <div class="chart-box">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:14px;margin-bottom:10px;font-size:15px;" class="mono">
          <span style="display:flex;align-items:center;gap:8px;color:#FFFFFF;"><span style="width:14px;height:4px;background:#808090;border-radius:2px;display:inline-block;"></span>Per-seat SaaS ($2,688/yr)</span>
          <span style="display:flex;align-items:center;gap:8px;color:#FF5B6B;"><span style="width:14px;height:4px;background:#E61E32;border-radius:2px;display:inline-block;"></span>Owned ($0/mo)</span>
        </div>
        <svg viewBox="0 0 500 220" width="100%" height="220">
          <line x1="26" y1="196" x2="478" y2="196" stroke="rgba(255,255,255,0.18)" stroke-width="2"/>
          <line x1="26" y1="24" x2="26" y2="196" stroke="rgba(255,255,255,0.18)" stroke-width="2"/>
          <line x1="26" y1="110" x2="478" y2="110" stroke="rgba(255,255,255,0.08)" stroke-width="1" stroke-dasharray="6 6"/>
          <path id="curveGray" d="M26 182 L176 156 L326 112 L472 36" fill="none" stroke="#808090" stroke-width="5" stroke-linecap="round"/>
          <path id="curveRed" d="M26 188 L176 174 L326 174 L472 174" fill="none" stroke="#E61E32" stroke-width="6" stroke-linecap="round"/>
        </svg>
      </div>
    </div>
  </div>

  <div class="scene" id="s3" style="background: radial-gradient(640px circle at 24% 48%, rgba(230,30,50,0.22), #070709 68%);">
    <div class="tag mono">HOOK 3 OF 3  |  DIRECT PAIN CALLOUT</div>
    <h1 class="h3-title" id="h3Title">
      Still losing orders in chat?
      <span class="h3-accent" id="h3Sub">3 fresh ad hooks. Ready in 48h.</span>
    </h1>
    <div class="h3-meta mono" id="h3Meta">
      <div class="h3-pill red">3-Hook Makeover · $25</div>
      <div class="h3-pill">16:9 + 9:16</div>
      <div class="h3-pill">Free 8s preview</div>
    </div>
  </div>

  <div class="prog" id="prog" style="width:0%"></div>

  <script>
    window.renderAt = function(t) {
      const s1 = document.getElementById('s1');
      const s2 = document.getElementById('s2');
      const s3 = document.getElementById('s3');
      s1.classList.toggle('active', t < 4.0);
      s2.classList.toggle('active', t >= 4.0 && t < 8.0);
      s3.classList.toggle('active', t >= 8.0);
      document.getElementById('prog').style.width = Math.min(100, (t / 12.0) * 100).toFixed(2) + '%';

      const ease = (u) => 1 - Math.pow(1 - Math.max(0, Math.min(1, u)), 3);

      if (t < 4.0) {
        const u = ease(t / 0.65);
        document.getElementById('flatCard').style.transform = `translateY(${(1-u)*16}px)`;
        document.getElementById('liveCard').style.transform = `translateY(${(1-u)*28}px) scale(${0.96 + 0.04*u})`;
      } else if (t < 8.0) {
        const u = ease((t - 4.0) / 2.2);
        const val = Math.round(2688 * u);
        document.getElementById('counter').textContent = '$' + val.toLocaleString('en-US');
        const g = document.getElementById('curveGray');
        const r = document.getElementById('curveRed');
        g.setAttribute('stroke-dasharray', '520');
        g.setAttribute('stroke-dashoffset', String(Math.round(520 * (1 - u))));
        r.setAttribute('stroke-dasharray', '440');
        r.setAttribute('stroke-dashoffset', String(Math.round(440 * (1 - u))));
      } else {
        const u1 = ease((t - 8.0) / 0.55);
        const u2 = ease((t - 8.35) / 0.55);
        document.getElementById('h3Title').style.transform = `translateY(${(1-u1)*24}px)`;
        document.getElementById('h3Sub').style.opacity = String(0.25 + 0.75 * u1);
        document.getElementById('h3Meta').style.opacity = String(u2);
        document.getElementById('h3Meta').style.transform = `translateY(${(1-u2)*16}px)`;
      }
    };
    window.renderAt(0);
  </script>
</body></html>"""

    html_file = tmp / "three_hook.html"
    html_file.write_text(html, encoding="utf-8")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        page.goto(html_file.as_uri(), wait_until="load")

        def frames():
            for i in range(n_frames):
                t = i / FPS
                page.evaluate("t => window.renderAt(t)", t)
                jpg = page.screenshot(type="jpeg", quality=92)
                if i == 30:
                    poster_jpg.write_bytes(jpg)
                yield jpg

        encode_mjpeg_pipe(frames(), wav, out_mp4, n_frames)
        browser.close()
    print(f"rendered {out_mp4} ({out_mp4.stat().st_size // 1024} KB)")


def draw_b9_frame(t: float) -> Image.Image:
    """Style B9: Warm pure-white whiteboard, single-pen stroke-by-stroke stickman + card."""
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    # Subtle studio dot grid
    for y in range(28, H, 36):
        for x in range(28, W, 36):
            draw.point((x, y), fill=(224, 222, 214))

    f_tag = ImageFont.truetype(FONT_MONO, 20)
    f_cap = ImageFont.truetype(FONT_BOLD, 34)
    f_row = ImageFont.truetype(FONT_REG, 26)
    draw.text((54, 34), "STYLE B9  |  WHITEBOARD SKETCH", font=f_tag, fill=RED)

    # SerialPen queue: segments appear sequentially (never simultaneously)
    segments = [
        # Ground line
        ((150, 520), (1120, 520), (95, 95, 102), 4),
        # Stickman torso, legs, arms
        ((310, 315), (310, 445), INK, 6),
        ((310, 445), (262, 520), INK, 6),
        ((310, 445), (358, 520), INK, 6),
        ((310, 355), (258, 398), INK, 6),
        ((310, 355), (420, 330), INK, 6),
        # Card outline (4 edges)
        ((460, 210), (1040, 210), INK, 5),
        ((1040, 210), (1040, 465), INK, 5),
        ((1040, 465), (460, 465), INK, 5),
        ((460, 465), (460, 210), INK, 5),
    ]
    total_draw_t = 2.6
    seg_dur = total_draw_t / (len(segments) + 1.5)
    pen_pos = None

    # Head circle first
    head_u = max(0.0, min(1.0, t / (seg_dur * 1.5)))
    if head_u > 0.0:
        end_ang = -90 + 360 * head_u
        draw.arc([264, 224, 356, 316], start=-90, end=end_ang, fill=INK, width=6)
        if head_u < 1.0:
            rad = math.radians(end_ang)
            pen_pos = (310 + 46 * math.cos(rad), 270 + 46 * math.sin(rad))
        else:
            draw.ellipse([292, 256, 300, 264], fill=INK)
            draw.ellipse([320, 256, 328, 264], fill=INK)
            draw.arc([292, 268, 328, 294], start=15, end=165, fill=INK, width=4)

    for idx, (p0, p1, col, wd) in enumerate(segments):
        st = seg_dur * (1.5 + idx)
        u = max(0.0, min(1.0, (t - st) / seg_dur))
        if u <= 0.0:
            break
        px = p0[0] + (p1[0] - p0[0]) * u
        py = p0[1] + (p1[1] - p0[1]) * u
        draw.line([p0, (px, py)], fill=col, width=wd)
        if u < 1.0:
            pen_pos = (px, py)

    # Checklist items reveal after box finishes
    items = ["One clear hook in 3 seconds", "Natural Bangla or English voice", "Zero image-API cost per video"]
    for idx, txt in enumerate(items):
        if t > 2.2 + idx * 0.35:
            iy = 262 + idx * 62
            # Checkmark
            draw.line([(500, iy + 14), (512, iy + 26), (532, iy + 4)], fill=RED, width=5)
            draw.text((554, iy), txt, font=f_row, fill=INK)

    # Active pen dot cursor
    if pen_pos is not None:
        x, y = pen_pos
        draw.ellipse([x - 7, y - 7, x + 7, y + 7], fill=RED)

    cap = "Simple stories people finish watching."
    cw = draw.textlength(cap, font=f_cap)
    draw.text(((W - cw) * 0.5, 594), cap, font=f_cap, fill=INK)
    pw = int(W * (t / 12.0))
    draw.rectangle([0, H - 6, pw, H], fill=RED)
    return img


def draw_b7_frame(t_local: float, t_global: float) -> Image.Image:
    """Style B7: Pure 160x90 integer pixel canvas upscaled 8x NEAREST."""
    pw, ph = 160, 90
    cv = Image.new("RGB", (pw, ph), (19, 21, 34))
    d = ImageDraw.Draw(cv)

    # Night room floor & wall bands
    d.rectangle([0, 0, pw, 62], fill=(24, 29, 48))
    d.rectangle([0, 62, pw, ph], fill=(38, 30, 32))
    d.line([(0, 62), (pw, 62)], fill=(70, 58, 62), width=1)

    # Window with twinkling pixel stars
    d.rectangle([16, 12, 54, 42], fill=(10, 14, 28), outline=(92, 102, 128))
    for sx, sy, phs in [(24, 19, 0.0), (42, 24, 1.4), (33, 31, 2.7), (47, 16, 3.8)]:
        if math.sin(t_local * 4.0 + phs) > -0.2:
            cv.putpixel((sx, sy), (248, 244, 200))
    # Crescent moon pixels
    d.rectangle([28, 17, 34, 23], fill=(252, 246, 210))
    d.rectangle([30, 18, 34, 22], fill=(10, 14, 28))

    # Desk + glowing lamp
    d.rectangle([92, 48, 144, 52], fill=(106, 74, 52))
    d.rectangle([96, 52, 99, 62], fill=(74, 52, 38))
    d.rectangle([137, 52, 140, 62], fill=(74, 52, 38))
    d.rectangle([126, 38, 134, 48], fill=(224, 62, 72))
    d.rectangle([129, 44, 131, 48], fill=(220, 220, 230))
    # Subtle stepped light cone
    glow = int(8 + 6 * math.sin(t_local * 3.0))
    d.rectangle([108, 48, 126, 48], fill=(255, 220, 140))
    for gy in range(44, 48):
        cv.putpixel((124 - (gy - 44), gy), (min(255, 65 + glow), 58, 52))

    # White stickman character walking then stopping
    bob = 1 if int(t_local * 5) % 2 == 0 else 0
    walk = min(1.0, t_local / 1.8)
    cx = int(34 + 42 * walk)
    # Head
    d.rectangle([cx - 3, 35 + bob, cx + 3, 41 + bob], fill=(250, 250, 252))
    cv.putpixel((cx + 2, 37 + bob), (20, 22, 32))
    # Body & limbs
    d.line([(cx, 42 + bob), (cx, 53 + bob)], fill=(250, 250, 252), width=2)
    leg_off = 3 if (walk < 1.0 and int(t_local * 6) % 2 == 0) else 2
    d.line([(cx, 53 + bob), (cx - leg_off, 61)], fill=(250, 250, 252), width=1)
    d.line([(cx, 53 + bob), (cx + leg_off, 61)], fill=(250, 250, 252), width=1)
    # Reaching arm
    d.line([(cx, 45 + bob), (cx + 8, 46 + bob)], fill=(250, 250, 252), width=1)

    # Pixel dialog bar bottom
    d.rectangle([10, 68, 150, 84], fill=(12, 14, 22), outline=(230, 30, 50))
    # Blinking bitmap cursor
    if int(t_local * 4) % 2 == 0:
        d.rectangle([140, 74, 144, 79], fill=(230, 30, 50))

    # Upscale strictly with NEAREST (zero blur!)
    big = cv.resize((W, H), Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(big)
    f_tag = ImageFont.truetype(FONT_MONO, 20)
    f_cap = ImageFont.truetype(FONT_MONO, 28)
    draw.text((54, 34), "STYLE B7  |  PIXEL THEATER", font=f_tag, fill=(255, 91, 107))
    full_line = "ONE SMALL CHOICE CHANGES EVERYTHING."
    chars = max(1, int(len(full_line) * min(1.0, t_local / 2.6)))
    draw.text((112, 594), full_line[:chars], font=f_cap, fill=WHITE)
    pw_bar = int(W * (t_global / 12.0))
    draw.rectangle([0, H - 6, pw_bar, H], fill=RED)
    return big


def draw_b3_frame(t_local: float, t_global: float) -> Image.Image:
    """Style B3: Retro TV CRT signal with phosphor bloom, RGB aberration, and scanlines."""
    base = Image.new("RGB", (W, H), (4, 6, 8))
    d = ImageDraw.Draw(base)
    f_tag = ImageFont.truetype(FONT_MONO, 20)
    f_big = ImageFont.truetype(FONT_BOLD, 56)
    f_sub = ImageFont.truetype(FONT_MONO, 26)

    # Subtle glowing floor horizon
    d.line([(160, 500), (1120, 500)], fill=(195, 208, 224), width=3)

    # Rounded luminous white silhouette figure
    pulse = math.sin(t_local * 3.0) * 4.0
    cx, cy = 440, int(350 + pulse)
    d.ellipse([cx - 38, cy - 110, cx + 38, cy - 34], fill=(242, 246, 255))
    d.rounded_rectangle([cx - 34, cy - 28, cx + 34, cy + 78], radius=24, fill=(236, 242, 252))
    d.rounded_rectangle([cx - 28, cy + 74, cx - 6, cy + 150], radius=10, fill=(224, 232, 246))
    d.rounded_rectangle([cx + 6, cy + 74, cx + 28, cy + 150], radius=10, fill=(224, 232, 246))

    # Signal wave rings radiating from retro TV icon on right
    tx, ty = 780, 320
    d.rounded_rectangle([tx - 95, ty - 70, tx + 95, ty + 70], radius=18, outline=(240, 245, 255), width=6)
    for r_i in range(3):
        prog = (t_local * 0.9 + r_i * 0.33) % 1.0
        rr = 32 + int(prog * 95)
        shade = int(235 * (1.0 - prog))
        d.ellipse([tx - rr, ty - rr, tx + rr, ty + rr], outline=(shade, shade, min(255, shade + 20)), width=3)
    # Signal dot inside screen
    d.ellipse([tx - 10, ty - 10, tx + 10, ty + 10], fill=(255, 80, 96))

    d.text((54, 34), "STYLE B3  |  RETRO TV SIGNAL", font=f_tag, fill=(255, 91, 107))
    msg = "3 Shorts Styles. $0 Image API."
    mw = d.textlength(msg, font=f_big)
    d.text(((W - mw) * 0.5, 535), msg, font=f_big, fill=(246, 248, 255))
    sub = "B9 Whiteboard  |  B7 Pixel  |  B3 Retro TV  |  $35 single / $120 mo"
    sw = d.textlength(sub, font=f_sub)
    d.text(((W - sw) * 0.5, 616), sub, font=f_sub, fill=(195, 200, 214))

    # Per-channel RGB horizontal chromatic aberration (B left, R right)
    r, g, b = base.split()
    r = ImageChops.offset(r, 2, 0)
    b = ImageChops.offset(b, -2, 0)
    aberr = Image.merge("RGB", (r, g, b))

    # Subtle dual-radius phosphor bloom
    bloom = aberr.filter(ImageFilter.GaussianBlur(radius=9))
    comp_arr = np.asarray(aberr, dtype=np.float32) + np.asarray(bloom, dtype=np.float32) * 0.42
    # Horizontal 2px CRT scanlines
    comp_arr[1::4, :, :] *= 0.78
    comp_arr[2::4, :, :] *= 0.88
    comp = Image.fromarray(np.clip(comp_arr, 0, 255).astype(np.uint8), "RGB")

    # Progress bar
    dd = ImageDraw.Draw(comp)
    dd.rectangle([0, H - 6, int(W * (t_global / 12.0)), H], fill=RED)
    return comp


def render_demo_shorts_styles(tmp: pathlib.Path) -> None:
    dur = 12.0
    n_frames = round(dur * FPS)
    out_mp4 = ASSETS / "demo_shorts_styles.mp4"
    poster_jpg = ASSETS / "poster_shorts_styles.jpg"
    wav = tmp / "a_shorts.wav"
    make_audio_wav(wav, dur, swoosh_times=[4.0, 8.0], chord_time=10.2, seed=41)

    def frames():
        for i in range(n_frames):
            t = i / FPS
            if t < 4.0:
                img = draw_b9_frame(t)
            elif t < 8.0:
                img = draw_b7_frame(t - 4.0, t)
            else:
                img = draw_b3_frame(t - 8.0, t)
            jpg = pil_to_jpg(img, quality=92)
            if i == 180:  # crisp B7 Pixel frame as striking visual poster? Wait: compose 3-panel poster separately!
                pass
            yield jpg

    # Build a crisp 3-strip triptych poster showing ALL 3 styles at once (B9 | B7 | B3)!
    p_b9 = draw_b9_frame(3.4)
    p_b7 = draw_b7_frame(2.4, 6.4)
    p_b3 = draw_b3_frame(2.2, 10.2)
    poster = Image.new("RGB", (W, H), OBSIDIAN)
    sw = W // 3
    for idx, src in enumerate([p_b9, p_b7, p_b3]):
        # Center crop 1/3 width from each high-res frame
        cx0 = (W - sw) // 2
        if idx == 0:
            crop = src.crop((140, 0, 140 + sw, H))
        elif idx == 1:
            crop = src.crop((cx0, 0, cx0 + sw, H))
        else:
            crop = src.crop((cx0, 0, cx0 + sw, H))
        poster.paste(crop, (idx * sw, 0))
    pd = ImageDraw.Draw(poster)
    pd.rectangle([sw - 2, 0, sw + 2, H], fill=RED)
    pd.rectangle([sw * 2 - 2, 0, sw * 2 + 2, H], fill=RED)
    # Dark scrim bottom strip for crisp readable poster caption
    scrim = Image.new("RGBA", (W, 130), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    for y in range(130):
        sd.line([(0, y), (W, y)], fill=(7, 7, 9, int(225 * (y / 130.0))))
    poster_rgba = poster.convert("RGBA")
    poster_rgba.alpha_composite(scrim, (0, H - 130))
    pd = ImageDraw.Draw(poster_rgba)
    f_lbl = ImageFont.truetype(FONT_MONO, 20)
    f_ttl = ImageFont.truetype(FONT_BOLD, 38)
    for idx, lbl in enumerate(["B9 WHITEBOARD", "B7 PIXEL", "B3 RETRO TV"]):
        pd.rounded_rectangle([idx * sw + 22, 26, idx * sw + 230, 66], radius=18, fill=(12, 12, 16))
        pd.text((idx * sw + 40, 35), lbl, font=f_lbl, fill=WHITE)
    pd.text((34, H - 72), "3 Pure-Code Shorts Styles  |  $35 single / $120 mo", font=f_ttl, fill=WHITE)
    poster_jpg.write_bytes(pil_to_jpg(poster_rgba, quality=92))

    encode_mjpeg_pipe(frames(), wav, out_mp4, n_frames)
    print(f"rendered {out_mp4} ({out_mp4.stat().st_size // 1024} KB)")


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="ikarus_cat_") as td:
        tmp = pathlib.Path(td)
        render_demo_photo_to_25d(tmp)
        render_demo_3hook_makeover(tmp)
        render_demo_shorts_styles(tmp)
    print("ALL 3 CATALOGUE DEMOS DONE.")


if __name__ == "__main__":
    main()
