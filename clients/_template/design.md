# Design & Motion Spec: `<Client Name>`

- **Style Recipe Starting Point (`brand/style_recipes.json`):** `<recipe_id>`
- **Reference Benchmark(s) (`brand/DESIGN_AND_MOTION_VAULT.md` / `Nutlope/inspo`):** `<url or VIDEO.md>`

---

## 1. Visual System Lock
- **Palette (max 4 to 6 colors with jobs):**
  - Ground: `#______`
  - Surface: `#______`
  - Primary ink: `#______`
  - Muted ink: `#______`
  - Accent (meaningful states only): `#______` (small dark text `>= 4.5:1` / warm paper WCAG AA)
- **Typography:** Display font + body font + mono/tabular digits (minimum `19px` body inside `720p` video).
- **Spacing & Elevation:** Keep layout flat and uncluttered; zero nested bordered boxes inside bordered cards.

## 2. Pictures-First Concept Variations (Generate 3 Before Coding)
- **Option A:** `<description / Nano Banana 3 prompt note>`
- **Option B:** `<description / Nano Banana 3 prompt note>`
- **Option C:** `<description / Nano Banana 3 prompt note>`
- **Selected Direction & Why:** `<A / B / C>`

## 3. Media & Compute Routing
- **Images / Cutouts / SVGs:** Nano Banana 3 (`0` Flow credits) / Paid API if Strict NDA
- **Video Plates (if needed):** Google Flow Veo 3.1 Lite / Omni Flash 1.2 (`10` cr/clip on Pro; draft carefully; `1080p` upscale `<=10s` = `0` cr; no `4K` upscale; watermark OFF in BD)
- **Music / SFX:** Flow Music `Plus` (Lyria 4 stem-edited bed) / `openverse_sfx.py` / `b-audio-library` (zero synthetic pop/chime/typing SFX)
- **Heavy Compute:** Colab L4/T4 (`200` CCUs/mo on Pro, Drive mounted; disconnect after batch) / RTX 3060 12GB (`Qwen3-TTS`, `WhisperX`, `MODNet`/`BiRefNet`, `Blender OPTIX`)

## 4. QA Sign-Off Gate (Fresh-Context Critic Required)
- [ ] **Web (`/jury`):** `1280x900`, `1280x720`, `390x844`, `320px` overflow = 0, LCP/CLS OK, focus-visible, `prefers-reduced-motion`, `deslop` diff clean.
- [ ] **Video (`video_qa.py`):** `0` errors, `av_diff = 0.0s`, `-14 LUFS`, `TP <= -1.0 dBTP`, no black/flat-white/freeze/1-frame pop, beat-sync checked, watched & heard end to end.
- [ ] **HyperFrames (if used):** `hyperframes@0.10.84 check --json` -> `0` errors / `0` warnings, every sub-composition has `SLOT_DURATION` hold.
- [ ] **Brand & Legal:** `python3 scripts/audit_ai_markers.py` -> `0` violations; all third-party weights/assets commercial-safe.
