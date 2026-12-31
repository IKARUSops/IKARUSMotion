# Design & Motion Reference Vault ($0 Stack)

> Permanent, commercial-safe inspiration library for `IKARUS Motion`. Replaces paid **Mobbin MCP** (Pro `$10-$15/mo`) so we stay strictly at `$0` upfront before hitting revenue goals.

## How We Use This Vault
Before coding any new landing page, client mockup, Mini-ERP dashboard, or video template, follow the `Research` phase of `craft-methodology`:
1. Pick 1 to 2 matching sources below to study real, shipped layout patterns instead of guessing generic AI scaffolds.
2. Pair those layout patterns with our Signal Vermilion design tokens (`#070709`, `#111114`, `#FFFFFF`, `#E61E32`, `#FF5B6B`, warm dotted paper `#F7F5F0` / `#141418` / `#C41628`).
3. Verify rendered pixels (`1280x900`, `390x844`, `320px` overflow) and run `python3 scripts/audit_ai_markers.py` + `python3 scripts/video_qa.py`.

---

## 1. Free Open-Source MCP Servers ($0, No Paid Plan)
| Server | License | URL | Best For |
| --- | --- | --- | --- |
| **shadcn/ui MCP** | MIT | https://ui.shadcn.com/docs/mcp | Accessible React/Tailwind UI blocks, tables, dialogs, forms, dashboards, and custom registries |
| **Magic UI MCP** | MIT | https://magicui.design/docs/mcp | Open-source animated landing-page components (marquees, bento grids, number tickers) |
| **Motion Docs MCP** | MIT | https://mcp.motion.dev | Official `motiondivision/motion` MCP (free, no account) searching live Motion docs and example metadata |
| **Inspo MCP (`Nutlope/inspo`)** | MIT | https://github.com/Nutlope/inspo | Free local Mobbin replacement indexing 2,320 pages across 832 production sites, 68 components, and `DESIGN.md` tokens (study only) |
| **Penpot** | MPL-2.0 | https://penpot.app/ | Open-source Figma alternative when a client asks for editable design source files |

*(Note: **Mobbin MCP** is paid-only on Pro/Team/Enterprise plans. Skip it under `$0`-upfront economics.)*

---

## 2. Free Open-Source Agent Skills ($0, Commercial-Safe)
Always clone and audit third-party skills in `/tmp/skill_audit/` (verify `LICENSE`, scripts, and zero telemetry) before installing.

| Repo | License | What It Adds |
| --- | --- | --- |
| [`nextlevelbuilder/ui-ux-pro-max-skill`](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | MIT | Local searchable design database (79 styles, 192 palettes, 74 font pairings, 119 UX guidelines, 17 GSAP presets, 25 chart types) |
| [`pbakaus/impeccable`](https://github.com/pbakaus/impeccable) | Apache-2.0 | Anti-AI-slop visual craft rules (`polish`, `bolder`, `critique`, `audit`) |
| [`Leonxlnx/taste-skill`](https://github.com/Leonxlnx/taste-skill) | MIT | Art-direction and anti-slop copywriting skills using visual references |
| [`Leonxlnx/cook`](https://github.com/Leonxlnx/cook) | MIT | Fresh-context autonomous build-critic-fix loop for visual work |
| [`juliobsz/skills`](https://github.com/juliobsz/skills) | MIT | `/awwwards` builder + `/jury` blind QA (desktop/mobile/reduced-motion, LCP/CLS, axe, hover/focus) |
| [`jakubkrehel/skills`](https://github.com/jakubkrehel/skills) | MIT | 17 UI-craft skills (`interface-review`, `viewport-audit`, typography, color, accessibility) |
| [`emilkowalski/skills`](https://github.com/emilkowalski/skills) | MIT | 17 design-engineering & motion skills (easing, choreography, CLS fixes) |
| [`anthropics/skills`](https://github.com/anthropics/skills/tree/main/skills) | Apache-2.0 *(18/19)* | `frontend-design`, `webapp-testing`, `canvas-design`, `skill-creator` *(skip unlicensed `doc-coauthoring`)* |
| [`mattpocock/skills`](https://github.com/mattpocock/skills) | MIT | `grill-me` client discovery & `improve-codebase-architecture` |
| [`cursor/plugins`](https://github.com/cursor/plugins) (`cursor-team-kit/skills/deslop`) | MIT *(subdir)* | Git-diff cleanup removing redundant AI comments, bad `try/catch`, and `any` casts |
| [`vercel-labs/agent-browser`](https://github.com/vercel-labs/agent-browser) | Apache-2.0 | Fast accessibility-tree headless browser CLI & skill |
| [`greensock/gsap-skills`](https://github.com/greensock/gsap-skills) | MIT | Official 8-module GSAP timeline, ScrollTrigger, and performance skills |
| [`AustinZ21/cinematic-skills`](https://github.com/AustinZ21/cinematic-skills) | MIT | `shot-director` (22 camera moves, 9 look-alike pairs) and `still-to-film` (use `Depth Anything V2 Small`, Apache-2.0) |
| [`cth9191/blender-to-web`](https://github.com/cth9191/blender-to-web) | MIT | Numeric-spec Blender models exported to look-matched Three.js web heroes |
| [`oil-oil/oil-motion`](https://github.com/oil-oil/oil-motion) | MIT | Scroll-, pointer-, drag-, and tilt-scrubbed frame sequences for flagship sites |
| [`JuneYaooo/rea-video`](https://github.com/JuneYaooo/rea-video) | Apache-2.0 | Shot-by-shot video reverse engineering to `VIDEO.md` briefs |
| [`agentnativeinc/v2`](https://github.com/agentnativeinc/v2) | MIT | Local Git-like video version control and timed browser diffs |
| [`ManimCommunity/manim`](https://github.com/ManimCommunity/manim) & [`librosa/librosa`](https://github.com/librosa/librosa) | MIT / ISC | Technical/math diagram explainers + audio beat/onset detection |

*(Included **Google AI Pro** tools (Flow `1,000/mo + 50/day`, Flow Music `Plus` `10,000/mo` Lyria 4 stems, Nano Banana 3 RGBA/SVG/depth, Colab L4/T4 `200` CCUs/mo, `5 TB` Drive, Gemini Notebook `300` sources, Android Studio) are routed inside [`STUDIO_OS_PLAN.md`](../STUDIO_OS_PLAN.md).)*

---

## 3. Websites & Landing Pages (Replaces Mobbin Web Sections)
| Site | Access | Use For |
| --- | --- | --- |
| [Saaspo](https://saaspo.com/) ([Dark Mode](https://saaspo.com/style/dark-mode)) | Free | Curated live SaaS landing pages including 107+ dark-mode references |
| [Lapa Ninja](https://www.lapa.ninja/) ([Black / Dark](https://www.lapa.ninja/color/black/)) | Free | 7,600+ full-page landing screenshots sorted by industry and color |
| [Navbar Gallery](https://www.navbar.gallery/) ([Dark](https://www.navbar.gallery/style/dark)) | Free | 600+ real desktop and open-mobile navbars |
| [Footer Design](https://www.footer.design/) | Free | Real website footers organized by layout and style |
| [Laws of UX](https://lawsofux.com/) | Free | Psychology rules (Hick's, Fitts's, Jakob's, Miller's Law) for clearer conversion UX |

---

## 4. SaaS, Dashboards & Mini-ERP UI (Replaces Mobbin Product Screens)
| Site | Access | Use For |
| --- | --- | --- |
| [SaaSUI](https://www.saasui.design/) | Free | 3,942+ real in-production SaaS screens (dashboards, tables, settings, onboarding, empty states) plus free 45-point UX checklist |
| [The Component Gallery](https://component.gallery/) | Free | 2,671+ live component examples across public design systems (tabs, modals, tables, filters, toasts, cards) |
| [Design Systems Repo](https://designsystemsrepo.com/design-systems) | Free | Direct index of public production design systems (Stripe, Linear, GitHub Primer, Shopify Polaris, Carbon) |
| [Pixlpin](https://pixlpin.com/) | Free tier | Browsable real app screens and user flows without a Mobbin Pro plan |

*(Skip `screenlane.com`, which now redirects to paid Page Flows.)*

---

## 5. Motion, Video & Film Directing Libraries
| Resource | License / Access | Use For |
| --- | --- | --- |
| [Eyecandy](https://eyecannndy.com/) | Free | Visual filmmaking encyclopedia (whip pans, match cuts, dolly zooms, split screens, typographic transitions, weekly breakdowns) |
| [Video Shotcraft Gallery](https://vincentwei1021.github.io/video-shotcraft/) | Apache-2.0 | 124 modular shot recipes and 150 motion previews to port into HyperFrames + GSAP |
| [GSAP Showcase](https://gsap.com/showcase/) | Free | High-craft scroll choreography, kinetic headlines, and interactive transitions |
| [Motion Examples](https://motion.dev/examples) | Free | Timing, spring physics, and micro-interaction patterns |
| [Codrops](https://tympanus.net/codrops/) | Free | WebGL shaders, editorial layout motion, and kinetic typography experiments |
| [Three.js Examples](https://threejs.org/examples/) | MIT | Interactive 3D hero banners, lighting, materials, and post-processing references |

**Local studio libraries (always check first):**
- `templates/hyperframes_launch/motion_recipes.json` (21 commercial-safe Signal Vermilion recipes)
- `STUDIO_TECH_PLAYBOOK.md` (full technical and licensing playbook)
- `voiceover/VOICE_CASTING_MEMO.md` (buyer-matched commercial-safe voice casting)

---

## 6. Free Commercial-Safe Assets (CC0 / MIT / Apache-2.0)
- **Icons:** [Lucide](https://lucide.dev/) (ISC), [Tabler](https://tabler.io/icons) (MIT), [Phosphor](https://phosphoricons.com/) (MIT)
- **Fonts:** [Google Fonts](https://fonts.google.com/), [Fontshare](https://www.fontshare.com/), [Uncut](https://uncut.wtf/)
- **3D & PBR Textures:** [Poly Haven](https://polyhaven.com/) (CC0), [ambientCG](https://ambientcg.com/) (CC0)
- **SFX:** `scripts/openverse_sfx.py` (CC0 Freesound via Openverse), `b-audio-library` (CC0 / CC-BY), `Barty-Bart/motion-graphics` (CC0 `.ogg`), `Leonxlnx/earshot` (MIT, install from GitHub, not PyPI)

---

## 7. Quick Ways to Feed References Anytime
- **Screenshots or links:** Paste 1 to 3 screenshots or live URLs of a competitor site, dashboard, or shop and ask: *"Study the layout hierarchy, keep our Signal Vermilion palette, and build our version."*
- **Reference videos:** Upload short clips to a temporary GitHub Release tag (deleted right after analysis) for beat-by-beat teardowns and audio/pacing audits.
- **Keep growing this vault:** Add any favorite sites, styles, or channels under **User Bookmarks** below.

## User Bookmarks
*(Add your favorite websites, dashboards, reels, or channels here.)*
