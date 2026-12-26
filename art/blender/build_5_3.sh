#!/bin/bash
# Rebuild standalone 5-3 (花間小館) from source without touching shared shop bundles.
#   ./build_5_3.sh          fine + lite versions, QA check, compressed GLBs & JSON in ../../assets/glb/shops
#   FAST=1 ./build_5_3.sh   lite version only for quick visual iteration
set -e
cd "$(dirname "$0")"
PY="${PY:-../../.venv/bin/python}"
[ -x "$PY" ] || PY="python3"
DST=../../assets/glb/shops
OUT=out/5-3
mkdir -p "$OUT" "$DST"
"$PY" shops_9.py "$OUT"
GP="npx -y gltfpack@1.3.0"
$GP -i "$OUT/5-3-lite.glb" -o "$DST/5-3-lite.glb" -cc -kn -ke -vp 16 -vn 10 >/dev/null
[ -n "$FAST" ] || $GP -i "$OUT/5-3.glb" -o "$DST/5-3.glb" -cc -kn -ke -vp 16 -vn 10 >/dev/null
cp "$OUT/5-3.json" "$DST/5-3.json"
ls -lh "$DST/5-3"*.glb "$DST/5-3.json"
gzip -c "$DST/5-3-lite.glb" | wc -c | awk '{printf "5-3-lite.glb gzip: %.1f KB (%d bytes)\n", $1/1024, $1}'
[ -n "$FAST" ] || "$PY" -c "import sys; sys.path.insert(0,'.'); import shops_9; sys.exit(1 if shops_9.run_qa('$OUT', False) else 0)"
