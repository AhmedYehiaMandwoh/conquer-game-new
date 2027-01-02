"""Several pictures on one sheet: sheet_of.py OUT.jpg COLUMNS WIDTH FILE..."""
import sys
from PIL import Image
out, n, w, files = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
im = [Image.open(f).convert("RGB") for f in files]
h = int(w * im[0].height / im[0].width)
s = Image.new("RGB", (n * w, -(-len(im) // n) * h))
for i, p in enumerate(im):
    s.paste(p.resize((w, h), Image.LANCZOS), (i % n * w, i // n * h))
s.save(out, quality=88)
