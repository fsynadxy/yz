# -*- coding: utf-8 -*-
"""Hair strand sheet (2048), tileable along the strand (v).
u 0 - .5   : two wide columns for the big clumps
u .5 - 1   : eight narrow columns for blades, ribbons and single hairs
Soft lavender planes and fine pencil lines, no broad dark edges: the clumps must read as calm shapes."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yx_paint import *

OUT = sys.argv[1]; N = 2048; rng = np.random.default_rng(12); y = (np.arange(N) + .5) / N
BASE, MID, LINE, LITE = hexc("#E7DEE9"), hexc("#D0C5D8"), hexc("#A296B5"), hexc("#F9F5FA")


def per(seed, k, fall=1.0):
    """Periodic noise along the strand."""
    r = np.random.default_rng(seed); a = r.uniform(-1, 1, k) / np.arange(1, k + 1) ** fall; p = r.uniform(0, 6.28, k)
    return sum(a[i] * np.sin(2 * np.pi * (i + 1) * y + p[i]) for i in range(k))


def column(w, seed, lines, lw, planes):
    x = (np.arange(w) + .5) / w; U = np.repeat(x[None], N, 0) + per(seed, 3)[:, None] * .016
    col = np.empty((N, w, 3), np.float32); col[:] = BASE
    for k in range(planes):                                            # broad value planes
        m, s = rng.uniform(.08, .92), rng.uniform(.06, .16); g = np.exp(-((U - m) / s) ** 2) * (.5 + .5 * per(seed + 11 + k, 2)[:, None]); t, a = ((MID, .62), (LITE, .55), (MID, .42))[k % 3]
        col += (t - col) * (np.clip(g, 0, 1) * a)[..., None]
    for k in range(lines):                                             # pencil lines that swell and fade
        m = rng.uniform(.02, .98); s = rng.uniform(*lw) / w; z = per(seed * 7 + k, 3)[:, None] * .012; f = np.clip(.25 + 1.1 * per(seed * 13 + k, 5, .7)[:, None], 0, 1); g = np.exp(-((U + z - m) / s) ** 2) * f
        t, a = (LINE, rng.uniform(.22, .50)) if rng.random() < .56 else (LITE, rng.uniform(.45, .85)); col += (t - col) * (g * a)[..., None]
    e = np.minimum(x, 1 - x)[None] * w                                 # px from the edge: thin contour, light rim
    col += (LINE - col) * (np.clip(1 - e / (lw[1] * 1.5), 0, 1) * .52)[..., None]; col += (LITE - col) * (np.exp(-((e - lw[1] * 3.6) / (lw[1] * 1.2)) ** 2) * .55)[..., None]
    return col


img = np.zeros((N, N, 3), np.float32)
for c in range(2): img[:, c * 512:(c + 1) * 512] = column(512, 100 + c, 74, (1.3, 3.2), 9)
for c in range(8): img[:, 1024 + c * 128:1024 + (c + 1) * 128] = column(128, 300 + c, 15, (1.1, 2.4), 4)
save(OUT + "/T_YX_Hair.png", img); print("hair sheet")
