#!/bin/zsh
# Renders the move for wide and tall screens, and maps how each point travels between pictures.
# Usage: PICTURES=0,1,2 zsh ./render.sh [wide] [tall]
# PICTURES draws only those. The movement maps are always redone in full.
# The build lays frames/ over the sketch's own pictures, so this folder only needs the ones that
# differ: 0 to 25, where the name sign is in view.
set -e
cd "${0:A:h}"
blender=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
tmp=$(mktemp -d)

shoot() {  # log name, then flags for scene.py
  local log="$tmp/$1.log"; shift
  "$blender" -b -P scene.py -- "$@" > "$log" 2>&1 || { tail "$log"; return 1; }
}

move() {  # name, picture width, map width, extra flags
  local name=$1 width=$2 map=$3; shift 3
  shoot $name-map --flow --width $map --out "$tmp/$name-map" "$@"
  shoot $name --width $width --samples 40 ${PICTURES:+--at=$PICTURES} --out "$tmp/$name" "$@"
  # Replace the old set only once the new one is complete.
  mkdir -p "$tmp/out/$name" "frames/$name"
  for f in "$tmp/$name"/*.png; do cwebp -quiet -q 78 "$f" -o "$tmp/out/$name/${f:t:r}.webp"; done
  uv run -q --no-project --with OpenEXR --with numpy python motion.py "$tmp/$name-map" "$tmp/out/$name/motion.bin"
  cp "$tmp/out/$name"/* "frames/$name/"
}

jobs=()
for name in ${@:-wide tall}; do
  case $name in
    wide) move wide 1760 200 & ;;
    tall) move tall 800 120 --phone & ;;
  esac
  jobs+=$!
done
for job in $jobs; do wait $job; done
rm -r "$tmp"
du -sh frames/*
