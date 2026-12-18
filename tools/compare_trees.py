"""Reference sheet vs model, one image per tree, plus an overview of all of them.

Run after tools/build_trees.py (which renders each tree's LOD 0 from the front, side and top into
.superpowers/tree-build/<id>_view_*.png):
  python tools/compare_trees.py [ids...]

Reads the reference sheets from .superpowers/vehicle-ref/vegetation/<id>.webp and writes
.superpowers/tree-compare/<id>.png and .superpowers/tree-compare/_overview.png (all git-ignored).
"""
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REF = os.path.join(ROOT, ".superpowers", "vehicle-ref", "vegetation")
VIEWS = os.path.join(ROOT, ".superpowers", "tree-build")
OUT = os.path.join(ROOT, ".superpowers", "tree-compare")
BG = (214, 222, 230)  # close to the reference sheets' pale blue-grey
VIEW = 560


def model_row(tree_id):
    row = Image.new("RGB", (3 * VIEW, VIEW + 40), BG)
    draw = ImageDraw.Draw(row)
    with open(os.path.join(VIEWS, f"{tree_id}_view_scale.txt")) as f:
        across, height = (float(x) for x in f.read().split())
    for i, view in enumerate(("front", "side", "top")):
        img = Image.open(os.path.join(VIEWS, f"{tree_id}_view_{view}.png")).convert("RGBA").resize((VIEW, VIEW))
        row.paste(img, (i * VIEW, 0), img)
        draw.text((i * VIEW + VIEW // 2 - 30, VIEW + 12), f"{view.upper()} VIEW", fill=(40, 40, 40))
    draw.text((10, VIEW + 12), f"model LOD0, height {height:.1f} m, view {across:.1f} m across", fill=(40, 40, 40))
    return row


def compare(tree_id):
    ref = Image.open(os.path.join(REF, f"{tree_id}.webp")).convert("RGB")
    row = model_row(tree_id)
    ref = ref.resize((row.width, round(ref.height * row.width / ref.width)))
    sheet = Image.new("RGB", (row.width, ref.height + row.height + 40), BG)
    sheet.paste(ref, (0, 0))
    ImageDraw.Draw(sheet).text((10, ref.height + 12), f"{tree_id}: reference above, model below", fill=(20, 20, 20))
    sheet.paste(row, (0, ref.height + 40))
    os.makedirs(OUT, exist_ok=True)
    sheet.save(os.path.join(OUT, f"{tree_id}.png"))
    return ref, row


def main():
    ids = sys.argv[1:] or sorted(f[:-5] for f in os.listdir(REF) if f.endswith(".webp"))
    pairs = []
    for tree_id in ids:
        if not os.path.exists(os.path.join(VIEWS, f"{tree_id}_view_front.png")):
            print(f"skip {tree_id}: no model views")
            continue
        ref, row = compare(tree_id)
        pairs.append((tree_id, ref, row))
        print(f"wrote {tree_id}")
    # overview: per tree, the reference sheet and the model's front view side by side
    cell_h = 300
    lines = []
    for tree_id, ref, row in pairs:
        r = ref.resize((round(ref.width * cell_h / ref.height), cell_h))
        m = row.crop((0, 0, VIEW, VIEW)).resize((cell_h, cell_h))
        line = Image.new("RGB", (r.width + cell_h + 10, cell_h), BG)
        line.paste(r, (0, 0))
        line.paste(m, (r.width + 10, 0))
        lines.append(line)
    if lines:
        cols = 3
        w = max(l.width for l in lines)
        rows = (len(lines) + cols - 1) // cols
        over = Image.new("RGB", (cols * (w + 20), rows * (cell_h + 20)), BG)
        for i, l in enumerate(lines):
            over.paste(l, ((i % cols) * (w + 20), (i // cols) * (cell_h + 20)))
        over.save(os.path.join(OUT, "_overview.png"))


if __name__ == "__main__":
    main()
