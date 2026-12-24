# -*- coding: utf-8 -*-
"""银星 - ornament kit (S08): star spires, crosses, four point stars, chains, pearls, crystal drops."""
import numpy as np
from yx_common import *
from yx_geo import *


def pinch(nodes, wmin, n=6, p=3.0):
    n = n if LOD == 1 else max(n // 2, 3)
    """nodes [(t, w)] -> dense profile, concave between the nodes like the S08 spires."""
    T, W = [], []
    for (t0, w0), (t1, w1) in zip(nodes[:-1], nodes[1:]):
        m = min(wmin, w0 if w0 > 0 else wmin, w1 if w1 > 0 else wmin)
        for u in np.arange(n) / n:
            a = (w0 - m) * (1 - u) ** p if w0 > m else (w0 - m) * (1 - u); b = (w1 - m) * u ** p if w1 > m else (w1 - m) * u
            T.append(t0 + (t1 - t0) * u); W.append(max(m + a + b, 0))
    T.append(nodes[-1][0]); W.append(nodes[-1][1]); return np.array(T), np.array(W)


def spire(nodes, L, wmin, depth=.62, dmin=.0, n=5):
    """Diamond section rod along -Z, from z=0 to z=-L. widths in metres."""
    T, W = pinch(nodes, wmin, n); W = np.maximum(W, 1.5e-5); D = np.maximum(W * depth, dmin)
    V = np.stack([np.stack([W, 0 * W, -T * L], 1), np.stack([0 * W, D, -T * L], 1), np.stack([-W, 0 * W, -T * L], 1), np.stack([0 * W, -D, -T * L], 1)], 1).reshape(-1, 3)
    return V, [f[::-1] for f in grid_faces(len(T), 4, close_v=True)]


def rot(V, ax, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    R = {"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax]
    return V @ np.array(R).T


def join(*parts):
    V, F, k = [], [], 0
    for v, f in parts: V.append(v); F += [tuple(int(i) + k for i in q) for q in f]; k += len(v)
    return np.vstack(V), F


def flip(p): return p[0], [f[::-1] for f in p[1]]


def ball(r, c=(0, 0, 0), nu=8, nv=6, sq=1.0):
    if LOD > 1: nu, nv = min(nu, 6), min(nv, 4)
    a = np.arange(nu) / nu * 2 * np.pi; V = [(0, 0, r * sq)]
    for i in range(1, nv):
        t = np.pi * i / nv; V += [(r * np.sin(t) * np.cos(x), r * np.sin(t) * np.sin(x), r * sq * np.cos(t)) for x in a]
    V.append((0, 0, -r * sq)); F = [(0, 1 + j, 1 + (j + 1) % nu) for j in range(nu)]
    for i in range(nv - 2):
        for j in range(nu): p = 1 + i * nu + j; q = 1 + i * nu + (j + 1) % nu; F.append((p, p + nu, q + nu, q))
    e = len(V) - 1; b = 1 + (nv - 2) * nu; F += [(e, b + (j + 1) % nu, b + j) for j in range(nu)]
    return np.array(V) + np.array(c), F


def drop(h, w, n=6, c=(0, 0, 0)):
    """Faceted crystal drop hanging from z=0 (top) to -h."""
    V = [(0, 0, 0)]; a = np.arange(n) / n * 2 * np.pi + np.pi / n
    for z, r in ((.16, .30), (.42, 1.0)): V += [(w * r * np.cos(x), w * r * np.sin(x), -h * z) for x in a]
    V.append((0, 0, -h)); F = [(0, 1 + (j + 1) % n, 1 + j)[::-1] for j in range(n)]
    F += [(1 + j, 1 + n + j, 1 + n + (j + 1) % n, 1 + (j + 1) % n) for j in range(n)]; e = len(V) - 1; F += [(e, 1 + n + (j + 1) % n, 1 + n + j) for j in range(n)]
    return np.array(V) + np.array(c), F


def cross(h, w, kind="A", d=.62):
    """Star cross hanging from the origin. h total height, w arm span."""
    k = w * .5
    if kind == "A":        # top tip, small star, arms, small star, long spike
        v = spire([(0, 0), (.13, w * .125), (.30, w * .20), (.50, w * .135), (1, 0)], h, w * .030, d); zc = .30
    elif kind == "B":      # belt / skirt cross
        v = spire([(0, 0), (.36, w * .24), (.64, w * .13), (1, 0)], h, w * .036, d); zc = .36
    elif kind == "S":      # slender necklace cross with two collars on every arm
        v = spire([(0, 0), (.08, w * .085), (.20, w * .060), (.32, w * .12), (.46, w * .055), (.74, w * .085), (1, 0)], h, w * .030, d); zc = .32
    else:                  # long pendant with a shaft
        v = spire([(0, 0), (.10, w * .11), (.17, w * .20), (.30, w * .24), (.39, w * .14), (.84, w * .19), (1, 0)], h, w * .036, d); zc = .30
    arm = lambda s: rot(spire([(0, w * .15), (.60, w * .105), (1, 0)], k, w * .026, d)[0], "y", 90 * s)
    base = spire([(0, w * .15), (.60, w * .105), (1, 0)], k, w * .026, d)[1]; z = np.array([0, 0, -h * zc])
    return join(v, (arm(1) + z, base), (arm(-1) + z, base))


def star(w, h, d=None, k=.22):
    """Four point star with a raised centre ridge (belt buckles, S09)."""
    d = d or min(w, h) * .13; P = []; m = 5
    tips = [(0, h / 2), (w / 2, 0), (0, -h / 2), (-w / 2, 0)]; mids = [(w * k * .5, h * k * .5), (w * k * .5, -h * k * .5), (-w * k * .5, -h * k * .5), (-w * k * .5, h * k * .5)]
    for i in range(4):
        a, c, b = np.array(tips[i]), np.array(mids[i]), np.array(tips[(i + 1) % 4])
        for t in np.arange(m) / m: P.append(a * (1 - t) ** 2 + 2 * c * t * (1 - t) * .62 + b * t ** 2)
    P = np.array(P); n = len(P); V = np.vstack([[(0, -d, 0)], np.c_[P[:, 0], np.full(n, -d * .18), P[:, 1]], np.c_[P[:, 0], np.full(n, d * .25), P[:, 1]], [(0, d * .25, 0)]])
    F = [(0, 1 + (i + 1) % n, 1 + i)[::-1] for i in range(n)] + [(1 + i, 1 + (i + 1) % n, 1 + n + (i + 1) % n, 1 + n + i)[::-1] for i in range(n)] + [(2 * n + 1, 1 + n + (i + 1) % n, 1 + n + i) for i in range(n)]
    return V, [f[::-1] for f in F]


def link(L=.0052, w=.0021, r=.00052, m=8, k=4):
    if LOD > 1: m, k = 6, 3
    a = np.arange(m) / m * 2 * np.pi; P = np.stack([np.cos(a) * w, 0 * a, np.sin(a) * L * .62], 1); V = []
    for i in range(m):
        T = unit(np.array([-np.sin(a[i]) * w, 0, np.cos(a[i]) * L * .62])); N = np.array([0, 1.0, 0]); B = np.cross(T, N)
        for j in range(k): b = j / k * 2 * np.pi + .4; V.append(P[i] + (N * np.cos(b) + B * np.sin(b)) * r)
    return np.array(V), grid_faces(m, k, close_u=True, close_v=True)


def place(part, p, normal=(0, -1, 0), up=(0, 0, 1)):
    """Local -Y is turned to `normal`, local Z towards `up`."""
    V, F = part; n = unit(np.array(normal, float)); u = np.array(up, float); u = unit(u - (u @ n) * n); x = np.cross(-n, u) * -1
    x = np.cross(u, -n) * -1; x = np.cross(-n, u)
    M = np.stack([x, -n, u], 1); return V @ M.T + np.array(p, float), F


def catenary(a, b, sag, n=40, out=(0, 0, 0)):
    a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, n)[:, None]; k = 4 * t * (1 - t)
    return a * (1 - t) + b * t + np.array([0, 0, -1.0]) * k * sag + np.array(out, float) * k


def chain(bag, P, m=0, step=.0046, bead=None, bead_every=0, bead_r=.0022, bm=1, scale=1.0):
    """Interlocked links along a polyline; optional pearls."""
    P = np.asarray(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; step = step * scale * (1.35 if LOD > 1 else 1); n = max(int(L[-1] / step), 2)
    s = (np.arange(n) + .5) / n * L[-1]; Q = np.stack([np.interp(s, L, P[:, i]) for i in range(3)], 1); T = unit(np.gradient(Q, axis=0)); lk = link(L=step * .96, w=.0015 * scale, r=.00054 * scale)
    for i in range(n):
        t = T[i]; h = np.array([0, -1.0, 0]) if abs(t[1]) < .9 else np.array([1.0, 0, 0]); nn = unit(np.cross(np.cross(t, h), t)); k = nn if i % 2 else np.cross(t, nn)
        if bead_every and i % bead_every == bead_every // 2: bag.add(*ball(bead_r, Q[i]), m=bm)
        else: bag.add(*place(lk, Q[i], k, t), m=m)


def pearls(bag, P, r, gap=.0012, m=0, sizes=(1.0,), crystal=None, wire=None):
    """Pearl string of varying sizes along a polyline."""
    P = np.asarray(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = 0.0; i = 0
    at = lambda q: np.array([np.interp(q, L, P[:, j]) for j in range(3)])
    while True:
        rr = r * sizes[i % len(sizes)]; s += rr
        if s + rr > L[-1]: break
        bag.add(*ball(rr, at(s), 9, 6), m=m); s += rr + gap; i += 1
    if wire is not None:
        n = max(int(L[-1] / .004), 6); q = np.linspace(0, L[-1], n); V, F = tube(np.array([at(x) for x in q]), .00045, 4); bag.add(V, F, m=wire)
