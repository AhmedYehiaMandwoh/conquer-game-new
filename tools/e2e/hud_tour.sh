#!/bin/sh
# The bottom-right button row of the interface, played by a real client at the size the game is
# played at and at a narrow one, with a picture of each so the row can be looked at, not guessed.
# Each run is a client launched at that resolution: asking a running window to shrink is not proof,
# so the tour prints the size it was really drawn at and this script insists on it.
# Usage (inside the Godot image, repository mounted at /work): hud_tour.sh ws://server:7777/ws OUT_DIR
set -u
url=$1; out=$2
failed=0
for size in 1920x1080 1280x720; do
  dir="$out/${size}"
  mkdir -p "$dir"
  RES="$size" LIMIT=${LIMIT:-240} sh /work/tools/e2e/tour.sh "$url" "$dir" hud warrior 0 >"$dir/hud.log" 2>&1
  code=$?
  client="$dir/warrior0.log"
  echo "--- $size"
  grep -hE "^CHECK |^TOUR |^FRAMES |^SIZE " "$client" 2>/dev/null | sort | uniq -c | sort -rn | head -20
  grep -q "^TOUR hud:" "$client" || { echo "FAIL: the client never finished the hud tour at $size"; failed=1; }
  grep -q "CHECK FAIL" "$client" && { echo "FAIL: a check failed at $size"; failed=1; }
  grep -q "^SIZE $size$" "$client" || { echo "FAIL: the client was not drawn at $size"; failed=1; }
  [ "$code" = 0 ] || { echo "FAIL: the client exited $code at $size"; failed=1; }
  for shot in "$dir"/warrior0_hud.png; do
    [ -f "$shot" ] && echo "picture ${size}/$(basename "$shot") $(wc -c <"$shot") bytes"
  done
  [ -f "$dir/warrior0_hud.png" ] || { echo "FAIL: no picture was taken at $size"; failed=1; }
done
[ $failed -eq 0 ] && echo "PASS: the button row fits at 1920x1080 and at 1280x720"
exit $failed
