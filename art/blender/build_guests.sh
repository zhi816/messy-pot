#!/bin/bash
# Rebuild the guest samples from source (fine + light), check them, and write the compressed game files.
# Needs the same tools as build.sh: Python 3.11+ with `pip install bpy`, Node 18+.  ./build_guests.sh   (about half a minute)
set -e -o pipefail
cd "$(dirname "$0")"
DST=../../assets/glb/guests
mkdir -p out "$DST"
python3 guests.py out/guests.glb > out/guests.log 2>&1 || { tail -20 out/guests.log; exit 1; }
grep GUESTS out/guests.log
[ -f out/dining.glb ] || python3 dining.py out/dining.glb > out/dining.log 2>&1      # the chairs, for the sitting check
python3 qa_guests.py out/guests.glb out/dining.glb > out/qa_guests.log 2>&1 & A=$!
python3 qa_guests.py out/guests-lite.glb out/dining.glb > out/qa_guests-lite.log 2>&1 & B=$!
OK=0; wait $A || OK=1; wait $B || OK=1
grep -hE "FAIL|QA|Error" out/qa_guests.log out/qa_guests-lite.log || true
[ $OK = 0 ] || exit 1
for f in guests guests-lite; do npx -y gltfpack@1.3.0 -i out/$f.glb -o "$DST/$f.glb" -cc -kn -ke -vn 10 > /dev/null; done
cp out/guests.json "$DST/guests.json"
ls -l "$DST" | awk 'NR > 1 {print $5, $9}'
