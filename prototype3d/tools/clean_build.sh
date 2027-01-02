# clean_build.sh [FILE...] : a build in builds/city3d_try where the named files (another session's unfinished work) are as last committed
cd /c/Work/GAME/prototype3d; source tools/turn.sh; export MSYS_NO_PATHCONV=1; B=../builds/city3d_try; mkdir -p $B/check shots/head; M=$(mktemp); V=()
for f in "$@"; do git show HEAD:prototype3d/$f > shots/head/${f//\//_}; V+=(-v C:/Work/GAME/prototype3d/shots/head/${f//\//_}:/work/prototype3d/$f:ro); done
docker run --rm --name tr-gdx --memory 5g -v C:/Work/GAME:/work "${V[@]}" mmorpg-godot:4.8 sh -c 'cd /work/prototype3d && godot --headless --path . --import 2>&1 | grep -E "ERROR|Parse" -A2 | head -30; godot --headless --path . --export-release Windows ../builds/city3d_try/TwinCity3D.exe 2>&1 | grep -E "ERROR|Parse" -A2 | head -20'
[ $B/TwinCity3D.pck -nt "$M" ] && echo BUILT || { echo "BUILD FAILED"; exit 1; }
