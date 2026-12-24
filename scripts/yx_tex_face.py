# -*- coding: utf-8 -*-
"""银星 - hand-painted style face textures: skin 4096, iris 1024, eye white, lash/brow atlas.
Runs without Blender UI:  <blender>/5.3/python/bin/python3.13 yx_tex_face.py OUTDIR [skin,iris,white,lash]
All positions are millimetres in the front projection of F01 / H01 / S02."""
import sys, os
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yx_paint import *
from scipy.interpolate import PchipInterpolator
import yx_head_surface as H
import yx_head_topo as T

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textures")
ONLY = sys.argv[2].split(",") if len(sys.argv) > 2 else ["skin", "iris", "white", "lash"]
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


# ================================================================== lashes, brow
def paint_lash():
    """Atlas 2048 x 1024. upper lash v .5-.99, lower lash v .255-.49, brow v .01-.24."""
    W, HH = 2048, 1024
    atlas = np.zeros((HH, W, 4), np.float32); atlas[..., :3] = hexc("#5A5066")
    def place(c, u0, u1, v0, v1):
        x0, x1 = int(u0 * W), int(u1 * W); y0, y1 = int((1 - v1) * HH), int((1 - v0) * HH)
        im = np.dstack([c.rgb, c.a]); im = cv2.resize(im, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
        atlas[y0:y1, x0:x1] = im
    # ------------------------------------------------ upper
    L = 57.0; c = Canvas(0, L, -4.5, 9.5, 70, hexc("#5A5066"), 0.0)
    # height of the lash mass over the lid margin along its length (F01 / H01): thin at the inner corner, heaviest over the outer third, long point.
    # The margin runs a = 0 .. 37 on the lid, 37 .. 57 is the wing.
    A = np.array([0, 4, 8, 12, 16, 20, 25, 30, 34, 38, 41, 44, 47, 50, 53, 57.0])
    hi = np.array([.02, .08, .55, 1.7, 2.7, 3.4, 4.0, 4.7, 5.3, 5.6, 5.3, 4.4, 3.3, 2.2, 1.2, .04]); lo = np.array([-.02, -.04, -.14, -.38, -.50, -.50, -.55, -.60, -.75, -.95, -1.0, -.85, -.60, -.40, -.20, -.01])
    aa = np.linspace(0, L, 240); H_ = PchipInterpolator(A, hi)(aa); L_ = PchipInterpolator(A, lo)(aa); top = lambda a: np.interp(a, aa, H_)
    c.poly(np.vstack([np.c_[aa, H_ * .92 + .10], np.c_[aa, L_][::-1]]), "#8A7C96", .34, blur=.42)                      # soft body
    c.poly(np.vstack([np.c_[aa, H_ * .70], np.c_[aa, L_][::-1]]), "#665C75", .80, blur=.30)
    c.poly(np.vstack([np.c_[aa, H_ * .42], np.c_[aa, L_][::-1]]), "#473F55", .82, blur=.32)
    run = lambda a: np.interp(a, [0, 7, 12, 18, 25, 34, 44, 50], [-3.4, -1.2, 1.6, 5.2, 8.4, 10.4, 8.6, 6.0])               # sweep: back at the inner corner, outwards along the lid towards the wing
    def lash(a0, q, w, col, o, h0=None, r=1.0, tp=(.12, .62)):
        h0 = rng.uniform(-.35, .5) if h0 is None else h0; a1 = min(a0 + run(a0) * r, L - .2); h1 = top(a1) * q; c.stroke([(a0, h0), (a0 + (a1 - a0) * .46, h0 + (h1 - h0) * .60), (a1, h1)], w, col, o, tp)
    for i in range(150): lash(rng.uniform(12.5, 49), rng.uniform(.50, 1.0), rng.uniform(.26, .56), ["#4A4158", "#564C66", "#3E364C"][i % 3], rng.uniform(.60, .95), r=rng.uniform(.6, 1.15))
    for i in range(24): lash(rng.uniform(11, 47), rng.uniform(1.03, 1.17), rng.uniform(.20, .34), ["#4F465E", "#5E5470"][i % 2], rng.uniform(.75, .95), r=rng.uniform(.7, 1.1))          # broken upper edge
    for i in range(70): lash(rng.uniform(10, 48), rng.uniform(.45, .98), rng.uniform(.05, .11), ["#A79CB4", "#8F839E", "#BDB3C8"][i % 3], rng.uniform(.35, .75), r=rng.uniform(.7, 1.1))          # light single hairs
    # single long lashes that cross the crease (F01)
    for a0, h0, da, h1, w in ((22.0, 2.6, 1.3, 6.3, .24), (27.6, 3.4, 2.6, 7.2, .28), (32.0, 3.8, 4.8, 8.7, .40), (33.6, 4.0, 4.4, 7.2, .24), (37.6, 4.2, 5.0, 7.7, .34), (42.6, 3.4, 6.2, 5.4, .32), (17.0, 2.0, .1, 4.9, .20)):
        p = [(a0 - da * .30, h0 - 1.6), (a0, h0), (a0 + da * .55, h0 + (h1 - h0) * .55), (a0 + da, h1)]; c.stroke(p, w * 1.15, "#51475F", .94, (.1, .74)); c.stroke(p, w * .36, "#9C90AA", .45, (.3, .7))
    # wing: strands that leave the lid and meet in one long point
    for h0, a0, a1, h1, w in ((.9, 30, 57.0, .06, 1.25), (.1, 33, 56.4, -.04, 1.05), (1.9, 30, 55.6, .5, .95), (2.9, 29, 54.0, 1.1, .75), (3.7, 30, 52.0, 2.0, .58), (4.3, 31, 50.0, 3.0, .42), (-.40, 34, 51.8, -1.0, .46), (-.50, 34, 48.6, -1.9, .36)):
        c.stroke([(a0, h0), (a0 + (a1 - a0) * .55, h0 + (h1 - h0) * .42 + (.18 if h1 > -1 else -.08)), (a1, h1)], w, "#4A4158", .92, (.42, .80))
    for i in range(30): a0 = rng.uniform(32, 44); a1 = rng.uniform(49, 56.2); h0 = rng.uniform(0, 3.4); h1 = top(a1) * rng.uniform(.1, .8); c.stroke([(a0, h0), ((a0 + a1) / 2, h0 * .62 + h1 * .42), (a1, h1)], rng.uniform(.06, .11), ["#9C90AA", "#332C3F"][i % 2], .6, (.2, .6))
    # inner fans: thin hairs falling over the inner corner
    for a0, h0, a1, h1, w in ((17.0, .9, .4, .1, .50), (16.0, .1, 1.6, -1.5, .44), (18.0, -.1, 4.6, -2.7, .36), (15.0, 1.7, 2.6, 1.9, .34), (17.5, 2.5, 6.4, 3.5, .30), (19.0, -.3, 8.8, -2.5, .24), (14.0, 1.1, 4.4, .95, .28), (18.5, 1.6, 7.0, 2.3, .26)):
        c.stroke([(a0, h0), (a0 + (a1 - a0) * .5, h0 + (h1 - h0) * .42 + .12), (a1, h1)], w, "#6F5C70", .84, (.30, .72))
    # hairs hanging over the iris edge
    for a0, a1, h1 in ((13.5, 12.8, -1.7), (15, 14.8, -1.2), (17.2, 17.0, -1.5), (19.0, 19.2, -1.0), (21.4, 21.8, -1.6), (24.0, 24.5, -1.1), (26.5, 27.2, -1.6), (29.0, 30.0, -1.9), (30.5, 32.0, -2.6), (32.2, 34.0, -3.2), (33.5, 35.6, -2.8), (35.0, 37.4, -3.4), (36.4, 39.0, -2.6)):
        c.stroke([(a0, .2), ((a0 + a1) / 2 - .1, h1 * .5), (a1, h1)], .16, "#574C63", .70, (.05, .7))
    c.poly(np.vstack([np.c_[aa[44:176], np.full(132, .14)], np.c_[aa[44:176], np.full(132, -.40)][::-1]]), "#3A3247", .45, blur=.10)
    X_, _ = c.grid(); k_ = np.clip((X_ - 1.5) / 13.0, 0, 1); k_ = k_ * k_ * (3 - 2 * k_); c.a *= .80 + .20 * k_; c.rgb += (hexc("#8E7585") - c.rgb) * ((1 - k_) * .66)[..., None]      # the inner corner thins out to brown hairs (H01)
    place(c, 0.01, 0.99, 0.5, 0.99)
    # ------------------------------------------------ lower lash
    L2 = 46.0; c = Canvas(0, L2, -5.0, 1.2, 70, hexc("#8E7383"), 0.0)
    aa = np.linspace(4, 45.5, 120)
    w = np.interp(aa, [4, 12, 26, 36, 43, 45.5], [0.04, 0.12, 0.22, 0.32, 0.44, 0.1])
    c.poly(np.vstack([np.c_[aa, w * 0.5], np.c_[aa, -w * 0.55][::-1]]), "#BC98A4", 0.62, blur=0.06)
    c.poly(np.vstack([np.c_[aa[66:], w[66:] * 0.35], np.c_[aa[66:], -w[66:] * 0.4][::-1]]), "#987684", 0.55, blur=0.07)
    for a0, da, h1, ww in ((12.0, -.5, -1.2, .12), (15.8, -.5, -1.7, .14), (16.8, .1, -1.2, .11), (21.2, .3, -2.2, .16), (22.4, .9, -1.5, .12), (26.6, 1.2, -2.6, .18), (27.7, 1.7, -1.7, .13), (31.0, 1.9, -2.7, .19), (32.2, 2.4, -1.7, .13),
                           (35.4, 2.7, -2.5, .19), (36.6, 3.1, -1.5, .14), (39.0, 3.4, -2.0, .19), (40.6, 3.5, -1.2, .15)):
        c.stroke([(a0, .1), (a0 + da * .25, h1 * .55), (a0 + da, h1)], ww * 1.2, "#A27F8D", .86, (.04, .75))
    place(c, 0.01, 0.99, 0.255, 0.49)
    # ------------------------------------------------ brow
    L3 = 54.0; c = Canvas(0, L3, -2.5, 2.5, 60, hexc("#B2A3BC"), 0.0)
    aa = np.linspace(0.8, 53.5, 160)
    hw = np.interp(aa, [0.8, 5, 14, 27, 41, 50, 53.5], [.55, 1.35, 1.55, 1.35, 1.0, .6, .1])
    c.poly(np.vstack([np.c_[aa, hw], np.c_[aa, -hw][::-1]]), "#CBBCCB", .62, blur=.22)
    for i in range(210):
        a0 = rng.uniform(.6, 48); ww = np.interp(a0, aa, hw); ln = rng.uniform(4, 8.5)
        h0 = rng.uniform(-1, .5) * ww; h1 = np.clip(h0 + rng.uniform(.2, 1.1) * ww, -9, np.interp(min(a0 + ln, 53), aa, hw) * 1.1)
        c.stroke([(a0, h0), (a0 + ln * .5, (h0 + h1) / 2 + .12), (a0 + ln, h1)], rng.uniform(.10, .2), ["#B5A4B6", "#A998AB", "#C4B4C6", "#DACDDA"][rng.integers(4)], rng.uniform(.3, .75), (.2, .5))
    place(c, 0.01, 0.83, 0.01, 0.24)
    # outer corner wedge swatch
    c = Canvas(0, 10, -1, 1, 60, hexc("#6E5B6E"), 0.0)
    a_ = np.linspace(0, 10, 60); w_ = np.interp(a_, [0, 3, 7, 10], [.10, .50, .86, .95])
    c.poly(np.vstack([np.c_[a_, w_ * .55], np.c_[a_, -w_][::-1]]), "#B08E9A", .50, blur=.18)                           # rosy brown hatching, dark beside the eye white, open towards the temple (F01)
    for i in range(34):
        y1 = rng.uniform(-.92, .58); y0 = y1 * .35 + .10; q = (y1 + .92) / 1.5; c.stroke([(rng.uniform(0, 5), y0), (6.4, (y0 + y1) / 2), (rng.uniform(8.6, 10), y1)], rng.uniform(.06, .12), ["#7A5F6E", "#93747F", "#6C5264"][i % 3], .10 + .62 * q, (.35, .30))
    c.stroke([(0, .12), (5, .34), (10, .52)], .20, "#7A5F6E", .80, (.4, .1))
    place(c, 0.85, 0.999, 0.012, 0.08)
    save(OUT + "/T_YX_Lash.png", atlas)


# ================================================================== iris
def paint_iris():
    """Values sampled inside the eyes of H01 (not on the isolated iris of S02): slate violet top, lavender body,
    pale glow at the bottom, calm fibres, small soft pupil.  u grows away from the nose on both eyes."""
    N = 1024; R = N / 2; y, x = np.mgrid[0:N, 0:N].astype(np.float32); u = (x + .5 - R) / R; v = -(y + .5 - R) / R; r = np.hypot(u, v); th = np.arctan2(v, u)
    k = np.clip(1 - r ** 2, 0, 1); su = u + .05 * k; sv = (v + .10 * k) / 1.05; pr = np.hypot(su, sv); pth = np.arctan2(sv, su)      # pupil: towards the nose and a little low
    def fib(n, seed, sharp=1.0):
        q = np.random.default_rng(seed).random(n).astype(np.float32); q = np.r_[q, q[:1]]; w = (pth + np.pi) / (2 * np.pi) * n + .5 * np.sin(pr * 8 + 4 * np.sin(pth * 3)); return np.interp(np.mod(w, n).ravel(), np.arange(n + 1), q).reshape(N, N) ** sharp
    f1, f2, f3 = fib(46, 1), fib(130, 2, 1.3), fib(300, 3, 1.4)
    stops = [(-1, "#B9ADCB"), (-.85, "#CEC3E0"), (-.67, "#D6CBE6"), (-.45, "#C0B7DA"), (-.28, "#9C93BC"), (-.12, "#847CA5"), (.06, "#756E94"), (.28, "#5F597B"), (.62, "#4C4766"), (1, "#403B56")]
    vv = v + .055 * (f1 - .5) + .020 * (f2 - .5); img = np.stack([np.interp(vv.ravel(), [s_[0] for s_ in stops], [hexc(s_[1])[i] for s_ in stops]).reshape(N, N) for i in range(3)], -1)
    body = np.clip((pr - .20) / .10, 0, 1) * np.clip((.97 - r) / .10, 0, 1); img = img * (1 - ((.10 * (f2 - .45) + .075 * (f3 - .45)) * body)[..., None])
    low = np.clip((-v - .10) / .45, 0, 1) * body; img = img + (hexc("#F7F1FA") - img) * (np.clip(f3 - .62, 0, 1) * 1.1 * low * .55)[..., None]                    # pale lines in the light half
    img = img * (1 - .055 * np.clip((.47 - pr) / .02, 0, 1))[..., None]; cr = np.exp(-((pr - .462 - .004 * np.sin(pth * 9)) / .0125) ** 2) * (.72 + .28 * np.abs(su) / .46); img = img + (hexc("#5E5880") - img) * (cr * .50)[..., None]      # collarette
    pe = np.hypot(su / .150, sv / .195); pc = hexc("#5F5978") + (hexc("#9088AE") - hexc("#5F5978")) * np.clip((-sv + .06) / .26, 0, 1)[..., None]; img = img + (pc - img) * (np.clip((1.05 - pe) / .13, 0, 1) * .88)[..., None]; img = img + (hexc("#4E4866") - img) * (np.exp(-((pe - 1.0) / .085) ** 2) * .55)[..., None]
    lr = np.clip((r - .895) / .085, 0, 1) ** 1.2; lc = np.stack([np.interp(v.ravel(), [-1, -.35, .1, 1], [hexc(h)[i] for h in ("#A598B6", "#8A7E9E", "#6C637F", "#3D3852")]).reshape(N, N) for i in range(3)], -1); img = img + (lc - img) * (lr * np.clip(.86 + .62 * v, .26, .92))[..., None]
    c = Canvas(-1, 1, -1, 1, R); c.rgb = np.clip(img, 0, 1).astype(np.float32); g = np.random.default_rng(11)
    c.blob(-.03, -.66, .40, .24, "#F7EEF7", .50, 2.2); c.blob(-.02, -.70, .17, .095, "#FFFFFF", .62, 2.2)                                                               # soft glow
    for i in range(22):                                                                                                                                              # faint crystal facets along the lower rim (S02)
        t = np.radians(g.uniform(192, 348)); q, d, w = g.uniform(.60, .84), g.uniform(.05, .13), g.uniform(.012, .034); e = np.array([np.cos(t), np.sin(t)]); f = np.array([-e[1], e[0]]); c.poly([e * q, e * (q + d * .5) + f * w, e * (q + d), e * (q + d * .5) - f * w], "#FFFFFF", g.uniform(.10, .30), blur=.004)
    for t, q, ln, w, o in ((201, .90, .20, .030, .95), (214, .84, .12, .018, .75), (337, .90, .18, .026, .90), (324, .86, .11, .016, .75), (347, .84, .08, .013, .60), (233, .84, .07, .013, .55)):      # a few crisp glints
        e = np.array([np.cos(np.radians(t)), np.sin(np.radians(t))]); f = np.array([-e[1], e[0]]); c.poly([e * (q - ln * .5), e * q + f * w, e * (q + ln * .5), e * q - f * w], "#FFFFFF", o, blur=.003)
    for i in range(18): t, q, rad = g.uniform(0, np.pi), g.uniform(.30, .84), g.uniform(.004, .009); c.blob(np.cos(t) * q, np.sin(t) * q, rad, rad, "#F4EFFA", g.uniform(.35, .75), 3)
    for i in range(52):                                                                                                                                              # feathered strokes (H01, both upper sides)
        t = np.radians(g.uniform(12, 62) if i % 3 else g.uniform(120, 165)); q, d = g.uniform(.46, .66), g.uniform(.14, .30); e = np.array([np.cos(t), np.sin(t)]); f = np.array([-e[1], e[0]]) * g.uniform(-.07, .07); c.stroke([e * q, e * (q + d * .5) + f, e * min(q + d, .92)], g.uniform(.008, .020), ["#A9A5C6", "#4B4566", "#BDB9D4"][i % 3], g.uniform(.35, .70), (.3, .5))
    c.poly([(-.66, .46), (-.40, .60), (-.24, .42), (-.44, .22), (-.68, .26)], "#B9B2D2", .15, blur=.03); c.poly([(.36, .56), (.60, .42), (.64, .18), (.46, .24), (.32, .40)], "#B9B2D2", .14, blur=.03)      # window reflections
    gy = c.rgb.mean(2, keepdims=True); c.rgb = np.clip(gy + (c.rgb - gy) * 1.0, 0, 1); save(OUT + "/T_YX_Iris.png", c.rgb)


# ================================================================== eye white
def paint_white():
    c = Canvas(-26, 26, -13, 13, 1024 / 52.0, hexc("#F1E8EF"))
    X, Z = c.grid(); xx = X + T.EYE_X; zz = Z + 78
    s = np.linspace(.004, .496, 200); U = T.eye_curve(s); lid = np.interp(xx[0], U[:, 0], U[:, 1])
    d = lid[None, :] - zz                                                     # mm below the upper lid
    k = 1 - np.clip((d - 1.6) / 4.6, 0, 1); k = k * k * (3 - 2 * k)
    c.comp(k, "#B5A9C0", .86); c.comp(np.clip(1 - d / 11.0, 0, 1), "#D3C9DA", .50)
    c.blob(-19.5, -5, 4.2, 4.0, "#F0CDD6", .75); c.blob(20.5, 0, 3.2, 5.0, "#E7CFD9", .7)
    s = np.linspace(.504, .996, 200); Lw = T.eye_curve(s)[::-1]; lo = np.interp(xx[0], Lw[:, 0], Lw[:, 1])
    k = 1 - np.clip((zz - lo[None, :]) / 1.5, 0, 1); c.comp(k ** 1.5, "#E8D2DC", .8)
    save(OUT + "/T_YX_EyeWhite.png", c.rgb)


# ================================================================== skin
def paint_skin():
    PPM = 24
    c = Canvas(-74, 74, -30, 135, PPM, hexc("#FBF0F2"))
    X, Z = c.grid(); AX = np.abs(X)
    g = np.clip((100 - Z) / 60, 0, 1); c.comp(g, "#FAECEF", .9)
    # blush under the eyes, H01 / S02
    for s in (-1, 1):
        c.blob(s * 39, 61, 17, 8.5, "#F4C6CF", .42, 2.1, rot=-.10 * s)
        c.blob(s * 41, 66.5, 13, 4.6, "#F3C0CA", .24, 2.1, rot=-.12 * s)
        c.blob(s * 37, 74, 24, 6, "#F2D3DB", .45, 2.6)
    # faint hatching in the blush
    for s in (-1, 1):
        for i in range(70):
            x = rng.normal(39, 9); z = rng.normal(61.5, 3.6); l = rng.uniform(3, 6)
            c.stroke([(s * x, z), (s * (x - l * .55), z - l * .8)], .13, "#EFB3BE", .16, (.4, .4))
    s_ = np.linspace(.0, .5, 80); U = T.eye_curve(s_); s_ = np.linspace(.5, .9999, 80); Lw = T.eye_curve(s_)
    for s in (-1, 1):
        m = np.array([s, 1.0])
        # upper lid: rosy plane between lash and crease, soft socket shade up to the brow
        cr = np.array([(16.0, 87.0), (19.6, 89.2), (24.0, 91.0), (30.5, 92.3), (37.0, 92.6), (43.5, 92.0), (49.5, 90.7), (54.5, 89.0), (58.4, 87.2)])
        lid = np.vstack([U[6:74], cr[::-1]])
        c.poly(lid * m, "#F0D3DC", .46, blur=1.1)
        c.blob(s * 38, 95, 21, 6.5, "#EFDCE5", .50, 2.4)
        c.blob(s * 18.5, 90.5, 7.5, 8, "#EDD6E0", .55, 2.2)
        # crease line, broken like a pencil stroke
        c.stroke(cr * m, .60, "#DDB6C2", .42, (.30, .35), blur=.20)
        c.stroke(cr * m, .34, "#B48C9B", .80, (.34, .38))
        c.stroke((cr[1:7] + np.array([-.6, 1.5])) * m, .22, "#C79CAB", .50, (.4, .5))
        c.stroke((cr[4:9] + np.array([1.2, 1.5])) * m, .22, "#C79CAB", .50, (.4, .5))
        # lid rims
        c.stroke((U + np.array([0, .25])) * m, .7, "#A78A9A", .40, (.25, .02), blur=.12)
        c.stroke((Lw[::-1] - np.array([0, .30])) * m, 1.0, "#E8C0CB", .60, (.25, .05), blur=.18)
        c.stroke((Lw[::-1] - np.array([0, .10])) * m, .36, "#BC909F", .66, (.55, .04))
        c.stroke((Lw[::-1] - np.array([0, 1.7])) * m, .8, "#F1CBD3", .55, (.2, .2), blur=.35)
        # inner canthus
        ic = T.eye_curve([0.0])[0]
        c.blob(s * (ic[0] + .8), ic[1] - .1, 1.6, 1.2, "#EFC2CC", .70)
        # outer corner shade under the wing
        oc = T.eye_curve([.5])[0]
        c.blob(s * (oc[0] + .6), oc[1] - .8, 2.6, 2.0, "#D9B2BC", .50)
        # temple falls into the lavender half tone
        c.blob(s * 70, 84, 11, 34, "#EFDCE6", .60, 2.6)
    # under the fringe: cool half tone over the forehead
    f = np.clip((Z - 96) / 34, 0, 1); f = f * f * (3 - 2 * f); c.comp(f, "#EFE1E8", .50)
    # nose: diamond light, nostril tick
    d = np.array([(-5.4, 57.0), (-1.2, 61.4), (1.0, 61.2), (5.6, 56.8), (1.4, 52.4), (.2, 50.9), (-1.6, 53.0)])
    c.poly(d, "#FFFFFF", .55, blur=1.0); c.poly(d * np.array([.55, .55]) + np.array([.2, 25.6]), "#FFFFFF", .80, blur=.42)
    c.stroke([(-.95, 48.7), (-.80, 47.6), (-.90, 46.6)], .42, "#C79AA2", .90, (.3, .4))
    c.stroke([(-.4, 47.4), (1.6, 47.2)], .5, "#E5BFC7", .35, (.5, .5), blur=.2)
    c.blob(0, 47.0, 4.4, 1.5, "#EFCFD6", .45)
    # mouth
    c.blob(0, 30.6, 6.2, 1.7, "#F2CBD1", .42, 2.4)
    c.poly([(-5.2, 29.7), (-2.6, 29.3), (0, 29.35), (2.6, 29.3), (5.2, 29.7), (3.4, 26.9), (1.2, 26.1), (-1.2, 26.1), (-3.4, 26.9)], "#F2C6CD", .50, blur=.7)
    ml = np.array([(-7.4, 29.55), (-5.2, 30.0), (-2.4, 30.18), (0, 29.98), (2.4, 30.18), (5.2, 30.0), (7.4, 29.55)])
    c.stroke(ml, .8, "#E2B0B8", .50, (.15, .15), blur=.2); c.stroke(ml, .36, "#B98691", .92, (.12, .12))
    for s in (-1, 1): c.stroke([(s * 5.0, 30.0), (s * 7.2, 29.6), (s * 7.9, 29.3)], .42, "#96646F", .70, (.3, .4))
    c.stroke([(-1.8, 27.4), (0, 27.15), (1.9, 27.4)], .55, "#FFFFFF", .70, (.4, .4), blur=.06)
    c.blob(0, 22.0, 6, 1.6, "#EFD3DA", .55); c.blob(0, 11, 9, 5, "#FFFAFB", .35)
    c.rgb = np.clip(c.rgb, 0, 1)

    # ------------------------------------------- bake the canvas to the head UV
    import yx_head_uv as HU
    N = 4096; n = 1024
    uu, vv = np.meshgrid((np.arange(n) + .5) / n, 1 - (np.arange(n) + .5) / n)
    ph, t = HU.uv_to_param(uu.ravel(), vv.ravel())
    P = np.empty((n * n, 3), np.float32)
    for i in range(0, n * n, 1 << 17): P[i:i + (1 << 17)] = H.surface(ph[i:i + (1 << 17)], t[i:i + (1 << 17)])
    P = P.reshape(n, n, 3); phm = np.abs(ph).reshape(n, n).astype(np.float32)
    up = lambda a: cv2.resize(a.astype(np.float32), (N, N), interpolation=cv2.INTER_LINEAR)
    px, py, pz = (up(P[..., i]) for i in range(3)); pha = up(phm)
    mx = (px - c.x0) * c.sx - .5; my = (c.y1 - pz) * c.sy - .5
    tex = cv2.remap(c.rgb, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    side = np.clip((pha - 68) / 16, 0, 1); side = side * side * (3 - 2 * side)     # behind the temples: plain skin
    plain = np.empty_like(tex); plain[:] = hexc("#F8EAEE")
    tex = tex * (1 - side[..., None]) + plain * side[..., None]
    # neck: shadow of the jaw (F01: lit wedge on her left)
    vy = 1 - (np.arange(N) + .5) / N; vv4 = np.repeat(vy[:, None], N, 1).astype(np.float32)
    below = np.clip((.150 - vv4) / .018, 0, 1)
    lit = np.clip(((px - 4) * .55 - (pz + 14)) / 7.0, 0, 1) * np.clip((px - 2) / 8, 0, 1)
    k = below * (1 - .85 * lit) * np.clip((pz + 40) / 26, .35, 1)
    ze = np.interp(pha, [0, 30, 60, 95, 130, 180], [-13.0, -14.5, -18.0, -22.0, -24.0, -24.5]); e_ = np.clip((pz - ze) / 1.6, 0, 1); k = k * e_ * e_ * (3 - 2 * e_)          # it ends in its own edge, well above the seam to the body
    tex = tex * (1 - k[..., None]) + (tex * hexc("#EADBE4")) * k[..., None]
    # scalp (F01-F04): fine strands combed back from a feathered hair line, so the head also reads without the hair objects
    phs = up((ph.reshape(n, n)).astype(np.float32)); tt4 = up(t.reshape(n, n).astype(np.float32)); r_ = np.random.default_rng(21); apx = np.abs(px)
    comb = np.degrees(np.arctan2(px, pz - (92 - .86 * (py + 60)))).astype(np.float32)                       # strands run back from the hair line and down to the nape
    def fibre(k, seed, bend=0.0):
        q_ = np.random.default_rng(seed).random(int(400 * k) + 8).astype(np.float32); return np.interp((comb + 190 + bend * np.sin(py * .06 + comb * .08)) * k, np.arange(len(q_)), q_).astype(np.float32)
    f1, f2, f3 = fibre(.55, 1, 1.2), fibre(1.7, 2, .8), fibre(4.6, 3, .5)
    hl = np.interp(apx, [0, 5, 14, 28, 40, 50, 57, 61, 65], [150, 152.5, 152, 147, 137, 124.5, 113, 104, 96]); ks = np.clip((pha - 70) / 24, 0, 1); ks = ks * ks * (3 - 2 * ks); line = hl * (1 - ks) + np.interp(pha, [70, 82, 92, 100, 109, 118, 128, 150, 180], [100, 92, 86, 82, 78, 56, 34, 16, 9]) * ks
    d_ = pz - line + (f2 - .5) * 7.0 + (f3 - .5) * 7.0; q = np.clip(d_ / 6.0 + .25, 0, 1); q = q * q * (3 - 2 * q); fine = np.clip((d_ + 9) / 9, 0, 1) * np.clip((f3 - .62) / .2, 0, 1) * .45; q = np.maximum(q, fine)
    q = cv2.GaussianBlur(q.astype(np.float32), (0, 0), 1.6); sc = hexc("#CDC3DC") + (hexc("#E9E2F0") - hexc("#CDC3DC")) * (np.clip(f1 * .55 + f2 * .75 - .38, 0, 1) * .9)[..., None]; sc = sc + (hexc("#A498BF") - sc) * (np.clip(.52 - (f2 * .6 + f3 * .5), 0, 1) * 1.15)[..., None]
    sc = sc + (hexc("#F6F1F9") - sc) * (np.exp(-((pz - 171 - 5 * (f1 - .5)) / 10.0) ** 2) * np.clip(f2 * 1.2 - .15, 0, 1) * .75)[..., None]; sc = sc * (1 - .10 * np.clip((60 - pz) / 50, 0, 1))[..., None]
    tex = tex * (1 - .10 * np.clip(cv2.GaussianBlur(np.clip(d_ / 6 + 1.2, 0, 1).astype(np.float32), (0, 0), 14), 0, 1)[..., None] * (1 - hexc("#E3CBD8")) / .2)
    tex = tex * (1 - q[..., None]) + sc * q[..., None]
    # ear islands and mouth lining in the free band on top
    band = vv4 > .868
    tex[band] = hexc("#F6E3E8")
    import yx_ear; ec = Canvas(0, 45, 34, 84, 12, hexc("#FAEBEE")); yx_ear.paint(ec); x0, x1, y0, y1 = int(.80 * N), int((.80 + .1062) * N), int((1 - .8785 - .118) * N), int((1 - .8785) * N); tex[y0:y1, x0:x1] = cv2.resize(ec.rgb, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    x4 = (np.arange(N) + .5) / N
    mth = band & (np.repeat(x4[None, :], N, 0) < .30)
    gm = np.clip((vv4 - .88) / .1, 0, 1)[..., None]; mc = hexc("#C77C86") * (1 - gm) + hexc("#A35664") * gm
    tex[mth] = np.broadcast_to(mc, tex.shape)[mth]
    os.makedirs(OUT + "/src", exist_ok=True); save(OUT + "/src/T_YX_Skin_Head_base.png", tex); save(OUT + "/T_YX_Skin_Head.png", tex)


if __name__ == "__main__":
    for k in ONLY:
        {"skin": paint_skin, "iris": paint_iris, "white": paint_white, "lash": paint_lash}[k](); print("painted", k, flush=True)
