#!/bin/bash
# Host helper: renders large test stills of the named characters in parallel.
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/../.." || exit 1
root=$(cygpath -m "$PWD" 2>/dev/null || pwd)
mkdir -p builds/char
for c in "$@"; do
  docker run --rm --gpus all -v mmorpg-assets:/assets -v "$root:/work" mmorpg-blender:5.3 \
    blender -b --python-exit-code 1 --python /work/tools/characters/still.py -- "$c" /work/builds/char > "builds/char/$c.log" 2>&1 &
done
wait
for c in "$@"; do grep -hE "^(Traceback|[A-Za-z]*Error)|File \"/work" -A2 "builds/char/$c.log" | head -20; done
python - "$@" <<'P'
from PIL import Image
import sys
fs=[f'builds/char/{c}_{y}.png' for c in sys.argv[1:] for y in (25,205)]
o=Image.new('RGB',(640*len(fs),900),'#6d675f')
for i,f in enumerate(fs):
    try: a=Image.open(f)
    except Exception: continue
    a=a.crop((130,0,770,900)); o.paste(a,(i*640,0),a)
o.save('builds/char/still.png')
P
