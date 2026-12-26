#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY="${PY:-../../.venv/bin/python}"
OUT="out/crew-0151"
DEST="../../assets/glb/shops"
mkdir -p "$OUT" "$DEST"

SHOPS="${SHOPS:-4-2,4-5,4-6,5-2,5-3,5-5,5-6}" "$PY" build_crew_0151.py "$OUT"

for sid in 4-2 4-5 4-6 5-2 5-3 5-5 5-6; do
  if [ -f "$OUT/${sid}-lite.glb" ]; then
    npx -y gltfpack@1.3.0 -i "$OUT/${sid}-lite.glb" -o "$DEST/${sid}-lite.glb" -cc -kn -ke -vp 16 -vn 10 >/dev/null
    cp "$OUT/${sid}.json" "$DEST/${sid}.json"
    RAW=$(wc -c < "$DEST/${sid}-lite.glb" | tr -d ' ')
    GZ=$(gzip -9 -c "$DEST/${sid}-lite.glb" | wc -c | tr -d ' ')
    printf "%s-lite.glb: raw=%s B (%.1f KB), gzip=%s B (%.1f KB)\n" \
      "$sid" "$RAW" "$(awk "BEGIN{print $RAW/1024}")" "$GZ" "$(awk "BEGIN{print $GZ/1024}")"
  fi
done

"$PY" -c "
import sys
sys.path.insert(0, '.')
import build_crew_0151 as B
sids = '${SHOPS:-4-2,4-5,4-6,5-2,5-3,5-5,5-6}'.split(',')
bad = B.qa_all('$OUT', sids, fine=bool('${FINE:-}'))
B.check_routes('$OUT', sids)
sys.exit(1 if bad else 0)
"
