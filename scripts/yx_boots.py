# -*- coding: utf-8 -*-
"""银星 - heeled boots with folded cuffs (S07), measured from the side drawing, 0.68 mm/px."""
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from yx_common import *
from yx_geo import *

COL = "YX_Boots"; CX = .0300
# front point (y, z), back / sole point (y, z), half width, squareness of the underside
ST = np.array([
    (-.0660, .318, -.0006, .318, .0250, 0), (-.0658, .265, -.0014, .265, .0236, 0), (-.0630, .231, -.0032, .231, .0226, 0), (-.0610, .197, -.0044, .197, .0217, 0), (-.0625, .166, -.0006, .168, .0219, 0),
    (-.0668, .141, .0082, .146, .0232, 0), (-.0732, .1130, .0212, .122, .0252, .1), (-.0808, .0910, .0276, .0985, .0266, .35), (-.0898, .0730, .0070, .0808, .0258, .8), (-.0985, .0580, -.0230, .0610, .0250, 1),
    (-.1065, .0465, -.0470, .0370, .0262, 1), (-.1150, .0390, -.0680, .0165, .0284, 1), (-.1240, .0322, -.0900, .0050, .0294, 1), (-.1370, .0265, -.1090, .0026, .0268, 1), (-.1510, .0205, -.1310, .0020, .0204, 1),
    (-.1650, .0140, -.1530, .0016, .0118, 1), (-.1800, .0046, -.1794, .0036, .0003, 1)])
CAP = 12                                       # station where the black toe cap starts


def boot_grid(nu=48, sub=4):
    k = np.arange(len(ST)); t = np.linspace(0, len(ST) - 1, (len(ST) - 1) * sub + 1); S = PchipInterpolator(k, ST)(t); a = np.arange(nu) / nu * 2 * np.pi; G = np.empty((len(t), nu, 3))
    for i, (fy, fz, by, bz, w, sq) in enumerate(S):
        c = np.array([(fy + by) / 2, (fz + bz) / 2]); h = np.array([fy - by, fz - bz]) / 2; cs, sn = np.cos(a), np.sin(a)
        # a = 0 front/top, pi back/sole; flat underside on the foot
        r = np.where(cs < 0, 1, 0) * sq; e = 1 - .42 * r; q = np.sign(cs) * np.abs(cs) ** e; xw = np.sign(sn) * np.abs(sn) ** (1 - .30 * r)
        d = np.stack([CX + w * xw * 1.0, c[0] + h[0] * q, c[1] + h[1] * q], 1); G[i] = d
    # soft ankle folds
    n = grid_normals(G, True); tt = t[:, None]; f = np.exp(-((tt - 4.4) / 1.15) ** 2) * (np.sin(tt * 9.0 + 1.5 * np.cos(a)[None]) * .0011 * (1 + .8 * np.sin(a * 2 + .7))[None])
    return G - n * f[..., None], t


def cuff_grid(nu=96):
    """Folded cuff: inside, over the rim, down the outside to a pointed hem that opens in front."""
    a = np.arange(nu) / nu * 2 * np.pi; pa = np.degrees(np.minimum(a, 2 * np.pi - a))
    zb = np.interp(pa, [0, 19, 60, 100, 180], [.3170, .2760, .2860, .2920, .3010]); zt = np.interp(pa, [0, 180], [.3440, .3540]); cy = -.0330
    def R(rx, ry, z, k=1.0): return np.stack([CX + rx * np.sin(a) * k, cy - ry * np.cos(a) * k, np.broadcast_to(z, a.shape)], 1)
    q = lambda f: zt + (zb - zt) * f
    rows = [R(.0284, .0352, zt - .050), R(.0304, .0370, zt - .018), R(.0326, .0390, zt - .0030), R(.0340, .0402, zt), R(.0358, .0418, zt - .0030), R(.0356, .0416, q(.30)), R(.0370, .0430, q(.65)), R(.0402, .0462, q(1.0))]
    G = np.array(rows); G[..., 0] = np.maximum(G[..., 0], .0016 + .0010 * np.arange(len(rows))[::-1, None] / len(rows)); G[5:, :, 1:2] += (.0016 * np.sin(a * 5 + .8))[None, :, None] * np.stack([-np.cos(a)], 1)[None]; return G


def heel():
    zs = np.array([.0985, .0850, .0700, .0480, .0250, .0040, .0]); bk = np.array([.0276, .0260, .0216, .0166, .0143, .0132, .0132]); fr = np.array([-.0150, -.0092, -.0024, .0020, .0029, .0026, .0026]); hw = np.array([.0235, .0205, .0145, .0088, .0068, .0062, .0062])
    z = np.r_[np.linspace(.0985, .004, 20), 0]; o = np.argsort(zs); I = lambda v: PchipInterpolator(zs[o], v[o])(z); b, f, w = I(bk), I(fr), I(hw); nu = 20; a = np.arange(nu) / nu * 2 * np.pi
    G = np.array([np.stack([CX + w[i] * np.sin(a) * (1 - .10 * np.cos(a)), (b[i] + f[i]) / 2 + (b[i] - f[i]) / 2 * np.cos(a), np.full(nu, z[i])], 1) for i in range(len(z))])
    # the seat follows the sole of the boot
    G[0, :, 2] = np.interp(G[0, :, 1], [-.014, .007, .0276], [.0700, .0808, .0990])
    return G


def sole_strip(G):
    """Thin black welt running around the foot at the level of the sole."""
    nu = G.shape[1]; i0 = 7 * 4; L = G[i0:]; j1 = int(nu * .345); j2 = nu - j1
    P = np.vstack([L[:, j1], L[::-1, j2][1:]]); return P


def build(mats):
    O = []; G, t = boot_grid(); nv, nu = G.shape[:2]; SURF = {"boot": G, "cuff": cuff_grid()}
    ic = int(CAP / (len(ST) - 1) * (nv - 1))
    for sfx, sx in (("L", 1), ("R", -1)):
        m = np.array([sx, 1, 1]); o_ = -1 * sx
        O.append(shell(f"YX_Boot_{sfx}", G[:ic + 1] * m, COL, (mats["boot"], mats["boot_in"], mats["boot"]), thick=.0014, closed=True, out=o_, edges=("v0",)))
        O.append(shell(f"YX_BootCap_{sfx}", (G[ic:] + grid_normals(G, True)[ic:] * -.0006) * m, COL, (mats["patent"],) * 3, thick=.0016, closed=True, out=o_, edges=("v0", "v1")))
        O.append(shell(f"YX_BootCuff_{sfx}", SURF["cuff"] * m, COL, (mats["boot"], mats["boot_in"], mats["edge"]), thick=.0018, closed=True, out=o_, edges=("v0", "v1")))
        H = heel(); O.append(shell(f"YX_BootHeel_{sfx}", H * m, COL, (mats["patent"],) * 3, thick=.0008, closed=True, out=o_, edges=("v0", "v1")))
        B = Bag(); P = sole_strip(G); N = np.tile([0, 0, -1.0], (len(P), 1)); N[:, 0] = np.sign(P[:, 0] - CX) * .9; P2 = P.copy()
        # sole plate: fan between the two welt lines
        n = len(P); k = n // 2 + 1; A, C = P[:k], P[::-1][:k]; c = np.linspace(0, 1, 7); g = A[:, None] * (1 - c)[None, :, None] + C[:, None] * c[None, :, None]
        g[..., 2] -= .0016; g = g + 0; g[:, 1:-1, 2] -= .0005
        V, F = g.reshape(-1, 3), grid_faces(k, 7); top = V + np.array([0, 0, .0028]); nn = len(V)
        B.add(np.vstack([V, top]) * m, [f if sx > 0 else f[::-1] for f in F] + [tuple(i + nn for i in (f[::-1] if sx > 0 else f)) for f in F] +
              [tuple((q if sx > 0 else q[::-1])) for q in ([(i * 7, (i + 1) * 7, (i + 1) * 7 + nn, i * 7 + nn)[::-1] for i in range(k - 1)] + [(i * 7 + 6, (i + 1) * 7 + 6, (i + 1) * 7 + 6 + nn, i * 7 + 6 + nn) for i in range(k - 1)])])
        O.append(B.make(f"YX_BootSole_{sfx}", COL, [mats["patent"]]))
    return O, SURF
