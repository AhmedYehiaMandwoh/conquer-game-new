"""Writes the names of the places on the picture of the whole war map."""
import json
from PIL import Image, ImageDraw, ImageFont
a = Image.open("shots/war_over.png").convert("RGB")
d = ImageDraw.Draw(a, "RGBA")
f = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", 27)
for n, (x, y) in json.load(open("shots/war_names.json")).items():
    x, y = x * 1920, y * 1080 - 34
    w = d.textlength(n, font=f) / 2 + 16
    d.rounded_rectangle((x - w, y - 21, x + w, y + 21), 8, fill=(16, 12, 10, 205), outline=(212, 168, 82, 255), width=2)
    d.text((x, y), n, font=f, fill=(244, 217, 138), anchor="mm")
    d.line((x, y + 22, x, y + 44), fill=(212, 168, 82, 255), width=3)
a.save("../builds/war_map/war_map_names.jpg", quality=94)
