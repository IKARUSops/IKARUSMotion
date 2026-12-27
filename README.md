# ContentCreation — Zero-Budget Code2Video Studio

A lean, deterministic, code-first video production & client-acquisition system built to generate **\$20+ USD before February 1, 2027** with **\$0 upfront spend** from Bangladesh.

## How Bloodshot & Nanolize Fit Together

| Repo | Role in This Studio |
|---|---|
| [`NVlabs/nanolize`](https://github.com/NVlabs/nanolize) | Standalone `nano-code2video` + `nano-coding` workflow principles: flat 2–4 file deliverables, exact A/V stream parity, vectorized procedural audio, single contact-sheet QA, and lower token usage (protecting a \$20/mo AI plan). We do **not** use the multi-GPU Slurm harness. |
| [`anomalyco/bloodshot`](https://github.com/anomalyco/bloodshot) | Standalone CLI (`qa`, `project`, `sheet`, `track`) for automated QA/post-production where supported, plus market positioning riding the Dec 2026 code-first film studio wave. Heavy macOS-only MetalRT features stay off our critical path. |

## Hardware Split

- **RTX 3060 12GB (Primary 3D & Mastering Node):** Blender 4.5 LTS Cycles OptiX hero renders (`templates/blender_hero/`), NVENC encoding, and optional local TTS/Whisper.
- **RTX 3050 4GB (Preview & Parallel Worker):** Fast 2D preview generation and parallel chunk rendering.
- **Cloud Linux VM (Code & Automation Hub):** Template authoring, JSON-parameterized prospect preview rendering, portfolio site maintenance, and QA.

## Quick Start

### 1. Render the SaaS / Dev-Tool Launch Video (16:9 or 9:16)

```bash
bash templates/saas_launch/render.sh templates/saas_launch/config.json docs/assets/demo_launch_16x9.mp4
bash templates/saas_launch/render.sh templates/saas_launch/config_vertical.json out/demo_launch_9x16.mp4
```

### 2. Generate a Personalized 8-Second Prospect Preview (Watermarked)

```bash
bash outreach/make_preview.sh outreach/examples/sample_prospect.json out/prospect_preview.mp4
```

### 3. Render the 3D Product Hero Reveal (RTX 3060 12GB + Blender 4.5 LTS)

```bash
bash templates/blender_hero/render.sh templates/blender_hero/product.json out/hero_3d.mp4
```

## Key Docs

- [`SURVIVAL_PLAN.md`](SURVIVAL_PLAN.md) — \$0-budget roadmap, Bangladesh payout rails, and week-by-week plan to Feb 1, 2027.
- [`docs/index.html`](docs/index.html) — Free GitHub Pages portfolio landing page with embedded live demo.
- [`outreach/PROSPECTING_PLAYBOOK.md`](outreach/PROSPECTING_PLAYBOOK.md) — Daily \$0 acquisition routine (direct outreach, Fiverr, local BD clients).
- [`outreach/fiverr_gig.md`](outreach/fiverr_gig.md) & [`outreach/dm_templates.md`](outreach/dm_templates.md) — Copy-paste sales assets.
