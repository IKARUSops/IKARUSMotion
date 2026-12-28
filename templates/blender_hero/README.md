# Blender 3D Hero Template (RTX 3060 12GB / OptiX)

Renders a 12-second studio 3D product reveal with AgX grading, 3-point softboxes, OIDN denoising, 3D extruded brand typography, and synced procedural audio.

## Requirements
- Blender **4.5 LTS** (or 4.x+) with Cycles OptiX enabled (auto-falls back to CUDA → CPU)
- `ffmpeg` + Python `numpy`, `scipy`

## Run (Linux / WSL2)
```bash
bash templates/blender_hero/render.sh templates/blender_hero/product.json out/hero_3d.mp4
```

## Run (Windows PowerShell)
```powershell
New-Item -ItemType Directory -Force out, templates/blender_hero/build | Out-Null
python templates/blender_hero/audio.py templates/blender_hero/product.json templates/blender_hero/build/audio.wav
blender -b --python-exit-code 1 -P templates/blender_hero/scene.py -a -- templates/blender_hero/product.json
ffmpeg -y -framerate 30 -i templates/blender_hero/build/f%04d.png -i templates/blender_hero/build/audio.wav -c:v h264_nvenc -preset p5 -cq 19 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 192k -movflags +faststart out/hero_3d.mp4
```

Set `"model_path": "/path/to/client_product.glb"` in `product.json` to swap in a client's real product mesh. Add `"voiceover": "path/to/vo.wav"` (or a cue list matching `voiceover/script_demo_24s.json`) to layer voiceover with automatic sidechain music ducking.
