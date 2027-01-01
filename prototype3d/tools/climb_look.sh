# climb_look.sh : a build in builds/city3d_try, then the climbing pictures
cd /c/Work/GAME/prototype3d; source tools/turn.sh; mkdir -p ../builds/city3d_try/check; export MSYS_NO_PATHCONV=1; B=../builds/city3d_try; M=$(mktemp)
docker run --rm --name tr-gdx --memory 4g -v C:/Work/GAME:/work mmorpg-godot:4.8 sh -c 'cd /work/prototype3d && godot --headless --path . --export-release Windows ../builds/city3d_try/TwinCity3D.exe 2>&1 | grep -E "ERROR|Parse" -A2 | head -20'
[ $B/TwinCity3D.pck -nt "$M" ] || { echo "BUILD FAILED"; exit 1; }
timeout 60 $B/TwinCity3D.exe --windowed --resolution 1920x1080 --log-file C:/Work/GAME/builds/city3d_try/check/climb.log -- --climb --pictures --out=C:/Work/GAME/builds/city3d_try/check >/dev/null 2>&1; grep -E "ERROR|TOUR" -A1 $B/check/climb.log | head
python - <<'P'
from PIL import Image
n=['back','side','front','reach','over1','over2','over3','over4','hand1','hand2','feet','ladder_hand','ladder_all','ladder_top']
c=Image.new('RGB',(2000,2240))
for i,k in enumerate(n):
    m=Image.open(f'../builds/city3d_try/check/climb_{k}.png').convert('RGB'); c.paste(m.crop((510,90,1410,1080)).resize((500,550)),(i%4*500,i//4*560))
c.save('shots/climb.png')
P
