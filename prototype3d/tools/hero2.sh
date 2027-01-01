# hero2.sh SIZE : assemble, paint, photograph. Run from prototype3d
source tools/turn.sh; MEM=6500m CPUS=12 bash tools/run_bl.sh hero2 hero2.py /work/prototype3d/assets/hero2 $1 2>&1 | grep -E "DONE|Error|region|line " | cut -c1-200
python tools/hero2_paint.py 2>&1 | grep -iE "error|hand |cloth|flat"
MEM=1900m CPUS=5 bash tools/run_bl.sh look2 hero2_look.py /work/prototype3d/shots/h2 .8 12 0:all:body 180:all:body 0:plain:body 180:plain:body 20:all:head 150:all:chest 0:all:waist 40:all:feet 2>&1 | grep -iE "error"
python tools/sheet.py shots/h2.png shots/h2_[0123].png; python tools/sheet.py shots/h2a.png shots/h2_[45].png;  python tools/sheet.py shots/h2b.png shots/h2_[67].png
MEM=1900m CPUS=5 bash tools/run_bl.sh look3 hero2_look.py /work/prototype3d/shots/h3 .8 16 180:all-cape:body 90:all:body 30:all:body:idle@0.5 30:all:wide:run@0.3 30:all:wide:attack3@0.35 30:all:wide:slam@0.5 2>&1 | grep -iE "error"
python tools/sheet.py shots/h3.png shots/h3_[012].png; python tools/sheet.py shots/h3a.png shots/h3_[345].png
MEM=1900m CPUS=5 bash tools/run_bl.sh look4 hero2_look.py /work/prototype3d/shots/h4 .7 12 90:all:face 60:all:face 180:all-cape:face 200:all:arm 90:all:feet 180:all-cape:arm 2>&1 | grep -i error; python tools/sheet.py shots/h4.png shots/h4_[012].png; python tools/sheet.py shots/h4a.png shots/h4_[345].png
