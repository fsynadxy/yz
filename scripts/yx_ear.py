# -*- coding: utf-8 -*-
"""银星 - ear, sculpted from the side view F03 and the front view F01 (head-local mm: y depth, z height).
Front: relief over the outline (helix, scapha, antihelix, concha, tragus, lobe); back: closed shell that runs into the head."""
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

OUT = np.array([(5.0, 38.0), (10.5, 35.6), (16, 37.6), (21, 40.6), (26, 44.2), (31, 48.6), (35.4, 54), (38.6, 61), (39.9, 68.5), (38.9, 75.2), (35.4, 80.6), (30.4, 83.3), (25, 83.2), (19.6, 80.8), (15.2, 76.6), (11.8, 70.8), (9.0, 63.5), (6.6, 55.0), (5.0, 46.0)])
C = np.array([21.5, 60.0])
CONCHA = np.array([(17.0, 69), (21, 67), (25, 63.5), (28, 59), (27.4, 54.8), (24.5, 51.6), (20.5, 50.6), (16, 50.8), (12, 49), (9.6, 48.2), (9.0, 50), (10.2, 52.4), (13.0, 54.4), (13.9, 57), (13.6, 59.6), (15, 60.8), (17.4, 60.4), (18.6, 60.6), (17.2, 63.4), (16.6, 66.2)])
CYMBA = np.array([(17.0, 69), (21, 67), (25, 63.5), (28, 59), (27.6, 56), (24, 60), (20, 60.4), (17.4, 63), (16.6, 66.2)])
DEEP = np.array([(15, 60.8), (13.6, 59.6), (13.9, 57), (13.0, 54.4), (10.2, 52.4), (9.0, 50), (9.6, 48.2), (12, 49), (15, 51), (17, 54), (17.8, 57.5), (17.0, 60)])
SCAPHA = np.array([(20, 74.8), (24, 78.2), (28, 79.2), (32, 77.6), (35, 73.6), (36.7, 67.5), (36, 60.5), (33, 54), (28.5, 49.6), (23, 47.2)])
FOSSA = np.array([(20.4, 74), (24, 77), (27, 74.6), (27.4, 71.4), (24.6, 69.6), (21.4, 70.8)])
ANTI = np.array([(16, 49.2), (22, 49.6), (27, 52.4), (30, 57.4), (30.2, 63), (28.6, 67.6), (29.4, 72.4), (32, 76)])
_rx = PchipInterpolator([34, 37, 40, 43, 50, 60, 70, 76, 80, 84], [50.5, 52.5, 55.0, 58.4, 66.5, 75.0, 79.6, 80.2, 78.6, 75.0])         # x of the rear rim (F01)


def closed(P, n):
    P = np.vstack([P, P[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** .5)]; q = CubicSpline(d, P, bc_type="periodic")(np.linspace(0, d[-1], 1200)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; s = np.linspace(0, L[-1], n, endpoint=False); return np.stack([np.interp(s, L, q[:, i]) for i in (0, 1)], 1)


def _inside(p, P):
    x, y = p.T; c = np.zeros(len(p), bool)
    for a, b in zip(P, np.roll(P, -1, 0)): c ^= ((a[1] > y) != (b[1] > y)) & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
    return c


def _dist(p, P, loop=True):
    Q = np.vstack([P, P[:1]]) if loop else P; d = np.full(len(p), 1e9)
    for a, b in zip(Q[:-1], Q[1:]): u = np.clip(((p - a) @ (b - a)) / max((b - a) @ (b - a), 1e-9), 0, 1); d = np.minimum(d, np.linalg.norm(p - a - u[:, None] * (b - a), axis=1))
    return d


def _pit(p, P, soft): d = _dist(p, P) * np.where(_inside(p, P), 1, -1); t = np.clip((d + soft * .5) / soft, 0, 1); return t * t * (3 - 2 * t)


def build(head_x, n=60, lod=1):
    """head_x(y, z) -> x of the head surface.  Returns V (mm), F, front flag."""
    if lod > 1: n = 32
    O = closed(OUT, n); f = np.array([0, .16, .32, .46, .58, .68, .76, .83, .89, .94, .98, 1.0] if lod == 1 else [0, .3, .54, .72, .86, .95, 1.0]); fine = closed(OUT, 400)
    def front(p):
        hx = head_x(p[:, 0], p[:, 1]); e = np.interp(p[:, 1], [35, 38, 46, 55, 63.5, 70.8, 76.6, 81, 84], [7, 5, 5, 6.6, 9, 11.8, 15.2, 20, 26]); r = np.interp(p[:, 1], [35, 38, 41, 44.2, 48.6, 54, 61, 68.5, 75.2, 80.6, 84], [12, 17, 21.5, 26, 31, 35.4, 38.6, 39.9, 38.9, 35.4, 30]); d = np.clip((p[:, 0] - e) / np.maximum(r - e, 4), 0, 1)
        b = hx + np.maximum(_rx(np.clip(p[:, 1], 34, 84)) - hx, 1.5) * d ** 1.15 + .5; q = _dist(p, fine); rear = np.clip((d - .12) / .3, 0, 1)
        h = 1.7 * np.exp(-((q - 2.0) / 1.7) ** 2) * rear - 1.5 * np.exp(-(_dist(p, SCAPHA, False) / 1.9) ** 2) * rear + 1.5 * np.exp(-(_dist(p, ANTI, False) / 2.3) ** 2) - 2.6 * _pit(p, CONCHA, 6.0) * np.clip(d * 3, .25, 1) - .9 * _pit(p, FOSSA, 3) + 1.3 * np.exp(-(((p[:, 0] - 11.6) / 2.6) ** 2 + ((p[:, 1] - 57.0) / 3.4) ** 2)) + 1.2 * np.exp(-(((p[:, 0] - 12) / 6) ** 2 + ((p[:, 1] - 41.5) / 4.5) ** 2))
        return np.maximum(b + h, hx + .35 + .5 * np.clip(q, 0, 1) * 0)
    V = [np.r_[front(C[None])[0], C]]; F = []; m = len(f) - 1
    for k in range(1, m + 1): p = C + (O - C) * f[k]; V += list(np.c_[front(p) - (1.0 if k == m else .25 if k == m - 1 and lod == 1 else 0), p])
    rim = np.array(V[-n:]); fr = len(V)
    for g, t in ((.965, .38), (.86, .72), (.72, 1.0)):                                     # back of the ear
        p = C + (O - C) * g; hx = head_x(p[:, 0], p[:, 1]); V += list(np.c_[(rim[:, 0] - 2.4) * (1 - t) + (hx - 3.0) * t, p])
    V = np.array(V); F += [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    for k in range(m + 2): a = 1 + k * n; F += [(a + j, a + n + j, a + n + (j + 1) % n, a + (j + 1) % n) for j in range(n)]
    return V, F, np.arange(len(V)) < fr


def paint(c):
    """Pencil drawing of the ear on a canvas in (y, z) mm (F03)."""
    from yx_paint import hexc
    c.rgb[:] = hexc("#FAEBEE"); c.blob(22, 60, 17, 24, "#FBEEF0", .8, 2.4); rim = closed(OUT, 160)
    c.poly(SCAPHA_BAND, "#E9CCD5", .55, blur=1.0); c.poly(FOSSA, "#E6C6D0", .75, blur=.9); c.poly(CONCHA, "#E3C1CC", .72, blur=.5); c.poly(CYMBA, "#D9B1BF", .62, blur=.9); c.poly(DEEP, "#CFA0B0", .80, blur=.7)
    c.stroke(SCAPHA[:9], .75, "#C895A6", .55, (.15, .6), blur=.22); c.stroke(np.array([(20.2, 75), (18, 72), (16.8, 69), (16.5, 65.8), (18.4, 62), (21, 60)]), .55, "#B98496", .75, (.35, .45)); c.stroke(SCAPHA[:5], .42, "#B07C90", .75, (.35, .7))
    c.stroke(np.array([(17.2, 68.8), (21, 67), (25, 63.6), (27.8, 59.6), (27.4, 55), (24.4, 51.8), (20.4, 50.6), (16, 50.8), (12, 49)]), .5, "#B98496", .70, (.25, .35)); c.stroke(np.array([(17.6, 60.2), (15, 60.9), (13.6, 59.4), (13.9, 57), (13, 54.4), (10.4, 52.5), (9.0, 50), (9.7, 48.2), (12, 49), (14, 50.4)]), .62, "#A8707F", .85, (.3, .35))
    c.stroke(np.array([(30.5, 71), (31.6, 64), (30.8, 57), (27.6, 51.4)]), 1.6, "#E9CCD5", .55, (.4, .4), blur=.7); c.stroke(np.array([(8, 44.6), (13, 45.6), (18, 45.4)]), 1.2, "#F0D7DE", .7, (.4, .4), blur=.5)
    c.stroke(rim[60:140] * .93 + C * .07, 1.3, "#FFFAFB", .75, (.3, .3), blur=.4); c.blob(13, 41.5, 4.5, 2.6, "#FFF8F9", .7)


SCAPHA_BAND = np.vstack([SCAPHA, (SCAPHA[::-1] - C) * .86 + C])
