#!/usr/bin/env python3
"""Constrained EDL schema and pre-render Plan Gate for IKARUS Talking-Head Engine."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

LayoutMode = Literal[
    "full_speaker",
    "side_left_card",
    "side_right_card",
    "punch_zoom_keyword",
    "broll_cutaway",
    "split_compare",
]

CardType = Literal[
    "none",
    "title_lower_third",
    "hero_icon",
    "icon_list",
    "stat_counter",
    "quote_callout",
    "big_keyword",
    "before_after",
]

IconName = Literal["none", "spark", "clock", "chart", "mic", "check", "layers", "caption"]
SfxName = Literal["none", "swoosh"]


class FaceBox(BaseModel):
    """Normalized [0..1] face bounding box center and size at timestamp t."""

    t: float = Field(ge=0.0)
    cx: float = Field(ge=0.0, le=1.0, default=0.50)
    cy: float = Field(ge=0.0, le=1.0, default=0.33)
    w: float = Field(gt=0.0, le=1.0, default=0.22)
    h: float = Field(gt=0.0, le=1.0, default=0.34)


class FaceTrack(BaseModel):
    """Time-series face detections with linear interpolation for smooth camera moves."""

    boxes: list[FaceBox] = Field(default_factory=list)

    def at(self, t: float) -> FaceBox:
        if not self.boxes:
            return FaceBox(t=max(0.0, t), cx=0.50, cy=0.33, w=0.22, h=0.34)
        ordered = sorted(self.boxes, key=lambda b: b.t)
        if t <= ordered[0].t:
            return ordered[0]
        if t >= ordered[-1].t:
            return ordered[-1]
        for a, b in zip(ordered, ordered[1:]):
            if a.t <= t <= b.t:
                span = b.t - a.t
                u = 0.0 if span <= 1e-6 else (t - a.t) / span
                return FaceBox(
                    t=t,
                    cx=a.cx + (b.cx - a.cx) * u,
                    cy=a.cy + (b.cy - a.cy) * u,
                    w=a.w + (b.w - a.w) * u,
                    h=a.h + (b.h - a.h) * u,
                )
        return ordered[-1]


class CaptionChunk(BaseModel):
    """Subtitle phrase anchored to the merged video clock."""

    start: float = Field(ge=0.0)
    end: float = Field(gt=0.0)
    text: str
    highlight: str = ""


class EdlSegment(BaseModel):
    """Single layout + overlay directive anchored to an SRT/transcript time span."""

    id: str
    start: float = Field(ge=0.0)
    end: float = Field(gt=0.0)
    layout: LayoutMode = "full_speaker"
    card_type: CardType = "none"
    tag: str = ""
    title: str = ""
    subtitle: str = ""
    bullets: list[str] = Field(default_factory=list)
    keyword: str = ""
    icon: IconName = "none"
    metric_value: str = ""
    metric_label: str = ""
    left_label: str = "RAW PHONE CLIP"
    right_label: str = "IKARUS EDIT"
    sfx: SfxName = "swoosh"


class TalkingHeadPlan(BaseModel):
    """Complete Edit Decision List compiled to FFmpeg transforms + Chromium overlays."""

    project: str
    aspect: Literal["16:9", "9:16", "1:1"] = "16:9"
    fps: int = Field(default=30, ge=24, le=60)
    duration: float = Field(gt=0.0)
    enhance: Literal["off", "low", "medium"] = "low"
    brand: dict[str, str] = Field(
        default_factory=lambda: {
            "bg": "#070709",
            "surface": "#0E0E13",
            "white": "#FFFFFF",
            "muted": "#A8A8B3",
            "accent": "#E61E32",
            "accent_text": "#FF5B6B",
        }
    )
    segments: list[EdlSegment]
    captions: list[CaptionChunk] = Field(default_factory=list)


def aspect_resolution(aspect: str) -> tuple[int, int]:
    """Return canonical render dimensions for each locked aspect ratio."""
    if aspect == "9:16":
        return 720, 1280
    if aspect == "1:1":
        return 1080, 1080
    return 1280, 720


def run_plan_gate(
    plan: TalkingHeadPlan,
    media_dur: float,
    face_track: FaceTrack,
) -> tuple[bool, list[str], list[str], TalkingHeadPlan]:
    """Hard pre-render QA gate: clamps bounds and rejects weak or broken edit plans."""
    errors: list[str] = []
    warnings: list[str] = []

    target_dur = min(float(plan.duration), float(media_dur))
    if target_dur <= 1.0:
        errors.append(f"Target duration {target_dur:.2f}s is too short to render.")
        return False, errors, warnings, plan

    clamped_segs: list[EdlSegment] = []
    for seg in sorted(plan.segments, key=lambda s: s.start):
        s0 = max(0.0, min(target_dur, seg.start))
        s1 = max(0.0, min(target_dur, seg.end))
        if s1 <= s0:
            errors.append(f"Segment '{seg.id}' has empty/invalid span ({seg.start:.2f} -> {seg.end:.2f}).")
            continue
        clamped_segs.append(seg.model_copy(update={"start": round(s0, 3), "end": round(s1, 3)}))

    if not clamped_segs:
        errors.append("Plan has zero valid segments after clamping.")
        return False, errors, warnings, plan

    # Check overlaps, minimum shot lengths, repeated layouts, and visual drought.
    last_end = 0.0
    streak_layout = ""
    streak_count = 0
    full_speaker_run = 0.0
    drought_limit = 8.0 if target_dur <= 90.0 else 25.0

    for idx, seg in enumerate(clamped_segs):
        is_last = idx == len(clamped_segs) - 1
        if seg.start < last_end - 0.02:
            errors.append(
                f"Segment '{seg.id}' ({seg.start:.2f}s) overlaps previous segment ending at {last_end:.2f}s."
            )
        dur = seg.end - seg.start
        min_dur = 1.4 if is_last else 1.6
        if dur < min_dur:
            errors.append(
                f"Segment '{seg.id}' is too short ({dur:.2f}s < {min_dur:.2f}s anti-strobing floor)."
            )
        last_end = seg.end

        if seg.layout == streak_layout:
            streak_count += 1
        else:
            streak_layout = seg.layout
            streak_count = 1
        if streak_count >= 3:
            errors.append(
                f"Layout '{seg.layout}' repeats {streak_count} times in a row at '{seg.id}'."
            )

        if seg.layout == "full_speaker" and seg.card_type == "none":
            full_speaker_run += dur
            if full_speaker_run > drought_limit:
                errors.append(
                    f"Visual drought of {full_speaker_run:.1f}s (> {drought_limit:.1f}s) at '{seg.id}'."
                )
        else:
            full_speaker_run = 0.0

        # Face-card collision check for split side layouts.
        # Renderer shifts speaker into [0..0.52] on side_left_card and [0.48..1.0] on side_right_card.
        if seg.layout in ("side_left_card", "side_right_card"):
            mid_box = face_track.at((seg.start + seg.end) * 0.5)
            # Check raw face box isn't wildly clipped beyond crop bounds.
            if mid_box.w > 0.48:
                warnings.append(
                    f"Segment '{seg.id}': wide face box ({mid_box.w:.2f}) may crowd side-split framing."
                )
            if mid_box.cy < 0.14 or mid_box.cy > 0.72:
                warnings.append(
                    f"Segment '{seg.id}': unusual face vertical center ({mid_box.cy:.2f})."
                )

    clamped_caps: list[CaptionChunk] = []
    for cap in sorted(plan.captions, key=lambda c: c.start):
        c0 = max(0.0, min(target_dur, cap.start))
        c1 = max(0.0, min(target_dur, cap.end))
        if c1 <= c0:
            warnings.append(f"Dropped empty caption '{cap.text[:24]}'.")
            continue
        if len(cap.text) > 56:
            warnings.append(
                f"Caption '{cap.text[:28]}...' is {len(cap.text)} chars (recommended <= 52 for mobile)."
            )
        clamped_caps.append(cap.model_copy(update={"start": round(c0, 3), "end": round(c1, 3)}))

    clamped_plan = plan.model_copy(
        update={
            "duration": round(target_dur, 3),
            "segments": clamped_segs,
            "captions": clamped_caps,
        }
    )
    return len(errors) == 0, errors, warnings, clamped_plan
