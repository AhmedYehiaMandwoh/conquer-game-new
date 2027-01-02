# hero_shots.sh : the hero in every dress, photographed in the build in city3d_try, on one sheet shots/h.png
cd /c/Work/GAME/prototype3d; source tools/turn.sh; B=C:/Work/GAME/builds/city3d_try; timeout 120 $B/TwinCity3D.exe --windowed --resolution 1280x720 --log-file $B/check/h.log -- --out=$B/check --hero >/dev/null 2>&1; grep -E "ERROR|rror:|failed" -A2 $B/check/h.log | head -20
python - "$@" <<'P'
from PIL import Image
import sys
n=sys.argv[1:] or ['front','side','back','face','run0','hand','crouch','prone','attack1','slam','one','two','full','full_back','nocape_back','plain_back','caperun0','caperun1','capecrouch','capeprone']
k=5; c=Image.new('RGB',(k*480,-(-len(n)//k)*660))
for i,q in enumerate(n):
    a=Image.open(f'C:/Work/GAME/builds/city3d_try/check/hero_{q}.png').convert('RGB'); w,h=a.size; c.paste(a.crop((int(w/2-h*.36),0,int(w/2+h*.36),h)).resize((475,655)),(i%k*480,i//k*660))
c.save('shots/h.png')
P
