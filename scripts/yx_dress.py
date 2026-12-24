# -*- coding: utf-8 -*-
"""银星 - dress, belts, folded collar, bell sleeves, train.  All measures in metres.
Pixel references: A01 front  X=(px-306.5)*1.799e-3  Z=(990-py)*1.799e-3,  A03 side  Y=(px-1242)*1.799e-3."""
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator, interp1d
from scipy.spatial import ConvexHull
from yx_common import *
from yx_geo import *
import yx_body as BD

COL = "YX_Dress"
SURF = {}                      # name -> grid of the outer surface, used by trims, chains and hair
LSURF = {}


def sdf(p): return BD.torso_sdf(np.asarray(p, float) * 1000) * 1e-3


def to_gap(P, gap, it=8):
    """Slide points along the body distance field until they float `gap` above the skin."""
    P = np.array(P, float); g0 = np.broadcast_to(np.asarray(gap, float), (len(P),)); e = 5e-4
    for _ in range(it):
        d = sdf(P); g = np.stack([sdf(P + np.eye(3)[i] * e) - sdf(P - np.eye(3)[i] * e) for i in range(3)], 1) / (2 * e)
        P = P - np.clip(d - g0, -.03, .03)[:, None] * unit(g)
    return P


def facing(o, mat):
    """White facing along the hem of the train: every view of S06 shows the outer curl white inside, only the lining next to the legs and the back slit is dark."""
    me = o.data; me.materials.append(mat); m = len(me.materials) - 1; uv = me.uv_layers[0].data
    for p in me.polygons:
        if p.material_index != 1: continue
        s, v = np.mean([uv[i].uv[:] for i in p.loop_indices], 0)
        if v < .145 and .29 < s < .80: p.material_index = m


def both(name, G, mats, **k):
    """Build the left piece and its mirror."""
    o = shell(name + "_L", G, COL, mats, **k)
    G2 = G * np.array([-1, 1, 1]); k2 = dict(k); k2["out"] = -k.get("out", 1)
    return o, shell(name + "_R", G2, COL, mats, **k2)


# ------------------------------------------------------------------ bodice
WAIST = (0.0, -0.040)


def bodice_grid(B, nu=112, nv=30):
    phi = np.arange(nu) / nu * 360; a = np.radians(phi)
    pa = np.where(phi > 180, 360 - phi, phi)
    ztop = np.interp(pa, [0, 12, 28, 45, 62, 80, 100, 130, 180], [1.337, 1.340, 1.346, 1.340, 1.328, 1.312, 1.306, 1.304, 1.300])
    G = np.empty((nv, nu, 3)); t = np.linspace(0, 1, nv)
    for i, q in enumerate(t):
        z = 1.150 + (ztop - 1.150) * q
        r = B.radius(phi, z, WAIST)
        x, y = np.sin(a) * r, -np.cos(a) * r                       # fabric bridges the hollow between the breasts
        pts = np.stack([x, y], 1); hull = pts[ConvexHull(pts).vertices]; ha = np.degrees(np.arctan2(hull[:, 0], -hull[:, 1])) % 360
        o = np.argsort(ha); ha, hull = ha[o], hull[o]; rr = np.empty(nu)
        for k in range(nu):
            j = np.searchsorted(ha, phi[k]) % len(ha); p, s = hull[j - 1], hull[j]; d = np.array([np.sin(a[k]), -np.cos(a[k])]); e = s - p
            den = d[0] * e[1] - d[1] * e[0]; rr[k] = (p[0] * e[1] - p[1] * e[0]) / den if abs(den) > 1e-9 else r[k]
        k_ = np.clip((z - 1.20) / .05, 0, 1) * .80 + .12
        r = r + (np.maximum(rr, r) - r) * k_ + .0022
        G[i] = np.stack([np.sin(a) * r + WAIST[0], -np.cos(a) * r + WAIST[1], z], 1)
    from scipy.ndimage import gaussian_filter
    for c in range(3): G[..., c] = gaussian_filter(G[..., c], (1.0, 1.3), mode=("nearest", "wrap"))
    return G


def ring_r(G, z, phi):
    """radius of a closed (nv, nu) grid around WAIST at height z."""
    nu = G.shape[1]; p0 = np.arange(nu + 1) / nu * 360; r = np.hypot(G[..., 0] - WAIST[0], G[..., 1] - WAIST[1])
    R = np.array([np.interp(z, G[:, j, 2], r[:, j]) for j in range(nu)]); return np.interp(np.mod(phi, 360), p0, np.r_[R, R[0]])


def belt_grid(G, z0, h, off, nu=112):
    phi = np.arange(nu) / nu * 360; a = np.radians(phi); rows = []
    for dz, dr in ((-h / 2, 0), (-h / 2 + .002, .0011), (h / 2 - .002, .0011), (h / 2, 0)):
        z = z0 + dz + .0050 * np.cos(a); r = ring_r(G, np.clip(z0, 1.152, 1.30), phi) + off + dr
        rows.append(np.stack([np.sin(a) * r, -np.cos(a) * r + WAIST[1], z], 1))
    return np.array(rows)


# ------------------------------------------------------------------ pleated skirt
NP = 20


def skirt_grid(G, per=11, nv=26):
    nu = NP * per; s = np.arange(nu) / nu; t = np.linspace(0, 1, nv); out = np.empty((nv, nu, 3))
    r0 = lambda p: ring_r(G, 1.170, p) + .0004
    th = 2 * np.pi * s * NP
    for i, q in enumerate(t):
        w = q ** .85
        lap = np.interp(q, [0, .15, .55, 1], [1.02, .85, .95, 1.28])                      # folds overlap towards the hem
        phi = 360 * (s - lap * np.sin(th) / (2 * np.pi * NP)) + 9.0
        a = np.radians(phi); pa = np.abs((phi + 180) % 360 - 180)
        R1 = 1 / np.sqrt((np.sin(a) / .170) ** 2 + (np.cos(a) / np.where(np.cos(a) > 0, .166, .120)) ** 2)
        amp = np.interp(q, [0, .06, .12, .5, 1], [.0004, .0010, .0040, .0085, .0135])
        flare = np.interp(q, [0, .10, .30, .60, 1], [0, .13, .355, .665, 1])              # slight hip curve
        r = r0(phi) * (1 - flare) + R1 * flare - amp * np.cos(th) * (1 + .18 * np.sin(5 * a + 1))
        zh = .888 - .008 * np.cos(a) + .0035 * np.sin(3 * a + .6) + .004 * np.cos(th)
        z = 1.172 + .0050 * np.cos(a) * (1 - q) + (zh - 1.172) * q
        cy = WAIST[1] + (.022) * flare
        out[i] = np.stack([np.sin(a) * r, -np.cos(a) * r + cy, z], 1)
    return out


# ------------------------------------------------------------------ folded off-shoulder collar
def collar_grid(nu=110, nv=22):
    """Half of the folded collar, centre front -> centre back (S05, A01 ruler): heart shaped top edge, the two lapels are
    pinched to a few millimetres under the brooch, their straight hem runs down to a pointed corner on the upper arm."""
    T = np.array([(0, -.094, 1.3385), (.024, -.104, 1.3520), (.054, -.097, 1.3665), (.086, -.070, 1.3590), (.120, -.038, 1.3440), (.1500, .004, 1.3315),
                  (.129, .045, 1.3285), (.086, .064, 1.3245), (.043, .068, 1.3180), (0, .068, 1.3130)])
    Bt = np.array([(0, -.100, 1.3325), (.026, -.112, 1.3195), (.056, -.116, 1.3005), (.096, -.094, 1.2755), (.137, -.056, 1.2480), (.1775, .000, 1.2165),
                   (.150, .050, 1.2330), (.104, .076, 1.2460), (.052, .082, 1.2610), (0, .080, 1.2740)])
    k = len(T); s = np.linspace(0, k - 1, nu); mir = np.array([-1, 1, 1])
    def sm(P, kink=None):
        E = np.vstack([P[1:4][::-1] * mir, P, P[-4:-1][::-1] * mir]); x = np.arange(-3, k + 3)
        if kink is None: return CubicSpline(x, E)(s)
        i = kink + 3; f, g = CubicSpline(x[:i + 1], E[:i + 1], bc_type="natural"), CubicSpline(x[i:], E[i:], bc_type="natural"); return np.where((s <= kink)[:, None], f(s), g(s))
    Ti = to_gap(sm(T) + np.array([0, 0, -.016]), .0028); T0 = to_gap(sm(T) + np.array([0, 0, .0005]), .0050); T1 = to_gap(sm(T) + np.array([0, 0, -.0030]), .0105)
    gb = np.interp(s, np.arange(k), [.0090, .0100, .0118, .0175, .0215, .0205, .0205, .0190, .0150, .0120]); B1 = to_gap(sm(Bt, 5), gb); mids = []
    for q, ex in ((.30, .0010), (.62, .0022)):
        M = T1 * (1 - q) + B1 * q; g = np.maximum(sdf(M), .0088) + ex; mids.append(to_gap(M, g))
    R = np.stack([Ti, T0, T1, mids[0], mids[1], B1]); rows = np.array([0, .13, .20, .45, .73, 1.0])
    f = PchipInterpolator(rows, R, axis=0); t = np.r_[np.linspace(0, .2, 7)[:-1], np.linspace(.2, 1, nv - 6)]; G = f(t)
    # folds radiate from the brooch and die out over the arm
    u = s / (k - 1); n = grid_normals(G, False); w = np.clip((t - .22) / .4, 0, 1)[:, None] * (np.exp(-((u - .22) / .15) ** 2) + .55 * np.exp(-((u - .62) / .16) ** 2))[None, :]
    ph = 9.5 * t[:, None] + 5.0 * u[None, :]; G = G - n * (.0016 * w * np.sin(ph * 1.7))[..., None]
    return G, t


def collar_band(G, t, n=110):
    """Dark ribbon on the collar: a white rim stays visible above it, it thins out towards the brooch. -> P, N, width"""
    k = np.array([0, .8, 1.4, 2, 3, 4, 5, 6, 7, 8, 9.]); d = np.array([.0040, .0085, .0160, .0235, .0170, .0125, .0150, .0135, .0130, .0130, .0130]); w = np.array([.0004, .0010, .0018, .0030, .0062, .0096, .0120, .0116, .0112, .0112, .0112])
    u = np.linspace(.055, 1, n); s = u * 9; nv = len(G); L = np.zeros(G.shape[:2]); i0 = int(np.argmin(np.abs(t - .13))); L[1:] = np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2), 0); L = L - L[i0]
    vs = np.array([np.interp(np.interp(a * 9, k, d), L[i0:, int(round(a * (G.shape[1] - 1)))], np.linspace(0, 1, nv)[i0:]) for a in u]); return u, vs, np.interp(s, k, w)


# ------------------------------------------------------------------ bell sleeve (her left)
BETA = np.radians([335, 5, 35, 65, 95, 118, 138, 158, 180, 202, 226, 252, 280, 308])
HEM = np.array([(.250, -.024, .944), (.213, -.041, .934), (.181, -.046, .896), (.172, -.016, .868), (.190, .012, .820), (.211, .036, .782), (.226, .068, .735),
                (.243, .099, .678), (.262, .106, .742), (.250, .085, .797), (.271, .107, .850), (.288, .124, .899), (.294, .072, .925), (.283, .018, .938)])


def ring(c, r, z, tilt=0.20):
    x = c[0] - r[0] * np.sin(BETA); y = c[1] - r[1] * np.cos(BETA); return np.stack([x, y, z - (x - c[0]) * tilt], 1)


def sleeve_grid(nu=112, nv=46):
    R = [ring((.1150, -.002), (.0330, .0375), 1.300), ring((.1300, .000), (.0345, .0415), 1.215), ring((.1555, .006), (.0410, .0515), 1.130), ring((.1860, .017), (.0510, .0690), 1.045)]
    A = R[-1]; c = np.array([.222, .040, .9])
    def mid(q, bulge):
        P = A * (1 - q) + HEM * q; d = P - np.array([.205 + .03 * q, .028 + .02 * q, 0]); d[:, 2] = 0; return P + unit(d) * bulge
    R += [mid(.36, .0085), mid(.70, .0080), HEM]
    G, t = loft(R, nu, nv, closed=True, rows=[0, .085, .172, .262, .40, .66, 1.0])
    # soft vertical folds that grow towards the hem
    s = np.arange(nu) / nu * 2 * np.pi; n = grid_normals(G, True); w = np.clip((t - .10) / .9, 0, 1)[:, None]
    f = .0042 * np.sin(7 * s + .7) + .0030 * np.sin(12 * s + 2.1); G = G + n * (w ** .8 * f[None, :])[..., None] * (1 - .55 * np.clip((t - .85) / .15, 0, 1))[:, None, None]
    return G


TIER_A = np.array([(0, 1.177, 1.00), (40, 1.191, .98), (82, 1.186, 1.00), (125, 1.172, 1.04), (168, 1.136, 1.70), (208, 1.170, 1.10), (252, 1.176, 1.00), (300, 1.152, 1.55), (334, 1.171, 1.05)])      # angle, hem height, radius
TIER_B = np.array([(0, 1.1215, 1.00), (30, 1.119, .99), (66, 1.095, 1.40), (102, 1.113, 1.00), (156, 1.076, 1.70), (204, 1.108, 1.10), (246, 1.112, 1.00), (294, 1.096, 1.45), (330, 1.119, 1.02)])


def clear_of(G, solids=(), gap=.0070, tree=None, axis=(0, 0), back_only=False, closed=True):
    """Push a cloth grid radially (from a vertical axis) out of what it hangs beside: other grids (S, closed) or a BVH tree.
    The correction is spread over the cloth.  gap: metres, scalar or function of the height; back_only: leave the front part where it is."""
    from scipy.ndimage import gaussian_filter, maximum_filter
    if tree is None:
        V, F, k = [], [], 0
        for S, c in solids:
            nv, nu = S.shape[:2]; V += [tuple(p) for p in S.reshape(-1, 3)]; F += [(i * nu + j + k, i * nu + (j + 1) % nu + k, (i + 1) * nu + (j + 1) % nu + k, (i + 1) * nu + j + k) for i in range(nv - 1) for j in range(nu if c else nu - 1)]; k += nv * nu
        tree = BVHTree.FromPolygons(V, F)
    P = G.reshape(-1, 3); d = P[:, :2] - np.array(axis); r = np.linalg.norm(d, axis=1); d /= r[:, None]; e = np.zeros(len(P)); g = gap(P[:, 2]) if callable(gap) else np.full(len(P), gap)
    for i, p in enumerate(P):
        h = tree.ray_cast(Vector((axis[0] + d[i, 0] * .6, axis[1] + d[i, 1] * .6, p[2])), Vector((-d[i, 0], -d[i, 1], 0)), .6)
        if h[0] is not None: e[i] = max(0, .6 - h[3] + g[i] - r[i])
    if back_only: e = e * smoothstep(np.radians(98), np.radians(122), np.arctan2(np.abs(d[:, 0]), -d[:, 1]))
    m = ("nearest", "wrap" if closed else "nearest"); e = e.reshape(G.shape[:2]); e = np.maximum(gaussian_filter(maximum_filter(e, (3, 5), mode=m), (1.2, 2.2), mode=m), e * .98); return G + np.concatenate([d, np.zeros((len(d), 1))], 1).reshape(G.shape) * e[..., None]


def tier_grid(hem, flare, base=None, nu=126, nv=20, z0=1.300, gap=.0012):
    """Short overlay on the upper arm with a pointed handkerchief hem (S04, A01): the corners hang low and stand off.
    Every tier is measured outwards from the sleeve, base = (hem, flare, gap) of the tier below."""
    from scipy.ndimage import gaussian_filter1d
    s = np.arange(nu) / nu * 2 * np.pi; dg = np.degrees(s); Z = np.array([1.045, 1.130, 1.215, 1.300]); ax = lambda v: PchipInterpolator(Z, v)
    cx, cy, rx, ry = ax([.1860, .1555, .1300, .1150]), ax([.017, .006, .000, -.002]), ax([.0510, .0410, .0345, .0330]), ax([.0690, .0515, .0415, .0375])
    def prof(h, k): H = np.vstack([h, h[:1] + np.array([360, 0, 0])]); return gaussian_filter1d(np.interp(dg, H[:, 0], H[:, k]), (.9, 1.6)[k - 1], mode="wrap")
    zz, rr = prof(hem, 1), prof(hem, 2); t = np.linspace(0, 1, nv); G = np.empty((nv, nu, 3))
    for i, q in enumerate(t):
        z = z0 + (zz - z0) * q; e = gap + flare * q ** 2.3 * rr + .0016 * q ** 1.5 * np.sin(9 * s + .4)
        if base is not None: h, f, g = base; qb = np.clip((z0 - z) / (z0 - prof(h, 1)), 0, 1); e = e + g + f * qb ** 2.3 * prof(h, 2)
        G[i] = np.stack([cx(z) - (rx(z) + e) * np.sin(s), cy(z) - (ry(z) + e) * np.cos(s), z], 1)
    return G


# ------------------------------------------------------------------ train, side panel (her left)
_Z = np.array([1.172, 1.05, .90, .60, .34, .08])
_ANC = np.array([
    [(.066, -.034), (.070, -.014), (.063, .006), (.050, .020), (.033, .028)],
    [(.112, -.030), (.122, .004), (.118, .040), (.095, .072), (.060, .088)],
    [(.136, -.022), (.156, .020), (.156, .068), (.128, .112), (.085, .134)],
    [(.166, .000), (.222, .055), (.258, .118), (.225, .195), (.146, .228)],
    [(.186, .026), (.275, .095), (.325, .178), (.285, .266), (.196, .306)],
    [(.199, .045), (.310, .150), (.405, .255), (.355, .365), (.240, .392)]])
_AS = np.array([0, .30, .60, .82, 1.0])
_HEMP = np.array([(.199, .045, .012), (.255, .105, .046), (.318, .176, .078), (.356, .224, .096), (.330, .250, .090), (.294, .238, .074), (.304, .258, .036), (.368, .288, .044),
                  (.428, .302, .088), (.406, .362, .100), (.332, .402, .078), (.240, .394, .045)])


def base_curve(z, s):
    net = PchipInterpolator(-_Z, _ANC, axis=0)(-np.atleast_1d(z))                       # (n, 5, 2)
    return np.stack([CubicSpline(_AS, net[i])(s[i] if np.ndim(s) else s) for i in range(len(net))])


def side_panel_grid(nu=118, nv=46, inset=0.0):
    k = len(_HEMP); s = np.linspace(0, 1, nu); js = s * (k - 1)
    H = CubicSpline(np.arange(k), _HEMP)(js); b = CubicSpline(_AS, _ANC[-1])(s); fold = H[:, :2] - b
    t = np.linspace(0, 1, nv) ** .92; G = np.empty((nv, nu, 3))
    net = PchipInterpolator(-_Z, _ANC, axis=0)
    for i, q in enumerate(t):
        z = 1.172 + (H[:, 2] - 1.172) * q; N = net(-np.maximum(z, .08)); xy = np.stack([CubicSpline(_AS, N[j])(s[j]) for j in range(nu)])
        f = np.clip((q - .28) / .72, 0, 1) ** 1.6
        d = np.gradient(xy, axis=0); nn = unit(np.stack([d[:, 1], -d[:, 0]], 1))
        ripple = (.0075 * np.sin(s * 31 + .5) + .0045 * np.sin(s * 53 + 2)) * np.clip((q - .05) / .6, 0, 1) * np.interp(s, [0, .06, .94, 1], [0, 1, 1, .2])
        G[i] = np.c_[xy + fold * f + nn * ripple[:, None], z]
    return G


def overlay_grid(nu=46, nv=36):
    """Pointed white panel that hangs over the side of the train below the sleeve (A01 X .19-.28 Z .57-.64, A03 Y .00-.13).
    a = 0 free front edge, a = 1 rear edge that swings out to the low corner."""
    a = np.linspace(0, 1, nu); st = .150 + .300 * a; sb = .115 + .495 * a; zb = .640 - .072 * a ** 1.15; pw = 1.1 + 3.4 * a ** 2; t = np.linspace(0, 1, nv); G = np.empty((nv, nu, 3))
    for i, q in enumerate(t):
        z = 1.030 + (zb - 1.030) * q; s = st + (sb - st) * q ** pw; e = .01; P = np.array([base_curve(zz, ss)[0] for zz, ss in zip(z, s)]); d = np.array([base_curve(zz, ss + e)[0] - base_curve(zz, ss - e)[0] for zz, ss in zip(z, s)]); n = unit(np.stack([d[:, 1], -d[:, 0]], 1))
        off = .0035 + .0050 * smoothstep(.05, .45, q) + .0200 * smoothstep(.800, .700, z) + .007 * a ** 3 * q ** 3 + (.0045 * np.sin(a * 15 + .6) + .0025 * np.sin(a * 27)) * smoothstep(.15, .9, q); G[i] = np.c_[P + n * off[:, None], z]
    return G


def back_panel_grid(nu=80, nv=36):
    s = np.linspace(-1, 1, nu); t = np.linspace(0, 1, nv); G = np.empty((nv, nu, 3))
    zh = .360 - .066 * np.abs(s) ** 2.2 + .003 * np.cos(s * 9)
    Zs = np.array([1.172, 1.05, .90, .60, .34, .15]); hw = np.array([.047, .076, .098, .142, .170, .186]); yc = np.array([.026, .092, .136, .202, .242, .262]); ye = np.array([.018, .080, .120, .172, .206, .222])
    for i, q in enumerate(t):
        z = 1.172 + (zh - 1.172) * q; w = np.interp(z, Zs[::-1], hw[::-1]); y0 = PchipInterpolator(Zs[::-1], yc[::-1])(z); y1 = PchipInterpolator(Zs[::-1], ye[::-1])(z)
        amp = .0115 * np.clip((q - .05) / .8, 0, 1)
        G[i] = np.stack([s * w, y1 + (y0 - y1) * np.sqrt(np.clip(1 - s ** 2 * .96, 0, 1)) + amp * np.cos(s * np.pi * 4.5 + .4) * (1 - .4 * np.abs(s)), z], 1)
    return G


def lining_grid(nu=48, nv=34):
    """Dark inner panel behind the slit between side and back panel."""
    s = np.linspace(0, 1, nu); t = np.linspace(0, 1, nv); G = np.empty((nv, nu, 3))
    Zs = np.array([1.17, 1.05, .90, .60, .34, .08]); P0 = np.array([(.060, -.026), (.108, -.018), (.128, .006), (.157, .020), (.178, .050), (.190, .068)])
    P1 = np.array([(.052, .008), (.102, .040), (.126, .062), (.172, .112), (.208, .164), (.226, .196)]); P2 = np.array([(.030, .018), (.056, .074), (.078, .108), (.112, .164), (.128, .200), (.136, .218)])
    zh = np.interp(s, [0, .30, .32, .62, .64, 1], [.092, .118, .130, .165, .178, .212])
    I = lambda P, z: np.stack([PchipInterpolator(Zs[::-1], P[::-1, c])(z) for c in range(2)], -1)
    for i, q in enumerate(t):
        z = 1.165 + (zh - 1.165) * q; a, b, c = I(P0, z), I(P1, z), I(P2, z); w = s[:, None]
        xy = a * (1 - w) ** 2 + 2 * (2 * b - .5 * (a + c)) * w * (1 - w) * 1.0 + c * w ** 2
        d = np.gradient(xy, axis=0); nn = unit(np.stack([d[:, 1], -d[:, 0]], 1)); G[i] = np.c_[xy + nn * (.007 * np.sin(s * 26) * np.clip(q * 1.5, 0, 1))[:, None], z]
    return G


def petticoat_grid(nu=72, nv=18):
    s = np.linspace(-1, 1, nu); t = np.linspace(0, 1, nv); G = np.empty((nv, nu, 3)); a = s * np.radians(83)
    for i, q in enumerate(t):
        z = 1.05 + (.684 + .006 * np.sign(np.sin(s * 22)) * 0 + .005 * np.sin(s * 17) - 1.05) * q
        rx, ry = np.interp(z, [.684, .85, 1.05], [.138, .128, .104]), np.interp(z, [.684, .85, 1.05], [.140, .104, .080])
        w = 1 + .040 * np.sin(s * 30) * q; G[i] = np.stack([np.sin(a) * rx * w, np.cos(a) * ry * w - .018, z], 1)
    return G


def streamer_grid(nu=7, nv=34):
    t = np.linspace(0, 1, nv); G = np.empty((nv, nu, 3)); z0, z1 = .950, .262
    P = CubicSpline([0, .10, .35, .65, 1], np.array([(.106, -.040), (.121, -.044), (.124, -.034), (.127, -.022), (.127, -.012)]))(t); w = np.interp(t, [0, .1, 1], [.0125, .0150, .0168])
    tw = np.radians(14 + 10 * np.sin(t * 5.2)); s = np.linspace(-1, 1, nu)
    for i in range(nv):
        d = np.array([np.cos(tw[i]), np.sin(tw[i])]); z = z0 + (z1 - z0) * t[i]
        tip = np.zeros(nu) if i < nv - 1 else -.022 * (1 - np.abs(s))
        G[i] = np.c_[P[i] + np.outer(s * w[i], d) + np.array([0, .002]) * np.sin(t[i] * 9), z + tip]
    return G


# ------------------------------------------------------------------ bow
def bow_pieces():
    """Drooping two-loop bow under the second belt, A01 (327,345): X=.037 Z=1.160."""
    c = np.array([.0370, -.1165, 1.158]); out = []
    for sg, tip, wd in ((-1, (-.0400, -.0070, -.0330), .040), (1, (.0400, -.0010, -.0350), .040)):
        tip = np.array(tip); nv, nu = 22, 9; t = np.linspace(0, 1, nv); s = np.linspace(-1, 1, nu)
        # closed loop: out along the front, back along the rear
        ctrl = np.array([(0, -.0035, .000), tip * .45 + np.array([0, -.0135, .0060]), tip * .92 + np.array([0, -.0120, .0015]), tip * 1.03 + np.array([0, -.0010, -.0010]), tip * .80 + np.array([0, .0060, -.0010]), (0, .0030, -.002)])
        P = CubicSpline([0, .24, .44, .54, .68, 1], ctrl)(t); W = np.interp(t, [0, .10, .44, .54, .85, 1], [.18, .45, 1, 1, .50, .20]) * wd * .5
        d = unit(tip * np.array([1, 0, 1])); side = np.array([-d[2], 0, d[0]]) * 1.0
        G = P[:, None] + s[None, :, None] * W[:, None, None] * side + np.array([0, -1, 0]) * (.0022 * np.cos(s * np.pi * 1.5) * np.interp(t, [0, .3, .5, 1], [1.2, 1, .3, .8])[:, None])[..., None]
        out.append((f"Loop{'R' if sg < 0 else 'L'}", G + c, sg))
    for sg, end, w1, name in ((-1, (-.0165, -.010, -.190), .0195, "TailR"), (1, (.0400, -.006, -.184), .0195, "TailL")):
        end = np.array(end); nv, nu = 26, 9; t = np.linspace(0, 1, nv); s = np.linspace(-1, 1, nu)
        # follow the skirt: starts under the knot, moves out with the flare
        zc = c[2] + end[2] * t; yo = np.interp(zc, [.93, 1.00, 1.08, 1.158], [-.1905, -.1700, -.1420, -.1165]); x = c[0] + end[0] * t ** .9
        W = np.interp(t, [0, .06, .86, 1], [.004, .0065, w1, .0190]); G = np.empty((nv, nu, 3))
        for i in range(nv):
            tipz = 0 if i < nv - 1 else 0
            G[i] = np.stack([x[i] + s * W[i], np.full(nu, yo[i]) - .0020 * np.cos(s * np.pi) * (1 - t[i] * .5) - .002 * np.sin(t[i] * 7 + sg), np.full(nu, zc[i])], 1)
        cut = (np.linspace(0, 1, nu) if sg > 0 else np.linspace(1, 0, nu))              # slanted pointed end
        k = np.clip((t - .80) / .20, 0, 1)[:, None]; G[..., 2] -= k * (.030 * (1 - np.abs(np.linspace(-1, 1, nu) - (-.35 * -sg)) / 1.35))[None, :]
        out.append((name, G, 1))
    return c, out


def build(mats):
    """mats: dict white, dark, gold, black, ..."""
    B = Body(arms=False); W, D, E = mats["white"], mats["dark"], mats["edge"]; O = []
    bod = clear_of(bodice_grid(B), tree=B.t, axis=WAIST, gap=lambda z: np.interp(z, [1.255, 1.275, 1.31], [.0032, .0042, .0042])); SURF["bodice"] = bod; O.append(shell("YX_Bodice", bod, COL, (mats["bodice"], W, E), thick=.0012, closed=True, out=-1))
    for nm, z, off in (("YX_Belt1", 1.2215, .0010), ("YX_Belt2", 1.1735, .0026)):
        g = belt_grid(bod, z, .0190, off); SURF[nm] = g; O.append(shell(nm, g, COL, (mats["leather"],) * 3, thick=.0013, closed=True, out=-1))
    sk = clear_of(skirt_grid(bod), tree=B.t, axis=WAIST, gap=lambda z: np.interp(z, [.888, 1.11, 1.150, 1.166], [.0105, .0095, .0040, .0])); SURF["skirt"] = sk; O.append(shell("YX_Skirt", sk, COL, (mats["skirt"], mats["skirt_in"], E), thick=.0014, closed=True, out=-1))
    cg, ct = collar_grid(); full = np.concatenate([(cg * np.array([-1, 1, 1]))[:, ::-1], cg[:, 1:]], 1); SURF["collar"] = cg; SURF["collar_t"] = ct
    O.append(shell("YX_Collar", full[:, :-1], COL, (mats["collar"], W, E), thick=.0016, closed=True, out=-1))
    sp = clear_of(side_panel_grid(), [(sk, True)], gap=.0045, axis=WAIST, back_only=True, closed=False); ov = overlay_grid(); up = ov[:, :, 2].min(1) > .755; sl = clear_of(sleeve_grid(), [(sk, True), (sp, False), (ov[: max(int(up.sum()), 2)], False)]); SURF["sleeve"] = sl; O += both("YX_Sleeve", sl, (mats["sleeve"], D, E), thick=.0016, closed=True, out=1)
    t2 = tier_grid(TIER_B, .0085); t1 = tier_grid(TIER_A, .0075, base=(TIER_B, .0085, .0012), gap=.0016)
    SURF["tier1"], SURF["tier2"] = t1, t2
    O += both("YX_SleeveTierA", t1, (W, mats["white_in"], E), thick=.0014, closed=True, out=1); O += both("YX_SleeveTierB", t2, (W, mats["white_in"], E), thick=.0014, closed=True, out=1)
    SURF["side"] = sp; O += both("YX_TrainSide", sp, (mats["train"], D, E), thick=.0018, out=-1); [facing(o, mats["white_in"]) for o in O[-2:]]
    SURF["overlay"] = ov; O += both("YX_TrainOverlay", ov, (W, mats["white_in"], E), thick=.0014, out=-1)
    bp = clear_of(back_panel_grid(), [(sk, True)], gap=.0060, axis=WAIST, closed=False); SURF["back"] = bp; O.append(shell("YX_TrainBack", bp, COL, (mats["train"], D, E), thick=.0018, out=1))
    lg = lining_grid(); SURF["lining"] = lg; O += both("YX_TrainLining", lg, (D, D, D), thick=.0014, out=-1)
    pg = clear_of(petticoat_grid(), tree=B.t, axis=WAIST, gap=.0045, closed=False); SURF["petti"] = pg; O.append(shell("YX_Petticoat", pg, COL, (mats["white_in"], mats["petti"], E), thick=.0012, out=1))
    st = streamer_grid(); SURF["streamer"] = st; O += both("YX_Streamer", st, (W, W, E), thick=.0012, out=1)
    c, bw = bow_pieces()
    for nm, G, sg in bw: O.append(shell(f"YX_Bow_{nm}", G, COL, (mats["ribbon"],) * 3, thick=.0014, out=1 if nm.startswith("Tail") else (1 if sg < 0 else -1)))
    k = np.arange(16) / 16 * 2 * np.pi; rows = []
    for q in np.linspace(-1, 1, 9): rows.append(np.stack([c[0] + (.0066 + .0012 * abs(q)) * np.cos(k), c[1] - .004 + .0062 * np.sin(k), np.full(16, c[2] + q * .0085)], 1))
    O.append(shell("YX_Bow_Knot", np.array(rows), COL, (mats["ribbon"],) * 3, thick=.001, closed=True, out=-1))
    return O
