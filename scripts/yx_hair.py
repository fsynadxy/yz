# -*- coding: utf-8 -*-
"""银星 - hair in the eight layers of the art book (L01-L08), built from designed clumps.

  L08 crown      wide leaf shaped clumps that rise out of the parting and overlap like petals
  L01 fringe     blades traced on H01 (pixel lists below), needle tips that cross and flick outwards
  L02 side       curved blades in front of the ears, their tips lie on the cheeks
  L03 locks      ribbons that fall in front of the shoulders to the belt
  L04 back       mantle = continuation of the crown clumps + split ends + calm dark inner volume
  L05 flyaways   long loops that open the silhouette (A01, H01)
  L06 arc        the loop on top
  L07 crossing   ribbons that cross the mantle in its lower half

Scalp part: head-local millimetres (x her left, y depth, z up from the chin); below: world metres.
Sources: H01 (.2929 mm/px), H03 (.4425 mm/px), A01/A03/A04 for length and volume.

Vertex attributes for rigging and simulation: STRAND strand of the object, RING cross section, CLUMP bundle that moves together (stable numbers):
   0 stays with the head (cap, fringe, side fringe, arc, short hairs)
  11 12 13 front locks, her left: inner, middle, outer      21 22 23 her right          front_L1..3, front_R1..3
  14 / 24  sweeping strands beside the sleeves               sweep_L, sweep_R
  30       centre of the back                                back_C
  31 .. 34 back, her left: centre -> side, 34 = the big waves beside the sleeve          41 .. 44 her right          back_L1..4, back_R1..4
Strands of one bundle may cross each other; strands of neighbouring bundles lie side by side.
data/hair_bundles.json holds the centre line of every bundle, 13 points from the head to the tips, in final world coordinates."""
import json
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator, RegularGridInterpolator
from yx_common import *
from yx_geo import *

COL = "YX_Hair"
RNG = np.random.default_rng(20)
W2 = lambda p: np.c_[np.asarray(p, float)[:, :2] * 1e-3, CHIN_Z + np.asarray(p, float)[:, 2] * 1e-3]
to_mm = lambda P: np.c_[P[:, :2] * 1e3, (P[:, 2] - CHIN_Z) * 1e3]
HX = lambda pts: np.array([((x - 633) * .2929, (925 - y) * .2929) for x, y in pts])          # H01 pixels -> front view mm


# ------------------------------------------------------------------ hair envelope of the head (ellipsoid, mm)
C0 = np.array([0, 12.0, 110.0]); AX, AF, AB, AZ = 120.0, 112.0, 129.0, 122.0


def env_scale(d):
    return C0 + np.stack([d[:, 0] * AX, np.where(d[:, 1] < 0, d[:, 1] * AF, d[:, 1] * AB), d[:, 2] * AZ], 1)


def env_unscale(p):
    q = np.asarray(p, float) - C0; return np.stack([q[..., 0] / AX, np.where(q[..., 1] < 0, q[..., 1] / AF, q[..., 1] / AB), q[..., 2] / AZ], -1)


def env_normal(p):
    d = env_unscale(p); return unit(np.stack([d[:, 0] / AX, np.where(d[:, 1] < 0, d[:, 1] / AF, d[:, 1] / AB), d[:, 2] / AZ], 1))


# ------------------------------------------------------------------ falling volume below the ears (world z)
_FZ = np.array([1.60, 1.56, 1.51, 1.42, 1.33, 1.24, 1.15, 1.06, .97, .88, .79, .70, .61, .52, .43, .34])
_X = np.array([.119, .121, .125, .150, .182, .212, .240, .268, .295, .322, .346, .366, .380, .378, .356, .326])       # half width
_YS = np.array([.012, .013, .016, .040, .084, .102, .112, .124, .137, .148, .157, .165, .170, .172, .170, .160])      # depth at the side
_YB = np.array([.140, .141, .143, .152, .168, .187, .208, .231, .254, .276, .296, .314, .330, .338, .328, .296])      # depth at the back
_YI = np.array([.085, .080, .072, .070, .090, .092, .096, .112, .138, .164, .188, .206, .224, .240, .252, .250])      # inner limit
_f = lambda A: PchipInterpolator(_FZ[::-1], A[::-1], extrapolate=True)
fX, fYS, fYB, fYI = _f(_X), _f(_YS), _f(_YB), _f(_YI)


def fall_point(psi, lay, z):
    """psi -1..1 (0 = centre back, 1 = her left side), lay 0 inner .. 1 outer -> world point."""
    a = np.clip(psi, -1.25, 1.25) * np.pi / 2; X, ys, yb, yi = fX(z), fYS(z), fYB(z), fYI(z); k = .58 + .42 * lay
    yc = yi + (yb - yi) * (.10 + .90 * lay); ysd = np.minimum(ys, yc) * (.82 + .18 * lay) + .012 * (1 - lay)
    return np.stack([X * k * np.sin(a), ysd + (yc - ysd) * np.cos(a), z], -1)


# ------------------------------------------------------------------ the whole hair volume as one surface  (s, q, t) -> point
PART = PchipInterpolator([80, 90, 120, 150, 180], [-34, -36, -25, -10, 14]); PZ = PchipInterpolator([-60, -50, -41, -26, -13, 5, 20, 40], [196, 202, 209, 220.5, 226.5, 230.5, 231, 228])
FRONT = CubicSpline(np.linspace(0, 1, 7), np.array([(.5, -51, 203), (14, -56, 216.5), (35, -52, 210), (62, -37, 192), (87, -17, 165), (103, 0, 132), (112, 7, 100)]))    # front edge of the crown, H01 light contour behind the fringe
QF, TC, Z0 = .20, .22, CHIN_Z + .100                 # share of q for the front family, share of t on the crown, hand-over height


def cap_pts(s, phi, t, lay):
    """Great circles on the envelope from the parting to azimuth phi at z = 100 mm, with some lift behind the parting."""
    y0 = PART(np.clip(phi, 80, 180)); r0 = np.stack([np.full_like(y0, s * .4), y0, PZ(y0)], -1); a = np.radians(phi); h = (100.0 - C0[2]) / AZ; k = np.sqrt(1 - h * h)
    d1 = np.stack([s * np.sin(a) * k, -np.cos(a) * k, np.full_like(a, h)], -1); d0 = env_unscale(r0); l0 = np.linalg.norm(d0, axis=1); u0 = d0 / l0[:, None]
    om = np.arccos(np.clip((u0 * d1).sum(1), -1, 1)); d = (np.sin((1 - t) * om)[:, None] * u0 + np.sin(t * om)[:, None] * d1) / np.sin(om)[:, None]
    lift = l0 - .020 * (1 - smoothstep(0, .10, t)) + (1 - l0) * smoothstep(0, .26, t) + .052 * np.sin(np.clip(t / .46, 0, 1) * np.pi)
    return env_scale(d * (lift * (1 - (1 - lay) * .19 * smoothstep(0, .4, t)))[:, None])


SPLIT_Q = .235                                       # clumps in front of this stay at the sides, the others gather to the back column


def surf(s, q, t, lay=1.0, ze=.45, amp=.050, lam=.80, ph=.7, column=None):
    """s side, q 0 = lock behind the fringe .. 1 = centre back, t 0 = parting .. 1 = tip at height ze.
    column: 1 / 0 = the whole clump belongs to the back column / to the open sides (so that no tip is dragged across the gap)."""
    q, t = (np.asarray(v, float) for v in np.broadcast_arrays(q, t)); phi = 80 + 100 * (np.maximum(q, QF) - QF) / (1 - QF); k = np.clip(q / QF, -.5, 1); tc = np.clip(t / TC, 0, 1)
    def crown(tt):
        c = cap_pts(s, phi, tt, lay); m = q < QF
        if m.any(): e = cap_pts(s, np.full(m.sum(), 80.0), tt[m], lay); f = FRONT(tt[m]) * np.array([s, 1, 1]); c[m] = e + (1 - k[m])[:, None] * (f - e)
        return c
    cap = crown(tc); P = W2(cap); N = env_normal(cap); m = t > TC
    if m.any():
        z = Z0 + (ze - Z0) * (t - TC) / (1 - TC); a0 = (180 - phi) / 90 + .05 * (1 - np.minimum(k, 1)); al = np.where(a0 > .90, .90 + .16 * (a0 - .90), a0); a = al + (a0 - al) * smoothstep(1.36, 1.52, z)
        kc = smoothstep(.205, .262, q) if column is None else column; a = a * (1 - kc * (.52 * (1 - smoothstep(1.22, 1.52, z)) + .10 * (1 - smoothstep(.80, 1.10, z))))          # back column, shows the sleeves (A04, G04)
        a = a * (1 - (1 - kc) * smoothstep(0, .21, q) * (.13 * (1 - smoothstep(1.16, 1.50, z)) + .32 * (1 - smoothstep(.66, 1.00, z))))          # open sides: along the outer edge down to the cuffs, a deep fan below them (A01, A03, G01)
        wv = amp * np.sin(2 * np.pi * (Z0 - z) / lam + 1.9 * s * a0 + ph) * smoothstep(.14, .60, Z0 - z); F = fall_point(s * a + wv, lay, z); base = fall_point(s * a0, lay, np.full_like(z, Z0)); F = F + (W2(crown(np.ones_like(t))) - base) * (1 - smoothstep(0, .30, Z0 - z))[:, None]
        ax = np.stack([0 * z, fYI(z) - .06, z], 1); r = F - ax; r[:, 2] = 0; w = smoothstep(0, .06, Z0 - z)[:, None]; P = np.where(m[:, None], F, P); N = np.where(m[:, None], unit(N * (1 - w) + unit(r) * w), N)
    return P, N


# ------------------------------------------------------------------ the long hair rests on the train
TRAIN = None


def train_tree():
    V, F, k = [], [], 0
    for o in bpy.data.objects:
        if o.name.startswith(("YX_TrainSide", "YX_TrainBack", "YX_Collar")) and o.type == "MESH" and "Band" not in o.name:
            c = get_co(o.data); V.append(c); F += [tuple(i + k for i in p.vertices) for p in o.data.polygons]; k += len(c)
    return BVHTree.FromPolygons([tuple(v) for v in np.vstack(V)], F) if V else None


def train_push(P, clear=.012):
    """Radial displacement (n,3) that lifts the points of a path above the train."""
    out = np.zeros_like(P)
    if TRAIN is None: return out
    c = np.array([0, -.02]); push = np.zeros(len(P)); d = P[:, :2] - c; r = np.linalg.norm(d, axis=1); d = d / np.maximum(r, 1e-6)[:, None]
    for i, p in enumerate(P):
        if p[2] > 1.33 or d[i, 1] < .10: continue                              # in front of / beside the arms the sleeve is outside
        h = TRAIN.ray_cast(Vector((c[0] + d[i, 0], c[1] + d[i, 1], p[2])), Vector((-d[i, 0], -d[i, 1], 0)), 1.0)
        if h[0] is not None: push[i] = max(0, 1.0 - h[3] + clear - r[i])
    for _ in range(6): push[1:-1] = np.maximum(push[1:-1], .5 * push[1:-1] + .25 * (push[:-2] + push[2:]))
    out[:, :2] = d * push[:, None]; return out


# ------------------------------------------------------------------ mesh collector and cross sections
#          u across (-1..1), height share, normal angle; the last entries are the under side
SEC = {"wide": (np.array([-1, -.76, -.42, 0, .42, .76, 1, .45, -.45]), np.array([0, .50, .87, 1, .87, .50, 0, -.20, -.20]), np.array([-60, -40, -19, 0, 19, 40, 60, 160, -160]), 7),
       "thin": (np.array([-1, -.58, 0, .58, 1, 0]), np.array([0, .66, 1, .66, 0, -.28]), np.array([-60, -33, 0, 33, 60, 180]), 5),
       "wide2": (np.array([-1, -.55, 0, .55, 1, 0]), np.array([0, .74, 1, .74, 0, -.20]), np.array([-60, -28, 0, 28, 60, 180]), 5),
       "thin2": (np.array([-1, 0, 1, 0]), np.array([0, 1, 0, -.25]), np.array([-52, 0, 52, 180]), 3)}


SEC_UP = {9: 7, 6: 5, 4: 3}                                                      # points per ring -> how many of them lie on the upper side


class Hair:
    def __init__(self): self.V, self.F, self.U, self.N, self.A, self.C, self.H, self.R, self.S, self.O, self.guides = ([] for _ in range(11)); self.n = self.r = self.s = self.tag = 0; self.K, self.ix = [], []          # tag: CLUMP of the strands that follow; ix: (entry of V, rings, points per ring) of every strand

    def rings(self, X, NV, U, A, C, HL, W):
        """X, NV, U, C: (n, m, k) ring arrays; A, HL: (n, m); W (n,) ring width, thins the contour line at the tips."""
        n, m = X.shape[:2]; f = np.array([q[::-1] for q in grid_faces(n, m, close_v=True)]) + self.n; self.F += [tuple(q) for q in f.tolist()] + [tuple(range(self.n, self.n + m))]
        for l, v in zip((self.V, self.U, self.N, self.C), (X, U, NV, C)): l.append(v.reshape(n * m, -1))
        self.K.append(self.tag); self.ix.append((len(self.V) - 1, n, m)); self.A.append(A.ravel()); self.H.append(HL.ravel()); self.R.append(np.repeat(np.arange(n) + self.r, m)); self.S.append(np.full(n * m, self.s)); self.O.append(np.repeat(np.clip(W / .012, .05, 1.0), m)); self.n += n * m; self.r += n; self.s += 1; self.guides.append(X[:, :SEC["thin"][3]].mean(1) if m < 7 else X[:, 3])

    def grid(self, V, F, U, N, A, C):
        k = len(V); self.F += [tuple(i + self.n for i in f) for f in F]
        for l, v in zip((self.V, self.U, self.N, self.C), (V, U, N, C)): l.append(np.asarray(v, float))
        self.A.append(A); self.H.append(np.zeros(k)); self.R.append(np.arange(k) + self.r); self.S.append(np.full(k, -1)); self.O.append(np.full(k, .05)); self.n += k; self.r += k

    def tree(self): return BVHTree.FromPolygons([tuple(v) for v in np.vstack(self.V)], self.F)

    def make(self, name, mat, ol, th):
        import yx_mat
        o = mesh_obj(name, np.vstack(self.V), self.F, uvs=np.vstack(self.U), collection=COL, mats=[mat, ol], normals=np.vstack(self.N)); me = o.data
        set_attr(me, "AO", np.concatenate(self.A)); set_attr(me, "LAO", np.concatenate(self.A)); set_attr(me, "HC", np.vstack(self.C)); set_attr(me, "HL", np.concatenate(self.H))
        S = np.concatenate(self.S).astype(int); K = np.array(self.K + [0]); K = np.where(S >= 0, K[S], 0)
        for k, v in (("RING", self.R), ("STRAND", self.S), ("CLUMP", [K])): a = me.attributes.new(k, "INT", "POINT"); a.data.foreach_set("value", np.concatenate(v).astype(np.int32))
        g = o.vertex_groups.new(name="OL"); w = np.round(np.concatenate(self.O), 2)
        for v in np.unique(w): g.add([int(i) for i in np.flatnonzero(w == v)], float(v), "REPLACE")
        md = yx_mat.add_outline(o, ol, th, vgroup="OL"); md.thickness_vertex_group = 0.0; return o


def column(wide):
    if wide: i = int(RNG.integers(2)); return (.25 * i, .25)
    i = int(RNG.integers(8)); return (.5 + i / 16, 1 / 16)


def tone(n, m, L, tint, root, tip=1.0):
    """Painted colour along the strand: cool deep root, neutral body, airy tip."""
    c = np.ones((n, 3)); r = (.45 * (1 - smoothstep(0, .045, L)) + .55 * (1 - smoothstep(.02, .125, L)))[:, None] * root; c = c * (1 - r) + np.array([.835, .815, .895]) * r; g = np.clip((L / max(L[-1], 1e-6) - .6) / .4, 0, 1)[:, None]; c = c * (1 + g * np.array([.012, .002, .004]) * tip)
    c = np.clip(c * (1 - tint * np.array([1.02, 1.08, .74])), 0, 1); return np.repeat(np.c_[c, np.ones(n)][:, None], m, 1)


def highlight(p, jit=0.0):
    """Painted light band over the crown (H01, H02, H04): broad, broken by the strands. p in mm."""
    z = p[:, 2] + jit; ax = np.abs(p[:, 0]); g = np.exp(-((z - 172) / 19.0) ** 2) * np.clip((ax + np.maximum(p[:, 1], 0) - 6) / 22, .25, 1); g = np.maximum(g, .55 * np.exp(-((z - 118) / 11.0) ** 2) * np.exp(-(ax / 55) ** 2) * (p[:, 1] < 0)); return np.clip(g, 0, 1)


def keep_rings(X, k):
    """k rings of a path for the realtime build: even steps in arc length and turning angle, so that bends stay round."""
    d = np.diff(X, axis=0); l = np.linalg.norm(d, axis=1); u = d / np.maximum(l, 1e-9)[:, None]; a = np.r_[0, np.arccos(np.clip((u[1:] * u[:-1]).sum(1), -1, 1)), 0]; w = l / max(l.sum(), 1e-9) + 1.6 * (a[1:] + a[:-1]) / 2 / max(a.sum(), .8)
    c = np.r_[0, np.cumsum(w)]; i = np.unique(np.searchsorted(c, np.linspace(0, c[-1], k)).clip(0, len(X) - 1)); return np.unique(np.r_[0, i, len(X) - 1])


def emit(H, X0, B, N, W, T, L, sec, ao, tint, hl, vol, root, nvol=None, twist=None, shape=None, col=None):
    """One closed clump. X0 centre line, B side direction, N outward normal, W width, T height, shape(u, W) optional surface function."""
    if LOD > 1:
        sec += "2"; i = keep_rings(X0, len(X0) // 2 + 1); X0, B, N, W, T, L = X0[i], B[i], N[i], W[i], T[i], L[i]; ao, hl, nvol, twist = (v[i] if isinstance(v, np.ndarray) else v for v in (ao, hl, nvol, twist)); idx = i
    else: idx = np.arange(len(X0))
    u, h, ang, up = SEC[sec]; n, m = len(X0), len(u); W = np.maximum(W, 1.2e-4); T = np.maximum(np.minimum(T, W * .55), 6e-5)          # never thicker than wide: every end is a point
    if twist is not None: c, s = np.cos(twist)[:, None], np.sin(twist)[:, None]; N, B = N * c + B * s, B * c - N * s
    X = (X0[:, None] + B[:, None] * (u[None, :, None] * W[:, None, None] * .5) if shape is None else shape(u, W, idx)) + N[:, None] * (h[None, :, None] * T[:, None, None])
    a = np.radians(ang); g = N[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]; nv = N if nvol is None else nvol; NV = unit(nv[:, None] * vol + g * (1 - vol)); NV[:, up:] = unit(g[:, up:])
    c0, cw = column(sec.startswith("wide")) if col is None else col; off = RNG.uniform(); U = np.stack(np.broadcast_arrays(c0 + cw * (.02 + .96 * (u + 1) / 2)[None], (off - L / .5)[:, None]), -1)
    A = np.repeat(np.broadcast_to(ao, (n,))[:, None], m, 1).astype(float); A[:, up:] *= .6; HL = np.zeros((n, m)) if hl is None else np.array(hl(u, idx) if callable(hl) else np.repeat(np.broadcast_to(hl, (n,))[:, None], m, 1), float); HL[:, up:] = 0
    H.rings(X, NV, U, A, tone(n, m, L, tint, root), HL, W)


def arclen(P): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]


def needle(t, root=.3, peak=.3, tip=.5, k=1.5):
    """Width profile: narrow root, full body, long concave point."""
    u = np.clip((t - tip) / (1 - tip), 0, 1); return (root + (1 - root) * smoothstep(0, peak, t)) * (1 - u ** 1.2) ** k


def tspace(n, a=0.0, b=1.0): x = np.linspace(0, 1, n); return a + (b - a) * (1 - (1 - x) ** 1.12)


def trows(n, t0):
    """Rings of a mantle clump: a third of them on the curved crown."""
    if t0 > 0: return tspace(n, t0, 1.0)
    k = int(n * .36); return np.r_[np.linspace(0, TC, k), np.linspace(TC, 1, n - k + 1)[1:]]


def smooth_rows(N, k=7): return unit(np.stack([np.convolve(np.pad(N[:, j], k // 2, "edge"), np.ones(k) / k, "valid") for j in range(3)], 1))


def strand(H, P, N, W, T=None, sec="thin", ao=1.0, tint=0.0, hl=None, vol=.62, root=1.0, twist=None, nvol=None):
    """Clump along a free path. P world, N outward normals, W width (m)."""
    N = unit(N); Tn, N, B = frame_path(P, N); emit(H, P, B, N, W, np.minimum(W * .24, .0042) if T is None else T, arclen(P), sec, ao, tint, hl, vol, root, nvol=N if nvol is None else nvol, twist=twist)


def relax(P, t):
    """Rounds the hand-over between crown and fall (t = TC) so that no crease runs around the ears."""
    if t[0] >= TC: return P
    P = P.copy(); w = np.exp(-((t - TC) / .085) ** 2)[1:-1, None] * .5
    for _ in range(26): P[1:-1] += w * (.5 * (P[:-2] + P[2:]) - P[1:-1])
    return P


def loft_clump(H, s, q, dq, ze, wmax, taper, T=.0045, t0=0.0, lay=1.0, off=0.0, drift=0.0, n=58, ao=1.0, tint=0.0, vol=.74, root=1.0, cover=1.10, sec="wide", push=.012, wave=(0, .6, 0), flare=0.0, hook=(0, 0), rw=(0, .6, 0), turn=0.0):
    """Clump that is a strip of the hair volume between two neighbouring guides: it follows the head and its neighbours.
    taper: width factor over the clump's own 0..1; off: lift in m (scalar or function of 0..1); drift: change of q towards the tip;
    wave / rw: S-curve along / out of the volume (amplitude, length, phase); hook: tip curls to the centre back and inwards; turn: degrees the ribbon
    turns its face towards the front viewer (free ribbon instead of a strip of the volume)."""
    t = trows(n, t0); x = (t - t0) / (1 - t0); g = smoothstep(.30, 1.0, x); a, l, p = wave; hk = np.clip((x - .70) / .30, 0, 1) ** 1.7; qq = q + drift * g + a * np.sin(2 * np.pi * x / l + p) * smoothstep(.10, .50, x) + hook[0] * hk
    (A, _), (C, N), (B, _) = (surf(s, qq + d, t, lay, ze, column=float(q > SPLIT_Q)) for d in (-dq, 0, dq)); A, B, C = (relax(P, t) for P in (A, B, C)); D = np.maximum(np.linalg.norm(B - A, axis=1), 1e-4); W = np.minimum(D * cover, wmax) * taper(x); o = off(x) if callable(off) else np.full(n, off)
    lift = N * (o + flare * np.sin(np.clip((x - .2) / .8, 0, 1) * np.pi) - hook[1] * hk + rw[0] * np.sin(2 * np.pi * x / rw[1] + rw[2]) * smoothstep(.12, .52, x))[:, None]; lift = lift + np.maximum.reduce([np.linalg.norm(train_push(C + lift + (B - A) * (f * W / D / 2)[:, None], push), axis=1) for f in (-1, 0, 1)])[:, None] * unit(np.c_[C[:, 0], C[:, 1] + .02, 0 * C[:, 0]]) if push else lift
    C2 = C + lift; S = unit(B - A) * (-1 if s > 0 else 1); S = S - N * (S * N).sum(1, keepdims=True); S = unit(S); half, quad = (B - A) / 2 * (-1 if s > 0 else 1), (A + B) / 2 - C
    if turn:                                                                    # free ribbon: turned around its own axis, its width does not depend on the guides
        W = wmax * taper(x) * (smoothstep(.17, .42, t) if t0 < TC / 2 else 1.0); P = C2; Tn, N_, B_ = frame_path(P, smooth_rows(N)); v = np.radians(turn) * smoothstep(.02, .35, x); f = np.array([0, -1.0, 0]); sg = np.sign(np.einsum('ij,j->i', B_, f)).mean(); sg = 1 if sg >= 0 else -1; mm = to_mm(P); Lr = arclen(P)
        emit(H, P, B_, N_, W, T * np.clip(W / .020, .12, 1), Lr, sec, ao, tint, highlight(mm, RNG.uniform(-7, 7)) * (mm[:, 2] > 60), vol, 0.0, nvol=unit(N_ * .80 + (N_ * np.cos(v)[:, None] + B_ * (sg * np.sin(v))[:, None]) * .20), twist=v * sg); return
    shape = lambda u, w, i: C2[i][:, None] + half[i][:, None] * (u[None, :] * (w / D[i])[:, None])[..., None] + quad[i][:, None] * ((u[None, :] * (w / D[i])[:, None]) ** 2)[..., None]
    mm = to_mm(C2); j0, j1, j2 = RNG.uniform(-7, 7), RNG.uniform(5, 13), RNG.uniform(0, 6.28); h = (lambda u, i: np.stack([highlight(mm[i], j0 + j1 * np.sin(v * 5.2 + j2)) * (mm[i, 2] > 60) for v in u], 1)) if lay > .8 else None; Lr = arclen(C2); r = np.interp(Lr, [0, .008, .030], [.62, .82, 1]) if t0 == 0 else 1.0
    emit(H, C2, S, N, W, T * np.clip(W / .020, .12, 1) * (np.interp(x, [0, .04, .16], [.30, .45, 1]) if t0 == 0 else 1), Lr, sec, ao * r, tint, h, vol, root if t0 == 0 else 0.0, nvol=N, shape=shape)


# ------------------------------------------------------------------ L01 / L02 : fringe, traced on H01 (px)
_ez = np.array([10, 30, 60, 90, 120, 150, 180, 205, 225.]); _ex = np.array([0, 30, 48, 60, 74, 90, 108.])
_ey = np.array([[-84, -68, -45, -20, 0, 12, 20], [-88, -74, -51, -27, -6, 9, 19], [-89, -80, -60, -36, -13, 6, 18], [-90, -83, -66, -40, -16, 4, 18], [-92, -86, -71, -47, -25, 0, 14],
                [-91, -85.5, -75, -61, -42, -18, 8], [-82, -75, -64, -52, -36, -12, 12], [-52, -48, -40, -30, -14, 6, 20], [-14, -12, -6, 0, 8, 16, 24.]])
_fe = RegularGridInterpolator((_ez, np.r_[-_ex[:0:-1], _ex]), np.hstack([_ey[:, :0:-1], _ey]), method="cubic", bounds_error=False, fill_value=None)        # mirrored table: no crease on the centre line


def front_env(x, z): return _fe(np.stack([np.clip(z, 10, 225), np.clip(x, -108, 108)], -1))


def front_normal(x, z):
    e = 2.0; dx = (front_env(x + e, z) - front_env(x - e, z)) / (2 * e); dz = (front_env(x, z + e) - front_env(x, z - e)) / (2 * e); return unit(np.stack([dx, -np.ones_like(dx), dz], 1))


def face_y(x, z):
    import yx_head as HD
    return HD.S_xz(np.clip(x, -61.5, 61.5), np.clip(z, 6, 140))[:, 1]


#          pixel path from the whorl to the tip, width px, lift mm (front view layers), start of the taper
# The skin shows only through two narrow windows above each eye: (485,478)-(410,620)|483, (513,485)-(535,600) and (722,440)-(760,600), (772,512)-(835,615).
UNDER = [([(631, 226), (612, 300), (604, 400), (606, 520), (612, 600), (618, 655)], 62, -2.8, .55), ([(632, 226), (654, 300), (664, 400), (664, 520), (656, 600), (648, 655)], 62, -3.0, .55), ([(630, 226), (582, 296), (558, 380), (552, 470), (556, 560), (566, 640)], 60, -2.4, .50),
         ([(634, 226), (684, 296), (700, 380), (701, 480), (696, 570), (686, 640)], 46, -2.6, .50), ([(628, 226), (546, 282), (492, 352), (464, 425), (444, 500), (424, 565), (404, 632)], 78, -2.0, .58), ([(636, 226), (722, 292), (770, 372), (795, 450), (812, 515), (836, 580), (856, 642)], 78, -2.0, .58),
         ([(629, 226), (562, 290), (526, 350), (508, 405), (503, 455), (502, 492)], 54, -3.2, .60), ([(635, 226), (706, 292), (738, 350), (748, 400), (753, 440), (757, 482)], 56, -3.2, .58)]
BLADES = [([(631, 226), (606, 300), (588, 400), (580, 500), (578, 580), (584, 640), (596, 690), (602, 712)], 30, 2.6, .52), ([(630, 226), (594, 300), (568, 400), (562, 500), (572, 590), (586, 646), (580, 686), (558, 710), (532, 719)], 26, 1.6, .55), ([(632, 226), (640, 300), (642, 400), (640, 500), (636, 580), (624, 640), (604, 690), (578, 722)], 30, 2.0, .52),
          ([(633, 226), (668, 300), (682, 400), (682, 500), (672, 590), (652, 650), (624, 698), (594, 724), (562, 736)], 26, 1.4, .53), ([(631, 226), (618, 300), (606, 400), (602, 500), (604, 580), (618, 640), (646, 686), (680, 711), (704, 719)], 28, 3.4, .52), ([(632, 226), (630, 300), (626, 400), (628, 500), (636, 590), (656, 656), (690, 704), (732, 727)], 30, 3.0, .52),
          ([(633, 226), (660, 300), (670, 420), (664, 540), (660, 610), (672, 660), (700, 688), (738, 700)], 20, 4.2, .46), ([(634, 226), (692, 300), (709, 400), (706, 500), (694, 590), (678, 640), (656, 680), (628, 706), (598, 718)], 26, 1.0, .52), ([(634, 226), (700, 306), (718, 420), (714, 520), (706, 590), (692, 636), (676, 672)], 17, 1.8, .46),
          ([(629, 226), (566, 300), (540, 400), (529, 500), (533, 580), (548, 630), (572, 668)], 25, 1.6, .48), ([(629, 226), (574, 300), (548, 400), (538, 500), (546, 580), (566, 640), (590, 692), (600, 712)], 18, 2.4, .46), ([(630, 226), (600, 320), (588, 420), (590, 520), (606, 600), (640, 656), (684, 684), (712, 686)], 12, 4.6, .40),
          ([(633, 226), (662, 310), (676, 430), (672, 560), (664, 630), (650, 680), (632, 712), (604, 732)], 12, 4.0, .40),
          # strands that cross the windows, the brows and the lids
          ([(629, 226), (566, 285), (528, 350), (507, 420), (495, 490), (492, 560), (496, 610), (506, 646), (520, 664)], 22, 1.0, .60), ([(628, 226), (558, 288), (514, 360), (492, 430), (484, 500), (484, 570), (482, 620), (478, 640)], 8, 2.0, .40), ([(628, 226), (546, 288), (494, 366), (466, 450), (451, 525), (445, 575), (449, 612), (460, 634)], 10, 1.4, .44),
          ([(627, 226), (538, 288), (484, 370), (456, 455), (440, 535), (432, 590), (430, 626), (438, 655)], 10, 1.8, .44), ([(627, 226), (530, 290), (474, 376), (446, 465), (430, 545), (420, 600), (420, 640), (428, 668)], 14, 1.2, .46),
          ([(634, 226), (704, 296), (738, 380), (755, 450), (764, 520), (768, 580), (764, 625), (754, 656)], 20, 1.0, .58), ([(635, 226), (712, 298), (750, 385), (768, 460), (777, 530), (786, 585), (798, 625), (803, 648)], 11, 1.6, .46), ([(636, 226), (720, 296), (764, 385), (788, 465), (804, 540), (822, 595), (836, 622)], 12, 2.0, .46), ([(636, 226), (728, 294), (776, 385), (802, 470), (820, 550), (838, 610), (846, 650)], 15, 1.4, .48)]
SIDE = [   # crescents: they pass the outer corner of the eye, keep their body and hook on to the cheek
    ([(626, 227), (545, 288), (485, 380), (450, 470), (423, 550), (401, 602), (387, 638), (397, 672), (421, 702), (450, 722)], 18, .4, .64), ([(625, 227), (530, 290), (463, 385), (428, 480), (406, 560), (386, 610), (377, 648), (388, 688), (416, 720), (454, 738), (496, 742)], 30, .8, .67), ([(624, 228), (515, 292), (442, 395), (410, 495), (388, 585), (376, 645), (384, 697), (412, 734), (446, 756), (480, 766), (508, 766)], 33, 2.0, .67),
    ([(623, 229), (500, 296), (420, 405), (389, 515), (375, 615), (375, 695), (394, 744), (432, 774), (468, 790), (504, 801)], 31, 3.2, .66), ([(622, 230), (488, 300), (398, 420), (368, 540), (361, 640), (369, 730), (392, 790), (428, 826), (468, 844)], 26, 4.4, .62), ([(625, 228), (522, 292), (452, 392), (419, 492), (397, 580), (383, 640), (394, 690), (426, 718), (460, 730)], 12, 4.6, .52),
    ([(638, 227), (725, 288), (785, 380), (819, 465), (843, 545), (865, 602), (879, 638), (869, 672), (845, 700), (810, 718)], 18, .4, .64), ([(639, 227), (740, 290), (806, 390), (839, 480), (860, 560), (880, 610), (889, 648), (878, 690), (850, 726), (806, 752), (752, 763)], 30, .8, .67), ([(640, 228), (758, 292), (830, 398), (861, 500), (879, 585), (891, 645), (883, 700), (855, 738), (822, 757), (788, 763), (762, 758)], 33, 2.0, .67),
    ([(641, 229), (770, 296), (852, 410), (883, 520), (892, 620), (887, 698), (861, 744), (826, 774), (790, 793), (750, 799)], 31, 3.2, .66), ([(642, 230), (780, 300), (870, 420), (901, 540), (906, 640), (896, 730), (868, 786), (826, 812), (776, 814)], 26, 4.4, .62), ([(640, 228), (752, 292), (820, 394), (852, 492), (872, 580), (884, 640), (872, 692), (840, 726), (800, 746)], 12, 4.6, .52)]
VALLEY = [([(630, 221), (600, 197), (563, 200), (523, 231), (487, 283), (457, 350), (433, 430), (415, 520), (407, 600)], 50, -.7, .48), ([(629, 224), (592, 204), (550, 214), (510, 250), (474, 306), (444, 376), (421, 460), (405, 550), (399, 620)], 64, -1.7, .50), ([(629, 226), (581, 233), (536, 268), (498, 325), (467, 395), (443, 475), (427, 555), (419, 620)], 60, -2.5, .50), ([(629, 225), (586, 216), (541, 238), (503, 288), (470, 350), (446, 425), (428, 505), (420, 580)], 40, .1, .46)]
TEMPLE = [   # her left side, mm: broad locks that lie on the cheek between the eye and the ear (H02, H06);  width mm, taper start
    ([(24, -57, 205), (45, -58, 195), (62, -51, 179), (75, -39, 152), (80, -30, 122), (79, -20, 98), (77, -16, 84), (69, -30, 70), (57, -51, 59), (43, -70, 53)], 17, .81), ([(28, -55, 206), (55, -50, 194), (74, -39, 172), (84, -27, 144), (87, -20, 114), (84, -14, 92), (80, -13, 78), (71, -26, 62), (60, -44, 47), (44, -69, 38)], 20, .80),
    ([(30, -53, 207), (60, -45, 194), (81, -30, 170), (91, -16, 140), (92, -10, 110), (84, -10, 80), (74, -17, 54), (63, -36, 36), (48, -62, 26)], 20, .79), ([(34, -51, 208), (66, -39, 194), (89, -20, 167), (99, -4, 136), (100, 2, 106), (92, 2, 74), (83, -2, 46), (76, -12, 22), (69, -27, 4)], 19, .74),
    ([(26, -56, 206), (50, -54, 195), (68, -45, 176), (80, -33, 149), (84, -25, 118), (81, -18, 94), (78, -15, 81), (68, -31, 66), (57, -49, 54), (46, -66, 46)], 9, .64)]
FILL = [   # between the side locks and the front edge of the mantle, over the ear to the back of the shoulder (H01, H06);  width mm, tint
    ([(34, -46, 212), (66, -36, 196), (88, -20, 172), (101, -6, 142), (106, 1, 112), (104, 5, 80), (100, 10, 48), (99, 20, 10), (104, 36, -36), (110, 52, -80), (113, 62, -122), (112, 68, -168)], 18, .022), ([(36, -42, 213), (70, -30, 196), (93, -12, 172), (107, 2, 142), (113, 9, 112), (112, 13, 80), (109, 18, 48), (109, 28, 10), (115, 42, -36), (122, 56, -80), (128, 66, -124), (130, 72, -176)], 19, .004),
    ([(32, -48, 211), (62, -40, 196), (83, -26, 172), (95, -12, 142), (99, -4, 112), (96, 0, 80), (90, 6, 48), (87, 16, 10), (90, 32, -36), (94, 48, -80), (97, 60, -120), (96, 66, -160)], 16, .050), ([(38, -28, 212), (74, -6, 191), (96, 14, 154), (100, 28, 112), (94, 32, 72), (84, 36, 32), (82, 46, -8), (87, 58, -52), (91, 68, -100), (91, 74, -150)], 15, .065)]
WISP = [([(409, 640), (440, 706), (468, 750), (484, 796), (474, 830), (452, 838), (424, 822), (402, 796)], 5, 3.0, .5)]
ACCENT = [([(627, 227), (590, 237), (547, 270), (517, 303), (500, 343), (496, 390), (502, 443), (520, 495), (548, 535), (575, 565), (603, 583), (637, 600), (667, 611), (694, 613)], 15), ([(613, 224), (583, 247), (570, 277), (568, 317), (577, 367), (600, 425), (620, 453), (645, 498), (663, 518), (687, 540), (720, 557), (764, 569)], 13),
          ([(632, 225), (597, 258), (597, 297), (613, 350), (640, 415), (663, 438), (687, 460), (707, 473), (724, 478)], 10), ([(650, 222), (670, 233), (684, 267), (701, 310), (721, 363), (736, 410), (752, 467), (764, 520), (767, 570), (761, 617), (752, 642), (734, 660)], 10), ([(630, 226), (597, 300), (583, 370), (587, 432), (595, 462), (613, 503), (637, 540), (657, 563), (680, 578)], 9)]


HEAD = None


def clear_head(P, N, gap=.0030, passes=4):
    """Keeps a strand on top of the face: points closer than gap are lifted along the skin normal, the strand turns flat to the skin."""
    if HEAD is None: return P, N
    P, N = P.copy(), N.copy(); g = np.broadcast_to(gap, (len(P),))
    for k in range(passes):
        for i, p in enumerate(P):
            if p[2] > CHIN_Z + .145: continue
            q, n, _, d = HEAD.find_nearest(Vector(p))
            if q is None: continue
            e = (Vector(p) - q).dot(n)
            if e < g[i]: P[i] = np.array(q + n * g[i])
            if e < .012: w = 1 - np.clip((e - .003) / .009, 0, 1); N[i] = unit(N[i] * (1 - w) + np.array(n) * w)
        if k < passes - 1: P[1:-1] = .5 * P[1:-1] + .25 * (P[:-2] + P[2:])
    return P, smooth_rows(N, 5)


def calm(P, Q, N):
    """Spreads the lift of clear_head along the strand: a lock bridges ear and temple in one bow instead of following every bump."""
    from scipy.ndimage import gaussian_filter1d as gf, maximum_filter1d
    D = Q - P; l = np.linalg.norm(D, axis=1); n = unit(gf(D + N * 1e-4, 7, axis=0, mode="nearest")); e = np.maximum(gf(maximum_filter1d(l, 11, mode="nearest"), 4.0, mode="nearest"), 0) * np.interp(np.linspace(0, 1, len(P)), [0, .82, 1], [1, 1, .35]); R = P + n * np.maximum(e, (D * n).sum(1))[:, None]; R[1:-1] = gf(R, 1.5, axis=0, mode="nearest")[1:-1]; return R, N


def bow(P, N, gap, s=3.2):
    """A lock that swings from the temple around the ear on to the cheek: round bend without corners, clear of the skin."""
    ends = np.interp(np.linspace(0, 1, len(P)), [0, .06, .93, 1], [0, 1, 1, 0])[:, None]; P = P + (soften(P, s) - P) * ends
    P, N = calm(P, *clear_head(P, N, gap))
    for _ in range(3): P = P + (soften(P, s * .8) - P) * ends; Q, N = clear_head(P, N, gap, 1); P = P + soften(Q - P, 2.0) * 1.25
    return P, smooth_rows(soften(N, 2.5), 5)


def clear_front(P, gap):
    """Keeps a fringe strand in front of the skin by moving it forward only: its front view (traced on H01) stays untouched and smooth."""
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    e = np.zeros(len(P))
    for i, p in enumerate(P):
        h = HEAD.ray_cast(Vector((p[0], -1, p[2])), Vector((0, 1, 0))) if HEAD else (None,)
        if h[0] is not None: e[i] = max(0, p[1] - (h[0].y - gap))
    e = np.maximum(gaussian_filter1d(maximum_filter1d(e, 7, mode="nearest"), 2.0, mode="nearest"), e); return P - e[:, None] * np.array([0, 1.0, 0])


def front_path(pts, lift, n, hug=None, gap=3.5):
    """Front view pixels -> points on the fringe surface (mm); hug: from this share on the strand settles on the cheek."""
    q = spline(HX(pts), 200); L = np.linspace(0, 1, 200); t = tspace(n); x, z = np.interp(t, L, q[:, 0]), np.interp(t, L, q[:, 1]); N = front_normal(x, z); p = np.stack([x, front_env(x, z), z], 1) + N * (lift * np.clip((206 - z) / 28, 0, 1))[:, None]
    if hug is not None: k = smoothstep(hug, max(hug + .42, .80), t); p[:, 1] = p[:, 1] * (1 - k) + (face_y(p[:, 0], p[:, 2]) - gap) * k
    return p, N, t


def build_fringe():
    H, S = Hair(), Hair(); r = RNG
    def blade(G, pts, w, lift, tip, hug=None, tint=0.0, rootao=.60, k=1.5, n=46, sec="thin", tw=0.0, gap=3.5, root=.30, hl=1.0):
        p, N, t = front_path(pts, lift, n, hug, gap); ao = np.interp(t, [0, .08, .22, 1], [rootao, .84, 1, 1]); nv = unit(N * .65 + env_normal(p) * .35)
        P = W2(p); L3 = arclen(P); W = w * .2929e-3 * needle(t if hug is None else L3 / L3[-1], root, .30, tip, k)        # hugging strands taper over their real length, the front view foreshortens the hook
        if hug is not None:                                                     # depth only: the front view stays as traced, from the side the lock swings in one wide bow
            free = 1 - smoothstep(.50, .80, L3 / L3[-1]); lay = lambda A, k: A + np.c_[0 * free, (soften(A[:, 1], k) - A[:, 1]) * free, 0 * free]          # the points keep lying on the cheek
            Q, N = clear_head(lay(P, 6.0) if n > 40 else P, N, gap * 1e-3)
            for _ in range(3): Q, N = clear_head(lay(Q, 4.0) if n > 40 else Q, N, gap * 1e-3, 1)
            P = Q; N = smooth_rows(soften(N, 3.0), 5); nv = unit(nv + N * .5)
        else: P = clear_front(P, .0030 + .0005 * max(lift, 0))
        th = np.minimum(W * .22, .0030) * (1 if hug is None else np.interp(t, [hug, .80], [1, .42]))                     # flat where it lies on the cheek
        strand(G, P, N, W, T=th, sec=sec, ao=ao, tint=tint, hl=highlight(p, r.uniform(-7, 7)) * hl, nvol=nv, twist=np.radians(tw) * smoothstep(.45, 1, t)); return p
    for pts, w, lift, tip in UNDER: blade(H, pts, w, lift, tip, tint=.050, rootao=.55, sec="wide", root=.42, k=1.0)
    for i, (pts, w, lift, tip) in enumerate(BLADES):
        d = np.sign(pts[-1][0] - pts[-3][0]); blade(H, pts, w * 1.10, lift, tip, tint=r.uniform(0, .030), tw=-12 * d, sec="wide" if w > 25 else "thin", k=1.3)
        if w > 22:                                                              # one finer blade leaves every big one
            q = np.array(pts, float); e = np.linspace(0, 1, len(q)) ** 1.4; q[:, 0] += e * d * -w * r.uniform(.35, .60); q[:, 1] -= e * r.uniform(6, 26); blade(H, q, w * r.uniform(.28, .38), lift + 1.2, .36, tint=r.uniform(0, .02), tw=-18 * d)
    for i, (pts, w, lift, tip) in enumerate(SIDE): blade(S, pts, w * 1.04, lift, tip + .12, hug=.36, tint=r.uniform(0, .030), sec="wide" if w > 16 else "thin", gap=1.1 + lift * .42, k=1.05, n=62, tw=4 * np.sign(pts[-1][0] - pts[0][0]))
    for pts, w, lift, tip in VALLEY:                                            # deep strands between the whorl and the front edge of the crown
        for q in (pts, [(1266 - x, y) for x, y in pts]): blade(S, q, w, lift, tip, tint=.050 if w > 45 else .02, rootao=.42, sec="wide", root=.40, k=1.2, hl=.5)
    for sg in (-1, 1):
        for i, (pts, w, tip) in enumerate(TEMPLE):                              # each lock is a sheaf of slim strands with long points, so that it stays light from the far side too
            base = np.array([(1, -51, 204), (11, -57, 208.5 + .4 * i)] + pts, float); u_ = np.linspace(0, 1, len(base))
            for j, (o_, fw, cut) in enumerate(((-.36, .46, 1.0), (.02, .44, .95), (.40, .40, .89), (.04, 1.0, .56)) if w > 10 else ((0, .9, .97),)):            # the last one is a short broad under layer: closes the valley above the temple
                c = base + r.uniform(-1.2, 1.2, (len(base), 3)) * u_[:, None]; c[:, 1] += o_ * w * np.interp(u_, [0, .3, .75, 1], [.25, 1, .85, .45]); P = spline(W2(c * np.array([sg, 1, 1])), 240)[:int(240 * cut * r.uniform(.96, 1))]; t = tspace(66); P = np.stack([np.interp(t, np.linspace(0, 1, len(P)), P[:, k]) for k in range(3)], 1); N = env_normal(to_mm(P)); gp = np.interp(t, [0, .5, 1], [.0036, .0032, .0014]) + .0007 * i + .0003 * j * (j < 3); P, N = bow(P, N, gp); P = P - N * (.0016 if j == 3 else 0) * np.interp(t, [0, .2, 1], [0, 1, 1])[:, None]
                strand(S, P, N, w * fw * 1e-3 * needle(t, .30, .26, .46 if j < 3 else .30, 1.15), sec="thin" if j < 3 else "wide", ao=np.interp(t, [0, .10, .25, 1], [.55, .80, 1, 1]), tint=r.uniform(0, .03), hl=highlight(to_mm(P), r.uniform(-7, 7)), nvol=smooth_rows(unit(N * .6 + env_normal(to_mm(P)) * .4), 5), twist=np.radians(-8 * sg) * smoothstep(.4, 1, t))
    for pts, w, lift, tip in WISP: blade(S, pts, w, lift, tip, hug=.0, gap=2.0 + lift * .4, rootao=1.0, n=40, root=.3, hl=0)
    tr = BVHTree.FromPolygons([tuple(v) for v in np.vstack(H.V + S.V)], H.F + [tuple(i + H.n for i in f) for f in S.F])
    for pts, w in ACCENT:                                                       # light single ribbons that lie on top of everything
        p, N, t = front_path(pts, 2.0, 48); q = W2(p); y = p[:, 1].copy()
        for i in range(2, 48):
            hs = [tr.ray_cast(Vector((q[i, 0] + dx, -1, q[i, 2])), Vector((0, 1, 0))) for dx in (-.002, 0, .002)]; hs = [h[0].y * 1e3 for h in hs if h[0] is not None]
            if hs: y[i] = min(y[i], min(hs) - 1.5)
        for _ in range(60): y[1:-1] = np.minimum(y[1:-1], .5 * (y[:-2] + y[2:]))        # taut: bridges every dip
        p[:, 1] = y; W = w * .2929e-3 * needle(t, .35, .20, .30, 1.0); strand(H, W2(p), N, W, T=np.minimum(W * .16, .0010), ao=np.interp(t, [0, .06, 1], [.75, 1, 1]), hl=np.clip(highlight(p) + .30, 0, 1), root=.5)
    return H, S


# ------------------------------------------------------------------ L08 / L04 / L07 / L05 : crown clumps that become the mantle
def build_long():
    """Upper half: calm wide clumps.  Lower half (G01-G04): S-shaped ribbons that cross each other, hooked tips,
    a V shaped hem in the middle of the back, open loops at the sides."""
    back, inner, fly = Hair(), Hair(), Hair(); r = RNG; t_at = lambda z, ze: TC + (1 - TC) * (Z0 - z) / (Z0 - ze)
    main = lambda x: np.interp(x, [0, .10, .22], [.86, 1.0, 1.0]) * (1 - np.clip((x - .52) / .48, 0, 1) ** 1.25) ** 1.15
    rib = lambda x: smoothstep(-.02, .34, x) ** 1.15 * (1 - np.clip((x - .66) / .34, 0, 1) ** 1.25) ** 1.15
    full = lambda x: smoothstep(-.02, .34, x) ** 1.15 * (1 - np.clip((x - .76) / .24, 0, 1) ** 1.2) ** 1.1       # keeps its body almost to the end (A01, A03)
    hem = lambda q: np.interp(q, [0, .05, .11, .22, .34, .48, .70, .88, 1], [.52, .39, .35, .38, .54, .66, .61, .55, .53]); TINT = [0, 0, .02, .045, .07]
    # crown clumps, one strip of the volume each; alternating height makes them overlap like petals
    Q = np.r_[.02, .105, .195, .285, .375, .465, .555, .645, .735, .825, .915]; dq = .055
    for s in (-1, 1):
        for i, q in enumerate(Q): loft_clump(back, s, q + r.uniform(-.008, .008), dq, hem(q) + r.uniform(.14, .30), .056, main, T=.0062, off=lambda x, o=(.0046, .0052)[i] if i < 2 else (.0010, .0034)[i % 2]: .0020 + (o - .0020) * smoothstep(.01, .15, x), tint=r.uniform(0, .035), drift=r.uniform(-.02, .02), cover=1.22, n=64, hook=(.03, .006))
    for k, (dz, w) in enumerate(((.10, .040), (.0, .026))): loft_clump(back, 1, 1.0 + (.012, -.020)[k], dq, .53 + dz, w, main if k == 0 else rib, T=.0055, off=.0046, cover=1.1, t0=0 if k == 0 else .40, n=62)      # closes the centre back
    # back column: ribbons that leave the clumps below the shoulder blades and weave through each other
    for s in (-1, 1):
        for i, q in enumerate(np.linspace(.36, .985, 12)):
            for j in range(2):                                                   # j 0: broad and darker underneath, j 1: slimmer and light on top
                ze = hem(q) + r.uniform(-.03, .13) + .05 * j; up = (r.uniform(.0005, .0030), r.uniform(.0060, .0115))[j]; loft_clump(back, s, q + r.uniform(-.02, .02), .022, ze, (r.uniform(.022, .034), r.choice([.012, .016, .021]) * r.uniform(.9, 1.1))[j], rib, T=.0042, t0=t_at((r.uniform(1.18, 1.34), r.uniform(1.28, 1.54))[j], ze),
                    off=lambda x, up=up: .0032 + (up - .0032) * smoothstep(.0, .45, x), drift=r.uniform(-.05, .05), tint=(r.uniform(.10, .19), r.uniform(0, .02))[j], ao=(.86, 1)[j], cover=2.6, n=56, wave=(r.uniform(.006, .024), r.uniform(.80, 1.40), r.uniform(0, 6.28)), hook=((1 - q) * r.uniform(.25, .85) * r.choice([1, 1, 1, 1.5]), r.uniform(0, .014)), rw=(r.uniform(.003, .012), r.uniform(.7, 1.1), r.uniform(0, 6.28)))
        for i in range(6):                                                       # L07: long diagonals on top
            q = r.uniform(.50, .96); ze = r.uniform(.58, .86); loft_clump(back, s, q, .02, ze, r.uniform(.013, .023), rib, T=.0034, t0=t_at(r.uniform(1.24, 1.54), ze), off=lambda x, k=r.uniform(.0085, .0125): .0036 + k * smoothstep(.04, .50, x), drift=r.choice([-1, 1]) * r.uniform(.10, .24) * .45, tint=r.choice(TINT[:3]), cover=3.0, n=50,
                       wave=(r.uniform(.010, .030), r.uniform(.7, 1.1), r.uniform(0, 6.28)), vol=.66, hook=(r.uniform(.02, .08), .006))
    # sides: big open waves, visible beside the sleeves from the front: four locks, the ribbons of a lock swing together, the locks one after the other
    for s in (-1, 1):
        lead = {}
        for i, q in enumerate(np.linspace(.0, .215, 15)):
            ze = hem(q) + r.uniform(-.030, .14); w = r.choice([.015, .019, .024, .029]) * r.uniform(.9, 1.1); up = r.uniform(0, .010); o1, dr, tn = r.uniform(-.012, .012), r.uniform(-.04, .05), r.choice([0, .015, .04, .075, .10]); a = [r.uniform(.018, .044), r.uniform(.42, .70), r.uniform(0, 6.28), r.uniform(.000, .030), r.uniform(.05, .13), r.uniform(.020, .055), r.uniform(.014, .032), r.uniform(.40, .64), r.uniform(0, 6.28), r.uniform(38, 74), dr]
            g = i // 4; b = lead.setdefault(g, list(a)); f = lead.setdefault("first", list(a)); a = [y + .12 * (x - y) for x, y in zip(a, b)]; a[1], a[7] = f[1], f[7]; a[2], a[8] = f[2] + .45 * g + .1 * (i % 4), f[8] + .45 * g + .1 * (i % 4); a[3] = .026 - .007 * g          # neighbouring locks swing almost in step
            loft_clump(back, s, q + o1 * .25, .022, ze, w, full, T=.0042, t0=t_at(r.uniform(1.34, 1.53), ze), off=lambda x, up=up: .0030 + up * smoothstep(.04, .45, x), drift=a[10], tint=tn, cover=2.6, n=56, wave=(a[0], a[1], a[2]), flare=a[3], hook=(a[4], a[5]), rw=(a[6], a[7], a[8]), turn=a[9])
    # calm dark volume behind, visible beside the neck and between the ribbons
    wide = lambda x: np.interp(x, [0, .1, .55], [.9, 1, 1]) * (1 - np.clip((x - .55) / .45, 0, 1) ** 1.2) ** 1.1
    for s in (-1, 1):
        for lay, cnt, ao, tn, z_ in ((.80, 7, .72, .095, .70), (.42, 6, .60, .125, .78)):
            for q in np.linspace(.27, .97, cnt + 1): loft_clump(inner, s, q, .36 / cnt, z_ + r.uniform(-.03, .05), .085, wide, T=.004, t0=.085, lay=lay, ao=ao, tint=tn, cover=1.16, n=44, vol=.85)
        for lay, cnt, ao, tn, z_ in ((.86, 4, .86, .055, .52), (.62, 3, .74, .085, .60)):
            for q in np.linspace(.0, .12, cnt): loft_clump(inner, s, q, .17 / cnt, z_ + r.uniform(-.04, .06), .046, wide, T=.004, t0=.085, lay=lay, ao=ao, tint=tn, cover=1.10, n=46, vol=.85, wave=(.016, .8, r.uniform(0, 6.28)), hook=(.06, .02), turn=r.uniform(30, 60))
    for s in (-1, 1):
        for pts, w, tn in FILL:
            c = np.array(pts, float); c[5:, 0] += r.uniform(-4, 4) + 4 * np.sin(np.arange(len(c) - 5) * .9 + r.uniform(0, 6.28)); P = spline(W2(c * np.array([s, 1, 1])), 68); P = P + train_push(P, .010); t = np.linspace(0, 1, 68); N = smooth_rows(np.where((P[:, 2] > CHIN_Z + .06)[:, None], env_normal(to_mm(P)), unit(np.c_[np.full(68, s * .55), np.full(68, -.83), 0 * t])), 11)
            strand(back, P, N, w * 1e-3 * needle(t, .40, .16, .52, 1.2), T=np.full(68, .0030), sec="wide" if w > 12 else "thin", ao=np.interp(t, [0, .06, .18, .40, .60, 1], [.60, .84, .98, .92, .96, 1]), tint=tn, hl=highlight(to_mm(P), r.uniform(-6, 6)) * .7, twist=np.radians(16) * np.sin(t * 6 + w) * smoothstep(.3, .6, t))
    # L05 flyaways: long loops with air behind them (A01, G01 silhouette), then single hairs
    for i in range(18):
        s = 1 if i % 2 else -1; k = i // 2; q = np.interp(k, [0, 8], [.02, .24]) + r.uniform(-.015, .015); ze = r.uniform(.38, .62); loft_clump(fly, s, q, .015, ze, r.uniform(.0065, .0120), rib, T=.0024, t0=t_at(r.uniform(1.30, 1.50), ze), off=.003, flare=np.interp(k, [0, 8], [.074, .040]) * r.uniform(.75, 1.15), cover=4.0, n=56,
                   wave=(r.uniform(.020, .045), r.uniform(.60, .95), r.uniform(0, 6.28)), sec="thin", vol=.60, hook=(r.uniform(.06, .15), r.uniform(.02, .05)), tint=r.choice(TINT[:4]), rw=(r.uniform(.010, .026), r.uniform(.5, .8), r.uniform(0, 6.28)), turn=r.uniform(35, 75))
    for i in range(14):
        s = 1 if i % 2 else -1; q = r.uniform(.48, .97); ze = hem(q) + r.uniform(-.03, .14); loft_clump(fly, s, q, .015, ze, r.uniform(.005, .010), rib, T=.0022, t0=t_at(r.uniform(1.20, 1.48), ze), off=.004, flare=r.uniform(.008, .026), drift=r.uniform(-.12, .06), cover=4.0, n=52, wave=(r.uniform(.02, .05), r.uniform(.6, 1.0), r.uniform(0, 6.28)), sec="thin", vol=.60, hook=(r.uniform(.04, .12), .012))
    for i in range(44):
        s = 1 if i % 2 else -1; q = r.uniform(.03, 1.0); ze = hem(q) + r.uniform(-.02, .50); t0 = TC * r.uniform(.3, 1) if i % 3 == 0 else t_at(r.uniform(1.20, 1.52), ze)
        loft_clump(fly, s, q, .01, ze, r.uniform(.0016, .0032), rib, T=.0010, t0=t0, off=.0045, flare=r.uniform(.004, .030), drift=r.uniform(-.06, .06), cover=9.0, n=46, wave=(r.uniform(.01, .05), r.uniform(.5, 1.0), r.uniform(0, 6.28)), sec="thin", vol=.60, hook=(r.uniform(0, .10), .01))
    return back, inner, fly


# ------------------------------------------------------------------ L03 : locks in front of the shoulders; L05 sweeping strands beside the head
LOCKS = [   # control points for her left side (mm), width mm, taper start, ao, tint
    ([(3, -47, 206), (38, -47, 206), (72, -31, 185), (92, -14, 150), (96, -4, 112), (89, 0, 72), (80, -2, 30), (73, -12, -14), (67, -42, -55), (67, -80, -90), (70, -122, -136), (74, -147, -191), (76, -153, -250), (71, -156, -300), (78, -158, -342)], 20, .46, 1, .012),
    ([(3, -44, 208), (44, -40, 208), (80, -22, 184), (102, -5, 146), (106, 5, 108), (100, 8, 68), (93, 4, 26), (88, -8, -14), (86, -36, -54), (88, -73, -90), (92, -114, -136), (95, -139, -191), (89, -147, -240), (84, -150, -286)], 17, .44, .97, .045),
    ([(3, -48, 206), (30, -52, 205), (63, -40, 186), (83, -25, 150), (88, -15, 112), (80, -12, 72), (70, -14, 30), (61, -25, -14), (55, -52, -55), (52, -87, -92), (52, -130, -138), (56, -153, -195), (58, -160, -258), (52, -163, -310), (57, -165, -356)], 11, .40, 1, 0)]
SPLIT = [   # thinner strands that leave the locks: from lock, start share, sideways offsets (mm) towards the tip, width, extra length; they do not reach the neighbouring bundle
    (0, .34, 5, 9, 1.00), (0, .40, -6, 7.5, .97), (1, .30, 13, 5.5, .96), (0, .16, 4, 6, .62), (0, .14, -5, 4.5, .55), (1, .15, 6, 5, .60), (1, .34, 9, 7, 1.0), (1, .38, 1, 6, .96), (2, .46, -9, 3.4, 1.0), (1, .30, 17, 3.0, .98), (2, .36, -4, 3.0, 1.0)]
SWEEP = [   # beside the head: outward S-curves of H01, her left side, mm; width mm
    ([(60, -20, 205), (100, -8, 168), (117, 5, 120), (114, 13, 72), (120, 26, 32), (145, 34, -8), (182, 46, -50), (207, 64, -112), (214, 82, -190), (230, 92, -285), (264, 98, -400), (292, 106, -520), (302, 114, -640), (284, 116, -742)], 10), ([(64, -8, 206), (104, 36, 166), (122, 44, 116), (128, 46, 74), (152, 44, 36), (172, 52, -6), (176, 60, -60), (188, 78, -140), (212, 96, -240), (244, 108, -360), (262, 118, -470), (256, 126, -570)], 7.5),
    ([(70, 0, 204), (106, 44, 160), (122, 52, 106), (142, 54, 70), (160, 50, 38), (158, 52, 2), (150, 56, -40), (164, 74, -120), (190, 92, -230), (206, 104, -330)], 4.2), ([(56, -26, 200), (95, -14, 160), (109, 1, 108), (106, 12, 60), (118, 14, 18), (146, 20, -22), (172, 30, -58), (186, 44, -104), (180, 58, -160)], 4.6), ([(84, -10, 180), (112, 12, 126), (118, 20, 80), (134, 24, 44), (150, 30, 6), (146, 38, -44), (138, 46, -84)], 2.4)]


def soften(P, s):
    from scipy.ndimage import gaussian_filter1d
    return gaussian_filter1d(P, s, axis=0, mode="nearest")


def lift_over(P, tree, gap=.0036, zmin=1.33, axis=(0, .02)):
    """Radial lift that keeps a loose strand outside the mantle, spread along the strand so that it never dives in and out."""
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    c = np.array(axis); d = P[:, :2] - c; r = np.linalg.norm(d, axis=1); d = d / np.maximum(r, 1e-6)[:, None]; e = np.zeros(len(P))
    for i, p in enumerate(P):
        if p[2] < zmin: continue
        h = tree.ray_cast(Vector((c[0] + d[i, 0] * .6, c[1] + d[i, 1] * .6, p[2])), Vector((-d[i, 0], -d[i, 1], 0)), .6)
        if h[0] is not None: e[i] = max(0, .6 - h[3] + gap - r[i])
    e = np.maximum(gaussian_filter1d(maximum_filter1d(e, 7, mode="nearest"), 2.5, mode="nearest"), e); P = P.copy(); P[:, :2] += d * e[:, None]; return P


def build_locks(mantle=None):
    H, F = Hair(), Hair(); r = RNG
    def normals(P, s): m = to_mm(P); return smooth_rows(np.where((m[:, 2] > 55)[:, None], env_normal(m), np.array([s * .42, -.90, .06])), 9)
    for s in (-1, 1):
        path = []; beat = None
        for j_, (pts, w, tip, ao, tint) in enumerate(LOCKS):
            H.tag = (11 if s > 0 else 21) + (1, 2, 0)[j_]
            c = np.array(pts, float); sh_, ph = r.uniform(-4, 4), r.uniform(0, 6.28); beat = beat or (sh_, ph); c[7:, 0] += beat[0] + .3 * (sh_ - beat[0]) + 5 * np.sin(np.arange(len(c) - 7) * .9 + beat[1]); c[-1, 2] += r.uniform(-14, 14); P = spline(W2(c * np.array([s, 1, 1])), 72); t = np.linspace(0, 1, 72); path.append(P); N = normals(P, s); mm = to_mm(P)
            strand(H, P, N, w * 1e-3 * needle(t, .45, .14, tip, 1.25), sec="wide" if w > 14 else "thin", ao=np.interp(t, [0, .05, .14, 1], [.62, .86, 1, 1]) * ao, tint=tint + r.uniform(0, .015), hl=highlight(mm, r.uniform(-6, 6)), vol=.62, twist=np.radians(20) * np.sin(t * 7 + s) * smoothstep(.4, .75, t))
        for (i, a, d, w, e) in SPLIT:
            H.tag = (11 if s > 0 else 21) + (1, 2, 0)[i]
            P = path[i]; n = len(P); j0, j1 = int(a * n), int(e * (n - 1)); q = P[j0:j1 + 1]; k = len(q); t = np.linspace(0, 1, k); N = normals(q, s); T_, N_, B_ = frame_path(q, N); d_ = d * r.uniform(.8, 1.25); wob = r.uniform(3, 7) * .45 * np.sin(t * r.uniform(4, 8) + r.uniform(0, 6.28)) * smoothstep(.2, .6, t); q = q + np.array([s, 0, 0]) * ((d_ * smoothstep(0, .9, t) + wob) * 1e-3)[:, None] + N_ * (-.0015 + .0040 * smoothstep(0, .25, t))[:, None]
            strand(H, q, N_, w * 1e-3 * needle(t, .15, .25, .42, 1.3), tint=r.uniform(0, .02), root=0, twist=np.radians(24) * np.sin(t * 6 + d) * smoothstep(.3, .7, t))
        for (pts, w) in SWEEP:
            F.tag = 14 if s > 0 else 24; c = np.array(pts, float); c[5:9] += np.array([16, -12, 0]) * (s > 0 and w == 10);          # her left: beside the long ribbon
            c[4:] += r.uniform(-7, 7, (len(c) - 4, 3)) * np.array([1, .5, .4]); P = spline(W2(c * np.array([s, 1, 1])), 96); P = P + train_push(P, .010); P = lift_over(P, mantle) if mantle else P; P = soften(P, 4.0); t = np.linspace(0, 1, 96); N = smooth_rows(np.where((P[:, 2] > CHIN_Z + .06)[:, None], env_normal(to_mm(P)), unit(np.c_[P[:, 0], P[:, 1] - .06, 0 * t])), 9)
            strand(F, P, N, w * 1e-3 * needle(t, .25, .20, .50, 1.2), root=.6, hl=highlight(to_mm(P)) * .6, twist=np.radians(34) * np.sin(t * 6 + w) * smoothstep(.25, .6, t))
    return H, F


# ------------------------------------------------------------------ L06 : the arc on top, cap below everything
def build_arc(tree=None):
    H = Hair(); P = np.array([(-3, -50, 204), (-13, -59, 221), (-22.5, -64, 243), (-18.5, -60, 260.5), (-4, -51, 267.5), (14.5, -42, 265.5), (33, -34, 253), (47, -30, 234.5), (55, -35, 216), (56, -47, 202), (51, -58, 193.5), (41, -64, 191)]); g_ = np.array([1.22, 1, 1.20]); P = P[0] + (P - P[0]) * g_; c_ = P[0] + (np.array([14, -47, 232.0]) - P[0]) * g_; p = spline(P, 72); t = np.linspace(0, 1, 72)
    if tree is not None:                                                        # the end of the loop rests on the crown
        w = W2(p)
        for i in range(41, 72):
            h = tree.ray_cast(Vector((w[i, 0], -1, w[i, 2])), Vector((0, 1, 0)))
            if h[0] is not None: p[i, 1] = min(p[i, 1], h[0].y * 1e3 - 4.0)
        for _ in range(14): p[1:-1, 1] = .5 * p[1:-1, 1] + .25 * (p[:-2, 1] + p[2:, 1])
    N = unit(p - c_); W = np.interp(t, [0, .06, .22, .40, .62, .80, 1], [.0020, .0038, .0072, .0056, .0078, .0052, .0001]); tw = np.radians(np.interp(t, [0, .20, .42, .60, .85, 1], [10, 58, 22, 48, 18, 30]))
    strand(H, W2(p), N, W, T=np.minimum(W * .16, .0011), twist=tw, hl=np.interp(t, [0, .30, .42, .55, 1], [0, .1, .9, .2, 0]), vol=.3, root=.4); q = p + np.array([1.6, -1.0, 1.4]) * np.sin(t * np.pi)[:, None]; e = 66; strand(H, W2(q[:e]), N[:e], W[:e] * .22 * np.clip((e - 1 - np.arange(e)) / (.3 * e), 0, 1), root=.4)
    for s, a, z in ((-1, 26, 10), (1, 24, 9), (-1, 15, 13), (1, 14, 12)):        # small tuft at the whorl
        g = spline(np.array([(0, -51, 204), (s * a * .5, -57, 205 + z), (s * a, -63, 201 + z * .3), (s * a * 1.35, -71, 186)]), 18); strand(H, W2(g), env_normal(g), .0042 * needle(np.linspace(0, 1, 18), .4, .3, .4, 1.2), root=.3)
    return H


def build_cap():
    """Closed under-surface with the strand texture so that neither the parting nor the forehead ever opens."""
    H = Hair(); n = 22
    for s in (-1, 1):
        q = np.linspace(0, 1, 30); t = np.linspace(0, TC, n); G = np.concatenate([surf(s, np.full(n, a), t, .62)[0] for a in q]); N = env_normal(to_mm(G)); G = G - N * .002; f = grid_faces(len(q), n, flip=s > 0); U = np.array([(.25 * ((i / 7.0) % 1), -j / n * .5) for i in range(len(q)) for j in range(n)]); a = np.tile(np.interp(np.linspace(0, 1, n), [0, .12, .4, 1], [.50, .66, .62, .45]), len(q))
        H.grid(G, f, U, N, a, np.tile([.915, .885, .945, 1.0], (len(G), 1)))
        x = np.linspace(0, 58, 18) * s; z = np.linspace(203, 166, 13); X, Z = np.meshgrid(x, z, indexing="ij"); Y = front_env(X.ravel(), Z.ravel()); g = np.stack([X.ravel(), Y, Z.ravel()], 1); Nn = front_normal(X.ravel(), Z.ravel()); g = g - Nn * np.interp(Z.ravel(), [166, 190, 203], [10, 9, 7])[:, None]
        H.grid(W2(g), grid_faces(18, 13, flip=s < 0), np.array([(.25 * ((i / 9.0) % 1), -j / 13 * .3) for i in range(18) for j in range(13)]), Nn, np.interp(Z.ravel(), [166, 203], [.70, .60]), np.tile([.915, .885, .945, 1.0], (len(g), 1)))
    return H


# ------------------------------------------------------------------ bundles
NAMES = {**{10 * a + i: f"front_{'LR'[a - 1]}{i}" for a in (1, 2) for i in (1, 2, 3)}, 14: "sweep_L", 24: "sweep_R", 30: "back_C", **{30 + 10 * a + i: f"back_{'LR'[a]}{i}" for a in (0, 1) for i in range(1, 5)}}
final = lambda P: __import__("yx_shape").warp((np.asarray(P, float) - [0, 0, CHIN_Z]) * 1e3, True) * 1e-3 + [0, 0, CHIN_Z]


def at_z(P, z):
    """Point of a falling strand at height z."""
    o = np.argsort(P[:, 2], kind="stable"); return np.stack([np.interp(z, P[o, 2], P[o, j]) for j in range(3)], -1)


def back_clump(P):
    """Bundle of a strand of the mantle by its mean place around the back (final coordinates)."""
    lo = P[:, 2].min()
    if lo > 1.40: return 0
    q = np.array([at_z(P, z) for z in np.linspace(max(.72, lo + .03), max(1.18, lo + .06), 9)]); a = np.degrees(np.arctan2(q[:, 0], q[:, 1] + .02)).mean(); k = int(np.searchsorted([8, 19.5, 29, 46], abs(a)))
    return 30 if k == 0 else (30 if a > 0 else 40) + k


def bundles(HS):
    """Centre line of every bundle: mean of its strands at equal heights, then 13 even steps."""
    out = {}
    for c, name in NAMES.items():
        G = [final(h.guides[i]) for h in HS for i, k in enumerate(h.K) if k == c]; W = [np.ptp(g[:, 2]) for g in G]; G = [g for g, w in zip(G, W) if w > .55 * max(W)]
        if not G: continue
        top = min(1.505, np.median([g[:, 2].max() for g in G]) - .01); low = np.sort([g[:, 2].min() for g in G]); z = np.linspace(top, low[: max(len(low) // 3, 1)].mean(), 60); X = np.array([at_z(g, z) for g in G]); X[:, :, 2] = z; w = np.array([np.clip((z - g[:, 2].min()) / .03 + 1, .02, 1) for g in G]); P = (X * w[..., None]).sum(0) / w.sum(0)[:, None]; P[1:-1] = soften(P, 2.0)[1:-1]
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; P = np.stack([np.interp(np.linspace(0, d[-1], 13), d, P[:, j]) for j in range(3)], 1); out[name] = {"id": c, "side": name[-2] if name[-1].isdigit() else name[-1], "layer": {"f": "L03", "s": "L05", "b": "L04"}[name[0]], "strands": len(G), "points": np.round(P, 5).tolist()}
    return out


# ------------------------------------------------------------------ settling on the dressed figure
class Shell:
    """Signed distance to the outside of the dressed figure (skin, clothes, ornaments) on a grid, final coordinates.
    Everything between the body and its outermost garment counts as inside, so a strand can only be pushed outwards."""
    H = .0035; LO = np.array([-.40, -.250, .30]); HI = np.array([.40, .470, 1.56])
    FILL = ("YX_Body", "YX_Head", "YX_Bodice", "YX_Collar", "YX_Belt", "YX_Skirt", "YX_Sleeve", "YX_Train")                # closes the space between body and cloth in every horizontal slice
    REST = ("YX_Hand", "YX_Under", "YX_Bow", "YX_Stars", "YX_Piping", "YX_Choker", "YX_Streamer", "YX_Petticoat")

    def __init__(self):
        from scipy.ndimage import distance_transform_edt as edt, gaussian_filter, label
        import yx_shape; n = np.ceil((self.HI - self.LO) / self.H).astype(int); A, R = np.zeros(n, bool), np.zeros(n, bool)
        for o in bpy.data.objects:
            if o.type != "MESH" or not o.name.startswith(self.FILL + self.REST): continue
            V = get_co(o.data)
            if o.name == "YX_Head": V = yx_shape.warp((V - [0, 0, CHIN_Z]) * 1e3) * 1e-3 + [0, 0, CHIN_Z]
            i = np.floor((self.samples(o.data, V) - self.LO) / self.H).astype(int); i = i[((i >= 0) & (i < n)).all(1)]; A[tuple(i.T)] = True
            if o.name.startswith(self.FILL): R[tuple(i.T)] = True
        out, _ = label(~A); A |= out != out[0, 0, 0]                            # closed volumes
        X, Y = np.meshgrid(*(self.LO[k] + (np.arange(n[k]) + .5) * self.H for k in (0, 1)), indexing="ij"); r = np.hypot(X, Y + .01); a = np.arctan2(X, -(Y + .01)); na = 720; ia = ((a + np.pi) / (2 * np.pi) * na).astype(int) % na
        for k in range(n[2]):
            m = R[:, :, k]
            if not m.any(): continue
            e = np.zeros(na); np.maximum.at(e, ia[m], r[m]); w = 5; e = np.max([np.roll(e, j) for j in range(-w, w + 1)], 0); e = np.min([np.roll(e, j) for j in range(-w, w + 1)], 0); A[:, :, k] |= r < e[ia] - self.H * .5          # small gaps between samples are bridged
        D = (edt(~A) - edt(A)).astype(np.float32) * self.H; self.D = D; self.G = np.stack(np.gradient(gaussian_filter(D, 1.6), self.H), -1).astype(np.float32); self.n = n

    @staticmethod
    def samples(me, V, d=.0022):
        """Points on the surface, denser than the grid."""
        me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; l = np.max([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - a, axis=1), np.linalg.norm(c - b, axis=1)], 0); q = np.clip(np.ceil(l / d), 1, 60).astype(int); out = [V]
        for k in np.unique(q):
            m = q == k; i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing="ij"); f = i + j <= k; u, v = i[f] / k, j[f] / k; out.append((a[m][:, None] * (1 - u - v)[None, :, None] + b[m][:, None] * u[None, :, None] + c[m][:, None] * v[None, :, None]).reshape(-1, 3))
        return np.vstack(out)

    def at(self, P):
        """distance and outward direction"""
        from scipy.ndimage import map_coordinates as mc
        q = ((P - self.LO) / self.H - .5).T; d = mc(self.D, q, order=1, mode="nearest"); g = np.stack([mc(self.G[..., j], q, order=1, mode="nearest") for j in range(3)], -1); return d, unit(g)


def settle(H, sh, gap, top=1.475, sigma=.016, rank=None, only=None):
    """Lifts whole cross sections of every strand until all their points are gap metres outside of the shell; the lift is spread along the strand,
    so that it hangs in one taut bow over collar bone and collar.  Above `top` the strand stays where it was drawn."""
    worst = 0; more = lambda F: np.concatenate([F, .5 * (F + np.roll(F, -1, 1)), .5 * (F + F[np.minimum(np.arange(len(F)) + 1, len(F) - 1)]), .5 * (F + F[np.maximum(np.arange(len(F)) - 1, 0)])], 1)          # points between the vertices too: folds must not poke through wide faces
    for k, (e, n, m) in enumerate(H.ix):
        if only and not only(H.K[k]): continue
        V = H.V[e].reshape(n, m, 3); F = final(V); w = smoothstep(top, top - .045, F[..., 2].mean(1)); g0 = gap + (rank[k] if rank is not None else 0)
        if w.max() <= 0: continue
        M = 4 * m; d, _ = sh.at(more(F).reshape(-1, 3))
        if d.reshape(n, M).min(1)[w > .02].min(initial=9) > g0: continue
        L = arclen(F.mean(1)); K = np.exp(-.5 * ((L[:, None] - L[None]) / sigma) ** 2); K /= K.sum(1, keepdims=True); J = np.abs(L[:, None] - L[None]) < .012; Q = np.zeros((n, 3))
        for it in range(26):
            F = more(final(V + Q[:, None])); d, g = sh.at(F.reshape(-1, 3)); d = d.reshape(n, M); j = d.argmin(1); r = np.arange(n); need = np.maximum(g0 + .0004 - d[r, j], 0) * w; worst = max(worst, float(need.max())) if it == 0 else worst
            if need.max() < 1e-5: break
            step = g.reshape(n, M, 3)[r, j] * need[:, None]
            if it < 20: s_ = K @ step; f = (step * step).sum(1) / np.maximum((s_ * step).sum(1), 1e-12); a = np.where(need > 1e-6, np.clip(f, 1, 3), 1); a = np.where(J, a[None], 1).max(1); s_ = s_ * (K @ a)[:, None]; Q = Q + s_ * w[:, None]
            else: Q = Q + step
        if n > 8: Z = K @ Q; B = K @ K; Q = Q * .35 + Z * .65
        for it in range(6):
            F = more(final(V + Q[:, None])); d, g = sh.at(F.reshape(-1, 3)); d = d.reshape(n, M); j = d.argmin(1); r = np.arange(n); need = np.maximum(g0 - d[r, j], 0) * w
            if need.max() < 2e-4: break
            st = g.reshape(n, M, 3)[r, j] * need[:, None]; k3 = np.exp(-.5 * ((L[:, None] - L[None]) / .007) ** 2); k3 /= k3.sum(1, keepdims=True); Q = Q + np.where((need > 0)[:, None], .5 * st, 0) + k3 @ st
        H.V[e] = (V + Q[:, None]).reshape(-1, 3); g = H.guides[k]; H.guides[k] = g + Q[: len(g)]
    return worst


# ------------------------------------------------------------------ layering: ribbons lie on each other instead of cutting through
class Pile:
    """Height map of the hair laid down so far.  side = +-1: the waves beside the sleeves, seen along the direction their ribbons face
    (outwards and to the front); side = 0: the back, a cylinder around the body."""
    D = .0025

    def __init__(self, side): self.side = side; self.n = np.array([side * .90, -.436, 0]); self.t = np.array([side * .436, .90, 0]); self.M = np.full((520, 560), -9.0)

    def flat(self, P):
        """(column, row, height) of world points"""
        if self.side: return (P @ self.t + .45) / self.D, (P[..., 2] - .28) / self.D, P @ self.n
        r = np.hypot(P[..., 0], P[..., 1] + .02); return np.arctan2(P[..., 0], P[..., 1] + .02) * .26 / self.D + 260, (P[..., 2] - .28) / self.D, r

    def out(self, P): return np.broadcast_to(self.n, P.shape) if self.side else unit(np.stack([P[..., 0], P[..., 1] + .02, 0 * P[..., 0]], -1))

    @staticmethod
    def dense(F, up):
        """points on a strand (n, m, 3): between the rings and across the ribbon"""
        n, m = F.shape[:2]; d = np.linalg.norm(np.diff(F.mean(1), axis=0), axis=1); q = np.r_[0, np.cumsum(d)]; k = max(int(q[-1] / .0024), 2); e = np.linspace(0, q[-1], k); i = np.clip(np.searchsorted(q, e, "right") - 1, 0, n - 2); f = ((e - q[i]) / np.maximum(d[i], 1e-9))[:, None, None]; G = F[i] * (1 - f) + F[i + 1] * f
        T = G[:, :up]; T = np.concatenate([T, T[:, :-1] * .67 + T[:, 1:] * .33, T[:, :-1] * .33 + T[:, 1:] * .67], 1); U = G[:, up:]; return T, U, i + f[:, 0, 0]

    def top(self, c, r):
        i, j = np.round(c).astype(int), np.round(r).astype(int); ok = (i > 0) & (i < 519) & (j > 0) & (j < 559); i, j = np.clip(i, 1, 518), np.clip(j, 1, 558); return np.where(ok, self.M[i, j], -9)

    def add(self, T):
        c, r, h = (a.ravel() for a in self.flat(T)); i, j = np.round(c).astype(int), np.round(r).astype(int); ok = (i > 0) & (i < 519) & (j > 0) & (j < 559); np.maximum.at(self.M, (i[ok], j[ok]), h[ok])


def layer(HS, clumps, side, eps=.0006, cap=.045, top=1.42):
    """Lays the strands of these bundles on each other, the inner ones first; every strand keeps its course and only moves along the view direction."""
    from scipy.ndimage import gaussian_filter
    pile = Pile(side); L_ = []; A, B = np.zeros(pile.M.shape), np.zeros(pile.M.shape)
    for h in HS:
        for k, (e, n, m) in enumerate(h.ix):
            if h.K[k] not in clumps: continue
            F = final(h.V[e].reshape(n, m, 3)); T, U, q = pile.dense(F, SEC_UP[m]); c, r, z = pile.flat(T[:, : SEC_UP[m]].mean(1)); ok = (T[:, 0, 2] < 1.30) & (c > 0) & (c < 519) & (r > 0) & (r < 559); i = (np.round(c[ok]).astype(int), np.round(r[ok]).astype(int)); np.add.at(A, i, z[ok]); np.add.at(B, i, 1); L_.append([h, k, e, n, m, i, z[ok]])
    ref = gaussian_filter(A, 14) / np.maximum(gaussian_filter(B, 14), 1e-9); L_ = [q for q in L_ if len(q[6]) > 3]; L_.sort(key=lambda q: float(np.mean(q[6] - ref[q[5]])) - .004 * (np.ptp(q[0].V[q[2]].reshape(q[3], q[4], 3)[q[3] // 2], 0).max() > .030)); big = 0
    for h, k, e, n, m, _, _ in L_:
        V = h.V[e].reshape(n, m, 3); up = SEC_UP[m]; F = final(V); L = arclen(F.mean(1)); K = np.exp(-.5 * ((L[:, None] - L[None]) / .022) ** 2); K /= K.sum(1, keepdims=True); w = smoothstep(top, top - .06, F[..., 2].mean(1)) * smoothstep(0, .09, L); D = np.zeros(n); O = pile.out(F.mean(1))
        for it in range(14):
            G = F + (O * D[:, None])[:, None]; T, U, q = pile.dense(G, up); X = np.concatenate([T, U], 1); c, r, z = pile.flat(X); need = (pile.top(c, r) + eps - z).max(1); i = np.clip(np.round(q).astype(int), 0, n - 1); nd = np.zeros(n); np.maximum.at(nd, i, need); nd = np.maximum(nd, 0) * w
            if nd.max() < 2e-4: break
            J = np.abs(L[:, None] - L[None]) < .014; D = np.minimum(D + (K @ np.where(J, nd[None], 0).max(1) if it < 9 else nd), cap)
        big = max(big, float(D.max())); Q = O * D[:, None]; h.V[e] = (V + Q[:, None]).reshape(-1, 3); h.guides[k] = h.guides[k] + Q; pile.add(pile.dense(final(h.V[e].reshape(n, m, 3)), up)[0])
    return big


def build(M):
    global TRAIN, RNG, HEAD
    h = bpy.data.objects["YX_Head"].data; rg = np.empty(len(h.vertices), np.float32); h.attributes["region"].data.foreach_get("value", rg); HEAD = BVHTree.FromPolygons([tuple(v) for v in get_co(h)], [tuple(p.vertices) for p in h.polygons if max(rg[i] for i in p.vertices) < .5]); TRAIN = train_tree(); RNG = np.random.default_rng(20); ol, mat = M["ol_hair"], M["hair"]; O = []
    cap = build_cap(); fr, side = build_fringe(); back, inner, fly = build_long(); locks, sweep = build_locks(back.tree()); arc = build_arc(BVHTree.FromPolygons([tuple(v) for v in np.vstack(fr.V + back.V)], fr.F + [tuple(i + fr.n for i in f) for f in back.F]))
    for h in (back, inner, fly): h.K = [back_clump(final(g)) for g in h.guides]
    sh = Shell(); short = lambda c: c == 0; w = {"locks": settle(locks, sh, .0070, 1.485, .020, rank=[.0011 * (j % 5) for j in range(locks.s)])}
    for h, name, gap in ((back, "back", .0085), (inner, "inner", .0070), (fly, "fly", .0070), (sweep, "sweep", .0085)): w[name] = settle(h, sh, gap, 1.440, .024)
    z = [layer((inner, back, fly), {34 if g > 0 else 44}, g, cap=.012) for g in (1, -1)] + [layer((inner, back, fly), {30, 31, 32, 33, 41, 42, 43}, 0, cap=.014)]; print("layered, up to mm", [round(v * 1e3, 1) for v in z])
    for h, gap in ((back, .0080), (inner, .0068), (fly, .0068)): settle(h, sh, gap, 1.440, .024)
    print("lifted by up to mm", {k: round(v * 1e3, 1) for k, v in w.items()})
    for h, name, th in ((cap, "L08_CrownBase", .00001), (fr, "L01_Fringe", .00036), (side, "L02_SideFringe", .00036), (locks, "L03_FrontLocks", .00036), (back, "L04_BackMantle", .00034), (inner, "L04_BackInner", .00001), (fly, "L05_Flyaway", .00026), (sweep, "L05_Sweep", .00030), (arc, "L06_TopArc", .00036)): O.append(h.make("YX_Hair_" + name, mat, ol, th))
    if LOD == 1: json.dump(bundles((locks, back, inner, fly, sweep)), open(ROOT + "/scripts/data/hair_bundles.json", "w"), indent=1); json.dump({n: [np.round(g[:: max(len(g) // 11, 1)], 4).tolist() for g in h.guides] for h, n in ((side, "L02"), (locks, "L03"), (back, "L04"), (fly, "L05"), (sweep, "L05S"), (arc, "L06"))}, open(ROOT + "/scripts/data/hair_guides.json", "w")); return O
