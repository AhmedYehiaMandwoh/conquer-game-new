# pictures and speed of the war map on the real card. war_shots.sh [ARGS...]
source /c/Work/GAME/prototype3d/tools/turn.sh
tasklist | grep -qi twin && { echo "his game is open: not now"; exit 1; }
B=/c/Work/GAME/builds/bellfall_new; W=C:/Work/GAME/builds/bellfall_new
timeout 150 "$B/Bellfall.exe" --windowed --resolution 1920x1080 --log-file "$W/check/run.log" -- --out=$W/check ${*:---shots --rooms --bench} >/dev/null 2>&1
grep -E "ERROR|WAR|BENCH|SHOT|TOUR" -A1 $B/check/run.log | grep -v "^--" | cut -c1-220 | head -60
