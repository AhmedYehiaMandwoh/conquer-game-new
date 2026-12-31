#!/bin/bash
# After the combo render: how far each blow travels, and the leaping blow again in a larger frame where it was cut off.
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/../.." || exit 1
root=$(cygpath -m "$PWD" 2>/dev/null || pwd)
job() { docker run --rm --gpus all -v mmorpg-assets:/assets -v "$root:/work" mmorpg-blender:5.3 blender -b --disable-autoexec --python-exit-code 1 \
  --python /work/tools/characters/render.py -- "$1" /work/builds/char/frames "$2" "$3" > "builds/char/$1.$2.${3/:/_}.log" 2>&1 || echo "FAILED $*"; }
export -f job; export root
{ for c in "$@"; do echo "$c 0,1,2,3,4,5,6,7 roots"; case $c in archer*) ;; *) echo "$c 2,6 combo:attack3";; esac; done; } | xargs -P "${JOBS:-3}" -L 1 bash -c 'job "$0" "$1" "$2"'
