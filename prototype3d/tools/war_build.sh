# the war map alone, for Windows, in its own folder. war_build.sh   (source tools/turn.sh first)
export MSYS_NO_PATHCONV=1
R=C:/Work/GAME; B=$R/builds/bellfall_new; mkdir -p $B/check
printf '[application]\nconfig/name="Bellfall test"\nrun/main_scene="res://war.tscn"\n' > $B/override.cfg
docker run --rm --name tr-wgx --memory 5g -v $R:/work mmorpg-godot:4.8 sh -c 'cd /work/prototype3d && godot --headless --path . --import 2>&1 | grep -E "ERROR|SCRIPT" -A2 | head -30; godot --headless --path . --export-release Windows ../builds/bellfall_new/Bellfall.exe 2>&1 | grep -E "ERROR|error" -A2 | head -20'
ls -la $B
