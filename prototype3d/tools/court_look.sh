# pictures of Bellfall's new land, and its speed: court_look.sh   -> builds/city3d_try/check/court.jpg
cd /c/Work/GAME/prototype3d; bash tools/clean_build.sh || exit 1
B=../builds/city3d_try; C=C:/Work/GAME/builds/city3d_try/check
source tools/turn.sh
timeout 90 $B/TwinCity3D.exe --windowed --resolution 1280x720 --log-file $C/court.log -- --out=$C --court > /dev/null 2>&1
timeout 60 $B/TwinCity3D.exe --windowed --resolution 1280x720 --log-file $C/wbench.log -- --out=$C --warbench > /dev/null 2>&1
grep -hE 'ERROR|TOUR|BENCH|WAR ready' -A1 $B/check/court.log $B/check/wbench.log | grep -v '^--' | sort | uniq -c | head -40
cd $B/check; python $OLDPWD/../../prototype3d/tools/sheet_of.py court.jpg 3 760 court_{air,rim,pit,under,gallery,stairs,rope,way,row,row_air,wood,wood_air,seam,whole}.png 2>/dev/null || python /c/Work/GAME/prototype3d/tools/sheet_of.py court.jpg 3 760 court_{air,rim,pit,under,gallery,stairs,rope,way,row,row_air,wood,wood_air,seam,whole}.png; ls -la court.jpg
