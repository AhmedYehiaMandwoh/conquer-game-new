#!/bin/sh
# The view, the ground and one click that jumps, played by a real client: zoom in and out, a window
# keeping its own wheel, the jump marker, and a dummy that leaves no blood.
# Usage (inside the Godot image, repository mounted at /work): field_tour.sh ws://server:7777/ws OUT_DIR
set -u
url=$1; out=$2
mkdir -p "$out"
log="$out/field.log"
RES=960x540 LIMIT=${LIMIT:-240} sh /work/tools/e2e/tour.sh "$url" "$out" field warrior 0 >"$log" 2>&1
code=$?
client="$out/warrior0.log"
failed=0
grep -q "^TOUR field:" "$client" || { echo "FAIL: the client never finished the field tour"; failed=1; }
grep -q "CHECK FAIL" "$client" && { echo "FAIL: the client reported a failed check"; failed=1; }
[ "$code" = 0 ] || { echo "FAIL: the client exited $code"; failed=1; }
echo "--- what the tour said"
grep -hE "^CHECK |^TOUR |^FRAMES " "$client" | sort | uniq -c | sort -rn | head -20
[ $failed -eq 0 ] && echo "PASS: the view zooms, the window keeps its wheel, and one click jumps"
exit $failed
