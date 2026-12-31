#!/bin/sh
# Plays one real client through the combo tour, with real mouse and key events:
# twelve plain blows at a training dummy, and the rule that a held button only
# fights a foe already in reach and never one standing far away.
# Half resolution: the runner has no GPU, and at 1920x1080 the blows go by in a
# couple of frames a second, so the checks would pass or fail by luck.
# Usage (inside the Godot image, repository mounted at /work): combo_tour.sh ws://server:7777/ws OUT_DIR
set -u
url=$1; out=$2
mkdir -p "$out"
log="$out/combo.log"
RES=960x540 LIMIT=${LIMIT:-300} sh /work/tools/e2e/tour.sh "$url" "$out" combo warrior 0 >"$log" 2>&1
code=$?
client="$out/warrior0.log"
failed=0
grep -q "^TOUR combo:" "$client" || { echo "FAIL: the client never finished the combo tour"; failed=1; }
grep -q "CHECK FAIL" "$client" && { echo "FAIL: the client reported a failed check"; failed=1; }
[ "$code" = 0 ] || { echo "FAIL: the client exited $code"; failed=1; }
echo "--- what the tour said"
grep -hE "^CHECK |^TOUR |^FRAMES |^walk |^combo " "$client" "$log" | sort | uniq -c | sort -rn | head -40
echo "--- errors, if any"
grep -hE "SCRIPT ERROR|Parse Error" "$client" "$log" | sort | uniq -c | head -10
[ $failed -eq 0 ] && echo "PASS: the combo tour passed in one client"
exit $failed
