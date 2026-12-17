"""Contact sheet of the hero renders of build_props_int_signals.py (run with the normal Python, needs PIL):
python tools/int_signals_sheet.py  ->  .superpowers/vehicle-work/props/int_signals_sheet.png (git-excluded)."""
import os
import re

from PIL import Image, ImageDraw

WORK = os.path.join(".superpowers", "vehicle-work", "props")
src = open(os.path.join("tools", "build_props_int_signals.py"), encoding="utf8").read()
MODELS = re.findall(r'"(\w+)": (?:\w+|lambda)', src.split("MODELS = {")[1].split("}")[0])
MODELS += re.findall(r'"(\w+)": ', open(os.path.join("tools", "build_props_int_church.py"), encoding="utf8").read().split("MODELS = {")[1].split("}")[0])
names = list(dict.fromkeys(m for m in MODELS if os.path.exists(os.path.join(WORK, m + "_hero.png"))))
cell, cols = 380, 5
rows = (len(names) + cols - 1) // cols
sheet = Image.new("RGB", (cols * cell, rows * (cell + 22)), (30, 32, 36))
d = ImageDraw.Draw(sheet)
for i, n in enumerate(names):
    im = Image.open(os.path.join(WORK, n + "_hero.png")).convert("RGB").resize((cell, cell), Image.LANCZOS)
    x, y = (i % cols) * cell, (i // cols) * (cell + 22)
    sheet.paste(im, (x, y + 22))
    d.text((x + 6, y + 5), n, fill=(230, 230, 230))
sheet.save(os.path.join(WORK, "int_signals_sheet.png"))
print("sheet", len(names), "tiles")
