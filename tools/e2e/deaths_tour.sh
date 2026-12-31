#!/bin/sh
# Every way a death arrives must fell the body and mark the ground, played by a real client: a copy's
# blow, the last blow of a chain, and a creature that comes back with the same id.
# Usage (inside the Godot image, repository mounted at /work): deaths_tour.sh ws://server:7777/ws OUT_DIR
set -u
url=$1; out=$2
mkdir -p "$out"
RES=960x540 LIMIT=${LIMIT:-240} sh /work/tools/e2e/tour.sh "$url" "$out" deaths warrior 0 >"$out/deaths.log" 2>&1
code=$?
client="$out/warrior0.log"
failed=0
grep -q "^TOUR deaths:" "$client" || { echo "FAIL: the client never finished the deaths tour"; failed=1; }
grep -q "CHECK FAIL" "$client" && { echo "FAIL: the client reported a failed check"; failed=1; }
[ "$code" = 0 ] || { echo "FAIL: the client exited $code"; failed=1; }
echo "--- what the tour said"
grep -hE "^CHECK |^TOUR |^FRAMES |^marks after" "$client" | sort | uniq -c | sort -rn | head -20
[ $failed -eq 0 ] && echo "PASS: a copy's blow and a chain's last blow fell him and marked the ground, and he could fall again after coming back"
exit $failed
