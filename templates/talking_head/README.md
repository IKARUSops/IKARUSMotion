# IKARUS Talking-Head Video Engine (`templates/talking_head/`)

A `$0`-software-cost, harness-engineered talking-head editing pipeline built on **FFmpeg + headless Chromium (HarfBuzz) + Pydantic Plan/File QA gates + Resolve Free / Premiere Pro NLE export**.

## Files
- [schema.py](schema.py): Schema v2.0 constrained Pydantic EDL (`6` layouts, `7` card types, `platform` safe zones, `music_style`, `color_preset`, `broll_path`/`broll_focus`, `zoom_level`), structured `Finding` errors with `fix_hint`s, and deterministic 0–100 **`evaluate_plan()`** rubric scorer.
- [ingest.py](ingest.py): SHA-256 hashing, cached `probe_media()`, merge-first FFmpeg CFR normalization (`enhance` + `color_preset=clean_studio`), human-safe `detect_keep_ranges()` + `remap_captions()`, UTF-8 Bangla/English `.srt` parser, `transcribe_local()` with word-level JSON dump, honest `FaceTrack` provenance (`opencv` vs `fallback`), and two-pass **EBU R128 `-14 LUFS`** audio mastering (`voiceover.mixer` vocal polish + `-8.5 dB` sidechain ducking + `subtle_pulse`/`warm_pad`/`none`).
- [overlay.html](overlay.html): Transparent HTML/CSS/SVG motion layer with **Mukti / Lohit Bengali** HarfBuzz shaping and `9:16` platform safe-zone exclusions (`reels`, `tiktok`, `shorts`, `youtube`).
- [nle_export.py](nle_export.py): Zero-dependency exporter generating **FCP7 XML (`xmeml` v5)**, **OpenTimelineIO (`Timeline.1`)**, **ProRes 4444 alpha (`overlay_alpha.mov`)**, UTF-8 **`captions.srt`**, WAV audio, and `README_IMPORT.txt` — imports cleanly into **DaVinci Resolve Free** AND **Adobe Premiere Pro (2020–2026+)** with zero paid plugins.
- [render.py](render.py): Persistent SHA-256 stage cache + `manifest.json` lineage, shift-left `--validate-only`, 2-second `--storyboard` gate, real `broll_cutaway` spotlight renderer, atomic `.tmp.<pid>` writes, and hardened File Gate (codec, geometry, `yuv420p`, A/V parity, `ebur128` LUFS + true peak, `blackdetect`, and full-coverage QC sheet covering Frame-0 + every segment + outro).
- [preview_ui.html](preview_ui.html): Zero-dependency local browser EDL configurator (load raw `.mp4` + `edl.json`, jump to timecodes, edit layout/copy, export `edl.json`).
- [sample_plan.json](sample_plan.json): `16.0s` bilingual English + Bangla proof plan (`docs/assets/demo_talking_head.mp4`).

## Harness Workflow (Fast Shift-Left Loop)
```bash
# 1. Validate + 0-100 rubric score (milliseconds, no FFmpeg/Chrome render)
python3 templates/talking_head/render.py \
  --input raw.mp4 --plan templates/talking_head/sample_plan.json --validate-only

# 2. Fast pre-render visual gate (Frame-0 + every segment midpoint + outro)
python3 templates/talking_head/render.py \
  --input raw.mp4 --plan templates/talking_head/sample_plan.json --storyboard out/storyboard.jpg

# 3. Full render + editable DaVinci Resolve Free / Premiere Pro timeline bundle
python3 templates/talking_head/render.py \
  --input raw.mp4 --plan templates/talking_head/sample_plan.json \
  --output out/final.mp4 --poster out/poster.jpg --qc-sheet out/qc.jpg \
  --export-nle out/nle_bundle/
```

## Regression Tests (20 Cases, Pure CPU)
```bash
python3 -m unittest tests/test_talking_head_harness.py -v
```

## Optional Local ML Upgrades (RTX 3050 4GB / RTX 3060 12GB)
- **Local ASR:** `pip install faster-whisper` (`large-v3-turbo` int8 uses `<3 GB` VRAM on RTX 3050 4GB). For word-exact Bangla alignment, pair with `WhisperX` + `tanmoyio/wav2vec2-large-xlsr-bengali`.
- **Face tracking:** `pip install opencv-python-headless` enables automatic smoothed face centering.
- **Speaker cutouts:** RTX 3050 4GB (`RobustVideoMatting` GPL-3.0 or `SAM 2.1 base-plus`); RTX 3060 12GB (`SAM 2.1 large` + `Real-ESRGAN`).
- **Bangla fonts:** Ubuntu `sudo apt-get install -y fonts-lohit-beng-bengali fonts-beng-extra`; Windows `Hind Siliguri` or `Noto Sans Bengali`.
