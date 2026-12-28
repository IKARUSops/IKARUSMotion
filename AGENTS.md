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

## Don'ts (AI Markers & Traps)
- No synthetic sine-wave chime/pop ("tao tao") or mechanical click/typing SFX in launch videos; stick to clean musical grooves, filtered swooshes, and low sub hits.
- No eyebrow biscuit pills or pulsing dots above headings (`U1`, `U10`).
- No decorative `01 / 02 / 03` equal-card grids or floating `BEST START` badges (`U2`, `U23`).
- No arrows (`->` / `→`) on buttons or links (`U21`).
- No em dashes (`—`) in `docs/index.html`, video configs, X guides, or outreach copy.
- No AI buzzwords (`deterministic`, `seamless`, `elevate`, `delve`, `tapestry`, `unleash`, `cutting-edge`, `game-changer`, `revolutionize`, `next-gen`, `powered by`, `bloat`).
- No purple/indigo hex defaults, gradient headline text, `backdrop-filter`, decorative UI emojis, `font-weight: 800/900`, or leaked hex codes/build notes in `<footer>`.
- No nested bordered boxes inside bordered cards (`U28`).
- No assuming Stripe, PayPal, Upwork Connects, or paid Slurm/cloud GPU farms.

## Hardware & Environment Notes
- **RTX 3060 12GB:** Blender 4.5 LTS Cycles OptiX 3D hero renders (`templates/blender_hero/`) + NVENC.
- **RTX 3050 4GB:** Fast 2D preview/parallel worker.
- **Ubuntu 24.04 cloud VM:** `bloodshot v0.1.1` Linux binary needs FFmpeg 8 shared libs (`libavcodec.so.62`, etc.) + `libexif.so.12` (not in Ubuntu 24.04 apt `6.1.1`); primary 2D stack uses Chrome + Playwright + JPEG pipe + FFmpeg + NumPy/SciPy.
- **Reference videos in remote mode:** Upload via temporary GitHub Releases (`gh release download`) since remote chat rejects `.mp4`/`.mp3` uploads and YouTube blocks sandbox playback with bot checks.
