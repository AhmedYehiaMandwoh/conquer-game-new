#!/bin/sh
# Checks an exported build the way a launcher would: the executable and the packs are there, the
# code pack carries no art, each art pack carries its art, and the game starts from them.
# Runs inside the Godot image with the repository at /work:
#   sh /work/tools/packs_check.sh /work/builds/windows
set -eu
dir=${1:-builds/windows}
godot=${GODOT:-godot}

fail() { echo "FAIL: $*"; exit 1; }

[ -s "$dir/TwinRealms.exe" ] || fail "no $dir/TwinRealms.exe"
[ -s "$dir/TwinRealms.pck" ] || fail "no $dir/TwinRealms.pck"
[ -s "$dir/server.cfg" ] || fail "no $dir/server.cfg"
code=$(wc -c <"$dir/TwinRealms.pck")
[ "$code" -lt 30000000 ] || fail "the code pack is $code bytes: art is still inside it"

biggest=0
for pair in characters:assets/characters world:assets/world ui:assets/ui audio:assets/audio; do
  pack=${pair%%:*}; src=${pair#*:}
  file="$dir/data/$pack.pck"
  [ -s "$file" ] || fail "no $file"
  size=$(wc -c <"$file")
  want=$(du -sb "client/$src" | cut -f1)
  floor=$((want / 3))
  [ "$size" -ge "$floor" ] || fail "$file is $size bytes, under a third of the $want bytes of client/$src"
  [ "$size" -gt "$code" ] || fail "$file is no bigger than the code pack: it holds the wrong art"
  [ "$size" -gt "$biggest" ] && biggest=$size
  echo "ok data/$pack.pck $size bytes, client/$src is $want"
done
[ "$code" -lt "$biggest" ] || fail "the code pack is the biggest file: the art is still inside it"
echo "ok TwinRealms.pck $code bytes, no art"

# The game itself: mount the packs from beside the code pack and let the login screen ask for its art.
# Run it from the build folder, so res:// comes from the pack and not from a project lying around.
log=$(mktemp)
root=$(pwd)
cd "$(cd "$dir" && pwd)"
"$godot" --headless --main-pack TwinRealms.pck --quit -- --packs=. >"$log" 2>&1 || true
cd "$root"
if grep -qE "Resource file not found|packs missing beside|would not mount" "$log"; then
  grep -E "Resource file not found|packs missing beside|would not mount" "$log" | head -10
  fail "the game did not find the art in its packs"
fi
echo "ok the game started from the packs in $dir"
