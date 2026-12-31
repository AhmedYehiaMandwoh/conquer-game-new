#!/bin/sh
# Downloads the CC0 animal models into /assets/animals (a Docker volume). Run inside the Blender image.
set -eu
mkdir -p /assets/animals; cd /assets/animals
oga=https://opengameart.org/sites/default/files
for f in wolf.zip tiger.zip boar_0.blend alien-bug.zip Bear.7z white_rhino.zip; do
  [ -s "$f" ] || { curl -fsSL --retry 2 -o "$f.part" "$oga/$f" && mv "$f.part" "$f"; }
done
for z in *.zip; do mkdir -p "${z%.zip}"; unzip -qo "$z" -d "${z%.zip}"; done
