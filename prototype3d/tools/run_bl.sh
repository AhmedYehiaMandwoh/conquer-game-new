# run_bl.sh NAME SCRIPT ARGS...
export MSYS_NO_PATHCONV=1
n=$1; s=$2; shift 2
docker run --rm --name tr-$n --memory ${MEM:-3g} --cpus ${CPUS:-6} --gpus all -v mmorpg-assets:/assets -v C:/Work/GAME:/work mmorpg-blender:5.3 blender -b --python-exit-code 1 --python /work/prototype3d/tools/$s -- "$@" > /c/Work/GAME/prototype3d/tools/$n.log 2>&1 || tail -20 /c/Work/GAME/prototype3d/tools/$n.log
grep -E "^OBJ|^DONE|^INFO:|^WHO" /c/Work/GAME/prototype3d/tools/$n.log
