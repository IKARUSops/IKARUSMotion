#!/usr/bin/env bash
# Generate a personalized 8s watermarked preview for any prospect:
#   bash outreach/make_preview.sh outreach/examples/sample_prospect.json out/prospect_preview.mp4
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IN_JSON="${1:?Usage: make_preview.sh <prospect.json> [out.mp4]}"
OUT_MP4="${2:-$ROOT/out/prospect_preview.mp4}"
TMP_CFG="$(mktemp /tmp/prospect_cfg_XXXXXX.json)"
trap 'rm -f "$TMP_CFG"' EXIT

python3 - "$IN_JSON" "$TMP_CFG" <<'PY'
import json, sys
cfg = json.loads(open(sys.argv[1]).read())
cfg.setdefault("duration", 8)
cfg.setdefault("fps", 30)
cfg.setdefault("aspect", "16:9")
if not cfg.get("watermark"):
    cfg["watermark"] = "PREVIEW · UNWATERMARKED FULL CUT $25"
with open(sys.argv[2], "w") as f:
    json.dump(cfg, f, indent=2)
PY

bash "$ROOT/templates/saas_launch/render.sh" "$TMP_CFG" "$OUT_MP4"
echo "preview ready: $OUT_MP4"
