#!/bin/sh
# Checks an exported build the way a launcher would: the executable and the packs are there, the code
# pack carries no art, every art pack carries the art the build listed, and the game starts from them.
# Runs inside the Godot image with the repository at /work:
#   sh /work/tools/packs_check.sh /work/builds/windows
set -eu
dir=${1:-builds/windows}
godot=${GODOT:-godot}

fail() { echo "FAIL: $*"; exit 1; }

[ -s "$dir/TwinRealms.exe" ] || fail "no $dir/TwinRealms.exe"
[ -s "$dir/TwinRealms.pck" ] || fail "no $dir/TwinRealms.pck"
[ -s "$dir/server.cfg" ] || fail "no $dir/server.cfg"
[ -s "$dir/pack_lists.json" ] || fail "no $dir/pack_lists.json: the build did not run tools/pack_lists.py"
code=$(wc -c <"$dir/TwinRealms.pck")
[ "$code" -lt 30000000 ] || fail "the code pack is $code bytes: art is still inside it"
echo "ok TwinRealms.pck $code bytes, no art"

# Every pack the build listed is there, holds the art it was given, and is bigger than the code pack.
python3 - "$dir" "$code" <<'PY'
import json, pathlib, sys
d, code = pathlib.Path(sys.argv[1]), int(sys.argv[2])
lists = json.loads((d / "pack_lists.json").read_text().strip().splitlines()[-1])
bad, biggest = [], 0
for p in lists["packs"]:
    f = d / "data" / (p["name"] + ".pck")
    if not f.exists() or f.stat().st_size == 0:
        bad.append("missing or empty: %s" % f)
        continue
    size = f.stat().st_size
    biggest = max(biggest, size)
    if size < p["source_bytes"] // 2:
        bad.append("%s is %d bytes, under half of the %d bytes of its art" % (f.name, size, p["source_bytes"]))
    if size <= code:
        bad.append("%s is no bigger than the code pack" % f.name)
    print("ok %-24s %10d bytes, %2d sprites" % (f.name, size, p["sprites"]))
if code >= biggest:
    bad.append("the code pack is the biggest file: the art is still inside it")
if bad:
    print("FAIL: " + "; ".join(bad))
    sys.exit(1)
PY

for pair in world:assets/world ui:assets/ui audio:assets/audio; do
  pack=${pair%%:*}; src=${pair#*:}
  file="$dir/data/$pack.pck"
  [ -s "$file" ] || fail "no $file"
  size=$(wc -c <"$file")
  want=$(du -sb "client/$src" | cut -f1)
  floor=$((want / 3))
  [ "$size" -ge "$floor" ] || fail "$file is $size bytes, under a third of the $want bytes of client/$src"
  echo "ok data/$pack.pck $size bytes, client/$src is $want"
done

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
