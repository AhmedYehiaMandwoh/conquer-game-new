# the walking tests of the war map side by side; no picture card and little memory, so it may run beside a render.
# war_walk.sh [PARTS...]   stops at once if a script does not read
export MSYS_NO_PATHCONV=1
docker run --rm --name wm-walk --memory 3800m --cpus 9 -v ${ROOT:-D:/Work/GAME}/prototype3d:/p mmorpg-godot:4.8 sh -c 'cd /p
timeout 30 godot --headless --path . --check-only --script res://war_check.gd 2>&1 | grep -A1 "SCRIPT ERROR" && exit 1
for k in '"${*:-cross swim bell places land glass house0 house1 house2 house3}"'; do (timeout 150 godot --headless --path . res://war.tscn -- --walk=$k > /tmp/$k.log 2>&1; echo "END $k $?" >> /tmp/$k.log) & sleep 0.3; done
for i in $(seq 150); do sleep 1; grep -l "SCRIPT ERROR" /tmp/*.log >/dev/null 2>&1 && break; [ $(grep -l "^END" /tmp/*.log 2>/dev/null | wc -l) = '"$(echo ${*:-1 2 3 4 5 6 7 8 9 10} | wc -w)"' ] && break; done
cat /tmp/*.log | grep -E "^CHECK|^TOUR|^END|ERROR" -A2 | grep -vE "^--|leaked|resources still|resource.cpp|object.cpp|^WAR" | cut -c1-1500 | head -90'
