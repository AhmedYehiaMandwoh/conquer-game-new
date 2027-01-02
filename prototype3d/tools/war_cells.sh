# writes assets/war/server.json out of the shapes he walks on; after every change of the land. About 50 s.
source /c/Work/GAME/prototype3d/tools/turn.sh; export MSYS_NO_PATHCONV=1
docker run --rm --name wm-cells --memory 3g --cpus 4 -v C:/Work/GAME/prototype3d:/p mmorpg-godot:4.8 sh -c "cd /p; godot --headless --path . --import 2>&1 | grep -E 'Parse Error|SCRIPT ERROR' -A2 | head -20; timeout 200 godot --headless --path . res://war.tscn -- --cells --out=/tmp 2>&1 | grep -E 'CHECK|TOUR|ERROR' -A1 | grep -v leaked | cut -c1-220"
