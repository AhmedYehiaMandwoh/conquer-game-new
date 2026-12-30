#!/bin/sh
# Downloads the CC0 source assets for character rendering into /assets (a Docker volume).
set -eu
mkdir -p /assets/zip /assets/mh /assets/anim; cd /assets/zip
site=https://static.makehumancommunity.org/assets/assetpacks
pack() {
  [ -s "$1.zip" ] && return 0
  url=$(curl -fsSL "$site/$1.html" | grep -oE 'https?://[^"]+\.zip' | head -1)
  curl -fsSL --retry 2 -o "$1.part" "$url" && mv "$1.part" "$1.zip"
}
for p in makehuman_system_assets skins01 skins02 suits02 equipment01 hats02 shoes01 dress01 gloves01 bodyparts05 hair01 eyebrows01 eyelashes01; do
  pack "$p" & 
done
oga=https://opengameart.org/sites/default/files
for a in universal_animation_librarystandard universal_animation_library_2standard; do
  { [ -s "$a.zip" ] || { curl -fsSL -o "$a.part" "$oga/$a.zip" && mv "$a.part" "$a.zip"; }; } &
done
wait
for z in *.zip; do
  case $z in universal*) d=/assets/anim/${z%.zip};; *) d=/assets/mh;; esac
  mkdir -p "$d"; unzip -qo "$z" -d "$d"
done
ls -la /assets/zip
