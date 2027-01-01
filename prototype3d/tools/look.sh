# export, photograph on the real card, one sheet. look.sh
tasklist | grep -qiE "twinrealms|twincity3d" && { echo "his game is open: not now"; exit 1; }
cd /c/Work/GAME/prototype3d; [ "$FRESH" = no ] || bash tools/fresh.sh | grep -A2 "ERROR\|FAILED"; [ ${PIPESTATUS[0]} = 0 ] || exit 1
B=/c/Work/GAME/builds/city3d_new; timeout 90 "$B/TwinCity3D.exe" --windowed --resolution 1280x720 --log-file "C:/Work/GAME/builds/city3d_new/check/run.log" -- --out=C:/Work/GAME/builds/city3d_new/check --hero >/dev/null 2>&1
grep -E "ERROR|failed|TOUR" $B/check/run.log
python - <<'P'
from PIL import Image
n=['front','three','side','back','face','run0','run1','hand','crouch','prone','attack1','jab','sweep','slam','awning','glow','nocape','nocape_back','plain','plain_back']
c=Image.new('RGB',(2000,3500))
for i,k in enumerate(n):
    a=Image.open(f'C:/Work/GAME/builds/city3d_new/check/hero_{k}.png').convert('RGB'); w,h=a.size; k_=h*500/700/2; a=a.crop((int(w/2-k_),0,int(w/2+k_),h)).resize((500,700),Image.LANCZOS); c.paste(a,(i%4*500,i//4*700))
c.save('C:/Work/GAME/prototype3d/shots/h.png')
P
