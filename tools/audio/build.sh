#!/bin/bash
# Picks, trims and levels the game's sounds from builds/audio/src into client/assets/audio.
# Runs in Docker (ffmpeg is installed into the throwaway container): tools/audio/build.sh
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/../.." || exit 1
root=$(pwd -W 2>/dev/null || pwd)
[ -n "$IN_BOX" ] || exec docker run --rm -e IN_BOX=1 -v "$root:/work" golang:1.27-bookworm bash -c "apt-get -qq update && apt-get -qq install -y --no-install-recommends ffmpeg >/dev/null 2>&1; bash /work/tools/audio/build.sh"
src=builds/audio/src; out=client/assets/audio; mkdir -p $out/music $out/sfx
music() { [ -s "$out/music/$1.ogg" ] || ffmpeg -v error -y -i "$src/$2" -map 0:a ${3:-} -af "loudnorm=I=-18:TP=-2" -ar 44100 -c:a libvorbis -q:a 4 "$out/music/$1.ogg"; }
sfx() { # name file [longest seconds] [extra filter]
  local cut; cut=$(awk "BEGIN{printf \"%.2f\", ${3:-2.5}}"); local f="aformat=channel_layouts=mono:sample_rates=44100,silenceremove=start_periods=1:start_threshold=-45dB${4:+,$4}" peak
  peak=$(ffmpeg -hide_banner -i "$src/$2" -af "$f,volumedetect" -f null - 2>&1 | sed -n 's/.*max_volume: \(-*[0-9.]*\) dB/\1/p')
  ffmpeg -v error -y -i "$src/$2" -map 0:a -t "$cut" -af "$f,volume=$(awk "BEGIN{printf \"%.1f\", -3-($peak)}")dB,afade=t=out:st=$(awk "BEGIN{printf \"%.2f\", $cut-0.15}"):d=0.15" -ac 1 -ar 44100 -c:a libvorbis -q:a 4 "$out/sfx/$1.ogg" || echo "FAILED $1"
}
R="rpg_sound_pack/RPG Sound Pack"; P=80-CC0-RPG-SFX_0; C=80-CC0-creature-SFX_0; X=100-CC0-SFX_0; T=5Bkdd5DDifferentSteps_0; W="sword_-_starninjas_1/sword - StarNinjas"
music city asianoriental1_0.ogg & music field asianoriental2_0.ogg & music battle battleThemeA.mp3 & music birds park_ambience_birds.wav "-t 90 -ac 1" & wait
i=0; for f in swing swing2 swing3; do i=$((i+1)); sfx swing_$i "$R/battle/$f.wav" .8; done
for i in 1 2 3; do sfx hit_$i "$P/blade_0$i.ogg" .9; sfx clash_$i "$W/sword.$i.ogg" 1; sfx wood_$i "$P/wood_0$i.ogg" .8; sfx coin_$i "$P/item_coins_0$i.ogg" 1; sfx fire_$i "$P/spell_fire_0$i.ogg" 2
  sfx panther_$i "$C/roar_0$i.ogg" 1.6 "asetrate=44100*.80,aresample=44100"; sfx scorpion_$i "$C/bug_0$i.ogg" 1.2; sfx bear_$i "$P/creature_roar_0$i.ogg" 2.4 "asetrate=44100*.82,aresample=44100"; sfx tiger_$i "$C/roar_0$i.ogg" 1.8; sfx hurt_$i "$C/hurt_0$i.ogg" .8; done
sfx wolf_1 "$C/barking_01.ogg" 1.2; sfx wolf_2 "$C/barking_02.ogg" 1.2; sfx wolf_3 "$R/NPC/misc/wolfman.wav" 1.6; sfx howl "$C/howl.ogg" 3
for i in 1 2; do sfx fox_$i "$C/barking_0$i.ogg" .7 "asetrate=44100*1.7,aresample=44100"; done; sfx fox_3 "$C/barking_01.ogg" .6 "asetrate=44100*1.95,aresample=44100"
sfx beast_die "$P/creature_die_01.ogg" 1.8; sfx bow "$R/battle/swing3.wav" .5 "asetrate=44100*1.5,aresample=44100"; sfx arrow_hit "$P/wood_04.ogg" .4
sfx bolt "$R/battle/magic1.wav" 1.4; sfx cast "$R/battle/spell.wav" 1.8; sfx frost "$X/glass_01.ogg" 1.4; sfx heal "$P/spell_01.ogg" 2; sfx buff "$P/spell_02.ogg" 2; sfx leap "$R/inventory/cloth-heavy.wav" .7; sfx land "$X/slam_01.ogg" .5
sfx step_stone "$T/stone01.ogg" .35; sfx step_grass "$T/leaves01.ogg" .35; sfx step_wood "$T/wood01.ogg" .35; sfx step_sand "$T/gravel.ogg" .35
sfx click "$R/interface/interface1.wav" .4; sfx open "$P/book_01.ogg" .7; sfx close "$P/book_02.ogg" .7; sfx error "$P/lock_01.ogg" .6; sfx equip "$R/inventory/chainmail1.wav" .9; sfx pick "$R/inventory/cloth.wav" .6
sfx potion "$R/inventory/bottle.wav" .9; sfx drink "$R/inventory/bubble.wav" .9; sfx level_up "$X/gong_01.ogg" 3; sfx quest "$X/bell_01.ogg" 2.2; sfx whisper "$P/item_gem_01.ogg" 1
for f in $out/music/*.ogg $out/sfx/*.ogg; do echo "$(basename $f) $(ffprobe -v error -show_entries format=duration -of csv=p=0 $f) $(ffmpeg -hide_banner -i $f -af volumedetect -f null - 2>&1 | sed -n 's/.*\(m[a-z]*_volume: .*\)/\1/p' | tr '\n' ' ')"; done
