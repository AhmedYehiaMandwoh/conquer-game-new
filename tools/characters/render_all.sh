#!/bin/bash
# Host helper: [ANIMS=combo] render_all.sh CHARACTER... ; JOBS Blender containers at a time, 2 by default (each takes about 1.2 GB).
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/../.." || exit 1
root=$(cygpath -m "$PWD" 2>/dev/null || pwd); mkdir -p builds/char/frames
job() { docker run --rm --gpus all -v mmorpg-assets:/assets -v "$root:/work" mmorpg-blender:5.3 blender -b --disable-autoexec --python-exit-code 1 \
  --python /work/tools/characters/render.py -- "$1" /work/builds/char/frames "$2" $ANIMS > "builds/char/$1$ANIMS.$2.log" 2>&1 || echo "FAILED $1 $2"; }
export -f job; export root ANIMS
for c in "$@"; do for d in 0,1,2,3 4,5,6,7; do echo "$c $d"; done; done | xargs -P "${JOBS:-2}" -L 1 bash -c 'job "$0" "$1"'
grep -h "^DONE" builds/char/*.log | cut -c1-40
