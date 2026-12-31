#!/bin/sh
# Hunts a grey wolf with a real client, and keeps a picture of the ground under it: a creature that
# falls marks the ground, and the mark has to be seen, not assumed.
# Usage (inside the Godot image, repository mounted at /work): hunt_tour.sh ws://server:7777/ws OUT_DIR
set -u
url=$1; out=$2
mkdir -p "$out"
log="$out/hunt.log"
RES=960x540 LIMIT=${LIMIT:-420} sh /work/tools/e2e/tour.sh "$url" "$out" hunt:grey_wolf warrior 0 >"$log" 2>&1
code=$?
client="$out/warrior0.log"
failed=0
grep -q "^TOUR hunt:" "$client" || { echo "FAIL: the client never finished the hunt tour"; failed=1; }
grep -q "CHECK FAIL" "$client" && { echo "FAIL: the client reported a failed check"; failed=1; }
[ "$code" = 0 ] || { echo "FAIL: the client exited $code"; failed=1; }
echo "--- what the tour said"
grep -hE "^CHECK |^TOUR |^FRAMES |^blood marks" "$client" | sort | uniq -c | sort -rn | head -25
echo "--- pictures"
for shot in "$out"/warrior0_grey_wolf_blood.png "$out"/warrior0_grey_wolf_blood_after.png; do
  [ -f "$shot" ] && echo "$(basename "$shot") $(wc -c <"$shot") bytes"
done
ls "$out"/warrior0_grey_wolf_blood_after.png >/dev/null 2>&1 || { echo "FAIL: no picture of the ground was taken"; failed=1; }
[ $failed -eq 0 ] && echo "PASS: a creature fell and the ground under it is marked"
exit $failed
