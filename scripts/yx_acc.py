# -*- coding: utf-8 -*-
"""银星 - hair ornaments (D01-D04, S01): black star with ribbon (her left), crystal flowers with pearls (her right), silver spires.
Head-local millimetres of the H01 sheet: x=(px-633)*.2929, z=(925-py)*.2929."""
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from yx_common import *
from yx_geo import *
from yx_orn import *

COL = "YX_Accessories"
import yx_shape
HW = lambda x, y, z: yx_shape.warp([x, y, z], True) * 1e-3 + np.array([0, 0, CHIN_Z])          # H01 coordinates -> finished head
WX = lambda x, y, z: tuple(yx_shape.warp([x, y, z], True)[[0, 2]])


def outline_plate(P, d, ridge=.55, bevel=.72):
    """Chunky bevelled plate from a closed outline P (n,2) in the XZ plane; front raised towards -Y."""
    n = len(P); c = P.mean(0) * 0; Q = P * bevel
    V = np.vstack([np.c_[Q[:, 0], np.full(n, -d), Q[:, 1]], np.c_[P[:, 0], np.full(n, -d * .30), P[:, 1]], np.c_[P[:, 0], np.full(n, d * .45), P[:, 1]], [(0, -d, 0)], [(0, d * .45, 0)]])
    F = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)]
    F += [(3 * n, (i + 1) % n, i) for i in range(n)] + [(3 * n + 1, 2 * n + i, 2 * n + (i + 1) % n) for i in range(n)]; return V, F


def open_arm(G, tr, L, nodes, rail, wmin, thorns, m=0):
    """Openwork arm of D01/S01 along -Z: two concave rails, a spine and thorn collars; it closes to a solid spike at the tip.
    nodes [(t, half width)], tr: function that places the arm, thorns [(t, half span, height)]."""
    s = 1e-3; T, W = pinch(nodes, wmin, 12, 2.6); r = rail * np.interp(T, [0, .45, .80, 1], [1, .95, .55, .05]); W = np.maximum(W - r * .6, 0)
    for sx in (-1, 1): V, F = tube(np.stack([sx * W, 0 * W, -T * L], 1) * s, r * s, 5); G.add(tr(V), F, m=m)
    V, F = tube(np.array([(0, .35, 0), (0, .35, -L * nodes[-2][0])]) * s, rail * .55 * s, 4); G.add(tr(V), F, m=m)
    q = nodes[-2][0]; V, F = spire([(0, nodes[-2][1] * .55 * s), (.35, nodes[-2][1] * .22 * s), (1, 0)], L * (1 - q) * s, .15 * s, .7); G.add(tr(V + np.array([0, 0, -L * q]) * s), F, m=m)
    for t, w, h in thorns: V, F = star(2 * w * s, h * s, 1.5 * rail * s, .15); G.add(tr(V + np.array([0, -.35 * rail, -L * t]) * s), F, m=m)


def black_star():
    """Gothic four point star of D01; unit = metres, centred on the gem.  1 px of D01 = .16 mm."""
    s = 1e-3; G = Bag(); up = lambda V: rot(V, "x", 180); dn = lambda V: V; rt = lambda V: rot(V, "y", 90); lf = lambda V: rot(V, "y", -90)
    open_arm(G, up, 47, [(0, 5.4), (.195, 7.4), (.50, 6.4), (.77, 2.3), (1, 0)], .95, 1.6, [(.195, 7.8, 5.5), (.50, 6.8, 5.0), (.77, 2.7, 3.0)])
    open_arm(G, dn, 39, [(0, 5.4), (.41, 7.2), (.62, 1.9), (1, 0)], .95, 1.6, [(.41, 7.7, 5.5)])
    for f in (rt, lf): open_arm(G, f, 35.5, [(0, 5.2), (.40, 5.4), (.62, 1.8), (1, 0)], .95, 1.6, [(.40, 5.6, 4.6)])
    for sx in (-1, 1):                                                                  # upright spikes on the side arms
        V, F = spire([(0, 0), (.30, .7 * s), (.42, 2.6 * s), (.58, 2.6 * s), (.70, .7 * s), (1, 0)], 20 * s, .35 * s, .55); G.add(V + np.array([sx * 14.2, -.4, 10.0]) * s, F)
    for a in (45, 135, 225, 315):                                                       # concave bows with thorns between the arms
        b = np.radians(a); ax = np.array([np.cos(b), np.sin(b)]); t = np.linspace(-1, 1, 15); tg = np.array([-ax[1], ax[0]]); P2 = np.outer(5.2 + 4.6 * t ** 2, ax) + np.outer(7.2 * t, tg); r = np.interp(np.abs(t), [0, .7, 1], [1.05, .85, .25]) * s
        V, F = tube(np.c_[P2[:, 0], np.full(15, -.3), P2[:, 1]] * s, r, 5); G.add(V, F)
        for k in (-1, 1): q = np.outer(np.linspace(0, 1, 5), ax * 3.6 + tg * k * 1.3) + ax * 7.4 + tg * k * 4.6; V, F = tube(np.c_[q[:, 0], np.full(5, -.3), q[:, 1]] * s, np.array([.8, .62, .42, .2, .04]) * s, 4); G.add(V, F)
    V, F = star(15.0 * s, 18.0 * s, 2.6 * s, .34); G.add(V + np.array([0, -.8, 0]) * s, F); V, F = star(11.4 * s, 14.0 * s, 3.4 * s, .46); G.add(V + np.array([0, -2.4, 0]) * s, F, m=1)      # bezel, gem
    for x, z, r in ((14.2, 0, 1.3), (-14.2, 0, 1.3), (0, 9.4, 1.0), (0, -9.6, 1.0), (7.4, 0, .8), (-7.4, 0, .8), (0, -15.8, .9)): V, F = ball(r * s, (x * s, -1.9 * s, z * s), 6, 5); G.add(V, F, m=1)
    V, F = outline_plate(np.array([(-19, -2.6), (19, -2.6), (20.5, 0), (19, 2.6), (-19, 2.6), (-20.5, 0)]) * s, 1.2 * s); G.add(V + np.array([0, 4.4, 0]) * s, F, m=2)                              # hair clip on the back (D03)
    return G


def petal(L, w, nu=9, nv=15, cup=.20, curl=.10, bend=0.0):
    """One translucent petal pointing to +Z, facing -Y: broad leaf, shoulders, needle tip (D02, H01, H06)."""
    if LOD > 1: nu, nv = 5, 9
    v = np.linspace(0, 1, nv); u = np.linspace(-1, 1, nu); W = PchipInterpolator([0, .08, .24, .42, .56, .70, .80, .88, 1], [.15, .34, .82, 1.0, .95, .66, .36, .17, 0])(v) * w * .5; G = np.empty((nv, nu, 3))
    for i in range(nv):
        y = -(cup * L * (v[i] * 1.1 - v[i] ** 2 * 1.35)) + .070 * L * (1 - np.abs(u) ** 1.2) * np.sin(v[i] * np.pi) - .012 * L * np.exp(-(u / .16) ** 2) * (1 - v[i]) + curl * L * v[i] ** 3
        G[i] = np.stack([u * W[i] + bend * L * v[i] ** 2, y, np.full(nu, v[i] * L)], 1)
    return G


# angle clockwise from the top, length mm, width / length, 1 = overlaps its neighbours, degrees it leans out of the hair (the fringe rises beside the flower)
BIG = [(8, 27, .52, 1, 12), (60, 36, .42, 1, 27), (97, 26, .40, 0, 30), (171, 26, .52, 1, 12), (216, 22, .50, 0, 4), (262, 27, .44, 1, 0), (306, 25, .50, 0, 4)]
SMALL = [(8, 16, .52, 1, 8), (74, 15, .50, 0, 16), (163, 19, .48, 1, 8), (228, 16, .50, 0, 0), (300, 16, .48, 1, 0)]


def flower(bag, c, petals, normal, up, seed=0, mats=(0, 1)):
    rng = np.random.default_rng(seed); R = max(p[1] for p in petals) * 1e-3
    for a, L, wd, front, lean in petals:
        L = L * 1e-3; G = petal(L, L * wd, cup=rng.uniform(.10, .20), curl=rng.uniform(.04, .12), bend=rng.uniform(-.05, .05)); nv, nu = G.shape[:2]; V = rot(rot(G.reshape(-1, 3), "x", lean) + np.array([0, -.0011 * front, .0012]), "y", a)
        th = .0007; N = grid_normals(V.reshape(nv, nu, 3), False).reshape(-1, 3); A = V + N * th / 2; B = V - N * th / 2; F0 = grid_faces(nv, nu); m = nv * nu
        F = [f[::-1] for f in F0] + [tuple(i + m for i in f) for f in F0]; e = [i * nu for i in range(nv)]; e2 = [i * nu + nu - 1 for i in range(nv)]
        F += [(e[i], e[i + 1], e[i + 1] + m, e[i] + m) for i in range(nv - 1)] + [(e2[i], e2[i] + m, e2[i + 1] + m, e2[i + 1]) for i in range(nv - 1)]
        U = np.array([((j / (nu - 1)), i / (nv - 1)) for i in range(nv) for j in range(nu)]); U = np.vstack([U, U]); bag.add(*place((np.vstack([A, B]), F), c, normal, up), U, m=mats[0])
    r = R * .046; bag.add(*place(ball(r * 1.12, (0, -R * .115, 0), 10, 7), c, normal, up), m=mats[1])                                     # small cluster of pearls
    for k in range(7): a = np.radians(51.4 * k + 20); q = r * (1.95 + .25 * (k % 2)); bag.add(*place(ball(r * (.92, .74)[k % 2], (np.cos(a) * q, -R * (.085, .10)[k % 2], np.sin(a) * q), 8, 6), c, normal, up), m=mats[1])


def silver_spire(bag, base, tilt, m=0, mp=1, mc=2, mirror=1):
    """Openwork spire of S01: outer rails, inner spine, star collars. Height ~ 100 mm."""
    s = 1e-3; T = np.array([0, .30, .395, .455, .56, .68, .74, .80, .90, 1.0]); Wd = np.array([.05, 1.5, 4.6, 1.7, 1.55, 1.9, 5.0, 2.0, 2.4, 1.2]); H = 103.0
    z = np.linspace(0, 1, 70); zz = H * (1 - z); tz, wz = pinch([(0, .05), (.29, 3.9), (.475, 4.2), (.60, 8.4), (.74, 1.7), (1, .10)], 1.5, 14, 2.4); parts = []
    for sx in (-1, 1): P = np.stack([sx * wz, 0 * wz, H * (1 - tz)], 1) * s; r = np.interp(tz, [0, .05, .3, .72, 1], [.12, .35, 1.0, 1.0, .12]) * s; parts.append(tube(P, r, 5))
    parts.append(tube(np.array([(0, .5, H * .72), (0, .5, H * .26)]) * s, .55 * s, 5))
    for t, w, h in ((.29, 8.6, 5.0), (.475, 9.0, 5.0), (.60, 17.6, 10.0)): V, F = star(w * s, h * s, 1.8 * s, .24); parts.append((V + np.array([0, -.4, H * (1 - t)]) * s, F))
    R = np.array(tilt, float)
    def tr(V): V = rot(V, "z", 38 * mirror); V = rot(V, "y", R[0]); V = rot(V, "x", R[1]); return V + base
    for V, F in parts: bag.add(tr(V), F, m=m)
    V, F = star(5.2 * s, 6.4 * s, 1.6 * s, .4); bag.add(tr(V + np.array([0, -1.9, H * .40]) * s), F, m=mc)
    # bead drops from the wide collar
    for sx, n in ((-1, 5), (1, 4)):
        a = tr(np.array([[sx * 7.6, -1, H * .40]]) * s)[0]; q = 0
        for i in range(n): r = (1.75 - .22 * (i % 3)) * s; q += r; bag.add(*ball(r, a - np.array([0, 0, q]), 8, 6), m=mp); q += r + .5 * s
        if sx * mirror > 0: V, F = drop(.0105, .0026); bag.add(V + a - np.array([0, 0, q]), F, m=mc)


def ribbon_tail(P, W, N, nu=5):
    P = np.asarray(P, float); T, N, B = frame_path(P, N); u = np.linspace(-1, 1, nu); return P[:, None] + B[:, None] * (u[None, :, None] * W[:, None, None] * .5) + N[:, None] * (.0012 * np.cos(u * np.pi))[None, :, None]


def hair_tree():
    V, F, k = [], [], 0
    for o in bpy.data.objects:
        if o.name.startswith(("YX_Hair_L01", "YX_Hair_L02", "YX_Hair_L03", "YX_Hair_L04_BackMantle", "YX_Hair_L05_Sweep", "YX_Hair_L08")):
            c = get_co(o.data); V.append(c); F += [tuple(i + k for i in p.vertices) for p in o.data.polygons]; k += len(c)
    return BVHTree.FromPolygons([tuple(v) for v in np.vstack(V)], F) if V else None


def on_hair(T, x, z, az, off, half=.012):
    """Point on the hair seen frontally from azimuth az with front-view coordinates (x, z) in mm; off = clearance."""
    a = np.radians(az); d = np.array([np.sin(a), -np.cos(a), 0]); t = np.array([np.cos(a), np.sin(a), 0]); r = .09; c = np.array([0, .012, CHIN_Z + z * 1e-3])
    for _ in range(14):
        u = (x * 1e-3 - r * d[0]) / t[0]; best = 0
        for du in (-half, 0, half):
            for dz in (-half, 0, half):
                h = T.ray_cast(Vector(c + t * (u + du) + d * .5 + np.array([0, 0, dz])), Vector(-d)); best = max(best, .5 - h[3]) if h[0] is not None else best
        r = .5 * r + .5 * (best + off)
    return c + t * ((x * 1e-3 - r * d[0]) / t[0]) + d * r


def on_front(T, x, z, off, half=.007):
    """Point in front of the hair at the H01 position (x, z) mm."""
    y = [h[0].y for h in (T.ray_cast(Vector((x * 1e-3 + dx, -1, CHIN_Z + z * 1e-3 + dz)), Vector((0, 1, 0))) for dx in (-half, 0, half) for dz in (-2 * half, -half, 0, half, 2 * half)) if h[0] is not None]
    return np.array([x * 1e-3, min(y) - off, CHIN_Z + z * 1e-3])


def drape(T, P, off, axis=(0, .012), soft=1):
    """Lift a polyline outside the hair, radially from the head axis. soft: how far (points) the lift spreads, so that
    ribbons and strings keep hanging in one calm curve instead of tracing every lock."""
    P = np.array(P, float); n = len(P); e = np.zeros(n); v = P[:, :2] - np.array(axis); L = np.linalg.norm(v, axis=1); v = v / L[:, None]
    for i in range(n):
        d = Vector((v[i, 0], v[i, 1], 0)); h = T.ray_cast(Vector((axis[0], axis[1], P[i, 2])) + d * .6, -d)
        if h[0] is not None: e[i] = max(0, .6 - h[3] + off - L[i])
    if soft: e = np.array([e[max(i - soft, 0):i + soft + 1].max() for i in range(n)]); w = np.hanning(2 * soft + 3)[1:-1]; w /= w.sum(); e = np.convolve(np.pad(e, soft, "edge"), w, "valid")
    P[:, :2] += v * e[:, None]; return P


def seat(T, x, z, nrm, foot, off, pct=82):
    """Position for a flat ornament whose centre appears at (x, z) mm in the front view: the plane is moved along y until
    pct percent of its footprint (list of (u, v) mm) is clear of the hair."""
    nrm = unit(np.asarray(nrm, float)); t = unit(np.cross(-nrm, (0, 0, 1.0))); up = np.cross(t, -nrm) * -1; up = up if up[2] > 0 else -up; c = np.array([x * 1e-3, 0, CHIN_Z + z * 1e-3]); H = []
    for u, v in foot:
        p = c + t * u * 1e-3 + up * v * 1e-3; h = T.ray_cast(Vector(p + nrm * .5), Vector(-nrm)); 
        if h[0] is not None: H.append(.5 - h[3])
    d = (np.percentile(H, pct) + off) / -nrm[1]; return c + np.array([0, -d, 0])


def build(M, hair_offset=0.0):
    O = []; s = 1e-3; T = hair_tree()
    # ------------------------------------------------ her left: black star and ribbon.  H01 (911,480): x=81 z=130
    nrm = unit(np.array([.70, -.71, .06])); c = seat(T, *WX(86, -45, 131), nrm, [(u, 0) for u in range(-32, 33, 4)] + [(0, v) for v in range(-34, 45, 4)], .0030, 97); up = np.array([-.02, 0, 1.0]); S_ = black_star(); V = np.vstack(S_.V); V2, _ = place((V, []), c, nrm, up); B = Bag(); B.V = [V2]; B.F = S_.F; B.U = [np.vstack(S_.U)]; B.M = S_.M; B.n = S_.n
    tx = unit(np.cross(-nrm, up)); fr = lambda x, z, y=0: c + tx * x * s + np.array([0, 0, 1.0]) * z * s + nrm * y * s
    # pearl swag from the left arm, long string with a crystal
    a, b = fr(-14, -5, 3), fr(5, -37, 3); P = np.array([a, fr(-15, -20, 4), fr(-9, -34, 5), b]); pearls(B, spline(P, 40), .00128, .0010, m=3, sizes=(1, .72, 1.15, .8), wire=4)
    L = drape(T, spline(np.array([b, b + np.array([.001, 0, -.030]), b + np.array([.0015, .001, -.066])]), 14), .0040); pearls(B, spline(L, 40), .00138, .0014, m=3, sizes=(1.1, .7, .95, .7, 1.2), wire=4); V, F = drop(.0165, .0036); B.add(V + L[-1], F, m=1)
    a2, b2 = fr(14, -4, 2), fr(28, -12, -4); pearls(B, catenary(a2, b2, .006), .00108, .0010, m=3, sizes=(1, .75), wire=4); V, F = drop(.0095, .0024); B.add(V + b2 + np.array([0, 0, -.002]), F, m=1)
    O.append(B.make("YX_Acc_BlackStar", COL, [M["steel"], M["crystal"], M["silver"], M["pearl"], M["gold"]], smooth=False))
    # ribbon: folded loop and two forked tails falling behind the ear, drifting back (H03)
    t = np.linspace(0, 1, 30); r0 = fr(9, -5, -2.5); G = []
    for pts, w, fork, lift in (([(0, 0, 0), (3, 5, -22), (6, 11, -48), (8, 17, -76), (10, 22, -102), (10, 26, -124)], (.0045, .0130, .0165), .018, .0075), ([(2, 2, -2), (13, 14, -36), (24, 32, -80), (38, 54, -122), (60, 78, -162), (82, 98, -212)], (.0045, .0125, .0145), .024, .0110)):
        Pp = drape(T, CubicSpline(np.linspace(0, 1, 6), np.array(pts) * s)(t) + r0, lift, soft=9); W = np.interp(t, [0, .35, 1], w); N = unit(np.c_[Pp[:, 0], Pp[:, 1] - .012, np.full(30, .012)] + np.array([0, -.115, 0])); tw = np.radians(18 * np.sin(t * 5.5)); N = np.stack([N[:, 0] * np.cos(tw) - N[:, 1] * np.sin(tw), N[:, 0] * np.sin(tw) + N[:, 1] * np.cos(tw), N[:, 2]], 1)
        g = ribbon_tail(Pp, W, N, 7); d = unit(np.gradient(Pp, axis=0))[-1]; cut = np.abs(np.linspace(-1, 1, 7)); k = np.clip((t - .82) / .18, 0, 1)[:, None]; g = g + (d * fork)[None, None] * (k * cut[None])[..., None]; G.append(g)
    for i, g in enumerate(G): O.append(shell(f"YX_Acc_RibbonTail{i}", g, COL, (M["ribbon"],) * 3, thick=.0011, out=1))
    lp = np.array([(0, 0, 0), (7, 4, -7), (17, 12, -20), (22, 17, -31), (18, 17, -33), (9, 9, -19), (1, 2, -4)]) * s; q = CubicSpline(np.linspace(0, 1, 7), lp)(np.linspace(0, 1, 26)) + r0; q2 = drape(T, q, .0075); dl = (q2 - q); q = q + dl.mean(0) * np.array([1, 1, 0]) + np.array([0, -.004, 0]); wl = np.interp(np.linspace(0, 1, 26), [0, .3, .52, .75, 1], [.004, .013, .0165, .0120, .004])
    side = unit(np.array([.35, .60, .72])); G3 = q[:, None] + side * (np.linspace(-1, 1, 7)[None, :, None] * wl[:, None, None] * .5); O.append(shell("YX_Acc_RibbonLoop", G3, COL, (M["ribbon"],) * 3, thick=.0011, out=1))
    for o in O[1:]: yx_outline(o, M["ol_dark"], .0004)
    yx_outline(O[0], M["ol_dark"], .0003)
    # ------------------------------------------------ her right: two crystal flowers.  H01 (375,413): x=-75.5 z=150;  (318,483): x=-92 z=129.5
    Fb = Bag(); n1 = unit(np.array([-.43, -.89, .16])); n2 = unit(np.array([-.66, -.75, .04])); disc = lambda R: [(k * np.cos(a), k * np.sin(a)) for k in (R * .45, R * .9) for a in np.arange(0, 6.28, .52)] + [(0, 0)] * 4; c1 = seat(T, *WX(-70, -45, 150), n1, disc(25), .0072, 94); c2 = seat(T, *(np.array(WX(-90.5, -40, 129)) + [-3, 0]), n2, disc(15), .0062, 92)
    flower(Fb, c1, BIG, n1, (.02, 0, 1), 3); flower(Fb, c2, SMALL, n2, (0, 0, 1), 8)
    for (cc, nn, w) in ((c1, n1, .022), (c2, n2, .013)): V, F = outline_plate(np.array([(-1, -.12), (1, -.12), (1, .12), (-1, .12)]) * w * .5, .0009); Fb.add(*place((V, F), cc - nn * .003, nn), m=3)
    # pearl strings (D02): swag towards the back, two long drops, a short upright string
    a = c2 + np.array([-.002, .004, -.012]); bk = drape(T, [HW(-124, 2, 118)] * 3, .004, soft=0)[0]; pearls(Fb, drape(T, catenary(a, bk, .006), .0035), .00126, .0010, m=1, sizes=(1, .7, 1.2, .8), wire=2); pearls(Fb, drape(T, catenary(bk, a + np.array([.003, -.002, -.006]), .026, out=(-.004, 0, 0)), .0035), .00132, .0010, m=1, sizes=(1, .75, 1.25, .8), wire=2)
    lo = drape(T, catenary(bk, a + np.array([.003, -.002, -.006]), .026, out=(-.004, 0, 0)), .0035); p = lo[np.argmin(lo[:, 2])]; V, F = drop(.0145, .0034); Fb.add(V + p + np.array([0, 0, -.004]), F, m=4); Fb.add(*ball(.0016, p + np.array([0, 0, -.0025]), 8, 6), m=1)
    for dx, dy, ln, dr in ((.0035, -.004, .072, .0165), (.0100, -.007, .044, .0120)):
        q0 = c2 + np.array([dx, dy, -.013]); L = drape(T, spline(np.array([q0, q0 + np.array([.0005, 0, -ln * .5]), q0 + np.array([.001, 0, -ln])]), 14), .0035); pearls(Fb, spline(L, 30), .00130, .0015, m=1, sizes=(1.1, .7, .95, .65, 1.2, .8), wire=2); V, F = drop(dr, dr * .23); Fb.add(V + L[-1], F, m=4)
    q0 = c1 + np.array([-.0165, .012, -.006]); pearls(Fb, np.array([q0, q0 + np.array([-.0004, 0, .030])]), .00116, .0012, m=1, sizes=(1, .7, .9), wire=2)
    o = Fb.make("YX_Acc_CrystalFlower", COL, [M["petal"], M["pearl"], M["gold"], M["silver"], M["crystal"]]); yx_outline(o, M["ol_hair"], .00028); O.append(o)
    # ------------------------------------------------ silver spires, H01 (285,50..340) and (971,55..365): x=-101 / +99, base z=170, tip z=257
    Sp = Bag(); silver_spire(Sp, HW(-106.0, 16.0, 154.0), (1.0, 4.0), mirror=-1); silver_spire(Sp, HW(106.0, 16.0, 154.0), (-1.0, 4.0), mirror=1)
    # rear swags that tie the spires to the star and the flowers (H02 / H03), draped on the hair
    fine = lambda P: spline(np.asarray(P), 40); dr_ = lambda P: drape(T, fine(P), .0034, soft=6); star_r = fr(26, -2, 0); foot = [drape(T, [HW(sx * 108, 14, 166)] * 3, .0030, soft=0)[0] for sx in (1, -1)]                 # visible foot of the spires
    pearls(Sp, dr_(catenary(foot[0], star_r, .014)), .00116, .0010, m=1, sizes=(1, .75), wire=3); pearls(Sp, dr_(np.linspace(foot[0], foot[0] + np.array([.004, .004, -.078]), 24)), .00116, .0016, m=1, sizes=(1, .7, .85), wire=3)
    pearls(Sp, dr_(catenary(foot[1], c1 + np.array([-.012, .012, -.004]), .012)), .00116, .0010, m=1, sizes=(1, .75), wire=3); pearls(Sp, dr_(catenary(foot[1], bk, .005)), .00116, .0012, m=1, sizes=(1, .7), wire=3)
    o = Sp.make("YX_Acc_SilverSpires", COL, [M["silver"], M["pearl"], M["crystal"], M["gold"]], smooth=False); yx_outline(o, M["ol_gold"], .00042); O.append(o)
    return O


def yx_outline(o, m, th):
    import yx_mat; yx_mat.add_outline(o, m, th)
