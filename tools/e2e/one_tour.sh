#!/bin/sh
# One class, one tour, from the outside: create the character, or play a tour with it.
# one_tour.sh URL OUT make|tour USER CHARACTER CLASS TOUR
set -u
url=$1; out=$2; mode=$3; user=$4; char=$5; class=$6; tour=$7
mkdir -p "$out"
if [ "$mode" = "make" ]; then
  timeout 240 xvfb-run -a -s "-screen 0 1920x1080x24" godot --path /work/client --rendering-driver opengl3 --audio-driver Dummy \
    --windowed --resolution 1920x1080 -- --server="$url" --auto="$user:e2e-password:$char:$class" --look=0 \
    --report="$out/make_$class" --seconds=5 >"$out/make_$class.log" 2>&1
  echo "created $char the $class"
  exit 0
fi
timeout 400 xvfb-run -a -s "-screen 0 1920x1080x24" godot --path /work/client --rendering-driver opengl3 --audio-driver Dummy \
  --windowed --resolution 1920x1080 -- --server="$url" --auto="$user:e2e-password:$char:$class" --look=0 \
  --login=1 --report="$out/${tour}_$class" --tour="$tour" >"$out/${tour}_$class.log" 2>&1
code=$?
failed=0
[ $code -eq 0 ] || { echo "FAIL: $class $tour exited with $code"; failed=1; }
grep -q "^TOUR $tour:" "$out/${tour}_$class.log" || { echo "FAIL: $class $tour never finished"; failed=1; }
grep -q "CHECK FAIL" "$out/${tour}_$class.log" && { echo "FAIL: a check failed in $class $tour"; failed=1; }
grep -hE "^CHECK|^TOUR" "$out/${tour}_$class.log" | sort | uniq -c | sort -rn | head -20
[ $failed -eq 0 ] && echo "PASS: $class $tour"
exit $failed
