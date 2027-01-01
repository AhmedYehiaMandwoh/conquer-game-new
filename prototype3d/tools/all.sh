# all.sh : one fresh build, then every check on it: cape trial, pictures, walk and play, speed
cd /c/Work/GAME/prototype3d; bash tools/cape.sh || exit 1
B=/c/Work/GAME/builds/city3d_new; FRESH=no bash tools/look.sh || exit 1
for m in "--walk --play" "--bench"; do source tools/turn.sh
  timeout 300 "$B/TwinCity3D.exe" --windowed --resolution 1920x1080 --log-file "C:/Work/GAME/builds/city3d_new/check/test.log" -- --out=C:/Work/GAME/builds/city3d_new/check $m >/dev/null 2>&1
  grep -E "CHECK|ERROR|BENCH|TOUR" $B/check/test.log | cut -c1-190
done
