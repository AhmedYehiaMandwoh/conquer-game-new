# export from the drawing, read into Godot, build for Windows, pictures and speed, each after its turn. war_all.sh [x|b|s ...]
cd /c/Work/GAME/prototype3d; T=tools/turn.sh
case " $* " in *" x "*) source $T; MEM=6g CPUS=10 bash tools/run_bl.sh war export_war.py 100 1 none | tail -1;; esac
case " $* " in *" b "*) source $T; bash tools/war_build.sh 2>&1 | grep -v "savepack" | tail -8;; esac
case " $* " in *" s "*) bash tools/war_shots.sh;; esac
echo "ALL done"
