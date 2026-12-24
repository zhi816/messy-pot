#!/bin/bash
# Rebuild the shops from source.  Needs: Python 3.11+ with `pip install bpy==5.3.1` (headless Blender), Node 18+.
#   ./build_shops.sh          fine + light versions, checks, compressed files in ../../assets/glb/shops
#   FAST=1 ./build_shops.sh   the light version only, without the checks (for a quick look)
set -e
cd "$(dirname "$0")"
DST=../../assets/glb/shops
mkdir -p out $DST
python3 shops.py out/shops.glb > out/shops.log 2>&1 || { tail -20 out/shops.log; exit 1; }
grep -E "fine|light|SHOPS" out/shops.log
[ -f out/fillers.glb -a out/fillers.glb -nt shop_fillers.py ] || python3 shop_fillers.py out/fillers.glb > out/fillers.log 2>&1
GP="npx -y gltfpack@1.3.0"
[ -n "$FAST" ] || { python3 qa_shops.py out > out/qa.log 2>&1 & $GP -i out/shops.glb -o $DST/shops.glb -cc -kn -ke -vp 16 -vn 10 >/dev/null; wait; cat out/qa.log; }
$GP -i out/shops-lite.glb -o $DST/shops-lite.glb -cc -kn -ke -vp 16 -vn 10 >/dev/null
$GP -i out/fillers.glb -o $DST/fillers.glb -cc -kn -ke -vn 10 >/dev/null
cp out/shops.json $DST/shops.json
ls -l $DST | awk 'NR > 1 {print $5, $9}'
