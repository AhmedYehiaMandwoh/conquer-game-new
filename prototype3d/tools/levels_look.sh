# builds, and pictures both heroes in every level of what they wear -> builds/city3d_try/check/levels.jpg
cd /c/Work/GAME/prototype3d; bash tools/clean_build.sh || exit 1
B=../builds/city3d_try; C=C:/Work/GAME/builds/city3d_try/check; source tools/turn.sh
timeout 60 $B/TwinCity3D.exe --windowed --resolution 1280x720 --log-file $C/levels.log -- --out=$C --levels > /dev/null 2>&1
grep -E 'ERROR|TOUR|CHECK' -A1 $B/check/levels.log | head -30; python tools/sheet_of.py $B/check/levels.jpg 1 1600 $B/check/levels_{monkey,trojan}_{0,1}.png
