#!/bin/sh
# The bottom-right button row of the interface, played by a real client at the size the game is
# played at and at a narrow one, with a picture of each so the row can be looked at, not guessed.
# Usage (inside the Godot image, repository mounted at /work): hud_tour.sh ws://server:7777/ws OUT_DIR
set -u
url=$1; out=$2
mkdir -p "$out"
log="$out/hud.log"
LIMIT=${LIMIT:-240} sh /work/tools/e2e/tour.sh "$url" "$out" hud warrior 0 >"$log" 2>&1
code=$?
client="$out/warrior0.log"
failed=0
grep -q "^TOUR hud:" "$client" || { echo "FAIL: the client never finished the hud tour"; failed=1; }
grep -q "CHECK FAIL" "$client" && { echo "FAIL: the client reported a failed check"; failed=1; }
[ "$code" = 0 ] || { echo "FAIL: the client exited $code"; failed=1; }
echo "--- what the tour said"
grep -hE "^CHECK |^TOUR |^FRAMES " "$client" | sort | uniq -c | sort -rn | head -20
echo "--- pictures"
for shot in "$out"/warrior0_hud_*.png; do
  [ -f "$shot" ] && echo "$(basename "$shot") $(wc -c <"$shot") bytes"
done
ls "$out"/warrior0_hud_*.png >/dev/null 2>&1 || { echo "FAIL: no picture was taken"; failed=1; }
[ $failed -eq 0 ] && echo "PASS: the button row fits at both sizes"
exit $failed
