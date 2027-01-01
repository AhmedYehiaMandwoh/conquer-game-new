# ingame.sh : when the new hero is ready: import, export to city3d_new, pictures, then the whole test and the speed
source tools/turn.sh
bash tools/look.sh || exit 1
tasklist | grep -qi twincity3d && { echo "a game window is open: not now"; exit 1; }
B=/c/Work/GAME/builds/city3d_new
for m in "--walk --play" "--bench"; do
  timeout 300 "$B/TwinCity3D.exe" --windowed --resolution 1920x1080 --log-file "C:/Work/GAME/builds/city3d_new/check/test.log" -- --out=C:/Work/GAME/builds/city3d_new/check $m >/dev/null 2>&1
  grep -vE "^SHOT|^$|^Godot|Vulkan|D3D" $B/check/test.log | cut -c1-170 | tail -70
done
