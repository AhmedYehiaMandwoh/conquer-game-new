# trip.sh : a build in builds/city3d_try (never the one he plays from), then the trip to the war map and home
cd /c/Work/GAME/prototype3d; source tools/turn.sh; mkdir -p ../builds/city3d_try/check; export MSYS_NO_PATHCONV=1; B=../builds/city3d_try; M=$(mktemp)
docker run --rm --name tr-gdx --memory 4g -v C:/Work/GAME:/work mmorpg-godot:4.8 sh -c 'cd /work/prototype3d && godot --headless --path . --export-release Windows ../builds/city3d_try/TwinCity3D.exe 2>&1 | grep -E "ERROR|Parse" -A2 | head -20'
[ $B/TwinCity3D.pck -nt "$M" ] || { echo "BUILD FAILED"; exit 1; }
for m in ${*:---trip}; do source tools/turn.sh; timeout 200 $B/TwinCity3D.exe --windowed --resolution 1920x1080 --log-file C:/Work/GAME/builds/city3d_try/check/$m.log -- --out=C:/Work/GAME/builds/city3d_try/check $m >/dev/null 2>&1; grep -E "CHECK|ERROR|WAR ready|BENCH|TOUR|TRIP" -A1 $B/check/$m.log | grep -v "^--" | cut -c1-230 | head -80; done
