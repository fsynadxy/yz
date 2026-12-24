# -*- coding: utf-8 -*-
"""银星 - head mesh, ears, eyes, lashes, brows, mouth interior."""
import numpy as np, os, importlib
import yx_common as Y
from yx_common import *
import yx_head_surface as H
import yx_head_topo as T

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
HY = 0.0


def world(p):
    p = np.asarray(p, float)
    return np.stack([p[..., 0] * 1e-3, p[..., 1] * 1e-3 + HY, p[..., 2] * 1e-3 + CHIN_Z], -1)


def S_xz(x, z, off=0.0):
    """Surface point under the front projection (x, z); off is added to y (mm, + = inwards)."""
    x = np.asarray(x, float); z = np.asarray(z, float)
    ph, t = H.front_to_param(x, z)
    P = H.surface(ph, t); P[:, 1] += off
    return P


from yx_head_uv import head_uv, uv_to_param


# ------------------------------------------------------------------ shading normals
def proxy_normals(ph, t):
    """Normals of the featureless surface, blended to an ellipsoid: clean anime light on the face."""
    e1, e2 = 1.0, 0.012
    P = H.base_surface(ph, t)
    a = H.base_surface(np.abs(ph) + e1, t) - H.base_surface(np.maximum(np.abs(ph) - e1, -1), t)
    t0, t1 = np.clip(t - e2, 0, 1), np.clip(t + e2, 0, 1)
    b = H.base_surface(np.abs(ph), t1) - H.base_surface(np.abs(ph), t0)
    n = np.cross(b, a)
    n = unit(n)
    c = np.array([0, 12.0, 92.0]); q = H.base_surface(np.abs(ph), t)
    s = unit((q - c) / np.array([70.0, 92.0, 118.0]) ** 2 * 5000)
    flip = np.sum(n * s, 1) < 0
    n[flip] *= -1
    return n, s, P


# ------------------------------------------------------------------ ear
def load_ear():
    d = np.load(DATA + "/mh_base.npz"); co = d["co"]; F = d["F"]; ear = d["ear"]
    S = set(ear.tolist()); m = {v: i for i, v in enumerate(ear.tolist())}
    F = [[m[i] for i in f if i >= 0] for f in F if all((i in S) for i in f if i >= 0)]
    V = co[ear] * 1000.0
    cnt = {}
    for f in F:
        for i in range(len(f)):
            e = (f[i], f[(i + 1) % len(f)]); cnt[e] = 1
    bd = [e for e in cnt if (e[1], e[0]) not in cnt]
    nx = dict(bd); s = bd[0][0]; L = [s]
    while nx[L[-1]] != s: L.append(nx[L[-1]])
    return V, F, L


def ring_distance(V, F, L):
    d = np.full(len(V), 99.0); d[L] = 0
    nb = [set() for _ in V]
    for f in F:
        for i in range(len(f)): nb[f[i]].add(f[(i + 1) % len(f)]); nb[f[(i + 1) % len(f)]].add(f[i])
    fr = list(L); k = 0
    while fr:
        k += 1; nx = []
        for a in fr:
            for b in nb[a]:
                if d[b] > k: d[b] = k; nx.append(b)
        fr = nx
    return d, nb


def shape_ear(V, F, L):
    """Fit the base-mesh ear to the F03 outline (side) and the F01 flare (front)."""
    y, z = V[:, 1], V[:, 2]
    d, _ = ring_distance(V, F, L); W = V[d >= 3]
    a = [W[np.argmin(W[:, 2])], W[np.argmax(W[:, 2])], W[np.argmax(W[:, 1])]]
    A = np.array([[p[1], p[2], 1] for p in a]); B = np.array([(10.5, 36.5), (28.0, 84.0), (40.5, 68.0)])
    M = np.linalg.solve(A, B)
    yz = np.c_[y, z, np.ones(len(V))] @ M
    # protrusion from the plane of the boundary loop
    bl = V[L]; G = np.c_[bl[:, 1], bl[:, 2], np.ones(len(L))]
    pl, *_ = np.linalg.lstsq(G, bl[:, 0], rcond=None)
    p = V[:, 0] - np.c_[y, z, np.ones(len(V))] @ pl
    ph, t = T.side_to_param(yz[:, 0], yz[:, 1])
    xh = H.surface(ph, t)[:, 0]
    fr = 10 + (yz[:, 1] - 40) * 0.17
    x = xh + p * 0.95 + np.clip(yz[:, 0] - fr, 0, 40) * 0.30
    return np.c_[x, yz]


# ------------------------------------------------------------------ head
def build_head():
    M = T.build(levels=1)
    P, F, par = M["co"].copy(), [list(f) for f in M["faces"]], M["param"].copy()
    N0 = len(P)
    n_base, n_ell, _ = proxy_normals(par[:, 0], par[:, 1])
    region = np.zeros(N0)                                   # 0 skin, 1 ear, 2 lid rim, 3 mouth inside
    uv = head_uv(par[:, 0], par[:, 1])
    P = list(P); uv = list(uv); region = list(region); nb = list(n_base); ne = list(n_ell); prm = list(par)

    def add(p, u, r, n, n2, q=(0, 0)):
        P.append(np.asarray(p, float)); uv.append(np.asarray(u, float)); region.append(r)
        nb.append(np.asarray(n, float)); ne.append(np.asarray(n2, float)); prm.append(np.asarray(q, float)); return len(P) - 1

    # ---- eyelid thickness and socket
    L = M["loops"]["eye"][-1]; n = len(L)
    c = np.array([T.EYE_X, 77.5])
    prev = L
    for dy, sc in ((0.9, 1.0), (2.3, 1.03), (5.0, 1.13)):
        ring = []
        for i in L:
            p = np.array(P[i]); d = p[[0, 2]] - c
            q = p.copy(); w = smoothstep(47, 57, p[0]) if p[0] > 0 else smoothstep(47, 57, -p[0]); n_ = unit(np.asarray(nb[i], float) * (.15 + .85 * w) + np.array([0, -1.0, 0]) * (1 - w) * .85); q -= n_ * dy; q[[0, 2]] += d * (sc - 1) * (1 - w)
            ring.append(add(q, uv[i], 2, nb[i], ne[i]))
        for i in range(n):
            j = (i + 1) % n
            F.append([prev[j], prev[i], ring[i], ring[j]])
        prev = ring
    # ---- ear
    EV, EF, EL = load_ear(); dist, nbh = ring_distance(EV, EF, EL); EV = shape_ear(EV, EF, EL)
    HL = M["loops"]["ear"][-1]; m = len(HL); assert m == len(EL), (m, len(EL))
    hp = np.array([P[i] for i in HL]); ep = EV[EL]
    best = None
    for rev in (False, True):
        h = hp[::-1] if rev else hp
        for s in range(m):
            e = np.linalg.norm(np.roll(h, s, 0) - ep, axis=1).sum()
            if best is None or e < best[0]: best = (e, rev, s)
    _, rev, s = best
    HLm = list(np.roll(np.array(HL[::-1] if rev else HL), s))
    delta = np.array([P[i] for i in HLm]) - EV[EL]
    from scipy.spatial import cKDTree
    tr = cKDTree(EV[EL]); d4, i4 = tr.query(EV, k=4); w = 1 / np.maximum(d4, 0.3); w /= w.sum(1, keepdims=True)
    EV2 = EV + (delta[i4] * w[..., None]).sum(1) * np.where(dist < 5, (1 - dist / 5.0) ** 2, 0)[:, None]
    A_ = [np.array(sorted(b)) for b in nbh]; fixed = np.zeros(len(EV2), bool); fixed[EL] = True
    for it in range(8):
        lap = np.array([EV2[a].mean(0) for a in A_]) - EV2
        w_ = np.where(dist <= 2, .45, .10); w_[fixed] = 0
        EV2 = EV2 + lap * w_[:, None]
    # unit ear uv islands in the band above the scalp
    eu = np.c_[(EV[:, 1] - EV[:, 1].min()) / 50.0, (EV[:, 2] - EV[:, 2].min()) / 50.0]
    eu = np.c_[0.80 + eu[:, 0] * 0.12, 0.878 + eu[:, 1] * 0.118]
    emap = {a: b for a, b in zip(EL, HLm)}
    for i in range(len(EV)):
        if i in emap: continue
        emap[i] = add(EV2[i], eu[i], 1, (0, 0, 0), (0, 0, 0), (100, 0))
    for f in EF: F.append([emap[i] for i in f])
    nEar = len(P)
    # ---- mouth interior (half), open at the centre line
    ML = M["loops"]["mouth"][-1]; k = len(ML)
    prev = ML
    a = np.linspace(0, np.pi, k)
    for dy, hw, hh, dz in ((0.8, 7.2, 0.12, 0), (3.2, 9.0, 1.6, 0), (9, 14.5, 6.5, -0.5), (20, 17.0, 9.0, -1.0), (31, 13.5, 8.0, -1.0), (37, 6.0, 4.0, 0.5)):
        ring = []
        for j, i in enumerate(ML):
            base = P[i]
            if dy < 1:
                q = np.array([base[0] * 1.02, base[1] + dy, base[2]])
            else:
                x = hw * np.sin(a[j]); zz = 30.0 + dz + hh * np.cos(a[j])
                y0 = np.interp(x, [0, 20], [-81, -72])
                q = np.array([x, y0 + dy, zz])
            ring.append(add(q, (0.10 + 0.05 * q[0] / 17, 0.90 + 0.06 * (j / (k - 1))), 3, (0, -1, 0), (0, -1, 0)))
        for i in range(k - 1): F.append([prev[i], ring[i], ring[i + 1], prev[i + 1]][::-1])
        prev = ring
    # close the throat
    for i in range((k - 1) // 2):
        a1, b1, c1, d1 = prev[i], prev[i + 1], prev[k - 2 - i], prev[k - 1 - i]
        if b1 == c1: F.append([a1, b1, d1][::-1])
        else: F.append([a1, b1, c1, d1][::-1])
    P = np.array(P); uv = np.array(uv); region = np.array(region); nb = np.array(nb); ne = np.array(ne); prm = np.array(prm)

    # ---- mirror
    on = np.abs(P[:, 0]) < 1e-6; P[on, 0] = 0
    N = len(P); mp = np.empty(N, int); cnt = N
    for i in range(N):
        if on[i]: mp[i] = i
        else: mp[i] = cnt; cnt += 1
    off = ~on
    mir = lambda A, s: np.vstack([A, A[off] * np.array(s)])
    P2 = mir(P, (-1, 1, 1)); nb2 = mir(nb, (-1, 1, 1)); ne2 = mir(ne, (-1, 1, 1))
    keep = region[off] == 1                                 # both ears share one island
    u2 = np.vstack([uv, np.c_[np.where(keep, uv[off][:, 0], 1 - uv[off][:, 0]), uv[off][:, 1]]])
    rg2 = np.r_[region, region[off]]; prm2 = np.vstack([prm, prm[off] * np.array([-1, 1])])
    F2 = F + [[int(mp[i]) for i in f][::-1] for f in F]
    # the seam of the UV map runs down the back of the head: loops at phi = 180 on the mirrored side
    lu = []
    nF = len(F)
    for fi, f in enumerate(F2):
        for i in f:
            q = u2[i].copy()
            if fi >= nF and i < N and on[i] and prm2[i, 0] >= 179.9 and rg2[i] == 0: q[0] = 1 - q[0]
            lu.append(q)
    lu = np.array(lu)
    obj = mesh_obj("YX_Head", world(P2), F2, uvs=lu, collection="YX_Head")
    me = obj.data
    # ---- normals: smooth proxy on the face, true normals on ears / neck / rims
    tn = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("normal", tn); tn = tn.reshape(-1, 3)
    blend = unit(nb2 * 0.55 + ne2 * 0.45)
    zz = P2[:, 2]; ph = np.abs(prm2[:, 0])
    w = np.where(rg2 == 0, 1.0, 0.0)
    w = w * smoothstep(-1, 12, zz) * (1 - smoothstep(84, 100, ph) * 0.75)
    w = np.where(rg2 == 2, 1.0, w)
    N3 = unit(tn * (1 - w)[:, None] + blend * w[:, None])
    me.normals_split_custom_set_from_vertices(N3.tolist())
    set_attr(me, "region", rg2)
    ow = np.where(rg2 >= 2, 0.0, 1.0)
    ax = np.abs(P2[:, 0]); fz = P2[:, 2]
    ex = ((ax - T.EYE_X) / 27.0) ** 2 + ((fz - 78) / 13.0) ** 2; front = P2[:, 1] < -12
    ow = np.where((rg2 == 0) & front & (ex < 1.0), 0.0, ow)
    mx = (ax / 11.0) ** 2 + ((fz - 30) / 4.5) ** 2; ow = np.where((rg2 == 0) & front & (mx < 1), np.clip((mx - .5) * 2, 0, 1), ow)
    vg = obj.vertex_groups.new(name="OL")
    for i, w0 in enumerate(ow):
        if w0 > 0: vg.add([i], float(w0), "REPLACE")
    set_attr(me, "hp", np.c_[P2])                             # head-local mm, for painting
    # face / inside material split
    r = rg2
    mi = np.array([1 if min(r[i] for i in f) == 3 or (sum(r[i] == 3 for i in f) >= 2) else 0 for f in F2])
    obj["yx_mi"] = 1
    quiet = np.array([all(ow[i] == 0 and r[i] != 3 for i in f) for f in F2])                 # around the eyes and lips: no contour shell at all
    return obj, mi, dict(P=P2, F=F2, region=rg2, N0=N0, quiet=quiet)


# ------------------------------------------------------------------ eyes
def eye_fan(rs, ns=64, off=2.0, scale=1.0):
    """Polar grid over the eye opening. rs: radii as fractions of the lid contour."""
    s = np.arange(ns) / ns
    C = T.eye_curve(s); c = np.array([T.EYE_X, 77.8])
    V = [c]; U = [(0.5, 0.5)]
    for r in rs:
        q = c + (C - c) * r
        V += list(q)
    V = np.array(V)
    F = [[0, 1 + (j + 1) % ns, 1 + j] for j in range(ns)]
    for i in range(len(rs) - 1):
        for j in range(ns):
            a = 1 + i * ns + j; b = 1 + i * ns + (j + 1) % ns
            F.append([a, b, b + ns, a + ns])
    return V, F


def build_eyes():
    out = []
    # the eyeball surface is flatter than the face, so the iris keeps its shape from the side
    def ball(xz, d):
        x, z = xz[:, 0], xz[:, 1]
        P = S_xz(np.clip(x, 13.0, 61.5), z)
        # plane through the iris centre, blended with the lid surface near the rim
        p0 = S_xz([T.EYE_X], [78.0])[0]
        slope = 0.62
        yp = p0[1] + slope * (x - T.EYE_X) + 0.016 * (x - T.EYE_X) ** 2 + 0.010 * (z - 78) ** 2 * 0.6
        r = np.clip(np.abs(x - T.EYE_X) / 19.0, 0, 1) ** 2
        y = (np.maximum(yp, P[:, 1] - 0.4) * (1 - r) + P[:, 1] * r)
        return np.c_[x, y + d, z]
    rs = [0.12, 0.25, 0.4, 0.55, 0.7, 0.84, 0.95, 1.03, 1.12]
    V, F = eye_fan(rs)
    Pw = ball(V, 2.1 - 1.55 * smoothstep(27.5, 19.5, V[:, 0]) - 1.15 * smoothstep(53.0, 58.0, V[:, 0]))          # close to the lid edge in both corners: no socket wall shows
    uvw = np.c_[(V[:, 0] - T.EYE_X) / 52 + 0.5, (V[:, 1] - 78) / 26 + 0.5]
    # iris
    nr, ns = 9, 48
    th = np.arange(ns) / ns * 2 * np.pi
    VI = [(T.EYE_X, T.IRIS_Z)]; UI = [(0.5, 0.5)]
    for i in range(1, nr + 1):
        r = i / nr
        VI += [(T.EYE_X + T.IRIS_R * r * np.cos(t), T.IRIS_Z + T.IRIS_R * r * np.sin(t)) for t in th]
        UI += [(0.5 + 0.5 * r * np.cos(t), 0.5 + 0.5 * r * np.sin(t)) for t in th]
    VI = np.array(VI); UI = np.array(UI)
    FI = [[0, 1 + j, 1 + (j + 1) % ns] for j in range(ns)]
    for i in range(nr - 1):
        for j in range(ns):
            a = 1 + i * ns + j; b = 1 + i * ns + (j + 1) % ns
            FI.append([a, a + ns, b + ns, b])
    PI = ball(VI, 1.55)
    # highlights
    def disc(cx, cz, rx, rz, d, n=24, q=0.0, ph=0.0):
        """Small light shape; q: how far it leaves the ellipse towards a soft crooked square (H01)."""
        t = np.arange(n) / n * 2 * np.pi; k = 1 + q * (np.cos(4 * (t - ph)) * .55 + np.cos(3 * t + 1.1) * .35 + np.cos(2 * t + .4) * .30)
        v = np.r_[[(cx, cz)], np.c_[cx + rx * k * np.cos(t), cz + rz * k * np.sin(t)]]
        f = [[0, 1 + j, 1 + (j + 1) % n] for j in range(n)]
        return ball(v, d), f
    for side, sx in (("L", 1), ("R", -1)):
        m = np.array([sx, 1, 1])
        fl = (lambda G: G) if sx == 1 else (lambda G: [g[::-1] for g in G])
        o = mesh_obj(f"YX_EyeWhite_{side}", world(Pw * m), fl([f[::-1] for f in F]), uvs=uvw, collection="YX_Face"); out.append(o)
        ui = UI.copy()                                   # same light direction in both eyes: do not mirror the texture
        if sx == -1: ui[:, 0] = 1 - ui[:, 0]
        o = mesh_obj(f"YX_Iris_{side}", world(PI * m), fl(FI), uvs=ui, collection="YX_Face"); out.append(o)
        # main highlight up towards the viewer's left, small one next to it (S02)
        vs, fs = [], []
        for (dx, z, rx, rz, q, ph) in ((-.5 * sx, 83.1, 1.10, .82, .075, .6), (-2.9 * sx, 83.4, .48, .44, .10, .2), (-.9 * sx, 80.7, .22, .26, 0, 0), (-1.5 * sx, 81.6, .16, .16, 0, 0)):
            v, f = disc(T.EYE_X + dx, z, rx, rz, 0.95, q=q, ph=ph)
            fs += [[i + len(vs) for i in g] for g in f]; vs += list(v)
        o = mesh_obj(f"YX_EyeLight_{side}", world(np.array(vs) * m), fl(fs), collection="YX_Face"); out.append(o)
    return out


# ------------------------------------------------------------------ lashes and brows (alpha cards)
def strip(rows, us, vs):
    """rows: list of (n,3) polylines -> grid mesh"""
    R = np.array(rows); nr, n = R.shape[:2]
    V = R.reshape(-1, 3)
    U = np.array([(us[j], vs[i]) for i in range(nr) for j in range(n)])
    F = []
    for i in range(nr - 1):
        for j in range(n - 1):
            a = i * n + j; F.append([a, a + 1, a + n + 1, a + n])
    return V, U, F


LASH_MM = dict(up_len=57.0, up_lo=-4.5, up_hi=9.5, lo_len=46.0, lo_lo=-5.0, lo_hi=1.2)


def upper_lash_path(n=40):
    """Lid margin followed by the wing, (n,3) in mm and the running length."""
    s = np.linspace(0.012, 0.432, 31)
    C = T.eye_curve(s); A = S_xz(C[:, 0], C[:, 1])
    W = np.array([(58.4, -35.1, 80.9), (61.8, -33.1, 80.8), (65.6, -31.0, 81.5), (69.4, -28.8, 82.7), (73.2, -26.4, 84.4)])          # stands off the temple: the wing lies on top of the side hair (H01, H03)
    A = np.vstack([A, W])
    return spline(A, n)


def build_lashes():
    out = []
    P = upper_lash_path(44); n = len(P)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, [0, 2]], axis=0), axis=1))]
    fu = L / L[-1]                                        # 0 inner .. 1 wing tip
    tang = unit(np.gradient(P, axis=0))
    # outward direction of the lid: mostly forward, turning sideways at the outer corner
    ph = np.radians(np.interp(P[:, 0], [15, 37, 50, 58, 71], [4, 26, 44, 62, 74]))
    fwd = np.stack([np.sin(ph), -np.cos(ph), np.zeros(n)], 1)
    up = np.array([0, 0, 1.0]) + 0.0 * fwd
    up = unit(up - (up * tang).sum(1, keepdims=True) * tang * 0.75)
    H1 = np.interp(fu, [0, .1, .3, .6, .75, .9, 1], [0.75, 0.9, 1, 1.0, 0.95, 0.8, 0.6])
    rows, vs = [], []; off = .75 * np.exp(-((fu - .62) / .15) ** 2)                       # the lid bulges forward beside the outer corner
    for h in (-4.5, -2.2, 0.0, 1.8, 3.6, 5.6, 7.6, 9.5):
        if h <= 0:
            f = (0.55 + (-h) * 0.42 + off)[:, None]; q = P + fwd * f + up * h * np.interp(fu, [0, .7, 1], [1, .9, .5])[:, None]
        else:
            f = 0.55 + 5.2 * np.sin(np.clip(h / 9.5, 0, 1) * np.pi / 2)
            q = P + fwd * (f * np.interp(fu, [0, .12, .5, .8, 1], [.45, .75, 1, .8, .35]) + off)[:, None] + up * (h * H1)[:, None]
        rows.append(q); vs.append((h + 4.5) / 14.0)
    V, U, F = strip(rows, fu, vs)
    U = np.c_[U[:, 0] * 0.98 + 0.01, 0.5 + U[:, 1] * 0.49]
    lashes = [(V, U, F)]
    # lower lashes
    s = np.linspace(0.985, 0.515, 34); C = T.eye_curve(s); Q = S_xz(C[:, 0], C[:, 1])
    ph = np.radians(np.interp(Q[:, 0], [15, 37, 50, 58], [4, 26, 44, 62]))
    fwd = np.stack([np.sin(ph), -np.cos(ph), np.zeros(len(Q))], 1); u = np.linspace(0, 1, len(Q))
    tang = unit(np.gradient(Q, axis=0)); dn = np.array([0, 0, -1.0]) * np.ones((len(Q), 1)); dn = unit(dn - (dn * tang).sum(1, keepdims=True) * tang * 0.7)
    rows, vs = [], []
    for h in (1.2, 0.0, -1.6, -3.2, -5.0):
        f = 0.35 if h > 0 else 0.35 + 1.5 * np.sin(-h / 5 * np.pi / 2)
        b = S_xz(Q[:, 0] + dn[:, 0] * -h, Q[:, 2] + dn[:, 2] * -h) if h < 0 else Q + dn * -h
        rows.append(b + fwd * f); vs.append((h + 5.0) / 6.2)
    V2, U2, F2 = strip(rows, u, vs)
    U2 = np.c_[U2[:, 0] * 0.98 + 0.01, 0.255 + U2[:, 1] * 0.235]; F2 = [f[::-1] for f in F2]
    # outer corner wedge: closes the gap between wing and lower lash line
    e_ = np.vstack([T.eye_curve(np.linspace(.615, .512, 9)), [(61.6, 81.0), (64.0, 81.3)]]); q_ = spline(e_, 14); wk_ = np.interp(np.linspace(0, 1, 14), [0, .35, .8, 1], [.24, .52, .88, .70])
    nr_ = np.gradient(q_, axis=0); nr_ = unit(np.stack([nr_[:, 1], -nr_[:, 0]], 1))
    rows, vs = [], []
    for k_, v_ in ((-1.5, 1.0), (0, .5), (1.5, 0.0)):
        z_ = q_ + nr_ * (k_ * wk_)[:, None]; b_ = S_xz(np.minimum(z_[:, 0], 62.0), z_[:, 1]); b_[:, 0] = z_[:, 0]
        a_ = np.radians(np.interp(z_[:, 0], [50, 63], [44, 70]))
        rows.append(b_ + np.stack([np.sin(a_), -np.cos(a_), 0 * a_], 1) * .5); vs.append(v_)
    V4, U4, F4 = strip(rows, np.linspace(0, 1, 14), vs); U4 = np.c_[U4[:, 0] * .14 + .855, 0.015 + U4[:, 1] * .06]
    # brow
    B = np.array([(13.4, 101.0), (18.8, 102.7), (26.3, 103.9), (38.8, 104.6), (49.0, 104.1), (56.5, 102.9), (62.5, 101.2)])
    c = spline(B, 24); nrm = np.gradient(c, axis=0); nrm = np.stack([-nrm[:, 1], nrm[:, 0]], 1); nrm = unit(nrm)
    wd = np.interp(np.linspace(0, 1, 24), [0, .15, .5, .8, 1], [2.1, 2.3, 2.1, 1.5, .8])
    rows, vs = [], []
    for k in (-1, 0, 1):
        q = c + nrm * (wd * k)[:, None]; p = S_xz(np.minimum(q[:, 0], 62.4), q[:, 1])
        n3, _, _ = proxy_normals(*H.front_to_param(np.minimum(q[:, 0], 62.4), q[:, 1]))
        rows.append(p + n3 * 0.7); vs.append((k + 1) / 2)
    V3, U3, F3 = strip(rows, np.linspace(0, 1, 24), vs)
    U3 = np.c_[U3[:, 0] * 0.82 + 0.01, 0.01 + U3[:, 1] * 0.23]
    for nm, parts in (("YX_Lash", [(V, U, F), (V2, U2, F2), (V4, U4, F4)]), ("YX_Brow", [(V3, U3, F3)])):
        for side, sx in (("L", 1), ("R", -1)):
            vv, uu, ff = [], [], []
            for a, b, c0 in parts:
                ff += [[i + len(vv) for i in (g if sx == 1 else g[::-1])] for g in c0]; vv += list(a * np.array([sx, 1, 1])); uu += list(b)
            out.append(mesh_obj(f"{nm}_{side}", world(np.array(vv)), ff, uvs=np.array(uu), collection="YX_Face"))
    return out


# ------------------------------------------------------------------ teeth and tongue (hidden, ready for speech)
def build_mouth_parts():
    out = []
    for nm, z0, z1, sg in (("YX_TeethUpper", 34.2, 30.6, 1), ("YX_TeethLower", 25.6, 29.4, -1)):
        a = np.linspace(-1.25, 1.25, 25); V = []
        for (rx, ry, z) in ((11.0, 12.0, z0), (11.4, 12.6, 0.5 * (z0 + z1)), (11.0, 12.1, z1), (9.6, 10.6, z1), (9.0, 10.0, z0)):
            V += [(rx * np.sin(t), -62.5 - ry * np.cos(t), z) for t in a]
        F = grid_faces(5, 25, flip=sg > 0)
        out.append(mesh_obj(nm, world(np.array(V)), F, collection="YX_Face"))
    u = np.linspace(0, 1, 14); V = []
    for i, t in enumerate(u):
        y = -71 + 27 * t; w = 7.4 * np.sqrt(np.clip(1 - (1 - np.minimum(t * 2.2, 1)) ** 2, 0.02, 1)); zc = 25.8 + 1.6 * np.sin(t * 2.4)
        for a in np.arange(12) / 12 * 2 * np.pi:
            V.append((w * np.cos(a), y, zc + 1.9 * np.sin(a) * (1 - 0.35 * np.cos(a) ** 2) - (0.7 * np.exp(-(np.cos(a) / .3) ** 2) if np.sin(a) > 0 else 0)))
    F = grid_faces(14, 12, close_v=True) + [list(range(12))[::-1], list(range(13 * 12, 14 * 12))]
    out.append(mesh_obj("YX_Tongue", world(np.array(V)), F, collection="YX_Face"))
    return out
