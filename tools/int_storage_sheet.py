"""Tiles the hero renders of the interior storage props into one labelled contact sheet (plain python, needs PIL):
python tools/int_storage_sheet.py [view ...]   (view = hero, hero2, front, left, top; default hero, front, left)"""
import glob
import os
import sys

from PIL import Image, ImageDraw

WORK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".superpowers", "vehicle-work", "props")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main(views):
    names = []
    for mod in ("int_storage_e1", "int_storage_e2"):
        names += [l.split('"')[1] for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), mod + ".py"), encoding="utf8")
                  if l.startswith('    "') and "lambda" in l or (l.startswith('    "') and l.rstrip().endswith(","))]
    names = [n for n in dict.fromkeys(names) if os.path.exists(os.path.join(WORK, n + "_hero.png"))]
    cell, cols = 300, 4
    for view in views:
        rows = -(-len(names) // cols)
        sheet = Image.new("RGB", (cols * cell, rows * (cell + 20)), (140, 153, 168))
        d = ImageDraw.Draw(sheet)
        for i, n in enumerate(names):
            im = Image.open(os.path.join(WORK, f"{n}_{view}.png")).convert("RGB").resize((cell, cell))
            x, y = (i % cols) * cell, (i // cols) * (cell + 20)
            sheet.paste(im, (x, y + 20))
            d.text((x + 6, y + 4), n, fill=(255, 255, 255))
        out = os.path.join(WORK, "int_storage_sheet.png" if view == "hero" else f"int_storage_sheet_{view}.png")
        sheet.save(out)
        print("wrote", out, len(names), "tiles")


if __name__ == "__main__":
    main(sys.argv[1:] or ["hero", "front"])
