export MSYS_NO_PATHCONV=1
tasklist | grep -qi twinrealms && { echo "his game is open: not now"; exit 1; }
docker run --rm --name tr-shape --network none --gpus all --memory 6500m --cpus 8 -v mmorpg-ai:/w:ro -v D:/Work/GAME/prototype3d:/p mmorpg-triposg python /p/tools/ai/make.py "$@" 2>&1 | grep -vE "^\s*$|Warning|warn" | tail -60
