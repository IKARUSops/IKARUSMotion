# Workspace Rules & Living Memory Bank (`IKARUSops/IKARUSMotion`)

Follow the persistent `craft-methodology` skill alongside these repo-specific rules. Whenever you learn a new verified technique, bug, or competitor insight, update **both** this file and the `craft-methodology` skill.

## Core Loop
`Research -> Hypothesis -> Plan -> Build -> Criticize -> Iterate` ("6 hours sharpening the axe, 1 hour cutting"). Always inspect real rendered pixels (`1280x900`, `390x844`, `320px` overflow) and watch/hear rendered `.mp4` files before declaring done.

## Required Checks Before Commit
```bash
python3 scripts/audit_ai_markers.py
```
Must pass with **0 violations**.

## Dos
- Show **real captured UI screenshots** (`python3 scripts/capture_site_shots.py`, `2x` DPR) and bespoke photography or Blender Cycles OptiX 3D renders instead of empty CSS wireframes.
- Keep the **Signal Vermilion** design tokens: obsidian `#070709`, surface `#111114`, white `#FFFFFF`, muted `#A0A0AA`, quiet `#767680`, accent `#E61E32` (meaningful states only).
- Measure real DOM bounding boxes (`getBoundingClientRect()`) for animated cursor choreography inside videos.
- Keep every visual section distinct (never duplicate the same image back-to-back between hero poster and adjacent sections).
- Inline local images as base64 `data:` URIs when using Playwright `set_content()` (local `file://` URLs silently break).
- Hide native WebKit blue search clear buttons (`::-webkit-search-cancel-button { display: none; }`).
- Maintain exact A/V stream parity (`N_FRAMES = round(DUR * FPS)`, `N_SAMPLES = round(DUR * SR)`, no `-shortest` flag).
- Keep `:focus-visible` outlines, `@media (prefers-reduced-motion: reduce)`, and zero horizontal overflow at `320px`.
- Respect Bangladesh `$0`-upfront economics: Payoneer Payment Request (`$20` min), bKash/Nagad for local BDT clients, free Fiverr gig (14-day clearing window).
- Lead the hero `<h1>` with the **buyer outcome** (never repeat the navbar brand name in `<h1>`) and pair it with primary visual proof above the fold on `1280x720` in an asymmetric split layout.
- Write client-facing copy at a plain 5th to 7th grade reading level for non-technical SMB buyers (Unbounce/Designbase 2026: **12.9%** vs **2.1%** conversion for jargon); replace developer terms (`BT.709`, `CLI`, `OptiX`, `GitHub brief`) with plain outcomes.
- Structure multi-service offers as a single 3-stage **Value Ladder** (`Attract -> Convert -> Operate`) with audience self-selection, a `USD`/`BDT` currency toggle, and an interactive manual-work ROI estimator so the studio never reads like an unfocused generalist.
- Reference 2026 BD SMB market pricing anchors (`MARKET_ANALYSIS.md`): websites `18K-60K BDT` (`NextCore BD`, `Trust Soft BD`), single-shop POS/inventory `10K-30K BDT` (`GeeksSort`), custom 1-module tool `$800` / custom SME ERP `3-10 lakh BDT` (`BengalTech`), per-seat SaaS ERP like Odoo `$11.20/user/mo`.
- Keep the hero immediately visible on first paint (never gate LCP behind `opacity: 0`), include a passive `scroll` + `hashchange` fallback for `.reveal` elements, respect `prefers-reduced-motion`, and step-scroll before Playwright `full_page=True` captures.
- Use `object-fit: contain` (on matching dark ground) for UI screenshot thumbnails inside bento/video cards so left-aligned headlines are never clipped.
- Use `voiceover/mixer.py` (85 Hz HPF, `-1.8 dB` 260 Hz cut, `+2.2 dB` 3 kHz boost, RMS compression, `-8.5 dB` sidechain music ducking) via optional `"voiceover"` config fields in `templates/saas_launch/audio.py` and `templates/blender_hero/audio.py`; spell out numbers/prices in words for TTS scripts (`twenty-five dollars`).
- Keep client voiceovers **commercial-safe and `$0`**: human phone read + free Adobe Podcast Enhance Speech v2 (best English & commercial Bangla), **Qwen3-TTS 1.7B** (`Apache 2.0`, RTX 3060 12GB, `sdpa` fallback when `flash_attn` is absent), **Orpheus TTS 3B `Q8_0` GGUF** (`Apache 2.0`, 25 voices in `inference.py`, Python 3.8-3.11 or Docker for `Orpheus-FastAPI`), **Kokoro-82M** (`Apache 2.0`, 54 voices + weighted blending, instant 4GB laptop/CPU timing drafts), **IndexTTS-2.5** (bilibili license: commercial OK under `100M` MAU and `RMB 1B` revenue; `duration_factor` + 8-axis `emo_vector`), and **Dia 1.6B** (`Apache 2.0`, English `[S1]`/`[S2]` dialogue ads).
- Use `voiceover/studio_vo.py` backed by `voiceover/voice_catalog.json` and `voiceover/VOICE_CASTING_MEMO.md` to browse, cast (`--cast`), and audition (`--audition`) voices personalized to each client buyer type.
- Use **HyperFrames (`0.10.80`, Apache 2.0)** + **GSAP (`3.15.1`, 100% free commercial including plugins)** for kinetic HTML-to-MP4 templates (`templates/hyperframes_launch/`, `templates/stickman_explainer/`). Run `npx --yes hyperframes@0.10.80 check --json <dir>` before rendering and keep `errors=0 warnings=0` (use bundled fonts, frame-0 visible hook, `>= 19px` reading text at `720p`, WCAG AA `4.5:1` contrast: `#FF5B6B` for small red text on obsidian, `#C41628` for small red text on warm `#F7F5F0` paper).
- Pair Mode B Whiteboard/Stickman explainers (`templates/stickman_explainer/`, inspired by `doorlessai/stickman-video-director` MIT) with Bangla/English voiceovers for non-tech SMBs and YouTube/Reels clients.
- Alternate section tones and media types (full-bleed obsidian photography `#070709` -> pitch cinema `#050507` -> warm graphite `#111116` -> warm studio dotted paper `#F7F5F0` with ink `#141418` and `#C41628` WCAG AA red -> slate `#0E0E13` -> lens macro CTA backdrop) so long landing pages never collapse into monotonous grey-on-black stacks.
- Prototype and visually inspect 2 to 3 Playwright hero/layout variations before locking a redesign; the full-bleed centered headline + 3-reel triptych hero (Variation B) won above the fold on `1280x720` (`bottom=687.1px`) and `390x844` by surfacing all three distinct video formats immediately.
- Corner-anchor play badges (`bottom: 10px; right: 10px`) on video thumbnails that contain text, use `object-fit: contain` on matching ground for text-bearing whiteboard/UI thumbnails inside cards, and avoid `loading="lazy"` on images inside hidden (`display: none`) tab panels so tab switches are instant and Playwright reports zero incomplete images.
- Pass `behavior: 'instant'` when calling `scrollIntoView()` in Playwright checks on pages with `scroll-behavior: smooth`.
- Use **STUDIO_TECH_PLAYBOOK.md** as the living reference for: **`bangtutorial/bang-motion` (MIT v1.53.1)** style briefs (10 styles x 19 concepts x 7 explainers, continuous worlds, satellite maps, talking-head edits), **`cloveric/claude-drawing-skill` (MIT)** CPU procedural art (83 styles + `--stages` draw-on animations; set `INKPAINT_FONT` for Latin/Bangla), and **`CK42BB/vox-explainer-skill` (MIT)** free workflow patterns only (**VO-first master clock**, **style-anchor frame**, **subtle collage motion**, **resumable per-beat JSON**; skip Atlas Cloud `$3-$8/min`).
- Source real commercial-safe SFX via **`Leonxlnx/earshot` (MIT, install from GitHub, not PyPI)** + **`scripts/openverse_sfx.py`** (`license=cc0&source=freesound`, `200 req/day` anon quota, verbatim `credits.txt`). Mix subtle real Foley (`-16` to `-22 dB` vs VO) and always verify the exported MP4 by ear.
- When building interactive **Three.js / WebGL** hero scenes (next top website upgrade for retainers), apply our **12-pass upgrade one pass at a time**: (1) geometry/camera lock, (2) PBR metallic-roughness + PMREM, (3) world-space fBM noise, (4) triplanar/tangent normal maps, (5) instanced foliage + vertex sway mask, (6) Fresnel water + Beer-Lambert depth absorption, (7) Voronoi/wave water caustics, (8) thickness-map subsurface scattering, (9) calibrated key/hemisphere light + soft shadows, (10) camera-wrapped particles/marine snow + GPU-instanced Boids, (11) god rays + volumetric spotlights (Henyey-Greenstein + noise), (12) ACES Filmic / AgX tone mapping + highlight-only bloom. Clamp mobile DPR `<= 1.5` and ship static fallback posters for `prefers-reduced-motion` / low-GPU phones.
- Prioritize **`Three.js`**, **`Lottie`**, and **`krishnagoswami52/stickman-skill` (MIT)** (+ test `atharv01h/Stickman-Studio` MIT on Windows) after `HyperFrames` + `GSAP` to drive repeat/retainer client work.
- Use **`Barty-Bart/motion-graphics` (MIT, bundled CC0 1.0 `.ogg` SFX)** for ready-normalized Foley (skip its Mixkit runtime URL), **local SAM 2.1 `object-separation`** (`base-plus` 323 MB on RTX 3050 4GB / `large` 898 MB on RTX 3060 12GB), and transcript-timed **`motion-broll`**. List Talking-Head Cutout Reels on `docs/index.html` only after rendering real sample proof.
- Cherry-pick MIT patterns from **`us3ruseruseruser200/claude-motion`** (formerly `whaleyxbt/claude-motion`): single `timeline.json` shared by visuals & audio cues, beat-timestamp contact-sheet review (`--every 0.2`), waveform beat-marker + **`-14 LUFS` / `-2 dBFS` true-peak** check, and pure-function-of-time **`render(t)`** headless Chromium **60 FPS capture** for Three.js web sims. Skip its Remotion layer and synthetic `pop`/`typing` SFX.
- Always **audit third-party skill packs in a scratch folder before installing** (verify explicit `LICENSE`, read `SKILL.md`, check scripts for `curl | sh`, telemetry, or surprise installs).
- Pair `HyperFrames` (`0.10.80`) with official **`greensock/gsap-skills` (MIT, 8 modules)** for ScrollTrigger/timeline performance, port **Apache-2.0 shot-recipe cards** from **`Vincentwei1021/video-shotcraft`** (`124` cards / `150` previews) into modular HyperFrames scenes (skip its Remotion renderer & paid `HiAPI` MCP; inspect `video-talkcraft`'s `NOASSERTION` license before copying code), and install **`ahujasid/mcp-for-blender` (GPL-3.0)** only on the **RTX 3060 12GB PC** (`uvx mcp-for-blender`, trusted `.blend` checkpoints only) to accelerate `templates/blender_hero/`.
- Apply directing & shader lessons from **`petergpt/cpp-3d-styles` (MIT, 630 CPU C++20 styles)**: prove the hardest **moving beat** first (never trust a single still), run a **cold audio-only check** (replace misidentified SFX instead of lowering gain), and sample wear/scratches/droplets in **local part coordinates** (never world coords) for Three.js/Blender hardware shaders. Keep the full `1.1 GB` archive outside this repo; list custom C++ 3D films (`$90-$180`) publicly only after rendering 1 real sample clip.

## Don'ts (AI Markers & Traps)
- No synthetic sine-wave chime/pop ("tao tao"), staggered shimmer arpeggio pings, or mechanical click/typing SFX in launch videos; stick to clean musical grooves, filtered swooshes, low sub hits, and a single resolving chord.
- No unlicensed or seat-capped video/SFX tools for paid studio templates: never copy `i-amraj/free_stick_man_video_skill` or `Clipwing/skills` (`real-sfx` has no license file — learn the workflow only), skip `remotion` unless a client explicitly needs React source (free only for teams `<= 3`), and skip paid `Atlas Cloud` (`vox-explainer`) until a client prepays for that tier.
- No using `CC BY-NC` or unverified Openverse audio in client ads, and never run `pip install earshot` from PyPI (unrelated package — install `git+https://github.com/Leonxlnx/earshot`).
- No non-commercial or watermarked voices for paid client work: never use `ehzawad/orpheus-bangla-emotional-tts` (Research-Only 1.0), ElevenLabs Free Tier, F5-TTS pretrained weights (CC-BY-NC-4.0), Coqui XTTS-v2 (CPML), Fish Audio S2-Pro / Higgs TTS 3, or Chatterbox (retired Aug 2026 + Perth watermark).
- No trusting unverified voice adjectives for Kokoro (`am_fenrir` measures `134 Hz` mid-high while `am_onyx` is the true `83 Hz` bass; speed saturates near `2.2x`; clip length varies up to `77%` across voices).
- No running `IndexTTS-2.5` with `use_emo_text=True` unless `use_qwen_emo=True` is passed (`studio_vo.py` sets this automatically).
- No eyebrow biscuit pills or pulsing dots above headings (`U1`, `U10`).
- No decorative `01 / 02 / 03` equal-card grids or floating `BEST START` badges (`U2`, `U23`).
- No arrows (`->` / `→`) on buttons or links (`U21`).
- No em dashes (`—`) in `docs/index.html`, video configs, voiceover scripts/catalog/memo/guides, X guides, or outreach copy.
- No AI buzzwords (`deterministic`, `seamless`, `elevate`, `delve`, `tapestry`, `unleash`, `cutting-edge`, `game-changer`, `revolutionize`, `next-gen`, `powered by`, `bloat`).
- No purple/indigo hex defaults, gradient headline text, `backdrop-filter`, decorative UI emojis, `font-weight: 800/900`, or leaked hex codes/build notes in `<footer>`.
- No nested bordered boxes inside bordered cards (`U28`).
- No assuming Stripe, PayPal, Upwork Connects, or paid Slurm/cloud GPU farms.

## Hardware & Environment Notes
- **RTX 3060 12GB:** Blender 4.5 LTS Cycles OptiX 3D hero renders (`templates/blender_hero/`) + NVENC + **Qwen3-TTS 1.7B** (`CustomVoice`/`VoiceDesign`/`Base`), **Orpheus 3B `Q8_0` GGUF**, **IndexTTS-2.5** (`~6 GB` bf16), and **Dia 1.6B** (`~4.4 GB` bf16).
- **RTX 3050 4GB:** Fast 2D preview/parallel worker + **Kokoro-82M** (`<1 GB` VRAM, 54 voices, instant timing drafts). (`Qwen3-TTS 0.6B-CustomVoice` fits VRAM but **drops `instruct` emotion control**; use 12GB PC for emotional TTS.)
- **Windows compatibility:** `templates/saas_launch/render.py` auto-discovers Chrome on Linux/Windows and falls back to Playwright Chromium; `voiceover/generate_qwen3_vo.py` auto-falls back to PyTorch `sdpa` when `flash_attn` is absent; `Orpheus-FastAPI` needs Python 3.8-3.11 (not 3.12) or Docker.
- **Ubuntu 24.04 cloud VM:** `bloodshot v0.1.1` Linux binary needs FFmpeg 8 shared libs (`libavcodec.so.62`, etc.) + `libexif.so.12` (not in Ubuntu 24.04 apt `6.1.1`); primary 2D stack uses Chrome + Playwright + JPEG pipe + FFmpeg + NumPy/SciPy.
- **Reference videos in remote mode:** Upload via temporary GitHub Releases (`gh release download`) since remote chat rejects `.mp4`/`.mp3` uploads and YouTube blocks sandbox playback with bot checks.
