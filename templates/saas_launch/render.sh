#!/usr/bin/env bash
# Render SaaS/dev-tool launch template: bash render.sh [config.json] [out.mp4]
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
CFG="${1:-$DIR/config.json}"
OUT="${2:-$DIR/../../out/launch.mp4}"
TMP_WAV="$(mktemp /tmp/saas_audio_XXXXXX.wav)"
trap 'rm -f "$TMP_WAV"' EXIT
mkdir -p "$(dirname "$OUT")"
python3 "$DIR/audio.py" "$CFG" "$TMP_WAV"
python3 "$DIR/render.py" "$CFG" "$TMP_WAV" "$OUT"
