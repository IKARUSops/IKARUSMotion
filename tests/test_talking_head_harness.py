#!/usr/bin/env python3
"""20-case golden & adversarial regression suite for the IKARUS Talking-Head harness."""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from templates.talking_head.ingest import parse_srt, remap_captions
from templates.talking_head.nle_export import write_fcp7_xml, write_otio, write_srt
from templates.talking_head.schema import (
    CaptionChunk,
    EdlSegment,
    FaceBox,
    FaceTrack,
    TalkingHeadPlan,
    evaluate_plan,
    run_plan_gate_structured,
)


def _base_plan(**overrides) -> TalkingHeadPlan:
    segs = overrides.pop(
        "segments",
        [
            EdlSegment(id="s1", start=0.0, end=3.0, layout="split_compare", card_type="before_after", title="Hook"),
            EdlSegment(id="s2", start=3.0, end=6.0, layout="side_left_card", card_type="title_lower_third", title="Title", subtitle="Sub"),
            EdlSegment(id="s3", start=6.0, end=9.0, layout="side_right_card", card_type="icon_list", title="List", bullets=["One", "Two"]),
            EdlSegment(id="s4", start=9.0, end=12.0, layout="punch_zoom_keyword", card_type="big_keyword", keyword="FAST", zoom_level=1.22),
            EdlSegment(id="s5", start=12.0, end=15.0, layout="side_left_card", card_type="stat_counter", metric_value="$35", metric_label="Single", title="Offer"),
        ],
    )
    caps = overrides.pop(
        "captions",
        [
            CaptionChunk(start=0.2, end=2.8, text="Raw clip to client Reel.", highlight="Reel"),
            CaptionChunk(start=3.2, end=5.8, text="Clean titles in 48 hours.", highlight="48 hours"),
        ],
    )
    defaults = dict(project="test_proj", aspect="16:9", platform="youtube", duration=15.0, segments=segs, captions=caps)
    defaults.update(overrides)
    return TalkingHeadPlan(**defaults)


def _codes(findings) -> set[str]:
    return {f.code for f in findings}


class TalkingHeadHarnessTests(unittest.TestCase):
    # --- 5 Golden Passing Plans ---
    def test_01_golden_sample_plan_passes_high_score(self):
        sample = pathlib.Path(REPO_ROOT / "templates/talking_head/sample_plan.json")
        plan = TalkingHeadPlan.model_validate_json(sample.read_text(encoding="utf-8"))
        res = evaluate_plan(plan, media_dur=16.0, face_track=FaceTrack(source="opencv", coverage_ratio=1.0))
        self.assertTrue(res["ok"], res["findings"])
        self.assertGreaterEqual(res["score"], 90)

    def test_02_golden_16x9_english(self):
        plan = _base_plan()
        res = evaluate_plan(plan, media_dur=15.0, face_track=FaceTrack(source="opencv", coverage_ratio=1.0))
        self.assertTrue(res["ok"])
        self.assertEqual(res["error_count"], 0)
        self.assertEqual(res["score"], 100)

    def test_03_golden_9x16_reels_english(self):
        plan = _base_plan(aspect="9:16", platform="reels")
        res = evaluate_plan(plan, media_dur=15.0, face_track=FaceTrack(source="opencv", coverage_ratio=0.95))
        self.assertTrue(res["ok"])
        self.assertGreaterEqual(res["score"], 95)

    def test_04_golden_9x16_bangla_captions(self):
        plan = _base_plan(
            aspect="9:16",
            platform="tiktok",
            captions=[
                CaptionChunk(start=0.2, end=2.8, text="বাংলা ক্যাপশন একদম পরিষ্কার", highlight="ক্যাপশন"),
                CaptionChunk(start=3.2, end=5.8, text="দ্রুত ডেলিভারি ৪৮ ঘণ্টায়", highlight="৪৮"),
            ],
        )
        ok, findings, _ = run_plan_gate_structured(plan, media_dur=15.0)
        self.assertTrue(ok, findings)

    def test_05_golden_broll_cutaway_with_focus(self):
        segs = [
            EdlSegment(id="s1", start=0.0, end=3.0, layout="broll_cutaway", broll_path="docs/assets/erp_dashboard.jpg", broll_focus=[0.1, 0.2, 0.9, 0.8]),
            EdlSegment(id="s2", start=3.0, end=6.0, layout="side_left_card", card_type="title_lower_third", title="Demo"),
        ]
        plan = _base_plan(duration=6.0, segments=segs)
        ok, findings, _ = run_plan_gate_structured(plan, media_dur=6.0)
        self.assertTrue(ok, findings)

    # --- 15 Adversarial / Edge-Case Tests ---
    def test_06_rejects_overlapping_segments(self):
        segs = [
            EdlSegment(id="a", start=0.0, end=4.0, layout="full_speaker"),
            EdlSegment(id="b", start=3.5, end=7.0, layout="side_left_card", card_type="title_lower_third", title="X"),
        ]
        ok, f, _ = run_plan_gate_structured(_base_plan(duration=7.0, segments=segs), 7.0)
        self.assertFalse(ok)
        self.assertIn("SEG_OVERLAP", _codes(f))

    def test_07_warns_on_timeline_gap(self):
        segs = [
            EdlSegment(id="a", start=0.0, end=3.0, layout="split_compare", card_type="before_after"),
            EdlSegment(id="b", start=4.0, end=7.0, layout="side_left_card", card_type="title_lower_third", title="X"),
        ]
        ok, f, _ = run_plan_gate_structured(_base_plan(duration=7.0, segments=segs), 7.0)
        self.assertTrue(ok)
        self.assertIn("TIMELINE_GAP", _codes(f))

    def test_08_rejects_strobing_short_segment(self):
        segs = [
            EdlSegment(id="a", start=0.0, end=0.8, layout="split_compare"),
            EdlSegment(id="b", start=0.8, end=4.0, layout="side_left_card", card_type="title_lower_third", title="X"),
        ]
        ok, f, _ = run_plan_gate_structured(_base_plan(duration=4.0, segments=segs), 4.0)
        self.assertFalse(ok)
        self.assertIn("SEG_TOO_SHORT", _codes(f))

    def test_09_rejects_three_repeated_layouts(self):
        segs = [
            EdlSegment(id="a", start=0.0, end=2.5, layout="side_left_card", card_type="title_lower_third", title="1"),
            EdlSegment(id="b", start=2.5, end=5.0, layout="side_left_card", card_type="title_lower_third", title="2"),
            EdlSegment(id="c", start=5.0, end=7.5, layout="side_left_card", card_type="title_lower_third", title="3"),
        ]
        ok, f, _ = run_plan_gate_structured(_base_plan(duration=7.5, segments=segs), 7.5)
        self.assertFalse(ok)
        self.assertIn("LAYOUT_REPEAT_STREAK", _codes(f))

    def test_10_rejects_visual_drought(self):
        segs = [EdlSegment(id="a", start=0.0, end=12.0, layout="full_speaker", card_type="none")]
        ok, f, _ = run_plan_gate_structured(_base_plan(duration=12.0, segments=segs), 12.0)
        self.assertFalse(ok)
        self.assertIn("VISUAL_DROUGHT", _codes(f))
        self.assertIn("WEAK_HOOK_FRAME0", _codes(f))

    def test_11_rejects_blank_stat_counter(self):
        segs = [EdlSegment(id="a", start=0.0, end=3.0, layout="side_left_card", card_type="stat_counter", title="Offer")]
        ok, f, _ = run_plan_gate_structured(_base_plan(duration=3.0, segments=segs), 3.0)
        self.assertFalse(ok)
        self.assertIn("CARD_MISSING_METRIC", _codes(f))

    def test_12_rejects_blank_big_keyword(self):
        segs = [EdlSegment(id="a", start=0.0, end=3.0, layout="punch_zoom_keyword", card_type="big_keyword")]
        ok, f, _ = run_plan_gate_structured(_base_plan(duration=3.0, segments=segs), 3.0)
        self.assertFalse(ok)
        self.assertIn("CARD_MISSING_KEYWORD", _codes(f))

    def test_13_rejects_empty_icon_list(self):
        segs = [EdlSegment(id="a", start=0.0, end=3.0, layout="side_left_card", card_type="icon_list", title="List")]
        ok, f, _ = run_plan_gate_structured(_base_plan(duration=3.0, segments=segs), 3.0)
        self.assertFalse(ok)
        self.assertIn("CARD_MISSING_BULLETS", _codes(f))

    def test_14_rejects_missing_broll_path(self):
        segs = [EdlSegment(id="a", start=0.0, end=3.0, layout="broll_cutaway")]
        ok, f, _ = run_plan_gate_structured(_base_plan(duration=3.0, segments=segs), 3.0)
        self.assertFalse(ok)
        self.assertIn("BROLL_MISSING_PATH", _codes(f))

    def test_15_rejects_bad_broll_focus_rect(self):
        segs = [EdlSegment(id="a", start=0.0, end=3.0, layout="broll_cutaway", broll_path="x.jpg", broll_focus=[0.8, 0.2, 0.2, 0.9])]
        ok, f, _ = run_plan_gate_structured(_base_plan(duration=3.0, segments=segs), 3.0)
        self.assertFalse(ok)
        self.assertIn("BROLL_BAD_FOCUS", _codes(f))

    def test_16_warns_bad_caption_highlight_and_length_and_cps(self):
        plan = _base_plan(
            captions=[
                CaptionChunk(
                    start=0.0,
                    end=1.0,
                    text="This caption is intentionally far too long and fast for any mobile viewer",
                    highlight="MISSINGWORD",
                )
            ]
        )
        ok, f, _ = run_plan_gate_structured(plan, 15.0)
        self.assertTrue(ok)
        cs = _codes(f)
        self.assertIn("CAP_TOO_LONG", cs)
        self.assertIn("CAP_FAST_CPS", cs)
        self.assertIn("CAP_BAD_HIGHLIGHT", cs)

    def test_17_warns_plan_exceeds_media_and_clamps(self):
        ok, f, clamped = run_plan_gate_structured(_base_plan(duration=20.0), media_dur=10.0)
        self.assertIn("PLAN_EXCEEDS_MEDIA", _codes(f))
        self.assertEqual(clamped.duration, 10.0)
        self.assertTrue(ok or "SEG_TOO_SHORT" in _codes(f))

    def test_18_fallback_face_track_applies_small_score_penalty(self):
        plan = _base_plan()
        r_cv = evaluate_plan(plan, 15.0, FaceTrack(source="opencv", coverage_ratio=1.0))
        r_fb = evaluate_plan(plan, 15.0, FaceTrack(source="fallback", coverage_ratio=0.0, error="no cv2"))
        self.assertEqual(r_fb["score"], r_cv["score"] - 2)
        self.assertEqual(r_fb["face_source"], "fallback")

    def test_19_bangla_srt_roundtrip_and_remap(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "subs.srt"
            caps = [
                CaptionChunk(start=1.0, end=3.0, text="বাংলা এবং ইংরেজি ক্যাপশন"),
                CaptionChunk(start=5.0, end=7.0, text="48 hours delivery"),
            ]
            write_srt(caps, p)
            parsed = parse_srt(p)
            self.assertEqual(len(parsed), 2)
            self.assertEqual(parsed[0].text, "বাংলা এবং ইংরেজি ক্যাপশন")
            remapped = remap_captions(parsed, [(0.5, 3.5), (4.5, 7.5)])
            self.assertAlmostEqual(remapped[0].start, 0.5, places=2)
            self.assertAlmostEqual(remapped[1].start, 3.5, places=2)

    def test_20_fcp7_xml_and_otio_valid_schemas(self):
        plan = _base_plan()
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            base_v, ov_m, aud_w = d / "base_clean.mp4", d / "overlay_alpha.mov", d / "audio_master.wav"
            for f in (base_v, ov_m, aud_w):
                f.write_bytes(b"stub")
            xml_p = write_fcp7_xml(plan, 1280, 720, base_v, ov_m, aud_w, d / "timeline.xml")
            otio_p = write_otio(plan, base_v, ov_m, aud_w, d / "timeline.otio")

            root = ET.parse(xml_p).getroot()
            self.assertEqual(root.tag, "xmeml")
            self.assertEqual(root.attrib.get("version"), "5")
            tracks = root.findall("./sequence/media/video/track")
            self.assertEqual(len(tracks), 2)
            markers = root.findall(".//marker")
            self.assertEqual(len(markers), len(plan.segments))

            otio = json.loads(otio_p.read_text(encoding="utf-8"))
            self.assertEqual(otio["OTIO_SCHEMA"], "Timeline.1")
            self.assertEqual(len(otio["tracks"]["children"]), 3)


if __name__ == "__main__":
    unittest.main()
