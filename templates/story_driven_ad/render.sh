#!/usr/bin/env bash
# Render 16:9 16s Story-Driven Ad demo with full preflight + QA gates
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
OUT_ARG="${1:-$DIR/../../docs/assets/demo_story_ad.mp4}"
ROOT="$DIR/../.."
mkdir -p "$DIR/assets" "$(dirname "$OUT_ARG")"
OUT="$(cd "$(dirname "$OUT_ARG")" && pwd)/$(basename "$OUT_ARG")"

python3 "$DIR/audio.py" "$DIR/assets/soundtrack.wav"
python3 "$ROOT/scripts/video_qa.py" --hyperframes-dir "$DIR"
(
  cd "$DIR"
  npx --yes hyperframes@0.10.84 check --json
  npx --yes hyperframes@0.10.84 render -o "$OUT" --quiet
)
python3 "$ROOT/scripts/video_qa.py" "$OUT" --bpm 120 --cuts 4.0,8.0,12.0
echo "video: $OUT"
