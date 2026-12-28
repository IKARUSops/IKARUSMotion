# Whiteboard & Stickman Explainer Template

Commercial-safe Mode B Code Engine explainer built on **HyperFrames** (`Apache 2.0`) and **GSAP 3.15** (`100% free commercial`). Ideal for Bangladesh SMBs (clinics, coaching centers, shops, logistics) and faceless YouTube/Reels explainers paired with our commercial-safe **Bangla or English** voiceovers (`voiceover/studio_vo.py` or phone + Adobe Podcast Enhance).

*(Note: Inspired by `doorlessai/stickman-video-director` MIT. We intentionally avoid `i-amraj/free_stick_man_video_skill` because it ships no license file.)*

## Run
```bash
chmod +x templates/stickman_explainer/render.sh
bash templates/stickman_explainer/render.sh templates/stickman_explainer/config.json out/stickman_explainer.mp4
```

## Add Bangla or English Voiceover
Record `script_explainer_18s.json` (`bangla_human_script` for commercial Bangla, or run `voiceover/studio_vo.py --script templates/stickman_explainer/script_explainer_18s.json --model kokoro --voice af_heart`), then remux:

```bash
python3 voiceover/apply_vo.py \
  --single-vo voiceover/recordings/explainer_enhanced.wav \
  --audio-script templates/stickman_explainer/audio.py \
  --base-config templates/stickman_explainer/config.json \
  --video docs/assets/demo_stickman_explainer.mp4 \
  --out out/stickman_explainer_vo.mp4
```
