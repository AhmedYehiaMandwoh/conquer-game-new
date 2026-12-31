#!/bin/sh
# The Monkey King smoke tour: make him, or play him once the workflow has levelled him up.
# It runs at half resolution: the runner has no GPU, and at 1920x1080 the client drops to a
# few frames a second, which is too slow to see a 0.45 s slam animation at all.
# Inside the Godot image, repository at /work: monkey_tour.sh URL OUT make|tour USER CHARACTER
set -u
url=$1; out=$2; mode=$3; user=$4; char=$5
mkdir -p "$out"
if [ "$mode" = "make" ]; then
  timeout 240 xvfb-run -a -s "-screen 0 1920x1080x24" godot --path /work/client --rendering-driver opengl3 --audio-driver Dummy \
    --windowed --resolution 960x540 -- --server="$url" --auto="$user:e2e-password:$char:monkey_king" --look=0 \
    --report="$out/make" --seconds=5 >"$out/make.log" 2>&1
  echo "created $char"
  exit 0
fi
timeout 400 xvfb-run -a -s "-screen 0 1920x1080x24" godot --path /work/client --rendering-driver opengl3 --audio-driver Dummy \
  --windowed --resolution 960x540 -- --server="$url" --auto="$user:e2e-password:$char:monkey_king" --look=0 \
  --login=1 --report="$out/monkey" --tour=monkey >"$out/monkey.log" 2>&1
code=$?
failed=0
[ $code -eq 0 ] || { echo "FAIL: the client exited with $code"; failed=1; }
grep -q "^TOUR monkey:" "$out/monkey.log" || { echo "FAIL: the tour never finished"; failed=1; }
grep -q "CHECK FAIL" "$out/monkey.log" && { echo "FAIL: a check failed"; failed=1; }
grep -qE "no manifest for" "$out"/monkey.log "$out"/make.log 2>/dev/null && { echo "FAIL: a model fell back to another class's art"; failed=1; }
grep -hE "^CHECK|^TOUR" "$out/monkey.log" | sort | uniq -c | sort -rn | head -30
[ $failed -eq 0 ] && echo "PASS: the Monkey King tour passed"
exit $failed
