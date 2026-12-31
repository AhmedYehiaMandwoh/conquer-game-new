#!/bin/sh
# Runs two real game clients against a real server and checks that each sees the other move.
# It runs at half resolution: two clients at 1920x1080 on a runner with no GPU drop frames,
# and a dropped frame is not a desync.
# Usage (inside the Godot image, repository mounted at /work): two_clients.sh ws://server:7777/ws OUT_DIR
set -eu
url=$1; out=$2; id=$(date +%s | tail -c 7)
mkdir "$out"  # must be new, so old results can never pass for new ones
play() { # tag class x,y
  timeout 60 xvfb-run -a -s "-screen 0 960x540x24" godot --path /work/client --rendering-driver opengl3 --audio-driver Dummy \
    --windowed --resolution 960x540 -- --server="$url" --auto="e2e_$1$id:e2e-password:Hero$1$id:$2" --walk="$3" --report="$out/$1" --seconds=9 --players=2 --look="$4" >"$out/$1.log" 2>&1
}
play a warrior 28.5,41.5 0 & p1=$!
play b warrior 41.5,43.5 1 & p2=$!
wait $p1 || echo "client a exited with $?"
wait $p2 || echo "client b exited with $?"
grep -hE "ERROR|WARNING" "$out"/a.log "$out"/b.log | sort | uniq -c | head -20 || true
python3 -I /work/tools/e2e/check.py "$out"
