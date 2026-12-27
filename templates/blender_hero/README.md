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
python templates/blender_hero/audio.py templates/blender_hero/product.json build/audio.wav
blender -b --python-exit-code 1 -P templates/blender_hero/scene.py -a -- templates/blender_hero/product.json
ffmpeg -y -framerate 30 -i templates/blender_hero/build/f%04d.png -i build/audio.wav -c:v h264_nvenc -cq 19 -pix_fmt yuv420p -c:a aac -b:a 192k out/hero_3d.mp4
```

Set `"model_path": "/path/to/client_product.glb"` in `product.json` to swap in a client's real product mesh.
