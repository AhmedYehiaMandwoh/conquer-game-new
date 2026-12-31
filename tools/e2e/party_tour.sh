#!/bin/sh
# Plays a party of two through the real client, with real mouse and key events:
# invite and accept, party talk both ways, the lead handed over, the leader-only
# start of the trial, and the member who drops inside the arena.
# Usage (inside the Godot image, repository mounted at /work): party_tour.sh ws://server:7777/ws OUT_DIR
set -u
url=$1; out=$2; id=$(date +%s | tail -c 7)
mkdir "$out"  # must be new, so old results can never pass for new ones
lead="Plead$id"; join="Pjoin$id"
play() { # tag part character partner
  timeout 420 xvfb-run -a -s "-screen 0 1920x1080x24" godot --path /work/client --rendering-driver opengl3 --audio-driver Dummy \
    --windowed --resolution 1920x1080 -- --server="$url" --auto="p$1$id:e2e-password:$3:warrior" --look=0 \
    --report="$out/$1" --tour="party:$2" --partner="$4" --players=2
}
play lead lead "$lead" "$join" >"$out/lead.log" 2>&1 & p1=$!
play join join "$join" "$lead" >"$out/join.log" 2>&1 & p2=$!
failed=0
wait $p1 || failed=1
wait $p2 || failed=1
for side in lead join; do
  grep -q "^TOUR party:" "$out/$side.log" || { echo "FAIL: the $side client never finished its tour"; failed=1; }
  grep -q "CHECK FAIL" "$out/$side.log" && { echo "FAIL: the $side client reported a failed check"; failed=1; }
done
grep -hE "^TOUR|^CHECK|^TRIAL|^FRAMES" "$out"/lead.log "$out"/join.log | sort | uniq -c | sort -rn | head -40
grep -hE "ERROR|WARNING" "$out"/lead.log "$out"/join.log | sort | uniq -c | head -20 || true
[ $failed -eq 0 ] && echo "PASS: the party tour passed in both clients"
exit $failed
