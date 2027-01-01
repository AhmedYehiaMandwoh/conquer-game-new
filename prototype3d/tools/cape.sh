bash tools/fresh.sh | grep -A2 "ERROR\|FAILED\|Parse"; [ ${PIPESTATUS[0]} = 0 ] || exit 1
B=/c/Work/GAME/builds/city3d_new
timeout 100 "$B/TwinCity3D.exe" --windowed --resolution 1280x720 --log-file "C:/Work/GAME/builds/city3d_new/check/cape.log" -- --out=C:/Work/GAME/builds/city3d_new/check --cape >/dev/null 2>&1
grep -E "CAPE|  STOPPED|ERROR|TOUR" $B/check/cape.log
