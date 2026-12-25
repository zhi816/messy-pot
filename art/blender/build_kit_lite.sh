#!/bin/bash
# Light version of the kitchen kit: ../../assets/glb/kitchen/kitchen-kit-lite.glb, same nodes as kitchen-kit.glb. The fine kit is built into ./out only as the model to copy from; its file in assets is not touched.
#   ./build_kit_lite.sh           needs what build.sh needs; MODULES = a node_modules folder with meshoptimizer, fetched into out/tools when not given
set -e
cd "$(dirname "$0")"
OUT=out/kit-lite; DST=../../assets/glb/kitchen
mkdir -p $OUT
[ -f $OUT/kit.glb ] || ART_OUT=$PWD/$OUT python3 kit.py > $OUT/fine.log 2>&1
[ -n "$MODULES" ] || { MODULES=$PWD/out/tools/node_modules; [ -d "$MODULES/meshoptimizer" ] || npm i --silent --no-save --prefix out/tools meshoptimizer@0.25.0 >/dev/null; }
export MODULES
python3 kit_lite.py $OUT/kit.glb $OUT/kit-rest.glb
node lite.mjs $OUT/kit-rest.glb $OUT/kit-rest-lite.glb $OUT/kit-rest.json
python3 kit_lite.py $OUT/kit.glb $OUT/kit-lite.glb $OUT/kit-rest-lite.glb
npx -y gltfpack@1.3.0 -i $OUT/kit-lite.glb -o $DST/kitchen-kit-lite.glb -cc -kn -ke -vp 14 -vn 9 >/dev/null
ls -l $DST/kitchen-kit*.glb | awk '{print $5, $9}'
python3 qa_kit.py $OUT/kit-lite.glb -v | grep -v INFO
