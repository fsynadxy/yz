# -*- coding: utf-8 -*-
"""银星 - the outfit as a stack of separate pieces, in the order in which they are put on.
One table for the collections of the master file, the meshes of the realtime build, the part panel and the web preview."""
_o = lambda k: (f"YX_Piping_{k}", f"YX_Stars_{k}")
#        key, name, object prefixes
PARTS = [("Body", "裸模", ("YX_Head", "YX_Eye", "YX_Iris", "YX_Lash", "YX_Brow", "YX_Teeth", "YX_Tongue", "YX_Body")),
         ("Base", "贴身打底", ("YX_BaseSuit",)),
         ("Bodice", "衣身", ("YX_Bodice",) + _o("Bodice")),
         ("Skirt", "短裙与衬裙", ("YX_Skirt", "YX_Petticoat") + _o("Skirt")),
         ("Belt", "双腰带与蝴蝶结", ("YX_Belt", "YX_Bow") + _o("Belt")),
         ("Collar", "翻领与胸饰", ("YX_Collar",) + _o("Collar")),
         ("Sleeve", "宽袖", ("YX_Sleeve",) + _o("Sleeve")),
         ("Train", "外摆与垂片", ("YX_Train", "YX_Streamer") + _o("Train")),
         ("Boots", "中筒靴", ("YX_Boot",)),
         ("Choker", "颈带与十字", ("YX_Choker",) + _o("Choker")),
         ("Hair", "头发", ("YX_Hair_",)),
         ("HairAcc", "发饰", ("YX_Acc",))]
NAME = {k: n for k, n, _ in PARTS}


ORDER = [k for k, _, _ in PARTS]


def part_of(name):
    for k, _, pre in PARTS:
        if name.startswith(pre): return k
    return None


def suit_top(phi, hi=1.297):
    """Upper edge of the base suit over the angle (0 front, 180 back): dips under the arms."""
    import numpy as np; return hi + np.interp(phi, [0, 48, 72, 88, 104, 128, 180], [0, 0, -.022, -.038, -.036, -.018, -.012])
