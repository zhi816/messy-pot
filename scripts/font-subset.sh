#!/bin/bash
# 重做介面字型：只留用得到的字。介面多了新的字、tests/unit/font.test.ts 沒過時才需要跑。
# 需要：npm、python3，以及 pip install fonttools==4.69.1 brotli
# 用法：scripts/font-subset.sh
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=src/client/play/fonts
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

(cd "$WORK" && npm pack @expo-google-fonts/chiron-goround-tc@0.4.3 --silent >/dev/null && tar xzf ./*.tgz)
rm -rf "$OUT" && mkdir -p "$OUT"
node scripts/font-chars.mjs > "$OUT/chars.txt"

cut_font() { # 粗細 用字檔 輸出
  pyftsubset "$WORK/package/$1/ChironGoRoundTC_$1.ttf" --text-file="$2" --output-file="$3" \
    --flavor=woff2 --layout-features=kern,tnum,lnum --no-hinting
}
cut_font 700Bold "$OUT/chars.txt" "$OUT/ui-700.woff2"
cut_font 900Black "$OUT/chars.txt" "$OUT/ui-900.woff2"

# 名字是玩家自己取的：常用字（Big5 第一字面）另外切成小份，畫面上真的出現那個字才下載
python3 - "$OUT/chars.txt" "$WORK" <<'PY'
import sys
ui = set(open(sys.argv[1], encoding='utf8').read())
low = list(range(0x40, 0x7F)) + list(range(0xA1, 0xFF))
common = [bytes([a, b]).decode('big5') for a in range(0xA4, 0xC7) for b in low if a < 0xC6 or b <= 0x7E]
rest = sorted(c for c in common if c not in ui)
size = 500
face = """@font-face {{
  font-family: "{family}";
  font-weight: {weight};
  font-display: swap;
  src: url("./{file}") format("woff2");{extra}
}}
"""
out = ['/* scripts/font-subset.sh 產生的，不要手改。昭源環方 Chiron GoRound TC，SIL OFL 1.1 */\n']
for weight, name in (('700', 'ui-700'), ('900', 'ui-900')):
    out.append(face.format(family='Goround UI', weight=weight, file=name + '.woff2', extra=''))
for k in range(0, len(rest), size):
    part = rest[k:k + size]
    n = k // size
    open(f'{sys.argv[2]}/name-{n}.txt', 'w', encoding='utf8').write(''.join(part))
    # 一段一段連著寫比較短，只在介面字的地方斷開，免得為了已經有的字去下載
    ranges, start = [], None
    for code in range(ord(part[0]), ord(part[-1]) + 2):
        skip = chr(code) in ui or code > ord(part[-1])
        if not skip and start is None:
            start = code
        if skip and start is not None:
            ranges.append(f'U+{start:X}' if start == code - 1 else f'U+{start:X}-{code - 1:X}')
            start = None
    extra = f"\n  unicode-range: {', '.join(ranges)};"
    # 名字只切一種粗細，兩種粗細都用它
    out.append(face.format(family='Goround Name', weight='700 900', file=f'name-{n}.woff2', extra=extra))
open(f'{sys.argv[2]}/fonts.css', 'w', encoding='utf8').write(''.join(out))
PY
for list in "$WORK"/name-*.txt; do cut_font 700Bold "$list" "$OUT/$(basename "$list" .txt).woff2"; done
mv "$WORK/fonts.css" "$OUT/fonts.css"
cp "$WORK/package/LICENSE_FONT" "$OUT/OFL.txt"
du -sh "$OUT"
