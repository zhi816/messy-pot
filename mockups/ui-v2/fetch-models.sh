#!/bin/bash
# 把「小廚師 3D 角色重做」分支上最新的四位角色抓到 .cache/（不進版本控制），並記下是哪個提交
set -e
cd "$(dirname "$0")"
from=${1:-origin/claude/festive-ritchie-eru18e}
[ $# -gt 0 ] || git fetch -q origin claude/festive-ritchie-eru18e
mkdir -p .cache
for f in chefs.glb chefs.json; do git show "$from:assets/glb/characters/$f" > ".cache/$f"; done
git log -1 --format='%h %s' "$from" | tee .cache/chefs.from
