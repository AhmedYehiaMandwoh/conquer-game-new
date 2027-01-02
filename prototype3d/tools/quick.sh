# quick.sh ARGS... : the game without a picture, for checks that need none; light enough to run beside a game that is being played
export MSYS_NO_PATHCONV=1
docker run --rm --name hl-${NAME:-check} --memory 3g --cpus 3 -v C:/Work/GAME/prototype3d:/p mmorpg-godot:4.8 sh -c "cd /p; godot --headless --path . --import 2>&1 | grep -E 'Parse Error|SCRIPT ERROR' -A2 | head -20 | grep . && exit 1; timeout 200 godot --headless --path . -- $* --out=/tmp 2>&1 | grep -E '^CHECK|^TOUR|ERROR' -A1 | grep -v '^--\|leaked\|^SHOT' | cut -c1-220 | head -80"
