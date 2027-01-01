# godot.sh import|run ARGS...
export MSYS_NO_PATHCONV=1
m=$1; shift
if [ $m = import ]; then docker run --rm --name tr-gd --memory 5g -v C:/Work/GAME/prototype3d:/p mmorpg-godot:4.8-vulkan sh -c 'godot --headless --path /p --import 2>&1 | grep -E "ERROR|WARN" -A2 | head -40'
else docker run --rm --name tr-gd --memory 5g -v C:/Work/GAME/prototype3d:/p mmorpg-godot:4.8-vulkan sh -c "mkdir -p /p/shots; timeout 500 xvfb-run -a -s '-screen 0 1920x1080x24' godot --path /p --rendering-driver vulkan --audio-driver Dummy --windowed --resolution ${RES:-1920x1080} -- --out=/p/shots $* 2>&1 | grep -vE '^\s*$|WARNING: lavapipe' | head -60"; fi
