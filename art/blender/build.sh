#!/bin/bash
# Rebuild every 3D asset from source.  Needs: Python 3.11+ with `pip install bpy==5.3.1` (headless Blender), Node 18+.
#   ./build.sh            characters + kitchen kit + ingredients + guest tables
#   ./build.sh char|chefs|dolls|kit|items|foods|dining   (char, chefs = first two generations; dolls, foods, dining = v4 look, samples for now, each also as a light version)
# Raw exports go to ./out, compressed game files (meshopt + quantization, gltfpack 1.3.0) to ../../assets/glb.
set -e
cd "$(dirname "$0")"
DST=../../assets/glb
mkdir -p out $DST/characters $DST/kitchen $DST/ingredients $DST/dining
W=${1:-all}
[ "$W" = all -o "$W" = char ] && python3 char.py > out/char.log 2>&1 && grep -E "PARTS" out/char.log
[ "$W" = all -o "$W" = chefs ] && python3 chefs.py > out/chefs.log 2>&1 && grep -E "PARTS" out/chefs.log && python3 qa.py out/chefs.glb
[ "$W" = all -o "$W" = dolls ] && python3 dolls.py > out/dolls.log 2>&1 && grep -E "PARTS" out/dolls.log && python3 qa.py out/dolls.glb
[ "$W" = all -o "$W" = kit ] && python3 kit.py > out/kit.log 2>&1 && grep -E "kitchen tris" out/kit.log && python3 qa_kit.py out/kit.glb | grep -v INFO
[ "$W" = all -o "$W" = items ] && python3 items.py > out/items.log 2>&1 && grep -E "ITEMS" out/items.log
[ "$W" = all -o "$W" = foods ] && python3 foods.py > out/foods.log 2>&1 && grep -E "FOODS" out/foods.log
[ "$W" = all -o "$W" = dining ] && python3 dining.py > out/dining.log 2>&1 && grep -E "DINING" out/dining.log      # writes its own light version
# light versions (what the game should load): fewer triangles, same colours and shading. MODULES = a node_modules folder with meshoptimizer; fetched into out/tools when not given
if [ "$W" = all -o "$W" = dolls -o "$W" = foods ]; then
  [ -n "$MODULES" ] || { MODULES=$PWD/out/tools/node_modules; [ -d "$MODULES/meshoptimizer" ] || npm i --silent --no-save --prefix out/tools meshoptimizer@0.25.0 >/dev/null; }
  export MODULES
  [ "$W" = foods ] || { node lite.mjs out/dolls.glb out/dolls-lite.glb lite_dolls.json && cp out/dolls.json out/dolls-lite.json && python3 qa.py out/dolls-lite.glb; }
  [ "$W" = dolls ] || node lite.mjs out/foods_seen.glb out/foods-lite.glb lite_foods.json
fi
GP="npx -y gltfpack@1.3.0"
[ -f out/chef.glb ] && $GP -i out/chef.glb -o $DST/characters/chef.glb -cc -kn -ke -vn 10 >/dev/null
[ -f out/chefs.glb ] && $GP -i out/chefs.glb -o $DST/characters/chefs.glb -cc -kn -ke -vn 10 >/dev/null && cp out/chefs.json $DST/characters/chefs.json
[ -f out/kit.glb ] && $GP -i out/kit.glb -o $DST/kitchen/kitchen-kit.glb -cc -kn -ke >/dev/null
[ -f out/kitchen.glb ] && $GP -i out/kitchen.glb -o $DST/kitchen/kitchen-sample.glb -cc -kn -ke >/dev/null
[ -f out/items.glb ] && $GP -i out/items.glb -o $DST/ingredients/items.glb -cc -kn -ke >/dev/null
[ -f out/dolls.glb ] && $GP -i out/dolls.glb -o $DST/characters/dolls.glb -cc -kn -ke -vn 10 >/dev/null && cp out/dolls.json $DST/characters/dolls.json
[ -f out/dolls-lite.glb ] && $GP -i out/dolls-lite.glb -o $DST/characters/dolls-lite.glb -cc -kn -ke -vn 10 >/dev/null
[ -f out/foods.glb ] && $GP -i out/foods.glb -o $DST/ingredients/foods.glb -cc -kn -ke -vn 10 >/dev/null && cp out/foods.json $DST/ingredients/foods.json
[ -f out/foods-lite.glb ] && $GP -i out/foods-lite.glb -o $DST/ingredients/foods-lite.glb -cc -kn -ke -vn 10 >/dev/null
[ -f out/dining.glb ] && $GP -i out/dining.glb -o $DST/dining/dining.glb -cc -kn -ke -vn 10 >/dev/null && cp out/dining.json $DST/dining/dining.json
[ -f out/dining-lite.glb ] && $GP -i out/dining-lite.glb -o $DST/dining/dining-lite.glb -cc -kn -ke -vn 10 >/dev/null
[ -f out/kitchen.json ] && echo "export default $(cat out/kitchen.json);" > ../preview/layout.js
python3 manifest.py
ls -l $DST/*/*.glb | awk '{print $5, $9}'
