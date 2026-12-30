#!/bin/bash
# Host helper: renders the city, two Blender containers at a time (8 GB machines), then packs it for the client.
#   build.sh objects [NAME...]    every placed object, or only the named ones
#   build.sh ground MAP_ID        the map's ground with baked shadows
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/../.." || exit 1
root=$(cygpath -m "$PWD" 2>/dev/null || pwd); out=builds/env; mkdir -p $out/ground
run() { docker run --rm --gpus all -v mmorpg-assets:/assets -v "$root:/work" mmorpg-blender:5.3 blender -b --python-exit-code 1 --python "/work/tools/environment/$1.py" -- "${@:3}" > "$out/$1.$2.log" 2>&1 || echo "FAILED $1 $2, see $out/$1.$2.log"; }
what=$1; shift
if [ "$what" = objects ]; then
  names=("$@"); [ $# -gt 0 ] || names=($(python -c "import json;print(*json.load(open('shared/data/objects.json')))"))
  a=(); b=(); for i in "${!names[@]}"; do if ((i % 2)); then b+=("${names[i]}"); else a+=("${names[i]}"); fi; done
  run objects 0 /work/$out 48 "${a[@]}" &
  [ ${#b[@]} -eq 0 ] || run objects 1 /work/$out 48 "${b[@]}" &
else
  rm -f $out/ground/"$1"_*.png
  run ground 0 "$1" /work/$out/ground 40 0 2 & run ground 1 "$1" /work/$out/ground 40 1 2 &
fi
wait
grep -h "^DONE" $out/$what.[01].log
