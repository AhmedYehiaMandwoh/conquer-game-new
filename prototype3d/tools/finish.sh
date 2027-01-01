# finish.sh : full quality build, then close pictures of tail and hem
bash tools/hero2.sh 4096
MEM=1900m CPUS=5 bash tools/run_bl.sh look5 hero2_look.py /work/prototype3d/shots/h5 .8 16 180:plain:hem 150:plain:tail 180:all:tail 180:all-cape:tail 0:plain:waist 35:plain:wrist 2>&1 | grep -i error
python tools/sheet.py shots/h5.png shots/h5_[012].png; python tools/sheet.py shots/h5a.png shots/h5_[345].png
