#!/bin/bash
# Rebuild the levels with two screens, one file per level.  Same needs as build_shops.sh.
#   ./build_late.sh               all of them: fine + light versions, checks, compressed files in ../../assets/glb/shops
#   SHOPS=4-5 ./build_late.sh     only these (comma between)
#   TABLES=1 ./build_late.sh      the big tables and the stand-in food for the pictures as well
#   FAST=1 ./build_late.sh        the light version only, without the checks (for a quick look)
set -e
cd "$(dirname "$0")"
DST=../../assets/glb/shops; OUT=out/late
mkdir -p $OUT $DST
python3 shop_zones.py $OUT > out/late.log 2>&1 || { tail -30 out/late.log; exit 1; }
grep -E "fine|light|LEVELS" out/late.log
GP="npx -y gltfpack@1.3.0"
if [ -n "$TABLES" ]; then
  python3 shop_tables.py out/tables.glb > out/tables.log 2>&1; cp out/tables.json $DST/
  for f in tables tables-lite; do $GP -i out/$f.glb -o $DST/$f.glb -cc -kn -ke -vp 16 -vn 10 >/dev/null; done
  python3 shop_fillers_2.py out/fillers-2.glb > out/fillers-2.log 2>&1; $GP -i out/fillers-2.glb -o $DST/fillers-2.glb -cc -kn -ke -vn 10 >/dev/null
fi
for id in $(tr , ' ' <<< "${SHOPS:-$(python3 -c 'import shops_late; print(",".join(shops_late.LEVELS))' | tail -1)}"); do
  $GP -i $OUT/$id-lite.glb -o $DST/$id-lite.glb -cc -kn -ke -vp 16 -vn 10 >/dev/null
  [ -n "$FAST" ] || $GP -i $OUT/$id.glb -o $DST/$id.glb -cc -kn -ke -vp 16 -vn 10 >/dev/null
  cp $OUT/$id.json $DST/$id.json
  ls -l $DST/$id*.glb | awk '{print $5, $9}'
done
[ -n "$FAST" ] || python3 qa_zones.py $OUT ${SHOPS:-}
