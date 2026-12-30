# IKARUS Talking-Head Video Engine (`templates/talking_head/`)

A `$0`-software-cost talking-head editing pipeline built on **FFmpeg + headless Chromium (HarfBuzz) + Pydantic Plan/File QA gates**. Replaces closed-source DIY editors with a repeatable, bilingual (Bangla + English) production workflow.

## Files
- [schema.py](schema.py): Constrained Pydantic v2 EDL schema (`6` layout modes, `7` overlay card types) and hard pre-render **`run_plan_gate()`** (anti-strobing, overlap, drought, layout-repeat, and face-zone checks).
- [ingest.py](ingest.py): Merge-first FFmpeg normalization onto one CFR `30 fps` / `48 kHz` clock, UTF-8 Bangla/English `.srt` parser, optional local `faster-whisper` transcriber, optional `OpenCV` face tracker (with studio portrait fallback), and mastered audio (`voiceover.mixer` vocal polish + `-8.5 dB` sidechain ducking + clean 120 BPM groove + filtered air swooshes).
- [overlay.html](overlay.html): Transparent HTML/CSS/SVG motion layer using system **Mukti** / **Lohit Bengali** + **Liberation Sans** / **DejaVu Sans Mono** for exact Bangla conjunct shaping via HarfBuzz.
- [render.py](render.py): CLI renderer compositing smooth cubic-eased speaker side-framing, face-centered punch-in zooms, and split-screen comparison grades under transparent Chromium overlays, followed by a hard **File Gate** (`ffprobe` A/V parity + `volumedetect` + 6-panel contact sheet + `.qc.json`).
- [preview_ui.html](preview_ui.html): Zero-dependency local browser EDL configurator (load raw `.mp4` + `edl.json`, jump to timecodes, highlight active row under playhead, edit copy/layout, export updated `edl.json`).
- [sample_plan.json](sample_plan.json): `16.0s` bilingual proof plan used for `docs/assets/demo_talking_head.mp4`.

## Quick Run (Linux or Windows)
```bash
python3 templates/talking_head/render.py \
  --input path/to/raw_clip.mp4 \
  --plan templates/talking_head/sample_plan.json \
  --output out/talking_head.mp4 \
  --poster out/poster.jpg \
  --qc-sheet out/qc_sheet.jpg \
  --enhance low
```

## Optional Local ML Upgrades (RTX 3050 4GB / RTX 3060 12GB)
- **Local English / Bangla ASR:** `pip install faster-whisper` (`large-v3-turbo` int8 uses `<3 GB` VRAM on RTX 3050 4GB). For word-exact Bangla alignment, pair with `WhisperX` + `tanmoyio/wav2vec2-large-xlsr-bengali`.
- **Face tracking:** `pip install opencv-python-headless` enables automatic Haar/YuNet face centering and smoothing.
- **Speaker cutouts (behind-text peaks):**
  - RTX 3050 4GB: `RobustVideoMatting` (GPL-3.0, real-time HD) or `SAM 2.1 base-plus` (`323 MB`).
  - RTX 3060 12GB: `SAM 2.1 large` (`898 MB`) + `Real-ESRGAN` for `enhance=high` on `360p/480p` clips.
- **Bangla font shaping on Ubuntu:** `sudo apt-get install -y fonts-lohit-beng-bengali fonts-beng-extra`.
- **Bangla font shaping on Windows:** install **Hind Siliguri** or **Noto Sans Bengali**; Chromium picks them up automatically.

## Audio Rules
- Never add synthetic sine-wave chime, pop, click, or typing SFX.
- Keep captions on a clean bottom-centered overlay rail (`<= 52` chars recommended).
- Always inspect the generated 6-panel `--qc-sheet` before sending to a client.
