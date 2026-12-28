#!/usr/bin/env bash
# Render HyperFrames + GSAP kinetic launch video: bash render.sh [config.json] [out.mp4]
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
CFG="${1:-$DIR/config.json}"
OUT="${2:-$DIR/../../out/hyperframes_launch.mp4}"
mkdir -p "$DIR/assets" "$(dirname "$OUT")"

python3 "$DIR/audio.py" "$CFG" "$DIR/assets/soundtrack.wav"
(
  cd "$DIR"
  npx --yes hyperframes@0.10.80 check --json
  npx --yes hyperframes@0.10.80 render -o "$OUT" --quiet
)
echo "video: $OUT"
