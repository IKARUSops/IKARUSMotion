#!/usr/bin/env bash
# Render 3D hero reveal on RTX 3060 12GB (Blender 4.5+ Cycles OptiX): bash render.sh [product.json] [out.mp4]
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
CFG="${1:-$DIR/product.json}"
OUT="${2:-$DIR/../../out/hero_3d.mp4}"
FPS="$(python3 -c 'import json,sys; print(int(json.load(open(sys.argv[1])).get("fps",30)))' "$CFG")"
rm -rf "$DIR/build" && mkdir -p "$DIR/build" "$(dirname "$OUT")"

python3 "$DIR/audio.py" "$CFG" "$DIR/build/audio.wav"
blender -b --python-exit-code 1 -P "$DIR/scene.py" -a -- "$CFG"

# Auto-pick NVENC on NVIDIA GPUs, fallback to libx264
if ffmpeg -hide_banner -encoders 2>/dev/null | grep -q "h264_nvenc"; then
  VCODEC=(-c:v h264_nvenc -preset p5 -cq 19)
else
  VCODEC=(-c:v libx264 -preset fast -crf 19)
fi

ffmpeg -v error -y -framerate "$FPS" -i "$DIR/build/f%04d.png" -i "$DIR/build/audio.wav" \
  "${VCODEC[@]}" -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$OUT"
rm -rf "$DIR/build"
echo "video: $OUT"
