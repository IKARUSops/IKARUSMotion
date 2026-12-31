# Client Workspaces (`IKARUS Motion`)

Each paid client or free-preview lead gets a lightweight folder copied from `_template/`:

```text
clients/
  _template/
    brief.md      # Intake answers, Drive link, assets, requested scope + proactive upgrades
    design.md     # Token lock, 3 Pictures-First concepts, benchmarks, QA checklist
  <client-slug>/
    brief.md
    design.md
    VIDEO.md      # Optional shot-by-shot breakdown (from rea-video or shot-director)
```

## Storage Rule (Keep Git Light)
Never commit large raw footage, WAV masters, `.blend` files, or multi-GB `.mp4` deliverables into git. Store heavy files inside the **20 TB Google Drive** vault:

```text
Google Drive / IKARUS_Clients / <client-slug> /
  01_Raw/           # Client footage, logos, photos, PDFs, voice notes
  02_Working/       # Colab L4 renders, Blender checkpoints, stems, draft previews
  03_Deliverables/  # Final 16:9 + 9:16 MP4s, ProRes 4444 alpha, FCP7 XML, SRT, posters
```

Paste the Drive folder URL directly into `clients/<slug>/brief.md`.

## 5-Stage Loop
1. **Intake & `grill-me` Spec Lock** -> `brief.md`
2. **Pictures-First Concepting (3 Nano Banana 3 options + benchmark)** -> `design.md`
3. **Parallel Build** (Flow + Lyria 4 + Colab L4 + HyperFrames/GSAP/Android/Web)
4. **Blind Fresh-Context Critic** (`/jury` + `video_qa.py` + `audit_ai_markers.py` + `deslop`)
5. **Delivery & Memory Loop** (Drive `03_Deliverables/` + 1 to 2 proactive upgrades + log wins in `brand/my-winning-hooks.md` and `brand/style_recipes.json`)
