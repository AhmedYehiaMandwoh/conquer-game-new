# builds, and pictures both ends of a match, won and lost, for each hero -> builds/city3d_try/check/ends.jpg; then the speed of both maps
cd /c/Work/GAME/prototype3d; bash tools/clean_build.sh || exit 1
B=../builds/city3d_try; C=C:/Work/GAME/builds/city3d_try/check; source tools/turn.sh
go() { timeout 90 $B/TwinCity3D.exe --windowed --resolution 1280x720 --log-file $C/$1.log -- --out=$C "${@:2}" > /dev/null 2>&1; grep -hE 'ERROR|FAIL|BENCH' -A1 $B/check/$1.log | sort | uniq -c | head -20; }
go win --win; go fallen --win --fallen; mkdir -p $B/check/t; for i in 0 1 2 3 4 5 6 7; do mv $B/check/fallen$i.png $B/check/fm$i.png; done
go fallen_t --win --fallen --who=trojan
python tools/sheet_of.py $B/check/ends.jpg 4 560 $B/check/win_ground.png $B/check/win[0-5].png $B/check/fm0.png $B/check/fm[1-7].png $B/check/fallen[0-7].png
go wbench --warbench; go bench --bench
