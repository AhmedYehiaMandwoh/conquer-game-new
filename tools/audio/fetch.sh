#!/bin/sh
# Downloads the CC0 sound sources into builds/audio/src.
set -eu
cd "$(dirname "$0")/../.."; mkdir -p builds/audio/src; cd builds/audio/src
oga=https://opengameart.org/sites/default/files
for f in asianoriental1_0.ogg asianoriental2_0.ogg battleThemeA.mp3 park_ambience_birds.wav rpg_sound_pack.zip 80-CC0-RPG-SFX_0.zip 80-CC0-creature-SFX_0.zip 100-CC0-SFX_0.zip %5Bkdd%5DDifferentSteps_0.zip sword_-_starninjas_1.zip; do
  o=$(echo "$f" | tr -d '%'); [ -s "$o" ] || { curl -fsSL --retry 2 -o "$o.part" "$oga/$f" && mv "$o.part" "$o"; }
done
for z in *.zip; do d=${z%.zip}; mkdir -p "$d"; unzip -qo "$z" -d "$d"; done
