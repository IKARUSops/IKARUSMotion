#!/usr/bin/env python3
"""Constrained EDL schema, Plan Gate, and 0-100 deterministic rubric evaluator."""
from __future__ import annotations

import re
from typing import Literal, Optional

from pydantic import BaseModel, Field

LayoutMode = Literal[
    "full_speaker",
    "side_left_card",
    "side_right_card",
    "punch_zoom_keyword",
    "broll_cutaway",
    "split_compare",
    "corner_image",
    "split_50_50_top_board",
]

CardType = Literal[
    "none",
    "title_lower_third",
    "hero_icon",
    "icon_list",
    "checklist",
    "stat_counter",
    "quote_callout",
    "big_keyword",
    "before_after",
    "image_slot",
]

ThemePreset = Literal["obsidian_red", "paper_clean"]
IconName = Literal["none", "spark", "clock", "chart", "mic", "check", "layers", "caption", "calendar", "pin", "users"]
SfxName = Literal["none", "swoosh"]
PlatformMode = Literal["youtube", "reels", "shorts", "tiktok"]
MusicStyle = Literal["subtle_pulse", "warm_pad", "none"]
ColorPreset = Literal["none", "clean_studio"]
Severity = Literal["error", "warning"]

THEME_PALETTES: dict[str, dict[str, str]] = {
    "obsidian_red": {
        "bg": "#070709",
        "surface": "#0E0E13",
        "white": "#FFFFFF",
        "muted": "#A8A8B3",
        "accent": "#E61E32",
        "accent_text": "#FF5B6B",
    },
    "paper_clean": {
        "bg": "#F7F5F0",
        "surface": "#FFFFFF",
        "white": "#141418",
        "muted": "#4B4B57",
        "accent": "#E61E32",
        "accent_text": "#C41628",
    },
}

_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


class Finding(BaseModel):
    """Structured validator output with machine-actionable fix hints."""

    code: str
    severity: Severity
    segment_id: Optional[str] = None
    message: str
    fix_hint: str


class FaceBox(BaseModel):
    """Normalized [0..1] face bounding box center and size at timestamp t."""

    t: float = Field(ge=0.0)
    cx: float = Field(ge=0.0, le=1.0, default=0.50)
    cy: float = Field(ge=0.0, le=1.0, default=0.33)
    w: float = Field(gt=0.0, le=1.0, default=0.22)
    h: float = Field(gt=0.0, le=1.0, default=0.34)


class FaceTrack(BaseModel):
    """Time-series face detections with explicit provenance and interpolation."""

    boxes: list[FaceBox] = Field(default_factory=list)
    source: Literal["opencv", "fallback", "manual"] = "fallback"
    coverage_ratio: float = Field(default=0.0, ge=0.0, le=1.0)
    error: Optional[str] = None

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
    zoom_level: Optional[float] = Field(default=None, ge=1.0, le=1.5)
    broll_path: str = ""
    broll_focus: Optional[list[float]] = None  # [x0, y0, x1, y1] normalized 0..1
    image_need: str = ""  # Editorial drop-zone description when photo is pending
    step_index: Optional[int] = Field(default=None, ge=1, le=9)
    step_total: Optional[int] = Field(default=None, ge=2, le=9)
    sfx: SfxName = "swoosh"


class TalkingHeadPlan(BaseModel):
    """Complete Edit Decision List compiled to FFmpeg transforms + Chromium overlays."""

    schema_version: str = "2.1"
    project: str
    aspect: Literal["16:9", "9:16", "1:1"] = "16:9"
    platform: PlatformMode = "youtube"
    theme: ThemePreset = "obsidian_red"
    framed_speaker: bool = False
    fps: int = Field(default=30, ge=24, le=60)
    duration: float = Field(gt=0.0)
    enhance: Literal["off", "low", "medium"] = "low"
    color_preset: ColorPreset = "none"
    music_style: MusicStyle = "subtle_pulse"
    trim_silences: bool = False
    brand: dict[str, str] = Field(default_factory=lambda: dict(THEME_PALETTES["obsidian_red"]))
    segments: list[EdlSegment]
    captions: list[CaptionChunk] = Field(default_factory=list)


def aspect_resolution(aspect: str) -> tuple[int, int]:
    """Return canonical render dimensions for each locked aspect ratio."""
    if aspect == "9:16":
        return 720, 1280
    if aspect == "1:1":
        return 1080, 1080
    return 1280, 720


def _rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = _rel_luminance(fg), _rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def run_plan_gate_structured(
    plan: TalkingHeadPlan,
    media_dur: float,
    face_track: Optional[FaceTrack] = None,
) -> tuple[bool, list[Finding], TalkingHeadPlan]:
    """Hard pre-render QA gate returning structured findings with fix hints."""
    findings: list[Finding] = []
    ft = face_track or FaceTrack()

    if plan.duration > media_dur + 0.10:
        findings.append(
            Finding(
                code="PLAN_EXCEEDS_MEDIA",
                severity="warning",
                message=f"Plan duration {plan.duration:.2f}s exceeds media {media_dur:.2f}s; clamping.",
                fix_hint=f"Set plan.duration <= {media_dur:.2f} or provide longer footage.",
            )
        )

    target_dur = min(float(plan.duration), float(media_dur))
    if target_dur <= 1.0:
        findings.append(
            Finding(
                code="DURATION_TOO_SHORT",
                severity="error",
                message=f"Target duration {target_dur:.2f}s is too short to render.",
                fix_hint="Provide footage and plan duration > 1.0s.",
            )
        )
        return False, findings, plan

    # Validate brand hex format and dark-mode accent text contrast (WCAG AA >= 4.5:1)
    bg_hex = plan.brand.get("bg", "#070709")
    for k, v in plan.brand.items():
        if not _HEX_RE.match(str(v)):
            findings.append(
                Finding(
                    code="BRAND_INVALID_HEX",
                    severity="warning",
                    message=f"Brand color '{k}'='{v}' is not #RRGGBB.",
                    fix_hint=f"Set brand.{k} to a 6-digit hex color like #E61E32.",
                )
            )
    acc_txt = plan.brand.get("accent_text", "#FF5B6B")
    if _HEX_RE.match(bg_hex) and _HEX_RE.match(acc_txt):
        cr = _contrast_ratio(acc_txt, bg_hex)
        if cr < 4.5:
            findings.append(
                Finding(
                    code="BRAND_LOW_CONTRAST",
                    severity="warning",
                    message=f"brand.accent_text ({acc_txt}) vs bg ({bg_hex}) contrast is {cr:.2f}:1 (<4.5:1).",
                    fix_hint="Use #FF5B6B or brighter for small accent text on dark backgrounds.",
                )
            )

    clamped_segs: list[EdlSegment] = []
    for seg in sorted(plan.segments, key=lambda s: s.start):
        s0 = max(0.0, min(target_dur, seg.start))
        s1 = max(0.0, min(target_dur, seg.end))
        if s1 <= s0:
            findings.append(
                Finding(
                    code="SEG_EMPTY",
                    severity="error",
                    segment_id=seg.id,
                    message=f"Segment '{seg.id}' has empty/invalid span ({seg.start:.2f} -> {seg.end:.2f}).",
                    fix_hint="Ensure 0 <= start < end <= duration.",
                )
            )
            continue
        clamped_segs.append(seg.model_copy(update={"start": round(s0, 3), "end": round(s1, 3)}))

    if not clamped_segs:
        findings.append(
            Finding(
                code="NO_VALID_SEGMENTS",
                severity="error",
                message="Plan has zero valid segments after clamping.",
                fix_hint="Add at least one valid EdlSegment spanning [0, duration].",
            )
        )
        return False, findings, plan

    # Timeline start/end coverage checks
    if clamped_segs[0].start > 0.15:
        findings.append(
            Finding(
                code="TIMELINE_LATE_START",
                severity="warning",
                segment_id=clamped_segs[0].id,
                message=f"First segment starts at {clamped_segs[0].start:.2f}s instead of 0.00s.",
                fix_hint="Start the opening hook segment at 0.0s.",
            )
        )

    last_end = 0.0
    streak_layout = ""
    streak_count = 0
    full_speaker_run = 0.0
    drought_limit = 8.0 if target_dur <= 90.0 else 25.0

    for idx, seg in enumerate(clamped_segs):
        is_last = idx == len(clamped_segs) - 1
        if idx > 0 and seg.start > last_end + 0.15:
            findings.append(
                Finding(
                    code="TIMELINE_GAP",
                    severity="warning",
                    segment_id=seg.id,
                    message=f"Unassigned gap from {last_end:.2f}s to {seg.start:.2f}s.",
                    fix_hint="Close the gap by adjusting adjacent segment start/end times.",
                )
            )
        if seg.start < last_end - 0.02:
            findings.append(
                Finding(
                    code="SEG_OVERLAP",
                    severity="error",
                    segment_id=seg.id,
                    message=f"Segment '{seg.id}' ({seg.start:.2f}s) overlaps previous ending at {last_end:.2f}s.",
                    fix_hint=f"Set '{seg.id}'.start >= {last_end:.2f}.",
                )
            )
        dur = seg.end - seg.start
        min_dur = 1.4 if is_last else 1.6
        if dur < min_dur:
            findings.append(
                Finding(
                    code="SEG_TOO_SHORT",
                    severity="error",
                    segment_id=seg.id,
                    message=f"Segment '{seg.id}' is {dur:.2f}s (< {min_dur:.2f}s anti-strobing floor).",
                    fix_hint=f"Extend '{seg.id}' to at least {min_dur:.2f}s or merge it.",
                )
            )
        last_end = seg.end

        # Consecutive layout repetition check
        if seg.layout == streak_layout:
            streak_count += 1
        else:
            streak_layout = seg.layout
            streak_count = 1
        if streak_count >= 3:
            findings.append(
                Finding(
                    code="LAYOUT_REPEAT_STREAK",
                    severity="error",
                    segment_id=seg.id,
                    message=f"Layout '{seg.layout}' repeats {streak_count} times in a row at '{seg.id}'.",
                    fix_hint="Alternate side_left_card / side_right_card / punch_zoom_keyword / broll_cutaway.",
                )
            )

        # Visual drought check
        if seg.layout == "full_speaker" and seg.card_type == "none":
            full_speaker_run += dur
            if full_speaker_run > drought_limit:
                findings.append(
                    Finding(
                        code="VISUAL_DROUGHT",
                        severity="error",
                        segment_id=seg.id,
                        message=f"Visual drought of {full_speaker_run:.1f}s (> {drought_limit:.1f}s) at '{seg.id}'.",
                        fix_hint="Insert an info card, zoom punch-in, or broll_cutaway.",
                    )
                )
        else:
            full_speaker_run = 0.0

        # Frame-0 hook rule
        if idx == 0 and seg.layout == "full_speaker" and seg.card_type == "none" and dur > 3.0:
            findings.append(
                Finding(
                    code="WEAK_HOOK_FRAME0",
                    severity="warning",
                    segment_id=seg.id,
                    message=f"Opening {dur:.1f}s stays bare full_speaker with no visual hook.",
                    fix_hint="Use split_compare, a title card, or punch_zoom_keyword inside 0-3s.",
                )
            )

        # Per-card required-field validation
        if seg.card_type == "stat_counter" and not seg.metric_value.strip():
            findings.append(
                Finding(
                    code="CARD_MISSING_METRIC",
                    severity="error",
                    segment_id=seg.id,
                    message=f"stat_counter segment '{seg.id}' is missing metric_value.",
                    fix_hint="Populate metric_value (e.g., '$35' or '3.2x').",
                )
            )
        if seg.card_type == "big_keyword" and not (seg.keyword.strip() or seg.title.strip()):
            findings.append(
                Finding(
                    code="CARD_MISSING_KEYWORD",
                    severity="error",
                    segment_id=seg.id,
                    message=f"big_keyword segment '{seg.id}' is missing keyword.",
                    fix_hint="Set keyword to a 1-3 word emphasis phrase.",
                )
            )
        if seg.card_type in ("icon_list", "checklist") and not seg.bullets:
            findings.append(
                Finding(
                    code="CARD_MISSING_BULLETS",
                    severity="error",
                    segment_id=seg.id,
                    message=f"{seg.card_type} segment '{seg.id}' has empty bullets list.",
                    fix_hint="Provide 2 to 4 short bullet strings.",
                )
            )
        if seg.card_type == "image_slot" and not (seg.image_need.strip() or seg.broll_path.strip()):
            findings.append(
                Finding(
                    code="IMAGE_SLOT_EMPTY",
                    severity="warning",
                    segment_id=seg.id,
                    message=f"image_slot segment '{seg.id}' has neither image_need nor broll_path.",
                    fix_hint="Set image_need to describe the needed photo or attach broll_path.",
                )
            )
        if seg.card_type in ("title_lower_third", "quote_callout") and not seg.title.strip():
            findings.append(
                Finding(
                    code="CARD_MISSING_TITLE",
                    severity="error",
                    segment_id=seg.id,
                    message=f"{seg.card_type} segment '{seg.id}' is missing title.",
                    fix_hint="Populate seg.title with a short headline.",
                )
            )
        if seg.layout == "broll_cutaway" and not seg.broll_path.strip():
            findings.append(
                Finding(
                    code="BROLL_MISSING_PATH",
                    severity="error",
                    segment_id=seg.id,
                    message=f"broll_cutaway segment '{seg.id}' has empty broll_path.",
                    fix_hint="Set broll_path to a real local screenshot/image or switch layout.",
                )
            )
        if seg.broll_focus is not None:
            if len(seg.broll_focus) != 4 or not (
                0.0 <= seg.broll_focus[0] < seg.broll_focus[2] <= 1.0
                and 0.0 <= seg.broll_focus[1] < seg.broll_focus[3] <= 1.0
            ):
                findings.append(
                    Finding(
                        code="BROLL_BAD_FOCUS",
                        severity="error",
                        segment_id=seg.id,
                        message=f"broll_focus on '{seg.id}' must be [x0,y0,x1,y1] in 0..1 with x0<x1, y0<y1.",
                        fix_hint="Use normalized box e.g. [0.1, 0.2, 0.9, 0.7] or set null.",
                    )
                )

        # Face-card geometry check
        if seg.layout in ("side_left_card", "side_right_card"):
            mid_box = ft.at((seg.start + seg.end) * 0.5)
            if mid_box.w > 0.48:
                findings.append(
                    Finding(
                        code="FACE_TOO_WIDE",
                        severity="warning",
                        segment_id=seg.id,
                        message=f"Wide face box ({mid_box.w:.2f}) may crowd side-split framing.",
                        fix_hint="Lower side zoom or switch to punch_zoom_keyword/broll_cutaway.",
                    )
                )
            if mid_box.cy < 0.14 or mid_box.cy > 0.72:
                findings.append(
                    Finding(
                        code="FACE_OFF_CENTER_Y",
                        severity="warning",
                        segment_id=seg.id,
                        message=f"Unusual face vertical center ({mid_box.cy:.2f}).",
                        fix_hint="Verify camera framing or face_track.json.",
                    )
                )

    if last_end < target_dur - 0.25:
        findings.append(
            Finding(
                code="TIMELINE_TRAILING_GAP",
                severity="warning",
                message=f"Last segment ends at {last_end:.2f}s before video end {target_dur:.2f}s.",
                fix_hint=f"Extend the final segment end to {target_dur:.2f}s.",
            )
        )

    # Captions validation (overlap, length, CPS, highlight presence)
    clamped_caps: list[CaptionChunk] = []
    last_cap_end = 0.0
    for cap in sorted(plan.captions, key=lambda c: c.start):
        c0 = max(0.0, min(target_dur, cap.start))
        c1 = max(0.0, min(target_dur, cap.end))
        if c1 <= c0:
            findings.append(
                Finding(
                    code="CAP_EMPTY",
                    severity="warning",
                    message=f"Dropped empty caption '{cap.text[:24]}'.",
                    fix_hint="Ensure 0 <= start < end <= duration.",
                )
            )
            continue
        cdur = c1 - c0
        if c0 < last_cap_end - 0.03:
            findings.append(
                Finding(
                    code="CAP_OVERLAP",
                    severity="warning",
                    message=f"Caption '{cap.text[:24]}' overlaps previous caption ending at {last_cap_end:.2f}s.",
                    fix_hint="Trim previous caption end or shift start forward.",
                )
            )
        if cdur < 0.5:
            findings.append(
                Finding(
                    code="CAP_TOO_SHORT",
                    severity="warning",
                    message=f"Caption '{cap.text[:24]}' lasts only {cdur:.2f}s (<0.5s).",
                    fix_hint="Merge with adjacent caption or extend duration >= 0.5s.",
                )
            )
        max_len = 44 if plan.aspect == "9:16" else 56
        if len(cap.text) > max_len:
            findings.append(
                Finding(
                    code="CAP_TOO_LONG",
                    severity="warning",
                    message=f"Caption '{cap.text[:28]}...' is {len(cap.text)} chars (recommended <= {max_len}).",
                    fix_hint="Split into two shorter 2-5 word caption chunks.",
                )
            )
        cps = len(cap.text) / max(0.1, cdur)
        if cps > 24.0:
            findings.append(
                Finding(
                    code="CAP_FAST_CPS",
                    severity="warning",
                    message=f"Caption '{cap.text[:24]}' reads at {cps:.1f} chars/sec (>24 CPS).",
                    fix_hint="Shorten wording or widen its end timestamp.",
                )
            )
        if cap.highlight and cap.highlight not in cap.text:
            findings.append(
                Finding(
                    code="CAP_BAD_HIGHLIGHT",
                    severity="warning",
                    message=f"Highlight '{cap.highlight}' not found in caption '{cap.text[:28]}'.",
                    fix_hint="Match highlight substring exactly (case-sensitive) or clear highlight.",
                )
            )
        last_cap_end = c1
        clamped_caps.append(cap.model_copy(update={"start": round(c0, 3), "end": round(c1, 3)}))

    clamped_plan = plan.model_copy(
        update={
            "duration": round(target_dur, 3),
            "segments": clamped_segs,
            "captions": clamped_caps,
        }
    )
    ok = not any(f.severity == "error" for f in findings)
    return ok, findings, clamped_plan


def run_plan_gate(
    plan: TalkingHeadPlan,
    media_dur: float,
    face_track: FaceTrack,
) -> tuple[bool, list[str], list[str], TalkingHeadPlan]:
    """Backwards-compatible Plan Gate wrapper returning (ok, errors, warnings, clamped_plan)."""
    ok, findings, clamped = run_plan_gate_structured(plan, media_dur, face_track)
    errors = [f.message for f in findings if f.severity == "error"]
    warnings = [f.message for f in findings if f.severity == "warning"]
    return ok, errors, warnings, clamped


def evaluate_plan(
    plan: TalkingHeadPlan,
    media_dur: float,
    face_track: Optional[FaceTrack] = None,
) -> dict:
    """Deterministic 0-100 rubric scorer for bounded planner-evaluator loops."""
    ft = face_track or FaceTrack()
    ok, findings, clamped = run_plan_gate_structured(plan, media_dur, ft)
    codes = [f.code for f in findings]

    hook = 20
    if "WEAK_HOOK_FRAME0" in codes:
        hook -= 10
    if "TIMELINE_LATE_START" in codes:
        hook -= 5

    pacing = 20
    pacing -= 10 * codes.count("SEG_TOO_SHORT")
    pacing -= 10 * codes.count("LAYOUT_REPEAT_STREAK")
    pacing -= 10 * codes.count("VISUAL_DROUGHT")
    pacing -= 3 * codes.count("TIMELINE_GAP")
    pacing -= 3 * codes.count("TIMELINE_TRAILING_GAP")
    distinct_layouts = len({s.layout for s in clamped.segments})
    if len(clamped.segments) >= 4 and distinct_layouts < 3:
        pacing -= 5

    cards = 20
    for c in ("CARD_MISSING_METRIC", "CARD_MISSING_KEYWORD", "CARD_MISSING_BULLETS", "CARD_MISSING_TITLE", "BROLL_MISSING_PATH", "BROLL_BAD_FOCUS"):
        cards -= 10 * codes.count(c)
    if "BRAND_LOW_CONTRAST" in codes:
        cards -= 4

    captions = 20
    captions -= 4 * codes.count("CAP_OVERLAP")
    captions -= 3 * codes.count("CAP_TOO_SHORT")
    captions -= 3 * codes.count("CAP_TOO_LONG")
    captions -= 3 * codes.count("CAP_FAST_CPS")
    captions -= 2 * codes.count("CAP_BAD_HIGHLIGHT")

    framing = 20
    framing -= 6 * codes.count("FACE_TOO_WIDE")
    framing -= 5 * codes.count("FACE_OFF_CENTER_Y")
    if ft.source == "fallback":
        framing -= 2  # small honest note when OpenCV/MediaPipe wasn't available

    dims = {
        "hook": max(0, hook),
        "pacing": max(0, pacing),
        "cards": max(0, cards),
        "captions": max(0, captions),
        "framing": max(0, framing),
    }
    total = sum(dims.values())
    return {
        "ok": ok,
        "score": total,
        "max_score": 100,
        "dimensions": dims,
        "error_count": sum(1 for f in findings if f.severity == "error"),
        "warning_count": sum(1 for f in findings if f.severity == "warning"),
        "findings": [f.model_dump() for f in findings],
        "face_source": ft.source,
    }
