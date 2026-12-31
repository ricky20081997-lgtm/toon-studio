#!/bin/bash
# pack.sh <N> <shot> ... : builds pack_N.zip (small JPEG pictures, encoded text, work list) in $GEN
set -e; G=${GEN:-/home/user/gen}; V=$(cd "$(dirname "$0")/.." && pwd); N=$1; shift; D=$G/p$N; rm -rf "$D" "$G/pack_$N.zip"; mkdir -p "$D/pictures" "$D/text"
python3 -I "$V/colab/shots.py" work "$D/work_$N.json" "$@"
for i in $(python3 -I -c "import json;print(*[j['image'] for j in json.load(open('$D/work_$N.json'))])"); do ffmpeg -y -loglevel error -i "$V/out/stills/${i%.jpg}.png" -q:v 2 "$D/pictures/$i"; done
for s in "$@"; do cp "$G/text/$s.pt" "$D/text/"; done
cd "$D" && python3 -I -m zipfile -c "$G/pack_$N.zip" pictures text "work_$N.json"; ls -la "$G/pack_$N.zip"; sha256sum "$G/pack_$N.zip"
