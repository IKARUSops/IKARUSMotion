# RTX 3060 12GB PC Switchover Guide (Voiceover + Blender 3D)

Everything on the repo/cloud side is ready. Once you sit at your **RTX 3060 12GB desktop PC**, follow these steps to add realistic, emotional, **commercial-safe** voiceover (and optionally render the 12-second Blender 3D hero).

## 0. Pull & Check Tools

Windows PowerShell (or WSL2 / Linux):
```powershell
git clone https://github.com/IKARUSops/IKARUSMotion.git
cd IKARUSMotion
# Or if already cloned:
# git pull origin main

nvidia-smi
python --version
ffmpeg -version
```
Make sure Python is 3.10 to 3.12 and `ffmpeg` / `ffprobe` are on `PATH`.

---

## Quick Start: Browse, Cast & Audition All Models/Voices

See `voiceover/VOICE_CASTING_MEMO.md` for the full breakdown of every commercial-safe voice and which client video it fits.

```powershell
# List all 6 commercial-safe workflows and blocked models
python voiceover/studio_vo.py --list-models

# List all 12 client personalization casting presets
python voiceover/studio_vo.py --list-casts

# Browse every verified voice (or filter by model / language)
python voiceover/studio_vo.py --list-voices --model all
python voiceover/studio_vo.py --list-voices --model kokoro --lang en
python voiceover/studio_vo.py --list-voices --model orpheus --lang hi

# Audition 3 voices side-by-side on one client line
python voiceover/studio_vo.py --audition "Great businesses shouldn't look invisible online." --voices "qwen3:Ryan,orpheus:tara,kokoro:bf_emma"

# Run a casting preset end-to-end and remux onto the 24s demo
python voiceover/studio_vo.py --cast saas_founder_launch --apply-to-video docs/assets/demo_launch_16x9.mp4 --out-video out/demo_launch_16x9_vo.mp4
```

---

## Path A: Zero AI Tell (Best English & Commercial Bangla)

Use your own voice recorded 15 cm from a phone mic in a quiet room (bedsheet or closet behind you kills echo).

1. Read either the English cues or `bangla_human_script` cues from `voiceover/script_demo_24s.json` into a single clip (leave a 1-second pause between sentences) or 5 separate files (`act1.wav` to `act5.wav`).
2. Upload the raw clip to **Adobe Podcast Enhance Speech v2** (free web tier, up to 30 minutes per file) and download the cleaned audio into `voiceover/recordings/demo_enhanced.wav`.
3. Mix with automatic `-8.5 dB` sidechain music ducking and remux losslessly (keep `--no-polish` because Adobe already EQ'd and compressed it):
```powershell
python voiceover/apply_vo.py --single-vo voiceover/recordings/demo_enhanced.wav --offset 0.25 --no-polish --video docs/assets/demo_launch_16x9.mp4 --out out/demo_launch_16x9_vo.mp4
```
For 5 split files (`act1.wav`..`act5.wav` inside `voiceover/recordings/acts/`):
```powershell
python voiceover/apply_vo.py --cues-dir voiceover/recordings/acts --no-polish --video docs/assets/demo_launch_16x9.mp4 --out out/demo_launch_16x9_vo.mp4
```

---

## Path B: Recommended Local Emotional AI (Qwen3-TTS 1.7B, Apache 2.0)

**100% commercial-safe** weights and code (`Apache 2.0`). Fits comfortably on RTX 3060 12GB in `bfloat16`. Note: this script auto-falls back to `sdpa` if `flash-attn` is not installed, avoiding Windows C++ build errors.

### One-time setup (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
pip install -U qwen-tts soundfile numpy scipy
```
*(Linux / WSL2: use `source .venv/bin/activate` instead of `Activate.ps1`.)*

### Generate 2 takes per act and remux onto the 24s demo
```powershell
python voiceover/generate_qwen3_vo.py --speaker Ryan --takes 2 --apply-to-video docs/assets/demo_launch_16x9.mp4 --out-video out/demo_launch_16x9_vo.mp4
```

Useful variants:
- **Re-roll just act 2 and act 5** (keeps other acts intact):
  ```powershell
  python voiceover/generate_qwen3_vo.py --speaker Ryan --acts 2,5 --seed 99 --apply-to-video docs/assets/demo_launch_16x9.mp4 --out-video out/demo_launch_16x9_vo.mp4
  ```
- **Swap a favorite take**: if `act3_take2.wav` sounds better than take 1, copy it over `voiceover/out/act3.wav` and re-run:
  ```powershell
  python voiceover/apply_vo.py --config voiceover/out/config_with_vo.json --video docs/assets/demo_launch_16x9.mp4 --out out/demo_launch_16x9_vo.mp4
  ```
- **Use any of the 8 custom VoiceDesign personas** (two-stage VoiceDesign to Base clone):
  ```powershell
  python voiceover/studio_vo.py --model qwen3-design --voice luxury_british_female --apply-to-video docs/assets/demo_launch_16x9.mp4 --out-video out/demo_launch_16x9_vo.mp4
  ```
- **Built-in speakers (9 total)**: `Ryan`, `Aiden`, `Vivian`, `Serena`, `Uncle_Fu`, `Dylan`, `Eric`, `Ono_Anna`, `Sohee`.
- **Interactive Gradio Web UI** (audition prompts manually):
  ```powershell
  qwen-tts-demo Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice --ip 127.0.0.1 --port 8000
  ```
- **Dial ducking / balance** without regenerating speech:
  ```powershell
  python voiceover/apply_vo.py --config voiceover/out/config_with_vo.json --duck-db -10 --music-gain 0.72 --video docs/assets/demo_launch_16x9.mp4 --out out/demo_launch_16x9_vo.mp4
  ```

*(Fallback note: passing `--preset 4gb` uses `0.6B` on the RTX 3050 laptop, but `0.6B-CustomVoice` ignores per-act `instruct` emotion prompts. Always use `--preset 12gb` on the RTX 3060 PC for real emotional delivery.)*

---

## Path C: Orpheus TTS 3B Q8_0 GGUF (Apache 2.0, 25 Voices + Emotive Tags)

Best alternative for casual English scripts using `<laugh>`, `<chuckle>`, `<sigh>`, or `<gasp>` tags (8 English voices led by `tara`, `leah`, `jess`, `leo`, `dan`, `mia`, `zac`, `zoe` + 17 multilingual voices in `tts_engine/inference.py`).

> **Important Python note:** `Lex-au/Orpheus-FastAPI` requires **Python 3.8 to 3.11** (not Python 3.12) or Docker Compose.

1. Install **LM Studio** (or `llama.cpp` server) and download `lex-au/Orpheus-3b-FT-Q8_0.gguf` (Apache 2.0, use `Q8_0` not 4-bit to preserve emotion). Start the local API server on the Developer tab.
2. Clone `https://github.com/Lex-au/Orpheus-FastAPI` (or `TheLocalLab/Orpheus-FastAPI-LMStudio`) inside a Python 3.11 venv (or use Docker Compose) and point `ORPHEUS_API_URL` at LM Studio's local server.
3. Generate and remux straight from `studio_vo.py` (default endpoint `http://127.0.0.1:5005/v1/audio/speech`):
```powershell
python voiceover/studio_vo.py --model orpheus --voice tara --apply-to-video docs/assets/demo_launch_16x9.mp4 --out-video out/demo_launch_16x9_vo.mp4
```

---

## Path D: Kokoro-82M (Apache 2.0, 54 Voices, Works on 4GB Laptop & CPU)

Runs fast with `<1 GB` VRAM. Great for locking script timing right now on your RTX 3050 4GB laptop before rendering the final emotional cut on the RTX 3060 12GB PC.

```powershell
python -m venv .venv-kokoro
.\.venv-kokoro\Scripts\Activate.ps1
pip install -U kokoro soundfile torch
# Also install espeak-ng on Windows from its GitHub releases MSI

# Solo voice or weighted blend
python voiceover/studio_vo.py --model kokoro --voice "af_heart(0.6)+af_bella(0.4)" --apply-to-video docs/assets/demo_launch_16x9.mp4 --out-video out/demo_kokoro_draft.mp4
```

---

## Path E: IndexTTS-2.5 (Exact Duration Control + 8-Axis Emotion Vector)

Commercial-safe under bilibili's Model Use License Agreement while below **100M MAU** and **RMB 1B annual revenue** (do not use outputs to train competing AI models). Needs ~6 GB VRAM (`bf16`, RTX 3060 12GB).

```powershell
# Isolated clone beside IKARUSMotion (requires Python 3.10-3.11 + uv)
git clone https://github.com/index-tts/index-tts.git ..\index-tts
cd ..\index-tts
uv sync --all-extras
cd ..\IKARUSMotion

# Run with exact duration factor and built-in emotion preset
python voiceover/studio_vo.py --model indextts25 --ref-audio voiceover/recordings/ref_clean.wav --emo-vector warm_founder --duration-factor 0.96 --apply-to-video docs/assets/demo_launch_16x9.mp4 --out-video out/demo_indextts_vo.mp4
```

---

## Path F: Nari Labs Dia 1.6B (Apache 2.0, Two-Speaker Dialogue Ads)

English-only single-pass `[S1]`/`[S2]` conversational dialogue with `(laughs)`, `(sighs)`, and `(chuckles)`. Needs ~4.4 GB VRAM (`bf16`, RTX 3060 12GB; no fast CPU fallback).

```powershell
python -m venv .venv-dia
.\.venv-dia\Scripts\Activate.ps1
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
pip install git+https://github.com/huggingface/transformers.git soundfile

python voiceover/studio_vo.py --model dia --voice customer_vs_founder --apply-to-video docs/assets/demo_launch_16x9.mp4 --out-video out/demo_dia_vo.mp4
```

---

## Commercial License Red List (Never Use for Paid Client Work)

| Tool / Model | Why to Skip for Paid Work |
| --- | --- |
| `ehzawad/orpheus-bangla-emotional-tts` | Research-only non-commercial license 1.0 (written permission required). Use Path A human voice for Bangla client ads. |
| ElevenLabs Free Tier | No commercial license and requires title credit (commercial starts at paid Starter plan). |
| F5-TTS pretrained weights | Code is MIT, but pretrained weights are CC-BY-NC-4.0 (Emilia dataset). |
| Coqui XTTS-v2 | Non-commercial CPML license. |
| Fish Audio S2-Pro / Higgs TTS 3 | Non-commercial / research-only weights and heavy VRAM demands. |
| Chatterbox | Retired Aug 2026 and embeds Resemble Perth audio watermarks. |

---

## Bonus on RTX 3060 12GB: Blender 4.5 LTS 3D Hero

Render the 12-second studio 3D product reveal with OptiX denoising and our cleaned audio bed (single resolving chord, zero ping arpeggio):

```powershell
New-Item -ItemType Directory -Force out, templates/blender_hero/build | Out-Null
python templates/blender_hero/audio.py templates/blender_hero/product.json templates/blender_hero/build/audio.wav
blender -b --python-exit-code 1 -P templates/blender_hero/scene.py -a -- templates/blender_hero/product.json
ffmpeg -y -framerate 30 -i templates/blender_hero/build/f%04d.png -i templates/blender_hero/build/audio.wav -c:v h264_nvenc -preset p5 -cq 19 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 192k -movflags +faststart out/hero_3d.mp4
```

---

## Promote Approved Cut & Push Back to GitHub

Play `out/demo_launch_16x9_vo.mp4` on speakers and headphones first. Check that every line lands before the next scene cut and music ducks cleanly under speech. When happy:

```powershell
Copy-Item out/demo_launch_16x9_vo.mp4 docs/assets/demo_launch_16x9.mp4 -Force
python scripts/audit_ai_markers.py
git add docs/assets/demo_launch_16x9.mp4
git commit -m "feat: add emotional voiceover mix to flagship demo video"
git push origin main
```
