# HyperFrames + GSAP Kinetic Launch Template

Built on **HyperFrames** (`Apache 2.0`) and **GSAP 3.15** (`100% free commercial`, all plugins unlocked). Pure HTML-to-MP4 with seekable timelines, real captured screenshots, an animated SVG ROI comparison chart, and optional voiceover sidechain ducking via `voiceover/mixer.py`.

## Run
```bash
chmod +x templates/hyperframes_launch/render.sh
bash templates/hyperframes_launch/render.sh templates/hyperframes_launch/config.json out/hyperframes_launch.mp4
```

## Swap in a Voiceover
```bash
python3 voiceover/apply_vo.py \
  --single-vo voiceover/recordings/client_vo.wav \
  --audio-script templates/hyperframes_launch/audio.py \
  --base-config templates/hyperframes_launch/config.json \
  --video docs/assets/demo_hyperframes_launch.mp4 \
  --out out/hyperframes_launch_vo.mp4
```

## Scenes (`compositions/`)
- `hook.html` (`0-3.5s`): Staggered kinetic headline reveal + Signal Vermilion bar + 3-stat strip.
- `screens.html` (`3.5-9.0s`): Real UI screenshots (`object-fit: contain`) with alternating focus motion.
- `metrics.html` (`9.0-14.5s`): Animated SVG ROI comparison chart + GSAP numeric savings readout.
- `cta.html` (`14.5-18.0s`): Brand mark, URL, and founding offer.
