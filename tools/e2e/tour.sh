#!/bin/sh
# Plays the real client with real mouse and key events (client/scripts/tour.gd).
# Inside the Godot image, repository at /work, OUT_DIR must exist:
#   tour.sh ws://server:7777/ws OUT_DIR TOUR class look [existing user]
# RES=960x540 halves the pixels: the CI runner renders in software, and at 1920x1080 the
# client drops to a few frames a second, which is too slow to sample a short animation.
set -u
url=$1; out=$2; tour=$3; class=$4; look=$5; user=${6:-t$(date +%s | tail -c 7)$class}
tag=$out/${class}$look
res=${RES:-1920x1080}
timeout "${LIMIT:-150}" xvfb-run -a -s "-screen 0 ${res}x24" godot --path /work/client --rendering-driver opengl3 --audio-driver Dummy \
  --windowed --resolution "$res" -- --server="$url" --auto="$user:e2e-password:$user:$class" --look="$look" --report="$tag" --tour="$tour" ${6:+--login=1} >"$tag.log" 2>&1
echo "$class $tour exit $?"
grep -hE "CHECK FAIL|TOUR|SOUNDS|ERROR|WARNING" -A2 "$tag.log" | sort | uniq -c | sort -rn | head -30
