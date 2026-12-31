# IKARUS Motion Studio OS v1.0 (Google AI Pro + Open-Source Stack)

> Master long-term operating plan built Dec 31, 2026. Aligns our already-paid **Google AI Pro (`$19.99/mo`)** subscription, our verified open-source tools, and a repeatable multi-agent production loop so every client brief ships faster, looks bespoke, and compounds into higher-margin retainers. **Economics milestone:** earning just **1 `$25` Promo Video** clears the entire **`$19.99/mo` Google AI Pro** bill.

---

## 1. Google AI Pro (`$19.99/mo`) Production Routing & Guardrails

### 1A. Included on Google AI Pro (Direct Access Links & Quotas)

Everything below is included in the active **Google AI Pro (`$19.99/mo`)** subscription (`$0` extra software spend on top of the existing plan). Confirmed Bangladesh availability and exact access URLs are listed per tool so nothing stays hidden.

| Tool & Direct Access Link | Verified Pro Quota / Specs | Best Studio Role | Mandatory Legal / Privacy / Credit Guardrail |
| --- | --- | --- | --- |
| **Google Flow (`flow.google.com`)** | Confirmed in BD (+ Bengali). **`50` daily + `1,000` monthly credits** (non-rollover). Images = `0` credits. **Veo 3.1 Lite** = **`10` credits/clip** (~100 monthly + up to 5 daily clips). Omni Flash 1.2 = `3` cr/s (`720p`). **`1080p` upscale `<=10s` = `0` credits** & Extend included. | Bespoke 4s to 8s hero B-roll and product-in-motion plates composited beneath HyperFrames / GSAP / HarfBuzz Bangla captions. Draft prompts carefully in English before generating so zero credits are wasted. Toggle `Return silent videos` on when only clean visuals are needed. | Visible watermark can be toggled **OFF in Bangladesh** (profile menu -> *Visible watermarking*); invisible SynthID stays. **No `4K` upscale** on Pro (Ultra-only). Do **not** upload strict-NDA client footage to consumer Flow web UI. No exclusive copyright or IP indemnity. |
| **Google Flow Music (`flowmusic.app`)** | **Flow Music `Plus` plan INCLUDED = `10,000` credits/month** (~2,000 songs/mo). Stem editing (vocals, drums, instruments) + commercial rights included. | Custom BPM-matched instrumental beds, risers, and brand motifs with vocals muted so videos never rely on cheap stock loops or synthetic chimes. | Commercial ads & monetized YouTube OK. **Never** resell raw tracks as stock audio or register in YouTube Content ID. Carries invisible SynthID audio watermark. |
| **Nano Banana 3 (`flow.google.com`, `aistudio.google.com`, `gemini.google.com`)** | Included (`0` credits inside Flow). Native **RGBA transparent PNG cutouts**, **3 to 6 layer decomposition**, **editable layered SVGs (`svg_layering`)**, **monocular metric depth maps**, **3D surface normals**, hard-mask editing. | "Pictures First" section concepts (`3` variations before coding), clean transparent logos/cutouts (replaces CC-BY-NC `bria-rmbg` for stills), editable EN/Bangla SVG graphics, and depth/normal maps for 2.5D parallax and Three.js. | Carries invisible SynthID + C2PA credentials. Use Paid API tier (funded by `$10/mo` linked GDP credits) for NDA client assets so data is not used for training. |
| **Google Colab (`colab.research.google.com` / `google-colab-cli`)** | Confirmed in BD. **`200` Compute Units/month** (locked to **primary subscriber `@gmail.com`**, not family members; check `Runtime -> View resources` or `colab usage`). **L4 (`24 GB`, Ada OptiX RT)** = `~1.5-2.0 CU/hr` (**`~100-130 hrs/mo`**); **T4 (`16 GB`)** = `~1.1-1.8 CU/hr` (**`~110-186 hrs/mo`**); A100 = `~5.3-8.9 CU/hr` (`~22-38 hrs/mo`). Unused CCUs expire after `90` days. | Immediate cloud GPU studio **today** without waiting for the RTX 3060 12GB PC. **Credit discipline:** use **T4** for `WhisperX` and `Depth Anything V2 Small`; use **L4** for `Qwen3-TTS 1.7B`, `Orpheus 3B Q8_0`, `IndexTTS-2.5`, `Dia 1.6B`, `BiRefNet`/`MODNet`, and `Blender 4.5 LTS OPTIX`. Offload multi-hour Blender renders to RTX 3060 12GB once set up. | **Batch production only.** Colab strictly bans 24/7 live web servers, customer-facing APIs, persistent tunnels (`ngrok`/Cloudflare), and crypto mining. **Disconnect and delete runtime** immediately after jobs finish. Save outputs to **5 TB Google Drive**. |
| **5 TB Google Drive (`one.google.com`)** | Total shared cloud vault across Drive, Photos, and Gmail (Family-shareable). | White-glove client delivery portals (`1080p`/4K masters, ProRes 4444 alpha `.mov`, FCP7 XML timelines, raw footage archives) and Colab render checkpoint storage. Replaces paid Frame.io/Dropbox/Vimeo Pro. | Organize per client (`IKARUS_Clients/<slug>/01_Raw`, `02_Working`, `03_Deliverables`). Never commit multi-GB videos to git. |
| **Gemini App (`gemini.google.com`) & Antigravity (`antigravity.google`)** | **Gemini 4 Neon** (`4x` free usage, 5-hour refresh window up to weekly cap) + Deep Research. Expanded Pro rate limits inside **Antigravity** IDE/extensions (Pro-eligible models). | Client research, script refinement, code authoring, and multi-agent production orchestration inside our verified Studio OS workflow. | Do not paste client secrets or payment credentials into consumer chats. |
| **Gemini in Android Studio** | Included with higher Pro quotas; code explicitly protected from model training. | High-margin **BD SMB Android Companion Apps** (`35K-120K BDT` / `$300-$1,000+`): order tracker, barcode inventory, delivery rider app paired with Firebase/Supabase in ~95%-Android Bangladesh. | Verify backend security rules (Firestore/RLS) and test real APK on physical Android devices before client handoff. |
| **Gemini Notebook (`notebook.google.com`, formerly NotebookLM)** | Pro tier: **`500` notebooks, `300` sources/notebook**, `4x` free usage, **watermark-free Video Overviews**, Audio Overviews, Slides, Infographics, Reports. | 15-minute client audit + executive slide deck + 2-minute Audio/Video Overview sent alongside the free 8s video preview to close higher-ticket retainers. | Do not paste client secrets, passwords, or payment credentials into notebooks. |
| **GDP Pro Credits (`developers.google.com/program`)** | **`$10/mo` (`$120/yr`)** in GenAI & Google Cloud credits **after linking your Google AI Pro plan**. Covers Gemini API (Paid Tier, **no model training**), Cloud Run, Vertex AI, Maps API (`~297` 1K or `~198` 2K Nano Banana 3 images/mo, or 2x via Batch API). | NDA-safe programmatic Nano Banana 3 batch makeovers and starter Firebase/Cloud Run hosting for client systems. | Primary subscriber only. Must manually link Pro plan at `developers.google.com/program` and activate Cloud Billing (`$5` Prepay deposit on a USD-endorsed BD dual-currency card or funded Payoneer card; keep paid balance `> $0`). Google Cloud charges **15% BD VAT** on direct billed usage. |
| **Google AI Studio (`aistudio.google.com`) & Workspace Apps** | Expanded daily playground limits; Gemini integrated in Docs, Sheets, Slides, Gmail, Drive, and Vids. | Fast prompt testing, structured JSON script prototyping, client proposals, and spreadsheet QA logs. | Treat Free API / consumer web UI as non-NDA; switch to linked `$10/mo` Paid API for NDA client assets. |
| **YouTube Premium Lite (`youtube.com`)** | Individual plan (plan manager only), **confirmed in Bangladesh**. Fewer ads, offline/background play on most videos. | Distraction-free research/reference study on desktop and mobile. | Does not activate during a free trial or if the account already has standalone YouTube Premium. |

### 1B. What Is Ultra-Only (Not Included on Pro / Unavailable in Bangladesh)

Do **not** plan workflows, quotes, or scripts around these Ultra-only or geo-restricted features:

| Resource | Google AI Pro (What We Have) | Google AI Ultra 5x (Missing From Pro) | Impact on Our Studio Plan |
| --- | --- | --- | --- |
| **Cloud Storage** | `5 TB` | `20 TB` (Ultra 20x = `30 TB`) | Zero impact: 5,000 GB handles dozens of client video vaults. |
| **Gemini App & Antigravity** | `Gemini 4 Neon` (`4x` free) & Pro-eligible Antigravity limits | `Gemini 4 Carbon` in Gemini app, `5x` Pro capacity, highest Opus 5.5 / Carbon quotas | Keep prompts scoped and lean; use `research` / `flash` subagents for lookups. |
| **Google Colab GPUs** | **`200` CCUs/mo** (`~100-130 hrs` L4 / `~110-186 hrs` T4) | `1,000` CCUs/mo (`~500-660 hrs` L4) & longest 24h background runtimes | Easy fix: use **T4** for Whisper/Depth, **L4** for TTS/Matting/Blender, disconnect immediately, offload long Blender jobs to RTX 3060 12GB. |
| **Google Flow Video** | `1,000/mo + 50/day`, `10 cr/clip` Veo 3.1 Lite, **free `1080p` upscale `<=10s`** | `10,000/mo`, `5 cr/clip` Veo discount, **`4K` upscale (`50` cr)** | Draft prompts carefully before spending `10` credits; deliver crisp `1080p` (upscale to 4K locally/Colab only if paid extra). |
| **Flow Music** | `Plus` (`10,000` cr/mo, ~2,000 songs) | `Member` (`30,000` cr/mo) | Zero impact: ~2,000 songs/mo covers 100x our client volume. |
| **GDP / Cloud Credits** | **`$10/mo` (`$120/yr`)** after linking | `$40/mo` (`$480/yr`) + GDP Premium perks | Zero impact during Phase 1: ~297 1K (~594 Batch) NDA images/mo covers early clients. |
| **Gemini Notebook** | `500` notebooks, `300` sources, `4x` free | `600` sources, `5x` Pro limits | Zero impact: 300 sources per client audit is huge. |
| **YouTube Benefit** | **YouTube Premium Lite** (plan manager only) | YouTube Premium Family + YT Music (6 accounts) | Minor personal perk difference only. |
| **Project Genie (`Genie 3/4`)** | **WAITLIST ONLY** (`labs.google/projectgenie`) | Direct access in 140+ countries | Zero studio impact: Genie has no 3D/code export anyway. Removed from active workflow. |
| **Playground (`playground.google`)** | Listed on Pro page, **restricted to US / India / select countries** | Higher limits in supported countries | Not available in BD (Google Labs blocks VPNs). Do **not** pitch playable games built here. |

---

## 2. Upgraded 3-Phase Value Ladder & Offerings

> Strict studio rule: only add a new offer to public `docs/catalogue.html` **after** rendering 1 real playable sample proof for it.

### Phase 1 (Now to Feb 1, 2027: Fast Revenue & `$20+` Goal)
Keep the live, proven wedge offers front and center (`7/7` Videos & Hooks demos already live):
- **Promo Video (`$25` / `2,500 BDT`, 48h):** Real screens/photos + kinetic HyperFrames + clean music (`16:9` + `9:16`).
- **3-Hook Ad Makeover (`$25` / `2,500 BDT`, 24-48h)** & **Whiteboard / Shorts / Talking-Head (`$35` / `3,500 BDT`, 48h)**.
- **Story-Driven Ad (`$45` / `4,800 BDT`, 72h):** Documentary sans + italic serif + animated data chart + parallax collage.
- **Full Launch Film (`$50` / `5,000 BDT`, 48h)** & **Website + Video (`$95` / `10,500 BDT`, 4-5d)**.
- **Monthly 4-Video Pack (`$120/mo` / `12,000 BDT/mo`)**.
- **New Phase 1 Add-on (list after 1 sample render): Cinematic Hybrid Ad (`$60` / `6,500 BDT`, 72h)**: combines Google Flow Veo/Omni plates (`1080p`), Nano Banana 3 RGBA product cutouts, stem-edited Lyria 4 music bed, Colab L4 emotional VO, and HyperFrames kinetic typography.

### Phase 2 (Feb to Mar 2027: High-Margin Expansion to `$300-$1,000/mo`)
- **Owned Business System / Mini-ERP (`$190-$350` / `22K-40K BDT`)**: zero monthly per-seat fees, benchmarked against SaaSUI patterns.
- **Pictures-First Scroll / 3D Flagship Website (`$180-$350` / `20K-40K BDT`)**: 3 Nano Banana 3 visual directions first, then scroll-scrubbed `oil-motion` or `blender-to-web` Three.js hero + `/jury` blind QA.
- **BD SMB Android Companion App + Admin (`$300-$1,000` / `35K-120K BDT`)**: built in Gemini in Android Studio + Firebase/Supabase (POS, courier tracking, stock scanner, bKash/Nagad logs).
- **Technical / Course Explainers (`$75-$150`)**: crisp math/diagram videos via `Manim` (MIT) + Colab L4 narration.

### Phase 3 (Apr 2027+: Recurring Retainers & Compounding Studio)
- **Monthly Growth Retainer (`$250-$600/mo`)**: 4 to 8 videos (Flow + HyperFrames + Talking-Head), landing-page conversion tests, monthly Gemini Notebook competitor audit deck, and managed 5 TB Drive asset vault.

---

## 3. The 5-Stage Multi-Agent Client Production Loop

Every client project follows one repeatable loop inside `clients/<slug>/` so we deliver exactly what was requested **plus** 1 to 2 thoughtful upgrades beyond the brief:

1. **Stage 1: Intake & `grill-me` Spec Lock**
   - Copy `clients/_template/` to `clients/<slug>/`. Run concise discovery questions (inspired by `mattpocock/skills/grill-me`): buyer type, single desired action, EN/Bangla language, currency, deadline, and raw assets.
   - Upload raw footage/assets to `IKARUS_Clients/<slug>/01_Raw/` on 5 TB Google Drive and paste the folder link into `brief.md`.
2. **Stage 2: Pictures-First Concepting & Benchmarks (Level 1)**
   - Pull 1 to 2 real shipped references from `brand/DESIGN_AND_MOTION_VAULT.md` (and `Nutlope/inspo` MCP when attached) or run `JuneYaooo/rea-video` to output a `VIDEO.md` shot breakdown for video references.
   - Generate **3 distinct Nano Banana 3 visual concepts** (at `0` Flow credits) and pick the strongest direction **before** writing page or timeline code. Lock tokens in `design.md` (using `brand/style_recipes.json` as the starting preset).
3. **Stage 3: Parallel Multi-Agent Build**
   - **Media / Audio Agent:** Flow B-roll plates (`1080p`, draft carefully at `10` cr/clip on Pro), Lyria 4 `Plus` stem-edited music bed, Nano Banana 3 RGBA cutouts/SVGs/depth maps, Colab batch jobs (**T4** for `WhisperX` / `Depth Anything V2 Small`, **L4** for `Qwen3-TTS` / `Orpheus` / `BiRefNet` or `MODNet` matting / single-scene `Blender OPTIX`; disconnect immediately after batch), and `librosa` beat-onset markers.
   - **Engineering Agent:** HyperFrames `0.10.84` + GSAP `3.15.1` (slot holds required), `templates/talking_head/` v2.2 (with `nle_export.py` when requested), `Manim`, or responsive HTML/Three.js (`blender-to-web` / `oil-motion` + `prefers-reduced-motion`).
4. **Stage 4: Blind Fresh-Context Critic Loop (Level 2)**
   - Hand rendered screenshots / MP4 to a separate **fresh-context critic** subagent (following `Leonxlnx/cook` + `juliobsz/skills` `/jury`):
     - **Web:** `1280x900`, `1280x720`, `390x844`, `320px` overflow, LCP/CLS, reduced motion, contrast, keyboard focus, interactive states, plus `cursor/plugins/deslop` diff cleanup.
     - **Video:** `scripts/video_qa.py` (codec, A/V parity, `-14 LUFS`, true peak, black/flat-white/freeze/1-frame pop, beat-sync), contact-sheet frame review, and `agentnativeinc/v2` timed diff review.
     - **Both:** `python3 scripts/audit_ai_markers.py` (0 violations).
   - Fix root causes and re-render until zero errors/warnings remain.
5. **Stage 5: White-Glove Delivery & Compounding Memory (Level 3)**
   - Deliver finals + 1 to 2 proactive value-add upgrades (e.g., matching `9:16` thumbnail, alt hook opener, or 2-minute Gemini Notebook pitch summary) in `IKARUS_Clients/<slug>/03_Deliverables/` on Google Drive.
   - Log winning hooks/conversion metrics in `brand/my-winning-hooks.md`, save reusable visual styles in `brand/style_recipes.json`, and update `AGENTS.md` + `craft-methodology` with every new verified lesson.

---

## 4. Audited Repo & Tool License Matrix (~45 Repos, Verified Dec 31, 2026)

> **Installed live in `.agents/skills/` and registered in `~/.gemini/skills/` (12 skills, 130 files, ~952 KB, MIT / Apache-2.0):** `deslop`, `frontend-design`, `design-taste-frontend`, `taste-copywriting`, `impeccable`, `emil-design-eng`, `interface-review`, `jury`, `cook`, `grilling`, `shot-director`, and `cinematic-film`. Each folder preserves its upstream `LICENSE` file.

### A. `ADOPT`: Commercial-Safe, `$0`, High Leverage
| Repo / Tool | License | Role in Studio OS |
| --- | --- | --- |
| `anthropics/skills` *(18/19 skills)* | `Apache-2.0` *(FLAG: `doc-coauthoring` has NO license)* | `frontend-design`, `webapp-testing`, `canvas-design`, `skill-creator` |
| `Leonxlnx/taste-skill` | `MIT` | Frontend art-direction & anti-AI-slop copywriting |
| `pbakaus/impeccable` | `Apache-2.0` | Design vocabulary (`polish`, `bolder`, `critique`, `audit`) |
| `jakubkrehel/skills` | `MIT` | `interface-review`, `viewport-audit`, accessibility, typography |
| `emilkowalski/skills` | `MIT` | Easing, choreography, layout-shift fixes, micro-interactions |
| `juliobsz/skills` (`/awwwards` + `/jury`) | `MIT` | Blind fresh-context visual, reduced-motion, and perf QA |
| `Nutlope/inspo` (`inspo-mcp`) | `MIT` | Free `$0` Mobbin replacement (832 sites, 68 components, `DESIGN.md` tokens; study only) |
| `mattpocock/skills` | `MIT` | `grill-me` client intake & `improve-codebase-architecture` |
| `cursor/plugins` (`cursor-team-kit/skills/deslop`) | `MIT` *(subdir)* | Lightweight git-diff hygiene cleanup |
| `vercel-labs/agent-browser` | `Apache-2.0` | Fast accessibility-tree headless browser checks |
| `cth9191/blender-to-web` | `MIT` | Numeric-spec Blender modeling to look-matched Three.js web heroes |
| `SYSTRAN/faster-whisper` | `MIT` | Fast `$0` local EN/Bangla speech-to-text & word timestamps |
| `librosa/librosa` | `ISC` | Beat/onset extraction into HyperFrames `timeline.json` |
| `ManimCommunity/manim` | `MIT` | Crisp math, diagram, and technical explainer animations |
| `JuneYaooo/rea-video` | `Apache-2.0` | Shot-by-shot video reverse engineering to `VIDEO.md` briefs |
| `agentnativeinc/v2` | `MIT` | Local Git-like video version control & timed browser diffs |
| `yt-dlp/yt-dlp` | `Unlicense` | Downloading client-owned footage & reference study clips |
| `obsproject/obs-studio` | `GPL-2.0` *(desktop app)* | Clean 60fps local screen & talking-head capture |
| `Moh4696/cinematic-skill` | `MIT` | Skia archival/documentary film engine (`sfx=False` for synthetic pop, English Skia text + Chromium HarfBuzz Bangla overlay, `studio_vo.py` + Lyria 4 `Plus` beds) |

### B. `CHERRY-PICK` / `COLAB-L4` / `RTX 3060`
| Repo / Tool | License | Role & Caveat |
| --- | --- | --- |
| `mengto/skills` | `MIT` | Pull selective `web-design/`, `3d/`, `procedural-film/` patterns; skip paid TTS wrappers |
| `Leonxlnx/cook` | `MIT` | Autonomous fresh-context build-critic-fix loop |
| `Nutlope/hallmark` | `MIT` *(photos keep individual licenses)* | Reuse 50 themes & audit rubric; manually verify any Wikimedia photo license |
| `cth9191/site-clone` | `MIT` | Runtime-probe teardown & pixel-diff QA only; never ship cloned third-party sites |
| `oil-oil/oil-motion` | `MIT` | Scroll/pointer frame-scrubbed animations fed by Blender/Flow frames |
| `cth9191/animate` | `MIT` | Single-file procedural `<canvas>`-to-MP4 style & storyboard ideas |
| `Nyxera0x/blueprint` | `MIT` + CC0 materials | Floorplan-to-3D architectural film pattern (Colab/RTX 3060) |
| `patch-gg/pixelfx` | `MIT` | 244 procedural pixel-art VFX/sprites for indie/gaming promos |
| `pmndrs/react-three-rapier` | `MIT` | WASM 3D physics for interactive hero sites |
| `kelano86/desktop-kit` | `MIT` | Port crisp fake-OS app window pattern into HyperFrames (skip Remotion runtime) |
| `Forward-Future/scarlet` | `MIT` | Benchmark transcript retake-cut UX against `templates/talking_head/` |
| `Panniantong/Agent-Reach` | `MIT` | Zero-API social research CLI (audit scripts first, respect rate limits) |
| `anomalyco/browse` | `MIT` | Logged-in browser tab MCP for own-account captures (never unattended sensitive accounts) |
| `paytonbilodeau/vibe-edit` | `MIT` | Early-stage prompt patterns for title/thumbnail planning |
| `m-bain/whisperX` | `BSD-2-Clause` | Forced phoneme alignment & diarization on Colab L4 / RTX 3060 (check pyannote license) |
| `storytold/artcraft` | `Apache-2.0` | Visual 2D/3D scene staging IDE on RTX 3060 for generative-video tiers |
| `ahujasid/mcp-for-blender` | `GPL-3.0` | Keep for **Blender 4.5 LTS** (`BLENDER_MCP_SAFE_MODE=1`, trusted checkpoints, never vendor GPL) |
| `projects.blender.org/lab/blender_mcp` | `GPL-3.0-or-later` | Future default once upgrading to **Blender 5.1+** |
| `Modal` (`modal.com`) | Proprietary SaaS | `$30/mo` burst GPU **only if** binding a USD-endorsed BD/Payoneer card with hard `$30` cap |

### C. `RESTRICTED` / `REFERENCE ONLY`
| Repo / Tool | License | Constraint |
| --- | --- | --- |
| `DavidHDev/react-bits` | `MIT + Commons Clause v1.0` | OK inside **bespoke paid client websites/apps**; **forbidden** to resell/redistribute components, ports, sounds, or template packs. |
| `lemomo-ai/lemo-opuscar` | Custom (`CC BY-NC 4.0` docs + `MIT` code) | Commercial client films permitted; **never** republish/resell `.md` prompts, Clawd trademarks, or 6 excluded TTS tracks. |
| `VoltAgent/awesome-design-md` | `MIT` | Study token architecture only; never clone third-party brand identities. |
| `apekshik/anymachine` | `MIT` | Phase 2 mechanical rigging reference for `$150+` 3D product work. |
| `Remocn/remocn` | `MIT` | Mine motion ideas for HyperFrames/GSAP; skip Remotion runtime. |
| `storytold/craft-anything`, `morluto/rea`, `pingdotgg/t3code`, `anomalyco/opencode`, `trycua/cua`, `ardia-browser/ardia` | `Apache-2.0` / `MIT` / `GPL-3.0` | Reference/backup tools only; existing Antigravity + Playwright stack covers daily production. |
| `INSANE0777/Awwwards-mcp` | `MIT` | Internal study only; scraped site screenshots stay third-party IP. |

### D. `SKIP` / `BLOCK`
| Repo / Tool | Reason |
| --- | --- |
| `mirage-hq/Tesseract` | **BLOCKED:** Proprietary revocable Mirage ToS with revenue gate & anti-compete clause. |
| `anthropics/skills/doc-coauthoring` | **BLOCKED:** Missing LICENSE file inside subdirectory. |
| `ComposioHQ/composio` | **SKIP:** Unneeded SaaS/OAuth layer for our lean local studio. |
| **Instagram Edits Desktop** | **SKIP:** Apple Silicon macOS only (no Windows or Linux). |

---

## 5. Concrete 30 / 60 / 90-Day Roadmap (Jan to Mar 2027)

### Days 1 to 30 (Jan 1 – Jan 31, 2027): Revenue First + Colab L4 Go-Live
- **Week 1 (Goal: Live pipeline + first 15 custom pitches):**
  - Pin `docs/assets/demo_variety_showreel.mp4` on `@IKARUSmotion` with the caption & reply link; log in `brand/my-winning-hooks.md`.
  - Test **`google-colab-cli` on Colab L4/T4** (`200 CCUs/mo`, disconnect after batch) mounting **5 TB Google Drive** and render 1 sample **Cinematic Hybrid Ad** (`Flow` `1080p` + `Nano Banana 3` cutouts + `Lyria 4 Plus` stems + `Qwen3-TTS` + `HyperFrames`).
  - Send 3 to 5 custom daily DMs/replies with free 8s previews (`outreach/dm_templates.md`).
- **Week 2 (Goal: First `$25+` sale cleared -> Feb `$19.99/mo` Pro plan secured):**
  - Wire the rendered Cinematic Hybrid Ad sample (`$60`) into `docs/catalogue.html` once verified by `video_qa.py`.
  - Activate free Fiverr gig (`outreach/fiverr_gig.md`, 14-day clearing window).
  - Run `Gemini Notebook` 1-page audit + slide deck for 5 warm business leads.
- **Weeks 3–4 (Goal: `$75-$150` total booked, 1st repeat/monthly client):**
  - Pitch `Monthly 4-Video Pack ($120/mo)` to first happy buyer.
  - Double down on whichever hook format logs highest reply rate in `brand/my-winning-hooks.md`.

### Days 31 to 60 (Feb 2027): High-Margin Phase 2 Proof & Delivery System
- Render 1 real proof demo for **Website + Video** (built using **3 Nano Banana 3 concepts** + `/jury` QA) and **Mini-ERP Dashboard** (benchmarked against `SaaSUI`).
- Build 1 reusable **Blender 4.5 OPTIX -> `blender-to-web` Three.js** hero banner on Colab L4 / RTX 3060 12GB (`$80-$350` tier); offload multi-hour renders to RTX 3060 12GB to save Pro CCUs.
- Optional: link Google AI Pro at `developers.google.com/program` to activate **`$10/mo` (`$120/yr`)** API credits (requires `$5` Prepay + USD-endorsed card) once client revenue funds it, keeping effective software cost `$0` out of pocket.

### Days 61 to 90 (Mar 2027): Recurring Retainers & Android App Expansion
- Ship 1 working **BD SMB Android Companion App** prototype in Gemini in Android Studio + Firebase (`order + stock + courier` demo) to pitch `35K-120K BDT` deals locally.
- Convert 2 to 4 video/web buyers onto **`Monthly Growth Retainer ($250-$600/mo)`** backed by 5 TB Drive vaults and monthly Gemini Notebook audits.
- Upgrade RTX 3060 12GB desktop to **Blender 5.1+** when ready to test official **Blender Lab MCP** alongside Colab L4 burst renders.
