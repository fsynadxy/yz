# -*- coding: utf-8 -*-
"""Garment geometry kit: lofts through control rings, double sided cloth shells, tubes, strips."""
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from yx_common import *


# ------------------------------------------------------------------ body queries
class Body:
    def __init__(self, arms=False):
        d = np.load(WORK + "/body_cache.npz"); V, F, w = d["V"], d["F"], d["warm"]
        fs = [[int(i) for i in f if i >= 0] for f in F]
        if not arms: fs = [f for f in fs if max(w[i] for i in f) < .5]
        self.V = V; self.F = fs; self.t = BVHTree.FromPolygons([tuple(v) for v in V], fs)

    def radius(self, phi, z, c=(0, 0)):
        """Distance from the vertical axis c to the skin in direction phi (0 = front, 90 = her left)."""
        phi = np.radians(np.asarray(phi, float)).ravel(); z = np.broadcast_to(np.asarray(z, float), phi.shape)
        out = np.empty(len(phi))
        for i, (a, h) in enumerate(zip(phi, z)):
            d = Vector((np.sin(a), -np.cos(a), 0)); o = Vector((c[0], c[1], h)) + d * .5
            hit = self.t.ray_cast(o, -d, .5); out[i] = .5 - hit[3] if hit[0] is not None else np.nan
        bad = np.isnan(out)
        if bad.any() and (~bad).any(): out[bad] = np.interp(np.where(bad)[0], np.where(~bad)[0], out[~bad])
        return out

    def push(self, P, gap):
        """Move points that are closer than gap to the skin (or inside) outwards."""
        P = P.copy(); g = np.broadcast_to(np.asarray(gap, float), (len(P),))
        for i, p in enumerate(P):
            q, n, _, d = self.t.find_nearest(Vector(p))
            if q is None: continue
            s = (Vector(p) - q).dot(n)
            if s < g[i]: P[i] = np.array(q + n * g[i]) if s < 0 or d < g[i] else P[i]
        return P


# ------------------------------------------------------------------ lofting
def resample_ring(R, n, closed):
    """Control points -> n samples, uniform in the control parameter (keeps corners in place)."""
    R = np.asarray(R, float); k = len(R)
    if closed:
        cs = CubicSpline(np.arange(k + 1), np.vstack([R, R[:1]]), bc_type="periodic"); return cs(np.arange(n) / n * k)
    return CubicSpline(np.arange(k), R, bc_type="natural")(np.linspace(0, k - 1, n))


def loft(rings, nu, nv, closed=True, rows=None, kind="cubic"):
    """rings: (R, K, 3) control net. Returns V (nv, nu, 3) and the row parameter."""
    A = np.stack([resample_ring(r, nu, closed) for r in rings]); R = len(rings)
    if rows is None:
        d = np.linalg.norm(np.diff(A, axis=0), axis=2).mean(1); rows = np.r_[0, np.cumsum(d)]
    rows = np.asarray(rows, float); t = np.linspace(rows[0], rows[-1], nv)
    f = CubicSpline(rows, A, axis=0, bc_type="natural") if kind == "cubic" and R > 2 else PchipInterpolator(rows, A, axis=0) if R > 2 else (lambda q: A[0] + (A[1] - A[0]) * ((q - rows[0]) / (rows[-1] - rows[0]))[:, None, None])
    return f(t), (t - rows[0]) / (rows[-1] - rows[0])


def grid_normals(G, closed):
    du = np.roll(G, -1, 1) - np.roll(G, 1, 1) if closed else np.gradient(G, axis=1)
    dv = np.gradient(G, axis=0); return unit(np.cross(du, dv))


def arc_uv(G, closed):
    """Arc length parametrisation in metres, shared u per column (mean)."""
    du = np.linalg.norm(np.diff(np.concatenate([G, G[:, :1]], 1) if closed else G, axis=1), axis=2)
    dv = np.linalg.norm(np.diff(G, axis=0), axis=2)
    u = np.c_[np.zeros(len(G)), np.cumsum(du, 1)]; v = np.r_[np.zeros((1, G.shape[1])), np.cumsum(dv, 0)]
    return u, v


def shell(name, G, collection, mats, thick=.0016, closed=False, uv=None, out=1, edges=("v0", "v1", "u0", "u1"), ao=None, taper=None, double=True):
    """Double sided cloth from a (nv, nu, 3) grid.
    mats = (outer, inner, edge). out=+1 keeps the grid normal as the outside. uv: (nv, nu[+1], 2)."""
    if LOD > 1 and min(G.shape[:2]) > 8:                 # realtime: thin the grid, keep every border line
        k = int(round(G.shape[1] / 220 * 0)) or 2; iv = np.unique(np.r_[np.arange(0, G.shape[0], 2), G.shape[0] - 1]); ju = np.arange(0, G.shape[1], k) if closed else np.unique(np.r_[np.arange(0, G.shape[1], k), G.shape[1] - 1])
        if closed and G.shape[1] % k: ju = ju[:-1]
        vv = np.linspace(1, 0, G.shape[0])[iv]; uu = np.r_[ju / G.shape[1], 1.0] if closed else np.linspace(0, 1, G.shape[1])[ju]
        if uv is None: uv = np.stack(np.meshgrid(uu, vv), -1)
        if ao is not None: ao = ao[iv][:, ju]
        if taper is not None: taper = taper[iv][:, ju]
        G = G[iv][:, ju]
    nv, nu = G.shape[:2]; n = grid_normals(G, closed) * out
    th = np.full((nv, nu), thick) if taper is None else thick * taper
    A = G + n * (th / 2)[..., None]; B = G - n * (th / 2)[..., None]
    V = np.vstack([A.reshape(-1, 3), B.reshape(-1, 3)]) if double else A.reshape(-1, 3)
    id_ = lambda i, j, s=0: s * nv * nu + i * nu + (j % nu)
    if uv is None:
        u = np.linspace(0, 1, nu + (1 if closed else 0)); v = np.linspace(1, 0, nv); uv = np.stack(np.meshgrid(u, v), -1)
    F, M, U = [], [], []
    def q(a, b, c, d, m, ua, ub, uc, ud):
        F.append((a, b, c, d)); M.append(m); U.extend((ua, ub, uc, ud))
    ju = nu if closed else nu - 1
    for i in range(nv - 1):
        for j in range(ju):
            uu = uv[i, j], uv[i, j + 1], uv[i + 1, j + 1], uv[i + 1, j]
            a, b, c, d = id_(i, j), id_(i, j + 1), id_(i + 1, j + 1), id_(i + 1, j)
            if out > 0: q(a, b, c, d, 0, *uu)
            else: q(d, c, b, a, 0, *uu[::-1])
            if double:
                a, b, c, d = id_(i, j, 1), id_(i, j + 1, 1), id_(i + 1, j + 1, 1), id_(i + 1, j, 1)
                if out > 0: q(d, c, b, a, 1, *uu[::-1])
                else: q(a, b, c, d, 1, *uu)
    # orientation test: cross(du, dv) points along +n for (i,j)->(i,j+1)->(i+1,j+1)
    sharp = []
    if double:
        def rim(pts, uvs, flip):
            for k in range(len(pts) - 1):
                (a, b), (c, d) = pts[k], pts[k + 1]
                f = (a, c, d, b); w = (uvs[k], uvs[k + 1], uvs[k + 1], uvs[k])
                if flip: f, w = f[::-1], w[::-1]
                q(*f, 2, *w); sharp.append((a, c)); sharp.append((b, d))
        cols = list(range(nu)) + ([0] if closed else [])
        ucol = lambda i: [uv[i, j] for j in range(len(cols))]
        if "v0" in edges: rim([(id_(0, j), id_(0, j, 1)) for j in cols], ucol(0), out < 0 or True and out < 0)
        if "v1" in edges: rim([(id_(nv - 1, j), id_(nv - 1, j, 1)) for j in cols], ucol(-1), out > 0)
        if not closed:
            if "u0" in edges: rim([(id_(i, 0), id_(i, 0, 1)) for i in range(nv)], [uv[i, 0] for i in range(nv)], out > 0)
            if "u1" in edges: rim([(id_(i, nu - 1), id_(i, nu - 1, 1)) for i in range(nv)], [uv[i, nu - 1] for i in range(nv)], out < 0)
    o = mesh_obj(name, V, F, uvs=np.array(U), collection=collection, mats=[m for m in mats if m], mat_index=np.minimum(M, len([m for m in mats if m]) - 1))
    mark_sharp(o, sharp)
    ao_ = np.ones(len(V)) if ao is None else (np.r_[ao.ravel(), ao.ravel()] if double else ao.ravel()); set_attr(o.data, "AO", ao_)
    return o


def mark_sharp(o, pairs):
    if not pairs: return
    me = o.data; S = {tuple(sorted(p)) for p in pairs}
    ev = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", ev); ev = ev.reshape(-1, 2)
    f = np.array([tuple(sorted(e)) in S for e in ev.tolist()])
    a = me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE"); a.data.foreach_set("value", f); me.update()


# ------------------------------------------------------------------ strips that lie on a grid surface
def frame_path(P, N):
    T = unit(np.gradient(P, axis=0)); N = unit(N - (N * T).sum(1, keepdims=True) * T); return T, N, np.cross(T, N)


def ribbon(P, N, w, th, taper=None):
    """Rounded flat strip along P with surface normals N. returns V, F, UV(per vertex)."""
    P = np.asarray(P, float); N = np.asarray(N, float)
    if LOD > 1 and len(P) > 12: i = np.unique(np.r_[np.arange(0, len(P), 3), len(P) - 1]); P, N = P[i], N[i]; taper = None if taper is None else np.asarray(taper)[i]
    T, N, B = frame_path(P, N); n = len(P)
    k = np.ones(n) if taper is None else np.asarray(taper, float)
    prof = np.array([(-1, 0), (-.82, .75), (0, 1), (.82, .75), (1, 0), (0, -.35)]) if LOD == 1 else np.array([(-1, 0), (0, 1), (1, 0)]); m = len(prof)
    V = np.concatenate([P[:, None] + B[:, None] * (prof[:, 0] * w / 2)[None, :, None] * k[:, None, None] + N[:, None] * (prof[:, 1] * th)[None, :, None] * np.maximum(k, .35)[:, None, None]], 1).reshape(-1, 3)
    F = []
    for i in range(n - 1):
        for j in range(m):
            a, b = i * m + j, i * m + (j + 1) % m; F.append((a, b, b + m, a + m))
    F += [tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    U = np.array([(j / (m - 1), L[i]) for i in range(n) for j in range(m)]); return V, F, U


def tube(P, r, m=6, caps=True, up=(0, 0, 1)):
    P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P),))
    if LOD > 1 and len(P) > 12: i = np.unique(np.r_[np.arange(0, len(P), 3), len(P) - 1]); P, r, m = P[i], r[i], min(m, 4)
    n = len(P); T = unit(np.gradient(P, axis=0))
    N = np.empty_like(P); u = np.array(up, float); v = np.cross(T[0], u); v = v if np.linalg.norm(v) > 1e-3 else np.cross(T[0], [1, 0, 0]); N[0] = v / np.linalg.norm(v)
    for i in range(1, n): q = N[i - 1] - (N[i - 1] @ T[i]) * T[i]; N[i] = q / max(np.linalg.norm(q), 1e-9)
    B = np.cross(T, N); a = np.arange(m) / m * 2 * np.pi
    V = (P[:, None] + (N[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]) * r[:, None, None]).reshape(-1, 3)
    F = grid_faces(n, m, close_v=True)
    if caps: F += [tuple(range(m)), tuple(range((n - 1) * m, n * m))[::-1]]
    return V, F


class Bag:
    """Collects many small pieces into one mesh."""

    def __init__(self): self.V, self.F, self.U, self.M, self.n = [], [], [], [], 0

    def add(self, V, F, U=None, m=0):
        V = np.asarray(V, float); self.F += [tuple(int(i) + self.n for i in f) for f in F]; self.V.append(V); self.M += [m] * len(F)
        self.U.append(np.zeros((len(V), 2)) if U is None else np.asarray(U, float)); self.n += len(V)

    def mirror(self):
        V = np.vstack(self.V); n = len(V); self.V.append(V * np.array([-1, 1, 1])); self.F += [tuple(i + n for i in f[::-1]) for f in list(self.F)]
        self.U.append(np.vstack(self.U)); self.M += list(self.M); self.n += n

    def make(self, name, collection, mats, smooth=True):
        if not self.V: return None
        o = mesh_obj(name, np.vstack(self.V), self.F, uvs=np.vstack(self.U), collection=collection, mats=mats, mat_index=self.M, smooth=smooth)
        set_attr(o.data, "AO", np.ones(self.n)); return o


class Parts:
    """A Bag per garment: add() goes to the current part, make() returns one object for each."""

    def __init__(self, part): self.B, self.part = {}, part
    def to(self, part): self.part = part; return self
    def add(self, *a, **k): self.B.setdefault(self.part, Bag()).add(*a, **k)
    def mirror(self): [b.mirror() for b in self.B.values()]
    def make(self, name, *a, **k): return [b.make(f"{name}_{p}", *a, **k) for p, b in self.B.items()]


def grid_sample(G, u, v, closed=False):
    """Bilinear point on a (nv, nu, 3) grid; u, v in 0..1."""
    nv, nu = G.shape[:2]; H = np.concatenate([G, G[:, :1]], 1) if closed else G; mu = H.shape[1] - 1
    x = np.clip(np.asarray(u, float), 0, 1) * mu; y = np.clip(np.asarray(v, float), 0, 1) * (nv - 1)
    i = np.minimum(x.astype(int), mu - 1); j = np.minimum(y.astype(int), nv - 2); a = (x - i)[..., None]; b = (y - j)[..., None]
    return (H[j, i] * (1 - a) + H[j, i + 1] * a) * (1 - b) + (H[j + 1, i] * (1 - a) + H[j + 1, i + 1] * a) * b
