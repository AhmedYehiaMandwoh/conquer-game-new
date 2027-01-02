# faces.sh : the heroes' pictures for the corner of the screen, taken by the build in city3d_try (--faces), into assets/ui. Build again afterwards
cd /c/Work/GAME/prototype3d; source tools/turn.sh; B=C:/Work/GAME/builds/city3d_try
[ "$1" = keep ] || timeout 60 $B/TwinCity3D.exe --windowed --resolution 1280x720 --log-file $B/check/f.log -- --out=$B/check --faces >/dev/null 2>&1
python - <<'P'
from PIL import Image; import numpy as np
for k,x,y,s in (("monkey",250,232,400),("monkey_helmet",256,236,450),("trojan",225,240,400)):
    a=Image.open(f"../builds/city3d_try/check/face_{k}.png").convert("RGBA"); c=Image.new("RGBA",(s,s)); c.paste(a,(int(s/2-x),int(s/2-y))); q=np.asarray(c).astype(float)/255; q[...,:3]=q[...,:3]**1.3*.93
    Image.fromarray((q*255).astype(np.uint8)).resize((256,256),Image.LANCZOS).save(f"assets/ui/face_{k}.png")
P
