# the walking tests of the war map side by side; no picture card and little memory, so it may run beside a render.
# war_walk.sh [PARTS...]   stops at once if a script does not read
source /c/Work/GAME/prototype3d/tools/turn.sh
export MSYS_NO_PATHCONV=1
docker run --rm --name wm-walk --memory 3800m --cpus 9 -v C:/Work/GAME/prototype3d:/p mmorpg-godot:4.8 sh -c 'cd /p
ls war*.gd | xargs -P 6 -I F timeout 40 godot --headless --path . --check-only --script res://F 2>&1 | grep -A1 "Parse Error" | sort -u | grep . && exit 1
printf "%s\n" '"${*:-cross swim bell places land glass loot drop forge ring win court stroke fall cliff house0 house1 house2 house3}"' | xargs -P 6 -I K sh -c "timeout 150 godot --headless --path . res://war.tscn -- --walk=K > /tmp/K.log 2>&1; echo END K \$? >> /tmp/K.log"   # six at once: ten did not fit in the memory
cat /tmp/*.log | grep -E "^CHECK|^TOUR|^END|ERROR" -A2 | grep -vE "^--|leaked|resources still|resource.cpp|object.cpp|^WAR" | cut -c1-1500 | uniq | head -600'
