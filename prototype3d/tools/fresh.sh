# builds the game afresh into builds/city3d_new, and stops when it cannot
cd /c/Work/GAME/prototype3d; source tools/turn.sh
M=$(mktemp); bash tools/godot.sh import; bash tools/export.sh
[ ../builds/city3d_new/TwinCity3D.pck -nt "$M" ] || { echo "BUILD FAILED, no new game file"; exit 1; }
