#!/usr/bin/env python3
"""Harness-engineered Talking-Head renderer: cached stages, Plan/File gates, Storyboard, broll spotlight & NLE export.

Examples:
  # Fast shift-left validation + 0-100 rubric score (no FFmpeg/Playwright render):
  python3 templates/talking_head/render.py --input raw.mp4 --plan plan.json --validate-only

  # 2-second pre-render storyboard gate:
  python3 templates/talking_head/render.py --input raw.mp4 --plan plan.json --storyboard out/storyboard.jpg

  # Full render + editable DaVinci Resolve Free / Premiere Pro bundle:
  python3 templates/talking_head/render.py --input raw.mp4 --plan plan.json --output out/final.mp4 --export-nle out/nle/
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
from io import BytesIO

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
    sha256_file,
    track_face,
)
from templates.talking_head.nle_export import export_nle_bundle
from templates.talking_head.schema import (
    THEME_PALETTES,
    FaceTrack,
    TalkingHeadPlan,
    aspect_resolution,
    evaluate_plan,
    run_plan_gate_structured,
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


def _hash_dict(obj: dict) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def _atomic_write_text(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def _atomic_write_bytes(path: pathlib.Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _ffmpeg_version() -> str:
    try:
        out = subprocess.check_output(["ffmpeg", "-version"], text=True, stderr=subprocess.DEVNULL)
        return out.splitlines()[0].strip()
    except Exception:
        return "unknown"


def ease_in_out_cubic(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 4 * u * u * u if u < 0.5 else 1 - ((-2 * u + 2) ** 3) / 2


def _load_broll_image(raw_path: str, width: int, height: int, cache: dict[str, Image.Image]) -> Image.Image | None:
    if not raw_path:
        return None
    if raw_path in cache:
        return cache[raw_path]
    p = pathlib.Path(raw_path)
    if not p.is_absolute():
        p = (REPO_ROOT / p).resolve()
    if not p.exists():
        return None
    im = Image.open(p).convert("RGB")
    # Overscan 1.08x so Ken Burns zoom stays crisp without border edges
    sw, sh = int(round(width * 1.08)), int(round(height * 1.08))
    ratio = max(sw / im.width, sh / im.height)
    nw, nh = int(round(im.width * ratio)), int(round(im.height * ratio))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    ox, oy = (nw - sw) // 2, (nh - sh) // 2
    cropped = resized.crop((ox, oy, ox + sw, oy + sh))
    cache[raw_path] = cropped
    return cropped


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return (7, 7, 9)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def transform_base_frame(
    arr: np.ndarray,
    t: float,
    plan: TalkingHeadPlan,
    face_track: FaceTrack,
    width: int,
    height: int,
    broll_cache: dict[str, Image.Image] | None = None,
) -> np.ndarray:
    """Apply smooth eased side-framing, zoom variety ladder, split-compare grade, framed speaker, or corner/broll proof."""
    segs = plan.segments
    seg_idx = len(segs) - 1
    for i, s in enumerate(segs):
        if s.start <= t < s.end:
            seg_idx = i
            break
    seg = segs[seg_idx]
    prev_seg = segs[seg_idx - 1] if seg_idx > 0 else seg

    # Real B-roll cutaway with subtle Ken Burns zoom & optional darkened spotlight rect
    if seg.layout == "broll_cutaway" and seg.broll_path and broll_cache is not None:
        bimg = _load_broll_image(seg.broll_path, width, height, broll_cache)
        if bimg is not None:
            seg_dur = max(0.2, seg.end - seg.start)
            u_b = max(0.0, min(1.0, (t - seg.start) / seg_dur))
            zoom = 1.0 + 0.06 * u_b
            cw = int(round(width / zoom * 1.08))
            ch = int(round(height / zoom * 1.08))
            cx0 = (bimg.width - cw) // 2
            cy0 = (bimg.height - ch) // 2
            frame = bimg.crop((cx0, cy0, cx0 + cw, cy0 + ch)).resize((width, height), Image.Resampling.BILINEAR)
            f_arr = np.asarray(frame, dtype=np.float32)
            if seg.broll_focus and len(seg.broll_focus) == 4:
                x0, y0, x1, y1 = seg.broll_focus
                mask = np.full((height, width, 1), 0.34, dtype=np.float32)
                mask[int(y0 * height) : int(y1 * height), int(x0 * width) : int(x1 * width), :] = 1.0
                f_arr *= mask
            return np.clip(f_arr, 0, 255).astype(np.uint8)

    trans = 0.36
    u = ease_in_out_cubic((t - seg.start) / trans) if seg_idx > 0 else 1.0

    def target_params(s) -> tuple[float, float, float]:
        box = face_track.at(t)
        if s.layout == "side_left_card":
            z = s.zoom_level if s.zoom_level is not None else 1.04
            return z, (0.26 - box.cx) * width, 0.0
        if s.layout == "side_right_card":
            z = s.zoom_level if s.zoom_level is not None else 1.04
            return z, (0.74 - box.cx) * width, 0.0
        if s.layout == "punch_zoom_keyword":
            z = s.zoom_level if s.zoom_level is not None else 1.24
            return z, (0.50 - box.cx) * width * 0.65, (0.36 - box.cy) * height * 0.55
        if s.zoom_level is not None and s.zoom_level > 1.01:
            return s.zoom_level, (0.50 - box.cx) * width * 0.5, (0.36 - box.cy) * height * 0.4
        return 1.0, 0.0, 0.0

    z0, sx0, sy0 = target_params(prev_seg)
    z1, sx1, sy1 = target_params(seg)
    zoom = z0 + (z1 - z0) * u
    shift_x = sx0 + (sx1 - sx0) * u
    shift_y = sy0 + (sy1 - sy0) * u

    pal = THEME_PALETTES.get(plan.theme, THEME_PALETTES["obsidian_red"])
    bg_rgb = _hex_to_rgb(plan.brand.get("bg", pal["bg"]))

    img = Image.fromarray(arr, mode="RGB")
    if abs(zoom - 1.0) > 1e-3:
        nw = int(round(width * zoom))
        nh = int(round(height * zoom))
        scaled = img.resize((nw, nh), Image.Resampling.BILINEAR)
        canvas = Image.new("RGB", (width, height), bg_rgb)
        px = int(round((width - nw) * 0.5 + shift_x))
        py = int(round((height - nh) * 0.5 + shift_y))
        canvas.paste(scaled, (px, py))
        out_arr = np.asarray(canvas, dtype=np.float32)
    else:
        out_arr = arr.astype(np.float32)

    # Rounded framed speaker viewport matching overlay.html #speakerFrame border
    if plan.framed_speaker and seg.layout in ("side_left_card", "side_right_card"):
        pad_x = int(round(width * 0.025))
        pad_y = int(round(height * 0.06))
        panel_w = int(round(width * 0.50))
        x0 = pad_x if seg.layout == "side_left_card" else int(round(width * 0.50)) + pad_x
        y0 = pad_y
        fw = panel_w - pad_x * 2
        fh = height - pad_y * 2
        # Center crop around tracked speaker face for crisp portrait framing inside card
        bg_canvas = Image.new("RGB", (width, height), bg_rgb)
        box = face_track.at(t)
        crop_aspect = fw / max(1, fh)
        src_aspect = width / max(1, height)
        if src_aspect > crop_aspect:
            cw = int(round(height * crop_aspect))
            ch = height
            cx = max(0, min(width - cw, int(round(box.cx * width - cw * 0.5))))
            cy = 0
        else:
            cw = width
            ch = int(round(width / crop_aspect))
            cx = 0
            cy = max(0, min(height - ch, int(round(box.cy * height - ch * 0.42))))
        speaker_crop = Image.fromarray(arr, mode="RGB").crop((cx, cy, cx + cw, cy + ch)).resize((fw, fh), Image.Resampling.BILINEAR)
        mask = Image.new("L", (fw, fh), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, fw - 1, fh - 1], radius=22, fill=255)
        bg_canvas.paste(speaker_crop, (x0, y0), mask)
        out_arr = np.asarray(bg_canvas, dtype=np.float32)

    # Floating rounded corner photo card (pairs with overlay.html #cornerCard.has-photo label)
    if seg.layout == "corner_image" and seg.broll_path and broll_cache is not None:
        cw_card, ch_card = 390, 224
        bimg = _load_broll_image(seg.broll_path, cw_card, ch_card, broll_cache)
        if bimg is not None:
            card_img = bimg.crop((0, 0, cw_card, ch_card)) if (bimg.width >= cw_card and bimg.height >= ch_card) else bimg.resize((cw_card, ch_card), Image.Resampling.BILINEAR)
            if card_img.size != (cw_card, ch_card):
                card_img = card_img.resize((cw_card, ch_card), Image.Resampling.BILINEAR)
            base_im = Image.fromarray(np.clip(out_arr, 0, 255).astype(np.uint8), mode="RGB")
            cmask = Image.new("L", (cw_card, ch_card), 0)
            ImageDraw.Draw(cmask).rounded_rectangle([0, 0, cw_card - 1, ch_card - 1], radius=16, fill=255)
            ox = max(16, width - cw_card - 36)
            oy = 112 if height == 720 else max(16, height - ch_card - 396)
            base_im.paste(card_img, (ox, oy), cmask)
            ImageDraw.Draw(base_im).rounded_rectangle(
                [ox, oy, ox + cw_card - 1, oy + ch_card - 1],
                radius=16,
                outline=(230, 30, 50),
                width=2,
            )
            out_arr = np.asarray(base_im, dtype=np.float32)
        else:
            warn_key = f"__warned_missing_{seg.id}"
            if warn_key not in broll_cache:
                print(f"[warn] corner_image '{seg.id}' could not load broll_path: {seg.broll_path}", file=sys.stderr)
                broll_cache[warn_key] = Image.new("RGB", (1, 1))

    # 50/50 vertical explainer: bottom 50% speaker crop, top 50% owned by overlay.html #topBoard
    if seg.layout == "split_50_50_top_board":
        bh = height // 2
        y_dest = height - bh
        bg_canvas = Image.new("RGB", (width, height), bg_rgb)
        box = face_track.at(t)
        crop_aspect = width / max(1, bh)
        src_aspect = width / max(1, height)
        if src_aspect > crop_aspect:
            cw = int(round(height * crop_aspect))
            ch = height
            cx = max(0, min(width - cw, int(round(box.cx * width - cw * 0.5))))
            cy = 0
        else:
            cw = width
            ch = int(round(width / crop_aspect))
            cx = 0
            cy = max(0, min(height - ch, int(round(box.cy * height - ch * 0.36))))
        speaker_crop = Image.fromarray(arr, mode="RGB").crop((cx, cy, cx + cw, cy + ch)).resize((width, bh), Image.Resampling.BILINEAR)
        bg_canvas.paste(speaker_crop, (0, y_dest))
        out_arr = np.asarray(bg_canvas, dtype=np.float32)

    if seg.layout == "split_compare":
        mid = width // 2
        left = out_arr[:, :mid, :]
        gray = left.mean(axis=2, keepdims=True)
        out_arr[:, :mid, :] = np.clip((left * 0.52 + gray * 0.48) * 0.84, 0, 255)
        right = out_arr[:, mid:, :]
        out_arr[:, mid:, :] = np.clip((right - 128.0) * 1.06 + 130.0, 0, 255)

    return np.clip(out_arr, 0, 255).astype(np.uint8)


def _sample_timestamps(plan: TalkingHeadPlan) -> list[tuple[float, str]]:
    """Cover Frame-0 hook + every segment midpoint + final beat (zero blind spots)."""
    pts: list[tuple[float, str]] = [(min(0.08, plan.duration * 0.2), "frame0")]
    for s in plan.segments:
        pts.append((round((s.start + s.end) * 0.5, 3), f"{s.id} | {s.layout}"))
    pts.append((max(0.0, round(plan.duration - 0.3, 3)), "outro"))
    return pts


def _extract_frame_rgb(video_path: pathlib.Path, t: float, width: int, height: int) -> np.ndarray:
    proc = subprocess.run(
        [
            "ffmpeg", "-v", "error",
            "-ss", f"{t:.3f}",
            "-i", str(video_path),
            "-vf", f"scale={width}:{height}",
            "-frames:v", "1",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "pipe:1",
        ],
        capture_output=True,
        check=True,
    )
    expected = width * height * 3
    if len(proc.stdout) < expected:
        return np.zeros((height, width, 3), dtype=np.uint8)
    return np.frombuffer(proc.stdout[:expected], dtype=np.uint8).reshape((height, width, 3))


def render_storyboard(
    norm_mp4: pathlib.Path,
    plan: TalkingHeadPlan,
    face_track: FaceTrack,
    width: int,
    height: int,
    out_jpg: pathlib.Path,
) -> pathlib.Path:
    """Fast pre-render storyboard gate showing Frame-0 + every segment + face box overlay."""
    pts = _sample_timestamps(plan)
    broll_cache: dict[str, Image.Image] = {}
    chrome_exe = find_chrome_executable()
    launch_kwargs = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
    if chrome_exe:
        launch_kwargs["executable_path"] = chrome_exe

    tiles: list[Image.Image] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(**launch_kwargs)
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        page.goto(OVERLAY_HTML.as_uri(), wait_until="load")
        page.evaluate("([pl, w, h]) => window.initPlan(pl, w, h)", [plan.model_dump(), width, height])
        for st, label in pts:
            raw = _extract_frame_rgb(norm_mp4, st, width, height)
            base = transform_base_frame(raw, st, plan, face_track, width, height, broll_cache)
            page.evaluate("t => window.renderAt(t)", st)
            png_bytes = page.screenshot(type="png", omit_background=True, timeout=15000)
            ov = Image.open(BytesIO(png_bytes)).convert("RGBA")
            comp = Image.fromarray(base, "RGB").convert("RGBA")
            comp.alpha_composite(ov)
            thumb = comp.convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)
            dr = ImageDraw.Draw(thumb)
            dr.rectangle([6, 6, 390, 32], fill=(7, 7, 9))
            dr.text((12, 12), f"t={st:.1f}s | {label} | face={face_track.source}", fill=(255, 255, 255))
            tiles.append(thumb)
        browser.close()

    cols = 3
    rows = max(1, math.ceil(len(tiles) / cols))
    sheet = Image.new("RGB", (cols * 640, rows * 360), (7, 7, 9))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % cols) * 640, (i // cols) * 360))
    buf = BytesIO()
    sheet.save(buf, format="JPEG", quality=92)
    _atomic_write_bytes(out_jpg, buf.getvalue())
    return out_jpg


def run_file_gate(
    out_mp4: pathlib.Path,
    expected_dur: float,
    expected_w: int,
    expected_h: int,
    expected_fps: int,
    plan: TalkingHeadPlan,
    qc_sheet: pathlib.Path | None,
    qc_json: pathlib.Path,
) -> dict:
    """Hard post-render File Gate: geometry, codec, A/V parity, EBU R128 LUFS, blackdetect & full QC sheet."""
    info = probe_media(out_mp4)
    v_dur = info["duration"]
    a_dur = info["audio_duration"]
    av_diff = abs(v_dur - a_dur)
    dur_err = abs(v_dur - expected_dur)

    vol = subprocess.run(
        ["ffmpeg", "-i", str(out_mp4), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    )
    m_mean = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", vol.stderr)
    m_max = re.search(r"max_volume:\s*([-\d.]+)\s*dB", vol.stderr)
    mean_db = float(m_mean.group(1)) if m_mean else -99.0
    max_db = float(m_max.group(1)) if m_max else -99.0

    # EBU R128 integrated loudness + true peak
    eb = subprocess.run(
        ["ffmpeg", "-i", str(out_mp4), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    )
    m_lufs = re.findall(r"I:\s*([-\d.]+)\s*LUFS", eb.stderr)
    m_tp = re.findall(r"Peak:\s*([-\d.]+)\s*dBFS", eb.stderr)
    lufs = float(m_lufs[-1]) if m_lufs else None
    true_peak = float(m_tp[-1]) if m_tp else None

    # Black-frame detector (blocks broken blank renders)
    bd = subprocess.run(
        ["ffmpeg", "-i", str(out_mp4), "-vf", "blackdetect=d=0.4:pix_th=0.05", "-an", "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    )
    black_hits = re.findall(r"black_duration:([\d.]+)", bd.stderr)

    issues: list[str] = []
    if info["width"] != expected_w or info["height"] != expected_h:
        issues.append(f"Geometry mismatch: {info['width']}x{info['height']} vs {expected_w}x{expected_h}")
    if abs(info["fps"] - expected_fps) > 0.1:
        issues.append(f"FPS mismatch: {info['fps']:.2f} vs {expected_fps}")
    if info["pix_fmt"] != "yuv420p":
        issues.append(f"Unexpected pix_fmt: {info['pix_fmt']} (expected yuv420p)")
    if info["codec_name"] != "h264":
        issues.append(f"Unexpected codec: {info['codec_name']} (expected h264)")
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
    if black_hits:
        issues.append(f"Detected black segment(s) >= 0.4s: {black_hits}")

    if qc_sheet is not None:
        pts = _sample_timestamps(plan)
        thumbs: list[Image.Image] = []
        for st, label in pts:
            rgb = _extract_frame_rgb(out_mp4, st, expected_w, expected_h)
            im = Image.fromarray(rgb, "RGB").resize((640, 360), Image.Resampling.LANCZOS)
            dr = ImageDraw.Draw(im)
            dr.rectangle([6, 6, 360, 32], fill=(7, 7, 9))
            dr.text((12, 12), f"t={st:.1f}s | {label}", fill=(255, 255, 255))
            thumbs.append(im)
        cols = 3
        rows = max(1, math.ceil(len(thumbs) / cols))
        sheet = Image.new("RGB", (cols * 640, rows * 360), (7, 7, 9))
        for i, im in enumerate(thumbs):
            sheet.paste(im, ((i % cols) * 640, (i // cols) * 360))
        buf = BytesIO()
        sheet.save(buf, format="JPEG", quality=92)
        _atomic_write_bytes(qc_sheet, buf.getvalue())

    report = {
        "status": "ship" if not issues else "failed",
        "video": str(out_mp4),
        "width": info["width"],
        "height": info["height"],
        "fps": round(info["fps"], 3),
        "codec": info["codec_name"],
        "pix_fmt": info["pix_fmt"],
        "video_duration": round(v_dur, 6),
        "audio_duration": round(a_dur, 6),
        "av_diff_sec": round(av_diff, 6),
        "mean_volume_db": mean_db,
        "max_volume_db": max_db,
        "integrated_lufs": lufs,
        "true_peak_dbfs": true_peak,
        "black_segments": black_hits,
        "issues": issues,
        "qc_sheet": str(qc_sheet) if qc_sheet else None,
    }
    _atomic_write_text(qc_json, json.dumps(report, indent=2))
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="IKARUS Talking-Head Video Harness")
    ap.add_argument("--input", nargs="+", required=True, help="One or more raw talking-head video clips")
    ap.add_argument("--plan", required=True, help="Path to EDL JSON plan")
    ap.add_argument("--output", default=None, help="Output MP4 path (required unless --validate-only/--storyboard)")
    ap.add_argument("--work-dir", default=None, help="Persistent stage cache dir (defaults next to output)")
    ap.add_argument("--validate-only", action="store_true", help="Run shift-left validation + 0-100 rubric score only")
    ap.add_argument("--storyboard", default=None, help="Render fast pre-render storyboard JPEG and exit")
    ap.add_argument("--poster", default=None, help="Optional poster JPEG path")
    ap.add_argument("--poster-time", type=float, default=4.0, help="Timestamp (sec) for poster extraction")
    ap.add_argument("--qc-sheet", default=None, help="Optional full-coverage QC contact sheet JPEG")
    ap.add_argument("--qc-json", default=None, help="Optional QC JSON report path")
    ap.add_argument("--export-nle", default=None, help="Optional folder for Resolve Free + Premiere Pro bundle")
    ap.add_argument("--enhance", choices=["off", "low", "medium"], default=None)
    ap.add_argument("--no-music", action="store_true", help="Skip synthesized groove music bed")
    args = ap.parse_args()

    t0 = time.time()
    inputs = [pathlib.Path(p).resolve() for p in args.input]
    plan_path = pathlib.Path(args.plan).resolve()
    plan = TalkingHeadPlan.model_validate_json(plan_path.read_text(encoding="utf-8"))
    width, height = aspect_resolution(plan.aspect)
    fps = plan.fps
    enhance = args.enhance if args.enhance is not None else plan.enhance

    # SHIFT-LEFT: fast structural probe + Plan Gate + 0-100 rubric BEFORE FFmpeg/Playwright
    src_durs = [probe_media(inp)["duration"] for inp in inputs]
    total_src_dur = sum(src_durs)
    eval_report = evaluate_plan(plan, media_dur=total_src_dur, face_track=None)
    if args.validate_only:
        print(json.dumps(eval_report, indent=2, ensure_ascii=False))
        sys.exit(0 if eval_report["ok"] else 1)

    ok_pre, findings_pre, plan = run_plan_gate_structured(plan, total_src_dur, None)
    if not ok_pre:
        print(json.dumps({"status": "plan_gate_failed", "findings": [f.model_dump() for f in findings_pre]}, indent=2), file=sys.stderr)
        sys.exit(1)

    if not args.output and not args.storyboard:
        ap.error("--output is required unless --validate-only or --storyboard is used.")

    out_mp4 = pathlib.Path(args.output).resolve() if args.output else None
    work_dir = (
        pathlib.Path(args.work_dir).resolve()
        if args.work_dir
        else (out_mp4.parent / ".build" / plan.project if out_mp4 else pathlib.Path(args.storyboard).resolve().parent / ".build" / plan.project)
    )
    work_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = work_dir / "manifest.json"
    manifest: dict = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"stages": {}}
    manifest.update({
        "project": plan.project,
        "schema_version": plan.schema_version,
        "ffmpeg": _ffmpeg_version(),
        "overlay_sha256": sha256_file(OVERLAY_HTML)[:16],
        "plan_sha256": sha256_file(plan_path)[:16],
        "inputs": [{"path": str(p), "sha256": sha256_file(p)[:16]} for p in inputs],
    })

    # Stage 1: Normalize (SHA-256 cached)
    norm_key = _hash_dict({
        "inputs": manifest["inputs"],
        "w": width, "h": height, "fps": fps,
        "enhance": enhance, "color_preset": plan.color_preset,
    })
    norm_mp4 = work_dir / "01_normalized.mp4"
    if manifest["stages"].get("normalize", {}).get("key") == norm_key and norm_mp4.exists():
        print(f"[1/5] Normalize cache HIT ({norm_key}).")
        media_info = probe_media(norm_mp4)
    else:
        print(f"[1/5] Normalizing {len(inputs)} clip(s) -> {width}x{height}@{fps} (enhance={enhance}, color={plan.color_preset})...")
        media_info = normalize_clips(inputs, norm_mp4, width=width, height=height, fps=fps, enhance=enhance, color_preset=plan.color_preset)
        manifest["stages"]["normalize"] = {"key": norm_key, "status": "passed", "duration": media_info["duration"]}
        _atomic_write_text(manifest_path, json.dumps(manifest, indent=2))

    # Stage 2: Face Track (SHA-256 cached with honest provenance)
    face_key = _hash_dict({"norm_key": norm_key, "sample_fps": 2.0})
    face_json = work_dir / "02_face_track.json"
    if manifest["stages"].get("face_track", {}).get("key") == face_key and face_json.exists():
        print(f"[2/5] Face track cache HIT ({face_key}).")
        face_track = FaceTrack.model_validate_json(face_json.read_text(encoding="utf-8"))
    else:
        print("[2/5] Tracking speaker face bounds...")
        face_track = track_face(norm_mp4, duration=media_info["duration"])
        _atomic_write_text(face_json, face_track.model_dump_json(indent=2))
        manifest["stages"]["face_track"] = {
            "key": face_key,
            "status": "passed",
            "source": face_track.source,
            "coverage_ratio": face_track.coverage_ratio,
            "error": face_track.error,
        }
        _atomic_write_text(manifest_path, json.dumps(manifest, indent=2))

    # Stage 3: Full face-aware Plan Gate + 0-100 Rubric Score
    final_eval = evaluate_plan(plan, media_dur=media_info["duration"], face_track=face_track)
    manifest["plan_eval"] = {"score": final_eval["score"], "dimensions": final_eval["dimensions"], "ok": final_eval["ok"]}
    _atomic_write_text(manifest_path, json.dumps(manifest, indent=2))
    print(f"[3/5] Plan Gate PASSED (score={final_eval['score']}/100, face={face_track.source}, {len(plan.segments)} segments).")
    if not final_eval["ok"]:
        print(json.dumps(final_eval, indent=2), file=sys.stderr)
        sys.exit(1)

    if args.storyboard:
        sb_path = pathlib.Path(args.storyboard).resolve()
        render_storyboard(norm_mp4, plan, face_track, width, height, sb_path)
        print(f"STORYBOARD READY in {time.time() - t0:.1f}s -> {sb_path}")
        return

    assert out_mp4 is not None
    poster_path = pathlib.Path(args.poster).resolve() if args.poster else None
    qc_sheet = pathlib.Path(args.qc_sheet).resolve() if args.qc_sheet else None
    qc_json = pathlib.Path(args.qc_json).resolve() if args.qc_json else work_dir / "qc.json"

    dur = plan.duration
    n_frames = round(dur * fps)
    swoosh_times = [s.start for s in plan.segments if s.start > 0.2 and s.sfx == "swoosh"]
    chord_time = max(0.5, dur - 2.4)
    target_lufs = -16.0 if plan.platform == "youtube" and dur >= 180.0 else -14.0

    # Stage 4: Audio mastering (SHA-256 cached)
    audio_key = _hash_dict({
        "norm_key": norm_key, "dur": dur, "swoosh": swoosh_times,
        "chord": chord_time, "music": not args.no_music, "style": plan.music_style, "lufs": target_lufs,
    })
    master_wav = work_dir / "04_master_audio.wav"
    if manifest["stages"].get("audio", {}).get("key") == audio_key and master_wav.exists():
        print(f"[4/5] Audio cache HIT ({audio_key}). Rendering {n_frames} frames...")
    else:
        a_meta = build_master_audio(
            src_media=norm_mp4, out_wav=master_wav, dur=dur,
            swoosh_times=swoosh_times, chord_time=chord_time,
            music_bed=not args.no_music, music_style=plan.music_style, target_lufs=target_lufs,
        )
        manifest["stages"]["audio"] = {"key": audio_key, "status": "passed", **a_meta}
        _atomic_write_text(manifest_path, json.dumps(manifest, indent=2))
        print(
            f"[4/5] Audio mastered ({a_meta['samples']} samples, {target_lufs} LUFS target, "
            f"style={a_meta['music_style']}, speech={a_meta['speech_detected']}). Rendering {n_frames} frames..."
        )

    # Atomic output render (preserve .mp4 extension for FFmpeg muxer detection)
    tmp_mp4 = out_mp4.with_name(f".{out_mp4.stem}.tmp.{os.getpid()}{out_mp4.suffix}")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    dec_proc = subprocess.Popen(
        [
            "ffmpeg", "-v", "error", "-i", str(norm_mp4),
            "-vf", f"scale={width}:{height},fps={fps}",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-frames:v", str(n_frames), "pipe:1",
        ],
        stdout=subprocess.PIPE,
    )
    enc_proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
            "-i", str(master_wav),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
            "-r", str(fps), "-frames:v", str(n_frames),
            "-c:a", "aac", "-b:a", "128k", "-ar", str(SR),
            "-movflags", "+faststart",
            str(tmp_mp4),
        ],
        stdin=subprocess.PIPE,
    )
    assert dec_proc.stdout is not None and enc_proc.stdin is not None

    nle_dir = pathlib.Path(args.export_nle).resolve() if args.export_nle else None
    ov_proc = None
    tmp_ov_mov = None
    if nle_dir is not None:
        nle_dir.mkdir(parents=True, exist_ok=True)
        tmp_ov_mov = work_dir / "overlay_alpha.mov"
        ov_proc = subprocess.Popen(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-f", "image2pipe", "-vcodec", "png", "-r", str(fps), "-i", "-",
                "-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le",
                "-r", str(fps), "-frames:v", str(n_frames),
                str(tmp_ov_mov),
            ],
            stdin=subprocess.PIPE,
        )

    frame_bytes_len = width * height * 3
    last_arr = np.zeros((height, width, 3), dtype=np.uint8)
    poster_idx = max(0, min(n_frames - 1, round(args.poster_time * fps)))
    broll_cache: dict[str, Image.Image] = {}

    chrome_exe = find_chrome_executable()
    launch_kwargs = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
    if chrome_exe:
        launch_kwargs["executable_path"] = chrome_exe

    with sync_playwright() as p:
        browser = p.chromium.launch(**launch_kwargs)
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        page.goto(OVERLAY_HTML.as_uri(), wait_until="load")
        page.evaluate("([pl, w, h]) => window.initPlan(pl, w, h)", [plan.model_dump(), width, height])
        try:
            for i in range(n_frames):
                raw = dec_proc.stdout.read(frame_bytes_len)
                arr = np.frombuffer(raw, dtype=np.uint8).reshape((height, width, 3)) if len(raw) == frame_bytes_len else last_arr
                last_arr = arr
                t = i / fps
                base_arr = transform_base_frame(arr, t, plan, face_track, width, height, broll_cache)
                page.evaluate("t => window.renderAt(t)", t)
                png_bytes = page.screenshot(type="png", omit_background=True, timeout=15000)

                if ov_proc is not None and ov_proc.stdin is not None:
                    ov_proc.stdin.write(png_bytes)

                ov_img = Image.open(BytesIO(png_bytes)).convert("RGBA")
                comp = Image.fromarray(base_arr, mode="RGB").convert("RGBA")
                comp.alpha_composite(ov_img)
                buf = BytesIO()
                comp.convert("RGB").save(buf, format="JPEG", quality=92)
                jpg = buf.getvalue()
                enc_proc.stdin.write(jpg)

                if poster_path is not None and i == poster_idx:
                    _atomic_write_bytes(poster_path, jpg)
                if (i + 1) % 60 == 0 or i == n_frames - 1:
                    print(f"  frame {i + 1}/{n_frames} ({time.time() - t0:.1f}s)")
        finally:
            dec_proc.stdout.close()
            enc_proc.stdin.close()
            if ov_proc is not None and ov_proc.stdin is not None:
                ov_proc.stdin.close()
            browser.close()

    dec_rc = dec_proc.wait()
    enc_rc = enc_proc.wait()
    ov_rc = ov_proc.wait() if ov_proc is not None else 0
    if enc_rc != 0 or ov_rc != 0:
        tmp_mp4.unlink(missing_ok=True)
        raise RuntimeError(f"FFmpeg encode failed (enc_rc={enc_rc}, ov_rc={ov_rc}, dec_rc={dec_rc})")

    print("[5/5] Running post-render File Gate (geometry + A/V parity + LUFS + blackdetect)...")
    report = run_file_gate(tmp_mp4, dur, width, height, fps, plan, qc_sheet=qc_sheet, qc_json=qc_json)
    if report["status"] != "ship":
        tmp_mp4.unlink(missing_ok=True)
        print(json.dumps(report, indent=2), file=sys.stderr)
        sys.exit(1)

    os.replace(tmp_mp4, out_mp4)
    report["video"] = str(out_mp4)
    _atomic_write_text(qc_json, json.dumps(report, indent=2))
    manifest["stages"]["render"] = {"status": "ship", "output": str(out_mp4), "output_sha256": sha256_file(out_mp4)[:16]}

    if nle_dir is not None and tmp_ov_mov is not None:
        nle_info = export_nle_bundle(plan, width, height, norm_mp4, tmp_ov_mov, master_wav, nle_dir)
        manifest["stages"]["nle_export"] = {"status": "passed", **nle_info}
        report["nle_bundle"] = nle_info

    _atomic_write_text(manifest_path, json.dumps(manifest, indent=2))
    print(json.dumps(report, indent=2))
    print(f"DONE in {time.time() - t0:.1f}s -> {out_mp4}")


if __name__ == "__main__":
    main()
