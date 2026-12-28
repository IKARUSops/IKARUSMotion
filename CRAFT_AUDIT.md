# Craft Audit: Competitor Benchmark, AI-Marker Removal & System Loop

## 1. Core Operating Principle ("6 Hours Sharpening, 1 Hour Cutting")

Every deliverable in this repository follows one repeatable engineering loop:

1. **Research:** Inspect primary references, competitor pricing/craft, and documentation before writing a line of code.
2. **Hypothesis:** State clearly why a visual, pacing, or messaging change should convert better than the baseline.
3. **Build:** Implement the smallest clean, parameterized solution (zero dead code, zero filler).
4. **Criticize:** Inspect the live rendered pixels (desktop, mobile `320px`, full `.mp4` playback + audio) and run `scripts/audit_ai_markers.py`. List every flaw honestly.
5. **Iterate:** Fix root causes and re-verify until the artifact clears our quality floor.

---

## 2. Competitor Benchmark vs. Our Studio (2026 Market)

| Dimension | Mid-Market Launch Studios | Top Indie Freelancers | Our Previous Build (v1/v2) | Our Target Standard (v3) |
|---|---|---|---|---|
| **Price (15 to 45s)** | `$1,200` to `$4,000` (Airform / Flowjam 2026) | `$250` to `$1,500` | `$25` to `$60` | `$25` to `$60` (founding rate) |
| **Turnaround** | 2 to 6 weeks | 5 to 10 days | 48 to 72 hours | 48 to 72 hours |
| **Visual Proof in Video** | Real product UI captures, photography, or 3D renders | Screen recordings + kinetic polish | Empty CSS wireframe mockups | **Real Playwright screenshots of our live site + photorealistic studio renders** |
| **Website Credibility** | Distinct voice, interactive controls, zero generic SaaS chrome | Strong reel + plain pricing | Biscuit pills, pulsing dots, generic card grids, raw hex leaked in footer | DFLIX-grade matte dark cinema layout, real before/after drag slider, live format filter, architectural pricing table |
| **Risk Reversal** | Discovery call + 50% deposit | Portfolio only | Free 8s preview | Free 8s preview built with the buyer's real product |

### What Was Lacking (Honest Self-Critique)
1. **Fake UI instead of real screens:** The previous Act 3 video animated abstract placeholder boxes rather than real captured screenshots of a live website/app. Viewers immediately trust real UI.
2. **Flat textureless surfaces:** Dark CSS rectangles with radial gradients look empty compared to DFLIX 0.5's real film stills and genre poster density. Adding bespoke commercial studio photography (`studio_hardware.jpg`, `studio_desk.jpg`) gives instant visual depth.
3. **Too many AI tells:** The previous site and X assets carried recognizable LLM defaults (eyebrow biscuit pills with pulsing green/red dots, arrows on every CTA button, `01 / 02 / 03` equal cards, em dashes everywhere, buzzwords like `deterministic`, and a footer leaking `#FF2338`).

### Our Competitive Wedge
Buyers paying low founding rates still expect **premium, high-craft output**. By combining DFLIX-level pacing, real captured product UI, bespoke studio imagery/Blender Cycles OptiX 3D, and zero-slop copy at `$25` to `$60` delivered in 48 hours (with a free 8s preview first), we undercut agencies by 20x while keeping polish far above template mills.

---

## 3. AI-Marker Audit & Removal Plan

Grounded in `unslop-ui` (`U1` to `U37`), `stop-ai-slop` (12 UI fixes), `Slopstrap` CSS tells, and 2026 LLM copywriting forensics.

| Rule / Tell | Found in Previous Build | Concrete Fix Applied in v3 |
|---|---|---|
| **U1 / U10 Eyebrow pills & pulsing status dots** | `● 48-HOUR DELIVERY · FOUNDING SLOTS OPEN` on website & `● CODE-FIRST LAUNCH STUDIO` on X banner | Removed completely. Replaced with clean display typography and clear facts directly under the `<h1>`. |
| **U2 Decorative `01 / 02 / 03` equal cards** | Three identical gray cards (`01 · BRIEF`, `02 · FREE TEASER`, `03 · DELIVER`) | Removed. Replaced with working interactive UI (`Enhance` drag slider + searchable `Pick your format` catalog). |
| **U5 Leaked build notes / hex codes** | Footer printed `White & Signal Vermilion (#FF2338)` and `Deterministic Code2Video Pipeline` | Replaced with plain client-facing line: `IKARUS Motion · Dhaka, Bangladesh · Worldwide 48h delivery`. |
| **U17 Purple/violet/gradient text & blurs** | Earlier v1 used `#A78BFA` violet and `background-clip: text` gradients | Unified on obsidian `#070709`, pure white `#FFFFFF`, neutral grays, and Signal Vermilion `#E61E32` reserved for meaningful states only. Zero `backdrop-filter`. |
| **U19 Extreme font weights (`800`/`900`)** | Used `font-weight: 800` across headings & prices | Capped at `700` with Plus Jakarta Sans + JetBrains Mono and tight negative tracking. |
| **U21 Arrows on buttons (`→`)** | `Request Free 8s Preview →`, `Open Request on GitHub →` | Removed arrows. Every CTA names the concrete action (`Get a free 8s preview`, `Email ...`, `Open GitHub brief`). |
| **U23 / U28 Nested borders & redundant badges** | Floating `BEST START` pill, nested bordered boxes inside cards | Single border level (`1px solid rgba(255,255,255,0.09)`), architectural hairline pricing table with `tabular-nums`. |
| **Copy: Em dashes (`—`)** | Appeared repeatedly across `docs/index.html`, `X_PROFILE_SETUP.md`, and `dm_templates.md` | Stripped to **0** em dashes across all public/outreach text, verified by `scripts/audit_ai_markers.py`. |
| **Copy: AI buzzwords** | `deterministic`, `powered by`, `bloat`, `seamless` style phrasing | Replaced with plain, direct builder language. |
| **Accessibility floor** | Missing `:focus-visible` and `prefers-reduced-motion` | Added high-contrast `:focus-visible` outlines, `@media (prefers-reduced-motion: reduce)`, and verified zero horizontal overflow at `320px`. |

---

## 4. Automated Enforcement

Run before every commit or push:

```bash
python3 scripts/audit_ai_markers.py
```

Exits non-zero if any banned AI marker, em dash, buzzword, forbidden hex, extreme weight, or accessibility gap creeps back into `docs/index.html`, `templates/saas_launch/config.json`, `brand/X_PROFILE_SETUP.md`, or `outreach/dm_templates.md`.

---

## 5. v4 Market-Driven Upgrade (Hero Redesign, Value Ladder & Non-Tech SMB Flow)

Based on `MARKET_ANALYSIS.md` (December 2026 benchmarks across NextCore BD, Trust Soft BD, GeeksSort, BengalTech, and Designbase/Unbounce 57M-conversion data):

| Flaw Found in v3 | Why It Hurt Conversions | v4 Fix Applied |
|---|---|---|
| **Hero `<h1>` repeated brand logo** | `IKARUS MOTION` appeared in both the sticky header and `<h1>`, saying nothing about what buyers get | Asymmetric split hero: outcome-driven `<h1>` (`Websites, launch videos, and simple systems built in days.`) + trust strip on left, framed live reel on right, all above the fold on `1280x720`. |
| **Developer jargon repelled non-tech SMBs** | Terms like `BT.709`, `CLI`, `OptiX`, and `GitHub brief` cut readability for shop/clinic/agency owners | Rewrote copy in plain everyday language (5th to 7th grade reading level converts at **12.9%** vs **2.1%** for jargon). |
| **Single-service silo** | Video-only pricing left higher-value website and digital-ops buyers with no path forward | Structured as a 3-stage **Value Ladder** (`Attract -> Convert -> Operate`) with audience self-selection, a 3-row manual-to-digital table, and `USD ($)` / `BDT (৳)` currency toggle. |
| **Unanswered ERP objections** | Non-tech owners fear recurring per-seat SaaS fees and hard-to-use software | Added interactive **manual-work savings estimator**, explicit `$0 / user` ownership highlight, 3-step plain timeline, 5 native `<details>` FAQs, and 1-click package pre-selector in `#order`. |

