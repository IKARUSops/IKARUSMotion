#!/usr/bin/env python3
"""Unit tests for scripts/video_qa.py, motion_recipes.json, and retake detection."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts import video_qa
from templates.talking_head.ingest import detect_retakes, filter_retakes


def _make_synth_video(out_path: pathlib.Path, filter_expr: str, duration_s: float = 2.0) -> None:
    """Create a tiny 320x180 30fps h264/aac synthetic test clip."""
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        filter_expr,
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency=440:duration={duration_s}",
        "-t",
        str(duration_s),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "ultrafast",
        "-af",
        "volume=-10dB",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)


class VideoQATests(unittest.TestCase):
    def test_clean_video_passes_all_gates(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            mp4 = pathlib.Path(td) / "clean.mp4"
            # Subtle moving color wash (testsrc) avoids freeze and black frame 0
            _make_synth_video(mp4, "testsrc=size=320x180:rate=30:duration=2.0", duration_s=2.0)
            res = video_qa.audit_video(mp4)
            codes = [f["code"] for f in res["findings"] if f["severity"] == "error"]
            self.assertTrue(res["passed"], msg=f"Unexpected errors: {res['findings']}")
            self.assertEqual(codes, [])

    def test_black_gap_fails_black_frame(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            mp4 = pathlib.Path(td) / "black_gap.mp4"
            # testsrc for 0.7s, pure black for 0.6s, testsrc for 0.7s
            cmd = [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "testsrc=size=320x180:rate=30:duration=0.7",
                "-f", "lavfi", "-i", "color=c=black:s=320x180:r=30:d=0.6",
                "-f", "lavfi", "-i", "testsrc=size=320x180:rate=30:duration=0.7",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=2.0",
                "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
                "-map", "[v]", "-map", "3:a",
                "-t", "2.0", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast",
                "-af", "volume=-10dB", "-c:a", "aac", "-ar", "48000", "-ac", "2",
                str(mp4),
            ]
            subprocess.run(cmd, check=True)
            res = video_qa.audit_video(mp4)
            codes = [f["code"] for f in res["findings"]]
            self.assertFalse(res["passed"])
            self.assertIn("black_frame", codes)

    def test_white_flash_fails_white_frame(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            mp4 = pathlib.Path(td) / "white_flash.mp4"
            cmd = [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "lavfi", "-i", "testsrc=size=320x180:rate=30:duration=0.7",
                "-f", "lavfi", "-i", "color=c=white:s=320x180:r=30:d=0.5",
                "-f", "lavfi", "-i", "testsrc=size=320x180:rate=30:duration=0.8",
                "-f", "lavfi", "-i", "sine=frequency=440:duration=2.0",
                "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
                "-map", "[v]", "-map", "3:a",
                "-t", "2.0", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast",
                "-af", "volume=-10dB", "-c:a", "aac", "-ar", "48000", "-ac", "2",
                str(mp4),
            ]
            subprocess.run(cmd, check=True)
            res = video_qa.audit_video(mp4)
            codes = [f["code"] for f in res["findings"]]
            self.assertFalse(res["passed"])
            self.assertIn("white_frame", codes)

    def test_beat_sync_pass_and_fail(self) -> None:
        ok_res = video_qa.check_beat_sync([0.5, 1.0, 2.0], bpm=120.0, tolerance_ms=45.0)
        self.assertTrue(ok_res["passed"])
        bad_res = video_qa.check_beat_sync([0.5, 1.23, 2.0], bpm=120.0, tolerance_ms=45.0)
        self.assertFalse(bad_res["passed"])
        self.assertEqual(bad_res["findings"][0]["code"], "beat_sync_drift")
        self.assertIn("1.000s", bad_res["findings"][0]["fix_hint"])

    def test_preflight_real_templates_pass(self) -> None:
        for rel, expected_n in (
            ("templates/hyperframes_launch", 4),
            ("templates/stickman_explainer", 4),
            ("templates/variety_showreel", 8),
            ("templates/story_driven_ad", 4),
        ):
            res = video_qa.preflight_hyperframes_dir(REPO_ROOT / rel)
            self.assertTrue(res["passed"], msg=f"{rel} failed preflight: {res['findings']}")
            self.assertEqual(len(res["metrics"]["subcompositions"]), expected_n)

    def test_preflight_catches_missing_slot_hold(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            (d / "compositions").mkdir()
            (d / "index.html").write_text(
                '<div id="s1" data-composition-id="s1" data-composition-src="compositions/s1.html" data-duration="4.0"></div>',
                encoding="utf-8",
            )
            (d / "compositions" / "s1.html").write_text(
                "<template><script>const tl = gsap.timeline(); tl.to('#a', {opacity: 1, duration: 1});</script></template>",
                encoding="utf-8",
            )
            res = video_qa.preflight_hyperframes_dir(d)
            self.assertFalse(res["passed"])
            self.assertEqual(res["findings"][0]["code"], "hf_missing_slot_hold")


class RetakeDetectionTests(unittest.TestCase):
    def test_english_prefix_restart_detected(self) -> None:
        cues = [
            {"start": 0.0, "end": 1.6, "text": "Today we are going to"},
            {"start": 2.0, "end": 5.2, "text": "Today we are going to show you how to cut edit time in half."},
        ]
        kept, dropped = filter_retakes(cues)
        self.assertEqual(len(dropped), 1)
        self.assertEqual(dropped[0]["reason"], "prefix_restart")
        self.assertEqual(dropped[0]["drop_index"], 0)
        self.assertEqual(len(kept), 1)
        self.assertIn("cut edit time in half", kept[0]["text"])

    def test_bangla_repeated_take_detected(self) -> None:
        cues = [
            {"start": 0.0, "end": 2.2, "text": "আজকে আমরা দেখাবো কীভাবে"},
            {"start": 2.6, "end": 5.8, "text": "আজকে আমরা দেখাবো কীভাবে ২ মিনিটে ভিডিও বানানো যায়"},
        ]
        kept, dropped = filter_retakes(cues)
        self.assertEqual(len(dropped), 1)
        self.assertEqual(dropped[0]["drop_index"], 0)
        self.assertEqual(len(kept), 1)
        self.assertIn("২ মিনিটে", kept[0]["text"])

    def test_distinct_sentences_not_dropped(self) -> None:
        cues = [
            {"start": 0.0, "end": 2.0, "text": "Your product needs a clear ten-second hook."},
            {"start": 2.2, "end": 4.5, "text": "Most business websites bury the main offer below the fold."},
        ]
        proposals = detect_retakes(cues)
        self.assertEqual(proposals, [])


class MotionRecipesTests(unittest.TestCase):
    def test_motion_recipes_catalog_clean(self) -> None:
        path = REPO_ROOT / "templates/hyperframes_launch/motion_recipes.json"
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
        self.assertEqual(len(data["recipes"]), 21)
        self.assertEqual(data["palette"]["accent"], "#E61E32")
        self.assertNotIn("—", raw)
        self.assertNotIn("AIS Live", raw)
        self.assertNotIn("Nate Herk", raw)
        banned = [
            "deterministic", "seamless", "elevate", "delve", "tapestry",
            "unleash", "cutting-edge", "game-changer", "revolutionize",
            "next-gen", "powered by", "bloat",
        ]
        low = raw.lower()
        for word in banned:
            self.assertNotIn(word, low, msg=f"Banned buzzword found in motion_recipes.json: {word}")


class TalkingHeadRef2UpgradesTests(unittest.TestCase):
    def test_paper_clean_theme_and_new_cards_pass_plan_gate(self) -> None:
        from templates.talking_head.schema import (
            THEME_PALETTES,
            EdlSegment,
            TalkingHeadPlan,
            run_plan_gate_structured,
        )

        plan = TalkingHeadPlan(
            project="paper_clean_test",
            aspect="16:9",
            theme="paper_clean",
            framed_speaker=True,
            duration=12.0,
            brand=dict(THEME_PALETTES["paper_clean"]),
            segments=[
                EdlSegment(
                    id="s1",
                    start=0.0,
                    end=4.0,
                    layout="side_left_card",
                    card_type="checklist",
                    tag="Steps",
                    title="তিনটি ধাপে ভিডিও",
                    bullets=["ফুটেজ দিন", "বাংলা ক্যাপশন", "২ দিনে ডেলিভারি"],
                ),
                EdlSegment(
                    id="s2",
                    start=4.0,
                    end=8.0,
                    layout="side_right_card",
                    card_type="image_slot",
                    tag="Photo",
                    title="শপের ছবি",
                    image_need="Wide shot of shop front in Dhaka",
                ),
                EdlSegment(
                    id="s3",
                    start=8.0,
                    end=12.0,
                    layout="corner_image",
                    card_type="image_slot",
                    tag="Event",
                    title="২২ ডিসেম্বর",
                    image_need="Opening ceremony banner photo",
                ),
            ],
        )
        ok, findings, _ = run_plan_gate_structured(plan, media_dur=12.0)
        self.assertTrue(ok, msg=f"Expected pass, got: {findings}")
        codes = [f.code for f in findings]
        self.assertNotIn("BRAND_LOW_CONTRAST", codes)
        self.assertNotIn("IMAGE_SLOT_EMPTY", codes)

    def test_checklist_empty_and_image_slot_empty_caught(self) -> None:
        from templates.talking_head.schema import (
            EdlSegment,
            TalkingHeadPlan,
            run_plan_gate_structured,
        )

        plan = TalkingHeadPlan(
            project="bad_cards",
            duration=8.0,
            segments=[
                EdlSegment(id="c1", start=0.0, end=4.0, layout="side_left_card", card_type="checklist", title="Empty"),
                EdlSegment(id="c2", start=4.0, end=8.0, layout="corner_image", card_type="image_slot", title="No hint"),
            ],
        )
        ok, findings, _ = run_plan_gate_structured(plan, media_dur=8.0)
        self.assertFalse(ok)
        codes = {f.code for f in findings}
        self.assertIn("CARD_MISSING_BULLETS", codes)
        self.assertIn("IMAGE_SLOT_EMPTY", codes)

    def test_preview_ui_has_zero_api_planner(self) -> None:
        html = (REPO_ROOT / "templates/talking_head/preview_ui.html").read_text(encoding="utf-8")
        for needle in (
            "copyPromptBtn",
            "applyJsonBtn",
            "paper_clean",
            "framed_speaker",
            "corner_image",
            "split_50_50_top_board",
            "checklist",
            "image_slot",
        ):
            self.assertIn(needle, html)

    def test_split_50_50_top_board_and_step_rail(self) -> None:
        from templates.talking_head.schema import (
            THEME_PALETTES,
            EdlSegment,
            TalkingHeadPlan,
            run_plan_gate_structured,
        )

        plan = TalkingHeadPlan(
            project="split_50_50_test",
            aspect="9:16",
            platform="reels",
            theme="paper_clean",
            duration=8.0,
            brand=dict(THEME_PALETTES["paper_clean"]),
            segments=[
                EdlSegment(
                    id="s1",
                    start=0.0,
                    end=4.0,
                    layout="split_50_50_top_board",
                    card_type="checklist",
                    tag="Step 1",
                    title="একটি ফুটেজ থেকে রিল",
                    bullets=["ফুটেজ দিন", "বাংলা ক্যাপশন"],
                    step_index=1,
                    step_total=3,
                ),
                EdlSegment(
                    id="s2",
                    start=4.0,
                    end=8.0,
                    layout="full_speaker",
                    card_type="none",
                    step_index=2,
                    step_total=3,
                ),
            ],
        )
        ok, findings, _ = run_plan_gate_structured(plan, media_dur=8.0)
        self.assertTrue(ok, msg=f"Unexpected failure: {findings}")
        overlay = (REPO_ROOT / "templates/talking_head/overlay.html").read_text(encoding="utf-8")
        self.assertIn("split_50_50_top_board", overlay)
        self.assertIn("stepRail", overlay)


if __name__ == "__main__":
    unittest.main()
