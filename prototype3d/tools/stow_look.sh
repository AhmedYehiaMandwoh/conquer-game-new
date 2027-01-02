# stow_look.sh : builds the game and puts the weapon-on-his-back pictures of both heroes on one sheet, check/stow.jpg
cd /c/Work/GAME/prototype3d && bash tools/clean_build.sh || exit 1
cd ../builds/city3d_try; W=$(cygpath -m $PWD)/check
for w in monkey trojan; do mkdir -p check/st_$w; timeout 120 ./TwinCity3D.exe --windowed --resolution 1280x720 --log-file $W/st_$w.log -- --out=$W/st_$w --stow --who=$w >/dev/null 2>&1 & done; wait
grep -hE 'TOUR|CHECK FAIL|ERROR' check/st_monkey.log check/st_trojan.log
python - "$W" <<'P'
import sys
from PIL import Image
o=Image.new('RGB',(640*4,480*2))
for r,d in enumerate(['monkey','trojan']):
    for k,f in enumerate(['crouch','crouch_hand','run0','walk']):
        im=Image.open(f'{sys.argv[1]}/st_{d}/sw_{f}.png').convert('RGB'); w,h=im.size
        o.paste(im.crop((w//4,h//8,w*3//4,h*7//8)).resize((640,480)),(k*640,r*480))
o.save(sys.argv[1]+'/stow.jpg',quality=88)
P
