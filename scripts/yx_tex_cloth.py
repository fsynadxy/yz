# -*- coding: utf-8 -*-
"""Watercolour cloth sheets: translucent facets, pencil fold lines, pleat shading (one sheet per garment, UV 0..1)."""
import sys, os, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yx_paint import *
OUT = sys.argv[1]; ONLY = sys.argv[2].split(",") if len(sys.argv) > 2 else None
PAPER, LILAC, ROSE, LINE, DEEP = "#FBF6F9", "#E7DDEA", "#F6EAF0", "#A99DB9", "#CFC3D8"


def grain(c, seed=0, k=.012):
    n = fbm(c.h, c.w, 90, seed, 3) - .5; c.rgb = np.clip(c.rgb * (1 + n[..., None] * k * 2), 0, 1)


def facets(c, rng, n=70, size=(.10, .34), cols=(LILAC, ROSE, "#FFFFFF", "#DED3E4"), op=(.12, .36), stretch=2.2, lean=.25):
    """Overlapping translucent triangles / kites, crisp on one side: the broken-glass brush work of the A sheets."""
    W, Hh = c.x1 - c.x0, c.y1 - c.y0
    for i in range(n):
        s = rng.uniform(*size) * W; x, y = rng.uniform(c.x0 - .05 * W, c.x1 + .05 * W), rng.uniform(c.y0 - .05 * Hh, c.y1 + .05 * Hh); a = rng.normal(0, lean) + np.pi / 2; u = np.array([np.cos(a), np.sin(a)]); v = np.array([-u[1], u[0]]); L = s * stretch * rng.uniform(.7, 1.3); w = s * rng.uniform(.25, .60)
        P = np.array([np.zeros(2), u * L * .45 + v * w, u * L, u * L * .55 - v * w * rng.uniform(0, .7)]) - u * L * .5; c.poly(P + [x, y], cols[rng.integers(len(cols))], rng.uniform(*op), blur=rng.choice([.0008, .0012, .006]) * W)


def fold(c, pts, w=.03, o=.5, side=1, line=.9, lw=.0016, col=DEEP, lcol=LINE, taper=(.45, .10), n=60):
    """One drapery fold: pencil line with a soft shadow washed to one side and a thin light on the other."""
    P = curve(np.array(pts, float), n); W = c.x1 - c.x0; t = np.linspace(0, 1, n); k = np.clip(t / max(taper[0], 1e-3), 0, 1) * np.clip((1 - t) / max(taper[1], 1e-3), 0, 1) ** .5
    d = np.gradient(P, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); nn = np.stack([-d[:, 1], d[:, 0]], 1) * side
    for q, a in ((1.0, .34), (.55, .40), (.25, .45)): c.poly(np.vstack([P, (P + nn * (w * q * k)[:, None])[::-1]]), col, o * a, blur=w * .10)
    c.poly(np.vstack([P, (P - nn * (w * .22 * k)[:, None])[::-1]]), "#FFFFFF", .55 * o, blur=w * .04); c.stroke(P, lw * W, lcol, line, taper=(taper[0] * .8, taper[1]), n=n)


def white():
    c = Canvas(0, 1, 0, 1, 1024, hexc(PAPER)); r = np.random.default_rng(1); facets(c, r, 90); grain(c); c.save(OUT + "/T_YX_Cloth_White.png")


def train():
    c = Canvas(0, 1, 0, 1, 2048, hexc(PAPER)); r = np.random.default_rng(4); X, Y = c.grid(); facets(c, r, 120, (.05, .16), stretch=5.0, lean=.10); c.comp(np.clip((Y - .55) / .45, 0, 1) ** 1.5, "#DDD1E3", .60); c.comp(np.clip(.10 - Y, 0, 1) / .10, "#EADFEB", .35)
    for i in range(15):
        x0 = (i + .5) / 15 + r.uniform(-.024, .024); x1 = np.clip(x0 + r.normal(0, .012), .01, .99); y0 = r.uniform(.70, 1.0); y1 = r.choice([0, .02, .10, .24, .36], p=[.36, .2, .18, .14, .12]); m = x0 + (x1 - x0) * .5 + r.normal(0, .006)
        fold(c, [(x0, y0), (m, (y0 + y1) / 2), (x1, y1)], w=r.uniform(.016, .042), o=r.uniform(.35, .70), side=r.choice([-1, 1]), line=r.uniform(.30, .70), lw=.0010, taper=(.5, .04 if y1 < .05 else .4))
    for i in range(16): x = r.uniform(.03, .97); y = r.uniform(0, .30); fold(c, [(x, y + r.uniform(.10, .26)), (x + r.normal(0, .010), y + .05), (x + r.normal(0, .016), y)], w=.012, o=.45, side=r.choice([-1, 1]), line=.45, lw=.0008, taper=(.6, .1))
    grain(c); c.save(OUT + "/T_YX_Train.png")


def sleeve():
    c = Canvas(0, 1, 0, 1, 2048, hexc(PAPER)); r = np.random.default_rng(6); X, Y = c.grid(); facets(c, r, 100, (.05, .18), stretch=3.4, lean=.16); c.comp(np.clip((Y - .62) / .38, 0, 1), "#D8CCDF", .60)
    for i in range(22):
        x0 = (i + .5) / 22 + r.uniform(-.018, .018); x1 = x0 + r.normal(0, .02); y0 = r.uniform(.62, .98); y1 = r.choice([.02, .06, .2, .34], p=[.4, .2, .2, .2]); fold(c, [(x0, y0), ((x0 + x1) / 2 + r.normal(0, .008), (y0 + y1) / 2), (x1, y1)], w=r.uniform(.014, .034), o=r.uniform(.35, .7), side=r.choice([-1, 1]), line=r.uniform(.35, .75), lw=.0011, taper=(.45, .08))
    c.comp(np.clip(1 - np.abs(Y - .030) / .004, 0, 1), "#E9DCD2", .5); grain(c); c.save(OUT + "/T_YX_Sleeve.png")


def skirt():
    NP = 20; c = Canvas(0, 1, 0, 1, 4096, hexc(PAPER), ppv=1024); r = np.random.default_rng(8); X, Y = c.grid(); facets(c, r, 150, (.010, .035), stretch=9.0, lean=.03)
    p = (X * NP) % 1.0; e = np.minimum(p, 1 - p); dn = np.clip((1.02 - Y) / .9, 0, 1)
    c.comp(np.exp(-(e / .085) ** 2) * (.55 + .45 * dn), "#BFB2CB", .62); c.comp(np.exp(-((p - .24) / .16) ** 2) * dn, "#E3D8E7", .55); c.comp(np.exp(-((p - .62) / .15) ** 2), "#FFFFFF", .75)
    c.comp(np.clip(1 - e / .011, 0, 1) * np.clip((1.0 - Y) / .10, 0, 1), "#9A8DAA", .80); c.comp(np.clip((Y - .72) / .28, 0, 1) ** 1.4, "#D2C6DB", .65)
    for k in range(NP):
        for j in range(2): x = (k + r.uniform(.2, .8)) / NP; y0 = r.uniform(.5, .98); c.stroke([(x, y0), (x + r.normal(0, .002), y0 - .2), (x + r.normal(0, .004), y0 - r.uniform(.3, .5))], .00055, "#B7ABC4", .6, (.3, .5))
    c.comp(np.clip(1 - np.abs(Y - .032) / .0035, 0, 1), "#C9BBCB", .55); grain(c, k=.008); c.save(OUT + "/T_YX_Skirt.png")


def bodice():
    c = Canvas(0, 1, 0, 1, 2048, hexc(PAPER)); r = np.random.default_rng(9); X, Y = c.grid(); facets(c, r, 60, (.05, .14), stretch=1.6, lean=.5)
    for d in (.100, .235, .5, .765, .900): c.stroke([(d, 0), (d + (.5 - d) * .012, .5), (d, 1)], .0016, "#A395B2", .75, (.02, .02)); c.stroke([(d + .003, 0), (d + .003, 1)], .006, "#D8CCDF", .5, blur=.002)
    c.comp(np.clip((.32 - Y) / .32, 0, 1), "#E4D9E8", .45); c.comp(np.exp(-((Y - .52) / .09) ** 2) * (np.exp(-((np.minimum(X, 1 - X) - .075) / .05) ** 2)), "#D9CDE0", .60)
    for i in range(18): x = r.uniform(0, 1); y = r.uniform(.05, .5); fold(c, [(x, y), (x + r.normal(0, .02), y + .06), (x + r.normal(0, .03), y + .12)], w=.010, o=.35, side=r.choice([-1, 1]), line=.35, lw=.0007, taper=(.5, .5))
    grain(c); c.save(OUT + "/T_YX_Bodice.png")


def collar():
    """u runs around the shoulders (0.5 = front centre), v from the rolled edge down."""
    c = Canvas(0, 1, 0, 1, 2048, hexc(PAPER)); r = np.random.default_rng(10); X, Y = c.grid(); facets(c, r, 90, (.04, .13), stretch=1.8, lean=.9)
    for sg in (-1, 1):
        for i in range(9): a = .5 + sg * r.uniform(.012, .05); b = .5 + sg * r.uniform(.10, .30); y0 = r.uniform(.45, .72); fold(c, [(a, y0), ((a + b) / 2, y0 - r.uniform(.02, .10)), (b, y0 - r.uniform(.10, .42))], w=.028, o=.45, side=sg * r.choice([-1, 1]), line=.55, lw=.0009, taper=(.1, .7))
        for i in range(6): x = .5 + sg * r.uniform(.20, .32); fold(c, [(x, .62), (x + r.normal(0, .02), .35), (x + r.normal(0, .03), .06)], w=.022, o=.40, side=r.choice([-1, 1]), line=.40, lw=.0008, taper=(.6, .2))
    c.comp(np.clip((Y - .60) / .14, 0, 1), "#E3D8E8", .40); c.comp(np.clip(1 - np.abs(Y - .055) / .004, 0, 1), "#E2D2C6", .7); grain(c); c.save(OUT + "/T_YX_Collar.png")


def dark():
    c = Canvas(0, 1, 0, 1, 1024, hexc("#645C70")); r = np.random.default_rng(12); X, Y = c.grid(); facets(c, r, 90, (.05, .20), ("#756C82", "#565063", "#6E657B", "#4F495C"), (.18, .45), stretch=4.0, lean=.12)
    for i in range(34): x = r.uniform(0, 1); w = r.uniform(.004, .022); y0, y1 = r.uniform(.5, 1), r.uniform(0, .5); c.stroke([(x, y0), (x + r.normal(0, .02), (y0 + y1) / 2), (x + r.normal(0, .02), y1)], w, ["#7D748B", "#4A4456", "#8A8198"][i % 3], r.uniform(.15, .45), (.4, .4), blur=.003)
    for i in range(16): x = r.uniform(0, 1); c.stroke([(x, 1), (x + r.normal(0, .01), .5), (x + r.normal(0, .02), 0)], .0014, "#3F394A", .6, (.2, .1))
    grain(c, k=.03); c.save(OUT + "/T_YX_Cloth_Dark.png")


def ribbon():
    c = Canvas(0, 1, 0, 1, 1024, hexc("#5B5266")); r = np.random.default_rng(14); X, Y = c.grid(); facets(c, r, 40, (.10, .35), ("#6B6277", "#4C4557", "#746B82"), (.2, .5), stretch=2.4, lean=.4)
    for i in range(60): x = r.uniform(0, 1); y = r.uniform(0, 1); c.stroke([(x, y), (x + r.normal(0, .02), y - .2), (x + r.normal(0, .03), y - .4)], r.uniform(.003, .012), ["#7E748D", "#463F50"][i % 2], .28, (.4, .4), blur=.002)
    e = np.minimum(X, 1 - X); c.comp(np.clip(1 - np.abs(e - .055) / .008, 0, 1), "#817791", .55); c.comp(np.clip((Y - .85) / .15, 0, 1), "#3C3546", .45); grain(c, k=.03); c.save(OUT + "/T_YX_Ribbon.png")


def boot():
    c = Canvas(0, 1, 0, 1, 2048, hexc("#FAF5F8")); r = np.random.default_rng(16); X, Y = c.grid(); facets(c, r, 60, (.06, .20), stretch=1.8, lean=.5, op=(.10, .28))
    # v 1 = shaft top, ankle near .62, foot below. seams (S07)
    for x in (.0, .5, 1.0): c.stroke([(x, 1), (x, .30)], .0016, "#A99DB8", .8); c.stroke([(x + .006, 1), (x + .006, .30)], .0012, "#D3C8DB", .7)
    for i in range(26): y = r.normal(.62, .07); x = r.uniform(0, 1); l = r.uniform(.06, .20); fold(c, [(x, y), (x + l * .5, y + r.normal(0, .012)), (x + l, y + r.normal(0, .02))], w=.016, o=.45, side=r.choice([-1, 1]), line=.5, lw=.0008, taper=(.4, .4))
    c.stroke([(0, .36), (.18, .40), (.35, .52), (.5, .57), (.65, .52), (.82, .40), (1, .36)], .0018, "#A599B4", .8); c.stroke([(0, .27), (.5, .30), (1, .27)], .0016, "#A599B4", .7); c.comp(np.clip((Y - .90) / .10, 0, 1), "#D6CADD", .75); grain(c); c.save(OUT + "/T_YX_Boot.png")


if __name__ == "__main__":
    for k, f in dict(white=white, train=train, sleeve=sleeve, skirt=skirt, bodice=bodice, collar=collar, dark=dark, ribbon=ribbon, boot=boot).items():
        if ONLY is None or k in ONLY: f(); print("cloth", k, flush=True)
