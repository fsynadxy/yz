# -*- coding: utf-8 -*-
"""银星 - spring bones for hair, cloth and pendants.  Pure numpy; tools/viewer/viewer.js runs the same steps from the same table (data/springs.json).

Every bone aims at a mix of two directions: the one it has when it turns with its parent, and the one it has in the standing figure.  So the
modelled shape is the exact rest state, nothing sags, and hair still hangs down when she bows.  Capsules on trunk and limbs push the chains out;
a capsule never acts deeper than the distance the chain has in the rest pose."""
import numpy as np
# prefix: stiffness and drag per 1/60 s, share of the standing direction, thickness (m), colliders, breeze, largest bend per bone (degrees)
PARAM = {"hair_fringe": (.20, .34, .15, 0, "", .10, 35), "hair_side": (.13, .28, .40, 0, "", .25, 45), "hair_front": (.060, .17, .80, .010, "torso arm", .5, 60), "hair_back": (.034, .13, .84, .020, "torso arm gown", 1.0, 60), "hair_ahoge": (.16, .12, 0, 0, "", .6, 40),
         "acc_ribbon": (.065, .16, .80, .004, "", .8, 60), "acc_bead": (.09, .07, 1.0, 0, "", .3, 80), "skirt_pendant": (.07, .07, 1.0, .006, "leg", .2, 80), "skirt": (.15, .28, .45, .012, "leg", .15, 45), "train": (.045, .17, .92, .015, "leg", .8, 60),
         "streamer": (.055, .15, .95, .008, "leg", .7, 60), "bow": (.085, .22, .90, .008, "leg", .4, 60), "sleeve": (.075, .20, .90, .030, "torso fore", .3, 57), "choker": (.09, .09, .8, .002, "", .1, 80)}
#           bone, from (0 head, 1 tail, or a point of the rest pose), to, radius
CAPS = {"torso": [("spine", 0, 1, .066), ("chest", 0, 1, .074), ("upperChest", 0, .8, .082), ("hips", 0, .6, .092)], "leg": [(s + b, 0, 1, r) for s in ("left", "right") for b, r in (("UpperLeg", .062), ("LowerLeg", .050))],
        "arm": [(s + b, 0, 1, r) for s in ("left", "right") for b, r in (("UpperArm", .040), ("LowerArm", .042))], "fore": [(s + "LowerArm", 0, .92, .046) for s in ("left", "right")],
        "gown": [("hips", (x0, .0, 1.08), (x1, y1, .42), .115) for x0, x1, y1 in ((0, 0, .125), (.045, .205, .165), (-.045, -.205, .165))]}


def table(C, rest=None):
    """rest: name -> head and tail of every bone (Blender axes, m), for runtimes that only know bone heads."""
    out = {"caps": [[b, a, e, r, k] for k, L in CAPS.items() for b, a, e, r in L], "chains": []}
    for k, (p, Q) in C.items(): out["chains"].append([k, p, len(Q) - 1, *next(PARAM[q] for q in sorted(PARAM, key=len, reverse=True) if k.startswith(q))])
    if rest: out["rest"] = {k: np.round(np.r_[v[0], v[1]], 5).tolist() for k, v in rest.items()}
    return out


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def turn(a, b):
    """(n, 3, 3) shortest rotations that take the unit vectors a to b."""
    c = np.cross(a, b); d = np.clip((a * b).sum(1), -.9999, 1); K = np.zeros((len(a), 3, 3)); K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -c[:, 2], c[:, 1], c[:, 2], -c[:, 0], -c[:, 1], c[:, 0]; return np.eye(3) + K + K @ K / (1 + d)[:, None, None]


class Springs:
    def __init__(self, T, J):
        """T table, J name -> (head, tail) of all bones in the rest pose."""
        self.caps = T["caps"]; at = lambda b, a: np.array(a, float) if isinstance(a, (list, tuple)) else np.array(J[b][0]) * (1 - a) + np.array(J[b][1]) * a; self.cp = [(at(b, a), at(b, e)) for b, a, e, r, k in self.caps]; self.names, par, lev, P = [], [], [], []
        for k, p, n, *q in T["chains"]:
            for i in range(n): self.names.append(f"{k}_{i + 1}"); par.append(f"{k}_{i}" if i else p); P.append(q); lev.append(i)
        self.ix = {k: i for i, k in enumerate(self.names)}; self.par = par; lv = np.zeros(len(par), int)
        for i, p in enumerate(par): lv[i] = lv[self.ix[p]] + 1 if p in self.ix else 0
        self.levels = [np.flatnonzero(lv == l) for l in range(lv.max() + 1)]; self.k, self.drag, self.g, self.rad = (np.array([q[j] for q in P], float) for j in range(4)); self.lim = np.radians([q[6] for q in P]); self.wind = np.array([q[5] for q in P], float) * (1 + np.array(lev)) / 4
        self.h, self.t = (np.array([J[n][j] for n in self.names], float) for j in (0, 1)); self.len = np.linalg.norm(self.t - self.h, axis=1); self.dir = unit(self.t - self.h); self.cur, self.prev = self.t.copy(), self.t.copy(); n = len(par); self.R = np.tile(np.eye(3), (n, 1, 1)); self.o = np.zeros((n, 3)); self.pR = self.R.copy(); self.phase = self.h[:, 0] * 4 + self.h[:, 1] * 3
        self.r = np.zeros((n, len(self.caps)))
        for c, ((a, b), (_, _, _, r, kind)) in enumerate(zip(self.cp, self.caps)): d = np.linalg.norm(self.t - self.near(self.t, a, b), axis=1); self.r[:, c] = [min(r + q[3], .985 * e) if kind in q[4].split() else 0 for q, e in zip(P, d)]

    @staticmethod
    def near(p, a, b): ab = b - a; u = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1); return a + u[:, None] * ab

    def step(self, D, t=0.0, T=None):
        """D name -> (R, o) of the body bones: rest point x moves to R x + o.  t time for the breeze, T loop length."""
        w = lambda f: 2 * np.pi * (round(f * T) / T if T else f) * t; gust = .00055 * self.wind[:, None] * (np.sin(w(.25) + self.phase)[:, None] * [.55, .5, 0] + np.sin(w(.6) + 1.7 * self.phase)[:, None] * [.45, .25, .05]); C = [(D[c[0]][0] @ a + D[c[0]][1], D[c[0]][0] @ b + D[c[0]][1]) for (a, b), c in zip(self.cp, self.caps)]
        for L in self.levels:
            pR = np.array([self.R[self.ix[self.par[i]]] if self.par[i] in self.ix else D[self.par[i]][0] for i in L]); pO = np.array([self.o[self.ix[self.par[i]]] if self.par[i] in self.ix else D[self.par[i]][1] for i in L])
            head = np.einsum("nij,nj->ni", pR, self.h[L]) + pO; own = np.einsum("nij,nj->ni", pR, self.dir[L]); g = self.g[L, None]; goal = unit(own * (1 - g) + self.dir[L] * g); ln = self.len[L, None]; cur = self.cur[L]
            x = cur + (cur - self.prev[L]) * (1 - self.drag[L, None]) + (head + goal * ln - cur) * self.k[L, None] + gust[L]; x = head + unit(x - head) * ln
            for c, (a, b) in enumerate(C):
                r = self.r[L, c]
                if not r.any(): continue
                q = self.near(x, a, b); d = np.linalg.norm(x - q, axis=1); m = d < r
                if m.any(): x[m] = q[m] + (x[m] - q[m]) * (r[m] / np.maximum(d[m], 1e-6))[:, None]; x[m] = head[m] + unit(x[m] - head[m]) * ln[m]
            n = unit(x - head); c = (own * n).sum(1); m = c < np.cos(self.lim[L])
            if m.any(): a = self.lim[L][m, None]; n[m] = own[m] * np.cos(a) + unit(n[m] - own[m] * c[m, None]) * np.sin(a); x[m] = head[m] + n[m] * ln[m]
            self.prev[L] = cur; self.cur[L] = x; R = turn(own, n) @ pR; self.R[L] = R; self.pR[L] = pR; self.o[L] = head - np.einsum("nij,nj->ni", R, self.h[L])

    def local(self):
        """Rotation of every bone against its parent, in model axes."""
        return {k: self.pR[i].T @ self.R[i] for i, k in enumerate(self.names)}
