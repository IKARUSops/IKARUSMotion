# IKARUS Motion Studio Tech Playbook

Living engineering, sound-design, 3D graphics, and client-offering guide for `IKARUSops/IKARUSMotion`.
Built for **$0-upfront commercial-safe production** from Bangladesh (`RTX 3050 4GB` laptop + `RTX 3060 12GB` PC).

---

## 1. New Production Skills Evaluated (Dec 2026)

| Repo | License & Stars | Decision | What We Use / Steal |
|---|---|---|---|
| `bangtutorial/bang-motion` (v1.53.1) | **MIT** | **Adopt Now** | **Brand-derived style brief** (3 concept candidates + sourced palette so every client site/video looks distinct). **10 style directions x 19 opener concepts x 7 explainer styles** outputting a single interactive `index.html` (`?debug=1` scrub bar + MP4 export + AE JSX export). Includes **continuous-action worlds**, **satellite-map explainers** (public-domain NASA Blue Marble + Natural Earth), **talking-head edits**, and **5-finger cartoon stage**. Zero paid API cost. |
| `cloveric/claude-drawing-skill` | **MIT** (817 stars) | **Adopt Now** | Pure CPU Python (`numpy + Pillow`) with **83 procedural art styles** (ink wash, oil pastel, impasto, watercolor, stained glass, vintage engraving, pixel art, CRT, ASCII, isometric 2.5D, chalk, overlay sheets, VHS). Deterministic seeds + `--stages` export for **draw-on animations/GIFs** for websites, thumbnails, and explainer cutaways. Zero GPU/API cost. Set `INKPAINT_FONT` to a Latin/Bangla font (e.g., Inter or Noto Sans Bengali) when rendering titles. |
| `CK42BB/vox-explainer-skill` | **MIT** (568 stars) | **Steal Workflow Only** | **Skip Atlas Cloud API** (`$3 to $8` per 60s video breaks `$0`-upfront rule). **Adopt its 4 free engineering patterns immediately:** (1) **VO-first master clock** (measure narration durations in `vo_durations.json` before animating any beat), (2) **style-anchor frame** (lock one approved frame for palette/texture consistency), (3) **subtle collage motion table** (move cutouts like motion graphics, not handheld footage), and (4) **resumable per-beat JSON state** (tweak 1 beat without re-rendering the whole film). |

### Upgraded Video & Web Workflow
1. **Brief + Style Brief (`bang-motion`):** Propose 3 distinct concepts and a sourced palette before building so clients get original art direction instead of recycled templates.
2. **VO-First Timing (`vox-explainer` pattern):** Write script in plain language, record/generate voiceover (`voiceover/studio_vo.py`), measure exact clip durations in `vo_durations.json`, and lock each scene length to speech.
3. **Art & Interactive Scenes (`claude-drawing` + `HyperFrames` + `GSAP` + `Three.js`):** Combine real UI captures, bespoke procedural illustrations (plus optional `--stages` draw-on clips), kinetic HTML/CSS/SVG motion, and interactive WebGL heroes when budget warrants.
4. **Resumable Per-Beat State:** Store `script.json`, `vo_durations.json`, and scene assets separately so client revisions re-render only the edited scene.
5. **Commercial-Safe Sound Design:** Source real recordings via `Openverse CC0` + `Earshot MIT`, duck `-8.5 dB` under voiceover (`voiceover/mixer.py`), and listen to the final exported MP4 before delivery.
6. **QA Gate:** Inspect desktop (`1280x720`, `1280x900`), mobile (`390x844`), `320px` overflow, `hyperframes check --json` (`errors=0 warnings=0`), and `python3 scripts/audit_ai_markers.py` (`0 violations`).

---

## 2. Commercial-Safe Sound Effects (SFX) Stack

No synthetic sine-wave chime/pop ("tao tao") or harsh mechanical click SFX in client launch films.

| Tool | License & Cost | Best Job | Traps & Rules |
|---|---|---|---|
| **Earshot** (`Leonxlnx/earshot`) | **MIT** (8,135 stars), `$0` CPU | Local SFX generation & audio critique: **922 designs in 384 families** (309 learned from 692 public-domain recordings), `earshot build` JSON recipes + 99 cookbook recipes, 252 film sound bank, and optional `earshot[listen]` models to check realness, match score, and timeline balance. | Install from GitHub (`pip install "earshot @ git+https://github.com/Leonxlnx/earshot"`). PyPI `earshot` is an unrelated package. |
| **Openverse API** (`api.openverse.org/v1/audio/`) | WordPress open search, `$0`, no API key | Real recorded Foley, swooshes, impacts, and ambience from `Freesound`, `Wikimedia Commons`, and `Jamendo` (`5.2M+` audio files). | Anonymous quota: `20 req/min`, `200 req/day` (search once per category). **Always pass `license=cc0&source=freesound`** for commercial client ads. Never use `CC BY-NC`; verify the source page URL. If ever using `CC BY`, include verbatim `credits.txt`. Use [`scripts/openverse_sfx.py`](scripts/openverse_sfx.py). |
| **Real SFX** (`Clipwing/skills` `skills/real-sfx`) | **No repo license** (workflow reference only; includes 78 CC0 UI pack) | Reference workflow for cue-list/HyperFrames-synced real recordings, removing baked-in fake SFX, ducking under voice, and outputting separate SFX WAV stems plus a "5 moments to check by ear" report. | **Do not copy its skill scripts into paid studio templates** because the GitHub repo has no license file. Follow the workflow cleanly with our own Python mixer + Openverse CC0 / Earshot assets. |

### Recommended Sound Pass
1. Build a small reusable CC0 Foley library (`whoosh`, `paper_flip`, `soft_impact`, `room_tone`, `marker_stroke`) using `scripts/openverse_sfx.py --query "whoosh" --limit 5`.
2. Fill missing or custom effects locally with `earshot make` / `earshot build`.
3. Place effects on exact scene transition timestamps, keep them subtle (`-16 dB` to `-22 dB` relative to voice), duck music `-8.5 dB` under narration, and verify the **exported MP4** by ear (AAC encoding and phone speakers change balance).

---

## 3. 12-Pass Cinematic Three.js / WebGL Scene Upgrade Checklist

Synthesized from the **10-step Three.js Lighthouse upgrade** (`PBR`, `stone`, `foliage`, `water`, `light`, `particles`, `film color`) and **12-term Underwater Dive upgrade** (`noise`, `normal maps`, `metallic-roughness`, `Beer-Lambert`, `caustics`, `vertex animation`, `boids`, `SSS`, `god rays`, `marine snow`, `volumetric spotlights`, `filmic tone mapping`).

**Golden Rule:** Apply **one pass at a time** and inspect rendered pixels after each pass so a shader bug never breaks the whole scene.

1. **Baseline Geometry & Camera:** Lock silhouettes, terrain proportions, and camera framing before touching shaders or lights.
2. **PBR Metallic-Roughness Workflow:** Replace basic/flat materials with `MeshStandardMaterial` or `MeshPhysicalMaterial` (`metalness` `0` dielectric / `1` metal, `roughness` `[0,1]`). Mask paint vs. bare metal/wear with cavity/edge maps; feed `PMREMGenerator` environment reflections.
3. **Procedural Noise (fBM):** Layer multi-octave Simplex/Perlin/Value noise in world space to break repeating sand, concrete, rock, or plaster textures. Feed noise into albedo, micro-height, and roughness before lighting.
4. **Normal & Bump Mapping:** Sample tangent-space normal maps (triplanar/world-space on slopes to prevent stretching) for stone cracks, wood grain, and ripples without extra triangles. Scale strength down over distance to prevent shimmering.
5. **Instanced Foliage & Vertex Animation:** Use instanced/alpha-tested cards instead of solid primitives. Store sway weight (`0` root to `1` tip) in vertex color/UV; displace along phase-shifted sine/wind waves in the vertex shader while preserving approximate length and updating normals.
6. **Water Shader & Beer-Lambert Absorption:** Replace flat blue planes with animated normal ripples, Fresnel reflections, and wavelength-dependent exponential depth attenuation (`exp(-sigma * depth)`, red drops fastest, then green, then blue). Blend far terrain into water scatter fog.
7. **Water Caustics:** Project dual-layer animated Voronoi or summed wave-interference patterns onto upward-facing surfaces (`dot(N, L)`) using world XZ coords. Fade with depth and occlude inside shadows.
8. **Subsurface Scattering (SSS):** For translucent glass, petals, resin, food, skin, or jellyfish, author a thickness map and add a wrap-diffuse / view-dependent backlit term tinted with warm or bioluminescent scatter plus subtle rim glow.
9. **Calibrated Lighting & Soft Shadows:** One strong directional key sun with soft shadows, hemisphere or PMREM fill light, and disciplined exposure before post-processing.
10. **Particles, Marine Snow & Boids Flocking:** Spawn camera-wrapped 3D drifting particles (mist, dust, embers, marine snow) with curl/sine drift, near-depth fade (never block the lens), and fog blending. For living groups (fish, birds, floating icons), run GPU-instanced Boids (`separation`, `alignment`, `cohesion` + boundary avoidance) with per-instance animation phase.
11. **God Rays & Volumetric Spotlights:** Build crepuscular shafts via camera-facing additive cones/planes (angle + depth faded) or screen-space radial blur. For visible beams (lighthouse, headlamp, spotlight), ray-march or use froxel fog with Henyey-Greenstein forward scattering, 3D noise streaks, and depth/shadow occlusion.
12. **Filmic Tone Mapping & Color Grade:** Render lighting, emissives, and volumetrics in a linear HDR buffer. Finish with **ACES Filmic** or **AgX** tone mapping, subtle highlight-only bloom, and gentle LUT/color grading so bright lights roll off cleanly while shadows keep color separation.

### Mobile & Low-GPU Safety Budget (Bangladesh Buyers!)
- Clamp `renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5))` on mobile.
- Disable expensive volumetric ray-marching, full-res planar reflections, and caustics below `768px` width or low-power GPU flags (drop planar reflection target to `0.5x` or PMREM fallback on phones).
- Always ship a sharp static fallback poster image and honor `prefers-reduced-motion: reduce`.

### Shrine-Lake Addendum (Dec 2026: Jdlemakesai 10-Term Card)
*Source note: skips the `SHRINE` comment/DM funnel (no public repo). `AustinZ21/cinematic-skills` from the same page is already audited in Section 10. Six terms overlap passes 5, 6, 8, 9, 10, and 12 above; the **4 net-new upgrades** and **practical implementation locks** are:*
- **Vertex Height Displacement (new):** Displace a subdivided mesh with a height map (`displacementMap` + `displacementScale` or custom vertex shader) for shorelines, rocks, terrain, and embossed product surfaces, then recompute vertex normals so shadows catch real silhouettes.
- **CC0 Scanned PBR Textures (new):** Prefer real photogrammetry sets from **`ambientCG` (CC0-1.0)** or **`Poly Haven` (CC0-1.0)** (albedo + roughness + normal + AO + height; `$0` commercial-safe, zero attribution) over flat procedural gradients for stone, plaster, wood, and hero products.
- **Planar Reflection (new):** For calm lakes, marble floors, and glossy product tables, render the scene from a mirrored clip-plane camera (`Reflector` / offscreen render target), perturb UVs slightly with animated water normals, and blend by Fresnel angle. Use `0.5x` resolution on desktop and skip/fallback to PMREM on low-GPU phones.
- **Height-Based Volumetric Fog (new):** Layer cheap exponential height fog (`exp(-worldY * k)`) over distance fog (`FogExp2`) to hug lakes, ground, and temple bases with strong atmospheric depth at minimal GPU cost.
- **Locks for existing passes:** (a) **Alpha-cut foliage (`alphaTest`):** pair `DoubleSide` with a matching `customDepthMaterial` so leaf shadows render as leaf shapes, not solid quads. (b) **Animated normals:** scroll **two opposing normal layers** (`uv * s1 + v1*t`, `uv * s2 - v2*t`) to hide tiling loops. (c) **Soft shadows:** tighten the directional light's orthographic frustum around the hero subject and tune `shadow.bias` / `normalBias` with `PCFSoftShadowMap`. (d) **Emissive + bloom:** set emissive intensity `> 1.0` (`toneMapped: false`) and bloom `luminanceThreshold > 1.0` so only lanterns/accents glow without washing out white UI or highlights.

---

## 4. Full 16-Tool Animation Stack Audit (Repeat-Client Retention View)

| Category | Tool | License & Stars | Status in Our Repo | Repeat-Client / Retainer Value |
|---|---|---|---|---|
| **Cartoons** | `doorlessai/stickman-video-director` | MIT (15,415) | **Inspired** (`templates/stickman_explainer/`) | **High** — recurring YouTube, TikTok & SMB explainer series |
| **Cartoons** | `krishnagoswami52/stickman-skill` | MIT (218) | **Adopt Next** | **High** — code-drawn stories with free commercial-OK voiceover; zero API bill for monthly Shorts retainers |
| **Cartoons** | `atharv01h/Stickman-Studio` | MIT (133) | **Test on Windows PC** | **Medium** — offline Windows stickman editor useful for batching recurring series on `RTX 3050` |
| **Cartoons** | `i-amraj/free_stick_man_video_skill` | **NONE** (86) | **Skip (legal risk)** | Do not copy code into paid templates without a license |
| **2D** | `GSAP` (`greensock/GSAP`) | Free commercial (Webflow) | **Active Today** (`3.15.1`) | **Core** — powers launch timelines & interactive scroll websites |
| **2D** | `anime.js` (`juliangarnier/anime`) | MIT | **Optional** | Lightweight micro-interactions on tiny static sites where full GSAP isn't needed |
| **2D** | `Konva` (`konvajs/konva`) | MIT | **Optional (on demand)** | Only when a client asks for a canvas editor / drag-drop builder in a Mini-ERP |
| **2D** | `Two.js` (`jonobr1/two.js`) | MIT | **Optional / low priority** | Mostly covered by GSAP + inline SVG + Canvas |
| **2.5D / 3D** | `Three.js` (`mrdoob/three.js`) | MIT | **Adopt Next (#1 Web Upgrade)** | **Very High** — interactive 3D hero scenes justify `$120 to $290+` web builds & ongoing care retainers (use 12-pass checklist above) |
| **2.5D / 3D** | `Lottie` (`airbnb/lottie-web`) | MIT | **Adopt Next** | **High** — tiny vector UI animations for fast mobile client sites & Mini-ERPs |
| **2.5D / 3D** | `Zdog` (`metafizzy/zdog`) | MIT | **Optional** | Charming pseudo-3D toy/badge accents for playful consumer landing pages |
| **2.5D / 3D** | `Motion Canvas` | MIT | **Skip (overlap)** | Overlaps with HyperFrames + GSAP which renders faster with our HTML/CSS/font pipeline |
| **Physics/Loop** | `HyperFrames` (`heygen-com/hyperframes`) | **Apache 2.0** | **Active Today** (`0.10.80`) | **Core** — zero seat cap, `check --json` QA, exact A/V parity |
| **Physics/Loop** | `Matter.js` (`liabru/matter-js`) | MIT | **Optional** | Playful interactive 2D physics hero widgets for consumer/edtech brands |
| **Physics/Loop** | `p5.js` (`processing/p5.js`) | LGPL | **Optional** | Live generative backdrops (stills already handled faster by `claude-drawing-skill`) |
| **Physics/Loop** | `Remotion` | Source-available (paid >3 seats) | **Skip (seat cap)** | Only use if a client explicitly requests React video source |

---

## 5. Updated 14-Offer Studio Catalogue (`docs/catalogue.html`)

Live interactive catalogue with category filters (`All (14)`, `Videos & Hooks (7)`, `Web & Interactive 3D (4)`, `Systems & 3D Studio (3)`), search, `localStorage`-synced `USD | BDT` pricing toggle, playable `<dialog>` video modal, and `?scope=...#order` deep links back to `docs/index.html`.

| Category | Offer | Rate (USD / BDT) | Turnaround | Proof Status |
|---|---|---|---|---|
| **Videos & Hooks** | **Promo Video** | From `$25` / `2,500 BDT` | 48 hours | `demo_hyperframes_launch.mp4` |
| **Videos & Hooks** | **3-Hook Ad Makeover** | `$25` / `2,500 BDT` | 24 to 48 hours | `demo_3hook_makeover.mp4` (new) |
| **Videos & Hooks** | **Photo to 2.5D Moving Film** | `$35` / `3,500 BDT` | 48 hours | `demo_photo_to_25d.mp4` (new) |
| **Videos & Hooks** | **Whiteboard Explainer** | `$35` / `3,500 BDT` | 48 hours | `demo_stickman_explainer.mp4` |
| **Videos & Hooks** | **Faceless Shorts Pack** (`B9`/`B7`/`B3`) | `$35` / `3,500 BDT` | 48 hours | `demo_shorts_styles.mp4` (new) |
| **Videos & Hooks** | **Story-Driven Ad** (VO-first pacing) | `$45` / `4,800 BDT` | 72 hours | Custom preview on request |
| **Videos & Hooks** | **Full Launch Film** | `$50` / `5,000 BDT` | 48 hours | `demo_launch_16x9.mp4` |
| **Web & Interactive 3D** | **Custom Drawing Pack** (`claude-drawing`) | `$30` / `3,200 BDT` | 48 hours | Custom preview on request |
| **Web & Interactive 3D** | **Website + Video** | `$95` / `10,500 BDT` | 4 to 5 days | Free 1-screen mockup first |
| **Web & Interactive 3D** | **Interactive 3D Banner** (`Three.js`) | `$80` / `9,000 BDT` | 5 to 7 days | Custom preview on request |
| **Web & Interactive 3D** | **360 Showroom Tour + Admin** | `$220` / `25,000 BDT` | 7 to 14 days | Custom preview on request |
| **Systems & 3D Studio** | **Talking-Head Cutout Reels** | `$35` / `3,500 BDT` | 48 hours | `demo_talking_head.mp4` (new) |
| **Systems & 3D Studio** | **Business System (Mini-ERP)** | `$190` / `22,000 BDT` | 7 to 14 days | Free 1-screen mockup first |
| **Systems & 3D Studio** | **3D Brand Film or Character** (7-gate QA) | From `$90` / `10,000 BDT` | 5 to 10 days | Custom quote & preview |

*(Bundles shown inside `docs/catalogue.html`: **Monthly 4-Video Pack** at `$120 / mo` / `12,000 BDT / mo`, and **Complete Digital Upgrade** at `$290` / `32,000 BDT`.)*

---

## 6. Motion-Designer Skills Audit (Dec 2026: `Barty-Bart/motion-graphics` & `claude-motion`)

Note: Tokentadka's Reel didn't list specific URLs; audited the two verified GitHub repos supplying those 7 capabilities.

| Repo | License & Stars | Decision | Keep vs. Skip |
|---|---|---|---|
| `Barty-Bart/motion-graphics` | **MIT** (`2,006` stars) + bundled **CC0 1.0** SFX | **Adopt Now (High ROI)** | **Keep:** (1) `skills/sound-effects/sfx/` pre-trimmed normalized CC0 `.ogg` bank (`-3 dBFS` peaks, `-35 LUFS` ambience, `48 kHz`; skip the one Mixkit runtime URL row), (2) `skills/object-separation/` **local SAM 2.1** speaker/product/hand cutout (`RTX 3060 12GB`: `large` 898 MB; `RTX 3050 4GB`: `base-plus` 323 MB; zero cloud upload!), (3) `skills/motion-broll/` transcript-timed B-roll cutaways, (4) `explainer-high-energy` / `explainer-default` / `explainer-engaging` pacing blueprints. |
| `us3ruseruseruser200/claude-motion` *(formerly `whaleyxbt/claude-motion`)* | **MIT** (`1,190` stars) | **Cherry-Pick Only** | **Keep:** (1) shared `timeline.json` beat source for both visuals & audio cues, (2) contact-sheet review loop (`--from`/`--to`/`--every 0.2`) + waveform with beat markers & **`-14 LUFS` / `-2 dBFS` true-peak** verification, (3) `sims/` pure-function-of-time **`render(t)` + headless Chromium 60 FPS capture** (pair with Three.js 12-pass checklist, zero Remotion needed!). **Skip:** Remotion React pipeline (we use Apache 2.0 HyperFrames) and synthetic `pop`/`typing` SFX calls (AI marker). |

### Mandatory Pre-Install Skill Safety Audit (#7)
Before adopting *any* community skill pack:
1. Clone into a scratch folder (`/tmp/skill_audit/`), never straight into `.claude/skills/`.
2. Confirm an explicit open-source `LICENSE` file (MIT / Apache 2.0 / CC0). Skip unlicensed repos.
3. Read `SKILL.md` and scan scripts for unexpected network calls, `curl`/`wget` piping, telemetry, obfuscation, or hidden installs.
4. Keep only verified, minimal files we actually need.

### Next Retainer Unlock (After Rendering Real Proof First)
- Test **`object-separation` (SAM 2.1)** + **`motion-broll`** on one real sample clip on the `RTX 3050` / `RTX 3060` before listing **"Talking-Head Reels & Product Cutouts"** on `docs/index.html` (never promise a service without real proof on screen).

---

## 7. Marktalksai 4-Repo Check (Dec 2026: Verified GitHub Audit)

| Repo | License & Stars | Decision | Studio Action |
|---|---|---|---|
| `heygen-com/hyperframes` | **Apache-2.0** (`116,237` stars) | **Already Active** | Core HTML-to-MP4 engine (`0.10.80`) powering `templates/hyperframes_launch/` and `templates/stickman_explainer/`. |
| `greensock/gsap-skills` | **MIT** (`20,661` stars) | **Adopt Now** | Official 8-module skill pack (`gsap-core`, `gsap-timeline`, `gsap-scrolltrigger`, `gsap-performance`, `gsap-plugins`, `gsap-react`, `gsap-frameworks`, `gsap-utils`). Directly improves both HyperFrames video pacing and client ScrollTrigger/React websites. |
| `ahujasid/mcp-for-blender` *(formerly `blender-mcp`)* | **GPL-3.0** (`42,386` stars) | **Adopt on RTX 3060 PC** | Use on the 12GB PC with **Blender 4.5 LTS** (`uvx mcp-for-blender`) to speed up `templates/blender_hero/` lighting, camera, and material iterations. Rendered MP4/PNG client outputs remain 100% yours. Safety note: executes generated Python inside Blender — run only on trusted local `.blend` checkpoints. |
| `Vincentwei1021/video-shotcraft` *(located real repo!)* | **Apache-2.0** (`29,814` stars) | **Steal Shot Recipes Only** | **124 shot-recipe cards / 150 motion previews** (gallery: `vincentwei1021.github.io/video-shotcraft/`). Port timing/easing/2.5D camera recipes directly into **HyperFrames + GSAP** so edits stay modular ("swap one shot"). **Skip** its Remotion renderer (seat-capped >3 seats) and sponsored **`HiAPI` paid MCP**. *(Sibling `video-talkcraft`, `3,017` stars, has `NOASSERTION` license — check `LICENSE` before copying code.)* |

---

## 8. `petergpt/cpp-3d-styles` Evaluation (Dec 2026: MIT, `3,269` stars)

- **What it is:** **630 numbered procedural C++20 3D styles** + **16 longer films**, **MIT license** (`100%` commercial-safe), searchable via a `2 MiB` SQLite index (`python3 styles.py find "..."` / `show 503` / `extract 503`). Pure CPU renderer (`c++ -std=c++20 -O3 -pthread` -> raw PPM -> FFmpeg `libx264`). Zero GPU or paid API fees.
- **What we adopt immediately (free, high-ROI):**
  1. **Directing & review discipline (`filmmaking.md`):** Prove the hardest moving beat first (a still never proves motion); run a **cold audio-only pass** before watching picture (if listeners misidentify a sound source, replace the sound instead of lowering volume); keep one shared edit clock driving motion, shadows, reflections, and audio.
  2. **Object/local-space wear rule (`examples/wet-enamel`):** Sample scratches, wear, and droplets in **local part coordinates** with a per-part ID so surface detail moves solidly with rotating hardware (apply directly to **Three.js 12-pass shaders** and **Blender** materials!).
  3. **630-style lookbook:** Use `cpp-3d-styles.petergostev.chatgpt.site` to pitch distinct material, reflection, and lighting moods to premium clients without copying templates.
- **Why it does NOT replace HyperFrames or Blender:** Default prints are `1024x576 @ 24 fps` on CPU — custom C++ raymarching/compilation is slower than **HyperFrames + GSAP** for `48h` `$25–$50` launches and slower than **Blender 4.5 Cycles OptiX** on the `RTX 3060 12GB` PC. On Windows, shell scripts (`bash run.sh`) require WSL2 or MinGW-w64.
- **Future offering gate:** Keep out of `IKARUSMotion` git history (clone outside repo or download the `33 MB` skill zip when needed; full offline library is `1.1 GB`). Offer **"Signature Code-Rendered 3D Film"** (`$90 to $180`, `5 to 10 days`) on `docs/index.html` **only after rendering 1 real sample clip** on Linux/WSL2.

---

## 9. `hassancs91/claude-faceless-shorts-creator` Evaluation (Dec 2026: MIT, `480` stars)

- **What it is:** 5-skill Claude Code Shorts studio (`make-short`, `make-ai-short`, `make-vox`, `vidtsx-2d-generator`, `suggest-sfx`) + 12 TSX example shorts, `blue-man` generative short, and `vox-1-coffee` collage short (`133 MB` repo).
- **Why we skip its runtime stack:** Requires **paid ElevenLabs** (free tier has NO commercial rights!), optional **paid fal.ai**, and **Remotion** (seat-capped >3 seats). Also skip redistributing its bundled ElevenLabs/fal-generated media; stick to **Openverse CC0**, **`Barty-Bart` CC0 `.ogg`**, and **`Earshot` MIT**.
- **5 free workflow patterns we adopt immediately into HyperFrames + `studio_vo.py`:**
  1. **6-Beat Seamless Loop Grammar:** `HOOK (frame 0 = thumbnail) -> SETUP -> QUIZ -> REVEAL -> TWIST -> LOOP (end frame == frame 0)`, with **no dated "like & subscribe" CTA outros**.
  2. **Per-Client `brand.md` Contract:** One short style sheet (`palette`, `type`, `motion`, `SFX taste`) loaded before every video in a client's monthly Shorts/Reels retainer.
  3. **Cheapest-Source Collage Layer Hierarchy (`make-vox`):** Build layers as `HTML/SVG -> PNG` -> `claude-drawing-skill` CPU art -> `rembg` cutout -> generated image last. Zero API cost!
  4. **Local Word-Exact Captions:** Use local timestamps (e.g., `faster-whisper` over our commercial-safe `Qwen3-TTS` / human Bangla/English reads) instead of paid ElevenLabs timestamps.
  5. **RMS-Diff SFX Audibility Check (`suggest-sfx`):** Verify every cue actually moves the mix RMS instead of getting buried under music/VO, and compound verified CC0 clips in one reusable local library.

---

## 10. `AustinZ21/cinematic-skills` & Viral Hooks Audit (Dec 2026)

### A. `AustinZ21/cinematic-skills` (**MIT**, `516` stars, `2 MB`) — **Adopt Now**
Built natively on **`HyperFrames` + `GSAP` + `Blender`** (zero stack friction!).
- **`shot-director` (Stable, `$0`, CPU):** 22 camera moves, 9 look-alike pairs (zoom vs. dolly, pan vs. truck, tilt vs. pedestal), start/end/hold specs, and failure checklists. Works across HyperFrames, Three.js, Blender, and ad briefs.
- **`still-to-film` (v0.1, WebGL2 `depthshot.js` + HyperFrames):** Turns a client's **flat product/business photos** into real **2.5D parallax moving shots** with water/energy masks, sprites, film finish, and `flash_check.py` QA. Strong upsell (`$35 to $60`) when clients have no video footage!
- **Commercial license trap caught (`NOTICE.md`):** **`Depth Anything V2 Large` is NON-COMMERCIAL**. For paid client work, **use `Depth Anything V2 Small` (`Apache-2.0`, fits `RTX 3050 4GB`)**, and verify `Swin2SR` weights before commercial runs (skip 4x upscale when source photos are already high-res).

### B. Viral Hooks Skill Alternatives (Reel unnamed; 4 MIT repos verified)
| Repo | License & Stars | Best Use |
|---|---|---|
| `vyralcontent/content-skills` | **MIT** (`600`, `306 KB`) | Broad platform-specific pack (`viral-short-form`, TikTok, YouTube Shorts, IG Reels) — matches the Reel's "200k+ videos" framing. Ignore any paid Vyral tier. |
| `rediumvex/viral-hooks-skill` | **MIT** (`208`, `21 KB`) | Fast 100-formula cheat sheet across 10 psychology triggers (Curiosity, Contrarian, Proof, Myth Buster, Data). |
| `Liamrjohnston/hook-master-skill` | **MIT** (`46`, `29 KB`) | Best **hook critique & QA router** (`viewer-panel`, `four-failures-check`, `visual-match`, `lock-in` payoff; zero fake stat claims!). |
| `kumard3/viral-hooks-skill` | **MIT** (`3`, `123 KB`) | Optional small niche reference list with source links. |

- **Adopted workflow rule:** Combine `shot-director` camera specs + `rediumvex` hook formulas + `hook-master` `visual-match` (shot, text, and spoken line agree on frame 0), and log **our own real retention/reply results** in a local `brand/my-winning-hooks.md` file instead of relying on unverified viral claims.

---

## 11. `Ootto-AI/claude-virality-skill` & 10-Style Mapping (Dec 2026)

### A. `Ootto-AI/claude-virality-skill` (**MIT**, `41` stars, `8 KB`) — **Adopt Checklist Only**
Real A/B lesson from 262 posts (`3.5M` views): the *exact same text hook* (`"99% don't know"`) flopped at `522` views on a static card and hit `35,834` views when typed live inside a real app. **Skip** Ootto's auto-posting MCP service; **adopt the 8-point Frame-0 Hook QA + Two Silent Questions**:
- **Two Silent Questions (answered in `<1.6s`):** (1) *What is this about?* (2) *What do I get if I stay?*
- **8-Point Frame-0 Checklist:** (1) moving on frame 0 (no black/fade-in), (2) recognizable real app/logo/problem (no abstract tunnels), (3) main element `>= 40%` of frame, (4) big visual event before `3.0s`, (5) claim lands word-by-word at `1.2–1.6s`, (6) first spoken word `<0.5s` (no `"Hi guys"` filler), (7) works 100% on mute, (8) about the *viewer's* business/account.

### B. Magiclight.AI (`Gemini 4 Argon`) & 10 Animation Styles
- **Skip Magiclight.AI:** closed cloud SaaS (`argon` is a script model inside Magiclight's paid plans, not an open-source repo). Also skip unverified Facebook DM/share ZIP funnels.
- **Map all 10 styles to our `$0` commercial-safe stack:**
  - *Pixel Art, Hand Sketch, Watercolor, Comic Book, Paper Cutout, Retro 8-Bit* -> **`cloveric/claude-drawing-skill` (MIT, CPU)** + **`bang-motion` (MIT)**.
  - *Claymation, LEGO, Low-Poly 3D, Cinematic 3D CGI* -> **`Blender 4.5 LTS` (Cycles OptiX + `mcp-for-blender` on RTX 3060 12GB)** or **`Three.js` 12-pass WebGL**.
- **Official Anthropic `skill-creator`** (`anthropics/skills`): useful pattern for distilling our own winning call/video transcripts into reusable `SKILL.md` files once we gather client data.

---

## 12. `doorlessai/stickman-video-director` Deep Audit (Dec 2026)

- **Metadata:** `MIT` license, `15,422` stars, `2,531` forks, active (`pushed_at: 2026-12-28`), **`1.1 GB` repo** (`1,125,667 KB`, mostly `assets/readme/` demo `.mp4`/`.gif` files). **Do not full-clone into this repo**; inspect/pull individual files or shallow-clone into `/tmp/skill_audit/` only.
- **Sister repo spotted:** **`doorlessai/explainer-video`** (`MIT`, `7,703` stars, `301 MB`, updated `2026-12-29`) — 100+ pure `Three.js` & Canvas styles at `$0` AI video cost. Queue for separate evaluation before listing any new 3D styles.

### A. Verified 890-Asset Commercial-Safe Audio Library (`b-audio-library`)
Audited directly from `skills/directing-stickman-videos/assets/b-audio-library/catalog.json` (`1.79 MB`):
- **Counts:** `890` deduped assets (`730` SFX, `85` stingers, `44` transitions, `31` music tracks) with `sha256` + `canonical_pcm_sha256` hashes.
- **Licenses (zero NC / Research-Only files):** **`825` `CC0-1.0`** (Kenney interface/impact/rpg/digital/jingles, artisticdude swishes, fupi erase, etc.), **`59` `CC-BY-4.0`**, **`6` `CC-BY-3.0`** (Incompetech scores like *Sneaky Snitch*, *Carefree*, *Morning*, *Investigations*, *Temple of the Manes*, etc.).
- **CLI helper:** `node scripts/audio-library.mjs recommend --style B9 --beat diagram` / `export --ids ... --out <dir>` writes portable `audio-selection.json` + ready-to-paste `CREDITS.md` with zero npm dependencies.

### B. Mode B (`B1-B10`) Matrix vs. `$0`-Upfront Fit
README states all Mode B demos used Codex's built-in `gpt-image-2` for image assets. Verified `references/b-style-profiles.json` + `scripts/` to separate **pure-code `$0` API** styles from **image-gen-dependent** styles:

| Style | Visual Look | Asset Requirement (`$0` Check) | Key Reusable Scripts / Fit |
| :--- | :--- | :--- | :--- |
| **`B9` Whiteboard Animation** | `#FEFEFC` canvas, fine ink, red accent, gray captions | **Pure code (`$0` image API)** | `b9_sketch_kit.py` (rounded monoline pen alphabet, 8-handle editor marquee drags), `b9_check_stroke_schedule.py` (`peak_simultaneous_writing == 1`), `b9-preflight.cjs`. **Top direct upgrade for `templates/stickman_explainer/`.** |
| **`B7` Pixel Theater** | Crisp integer pixel art, white cast, game-like twist | **Pure code (`$0` image API)** | `b7_pure_pixel_kit.py` + `b7_pixel_primitives.py` (1px Bresenham lines, integer sprites, `NEAREST` crops, 11x16 bitmap cursor). **Adopt for retro/tech Shorts after 1 sample clip.** |
| **`B3` Retro TV** | Luminous white silhouettes, phosphor bloom, CRT bezel | **Pure code (`$0` image API)** | `b3-graphics.mjs` (`16:9` + `9:16`); `b3_crt_engine.py` (`2x` supersampled, RGB aberration, scanlines, landscape only). **Adopt for mystery/science explainers after 1 sample clip.** |
| `B1` Minimal Line Art | Near-white paper, expressive linework + key text | Needs image gen for characters (code handles diagrams/reveals) | `b1-ui-kit.mjs`, 20s preview gate. |
| `B2` Colorful Hand-Drawn | Warm paper textures, illustrated rooms + ivory captions | Needs image gen for room/desk plates (code draws stick figures) | Pair with `claude-drawing-skill` backgrounds instead of paid image APIs. |
| `B4` Survival Thriller | Half-shadowed white-glove suspense, `<= 3s` shot rule | Needs image gen (locks Brian voice override rule) | Borrow `<= 3s` shot-escalation pacing rule only; skip paid image gen. |
| `B5` Avatar Explainer | Warm paper, corner presenter + expressive stickmen | Simple stickman host is pure code; real/complex presenters need image gen | `b5-caption-rig-kit.mjs` (RMS 3-state mouth sync + word-flash captions). |
| `B6` Meme Story Animation | Big heads, layered scenery, fast tracking shots | Needs reviewed character image packs | Skip until client pays for custom character art. |
| `B8` Greek Mythology | Painterly temples, golden light, cartoon cast | **Strictly image gen** (code faces banned) | Skip for `$0`-upfront tier. |
| `B10` Slice of Life | Faceless white figures, dark cyan / warm lamp moods, no VO | Layered local assets + semantic caption motion | Good portrait-first silent habit Reel concept using HTML/SVG layers. |

### C. Direct Comparison vs. Our `templates/stickman_explainer/`
- **What we already have that beats it for our stack:** Our local [stickman_explainer](file:///home/antigravity/IKARUSops/ContentCreation/templates/stickman_explainer/) runs on **HyperFrames `0.10.80` (`Apache 2.0`) + GSAP `3.15.1`**, already passes `check --json` (`errors=0 warnings=0`), has warm `#F7F5F0` dotted paper + WCAG AA `#C41628` red, ships `script_explainer_18s.json` (EN + Bangla), and plugs directly into our commercial-safe `voiceover/studio_vo.py` pipeline.
- **What to steal/port (zero-cost, high leverage):**
  1. **890-asset `b-audio-library`** (`825` CC0 + `65` CC-BY 3.0/4.0) + `CREDITS.md` export workflow.
  2. **B9 `SerialPen` single-pen stroke scheduler** (`peak_simultaneous_writing == 1`) + 8-handle marquee drag/copy metaphor (feels hand-edited, not generic slide fades).
  3. **B7 pure integer pixel kit** & **B3 dual-ratio CRT graphics** for distinct YouTube/Reels retainers (list on `docs/index.html` only after rendering 1 real sample clip each).
  4. **20-second voiced preview gate** before full 8-min renders, plus **continuous `1x` `WordBoundary` -> `words.json` alignment** pattern from `edge-tts-narrate.mjs` (use `studio_vo.py` or human+Adobe Enhance for final paid voices, not Edge TTS).
  5. **Thumbnail & Publishing Kit** prompt structure (`T01-T20` layout + 5 title options + pre-publish checklist) as a free/upsell finishing step.
- **What to skip:** Mode A (`Google Flow` / paid video credits), all **4 README sponsored API partners** (`DeepTime`, `APIMart`, `OpenSpeaker`, `Renoise`), image-API-locked styles (`B8`, complex `B5`, `B6`, `B4` assets), and cloning the full `1.1 GB` repo.

---

## 13. 3D Character QA Gate & Layered 360° Interior / Split-Screen Lessons (Dec 2026)

### A. Hype & Skepticism Filter (No Unverified Model Claims or DM Funnels)
- Both Facebook Reels (`Arieladhidevara` "Opus 5.6 game-ready 3D character" in a BLOK M transit scene, and `Vibecoder.Alagappan` / `@ganz.webdeveloper` "Claude 5.6 bedroom UI") are **social-media engagement / lead-magnet clips** without full transcripts, reproducible tutorials, or public repos.
- **Rules:** Do **not** build offers or docs around unverified model names (`"Opus 5.6"`, `"Claude 5.6"`), skip `"comment repo"` DM funnels, and treat unverified third-party sites (`thejawara.com`) as untrusted.

### B. 7-Gate Game/Web-Ready 3D Character QA Checklist (Phase 2, RTX 3060 12GB)
Always separate concepting/scripting (AI chat) from actual 3D geometry, UV packing, and rigging (dedicated pipeline like Blender 4.5 LTS). Never promise a one-shot chat prompt exports a game-ready rig. Before delivering or shipping any character `.glb`:
1. **Wireframe & topology:** Clean quad flow around shoulders, elbows, knees, and mouth; no non-manifold edges or hidden dense clutter.
2. **UV checker pass:** Non-overlapping UV islands with consistent texel density (inspect using a checkerboard texture).
3. **Tangent-space normals & GGX PBR roughness:** Baked high-to-low normal maps plus calibrated roughness/metallic maps (dielectric vs. metal separation).
4. **Linear Blend Skinning (LBS) & Two-Bone IK:** Weight-paint check across extreme bend poses so joints deform cleanly without pinching or candy-wrapping.
5. **Facial blendshapes / visemes:** Named shape keys for blink, brow, smile, and basic lip sync when dialogue is required.
6. **Staged generation & token budget:** Lock proportions, silhouette, and turnaround specs first; iterate parts separately instead of burning tokens on full re-runs.
7. **Live runtime check:** Load the exported `.glb` inside a real Three.js / browser scene to verify lighting, scale, animations, and mobile FPS.
- **Pricing boundary:** Keep custom rigged 3D characters **out** of the `$25-$50` 48h wedge offer; quote only as a **Phase 2 custom tier (`$150+`)** on the RTX 3060 12GB PC after rendering 1 real proof clip.

### C. Layered `360°` Interior / Showroom Architecture & Split-Screen Reel Hook
Interactive property/showroom apps (`3D UI`, `360° Tour`, `Backend`, `Admin panel`) must be built in **4 separate layers** (never one-shot):
1. **Floorplan & scope lock:** Approve 2D proportions, room labels, and required admin views before touching shaders.
2. **Lighting & panorama renders:** Render `360°` equirectangular panoramas or baked PBR interiors in **Blender Cycles OptiX** (RTX 3060 12GB) using CC0 scanned textures (`ambientCG` / `Poly Haven`).
3. **Interactive frontend:** Build the `3D UI` / `360° Tour` viewer in **Three.js** with static mobile fallback posters (`DPR <= 1.5`).
4. **Backend & Admin panel:** Wire room/inventory/booking state in a separate backend and client-owned admin view (`$0`/seat).
- **Retainer/upsell fit:** Strong Phase 2 offer for real estate, interior designers, cafes, and showrooms (list on `docs/index.html` only after rendering 1 real sample).
- **Immediate `$0` marketing win (use now on `@IKARUSmotion`):** Borrow the **split-screen transformation hook** (`Basic Wireframe / Static Post` on top or left vs. `Polished Studio Render / Live Interactive Site` on bottom or right) as an organic X/Reels format — high watch-through, mute-friendly, and directly proves craft without hype claims.

---

## 14. Automated Talking-Head Engine (`templates/talking_head/` — Motion Pilot Audit & Build)

### A. Reality Check: Motion Pilot Desktop (`Anisur Rahman Pro`)
- **What it actually is:** Commercial closed-source BD editor (Windows app, Android app, Premiere/AE plugins). `"Free Claude AI"` refers to sending a merged clip's `.srt` transcript to Claude to produce a structured JSON beat sheet (`timestamp -> layout -> card`), which the desktop preset engine then renders.
- **Commercial positioning:** Most coaches, doctors, agencies, and founders do **not** want to buy and learn DIY editing software. We offer **done-for-you finished Reels** (`$35 / 3,500 BDT` single, `$120/mo / 12,000 BDT/mo` 4-Reel pack, free 8s preview from their raw phone clip first) at `$0` software cost.

### B. 2026 Open-Source Reference Audit
| Repo | License & Stars | Keep vs. Skip |
|---|---|---|
| `heygen-com/hyperframes` *(active)* | **Apache-2.0** (`116k`) | Core overlay doctrine (`rail-first, embed-scarce`) & Chromium/HarfBuzz Bangla shaping. |
| `ArtCog/chatmonteur` | **MIT** (`11`) | Adopt **Plan Gate** (anti-strobing, drought, repeat-layout checks) & **File Gate** (`.qc.json`, A/V parity, audio levels, contact sheet). |
| `wrg32786/aigent-talking-head` | **Apache-2.0** (`12`) | Reference for local Whisper + FFmpeg + Chrome phone-clip Reel presets. |
| `Forward-Future/scarlet` | **MIT** (`2,252`) | Watch/optional GUI for long `10-30 min` Windows podcasts; skip for fast `30-90s` Reels. |
| `CEOmarabha/talking-head-autoeditor` | **MIT** (`1`) | Reference for source-referenced artifact/lip-sync QA checks. |

### C. Production Architecture (`templates/talking_head/`)
1. **Ingest (`ingest.py`):** Merge-first FFmpeg normalization onto one CFR `30 fps` / `48 kHz` clock (`enhance=off|low|medium`), UTF-8 Bangla/English `.srt` parser, optional local `faster-whisper` (`<3 GB` VRAM int8 on RTX 3050 4GB), optional `OpenCV` face tracker (studio portrait fallback on CPU), and mastered audio (`voiceover.mixer` vocal chain + `-8.5 dB` sidechain ducking + 120 BPM groove + filtered air swooshes).
2. **Schema & Plan Gate (`schema.py`):** Constrained Pydantic v2 EDL (`6` layouts: `full_speaker`, `side_left_card`, `side_right_card`, `punch_zoom_keyword`, `broll_cutaway`, `split_compare`; `7` card types: `title_lower_third`, `hero_icon`, `icon_list`, `stat_counter`, `quote_callout`, `big_keyword`, `before_after`).
3. **Hybrid Compositor (`overlay.html` + `render.py`):** Smooth cubic-eased speaker side-framing / face-centered punch-in zoom / split-compare grade under transparent Chromium/HarfBuzz RGBA overlays (`Mukti` + `Lohit Bengali` for exact Bangla conjuncts; zero broken `drawtext` glyphs).
4. **File Gate & Preview UI (`render.py` + `preview_ui.html`):** Exact A/V parity (`|v - a| <= 0.05s`), `volumedetect` checks, 6-panel QC contact sheet, `.qc.json`, and zero-dependency browser EDL editor mirroring Motion Pilot's modal UX.
5. **Hardware allocation:** Runs fast on CPU/RTX 3050 4GB (`faster-whisper` int8, `RVM` HD real-time, `SAM 2.1 base-plus` 323 MB). Reserve RTX 3060 12GB only for `SAM 2.1 large` (898 MB) hair cutouts and `Real-ESRGAN` `High` upscaling.

---

## 15. Harness Engineering v2.0, Resolve/Premiere NLE Handoff & 2026 Market Benchmarks (Dec 2026)

### A. DaVinci Resolve (21.1+) & Premiere Pro + Claude Integration Rules
- **DaVinci Resolve Free (21.1+, Sept 2026):** Blackmagic moved **Python scripting AND native built-in MCP server to Studio-only (`$295`)**. Do **not** build `$0` pipelines on Resolve Python API or fragile Lua bridges (`flamexnreal/davinci-resolve-ai-bridge-mcp`, `emircbngl/davinci-resolve-mcp-free` exist if ever needed manually).
- **Adobe Premiere Pro (2025-2026+):** No official Adobe MCP server yet; UXP is GA (25.6+) and CEP stops accepting new submissions Dec 2027 (removed Dec 2029). Community leader: `hetpatel-11/Adobe_Premiere_Pro_MCP` (MIT, 1,193 stars). *(Skip archived `leancoderkavy/premiere-pro-mcp`.)*
- **Winning `$0` universal NLE handoff (`templates/talking_head/nle_export.py`):**
  - Export **FCP7 XML (`xmeml` v5)** (native in **BOTH Resolve Free AND Premiere Pro 2020-2026+**; Premiere rejects modern FCPXML v1.10/1.11!) + **OpenTimelineIO (`Timeline.1` JSON)** + **ProRes 4444 straight alpha (`overlay_alpha.mov`, `yuva444p10le`)** + UTF-8 **`captions.srt`** + 48 kHz WAV + `README_IMPORT.txt`. Zero paid plugins, pixel-perfect baked HarfBuzz Bangla overlays on `V2`.

### B. Harness Engineering Upgrades Applied (`templates/talking_head/` v2.0)
Grounded in Anthropic (*Effective harnesses for long-running agents*, *Demystifying evals*, *Harness design*), OpenAI (*Harness engineering*), Martin Fowler's 2x2 Control Matrix, Philo Labs (*AgenticVBench* `arXiv:2605.27705`), and OpenMontage:
1. **Shift-left validation:** `--validate-only` runs structural `probe_media` + `run_plan_gate_structured()` (structured `{code, severity, segment_id, message, fix_hint}`) + deterministic 0-100 `evaluate_plan()` rubric **before** FFmpeg/Playwright.
2. **SHA-256 cached stages & `manifest.json` lineage:** `--work-dir` persists `01_normalized.mp4`, `02_face_track.json` (honest `source: opencv|fallback` provenance), `04_master_audio.wav`, and `manifest.json` (input/overlay/plan hashes, tool versions). Editing captions never re-encodes raw video.
3. **Pre-render `--storyboard` gate & atomic writes:** Renders Frame-0 + every segment midpoint + outro in seconds before full encoding; writes canonical MP4/JSON/JPG via `.tmp.<pid>` + `os.replace()`.
4. **Hardened File Gate:** Verifies `width`/`height`/`fps`/`codec=h264`/`pix_fmt=yuv420p`, exact A/V parity, **EBU R128 `-14 LUFS`** integrated loudness & true peak (`ebur128`), `blackdetect`, and full-coverage QC contact sheet.
5. **20-case regression suite:** `tests/test_talking_head_harness.py` (5 golden + 15 adversarial cases, runs in `0.02s` on CPU).

### C. 2026 Talking-Head Editing Market Anchors
- **Global short-form (`<=60s`):** AI SaaS (`$15-$29/mo`), Fiverr/Upwork budget (`$5-$65/clip`, Fiverr adds `5.5% + $3.50` buyer fee under `$200`), mid-tier studios (`$50-$150/clip`, `$295-$1,500/mo`), boutique retainers (`$849-$3,000+/mo`). Direct reel URLs lift Upwork reply rates to **`15.25%`** (vs `6.95%` baseline).
- **Local Bangladesh:** Belancer commodity (`300-1,500 BDT`), Dhaka public Reels (`from 1,500 BDT`), polished studio Reels (`2,500-8,000 BDT`), FB Growth retainers (`15,000-40,000 BDT/mo`).
- **Our winning wedge:** **`$35 / 3,500 BDT`** (`2,500 BDT` promo floor) done-for-you talking-head Reels + **`$120/mo / 12,000 BDT/mo`** 4-Reel pack + optional editable Resolve Free / Premiere Pro NLE bundle, backed by **HarfBuzz Bangla captions**, **proof-first `broll_cutaway` spotlights**, **human-safe silence trimming**, **`9:16` platform safe zones**, and **`-14 LUFS` audio**.

## 16. Top 10 Claude Video Skills Deep Audit (Dec 2026)

Downloaded, license-checked, and security-scanned all 10 repositories from the Reel *"Top 10 skills de Claude para hacer videos"* (8 cloned in `/tmp/skill_audit/` and removed before commit; 2 blocked after `gh api` license checks). No shell-pipe installers (`curl | sh`) or telemetry endpoints were found in the downloaded scripts.

| # | Repository | Live Stars | Exact License | Commercial Verdict | Key Findings & Integration |
|---|---|---|---|---|---|
| 1 | `heygen-com/hyperframes` | 117,186 | **Apache-2.0** | **Active Core (`v0.10.84`)** | Open CLI `check`/`render` passed with `0` errors / `0` warnings on both templates; bumped pin `0.10.80` -> `0.10.84`. Skipped Pro-only skills (`reverse-any-video`, `style-sampling`) and usage beacons. |
| 2 | `OpenMontageInc/OpenMontage` | 92,119 | **AGPL-3.0** | **Reference Only** | Copyleft AGPL-3.0; studied `schemas/` layout (`artifacts`, `checkpoints`, `pipelines`, `styles`, `tools`) only. Zero code copied. |
| 3 | `Vincentwei1021/video-shotcraft` | 30,037 | **Apache-2.0** | **Safe — Integrated** | Ported modular shot concepts (`camera_dolly_through_type`, `card_tilt_3d_reveal`, `split_before_after_wipe`, `metric_counter_punch`) into `templates/hyperframes_launch/motion_recipes.json`. Skipped Remotion & `HiAPI`. |
| 4 | `kajisho5/ffmpeg-skill` | 19,383 | **MIT** (v5.6, includes Browser Use MIT notice) | **Safe — Integrated** | Zero-API local Rust CLI/MCP (`takes` workflow, `contract --json`, OTIO, single-encode checks). Adopted repeated-take/false-start comparison into `detect_retakes()` / `filter_retakes()` in `templates/talking_head/ingest.py`. Optional local `npx ffmpeg-skill`. |
| 5 | `remotion-dev/skills` | 10,669 | **Remotion License** | **Skip Runtime** | Free only for individuals / `<= 3` employees; no derivative resale. Kept Apache-2.0 HyperFrames as primary engine. |
| 6 | `mromidev/claude-animated-shorts` | 8,155 | **MIT** | **Safe — Integrated** | 2D characters in 3D Three.js world (`short_qa.py`). Adapted black/white/freeze/1-frame-pop luminance checks into `scripts/video_qa.py`. |
| 7 | `Vincentwei1021/anything2explainer` | 4,382 | **PolyForm Noncommercial 1.0.0** | **BLOCKED** | Explicitly forbids commercial studio use without prior authorization. Not cloned, zero code/templates reused. |
| 8 | `bangtutorial/bang-motion` | 4,100 | **MIT** (v1.53.1) | **Safe — Integrated** | Single-canvas camera pan concept (`continuous_world_pan`) added to `motion_recipes.json`. |
| 9 | `nateherkai/herk-edit-kit` | 3,916 | **MIT** + `PIPELINE-USE-PERMISSION.txt` | **Safe — High ROI Integrated** | **Native HyperFrames + GSAP.** Adopted Rule #11 explicit `SLOT_DURATION` hold in **all 8** sub-compositions across `templates/hyperframes_launch` and `templates/stickman_explainer`, `preflight_hyperframes_dir()`, `check_beat_sync()`, `cut-mistakes` review-gated retake detection, and 6 Signal Vermilion recipes in `motion_recipes.json`. **Excluded** Nate/AIS brand assets and skipped paid `transcribe-elevenlabs.mjs` (`ELEVENLABS_API_KEY`). |
| 10 | `Vincentwei1021/video-talkcraft` | 3,028 | **PolyForm Noncommercial 1.0.0** | **BLOCKED** | Explicitly forbids commercial studio use without prior authorization. Not cloned, zero code/templates reused. |

### New Commercial-Safe Studio Utilities Added
- **`scripts/video_qa.py`:** Universal delivery QA gate (`ffprobe` codec/pix_fmt/A-V parity, `ebur128` `-14 LUFS` / `-0.5 dBFS` TP, `blackdetect`, blank white-flash scan `mean > 250 && std < 4.0` so ink-on-paper whiteboard scenes pass cleanly, `freezedetect`, 1-frame pop detector), BPM `--bpm`/`--cuts` beat-sync validator, `--hyperframes-dir` slot-hold/asset/CDN preflight, optional `--contact-sheet` and `--report-json`.
- **`templates/hyperframes_launch/motion_recipes.json`:** 12 reusable Signal Vermilion HyperFrames + GSAP recipes with explicit license provenance.
- **`templates/talking_head/ingest.py`:** Added Unicode-safe English & Bangla `detect_retakes()` and `filter_retakes()` (prefix restarts + repeated takes, review-gated so intentional emphasis is preserved).
- **`tests/test_studio_qa_and_retakes.py`:** 10 automated checks covering QA gates, beat-sync, template preflight, English/Bangla retakes, and `motion_recipes.json` hygiene (`30/30` total tests green).

### Quick Usage
```bash
python3 scripts/video_qa.py docs/assets/demo_talking_head.mp4 --hyperframes-dir templates/hyperframes_launch
python3 scripts/video_qa.py docs/assets/demo_shorts_styles.mp4 --hyperframes-dir templates/stickman_explainer
python3 scripts/video_qa.py --bpm 120 --cuts 0.5,1.0,2.0
python3 -m unittest discover -s tests -v
```

### Talking-Head v2.1 Upgrades (from Motion Pilot `ref-2` Teardown)
- **Warm Studio Paper theme (`paper_clean`):** `#F7F5F0` background, `#141418` ink, `#C41628` WCAG AA small red, plus `framed_speaker: true` rounded speaker viewport with single Signal Vermilion rim (no double `#sideScrim` divider).
- **New editorial cards & layout:** `checklist` (staggered white/obsidian cards with check badges), `image_slot` (dashed `ADD PHOTO HERE` drop-zone with `image_need` prompt), `corner_image` (floating rounded photo card with `2px #E61E32` rim when `broll_path` is provided, or pending drop-zone when empty), and `calendar`/`pin`/`users` icons.
- **Zero-API AI Planner (`preview_ui.html`):** Built-in `Copy Prompt for Claude / ChatGPT` + `Load Pasted Plan` (strips markdown code fences and validates segments immediately) alongside theme and `framed_speaker` toggles.
- **QA & tests:** `33/33` unit tests green (`tests/test_studio_qa_and_retakes.py` + `tests/test_talking_head_harness.py`), storyboard verified visually at `score=98/100`.

## 17. 9-Video Reference Audit (`ref-3` x6 + `ref-4` x3) & Matting License Check (Dec 2026)

Analyzed 9 vertical `9:16` Reels/Shorts (`360x640`, continuous beds with `0.0%` dead air on 8 of 9; `v1`/`v2`/`r4_v1`/`r4_v3` clipped true peaks `+0.2` to `+2.4 dBFS`, and `r4_v2` was quiet at `-27.1 LUFS` — confirming our `-14 LUFS` / `-1.5 dBTP` mastering edge!).

### Patterns Captured into Our `$0` Commercial-Safe Arsenal
- **`templates/talking_head/` v2.2:** Added **`split_50_50_top_board`** (50/50 vertical explainer: warm `#F7F5F0` or obsidian diagram board top half + face-centered speaker bottom half + mid-seam Bangla/English captions + optional `step_index` / `step_total` step progress rail, adapted from `ref-3` `v5` + `v6`).
- **`templates/hyperframes_launch/motion_recipes.json` (12 -> 21 recipes):** Added `editorial_monochrome_serif` (`ref-3 v1`), `timeline_monitor_wrapper` (`ref-3 v1/v5`), `text_mask_video_fill` (`ref-3 v3`), `style_grid_showreel_28s` (`ref-3 v4`), `beat_cache_speed_compare` (`ref-3 v5`), `floating_ui_stack_behind_head` (`ref-3 v4`), `triple_before_after_wall` (`ref-4 r4_v1`), `layered_raw_vs_final_reel` (`ref-4 r4_v2`), and `red_ribbon_recap_opener` (`ref-4 r4_v3`, original Signal Vermilion opener with zero streaming-brand trademarks).
- **`templates/variety_showreel/` -> `docs/assets/demo_variety_showreel.mp4`:** Rendered a **`25.0s` `720x1280` `30fps` 8-beat vertical flagship showreel** (`av_diff=0.0s`, **`-13.9 LUFS` / `-1.4 dBFS` TP**, `8/8` slot holds, `55/55` WCAG contrast checks, `0` findings in `scripts/video_qa.py`) + bundled `assets/mukti.ttf` (`MuktiLocal` `@font-face`) for reliable offline Bangla conjunct shaping in HyperFrames + poster `docs/assets/poster_variety_showreel.jpg`.

### Verified Late-2026 Background Matting / Text-Behind-Head Licenses
- **SAFE (commercial OK):** **`ZHKKKe/MODNet`** (**Apache-2.0**, code + weights), **`ZhengPeng7/BiRefNet` / `BiRefNet-V2`** (**MIT**, code + weights; `lite` ~`2.0 GB` VRAM), **`Google MediaPipe Selfie Segmentation`** (**Apache-2.0**, real-time CPU), **`xuebinqin/U-2-Net`** (**Apache-2.0**).
- **BLOCKED / Caution:** **`rembg` default `bria-rmbg` (`RMBG 2.0` / `RMBG 3.0`)** is **CC BY-NC 4.0** (non-commercial — NEVER use in paid work!); **`PeterL1n/RobustVideoMatting` (RVM)** is **GPL-3.0** (do not redistribute in closed-source bundles).






