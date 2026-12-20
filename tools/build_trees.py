"""Builds the deciduous trees of the terrain and vegetation spec (docs/superpowers/specs/maps/terrain-vegetation-design.md s7)
with the method of tools/tree_cards.py: one closed bark mesh for trunk and branches, and bent cards with pictures of leafy branches.
Entries with "plant" (bushes, hedges, saplings, thicket, log) come from tools/small_plants.py. Only snag_01 (no "limb_arc": a broken, hollow trunk without leaves) is built from separate tubes here.

Run headless from the repo root:
  blender -b --factory-startup -P tools/build_trees.py -- birch_01 [more ids | all] [--no-atlas] [--no-preview] [--draft] [--cpu]

Work on a tree with --draft: only LOD 0 (summer; <id>_autumn drafts the autumn version), rendered from three sides for tools/compare_trees.py. It paints
textures only where they are missing and changes nothing else under assets/. When the designer has approved the shape, build in
full once and import into Godot; a tree alone needs no test, speed or screenshot runs there (designer).

Writes per family: assets/textures/vegetation/<atlas>_{summer,autumn}_albedo.png, <atlas>_normal.png, <bark>_bark_{albedo,normal}.png;
per tree: assets/models/props/vegetation/<id>.glb (and <id>_autumn.glb where the tree has an autumn version);
assets/source/props/vegetation/<id>_preview.png and the family .blend. Reference sheets: .superpowers/vehicle-ref/vegetation/.
"""
import bpy, bmesh, math, os, sys, random, zlib
import numpy as np
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.modules.setdefault("build_trees", sys.modules[__name__])  # run as a script, this module is __main__; tree_cards.py imports it by name

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEX = os.path.join(ROOT, "assets", "textures", "vegetation")
OUT = os.path.join(ROOT, "assets", "models", "props", "vegetation")
SRC = os.path.join(ROOT, "assets", "source", "props", "vegetation")
TMP = os.path.join(ROOT, ".superpowers", "tree-build")
# LOD 3 is an impostor: two crossed quads showing the whole tree rendered from the front and the side.
# Wind data for leaf_cards.gdshader rides in a second UV map ("Wind", TEXCOORD_1): u = the leaf group's random phase (0-1),
# v = its height as a share of the tree (0 ground, 1 top). glTF flips v, so Godot reads 1 - share; meshes without
# the map (bark) read 1 there, which the shader also takes as "ground, no sway".
IMPOSTOR_RES = 1024  # pixels per view; the texture is two views side by side
FADE_START, FADE_END = 0.15, 0.6  # Blender preview of leaf_cards.gdshader's fade_start / fade_end (keep them equal)


def stable(name):
    return zlib.crc32(name.encode()) % 100000


def vcol(hexstr):
    """Vertex colour value: byte colour layers store sRGB, so they take the hex as is (lin() here darkened twice)."""
    return [int(hexstr[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def lin(hexstr):
    c = [int(hexstr[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]


# ---------------------------------------------------------------- species and trees

# Clump styles: round (outward and up), droop (birch: twigs hang at the ends), hang (willow curtains), column (poplar).
ATLASES = {
    # style "branch" (tree_cards.py): pictures of whole small branches, for bent cards
    "birch_branch": dict(kinds=("fan", "fan", "hang", "arch"), summer=["8DB446", "7BA03A", "A3C655", "6C9036", "97BC4C"], odd_leaf="B79A48",
                         autumn=["E8C040", "F2D054", "D8A830", "C8962E"], autumn_keep=0.75, twig="4E4036", twig_young="7A6248"),
    "apple_branch": dict(kinds=("fan",) * 4, outline="oval", leaf=(.098, .50), step=.95,
                         summer=["5C7C36", "4C6A2E", "6E8E42", "40592A", "63843A"], odd_leaf="9A8A3C",
                         autumn=["8A5A2A", "A36A2C", "7A4E26", "B07A38"], autumn_keep=0.5, twig="453A31", twig_young="5E5042",
                         fruit=["B9A23C", "B5552E", "A8A040"], fruit_n=3),
    "pear_branch": dict(kinds=("fan",) * 4, outline="oval", leaf=(.088, .56), step=.95,
                        summer=["4E6E32", "41602B", "5E7E3A", "385226", "567636"], odd_leaf="94803A",
                        autumn=["8E3A24", "A8522A", "B86A30", "7A3424"], autumn_keep=0.5, twig="40362E", twig_young="584A3E",
                        fruit=["B4A640", "A8983A", "B8783A"], fruit_n=2),
    "poplar_branch": dict(kinds=("fan",) * 4, outline="poplar", leaf=(.066, .88), spread=.55, side=.78,
                          summer=["4C6C34", "58783A", "40602E", "668844", "507038"], odd_leaf="A09A40",
                          autumn=["D8B43C", "E2C24E", "C89E30", "B48A2E"], autumn_keep=0.7, twig="4E443B", twig_young="665A4C"),
    "willow_branch": dict(kinds=("hang", "hang", "arch", "arch"), outline="willow", leaf=(.080, .19), strands=17, fall=.6,
                          summer=["A9C274", "98B264", "B9CE88", "88A458", "B0C87C"], odd_leaf="C4B458",
                          autumn=["C8B040", "D4BC52", "B89E36", "A88E34"], autumn_keep=0.7, twig="6A5E40", twig_young="8A8A50"),
    # "berries" only in the last picture, so a plant without them leaves that picture out ("pictures")
    "hazel_branch": dict(kinds=("fan",) * 4, outline="oval", leaf=(.150, .70), step=1.45,
                         summer=["7C9C4C", "6C8C42", "8CAC58", "5E7C3A", "84A452"], odd_leaf="A89A48",
                         autumn=["C8A844", "B88C38", "D4B850", "A0702E"], autumn_keep=0.72, twig="5E4C3C", twig_young="7A6248",
                         berries=(1, 30, .034, ["2E2638", "3C3048", "241E2C"], ["2E2638", "3C3048", "241E2C"])),
    "hawthorn_branch": dict(kinds=("fan",) * 4, outline="birch", leaf=(.125, .80), step=1.2,
                            summer=["5E7E3C", "507034", "6E8E48", "44602C", "668644"], odd_leaf="94883E",
                            autumn=["B07A3A", "9A6430", "C08E44", "84522A"], autumn_keep=0.74, twig="4A3E34", twig_young="66543F",
                            berries=(1, 30, .030, ["E8E2C4", "DAD2AC", "F0ECD8"], ["A82A24", "8E201E", "C03A2C"])),
    "spruce_branch": dict(kinds=("fan",) * 4, needles=True, leaf=(.060, .20), summer=["5C824C", "4E7542", "6B925A", "44673B"], tip="8FB26C",
                          autumn=None, twig="6A5038"),
    "dying_beech_branch": dict(kinds=("fan",) * 4, outline="oval", leaf=(.095, .62), step=1.15,
                               summer=["C2762E", "A85E2A", "D08A3A", "8E4E26"], odd_leaf="D8A050", autumn=None, twig="7E7A72", twig_young="8E8B84"),
}

# Bark kinds: birch (non-tiling: white with black marks, dark base), furrowed (tiling), dead (pale grey wood), or an existing texture.
BARKS = {
    "birch": dict(kind="birch"),
    "fruit": dict(kind="furrowed", dark="3A322B", light="6A5E52", cells=(14, 3), tile=1.6),
    "poplar": dict(kind="furrowed", dark="4A453E", light="7E776C", cells=(18, 4), tile=2.0),
    "willow": dict(kind="furrowed", dark="3E372F", light="72685A", cells=(12, 3), tile=2.0),
    "bush": dict(kind="furrowed", dark="5A4636", light="8C7258", cells=(10, 2), tile=.6),
    "spruce": dict(kind="furrowed", dark="4A382A", light="7C624A", cells=(22, 5), tile=.8),
    "soil": dict(kind="furrowed", dark="3A2A1E", light="6A5038", cells=(9, 9), tile=1.2),
    "log": dict(kind="log"),
    "deadwood": dict(kind="dead", tile=2.5),
    "beech": dict(kind="existing", tile=2.0),
    "grey_beech": dict(kind="furrowed", dark="7A7770", light="A8A59C", cells=(5, 2), tile=2.5),  # smooth, pale, dying
    "oak": dict(kind="existing", tile=2.0),
}

# Trees. Lengths in metres. trunk: (height or fork height, base radius); limbs: whorl (fork) or along (monopodial).
TREES = {
    # profile: (share of the height, trunk radius in metres) measured on the reference sheet, scaled by thickness; the trunk's r is
    # only the collision's. limb_len: shortest, and what the lowest limb adds; limb_arc: elevation at the trunk and at the tip.
    "birch_01": dict(family="birches", atlas="birch_branch", bark="birch", seed=11, crown_seed=77, autumn=True,
                     trunks=[dict(h=15.5, r=0.33, lean=(0.02, 0.0), flare=1.4)], mode="along",
                     profile=[(0, .60), (.016, .53), (.047, .43), (.094, .36), (.14, .33), (.28, .30), (.37, .27), (.49, .21),
                              (.57, .18), (.66, .14), (.76, .11), (.85, .06), (1, .02)], thickness=0.9,
                     crown_base=0.27, limbs=14, limb_len=(1.4, 3.9), limb_arc=(50, -48)),
    # stems: (height, sideways, radius) up each trunk, in an upright plane turned by "turn" degrees so front and side both show the V
    "birch_02": dict(family="birches", atlas="birch_branch", bark="birch", seed=23, crown_seed=41, autumn=True,
                     trunks=[dict(h=13.3, r=0.36)], turn=40,
                     stems=[[(0, 0, .68), (.2, 0, .59), (.4, 0, .54), (.86, 0, .47), (1.76, 0, .40), (2.45, 0, .38), (3.05, -.22, .23),
                             (3.56, -.40, .21), (4.46, -.74, .21), (5.8, -.96, .19), (7.6, -1.16, .155), (8.96, -1.20, .12),
                             (10.8, -1.20, .08), (12.1, -1.24, .05), (13.3, -1.44, .02)],
                            [(2.45, 0, .38), (3.05, .45, .22), (3.56, .59, .20), (4.46, .84, .20), (5.8, .96, .17), (7.16, 1.22, .14),
                             (8.96, 1.49, .09), (10.8, 1.69, .06), (12.3, 1.88, .02)]], thickness=0.9,
                     dead=[(0, 4.1, 10, 1.8), (0, 4.95, 165, 1.3), (1, 3.8, -15, 1.3), (1, 4.55, 170, .9)],
                     crown_base=0.43, limbs=10, limb_len=(1.1, 1.9), limb_arc=(52, -12), card=1.9, droop=2),
    "fruit_tree_01": dict(family="fruit_trees", atlas="apple_branch", bark="fruit", seed=31, crown_seed=5, autumn=True,
                          trunks=[dict(h=6.6, r=0.36)], turn=[185, -10, 95],
                          stems=[[(0, 0, .80), (.2, 0, .60), (.5, 0, .46), (1.15, 0, .40), (1.75, 0, .38), (2.05, 0, .37), (2.6, .38, .20),
                                  (3.4, .62, .18), (4.3, .66, .14), (5.2, .55, .08), (6.5, .3, .02)],
                                 [(2.05, 0, .37), (2.6, .44, .19), (3.3, 1.05, .17), (4.2, 1.45, .12), (5.1, 1.65, .07), (5.9, 1.8, .02)],
                                 [(2.05, 0, .37), (2.6, .42, .18), (3.4, .95, .16), (4.3, 1.25, .11), (5.2, 1.4, .07), (6.1, 1.5, .02)]],
                          crown_base=0.47, limbs=6, limb_len=(1.1, 1.8), limb_arc=(34, 4), card=1.75, site_gap=1.1, leaders=(.8, .9, .985),
                          lowest=2.3, shoots=8),
    "fruit_tree_02": dict(family="fruit_trees", atlas="pear_branch", bark="fruit", seed=37, crown_seed=8, autumn=True,
                          trunks=[dict(h=9.6, r=0.33)],
                          stems=[[(0, 0, .72), (.25, 0, .52), (.6, 0, .42), (1.5, .02, .37), (2.6, 0, .35), (3.4, -.05, .28), (4.4, -.2, .22),
                                  (5.9, -.2, .14), (7.4, -.1, .09), (9.5, 0, .02)]],
                          dead=[(0, 2.55, 0, 2.5, 34, -78, .09, .012)],
                          crown_base=0.35, limbs=14, limb_len=(.8, 2.5), limb_arc=(38, 8), card=1.65, site_gap=1.2, leaders=(.8, .9, .985),
                          lowest=2.6, shoots=7),
    "poplar_01": dict(family="poplars", atlas="poplar_branch", bark="poplar", seed=41, crown_seed=12, autumn=True,
                      trunks=[dict(h=26.3, r=0.53)],
                      stems=[[(0, 0, .85), (.3, 0, .70), (1.0, 0, .60), (3.0, 0, .54), (8.9, .05, .34), (13.7, 0, .22), (18.4, -.05, .13),
                              (23.2, 0, .06), (26.3, 0, .02)]],
                      crown_base=0.115, limbs=24, limb_len=(1.0, 4.8), limb_arc=(46, 74), taper=.65, limb_share=.27, forks=1, card=3.1, site_gap=2.2, cards=4,
                      splay=.6, upward=.7, leaders=(.86, .92, .985)),
    "willow_01": dict(family="willows", atlas="willow_branch", bark="willow", seed=53, crown_seed=19, autumn=True,
                      trunks=[dict(h=10.6, r=0.56)], turn=[282, -8, 196, 92],
                      stems=[[(0, 0, 1.35), (.25, 0, .98), (.7, .03, .72), (1.6, .12, .57), (2.8, .12, .50), (3.6, 0, .47), (4.5, .28, .32),
                              (5.6, .42, .27), (6.7, .35, .20), (8.2, .2, .15), (9.8, .1, .09), (11.5, 0, .02)],
                             [(3.6, 0, .47), (4.4, 1.0, .24), (5.1, 1.8, .20), (6.0, 2.5, .15), (7.1, 3.0, .10), (8.4, 3.3, .03)],
                             [(3.6, 0, .47), (4.4, .85, .23), (5.3, 1.55, .19), (6.3, 2.15, .14), (7.4, 2.7, .09), (8.6, 3.0, .03)],
                             [(3.6, 0, .47), (4.4, .80, .22), (5.5, 1.35, .18), (6.8, 1.85, .13), (8.2, 2.3, .08), (9.4, 2.5, .03)]],
                      dead=[(0, 2.1, 76, 2.1, 50, 46, .17, .12)],
                      crown_base=0.60, limbs=[6, 3, 3, 3], limb_len=(1.7, 1.5), limb_arc=(40, 14), forks=1, card=2.9, low_card=1.5, cards=6, droop=3,
                      extra=[(1, 4.9, 15, 2.5, 22, 0, .12), (2, 5.0, -15, 2.4, 24, 0, .12), (3, 5.1, 10, 2.4, 24, 0, .12)], site_gap=2.0,
                      leaves_from=(.95, .95), leaders=(.995,), hang_over=.30, lowest=1.2, far_cards=(1, 1.1)),
    "snag_01": dict(family="dead_trees", atlas=None, bark="deadwood", seed=61, autumn=False,
                    trunks=[dict(h=8.5, r=0.75, tip_r=0.55, lean=(0.03, 0.02), broken=True, flare=1.5)], mode="along",
                    crown_base=0.38, limbs=8, limb_len=3.6, limb_angle=55, limb_up=0.06, shape="round", twigs=3, twig_len=1.4,
                    twig_droop=0.02, mesh_twigs=True, fungi=6, limb_r=0.35),
    "tree_dying_01": dict(family="dead_trees", atlas="dying_beech_branch", bark="grey_beech", seed=71, crown_seed=3, autumn=False,
                          trunks=[dict(h=16.3, r=0.50)], turn=[188, 6],
                          stems=[[(0, 0, .95), (.3, 0, .74), (.8, 0, .60), (2.5, 0, .54), (5.2, 0, .49), (7.4, 0, .46), (8.9, 0, .42), (9.7, .32, .28),
                                  (11.3, .52, .20), (12.85, .66, .14), (14.4, .58, .08), (16.3, .7, .02)],
                                 [(8.9, 0, .42), (9.7, .36, .27), (11.3, .68, .19), (12.85, .9, .13), (14.4, 1.05, .07), (15.4, 1.1, .02)]],
                          extra=[(0, 6.4, 0, 4.8, 42, 26, .20), (0, 7.6, 178, 4.4, 38, 22, .19)],
                          crown_base=0.64, limbs=8, limb_len=(1.7, 2.6), limb_arc=(42, 40), limb_segs=6, forks=3, fork_turn=1.35, twigs=True, wild=2.6,
                          card=2.0, site_gap=1.35, leaders=(.88, .985), leafy=(1, .2), bark_tris=5500),
    "tree_dying_02": dict(family="dead_trees", atlas=None, bark="oak", seed=83, crown_seed=0, autumn=False,
                          trunks=[dict(h=11.2, r=0.83)], turn=[170, -8, 196, -22, 95, 268],
                          stems=[[(0, 0, 1.40), (.3, 0, 1.12), (.8, 0, .95), (2.0, 0, .84), (3.1, 0, .84), (4.7, .62, .42), (6.2, 1.15, .32),
                                  (7.5, 1.05, .24), (8.7, 1.6, .16), (9.9, 1.5, .09), (11.1, 2.1, .02)],
                                 [(3.1, 0, .84), (4.7, .68, .40), (6.2, .85, .29), (7.2, 1.4, .22), (8.4, 1.3, .15), (9.9, .85, .09), (11.1, 1.1, .02)],
                                 [(3.1, 0, .84), (3.75, 1.45, .29), (4.35, 2.1, .25), (4.6, 2.9, .19), (5.4, 3.5, .13), (5.65, 4.2, .08), (6.5, 4.8, .02)],
                                 [(3.1, 0, .84), (3.8, 1.45, .29), (4.05, 2.2, .24), (4.8, 2.9, .18), (5.05, 3.6, .12), (6.0, 4.2, .07), (6.6, 4.9, .02)],
                                 [(3.1, 0, .84), (4.0, 1.35, .28), (4.9, 1.8, .22), (5.4, 2.6, .17), (6.6, 2.9, .11), (7.2, 3.6, .07), (8.2, 3.9, .02)],
                                 [(3.1, 0, .84), (4.0, 1.35, .27), (4.5, 2.1, .22), (5.6, 2.5, .16), (6.0, 3.3, .11), (7.1, 3.7, .07), (7.7, 4.4, .02)]],
                          crown_base=0.5, limbs=[8, 8, 6, 6, 6, 6], limb_len=(1.5, 1.8), limb_arc=(32, 48), limb_segs=6, forks=3, fork_turn=1.3, twigs=True,
                          wild=4.5, bark_tris=7000,
                          single_leaves=dict(n=30, size=0.55, colors=["8A5A30", "6E4628", "A06A38"])),
    # small plants (small_plants.py). size: (height, radius), hedge (length, depth, height), log (length, height of the root plate)
    "bush_s": dict(family="bushes", plant="bush", atlas="hazel_branch", bark="bush", seed=101, autumn=True, pictures=(0, 1, 2),
                   size=(.95, .54), clumps=13, clump=.175, stems=5, stem_r=.010, cards=6, bark_tris=350),
    "bush_m": dict(family="bushes", plant="bush", atlas="hazel_branch", bark="bush", seed=103, autumn=True,
                   pictures=(0, 1, 2, 0, 1, 2, 3),
                   size=(1.68, 1.02), clumps=26, clump=.28, inner=.15, stems=8, stem_r=.022, cards=6, bark_tris=700),
    "bush_l": dict(family="bushes", plant="bush", atlas="hawthorn_branch", bark="bush", seed=107, autumn=True,
                   pictures=(0, 1, 2, 0, 1, 2, 3),
                   size=(2.85, 1.62), clumps=34, clump=.42, stems=11, stem_r=.036, cards=6, bare=7, bark_tris=1100),
    "hedge_section": dict(family="hedges", plant="hedge", atlas="hawthorn_branch", bark="bush", seed=109, autumn=True, pictures=(0, 1, 2),
                          size=(4.0, 1.25, 1.95), clump=.40, gap=.57, rows=3, cards=5, lods=[(2, 1, 1.0), (1, 1, 1.08), (1, 2, 1.4)], shoots=9, stem_r=.026, bark_tris=600),
    "hedge_end": dict(family="hedges", plant="hedge", end=True, atlas="hawthorn_branch", bark="bush", seed=113, autumn=True, pictures=(0, 1, 2),
                      size=(4.0, 1.25, 1.95), clump=.40, gap=.57, rows=3, cards=5, lods=[(2, 1, 1.0), (1, 1, 1.08), (1, 2, 1.4)], shoots=8, stem_r=.026, bark_tris=600),
    "sapling_birch": dict(family="saplings", plant="sapling", atlas="birch_branch", bark="birch", seed=127, autumn=False, pictures=(0, 1),
                          size=(3.0, .6), stem_r=.026, limbs=10, limb_len=.62, clump=.24, cards=4, bark_tris=450),
    "sapling_spruce": dict(family="saplings", plant="spruce", atlas="spruce_branch", bark="spruce", seed=131, autumn=False,
                           size=(2.25, .56), stem_r=.026, tiers=16, fronds=7, bark_tris=80, lods=[(2, 1, 1.0), (0, 1, 1.0), (0, 2, 1.1)]),
    "spruce_thicket_01": dict(family="saplings", plant="thicket", atlas="spruce_branch", bark="spruce", seed=137, autumn=False,
                              size=(3.0, .72), stem_r=.032, tiers=14, fronds=7, bare=6, bark_tris=500,
                              at=[(.05, .15, 3.0), (-.80, -.10, 2.55), (.52, -.50, 2.65), (-.30, -.72, 2.05), (.98, .25, 2.1), (-.55, .75, 2.3), (.45, .85, 2.45)],
                              lods=[(2, 1, 1.0), (0, 1, 1.0), (0, 3, 1.25)]),
    "log_fallen_01": dict(family="logs", plant="log", atlas=None, bark="log", seed=139, autumn=False, size=(6.2, 1.8), smooth=1, roots=13, bark_tris=2200,
                          stubs=[(1.60, 250, .14, .05), (2.04, 60, .34, .06), (2.48, 200, .22, .05), (2.92, 120, .16, .04), (3.36, 300, .24, .05),
                                 (3.80, 75, .30, .045), (4.24, 215, .20, .045), (4.68, 50, .28, .04), (5.12, 320, .22, .035), (5.56, 110, .16, .03)]),
}


# ---------------------------------------------------------------- scene helpers

def clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for b in list(block):
            block.remove(b)


def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj


def mesh_from_bm(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def emission_mat(name, normal=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs[0])
    if not normal:
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "Col"
        nt.links.new(at.outputs["Color"], em.inputs["Color"])
    else:
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        vt = nt.nodes.new("ShaderNodeVectorTransform")
        vt.vector_type, vt.convert_from, vt.convert_to = "NORMAL", "WORLD", "CAMERA"
        nt.links.new(geo.outputs["Normal"], vt.inputs[0])  # Cycles already turns it toward the camera on back faces
        sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "MULTIPLY"
        sc.inputs[1].default_value = (1.0, 1.0, -1.0)  # Cycles camera space looks down +Z; tangent maps want +Z toward the viewer
        nt.links.new(vt.outputs[0], sc.inputs[0])
        ma = nt.nodes.new("ShaderNodeVectorMath"); ma.operation = "MULTIPLY_ADD"
        ma.inputs[1].default_value = (0.5, 0.5, 0.5); ma.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(sc.outputs[0], ma.inputs[0])
        nt.links.new(ma.outputs[0], em.inputs["Color"])
    return m


# ---------------------------------------------------------------- mesh parts and atlas rendering

def leaf_poly(bm, p, n, up, L, W, col_layer, color):
    side = n.cross(up).normalized()
    up = side.cross(n).normalized()
    shape = [(0, 0), (0.35, 0.18), (0.5, 0.55), (0, 1.0), (-0.5, 0.55), (-0.35, 0.18)]
    vs = [bm.verts.new(p + side * (x * W) + up * (y * L)) for x, y in shape]
    f = bm.faces.new(vs)
    for loop in f.loops:
        loop[col_layer] = (*color, 1.0)
    return f


def tube(bm, pts, radii, sides, col_layer=None, color=None, uv_layer=None, v_of=None, cap=True, cap_out=1.5):
    """Ring per point, flat sides. v_of(i) gives the bark v of ring i; u runs 0..1 around. Returns the rings."""
    rings, prev = [], None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if prev is None:
            ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
            prev = d.cross(ref).normalized()
        s1 = (prev - d * prev.dot(d)).normalized()
        prev = s1
        s2 = d.cross(s1)
        rings.append([bm.verts.new(p + (s1 * math.cos(2 * math.pi * k / sides) + s2 * math.sin(2 * math.pi * k / sides)) * radii[i])
                      for k in range(sides)])
    faces = []
    for i in range(len(rings) - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            uvs = [(k / sides, i), ((k + 1) / sides, i), ((k + 1) / sides, i + 1), (k / sides, i + 1)]
            faces.append((f, uvs))
    if cap:
        last = len(rings) - 1
        tip = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * radii[-1] * cap_out)
        for k in range(sides):
            f = bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tip))
            faces.append((f, [(k / sides, last), ((k + 1) / sides, last), ((k + 0.5) / sides, last + 0.3)]))
    for f, uvs in faces:
        for loop, (u, ri) in zip(f.loops, uvs):
            if col_layer is not None:
                loop[col_layer] = (*color, 1.0)
            if uv_layer is not None:
                lo = int(ri)
                v = v_of(min(lo, len(rings) - 1)) + (ri - lo) * 0.05
                loop[uv_layer].uv = (u, v)
    return rings


def render_cell(obj, view, S, path, normal_pass):
    scn = bpy.context.scene
    cam = bpy.data.objects.get("AtlasCam") or link(bpy.data.objects.new("AtlasCam", bpy.data.cameras.new("AtlasCam")))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = S
    cam.data.clip_end = 100
    D = 20
    cam.location, cam.rotation_euler = {
        "front": ((0, -D, 0), (math.pi / 2, 0, 0)),
        "side": ((D, 0, 0), (math.pi / 2, 0, math.pi / 2)),
        "top": ((0, 0, D), (0, 0, 0)),
    }[view]
    scn.camera = cam
    try:
        scn.view_settings.view_transform = "Raw" if normal_pass else "Standard"
    except TypeError:
        print("VIEWS", [i.identifier for i in scn.view_settings.bl_rna.properties["view_transform"].enum_items])
        raise
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)


def setup_render(res):
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    scn.cycles.samples = 16
    scn.cycles.use_denoising = False
    scn.cycles.max_bounces = 0
    scn.render.film_transparent = True
    scn.render.resolution_x = scn.render.resolution_y = res
    scn.render.resolution_percentage = 100
    scn.render.image_settings.file_format = "PNG"
    scn.render.image_settings.color_mode = "RGBA"
    scn.view_settings.look = "None"
    scn.view_settings.exposure = 0
    scn.view_settings.gamma = 1
    if scn.world is None:
        scn.world = bpy.data.worlds.new("World")
    scn.world.color = (0, 0, 0)


def load_px(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)


def save_px(arr, path):
    h, w, _ = arr.shape
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.pixels.foreach_set(arr.astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


# ---------------------------------------------------------------- bark textures (numpy, tileable)

def value_noise(h, w, cy, cx, rng):
    g = rng.random((cy, cx))
    ys = np.arange(h) * cy / h
    xs = np.arange(w) * cx / w
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    y1 = (y0 + 1) % cy; x1 = (x0 + 1) % cx
    a = g[y0][:, x0]; b = g[y0][:, x1]; c = g[y1][:, x0]; d = g[y1][:, x1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(h, w, cy, cx, rng, octaves=4):
    s, amp, tot = np.zeros((h, w)), 1.0, 0.0
    for o in range(octaves):
        s += value_noise(h, w, cy * 2 ** o, cx * 2 ** o, rng) * amp
        tot += amp; amp *= 0.5
    return s / tot


def normal_from_height(hgt, strength):
    dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * strength
    dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * strength
    n = np.dstack([-dx, -dy, np.ones_like(hgt)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def srgb(hexstr):
    return np.array([int(hexstr[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def make_bark(name):
    spec = BARKS[name]
    if spec["kind"] == "existing":
        return
    rng = np.random.default_rng(stable(name))
    if spec["kind"] == "birch":
        h, w = 2048, 512  # non-tiling along the trunk: v 0 at the ground, 1 at the top
        base = fbm(h, w, 64, 8, rng, 3)
        col = np.ones((h, w, 3)) * srgb("E4E0D6") * (0.9 + 0.1 * base[..., None])
        hgt = 0.6 + 0.1 * base
        for _ in range(420):  # black horizontal lenticels, denser low on the trunk
            y, x = int(h * rng.random() ** 1.4), rng.integers(0, w)
            lw, lh = int(rng.choice([10, 20, 40, 90]) * rng.uniform(0.6, 1.4)), rng.integers(2, 8)
            ys, xs = slice(y, min(h, y + lh)), np.arange(x, x + lw) % w
            col[ys, xs] = srgb("2A2622") * rng.uniform(0.8, 1.2)
            hgt[ys, xs] = 0.3
        for _ in range(40):  # darker rough patches
            y, x = rng.integers(0, h), rng.integers(0, w)
            lw, lh = rng.integers(40, 160), rng.integers(10, 30)
            ys, xs = slice(y, min(h, y + lh)), np.arange(x, x + lw) % w
            col[ys, xs] = col[ys, xs] * 0.55 + srgb("3A342E") * 0.45
        # dark furrowed base: spikes of old bark reach up between 7 and 14 % of the trunk, white slivers stay between them
        fis = fbm(h, w, 14, 26, rng, 4)
        yy = np.arange(h)[:, None] / h
        wobble = (fbm(h, w, 40, 6, rng, 3) - 0.5) * 60  # pixels the spikes wander sideways on their way up
        xx = np.arange(w)[None] + wobble
        edge = 0.055 + 0.03 * fbm(h, w, 20, 14, rng, 3)
        spikes = 8
        for k in range(spikes):
            at, tip, half = (k + rng.uniform(-0.3, 0.3)) * w / spikes, rng.uniform(0.085, 0.145), rng.uniform(0.45, 0.8) * w / spikes
            d = np.abs((xx - at + w / 2) % w - w / 2) / half
            edge = np.maximum(edge, 0.05 + (tip - 0.05) * np.clip(1 - d, 0, 1) ** 0.8)
        sliver = (fbm(h, w, 30, 22, rng, 2) > 0.66 + 0.5 * np.clip(0.05 - yy, 0, 1) / 0.05)
        m = ((yy < edge) & ~sliver).astype(float)
        t = np.clip((fis - 0.3) * 2.2, 0, 1)[..., None]
        dark = srgb("2C2723") * (1 - t) + srgb("6B5E51") * t
        col = col * (1 - m[..., None]) + dark * m[..., None]
        hgt = hgt * (1 - m) + fis * m
        nrm = normal_from_height(hgt, 2.0)
    elif spec["kind"] == "log":  # not tiled: v along the log, u around it, .5 = the top
        h, w = 4096, 1024
        u, v = np.arange(w)[None] / w, np.arange(h)[:, None] / h
        ridges = np.clip((fbm(h, w, 60, 22, rng, 4) - .35) * 2.2, 0, 1); grain = fbm(h, w, 24, 90, rng, 3)
        t = ridges[..., None]; col = srgb("463C33") * (1 - t) + srgb("82766A") * t
        peel = fbm(h, w, 20, 7, rng, 4) + .16 * np.clip((v - .80) / .12, 0, 1.6)
        p = np.clip((peel - .655) * 60, 0, 1) * (v > .12); pale = srgb("9A845F") * (.82 + .3 * grain[..., None]); rim = np.clip(1 - np.abs(peel - .645) * 45, 0, 1) * (v > .12)
        col = col * (1 - .55 * rim[..., None]); col = col * (1 - p[..., None]) + pale * p[..., None]
        up = np.clip(1 - np.abs(u - .5) / .17, 0, 1); moss = np.clip((fbm(h, w, 13, 4, rng, 4) + .60 * up - 1.0) * 14, 0, 1) * (v > .10) * (v < .88); fuzz = fbm(h, w, 300, 80, rng, 2)[..., None]
        col = col * (1 - moss[..., None]) + (srgb("46562A") * (1 - fuzz) + srgb("76854A") * fuzz) * moss[..., None]
        nrm = normal_from_height((ridges * .8 + grain * .1) * (1 - p) * (1 - moss) + p * grain * .25 + moss * (1 + .3 * fuzz[..., 0]), 5.0)
    else:
        h = w = 1024
        if spec["kind"] == "furrowed":
            cx, cy = spec["cells"]
            ridges = fbm(h, w, cy, cx, rng, 4)
            ridges = np.clip((ridges - 0.35) * 2.2, 0, 1)
            fine = fbm(h, w, cy * 4, cx * 2, rng, 3)
            t = (ridges * 0.8 + fine * 0.2)[..., None]
            col = srgb(spec["dark"]) * (1 - t) + srgb(spec["light"]) * t
            hgt = ridges * 0.8 + fine * 0.2
            nrm = normal_from_height(hgt, 6.0)
        else:  # dead wood: pale grey grain, cracks, a few patches of old bark
            grain = fbm(h, w, 3, 60, rng, 4)
            cracks = (fbm(h, w, 2, 40, rng, 3) < 0.2).astype(float)  # thin cracks along the grain
            t = grain[..., None]
            col = srgb("8E8A82") * (1 - t) + srgb("B8B2A6") * t
            col = col * (1 - 0.5 * cracks[..., None])
            pf = fbm(h, w, 6, 4, rng, 3)
            patch = np.clip((pf - 0.72) * 12, 0, 1)[..., None]  # a few soft-edged patches of old bark
            col = col * (1 - 0.6 * patch) + srgb("6A6258") * 0.6 * patch * (0.85 + 0.3 * fine_noise(h, w, rng)[..., None])
            hgt = grain * 0.6 - cracks * 0.5 + patch[..., 0] * 0.3
            nrm = normal_from_height(hgt, 5.0)
    a = np.ones(col.shape[:2] + (1,))
    save_px(np.dstack([col, a]), os.path.join(TEX, f"{name}_bark_albedo.png"))  # row 0 is v 0 (Blender pixels run bottom-up)
    save_px(np.dstack([nrm, a]), os.path.join(TEX, f"{name}_bark_normal.png"))


def fine_noise(h, w, rng):
    return fbm(h, w, 32, 32, rng, 2)


# ---------------------------------------------------------------- materials for the game tree

def image(path, non_color=False):
    img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    return img


def tex_mat(name, albedo, normal, alpha_clip):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = image(albedo)
    nt.links.new(ti.outputs["Color"], bsdf.inputs["Base Color"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = image(normal, True)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if alpha_clip:
        # step(0.5, alpha) * smoothstep(FADE_START, FADE_END, |true normal . view|), dithered: same as leaf_cards.gdshader
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
        nt.links.new(geo.outputs["True Normal"], dot.inputs[0]); nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
        ab = nt.nodes.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"
        nt.links.new(dot.outputs["Value"], ab.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = FADE_START, FADE_END
        nt.links.new(ab.outputs[0], mr.inputs["Value"])
        rd = nt.nodes.new("ShaderNodeMath"); rd.operation = "ROUND"
        nt.links.new(ti.outputs["Alpha"], rd.inputs[0])
        mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
        nt.links.new(rd.outputs[0], mul.inputs[0]); nt.links.new(mr.outputs["Result"], mul.inputs[1])
        nt.links.new(mul.outputs[0], bsdf.inputs["Alpha"])
        # back faces: Blender flips the shading normal; flip it back so both sides of a card light the same
        sg = nt.nodes.new("ShaderNodeMath"); sg.operation = "MULTIPLY_ADD"
        sg.inputs[1].default_value, sg.inputs[2].default_value = -2.0, 1.0
        nt.links.new(geo.outputs["Backfacing"], sg.inputs[0])
        fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "SCALE"
        nt.links.new(nm.outputs["Normal"], fl.inputs[0]); nt.links.new(sg.outputs[0], fl.inputs["Scale"])
        nt.links.new(fl.outputs[0], bsdf.inputs["Normal"])
        m.use_backface_culling = False
    else:
        m.use_backface_culling = True
    m.surface_render_method = "DITHERED"
    return m


def palette_mat(name, hexstr):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*lin(hexstr), 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    return m


# ---------------------------------------------------------------- skeleton

class Branch:
    def __init__(self, pts, radii, depth):
        self.pts, self.radii, self.depth = pts, radii, depth


def interp(pts, t):
    fi = t * (len(pts) - 1)
    a = int(fi); b = min(a + 1, len(pts) - 1)
    return pts[a].lerp(pts[b], fi - a), (pts[b] - pts[a]).normalized() if b != a else (pts[a] - pts[a - 1]).normalized()


def rotate_out(d, angle, az):
    ref = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    s1 = d.cross(ref).normalized()
    s2 = d.cross(s1)
    perp = s1 * math.cos(az) + s2 * math.sin(az)
    return (d * math.cos(angle) + perp * math.sin(angle)).normalized()


def grow(p0, d, L, r0, r1, depth, up, rng, wiggle=0.12, droop=0.0, segs=None):
    segs = segs or max(3, min(8, int(L / 0.8) + 2))
    pts, rad = [p0.copy()], [r0]
    p = p0.copy()
    for i in range(1, segs + 1):
        t = i / segs
        d = (d + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * wiggle
             + Vector((0, 0, up - droop * t))).normalized()
        p = p + d * (L / segs)
        pts.append(p.copy())
        rad.append(r0 + (r1 - r0) * t)
    return Branch(pts, rad, depth)


def crown_shape(shape, t):
    return {"oval": math.sin(math.pi * min(1, t * 0.9 + 0.08)) ** 0.7, "column": 0.65 + 0.35 * math.sin(math.pi * t),
            "pyramid": max(0.2, (1 - t) ** 0.8), "round": 1.0}[shape]


def skeleton(tree):
    rng = random.Random(tree["seed"])
    branches = []
    for tr in tree["trunks"]:
        base = Vector((0, 0, tr.get("base", 0)))
        d = Vector((tr["lean"][0], tr["lean"][1], 1)).normalized()
        tip = tr.get("tip_r", tr["r"] * (0.12 if tree["mode"] == "along" else 0.75))  # tip_r: a snapped trunk stays thick
        trunk = grow(base, d, tr["h"], tr["r"], tip, 0, 0.0, rng, wiggle=0.03,
                     segs=8 if tree["mode"] == "along" else 3)
        if tr.get("flare", 1.0) > 1.0:  # root flare: a wide foot, back to the trunk within the first ~0.6 m
            f = tr["flare"]
            up = min(0.6, tr["h"] * 0.08)
            trunk.pts.insert(1, trunk.pts[0] + d * up)
            trunk.radii.insert(1, tr["r"] * (1 + (f - 1) * 0.25))
            trunk.radii[0] = tr["r"] * f
        if tree.get("stump"):
            st = tree["stump"]
            branches.append(Branch([Vector((0, 0, 0)), Vector((0, 0, st["h"]))], [st["r"], st["r"] * 0.9], 0))
        branches.append(trunk)
        n = tree["limbs"]
        for k in range(n):
            if tree["mode"] == "along":
                t = tree["crown_base"] + (0.97 - tree["crown_base"]) * (k + rng.uniform(0, 0.8)) / n
            else:
                t = rng.uniform(0.9, 1.0)
            p, pd = interp(trunk.pts, t)
            az = k * 2.39996 + rng.uniform(-0.3, 0.3)
            ang = math.radians(tree["limb_angle"] + rng.uniform(-8, 8))
            ld = rotate_out(pd, ang, az)
            tt = (t - tree.get("crown_base", 0)) / max(1e-3, 1 - tree.get("crown_base", 0))
            L = tree["limb_len"] * crown_shape(tree["shape"], tt) * rng.uniform(0.8, 1.15)
            ri = trunk.radii[0] + (trunk.radii[-1] - trunk.radii[0]) * t
            limb = grow(p, ld, L, ri * tree.get("limb_r", 0.45 if tree["mode"] == "along" else 0.7), 0.025, 1, tree["limb_up"], rng,
                        wiggle=tree.get("limb_wiggle", 0.15), droop=tree.get("twig_droop", 0) * 2,
                        segs=tree.get("limb_segs", max(3, min(5, round(L / 1.5) + 2))))
            branches.append(limb)
            for j in range(tree["twigs"]):
                tj = rng.uniform(0.35, 1.0)
                q, qd = interp(limb.pts, tj)
                td = rotate_out(qd, math.radians(rng.uniform(25, 55)), rng.uniform(0, 2 * math.pi))
                rq = limb.radii[0] + (limb.radii[-1] - limb.radii[0]) * tj
                branches.append(grow(q, td, tree["twig_len"] * rng.uniform(0.6, 1.1), max(0.03, rq * 0.55), 0.012, 2, 0.04, rng, wiggle=tree.get("twig_wiggle", 0.25), segs=tree.get("twig_segs", 3),
                                     droop=tree["twig_droop"] * 8))
    return branches


# ---------------------------------------------------------------- the game tree

def bark_material(tree):
    b = tree["bark"]
    return tex_mat(f"{b}_bark", os.path.join(TEX, f"{b}_bark_albedo.png"), os.path.join(TEX, f"{b}_bark_normal.png"), False)


def build_trunk(tree, branches, name, lod=0):
    """LOD 0: trunk 7 sides, limbs 6, twigs 5 (snags only); LOD 1: trunk 6, limbs 4 with half the rings, no twigs;
    LOD 2: the trunk alone, 5 sides."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    birch = tree["bark"] == "birch"
    tile = BARKS[tree["bark"]].get("tile", 2.0)
    top = max(p.z for b in branches for p in b.pts)
    for b in branches:
        if b.depth == 2 and not tree.get("mesh_twigs"):
            continue
        if b.depth == 2 and (b.radii[0] < 0.012 or lod > 0):
            continue
        if b.depth > 0 and lod > 1:
            continue
        sides = {0: 7, 1: 6, 2: 4}[b.depth] - min(lod, 2 if b.depth == 0 else 1)
        lens = [0.0]
        for i in range(1, len(b.pts)):
            lens.append(lens[-1] + (b.pts[i] - b.pts[i - 1]).length)
        if birch:
            if b.depth == 0:
                v_of = lambda i, lens=lens, b=b: b.pts[i].z / max(top, 1)
            else:
                v_of = lambda i, lens=lens: 0.3 + 0.6 * lens[i] / max(lens[-1], 1e-3)
        else:
            v_of = lambda i, lens=lens: lens[i] / tile
        pts, radii = list(b.pts), list(b.radii)
        if lod > 0 and b.depth > 0 and len(pts) > 3:  # LOD 1 limbs: every other ring, 4 sides
            keep = list(range(0, len(pts) - 1, 2)) + [len(pts) - 1]
            pts, radii = [pts[i] for i in keep], [radii[i] for i in keep]
            v_all = v_of
            v_of = lambda i, keep=keep, v_all=v_all: v_all(keep[i])
            sides = 4
        broken = b.depth == 0 and any(t.get("broken") for t in tree["trunks"])
        rings = tube(bm, pts, radii, sides, uv_layer=uv, v_of=v_of, cap=not broken)
        if broken:
            hollow_top(bm, uv, rings[-1], pts, radii[-1], v_of(len(pts) - 1), random.Random(tree["seed"]))
    # broken top for snags: jagged ring
    me = mesh_from_bm(f"Trunk.{name}", bm)
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(f"Trunk.{name}", me)
    me.materials.append(bark_material(tree))
    if any(t.get("broken") for t in tree["trunks"]):
        me.materials.append(tex_mat("inner_wood", os.path.join(TEX, "inner_wood_albedo.png"),
                                    os.path.join(TEX, "inner_wood_normal.png"), False))
    return obj


def hollow_top(bm, uv, top, pts, r, v0, rng, wall=0.14, depth=1.4):
    """Snapped trunk top: jagged splinters, a rim of wall thickness, a hollow going down inside."""
    d = (pts[-1] - pts[-2]).normalized()
    c = pts[-1]
    for v in top:
        v.co += d * rng.choice((-1, 1)) * rng.uniform(0.2, 0.7)  # splinters up and down
    inner = []
    for v in top:
        off = v.co - c
        rad = (off - d * off.dot(d)).normalized()
        inner.append(bm.verts.new(v.co - rad * min(wall, r * 0.4) - d * 0.05))
    bottom = [bm.verts.new(v.co - d * depth) for v in inner]
    floor = bm.verts.new(c - d * depth)
    n = len(top)
    # inner wood UV: v 1 at the outer rim edge, 0.9 at the inner rim edge, down the wall to 0.15, floor 0.1..0
    vmap = {**{v: 1.0 for v in top}, **{v: 0.9 for v in inner}, **{v: 0.15 for v in bottom}, floor: 0.0}
    for k in range(n):
        k2 = (k + 1) % n
        rim = bm.faces.new((top[k], top[k2], inner[k2], inner[k]))
        wall_f = bm.faces.new((inner[k], inner[k2], bottom[k2], bottom[k]))
        flo = bm.faces.new((bottom[k], bottom[k2], floor))
        for f, want in ((rim, d), (flo, d)):
            f.normal_update()
            if f.normal.dot(want) < 0:
                f.normal_flip()
        wall_f.normal_update()
        if wall_f.normal.dot(wall_f.calc_center_median() - c) > 0:  # faces the hollow
            wall_f.normal_flip()
        first = {top[k], inner[k], bottom[k]}
        for f in (rim, wall_f, flo):
            f.material_index = 1  # inner wood
            for loop in f.loops:
                u = k / n if loop.vert in first else (k + 0.5) / n if loop.vert is floor else (k + 1) / n
                loop[uv].uv = (u * 2, vmap[loop.vert])


def make_inner_wood():
    """Inside of a snapped trunk: pale fresh wood at the rim, darker and rotten down the hollow (v 1 top, 0 bottom)."""
    rng = np.random.default_rng(stable("inner_wood"))
    h = w = 512
    grain = fbm(h, w, 3, 48, rng, 4)  # streaks along v
    v = np.linspace(0, 1, h)[:, None, None]  # row 0 is v 0
    deep, mid, rim = srgb("3E3024"), srgb("8E7252"), srgb("CDB48C")
    col = np.where(v > 0.88, rim, mid * np.clip((v - 0.1) / 0.78, 0, 1) + deep * (1 - np.clip((v - 0.1) / 0.78, 0, 1)))
    col = col * (0.8 + 0.35 * grain[..., None])
    rings = 0.5 + 0.5 * np.sin(np.linspace(0, 1, w)[None, :] * 0 + v[..., 0] * 260)  # end-grain bands on the rim
    col = col * np.where(v > 0.88, 0.9 + 0.1 * rings[..., None], 1.0)
    hgt = grain * 0.7 + 0.3 * fine_noise(h, w, rng)
    a = np.ones((h, w, 1))
    save_px(np.dstack([col, a]), os.path.join(TEX, "inner_wood_albedo.png"))
    save_px(np.dstack([normal_from_height(hgt, 4.0), a]), os.path.join(TEX, "inner_wood_normal.png"))


def build_extras(tree, branches, name):
    """Last leaves and bracket fungi: small extra meshes on palette materials."""
    rng = random.Random(tree["seed"] + 9)
    made = []
    sl = tree.get("single_leaves")
    if sl:  # last leaves on a dying tree: single leaves at twig tips, palette colours, no wind
        lb = bmesh.new()
        col = lb.loops.layers.color.new("Col")
        tips = [b.pts[-1] for b in branches if b.depth == 2]
        rng.shuffle(tips)
        for k, q in enumerate(tips[:sl["n"]]):
            nrm = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 0.6))).normalized()
            up = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), -0.6)).normalized()  # hanging off the twig
            leaf_poly(lb, q, nrm, up, sl["size"], sl["size"] * 0.6, col, vcol(sl["colors"][k % len(sl["colors"])]))
        me = mesh_from_bm(f"Leaves.{name}", lb)
        me.materials.append(palette_mat("dying_leaf", sl["colors"][0]))
        made.append(bpy.data.objects.new(f"Leaves.{name}", me))
    if tree.get("fungi"):
        fb = bmesh.new()
        trunk = branches[0]
        for k in range(tree["fungi"]):
            t = rng.uniform(0.3, 0.4) if k % 2 else rng.uniform(0.42, 0.52)  # two groups
            p, _ = interp(trunk.pts, t)
            fi = t * (len(trunk.radii) - 1)
            i0 = int(fi)
            r = trunk.radii[i0] + (trunk.radii[min(i0 + 1, len(trunk.radii) - 1)] - trunk.radii[i0]) * (fi - i0)
            az = rng.uniform(-0.4, 0.4) + (0 if k % 2 else -1.57)  # one group to the side (+X), one to the front (-Y)
            out = Vector((math.cos(az), math.sin(az), 0))
            side = Vector((-out.y, out.x, 0))
            fr = rng.uniform(0.28, 0.42)  # shelf radius
            geom = bmesh.ops.create_cone(fb, cap_ends=True, segments=8, radius1=fr, radius2=fr * 0.6, depth=0.09)
            for vv in geom["verts"]:  # squashed along the trunk surface, its back half inside the trunk
                lx, ly, lz = vv.co
                vv.co = p + out * (r + fr * 0.3 + lx * 0.75) + side * ly + Vector((0, 0, lz))
        me = mesh_from_bm(f"Fungi.{name}", fb)
        me.materials.append(palette_mat("fungus", "9A7448"))
        made.append(bpy.data.objects.new(f"Fungi.{name}", me))
    return made


def build_collision(tree, branches, name):
    bm = bmesh.new()
    r = max(t["r"] for t in tree["trunks"]) * 1.1
    if tree.get("stump") or len(tree["trunks"]) > 1:
        r = max(r, 0.3)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r, radius2=r * 0.9, depth=3.0)
    for v in bm.verts:
        v.co.z += 1.5
    me = mesh_from_bm(f"{name}_col-convcolonly", bm)
    obj = bpy.data.objects.new(f"{name}_col-convcolonly", me)
    obj.display_type = "WIRE"  # Godot turns it into collision only; in Blender it should not hide the trunk
    return obj


def join(objs, name, coll):
    """One mesh per LOD (Terrain3D takes one mesh per LOD, found by its LOD# suffix); materials become surfaces."""
    for o in objs:
        link(o, coll)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = objs[0]
    o.name = o.data.name = name
    return o


def bake_material(src, mode):
    """Unlit stand-in of a tree material for the impostor render: its albedo, or its normal (camera space, +Z toward
    the camera, back faces un-flipped as in leaf_cards.gdshader), cut out by its alpha like the game."""
    m = bpy.data.materials.new(f"{src.name}_{mode}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    imgs = [n for n in src.node_tree.nodes if n.type == "TEX_IMAGE"]
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    if not imgs:  # flat colour (fungi): its colour, or a flat normal
        col = src.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
        em.inputs["Color"].default_value = col if mode == "albedo" else (0.5, 0.5, 1.0, 1.0)
        return m
    alb = next(n.image for n in imgs if n.image.colorspace_settings.name != "Non-Color")
    nrm = next(n.image for n in imgs if n.image.colorspace_settings.name == "Non-Color")
    ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = alb
    if mode == "albedo":
        nt.links.new(ta.outputs["Color"], em.inputs["Color"])
    else:
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = nrm
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sg = nt.nodes.new("ShaderNodeMath"); sg.operation = "MULTIPLY_ADD"
        sg.inputs[1].default_value, sg.inputs[2].default_value = -2.0, 1.0
        nt.links.new(geo.outputs["Backfacing"], sg.inputs[0])
        fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "SCALE"
        nt.links.new(nm.outputs["Normal"], fl.inputs[0]); nt.links.new(sg.outputs[0], fl.inputs["Scale"])
        vt = nt.nodes.new("ShaderNodeVectorTransform")
        vt.vector_type, vt.convert_from, vt.convert_to = "NORMAL", "WORLD", "CAMERA"
        nt.links.new(fl.outputs[0], vt.inputs[0])
        zf = nt.nodes.new("ShaderNodeVectorMath"); zf.operation = "MULTIPLY"
        zf.inputs[1].default_value = (1.0, 1.0, -1.0)
        nt.links.new(vt.outputs[0], zf.inputs[0])
        enc = nt.nodes.new("ShaderNodeVectorMath"); enc.operation = "MULTIPLY_ADD"
        enc.inputs[1].default_value = (0.5, 0.5, 0.5); enc.inputs[2].default_value = (0.5, 0.5, 0.5)
        nt.links.new(zf.outputs[0], enc.inputs[0])
        nt.links.new(enc.outputs[0], em.inputs["Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    rd = nt.nodes.new("ShaderNodeMath"); rd.operation = "ROUND"
    nt.links.new(ta.outputs["Alpha"], rd.inputs[0])
    if src.use_backface_culling:  # bark: opaque
        rd.inputs[0].default_value = 1.0
        nt.links.remove(rd.inputs[0].links[0])
    nt.links.new(rd.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def build_impostor(lod0, name, coll, wind_top=1.0, centre=0.0):
    """LOD 3: the LOD 0 tree rendered unlit from the front and the side onto two crossed quads standing on the trunk
    (or at x = centre, for a plant whose origin is at its end)."""
    xs = [abs((lod0.matrix_world @ v.co).x - centre) for v in lod0.data.vertices]
    ys = [abs((lod0.matrix_world @ v.co).y) for v in lod0.data.vertices]
    top = max((lod0.matrix_world @ v.co).z for v in lod0.data.vertices)
    L = 1.02 * max(top, 2 * max(xs), 2 * max(ys))  # square views; the quads run from the ground up
    scn = bpy.context.scene
    setup_render(IMPOSTOR_RES)
    scn.cycles.transparent_max_bounces = 128
    hidden = [o for o in scn.objects if o is not lod0 and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    originals = list(lod0.data.materials)
    out = {k: np.zeros((IMPOSTOR_RES, 2 * IMPOSTOR_RES, 4), np.float32) for k in ("albedo", "normal")}
    cam = bpy.data.objects.get("AtlasCam") or link(bpy.data.objects.new("AtlasCam", bpy.data.cameras.new("AtlasCam")))
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", L, 200
    scn.camera = cam
    for mode in ("albedo", "normal"):
        for i, m in enumerate(originals):
            lod0.data.materials[i] = bake_material(m, mode)
        scn.view_settings.view_transform = "Raw" if mode == "normal" else "Standard"
        for k, (loc, rot) in enumerate([((centre, -60, L / 2), (math.pi / 2, 0, 0)), ((60, 0, L / 2), (math.pi / 2, 0, math.pi / 2))]):
            cam.location, cam.rotation_euler = loc, rot
            path = os.path.join(TMP, f"{name}_impostor_{mode}_{k}.png")
            scn.render.filepath = path
            bpy.ops.render.render(write_still=True)
            px = load_px(path)
            m_ = px[..., 3:4] > 0.5
            if mode == "normal":
                px[..., :3] = np.where(m_, px[..., :3], (0.5, 0.5, 1.0))
            else:
                mean = px[m_[..., 0]][:, :3].mean(axis=0)
                px[..., :3] = np.where(m_, px[..., :3], mean)  # no dark fringes when filtered
            px[..., 3] = m_[..., 0] if mode == "albedo" else 1.0
            out[mode][:, k * IMPOSTOR_RES:(k + 1) * IMPOSTOR_RES] = px
    for i, m in enumerate(originals):
        lod0.data.materials[i] = m
    for o in hidden:
        o.hide_render = False
    paths = {k: os.path.join(TEX, f"{name}_impostor_{k}.png") for k in out}
    for k in out:
        save_px(out[k], paths[k])
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    wind = bm.loops.layers.uv.new("Wind")
    h, e = L / 2, 2 / (2 * IMPOSTOR_RES)
    cn = []
    for k, quad in enumerate([[(-h, 0, 0), (h, 0, 0), (h, 0, L), (-h, 0, L)], [(0, -h, 0), (0, h, 0), (0, h, L), (0, -h, L)]]):
        vs = [bm.verts.new((q[0] + centre, q[1], q[2])) for q in quad]
        f = bm.faces.new(vs)
        for loop, (uu, vv) in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            loop[uv].uv = ((k + uu) / 2 + (e if uu == 0 else -e), vv)
            loop[wind].uv = (0.5, min(1.0, loop.vert.co.z / wind_top))  # sways with the crown; u 0 + top would read as "no data"
        # mostly up, a little outward: the quads stand on the tree's axis, so there is no "out of the crown" here
        cn += [(Vector((q[0], q[1], 0)) / h * 0.5 + Vector((0, 0, 1))).normalized() for q in quad]
    me = mesh_from_bm(f"{name}_LOD3", bm)
    me.normals_split_custom_set_from_vertices(cn)
    me.materials.append(tex_mat(f"{name}_impostor", paths["albedo"], paths["normal"], True))
    write_godot_material(f"{name}_impostor", f"{name}_impostor_albedo.png", f"{name}_impostor_normal.png")
    return link(bpy.data.objects.new(f"{name}_LOD3", me), coll)


def build_tree(tid, season, coll, draft=False):
    """Empty <name> with <name>_LOD0..LOD3 (one mesh each) and <name>_col-convcolonly; a draft has only LOD 0.
    Returns (root, tris per LOD)."""
    tree = TREES[tid]
    name = tid if season == "summer" else f"{tid}_autumn"
    root = link(bpy.data.objects.new(name, None), coll)
    mat = None
    if tree["atlas"]:
        a = tree["atlas"]
        s = season if ATLASES[a].get("autumn") else "summer"
        mat = tex_mat(f"{a}_{s}", os.path.join(TEX, f"{a}_{s}_albedo.png"), os.path.join(TEX, f"{a}_normal.png"), True)
    if "plant" in tree:
        import small_plants
        plant = small_plants.Plant(tree); wind_top = plant.wind_top
        lods = plant.build_lods(name, mat, coll, 1 if draft else 3)
    elif "limb_arc" in tree:
        import tree_cards
        card_tree = tree_cards.CardTree(tree)
        branches, wind_top = card_tree.all, card_tree.top + tree_cards.CROWN_OVER
        lods = card_tree.build_lods(name, mat, coll, lambda: build_extras(tree, branches, name), 1 if draft else 3)
    else:
        branches = skeleton(tree)
        wind_top = max(p.z for b in branches for p in b.pts)
        lods = []
        for lod in range(1 if draft else 3):
            parts = [build_trunk(tree, branches, name, lod)]
            if lod < 2:
                parts += build_extras(tree, branches, name)
            lods.append(join(parts, f"{name}_LOD{lod}", coll))
    col = []
    if not draft:
        lods.append(build_impostor(lods[0], name, coll, wind_top, tree["size"][0] / 2 if tree.get("end") else 0))
        col = [link(build_collision(tree, branches, name), coll)] if "plant" not in tree else []
    for o in lods + col:
        o.parent = root
    tris = [sum(len(f.vertices) - 2 for f in o.data.polygons) for o in lods]
    return root, tris


def export(root, path):
    bpy.ops.object.select_all(action="DESELECT")
    root.select_set(True)
    for c in root.children:
        c.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
                              export_image_format="AUTO", export_keep_originals=True)  # textures stay external, as the beech


GODOT_MAT = """[gd_resource type="ShaderMaterial" load_steps=4 format=3]

[ext_resource type="Shader" path="res://assets/shaders/leaf_cards.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://assets/textures/vegetation/{albedo}" id="2"]
[ext_resource type="Texture2D" path="res://assets/textures/vegetation/{normal}" id="3"]

[resource]
shader = ExtResource("1")
shader_parameter/albedo_tex = ExtResource("2")
shader_parameter/normal_tex = ExtResource("3")
"""


def write_godot_material(mat_name, albedo, normal):
    d = os.path.join(ROOT, "assets", "materials", "vegetation")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, f"{mat_name}.tres"), "w", newline="\n") as f:
        f.write(GODOT_MAT.format(albedo=albedo, normal=normal))


def write_godot_materials(atlas):
    """assets/materials/vegetation/<atlas>_<season>.tres on leaf_cards.gdshader, like the beech and oak ones."""
    d = os.path.join(ROOT, "assets", "materials", "vegetation")
    os.makedirs(d, exist_ok=True)
    for season in ["summer"] + (["autumn"] if ATLASES[atlas].get("autumn") else []):
        with open(os.path.join(d, f"{atlas}_{season}.tres"), "w", newline="\n") as f:
            f.write(GODOT_MAT.format(albedo=f"{atlas}_{season}_albedo.png", normal=f"{atlas}_normal.png"))


def view_renders(lod0, name, samples=48):
    """Front, side and top of LOD 0, same scale, transparent background: for the comparison with the reference
    sheet (tools/compare_trees.py lays them out)."""
    scn = bpy.context.scene
    preview_light()
    scn.cycles.samples = samples
    scn.render.film_transparent = True
    scn.render.resolution_x = scn.render.resolution_y = 700
    hidden = [o for o in scn.objects if o.type == "MESH" and o is not lod0 and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    vs = [lod0.matrix_world @ v.co for v in lod0.data.vertices]
    top = max(v.z for v in vs)
    (x0, x1), (y0, y1) = [(min(v[i] for v in vs), max(v[i] for v in vs)) for i in (0, 1)]
    cx, cy, L = (x0 + x1) / 2, (y0 + y1) / 2, 1.05 * max(top, x1 - x0, y1 - y0)
    cam = bpy.data.objects.get("PreviewCam") or link(bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam")))
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", L, 300
    scn.camera = cam
    for view, loc, rot in [("front", (cx, -100, L / 2), (math.pi / 2, 0, 0)),
                           ("side", (100, cy, L / 2), (math.pi / 2, 0, math.pi / 2)),
                           ("top", (cx, cy, 100), (0, 0, 0))]:
        cam.location, cam.rotation_euler = loc, rot
        scn.render.filepath = os.path.join(TMP, f"{name}_view_{view}.png")
        bpy.ops.render.render(write_still=True)
    for o in hidden:
        o.hide_render = False
    with open(os.path.join(TMP, f"{name}_view_scale.txt"), "w") as f:
        f.write(f"{L:.3f} {top:.3f}\n")  # metres across each view, tree height


def preview_light():
    scn = bpy.context.scene
    scn.render.engine = "CYCLES"
    scn.cycles.samples = 48
    scn.cycles.max_bounces = 4
    scn.cycles.transparent_max_bounces = 128  # stacked leaf cards go black past the default 8
    scn.view_settings.view_transform = "Standard"
    w = scn.world
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.6, 0.6, 0.57, 1)  # sky light standing in for Godot's ambient
    bg.inputs["Strength"].default_value = 1.0
    sun = bpy.data.objects.get("PreviewSun") or link(bpy.data.objects.new("PreviewSun", bpy.data.lights.new("PreviewSun", "SUN")))
    sun.data.energy = 5.0
    sun.data.angle = 0.25  # soft shadows; card edges otherwise print hard lines
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))


def preview(columns, path):
    """Renders lists of objects side by side (each list moved together), collision meshes left out."""
    scn = bpy.context.scene
    preview_light()
    scn.render.film_transparent = False
    scn.render.resolution_x, scn.render.resolution_y = 700 * len(columns), 1000
    shown = {o for col in columns for o in col}
    hidden = [o for o in scn.objects if o.type == "MESH" and o not in shown and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    gap = 18
    hmax = 0
    for i, col in enumerate(columns):
        for o in col:
            o.location.x += i * gap
            hmax = max(hmax, max(v.co.z for v in o.data.vertices))
    cam = bpy.data.objects.get("PreviewCam") or link(bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam")))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(gap * len(columns), hmax * 1.1 * 0.7 * len(columns))  # width; image is 0.7 * n wide per height
    cam.location = ((len(columns) - 1) * gap / 2, -60, hmax * 0.5)
    cam.rotation_euler = (math.radians(90), 0, 0)
    scn.camera = cam
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for i, col in enumerate(columns):
        for o in col:
            o.location.x -= i * gap
    for o in hidden:
        o.hide_render = False


def use_gpu():
    """Cycles on the graphics card, if there is one. --factory-startup forgets the user's setting, so it is made here."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:  # this Blender has no such backend
            continue
        prefs.refresh_devices()
        gpus = [d for d in prefs.devices if d.type == kind]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == kind
            bpy.context.scene.cycles.device = "GPU"
            return print(f"Rendering on {gpus[0].name} ({kind})")


def draft(ids):
    for tid in ids:  # <id>_autumn drafts the autumn version
        clear_scene()
        base, season = (tid[:-7], "autumn") if tid.endswith("_autumn") else (tid, "summer")
        tree, have = TREES[base], lambda f: os.path.exists(os.path.join(TEX, f))
        if not have(f"{tree['bark']}_bark_albedo.png"):
            make_bark(tree["bark"])
        if tree["atlas"] and not have(f"{tree['atlas']}_summer_albedo.png"):
            import tree_cards
            tree_cards.make_branch_atlas(tree["atlas"])
        if tree.get("plant") == "log" and not have("soil_bark_albedo.png"):
            make_bark("soil")
        root, tris = build_tree(base, season, bpy.context.scene.collection, draft=True)
        view_renders(root.children[0], tid, samples=16)
        print(f"DRAFT {tid}: LOD0 {tris[0]} tris")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ids = [a for a in argv if not a.startswith("--")]
    if not ids or ids == ["all"]:
        ids = list(TREES)
    no_atlas = "--no-atlas" in argv
    os.makedirs(TEX, exist_ok=True); os.makedirs(SRC, exist_ok=True); os.makedirs(TMP, exist_ok=True)
    clear_scene()
    if "--cpu" not in argv:
        use_gpu()
    if "--draft" in argv:
        return draft(ids)
    for b in sorted({TREES[t]["bark"] for t in ids} | ({"soil"} if "log_fallen_01" in ids else set())):
        make_bark(b)
    if any(tr.get("broken") for t in ids for tr in TREES[t].get("trunks", ())):
        make_inner_wood()
    for a in sorted({TREES[t]["atlas"] for t in ids if TREES[t]["atlas"]}):
        have = no_atlas and os.path.exists(os.path.join(TEX, f"{a}_summer_albedo.png"))
        if not have:
            import tree_cards
            tree_cards.make_branch_atlas(a)
        write_godot_materials(a)
    for fam in sorted({TREES[t]["family"] for t in ids}):
        clear_scene()
        coll = bpy.data.collections.new("Game"); bpy.context.scene.collection.children.link(coll)
        roots = []
        for tid in [t for t in ids if TREES[t]["family"] == fam]:
            tree = TREES[tid]
            for season in (["summer", "autumn"] if tree["autumn"] else ["summer"]):
                root, tris = build_tree(tid, season, coll)
                export(root, os.path.join(OUT, f"{root.name}.glb"))
                print(f"TREE {root.name}: LOD0-3 {tris} tris")
                roots.append(root)
        if "--no-preview" not in argv:
            lod = lambda r, i: [c for c in r.children if c.name.endswith(f"_LOD{i}")]
            preview([lod(r, 0) for r in roots], os.path.join(SRC, f"{fam}_contact_sheet.png"))
            for r in roots:
                preview([lod(r, i) for i in range(4)], os.path.join(SRC, f"{r.name}_lods.png"))
                view_renders(lod(r, 0)[0], r.name)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, f"{fam}.blend"))


if __name__ == "__main__":
    main()
