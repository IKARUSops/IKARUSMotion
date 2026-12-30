#!/usr/bin/env python3
"""Render a polished Talking-Head video using FFmpeg transforms + Chromium HarfBuzz alpha overlays.

Example:
  python3 templates/talking_head/render.py \
    --input raw.mp4 \
    --plan templates/talking_head/sample_plan.json \
    --output docs/assets/demo_talking_head.mp4 \
    --poster docs/assets/poster_talking_head.jpg \
    --qc-sheet /tmp/th_build/qc_sheet.jpg \
    --enhance low
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from templates.talking_head.ingest import (
    SR,
    build_master_audio,
    normalize_clips,
    probe_media,
    track_face,
)
from templates.talking_head.schema import (
    TalkingHeadPlan,
    aspect_resolution,
    run_plan_gate,
)

HERE = pathlib.Path(__file__).resolve().parent
OVERLAY_HTML = HERE / "overlay.html"


def find_chrome_executable() -> str | None:
    """Auto-discover Chrome on Linux or Windows; return None to fall back to Playwright Chromium."""
    candidates = [
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for cand in candidates:
        if cand and pathlib.Path(cand).exists():
            return str(cand)
    return None


def ease_in_out_cubic(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 4 * u * u * u if u < 0.5 else 1 - ((-2 * u + 2) ** 3) / 2


def transform_base_frame(
    arr: np.ndarray,
    t: float,
    plan: TalkingHeadPlan,
    face_track,
    width: int,
    height: int,
) -> np.ndarray:
    """Apply smooth eased speaker side-framing, face-centered zoom, or split-compare grade."""
    segs = plan.segments
    seg_idx = 0
    for i, s in enumerate(segs):
        if s.start <= t < s.end:
            seg_idx = i
            break
    else:
        seg_idx = len(segs) - 1
    seg = segs[seg_idx]
    prev_seg = segs[seg_idx - 1] if seg_idx > 0 else seg

    trans = 0.36
    u = ease_in_out_cubic((t - seg.start) / trans) if seg_idx > 0 else 1.0

    def target_params(layout: str) -> tuple[float, float, float]:
        # returns (zoom, shift_x_px, shift_y_px)
        box = face_track.at(t)
        if layout == "side_left_card":
            # Speaker sits cleanly centered in left 52% half (center x = 0.26 * W)
            return 1.04, (0.26 - box.cx) * width, 0.0
        if layout == "side_right_card":
            # Speaker sits cleanly centered in right 52% half (center x = 0.74 * W)
            return 1.04, (0.74 - box.cx) * width, 0.0
        if layout == "punch_zoom_keyword":
            # Smooth 1.24x punch-in anchored to face eyes
            return 1.24, (0.50 - box.cx) * width * 0.65, (0.36 - box.cy) * height * 0.55
        return 1.0, 0.0, 0.0

    z0, sx0, sy0 = target_params(prev_seg.layout)
    z1, sx1, sy1 = target_params(seg.layout)
    zoom = z0 + (z1 - z0) * u
    shift_x = sx0 + (sx1 - sx0) * u
    shift_y = sy0 + (sy1 - sy0) * u

    img = Image.fromarray(arr, mode="RGB")
    if abs(zoom - 1.0) > 1e-3:
        nw = int(round(width * zoom))
        nh = int(round(height * zoom))
        scaled = img.resize((nw, nh), Image.Resampling.BILINEAR)
        # Paste onto dark obsidian canvas at centered+shifted position
        canvas = Image.new("RGB", (width, height), (7, 7, 9))
        px = int(round((width - nw) * 0.5 + shift_x))
        py = int(round((height - nh) * 0.5 + shift_y))
        canvas.paste(scaled, (px, py))
        out_arr = np.asarray(canvas, dtype=np.float32)
    else:
        out_arr = arr.astype(np.float32)

    if seg.layout == "split_compare":
        # Left 50%: flatter raw phone look; Right 50%: subtle studio contrast & warmth
        mid = width // 2
        left = out_arr[:, :mid, :]
        gray = left.mean(axis=2, keepdims=True)
        out_arr[:, :mid, :] = np.clip((left * 0.52 + gray * 0.48) * 0.84, 0, 255)
        right = out_arr[:, mid:, :]
        out_arr[:, mid:, :] = np.clip((right - 128.0) * 1.06 + 130.0, 0, 255)

    return np.clip(out_arr, 0, 255).astype(np.uint8)


def run_file_gate(out_mp4: pathlib.Path, expected_dur: float, segs, qc_sheet: pathlib.Path | None, qc_json: pathlib.Path) -> dict:
    """Hard post-render File Gate: checks A/V parity, audio levels, and builds 6-panel contact sheet."""
    info = probe_media(out_mp4)
    v_dur = info["duration"]
    a_dur = info["audio_duration"]
    av_diff = abs(v_dur - a_dur)
    dur_err = abs(v_dur - expected_dur)

    vol = subprocess.run(
        ["ffmpeg", "-i", str(out_mp4), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=False,
    )
    m_mean = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", vol.stderr)
    m_max = re.search(r"max_volume:\s*([-\d.]+)\s*dB", vol.stderr)
    mean_db = float(m_mean.group(1)) if m_mean else -99.0
    max_db = float(m_max.group(1)) if m_max else -99.0

    issues = []
    if not info["has_audio"]:
        issues.append("Output missing audio stream.")
    if av_diff > 0.05:
        issues.append(f"A/V duration mismatch: video={v_dur:.3f}s audio={a_dur:.3f}s diff={av_diff:.3f}s")
    if dur_err > 0.10:
        issues.append(f"Output duration {v_dur:.3f}s differs from expected {expected_dur:.3f}s")
    if mean_db < -40.0:
        issues.append(f"Audio is near-silent (mean_volume={mean_db:.1f} dB)")
    if max_db > -0.2:
        issues.append(f"Audio peak too hot / clipping risk (max_volume={max_db:.1f} dB)")

    if qc_sheet is not None:
        qc_sheet.parent.mkdir(parents=True, exist_ok=True)
        sample_times = [round((s.start + s.end) * 0.5, 3) for s in segs[:6]]
        thumbs = []
        with tempfile.TemporaryDirectory() as td:
            for i, st in enumerate(sample_times):
                tp = pathlib.Path(td) / f"f{i}.jpg"
                subprocess.run(
                    ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(st), "-i", str(out_mp4), "-frames:v", "1", str(tp)],
                    check=True,
                )
                im = Image.open(tp).convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)
                dr = ImageDraw.Draw(im)
                dr.rectangle([8, 8, 132, 34], fill=(7, 7, 9))
                dr.text((16, 14), f"t={st:.1f}s", fill=(255, 255, 255))
                thumbs.append(im)
        cols = 3
        rows = max(1, math.ceil(len(thumbs) / cols))
        sheet = Image.new("RGB", (cols * 640, rows * 360), (7, 7, 9))
        for i, im in enumerate(thumbs):
            sheet.paste(im, ((i % cols) * 640, (i // cols) * 360))
        sheet.save(qc_sheet, format="JPEG", quality=92)

    report = {
        "status": "ship" if not issues else "failed",
        "video": str(out_mp4),
        "video_duration": round(v_dur, 6),
        "audio_duration": round(a_dur, 6),
        "av_diff_sec": round(av_diff, 6),
        "mean_volume_db": mean_db,
        "max_volume_db": max_db,
        "issues": issues,
        "qc_sheet": str(qc_sheet) if qc_sheet else None,
    }
    qc_json.parent.mkdir(parents=True, exist_ok=True)
    qc_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="RenderTalking-Head video with FFmpeg + Chromium HarfBuzz overlays")
    ap.add_argument("--input", nargs="+", required=True, help="One or more raw talking-head video clips")
    ap.add_argument("--plan", required=True, help="Path to EDL JSON plan")
    ap.add_argument("--output", required=True, help="Output MP4 path")
    ap.add_argument("--poster", default=None, help="Optional poster JPEG path")
    ap.add_argument("--poster-time", type=float, default=1.2, help="Timestamp (sec) for poster extraction")
    ap.add_argument("--qc-sheet", default=None, help="Optional 6-panel contact sheet JPEG path")
    ap.add_argument("--qc-json", default=None, help="Optional QC JSON report path")
    ap.add_argument("--enhance", choices=["off", "low", "medium"], default=None)
    ap.add_argument("--no-music", action="store_true", help="Skip synthesized groove music bed")
    args = ap.parse_args()

    t0 = time.time()
    inputs = [pathlib.Path(p).resolve() for p in args.input]
    plan_path = pathlib.Path(args.plan).resolve()
    out_mp4 = pathlib.Path(args.output).resolve()
    poster_path = pathlib.Path(args.poster).resolve() if args.poster else None
    qc_sheet = pathlib.Path(args.qc_sheet).resolve() if args.qc_sheet else None
    qc_json = pathlib.Path(args.qc_json).resolve() if args.qc_json else out_mp4.with_suffix(".qc.json")

    plan = TalkingHeadPlan.model_validate_json(plan_path.read_text(encoding="utf-8"))
    width, height = aspect_resolution(plan.aspect)
    fps = plan.fps
    enhance = args.enhance if args.enhance is not None else plan.enhance

    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td)
        norm_mp4 = tmp / "normalized.mp4"
        print(f"[1/5] Normalizing {len(inputs)} clip(s) -> {width}x{height}@{fps} (enhance={enhance})...")
        media_info = normalize_clips(inputs, norm_mp4, width=width, height=height, fps=fps, enhance=enhance)

        print("[2/5] Tracking speaker face bounds...")
        face_track = track_face(norm_mp4, duration=media_info["duration"])

        ok, errors, warnings, plan = run_plan_gate(plan, media_info["duration"], face_track)
        for w in warnings:
            print(f"  WARN: {w}")
        if not ok:
            print("PLAN GATE FAILED:", file=sys.stderr)
            for e in errors:
                print(f"  - {e}", file=sys.stderr)
            sys.exit(1)
        print(f"[3/5] Plan Gate PASSED ({len(plan.segments)} segments, {len(plan.captions)} captions, {plan.duration:.2f}s).")

        dur = plan.duration
        n_frames = round(dur * fps)
        swoosh_times = [s.start for s in plan.segments if s.start > 0.2 and s.sfx == "swoosh"]
        chord_time = max(0.5, dur - 2.4)
        master_wav = tmp / "master_audio.wav"
        a_meta = build_master_audio(
            src_media=norm_mp4,
            out_wav=master_wav,
            dur=dur,
            swoosh_times=swoosh_times,
            chord_time=chord_time,
            music_bed=not args.no_music,
        )
        print(
            f"[4/5] Audio mastered ({a_meta['samples']} samples, {a_meta['duration']:.3f}s, "
            f"speech={a_meta['speech_detected']}). Rendering {n_frames} frames..."
        )

        # Decode normalized clip frames sequentially from FFmpeg rawvideo pipe
        dec_cmd = [
            "ffmpeg", "-v", "error",
            "-i", str(norm_mp4),
            "-vf", f"scale={width}:{height},fps={fps}",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-frames:v", str(n_frames),
            "pipe:1",
        ]
        dec_proc = subprocess.Popen(dec_cmd, stdout=subprocess.PIPE)
        assert dec_proc.stdout is not None

        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        enc_cmd = [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
            "-i", str(master_wav),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
            "-r", str(fps), "-frames:v", str(n_frames),
            "-c:a", "aac", "-b:a", "128k", "-ar", str(SR),
            "-movflags", "+faststart",
            str(out_mp4),
        ]
        enc_proc = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE)
        assert enc_proc.stdin is not None

        frame_bytes_len = width * height * 3
        last_arr = np.zeros((height, width, 3), dtype=np.uint8)
        poster_frame_idx = max(0, min(n_frames - 1, round(args.poster_time * fps)))

        chrome_exe = find_chrome_executable()
        launch_kwargs = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
        if chrome_exe:
            launch_kwargs["executable_path"] = chrome_exe

        from io import BytesIO

        with sync_playwright() as p:
            browser = p.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto(OVERLAY_HTML.as_uri(), wait_until="load")
            page.evaluate("([pl, w, h]) => window.initPlan(pl, w, h)", [plan.model_dump(), width, height])

            try:
                for i in range(n_frames):
                    raw = dec_proc.stdout.read(frame_bytes_len)
                    if len(raw) == frame_bytes_len:
                        arr = np.frombuffer(raw, dtype=np.uint8).reshape((height, width, 3))
                        last_arr = arr
                    else:
                        arr = last_arr
                    t = i / fps
                    base_arr = transform_base_frame(arr, t, plan, face_track, width, height)
                    page.evaluate("t => window.renderAt(t)", t)
                    png_bytes = page.screenshot(type="png", omit_background=True, timeout=15000)

                    ov_img = Image.open(BytesIO(png_bytes)).convert("RGBA")
                    comp = Image.fromarray(base_arr, mode="RGB").convert("RGBA")
                    comp.alpha_composite(ov_img)
                    buf = BytesIO()
                    comp.convert("RGB").save(buf, format="JPEG", quality=92)
                    jpg = buf.getvalue()
                    enc_proc.stdin.write(jpg)

                    if poster_path is not None and i == poster_frame_idx:
                        poster_path.parent.mkdir(parents=True, exist_ok=True)
                        poster_path.write_bytes(jpg)
                    if (i + 1) % 60 == 0 or i == n_frames - 1:
                        print(f"  frame {i + 1}/{n_frames} ({time.time() - t0:.1f}s)")
            finally:
                dec_proc.stdout.close()
                enc_proc.stdin.close()
                browser.close()

        dec_rc = dec_proc.wait()
        enc_rc = enc_proc.wait()
        if enc_rc != 0:
            raise RuntimeError(f"FFmpeg encode failed (rc={enc_rc}, dec_rc={dec_rc})")

    print("[5/5] Running post-render File Gate...")
    report = run_file_gate(out_mp4, expected_dur=dur, segs=plan.segments, qc_sheet=qc_sheet, qc_json=qc_json)
    print(json.dumps(report, indent=2))
    if report["status"] != "ship":
        sys.exit(1)
    print(f"DONE in {time.time() - t0:.1f}s -> {out_mp4}")


if __name__ == "__main__":
    main()
