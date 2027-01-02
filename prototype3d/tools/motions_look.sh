# builds, and pictures every motion of each hero in eight steps -> builds/city3d_try/check/motions_HERO.jpg
cd /c/Work/GAME/prototype3d; bash tools/clean_build.sh || exit 1
B=../builds/city3d_try; C=C:/Work/GAME/builds/city3d_try/check; source tools/turn.sh
timeout 120 $B/TwinCity3D.exe --windowed --resolution 1280x720 --log-file $C/motions.log -- --out=$C --motions > /dev/null 2>&1; grep -A2 ERROR $B/check/motions.log | head
for h in monkey trojan; do python tools/sheet_of.py $B/check/motions_$h.jpg 2 1000 $B/check/motion_${h}_*.png; done
