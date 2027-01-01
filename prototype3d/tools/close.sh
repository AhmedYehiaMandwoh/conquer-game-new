# close.sh LOG JOB... : closes the holes of converted pieces, on the processor only
export MSYS_NO_PATHCONV=1
l=$1; shift
docker run --rm --name close-$l --network none --memory ${MEM:-2400m} --cpus ${CPUS:-4} -v C:/Work/GAME/prototype3d:/p mmorpg-triposg python /p/tools/ai/close.py "$@" > tools/close_$l.log 2>&1; grep -E "CLOSED|rror" tools/close_$l.log
