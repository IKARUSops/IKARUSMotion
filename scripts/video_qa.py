#!/usr/bin/env python3
"""Universal studio video QA gate, beat-sync checker, and HyperFrames preflight.

Synthesizes practical checks inspired by:
- mromidev/claude-animated-shorts (MIT): black, white, freeze, and 1-frame pop scan
- nateherkai/herk-edit-kit (MIT): sub-composition slot hold & beat-sync validation
- kajisho5/ffmpeg-skill (MIT): single-command delivery verification
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys
from fractions import Fraction
from typing import Any
from urllib.parse import urlparse

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None  # type: ignore[assignment]


APPROVED_EXTERNAL_HOSTS = {
    "cdn.jsdelivr.net",
    "fonts.googleapis.com",
    "fonts.gstatic.com",
}


def _finding(severity: str, code: str, message: str, fix_hint: str) -> dict[str, str]:
    return {
        "severity": severity,
        "code": code,
        "message": message,
        "fix_hint": fix_hint,
    }


def _parse_fps(raw: str | None) -> float:
    if not raw or raw in ("0/0", "N/A"):
        return 0.0
    try:
        return float(Fraction(raw))
    except (ValueError, ZeroDivisionError):
        try:
            return float(raw)
        except ValueError:
            return 0.0


def _probe_media(video_path: pathlib.Path) -> dict[str, Any]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,avg_frame_rate,duration,sample_rate,channels,nb_frames:format=duration",
        "-of",
        "json",
        str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {video_path}: {res.stderr.strip()}")
    data = json.loads(res.stdout or "{}")
    streams = data.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt_dur = float(data.get("format", {}).get("duration") or 0.0)
    if not v_stream:
        raise RuntimeError(f"No video stream found in {video_path}")
    v_dur = float(v_stream.get("duration") or fmt_dur)
    a_dur = float(a_stream.get("duration") or fmt_dur) if a_stream else None
    fps = _parse_fps(v_stream.get("avg_frame_rate") or v_stream.get("r_frame_rate"))
    return {
        "width": int(v_stream.get("width") or 0),
        "height": int(v_stream.get("height") or 0),
        "video_codec": str(v_stream.get("codec_name") or ""),
        "pix_fmt": str(v_stream.get("pix_fmt") or ""),
        "fps": round(fps, 3),
        "nb_frames": int(v_stream["nb_frames"]) if str(v_stream.get("nb_frames", "")).isdigit() else None,
        "video_duration": round(v_dur, 4),
        "audio_codec": str(a_stream.get("codec_name") or "") if a_stream else None,
        "sample_rate": int(a_stream.get("sample_rate") or 0) if a_stream else None,
        "channels": int(a_stream.get("channels") or 0) if a_stream else None,
        "audio_duration": round(a_dur, 4) if a_dur is not None else None,
        "format_duration": round(fmt_dur, 4),
    }


def _measure_loudness(video_path: pathlib.Path) -> tuple[float | None, float | None]:
    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=False,
    )
    tail = res.stderr[res.stderr.rfind("Summary:") :] if "Summary:" in res.stderr else res.stderr
    m_lufs = re.findall(r"I:\s*([-\d.]+)\s*LUFS", tail)
    m_tp = re.findall(r"Peak:\s*([-\d.]+)\s*dBFS", tail)
    lufs = float(m_lufs[-1]) if m_lufs else None
    true_peak = float(m_tp[-1]) if m_tp else None
    return lufs, true_peak


def _scan_ffmpeg_anomalies(video_path: pathlib.Path, max_freeze_s: float) -> tuple[list[float], list[float]]:
    bd = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path), "-vf", "blackdetect=d=0.4:pix_th=0.05", "-an", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=False,
    )
    black_durations = [float(x) for x in re.findall(r"black_duration:([\d.]+)", bd.stderr)]

    fd = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path), "-vf", f"freezedetect=n=-60dB:d={max_freeze_s:.2f}", "-an", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=False,
    )
    freeze_durations = [float(x) for x in re.findall(r"freeze_duration:\s*([\d.]+)", fd.stderr)]
    return black_durations, freeze_durations


def _scan_luma_frames(
    video_path: pathlib.Path,
    fps: float,
    white_min_s: float = 0.35,
    scan_w: int = 160,
    scan_h: int = 90,
) -> dict[str, Any]:
    """Fast downscaled luminance scan for black frame 0, white flash runs, and 1-frame pops."""
    if np is None:
        return {"available": False, "frame0_luma": None, "white_runs_s": [], "pop_frames": []}
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(video_path),
        "-vf",
        f"scale={scan_w}:{scan_h}:flags=area",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "gray",
        "-",
    ]
    res = subprocess.run(cmd, capture_output=True, check=False)
    frame_bytes = scan_w * scan_h
    if res.returncode != 0 or len(res.stdout) < frame_bytes:
        return {"available": False, "frame0_luma": None, "white_runs_s": [], "pop_frames": []}
    n_frames = len(res.stdout) // frame_bytes
    frames = np.frombuffer(res.stdout[: n_frames * frame_bytes], dtype=np.uint8).reshape(n_frames, scan_h, scan_w)
    means = frames.mean(axis=(1, 2))
    stds = frames.std(axis=(1, 2))
    frame0_luma = float(means[0])

    # White-frame flash runs (flat blank white: mean luma > 250.0 and low std < 4.0)
    # Drawn ink-on-paper scenes have high mean luma but significant pixel variance.
    eff_fps = fps if fps > 0 else 30.0
    white_runs_s: list[float] = []
    run_len = 0
    for val, sd in zip(means, stds):
        if val > 250.0 and sd < 4.0:
            run_len += 1
        else:
            if run_len / eff_fps >= white_min_s:
                white_runs_s.append(round(run_len / eff_fps, 3))
            run_len = 0
    if run_len / eff_fps >= white_min_s:
        white_runs_s.append(round(run_len / eff_fps, 3))

    # Isolated 1-frame pop/glitch detector
    pop_frames: list[int] = []
    if n_frames >= 3:
        f_i16 = frames.astype(np.int16)
        adj_diff = np.abs(f_i16[1:] - f_i16[:-1]).mean(axis=(1, 2))
        skip_diff = np.abs(f_i16[2:] - f_i16[:-2]).mean(axis=(1, 2))
        for i in range(1, n_frames - 1):
            d_prev = float(adj_diff[i - 1])
            d_next = float(adj_diff[i])
            d_skip = float(skip_diff[i - 1])
            if d_prev > 45.0 and d_next > 45.0 and d_skip < 12.0:
                pop_frames.append(i)

    return {
        "available": True,
        "frames_scanned": n_frames,
        "frame0_luma": round(frame0_luma, 2),
        "white_runs_s": white_runs_s,
        "pop_frames": pop_frames,
    }


def _generate_contact_sheet(video_path: pathlib.Path, out_path: pathlib.Path, duration_s: float) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sample_fps = 8.0 / max(duration_s, 0.5)
    vf = (
        f"fps={sample_fps:.6f},scale=320:-2,"
        "drawtext=text='%{pts\\:hms}':x=8:y=8:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.65,"
        "tile=4x2:padding=4:margin=4:color=0x070709"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video_path),
        "-frames:v",
        "1",
        "-vf",
        vf,
        str(out_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        # Fallback without drawtext if libfreetype/fontconfig is unavailable
        vf_plain = f"fps={sample_fps:.6f},scale=320:-2,tile=4x2:padding=4:margin=4:color=0x070709"
        res2 = subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_path), "-frames:v", "1", "-vf", vf_plain, str(out_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if res2.returncode != 0:
            raise RuntimeError(f"Contact sheet generation failed: {res2.stderr.strip()}")


def audit_video(
    video_path: pathlib.Path,
    *,
    max_freeze_s: float = 3.0,
    allow_dark_start: bool = False,
    contact_sheet: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Run full video/audio delivery QA gate on an exported video file."""
    findings: list[dict[str, str]] = []
    video_path = pathlib.Path(video_path)
    if not video_path.exists():
        findings.append(_finding("error", "file_missing", f"Video not found: {video_path}", "Render the video before running video_qa.py."))
        return {"passed": False, "metrics": {}, "findings": findings}

    info = _probe_media(video_path)
    if info["video_codec"] != "h264":
        findings.append(_finding("warning", "codec_not_h264", f"Video codec is '{info['video_codec']}', expected 'h264'.", "Re-encode with -c:v libx264 for broad web and social compatibility."))
    if info["pix_fmt"] != "yuv420p":
        findings.append(_finding("warning", "pix_fmt_not_yuv420p", f"Pixel format is '{info['pix_fmt']}', expected 'yuv420p'.", "Add -pix_fmt yuv420p so mobile players decode reliably."))

    lufs: float | None = None
    true_peak: float | None = None
    av_diff: float | None = None
    if info["audio_codec"] is None:
        findings.append(_finding("warning", "audio_missing", "No audio stream present.", "Mux narration or music track with -map 0:v:0 -map 1:a:0 (no -shortest)."))
    else:
        av_diff = round(abs(info["video_duration"] - float(info["audio_duration"])), 4)
        if av_diff > 0.10:
            findings.append(
                _finding(
                    "error",
                    "av_parity_mismatch",
                    f"Audio/video duration delta is {av_diff:.3f}s (video={info['video_duration']:.3f}s, audio={info['audio_duration']:.3f}s).",
                    "Pad or trim audio to exact round(DUR * SR) samples and remove -shortest.",
                )
            )
        lufs, true_peak = _measure_loudness(video_path)
        if lufs is not None:
            if lufs < -45.0:
                findings.append(_finding("error", "audio_silent", f"Audio appears silent ({lufs:.1f} LUFS).", "Check audio mixer gain and verify audio track is unmuted."))
            elif lufs < -18.0 or lufs > -11.0:
                findings.append(_finding("warning", "loudness_out_of_range", f"Integrated loudness is {lufs:.1f} LUFS (target -18 to -11 LUFS).", "Apply two-pass loudnorm targeting I=-14:TP=-1.5:LRA=11."))
        if true_peak is not None and true_peak > -0.5:
            findings.append(_finding("error", "true_peak_high", f"True peak is {true_peak:.2f} dBFS (limit <= -0.5 dBFS).", "Apply limiter or loudnorm with TP=-1.5 dBFS."))

    black_runs, freeze_runs = _scan_ffmpeg_anomalies(video_path, max_freeze_s=max_freeze_s)
    if black_runs:
        findings.append(
            _finding(
                "error",
                "black_frame",
                f"Detected {len(black_runs)} black span(s) >= 0.4s: {black_runs}",
                "Check HyperFrames sub-composition slot-duration holds and fade durations.",
            )
        )
    if freeze_runs:
        findings.append(
            _finding(
                "warning",
                "freeze_frame",
                f"Detected {len(freeze_runs)} frozen span(s) >= {max_freeze_s:.1f}s: {freeze_runs}",
                "Add subtle camera drift or shorten static holds so visuals stay alive.",
            )
        )

    luma_info = _scan_luma_frames(video_path, fps=info["fps"])
    if luma_info.get("available"):
        f0 = luma_info["frame0_luma"]
        if not allow_dark_start and f0 is not None and f0 < 4.0:
            findings.append(
                _finding(
                    "error",
                    "black_frame_zero",
                    f"Frame 0 mean luminance is {f0:.2f} (pure black opening).",
                    "Ensure the opening hook is visible at t=0 (avoid starting from opacity: 0 on black).",
                )
            )
        if luma_info["white_runs_s"]:
            findings.append(
                _finding(
                    "error",
                    "white_frame",
                    f"Detected {len(luma_info['white_runs_s'])} white flash span(s) >= 0.35s: {luma_info['white_runs_s']}",
                    "Set explicit dark background on html/body before scripts run to prevent white load flashes.",
                )
            )
        if luma_info["pop_frames"]:
            sample_pops = luma_info["pop_frames"][:10]
            findings.append(
                _finding(
                    "error",
                    "pop_frame",
                    f"Detected {len(luma_info['pop_frames'])} isolated 1-frame pop/glitch frame(s): {sample_pops}",
                    "Inspect flagged frames for missing textures, 1-frame black drop-outs, or CSS z-index flicker.",
                )
            )

    if contact_sheet is not None:
        _generate_contact_sheet(video_path, pathlib.Path(contact_sheet), info["video_duration"])

    metrics = {
        **info,
        "av_diff_s": av_diff,
        "integrated_lufs": lufs,
        "true_peak_dbfs": true_peak,
        "black_runs_s": black_runs,
        "freeze_runs_s": freeze_runs,
        "luma_scan": luma_info,
    }
    passed = not any(f["severity"] == "error" for f in findings)
    return {"passed": passed, "metrics": metrics, "findings": findings}


def check_beat_sync(
    cut_times: list[float],
    bpm: float,
    offset: float = 0.0,
    tolerance_ms: float = 45.0,
) -> dict[str, Any]:
    """Verify cut timestamps align to a BPM beat grid within tolerance_ms."""
    if bpm <= 0:
        raise ValueError("BPM must be positive.")
    beat_period = 60.0 / bpm
    results: list[dict[str, Any]] = []
    findings: list[dict[str, str]] = []
    for t in cut_times:
        beat_idx = round((t - offset) / beat_period)
        nearest_t = offset + beat_idx * beat_period
        err_ms = round((t - nearest_t) * 1000.0, 2)
        ok = abs(err_ms) <= tolerance_ms
        results.append(
            {
                "cut_s": round(t, 4),
                "nearest_beat_index": int(beat_idx),
                "nearest_beat_s": round(nearest_t, 4),
                "offset_ms": err_ms,
                "ok": ok,
            }
        )
        if not ok:
            findings.append(
                _finding(
                    "error",
                    "beat_sync_drift",
                    f"Cut at {t:.3f}s is {err_ms:+.1f}ms from beat {beat_idx} ({nearest_t:.3f}s).",
                    f"Shift cut timestamp from {t:.3f}s to {nearest_t:.3f}s (tolerance +/-{tolerance_ms:.0f}ms).",
                )
            )
    return {
        "passed": len(findings) == 0,
        "metrics": {"bpm": bpm, "beat_period_s": round(beat_period, 4), "tolerance_ms": tolerance_ms, "cuts": results},
        "findings": findings,
    }


def _extract_attr(tag: str, name: str) -> str | None:
    m = re.search(rf"""\b{re.escape(name)}\s*=\s*["']([^"']*)["']""", tag, flags=re.IGNORECASE)
    return m.group(1) if m else None


def _has_slot_hold(html: str, expected_duration: float) -> tuple[bool, float | None]:
    # Resolve simple SLOT_DURATION / DURATION numeric constant if defined.
    const_val: float | None = None
    m_const = re.search(r"\b(?:const|let|var)\s+(?:SLOT_DURATION|SCENE_DURATION|DURATION)\s*=\s*([\d.]+)", html)
    if m_const:
        const_val = float(m_const.group(1))

    # Look for tl.to({}, { duration: <num or SLOT_DURATION> } ...)
    pattern = re.compile(
        r"\.\s*to\s*\(\s*\{\s*\}\s*,\s*\{[^}]*\bduration\s*:\s*(?:([\d.]+)|([A-Za-z_][A-Za-z0-9_]*))",
        flags=re.IGNORECASE,
    )
    best: float | None = None
    for m in pattern.finditer(html):
        if m.group(1):
            val = float(m.group(1))
        elif m.group(2) in ("SLOT_DURATION", "SCENE_DURATION", "DURATION") and const_val is not None:
            val = const_val
        else:
            continue
        if best is None or val > best:
            best = val
    if best is None:
        return False, None
    return (best + 1e-3 >= expected_duration), best


def preflight_hyperframes_dir(hf_dir: pathlib.Path) -> dict[str, Any]:
    """Static preflight for a HyperFrames project directory before rendering."""
    hf_dir = pathlib.Path(hf_dir).resolve()
    index_path = hf_dir / "index.html"
    findings: list[dict[str, str]] = []
    subcomps: list[dict[str, Any]] = []

    if not index_path.exists():
        findings.append(_finding("error", "hf_index_missing", f"Missing index.html in {hf_dir}", "Pass a valid HyperFrames template folder containing index.html."))
        return {"passed": False, "metrics": {"subcompositions": []}, "findings": findings}

    index_html = index_path.read_text(encoding="utf-8")
    host_re = re.compile(r"<(?:div|template)\b[^>]*data-composition-src\s*=\s*[\"'][^\"']+[\"'][^>]*>", flags=re.IGNORECASE)

    files_to_scan = [index_path]
    for m in host_re.finditer(index_html):
        tag = m.group(0)
        comp_id = _extract_attr(tag, "data-composition-id") or _extract_attr(tag, "id") or "unknown"
        comp_src = _extract_attr(tag, "data-composition-src") or ""
        dur_raw = _extract_attr(tag, "data-duration")
        expected_dur = float(dur_raw) if dur_raw else 0.0
        comp_path = (hf_dir / comp_src).resolve()
        entry: dict[str, Any] = {
            "id": comp_id,
            "src": comp_src,
            "expected_duration": expected_dur,
            "exists": comp_path.exists(),
            "slot_hold_ok": False,
            "slot_hold_duration": None,
        }
        if not comp_path.exists():
            findings.append(
                _finding(
                    "error",
                    "hf_subcomp_missing",
                    f"Sub-composition '{comp_id}' points to missing file '{comp_src}'.",
                    "Create the composition HTML file or update data-composition-src in index.html.",
                )
            )
        else:
            files_to_scan.append(comp_path)
            comp_html = comp_path.read_text(encoding="utf-8")
            hold_ok, hold_val = _has_slot_hold(comp_html, expected_dur)
            entry["slot_hold_ok"] = hold_ok
            entry["slot_hold_duration"] = hold_val
            if not hold_ok:
                detail = f"found {hold_val}s" if hold_val is not None else "none found"
                findings.append(
                    _finding(
                        "error",
                        "hf_missing_slot_hold",
                        f"Sub-composition '{comp_id}' ({comp_src}) lacks a slot hold >= {expected_dur}s ({detail}).",
                        f"Add `tl.to({{}}, {{ duration: {expected_dur:g} }}, 0);` so HyperFrames does not flash black before the slot ends.",
                    )
                )
        subcomps.append(entry)

    # Asset path & external URL checks across index.html and sub-compositions
    src_re = re.compile(r"""\bsrc\s*=\s*["']([^"']+)["']""", flags=re.IGNORECASE)
    seen_assets: set[tuple[str, str]] = set()
    for html_file in files_to_scan:
        rel_html = str(html_file.relative_to(hf_dir))
        content = html_file.read_text(encoding="utf-8")
        # Strip HTML comments to avoid false hits
        content_no_comments = re.sub(r"<!--[\s\S]*?-->", "", content)
        for m in src_re.finditer(content_no_comments):
            ref = m.group(1).strip()
            if not ref or ref.startswith(("data:", "#", "blob:")):
                continue
            key = (rel_html, ref)
            if key in seen_assets:
                continue
            seen_assets.add(key)
            if ref.startswith(("http://", "https://")):
                host = (urlparse(ref).hostname or "").lower()
                if host not in APPROVED_EXTERNAL_HOSTS:
                    findings.append(
                        _finding(
                            "error",
                            "hf_unapproved_url",
                            f"{rel_html} references unapproved external URL '{ref}'.",
                            f"Download asset locally or use an approved CDN ({', '.join(sorted(APPROVED_EXTERNAL_HOSTS))}).",
                        )
                    )
            else:
                local_ref = ref.split("?")[0].split("#")[0]
                if not (html_file.parent / local_ref).exists() and not (hf_dir / local_ref).exists():
                    findings.append(
                        _finding(
                            "error",
                            "hf_broken_asset",
                            f"{rel_html} references missing local asset '{ref}'.",
                            "Generate or place the asset at that relative path before rendering.",
                        )
                    )

    passed = not any(f["severity"] == "error" for f in findings)
    return {"passed": passed, "metrics": {"subcompositions": subcomps}, "findings": findings}


def _load_cuts(cuts_arg: str | None, beats_json: pathlib.Path | None) -> list[float]:
    if cuts_arg:
        return [float(x.strip()) for x in cuts_arg.split(",") if x.strip()]
    if beats_json:
        data = json.loads(beats_json.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [float(x) for x in data]
        if isinstance(data, dict) and "cuts" in data:
            return [float(x) for x in data["cuts"]]
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Universal studio video QA & HyperFrames preflight gate.")
    parser.add_argument("video", nargs="?", type=pathlib.Path, help="Optional MP4/video file to inspect.")
    parser.add_argument("--hyperframes-dir", type=pathlib.Path, help="Run static preflight on a HyperFrames directory.")
    parser.add_argument("--bpm", type=float, help="BPM for beat-sync validation.")
    parser.add_argument("--cuts", type=str, help="Comma-separated cut timestamps in seconds (e.g. 0.5,1.0,2.0).")
    parser.add_argument("--beats-json", type=pathlib.Path, help="JSON file containing cut timestamps list or {'cuts': [...]}.")
    parser.add_argument("--beat-offset", type=float, default=0.0, help="Beat grid start offset in seconds.")
    parser.add_argument("--tolerance-ms", type=float, default=45.0, help="Allowed beat-sync drift in ms.")
    parser.add_argument("--max-freeze", type=float, default=3.0, help="Maximum allowed frozen duration in seconds.")
    parser.add_argument("--allow-dark-start", action="store_true", help="Do not fail if frame 0 mean luma < 4.")
    parser.add_argument("--contact-sheet", type=pathlib.Path, help="Write 4x2 contact sheet JPEG.")
    parser.add_argument("--report-json", type=pathlib.Path, help="Write machine-readable JSON report.")
    args = parser.parse_args(argv)

    if not args.video and not args.hyperframes_dir and args.bpm is None:
        parser.error("Provide at least one of: video path, --hyperframes-dir, or --bpm with --cuts/--beats-json.")

    all_findings: list[dict[str, str]] = []
    sections: dict[str, Any] = {}
    passed = True

    if args.video is not None:
        res = audit_video(
            args.video,
            max_freeze_s=args.max_freeze,
            allow_dark_start=args.allow_dark_start,
            contact_sheet=args.contact_sheet,
        )
        sections["video"] = res["metrics"]
        all_findings.extend(res["findings"])
        passed = passed and res["passed"]

    if args.hyperframes_dir is not None:
        res = preflight_hyperframes_dir(args.hyperframes_dir)
        sections["hyperframes"] = res["metrics"]
        all_findings.extend(res["findings"])
        passed = passed and res["passed"]

    if args.bpm is not None:
        cuts = _load_cuts(args.cuts, args.beats_json)
        if not cuts:
            parser.error("--bpm requires --cuts or --beats-json.")
        res = check_beat_sync(cuts, bpm=args.bpm, offset=args.beat_offset, tolerance_ms=args.tolerance_ms)
        sections["beat_sync"] = res["metrics"]
        all_findings.extend(res["findings"])
        passed = passed and res["passed"]

    report = {"passed": passed, "metrics": sections, "findings": all_findings}

    if args.report_json is not None:
        args.report_json.parent.mkdir(parents=True, exist_ok=True)
        args.report_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    status = "PASS" if passed else "FAIL"
    print(f"[video_qa] {status} ({len(all_findings)} finding(s))")
    if "video" in sections:
        v = sections["video"]
        print(
            f"  video: {v.get('width')}x{v.get('height')} {v.get('fps')}fps {v.get('video_codec')}/{v.get('pix_fmt')} "
            f"dur={v.get('video_duration')}s av_diff={v.get('av_diff_s')}s "
            f"LUFS={v.get('integrated_lufs')} TP={v.get('true_peak_dbfs')}dBFS"
        )
    if "hyperframes" in sections:
        subs = sections["hyperframes"]["subcompositions"]
        ok_count = sum(1 for s in subs if s["slot_hold_ok"])
        print(f"  hyperframes: {ok_count}/{len(subs)} sub-compositions with valid slot holds")
    if "beat_sync" in sections:
        bs = sections["beat_sync"]
        ok_c = sum(1 for c in bs["cuts"] if c["ok"])
        print(f"  beat_sync: {ok_c}/{len(bs['cuts'])} cuts within +/-{bs['tolerance_ms']}ms of {bs['bpm']} BPM")
    for f in all_findings:
        print(f"  [{f['severity'].upper()}] {f['code']}: {f['message']} -> {f['fix_hint']}")

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
