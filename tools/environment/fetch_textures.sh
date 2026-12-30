#!/bin/sh
# Downloads CC0 photo textures (Poly Haven) into the /assets volume.
set -eu
mkdir -p /assets/tex; cd /assets/tex
base=https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k
for t in granite_tile granite_tile_03 granite_wall castle_wall_slates castle_brick_07 monastery_stone_floor marble_cliff_01 \
         grass_path_2 leafy_grass aerial_grass_rock grey_roof_tiles japanese_cedar_bark dark_wooden_planks brown_planks_05 marble_01 large_sandstone_blocks_01; do
  for m in diff rough nor_gl; do
    f=${t}_${m}_1k.jpg
    [ -s "$f" ] || { curl -fsSL -o "$f.part" "$base/$t/$f" && mv "$f.part" "$f" || echo "missing $f"; } &
  done
done
wait
ls | wc -l
