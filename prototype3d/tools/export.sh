mkdir -p /c/Work/GAME/builds/city3d_new/check   # never into the folder he plays from
export MSYS_NO_PATHCONV=1
docker run --rm --name tr-gdx --memory 4g -v C:/Work/GAME:/work mmorpg-godot:4.8 sh -c 'cd /work/prototype3d && godot --headless --path . --export-release Windows ../builds/city3d_new/TwinCity3D.exe 2>&1 | grep -E "ERROR|error" -A2 | head -20'

ls -la /c/Work/GAME/builds/city3d_new
