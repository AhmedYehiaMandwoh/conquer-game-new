#!/bin/sh
# Exports the Windows client. Runs inside the Godot image with the repository at /work.
set -eu
cd /work/client
godot --headless --import >/tmp/import.log 2>&1 || true
if grep -E "SCRIPT ERROR|Parse Error" -A2 /tmp/import.log; then exit 1; fi
kind=${1:-release}; dir=/work/builds/windows$([ "$kind" = debug ] && echo -debug || true)
mkdir -p "$dir"
godot --headless --export-"$kind" Windows "$dir/TwinRealms.exe" 2>&1 | grep -vE '^\s*$|\[ *[0-9]+%|DONE' | tee /tmp/export.log
if grep -q "ERROR" /tmp/export.log; then exit 1; fi
test -s "$dir/TwinRealms.exe"
# The art, in packs of its own beside the executable: an update replaces one pack, not the whole game.
mkdir -p "$dir/data"
awk -F'"' '/^name=/{n=$2} /^export_path="data\//{print n, $2}' export_presets.cfg |
while read -r pack out; do
  godot --headless --export-pack "$pack" "$dir/$out" 2>&1 | grep -vE '^\s*$|\[ *[0-9]+%|DONE' | tee /tmp/pack.log
  if grep -q "ERROR" /tmp/pack.log; then exit 1; fi
  test -s "$dir/$out"
  echo "pack $out $(wc -c <"$dir/$out") bytes"
done
test -s "$dir/TwinRealms.pck"
cp server.cfg "$dir/server.cfg"
