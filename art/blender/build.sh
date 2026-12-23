#!/bin/bash
# Rebuild every 3D asset from source.  Needs: Python 3.11+ with `pip install bpy==5.3.1` (headless Blender), Node 18+.
#   ./build.sh            characters + kitchen kit + ingredients
#   ./build.sh char|chefs|kit|items      (char = first generation, chefs = second generation)
# Raw exports go to ./out, compressed game files (meshopt + quantization, gltfpack 1.3.0) to ../../assets/glb.
set -e
cd "$(dirname "$0")"
DST=../../assets/glb
mkdir -p out $DST/characters $DST/kitchen $DST/ingredients
W=${1:-all}
[ "$W" = all -o "$W" = char ] && python3 char.py > out/char.log 2>&1 && grep -E "PARTS" out/char.log
[ "$W" = all -o "$W" = chefs ] && python3 chefs.py > out/chefs.log 2>&1 && grep -E "PARTS" out/chefs.log && python3 qa.py out/chefs.glb
[ "$W" = all -o "$W" = kit ] && python3 kit.py > out/kit.log 2>&1 && grep -E "kitchen tris" out/kit.log && python3 qa_kit.py out/kit.glb | grep -v INFO
[ "$W" = all -o "$W" = items ] && python3 items.py > out/items.log 2>&1 && grep -E "ITEMS" out/items.log
GP="npx -y gltfpack@1.3.0"
[ -f out/chef.glb ] && $GP -i out/chef.glb -o $DST/characters/chef.glb -cc -kn -ke -vn 10 >/dev/null
[ -f out/chefs.glb ] && $GP -i out/chefs.glb -o $DST/characters/chefs.glb -cc -kn -ke -vn 10 >/dev/null && cp out/chefs.json $DST/characters/chefs.json
[ -f out/kit.glb ] && $GP -i out/kit.glb -o $DST/kitchen/kitchen-kit.glb -cc -kn -ke >/dev/null
[ -f out/kitchen.glb ] && $GP -i out/kitchen.glb -o $DST/kitchen/kitchen-sample.glb -cc -kn -ke >/dev/null
[ -f out/items.glb ] && $GP -i out/items.glb -o $DST/ingredients/items.glb -cc -kn -ke >/dev/null
echo "export default $(cat out/kitchen.json);" > ../preview/layout.js
python3 manifest.py
ls -l $DST/*/*.glb | awk '{print $5, $9}'
