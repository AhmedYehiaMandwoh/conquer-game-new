#!/bin/sh
# Renders one class for a half of the eight directions inside the Blender image,
# without Docker and without a GPU (render_all.sh is the host helper that runs
# the same work in two containers on a machine with a graphics card).
#   render_dirs.sh warrior_m 0,1,2,3
#   render_dirs.sh warrior_m 4,5,6,7 combo
# The repository is mounted at /work and the CC0 source assets live in /assets
# (tools/characters/fetch_assets.sh fills it once).
set -eu
class=${1:?class, such as warrior_m}
dirs=${2:?directions, 0,1,2,3 or 4,5,6,7}
anims=${3:-${ANIMS:-}}
cd "$(dirname "$0")/../.." || exit 1
mkdir -p builds/char/frames
blender -b --disable-autoexec --python-exit-code 1 \
  --python tools/characters/render.py -- "$class" builds/char/frames "$dirs" $anims
