# climb.sh [0,1 2,3]: every rope of Bellfall climbed up and down, six players side by side, no picture card
source /c/Work/GAME/prototype3d/tools/turn.sh; export MSYS_NO_PATHCONV=1
docker run --rm --name tr-climb --memory 4500m --cpus 9 -v C:/Work/GAME/prototype3d:/p mmorpg-godot:4.8 sh -c 'cd /p; godot --headless --path . --import >/tmp/i.log 2>&1; grep -A2 "Parse Error\|Compile Error" /tmp/i.log | head -20
timeout 15 godot --headless --path . --quit-after 2 res://war.tscn 2>&1 | grep -A1 "Parse Error\|Compile Error" | head -20 | grep . && exit 1
printf "%s\n" '"${*:-0,1,2,3 4,5,6 7,8,9 10,11,12 13,14,15,16 17,18,19}"' | xargs -P 6 -I K sh -c "timeout 130 godot --headless --path . res://war.tscn -- --climb --ropes=K > /tmp/K.log 2>&1; echo END K \$? >> /tmp/K.log"
cat /tmp/*,*.log | grep -E "^CHECK|^TOUR|^END|SCRIPT ERROR|Parse" -A1 | grep -vE "^--|leaked|resources still|^WAR|CHECK ok" | cut -c1-260 | head -${LINES_:-60}; grep -h "CHECK ok" /tmp/*,*.log | wc -l; grep -h "reach it\|roof" /tmp/*,*.log | cut -c1-160'
