# -*- coding: utf-8 -*-
"""Painted matcaps: champagne gold, silver, black steel, pearl, crystal."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yx_paint import *
OUT = sys.argv[1]; N = 256


def base():
    y, x = np.mgrid[0:N, 0:N]; x = (x + .5) / N * 2 - 1; y = 1 - (y + .5) / N * 2; r = np.clip(np.hypot(x, y), 0, 1); return x, y, np.sqrt(np.clip(1 - r * r, 0, 1)), r


def ramp(t, stops):
    p = np.array([s[0] for s in stops]); c = np.array([hexc(s[1]) for s in stops]); return np.stack([np.interp(t, p, c[:, i]) for i in range(3)], -1)


x, y, z, r = base(); L = unit = np.array([-.45, .62, .64]); L = L / np.linalg.norm(L); d = np.clip(x * L[0] + y * L[1] + z * L[2], -1, 1) * .5 + .5
band = np.exp(-((y * .8 - x * .25 + .18) / .13) ** 2)
def metal(stops, hl, bcol, k=.5):
    c = ramp(d, stops); c = c + (hexc(bcol) - c) * (band * k)[..., None]; h = np.clip((d - .945) / .045, 0, 1)[..., None]; c = c + (hexc(hl) - c) * h
    e = np.clip((r - .86) / .14, 0, 1)[..., None]; return c + (ramp(d * 0 + .5, stops) * 1.08 - c) * e * .5
save(OUT + "/T_YX_MC_Gold.png", metal([(0, "#5E4E48"), (.35, "#836E62"), (.60, "#A79180"), (.80, "#C3AF9C"), (.88, "#DDCDBB"), (.94, "#F4ECE2"), (1, "#FFFFFF")], "#FFFFFF", "#F1E6D8", .50).astype(np.float32))
save(OUT + "/T_YX_MC_Silver.png", metal([(0, "#5D5463"), (.35, "#82778A"), (.60, "#A69AAA"), (.80, "#C5BAC5"), (.88, "#DED5DD"), (.94, "#F5F0F4"), (1, "#FFFFFF")], "#FFFFFF", "#F2EAF0", .50).astype(np.float32))
save(OUT + "/T_YX_MC_Black.png", metal([(0, "#231F2A"), (.35, "#35303B"), (.60, "#47414F"), (.80, "#5E5767"), (.88, "#8A8194"), (.95, "#C9C1D2"), (1, "#EFE9F4")], "#F6F0FA", "#857C90", .55).astype(np.float32))
p = ramp(d, [(0, "#8E8297"), (.28, "#B0A4B5"), (.48, "#D3C9D3"), (.68, "#EFE8EC"), (1, "#FFFFFF")]); p = p + (hexc("#A89CAD") - p) * (np.exp(-((y * .95 - x * .22 + .30) / .15) ** 2) * np.clip(1 - r ** 3, 0, 1) * .55)[..., None]      # silvery pearl with a dark reflex (H01)
h = np.exp(-(((x + .34) / .19) ** 2 + ((y - .40) / .16) ** 2) ** 1.5)[..., None]; p = p + (1 - p) * h; b = np.exp(-((r - .84) / .08) ** 2) * np.clip(-(x * L[0] + y * L[1]) * 1.4, 0, 1); p = p + (hexc("#FAF4F7") - p) * b[..., None] * .75
save(OUT + "/T_YX_MC_Pearl.png", p.astype(np.float32))
c = ramp(np.clip(.5 + y * .42 - x * .18, 0, 1), [(0, "#F4F0FF"), (.25, "#C9C6F0"), (.45, "#9FA0DC"), (.6, "#C3C6F2"), (.8, "#F3F2FF"), (1, "#FFFFFF")]); s = np.exp(-((x * .7 + y * .7 - .15) / .10) ** 2); c = c + (1 - c) * (s * .8)[..., None]
save(OUT + "/T_YX_MC_Crystal.png", c.astype(np.float32)); print("matcaps")
# crystal petal: clear white rim, grey lavender body, bright folded facets, fine veins; u across, v root to tip
H_, W_ = 512, 256; c = Canvas(0, 1, 0, 1, W_, hexc("#F5F1FA"), ppv=H_); X, Y = c.grid(); rng = np.random.default_rng(5)
c.comp(np.clip(1 - Y / .62, 0, 1) ** 1.3, "#ABA0C8", .85); c.comp(np.exp(-((X - .5) / .07) ** 2) * np.clip(1 - Y, 0, 1), "#F8F5FB", .45)
for i in range(30):
    sg = 1 if i % 2 else -1; a, b = .5 + sg * rng.uniform(.03, .30), rng.uniform(.05, .72); w, h = sg * rng.uniform(.08, .20), rng.uniform(.10, .26); P = np.array([(a, b), (a + w, b + h * .55), (a + w * .9, b + h), (a - w * .1, b + h * .55)]); c.poly(P, ["#FFFFFF", "#C3B9D9", "#D9D1E8", "#FFFFFF", "#CCC3E0"][i % 5], rng.uniform(.45, .85), blur=.010)
for sg in (-1, 1):
    for k in range(8): y0 = .06 + k * .10; c.stroke([(.5, y0), (.5 + sg * .20, y0 + .11), (.5 + sg * .44, y0 + .27)], .006, "#B3A8C6", .42, (.05, .6))
c.stroke([(.5, .0), (.5, .97)], .012, "#A89DBD", .55, (0, .7)); e = np.minimum(X, 1 - X); c.comp(np.exp(-((e - .10) / .03) ** 2), "#BDB3CE", .40); c.comp(np.clip(1 - e / .085, 0, 1) ** .6, "#FFFFFF", .95); c.comp(np.clip((Y - .84) / .10, 0, 1), "#FFFFFF", .85)
c.save(OUT + "/T_YX_Petal.png")
