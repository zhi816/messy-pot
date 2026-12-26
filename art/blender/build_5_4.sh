#!/bin/bash
# Rebuild standalone 5-4 (燈籠夜席) from source without touching shared shop bundles.
#   ./build_5_4.sh          fine + lite versions, QA check, compressed GLBs & JSON in ../../assets/glb/shops
#   FAST=1 ./build_5_4.sh   lite version only for quick visual iteration
set -e
cd "$(dirname "$0")"
PY="${PY:-../../.venv/bin/python}"
[ -x "$PY" ] || PY="python3"
DST=../../assets/glb/shops
OUT=out/5-4
mkdir -p "$OUT" "$DST"
"$PY" shops_10.py "$OUT"
GP="npx -y gltfpack@1.3.0"
$GP -i "$OUT/5-4-lite.glb" -o "$DST/5-4-lite.glb" -cc -kn -ke -vp 16 -vn 10 >/dev/null
[ -n "$FAST" ] || $GP -i "$OUT/5-4.glb" -o "$DST/5-4.glb" -cc -kn -ke -vp 16 -vn 10 >/dev/null
cp "$OUT/5-4.json" "$DST/5-4.json"
ls -lh "$DST/5-4"*.glb "$DST/5-4.json"
gzip -c "$DST/5-4-lite.glb" | wc -c | awk '{printf "5-4-lite.glb gzip: %.1f KB (%d bytes)\n", $1/1024, $1}'
[ -n "$FAST" ] || "$PY" -c "import sys; sys.path.insert(0,'.'); import shops_10; sys.exit(1 if shops_10.run_qa('$OUT', False) else 0)"
