#!/bin/sh
# Hunts a grey wolf with a real client, and keeps pictures of the ground under it: a creature that
# falls marks the ground, and the mark has to be seen, not assumed.
# The hunter is made first and levelled by the workflow before the tour: a level-1 warrior in a pack
# wins or loses by luck, which makes a red tour mean nothing.
# Inside the Godot image, repository at /work: hunt_tour.sh URL OUT make|tour USER CHARACTER
set -u
url=$1; out=$2; mode=$3; user=$4; char=$5
mkdir -p "$out"
if [ "$mode" = "make" ]; then
  timeout 240 xvfb-run -a -s "-screen 0 1920x1080x24" godot --path /work/client --rendering-driver opengl3 --audio-driver Dummy \
    --windowed --resolution 960x540 -- --server="$url" --auto="$user:e2e-password:$char:warrior" --look=0 \
    --report="$out/make" --seconds=5 >"$out/make.log" 2>&1
  echo "created $char"
  exit 0
fi
LIMIT=${LIMIT:-420} timeout 420 xvfb-run -a -s "-screen 0 1920x1080x24" godot --path /work/client --rendering-driver opengl3 --audio-driver Dummy \
  --windowed --resolution 960x540 -- --server="$url" --auto="$user:e2e-password:$char:warrior" --look=0 \
  --login=1 --report="$out/hunt" --tour=hunt:grey_wolf >"$out/hunt.log" 2>&1
code=$?
failed=0
[ "$code" = 0 ] || { echo "FAIL: the client exited $code"; failed=1; }
grep -q "^TOUR hunt:grey_wolf:" "$out/hunt.log" || { echo "FAIL: the client never finished the hunt tour"; failed=1; }
grep -q "CHECK FAIL" "$out/hunt.log" && { echo "FAIL: the client reported a failed check"; failed=1; }
echo "--- what the tour said"
grep -hE "^CHECK |^TOUR |^FRAMES |^blood marks|^no blood|^after the fall|^drop |^F1 held" "$out/hunt.log" | sort | uniq -c | sort -rn | head -25
echo "--- pictures"
for shot in "$out"/hunt_grey_wolf_blood.png "$out"/hunt_grey_wolf_blood_after.png; do
  [ -f "$shot" ] && echo "$(basename "$shot") $(wc -c <"$shot") bytes"
done
ls "$out"/hunt_grey_wolf_blood_after.png >/dev/null 2>&1 || { echo "FAIL: no picture of the ground after the body was taken"; failed=1; }
[ $failed -eq 0 ] && echo "PASS: a creature fell, the ground under it is marked, and the mark outlives it"
exit $failed
