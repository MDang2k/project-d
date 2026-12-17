"""Contact sheet of the interior props (run with a normal Python that has PIL): tiles every hero render of the ids that
build_props_int_shop.py builds into .superpowers/vehicle-work/props/int_shop_sheet.png. Usage: python tools/int_shop_sheet.py [tag]
(tag = hero | hero2 | front | left | top, default hero)."""
import os
import re
import sys

from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
WORK = os.path.join(ROOT, ".superpowers", "vehicle-work", "props")
SRC = open(os.path.join(ROOT, "tools", "build_props_int_shop.py"), encoding="utf8").read() + \
    open(os.path.join(ROOT, "tools", "build_props_int_workshop.py"), encoding="utf8").read()
tag = sys.argv[1] if len(sys.argv) > 1 else "hero"
ids = re.findall(r'^\s+"([a-z_]+)": \(', SRC, re.M)
ids = [i for i in dict.fromkeys(ids) if os.path.exists(os.path.join(WORK, f"{i}_{tag}.png"))]
T, cols = 360, 5
rows = (len(ids) + cols - 1) // cols
sheet = Image.new("RGB", (cols * T, rows * (T + 22)), (30, 32, 36))
d = ImageDraw.Draw(sheet)
for n, i in enumerate(ids):
    im = Image.open(os.path.join(WORK, f"{i}_{tag}.png")).convert("RGB").resize((T, T))
    x, y = (n % cols) * T, (n // cols) * (T + 22)
    sheet.paste(im, (x, y + 22))
    d.text((x + 6, y + 5), i, fill=(230, 230, 230))
out = os.path.join(WORK, "int_shop_sheet.png" if tag == "hero" else f"int_shop_sheet_{tag}.png")
sheet.save(out)
print(out, len(ids), "tiles")
