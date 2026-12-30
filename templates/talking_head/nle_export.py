#!/usr/bin/env python3
"""Zero-dependency NLE timeline exporter for DaVinci Resolve Free and Adobe Premiere Pro.

Outputs inside bundle_dir/:
  - base_clean.mp4     (normalized CFR speaker video)
  - overlay_alpha.mov  (ProRes 4444 yuva444p10le straight alpha Chromium HarfBuzz layer)
  - audio_master.wav   (48 kHz stereo mastered audio)
  - captions.srt       (UTF-8 Bangla + English sidecar subtitles)
  - timeline.xml       (FCP7 XML xmeml v5 - native in BOTH Resolve Free and Premiere Pro 2020-2026+)
  - timeline.otio      (OpenTimelineIO Timeline.1 JSON - Resolve 18.5+, Premiere 26.0+, Kdenlive)
  - README_IMPORT.txt  (short import instructions for editors/clients)
"""
from __future__ import annotations

import json
import pathlib
import shutil
import urllib.parse
import xml.etree.ElementTree as ET
from xml.dom import minidom

from templates.talking_head.schema import CaptionChunk, TalkingHeadPlan


def _fmt_srt_time(sec: float) -> str:
    sec = max(0.0, float(sec))
    ms_total = int(round(sec * 1000.0))
    h, rem = divmod(ms_total, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _file_url(path: pathlib.Path) -> str:
    return "file://localhost" + urllib.parse.quote(str(path.resolve()))


def write_srt(captions: list[CaptionChunk], out_path: pathlib.Path) -> pathlib.Path:
    """Write UTF-8 Bangla + English SRT subtitle file."""
    blocks = []
    for idx, cap in enumerate(sorted(captions, key=lambda c: c.start), 1):
        blocks.append(f"{idx}\n{_fmt_srt_time(cap.start)} --> {_fmt_srt_time(cap.end)}\n{cap.text.strip()}\n")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(blocks), encoding="utf-8")
    return out_path


def _add_rate(parent: ET.Element, fps: int) -> None:
    rate = ET.SubElement(parent, "rate")
    ET.SubElement(rate, "timebase").text = str(fps)
    ET.SubElement(rate, "ntsc").text = "FALSE"


def _add_video_track(
    video_el: ET.Element,
    clip_name: str,
    clip_path: pathlib.Path,
    clip_id: str,
    file_id: str,
    width: int,
    height: int,
    fps: int,
    n_frames: int,
    alpha_type: str | None = None,
    markers: list[tuple[int, str, str]] | None = None,
) -> None:
    track = ET.SubElement(video_el, "track")
    item = ET.SubElement(track, "clipitem", id=clip_id)
    ET.SubElement(item, "name").text = clip_name
    ET.SubElement(item, "duration").text = str(n_frames)
    _add_rate(item, fps)
    ET.SubElement(item, "start").text = "0"
    ET.SubElement(item, "end").text = str(n_frames)
    ET.SubElement(item, "in").text = "0"
    ET.SubElement(item, "out").text = str(n_frames)
    if alpha_type:
        ET.SubElement(item, "alphatype").text = alpha_type

    f_el = ET.SubElement(item, "file", id=file_id)
    ET.SubElement(f_el, "name").text = clip_path.name
    ET.SubElement(f_el, "pathurl").text = _file_url(clip_path)
    _add_rate(f_el, fps)
    ET.SubElement(f_el, "duration").text = str(n_frames)
    media = ET.SubElement(f_el, "media")
    v_el = ET.SubElement(media, "video")
    sc = ET.SubElement(v_el, "samplecharacteristics")
    _add_rate(sc, fps)
    ET.SubElement(sc, "width").text = str(width)
    ET.SubElement(sc, "height").text = str(height)

    if markers:
        for frame_pos, name, comment in markers:
            mk = ET.SubElement(item, "marker")
            ET.SubElement(mk, "name").text = name
            ET.SubElement(mk, "comment").text = comment
            ET.SubElement(mk, "in").text = str(frame_pos)
            ET.SubElement(mk, "out").text = "-1"


def write_fcp7_xml(
    plan: TalkingHeadPlan,
    width: int,
    height: int,
    base_video: pathlib.Path,
    overlay_mov: pathlib.Path,
    audio_wav: pathlib.Path,
    out_xml: pathlib.Path,
) -> pathlib.Path:
    """Write FCP7 XML (xmeml v5) compatible with DaVinci Resolve Free and Premiere Pro."""
    fps = int(plan.fps)
    n_frames = max(1, round(plan.duration * fps))

    root = ET.Element("xmeml", version="5")
    seq = ET.SubElement(root, "sequence", id=f"seq-{plan.project}")
    ET.SubElement(seq, "name").text = plan.project
    ET.SubElement(seq, "duration").text = str(n_frames)
    _add_rate(seq, fps)

    tc = ET.SubElement(seq, "timecode")
    _add_rate(tc, fps)
    ET.SubElement(tc, "string").text = "00:00:00:00"
    ET.SubElement(tc, "frame").text = "0"
    ET.SubElement(tc, "displayformat").text = "NDF"

    media = ET.SubElement(seq, "media")
    video = ET.SubElement(media, "video")
    fmt = ET.SubElement(video, "format")
    sc = ET.SubElement(fmt, "samplecharacteristics")
    _add_rate(sc, fps)
    ET.SubElement(sc, "width").text = str(width)
    ET.SubElement(sc, "height").text = str(height)
    ET.SubElement(sc, "pixelaspectratio").text = "square"

    markers = [
        (max(0, min(n_frames - 1, round(s.start * fps))), s.id, f"{s.layout} | {s.card_type} | {s.tag}")
        for s in plan.segments
    ]
    _add_video_track(
        video, "base_clean.mp4", base_video, "clip-base", "file-base", width, height, fps, n_frames, markers=markers
    )
    _add_video_track(
        video,
        "overlay_alpha.mov",
        overlay_mov,
        "clip-overlay",
        "file-overlay",
        width,
        height,
        fps,
        n_frames,
        alpha_type="straight",
    )

    audio = ET.SubElement(media, "audio")
    afmt = ET.SubElement(audio, "format")
    asc = ET.SubElement(afmt, "samplecharacteristics")
    ET.SubElement(asc, "depth").text = "16"
    ET.SubElement(asc, "samplerate").text = "48000"

    atrack = ET.SubElement(audio, "track")
    aitem = ET.SubElement(atrack, "clipitem", id="clip-audio-1")
    ET.SubElement(aitem, "name").text = "audio_master.wav"
    ET.SubElement(aitem, "duration").text = str(n_frames)
    _add_rate(aitem, fps)
    ET.SubElement(aitem, "start").text = "0"
    ET.SubElement(aitem, "end").text = str(n_frames)
    ET.SubElement(aitem, "in").text = "0"
    ET.SubElement(aitem, "out").text = str(n_frames)
    af = ET.SubElement(aitem, "file", id="file-audio")
    ET.SubElement(af, "name").text = audio_wav.name
    ET.SubElement(af, "pathurl").text = _file_url(audio_wav)
    _add_rate(af, fps)
    ET.SubElement(af, "duration").text = str(n_frames)
    amedia = ET.SubElement(af, "media")
    au = ET.SubElement(amedia, "audio")
    ausc = ET.SubElement(au, "samplecharacteristics")
    ET.SubElement(ausc, "depth").text = "16"
    ET.SubElement(ausc, "samplerate").text = "48000"
    ET.SubElement(au, "channelcount").text = "2"

    raw_bytes = ET.tostring(root, encoding="utf-8")
    pretty = minidom.parseString(raw_bytes).toprettyxml(indent="  ", encoding="utf-8")
    out_xml.parent.mkdir(parents=True, exist_ok=True)
    out_xml.write_bytes(pretty)
    return out_xml


def write_otio(
    plan: TalkingHeadPlan,
    base_video: pathlib.Path,
    overlay_mov: pathlib.Path,
    audio_wav: pathlib.Path,
    out_otio: pathlib.Path,
) -> pathlib.Path:
    """Write stdlib OpenTimelineIO Timeline.1 JSON (Resolve 18.5+, Premiere 26.0+, Kdenlive)."""
    fps = float(plan.fps)
    n_frames = max(1, round(plan.duration * fps))

    def _range(start: float, dur: float) -> dict:
        return {
            "OTIO_SCHEMA": "TimeRange.1",
            "duration": {"OTIO_SCHEMA": "RationalTime.1", "rate": fps, "value": dur},
            "start_time": {"OTIO_SCHEMA": "RationalTime.1", "rate": fps, "value": start},
        }

    def _clip(name: str, path: pathlib.Path, markers: list | None = None) -> dict:
        return {
            "OTIO_SCHEMA": "Clip.2",
            "name": name,
            "source_range": _range(0.0, float(n_frames)),
            "media_references": {
                "DEFAULT_MEDIA": {
                    "OTIO_SCHEMA": "ExternalReference.1",
                    "target_url": _file_url(path),
                    "available_range": _range(0.0, float(n_frames)),
                }
            },
            "active_media_reference_key": "DEFAULT_MEDIA",
            "markers": markers or [],
        }

    markers = [
        {
            "OTIO_SCHEMA": "Marker.2",
            "name": s.id,
            "comment": f"{s.layout} | {s.card_type} | {s.tag}",
            "color": "RED",
            "marked_range": _range(float(round(s.start * fps)), 0.0),
        }
        for s in plan.segments
    ]

    doc = {
        "OTIO_SCHEMA": "Timeline.1",
        "name": plan.project,
        "global_start_time": {"OTIO_SCHEMA": "RationalTime.1", "rate": fps, "value": 0.0},
        "tracks": {
            "OTIO_SCHEMA": "Stack.1",
            "name": "tracks",
            "children": [
                {
                    "OTIO_SCHEMA": "Track.1",
                    "name": "V1_Speaker",
                    "kind": "Video",
                    "children": [_clip("base_clean.mp4", base_video, markers=markers)],
                },
                {
                    "OTIO_SCHEMA": "Track.1",
                    "name": "V2_Overlay_Alpha",
                    "kind": "Video",
                    "children": [_clip("overlay_alpha.mov", overlay_mov)],
                },
                {
                    "OTIO_SCHEMA": "Track.1",
                    "name": "A1_Master_Audio",
                    "kind": "Audio",
                    "children": [_clip("audio_master.wav", audio_wav)],
                },
            ],
        },
    }
    out_otio.parent.mkdir(parents=True, exist_ok=True)
    out_otio.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    return out_otio


def write_import_note(plan: TalkingHeadPlan, out_txt: pathlib.Path) -> pathlib.Path:
    note = f"""IKARUS Motion - Editable NLE Timeline Bundle
Project: {plan.project}
Frame Rate: {plan.fps} fps (set your NLE project frame rate BEFORE importing)
Aspect: {plan.aspect}

How to import (zero paid plugins):
- DaVinci Resolve Free / Studio: File > Import > Timeline > timeline.xml (uncheck 'Use sizing information' if reframing V1 manually).
- Adobe Premiere Pro (2020-2026+): File > Import > timeline.xml (or timeline.otio on Premiere 26.0+).
- Captions: Drag captions.srt onto a Subtitle track (note: Bangla conjuncts are already baked cleanly inside V2 overlay_alpha.mov).
- If you move this folder, relink media files to this same bundle directory.
"""
    out_txt.parent.mkdir(parents=True, exist_ok=True)
    out_txt.write_text(note, encoding="utf-8")
    return out_txt


def export_nle_bundle(
    plan: TalkingHeadPlan,
    width: int,
    height: int,
    norm_video: pathlib.Path,
    overlay_mov: pathlib.Path,
    master_wav: pathlib.Path,
    bundle_dir: pathlib.Path,
) -> dict:
    """Assemble full editable Resolve Free + Premiere Pro handoff folder."""
    bundle_dir.mkdir(parents=True, exist_ok=True)
    dst_base = bundle_dir / "base_clean.mp4"
    dst_ov = bundle_dir / "overlay_alpha.mov"
    dst_aud = bundle_dir / "audio_master.wav"

    if norm_video.resolve() != dst_base.resolve():
        shutil.copy2(norm_video, dst_base)
    if overlay_mov.resolve() != dst_ov.resolve():
        shutil.copy2(overlay_mov, dst_ov)
    if master_wav.resolve() != dst_aud.resolve():
        shutil.copy2(master_wav, dst_aud)

    srt_path = write_srt(plan.captions, bundle_dir / "captions.srt")
    xml_path = write_fcp7_xml(plan, width, height, dst_base, dst_ov, dst_aud, bundle_dir / "timeline.xml")
    otio_path = write_otio(plan, dst_base, dst_ov, dst_aud, bundle_dir / "timeline.otio")
    note_path = write_import_note(plan, bundle_dir / "README_IMPORT.txt")

    return {
        "bundle_dir": str(bundle_dir),
        "base_video": str(dst_base),
        "overlay_alpha": str(dst_ov),
        "audio_master": str(dst_aud),
        "captions_srt": str(srt_path),
        "timeline_xml": str(xml_path),
        "timeline_otio": str(otio_path),
        "import_note": str(note_path),
    }
