# -*- coding: utf-8 -*-
"""银星 head: analytic sculpt surface S(phi, t).

Local head space in millimetres:  x = her left (+), y = depth (front negative),
z = up, origin at the chin underside / neck axis.
Everything is measured from F01 (front, 0.5006 mm/px, centre x=317.5, chin y=443)
and F03 (side, y=0 at x=285, chin y=1042).
"""
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

# columns: "phi" labels, 0 = face centre, 180 = nape centre
PHI = np.array([0, 12, 26, 43, 61, 81, 92, 108, 130, 152, 180], float)


def _ell(yF, yc, yB, W, z, nF=2.0, nB=2.0, dz=0.0):
    """Horizontal super-ellipse ring sampled at PHI."""
    out = []
    for p in PHI:
        a = np.radians(p); s, c = np.sin(a), np.cos(a)
        if p <= 90:
            x = W * abs(s) ** (2 / nF); y = yc - (yc - yF) * abs(c) ** (2 / nF)
        else:
            x = W * abs(s) ** (2 / nB); y = yc + (yB - yc) * abs(c) ** (2 / nB)
        out.append((x, y, z + dz * c))
    return out


# ring tables, (x, y, z) at every PHI column, crown -> neck base
RINGS = [
    ("pole", [(0, 14, 201.5)] * 11),
    ("f5", _ell(-11, 14, 38, 25, 197.5)),
    ("f4", _ell(-34, 15, 59, 45, 188)),
    ("f3", _ell(-53, 15, 76, 59.5, 172.5)),
    ("f2", _ell(-67, 14, 88, 68.0, 152, 2.1)),
    ("f1", [(0, -74.5, 129), (15.5, -72.6, 129), (33, -65.5, 129), (51, -50, 129), (63.5, -28, 129), (69.6, -1, 129),
            (70.8, 12, 129), (69.8, 31, 129), (60.5, 59, 129), (38, 83, 129), (0, 93.5, 129)]),
    ("brow", [(0, -77.0, 103), (16, -75.0, 103), (34, -67.6, 103), (52, -52.8, 103), (62.3, -31, 103), (66.6, -5, 103),
              (67.6, 9, 103), (67.5, 29, 103), (59.5, 57, 103), (37.5, 81, 103), (0, 91, 103)]),
    ("eye", [(0, -74.8, 80), (15.5, -72.0, 80), (32.8, -64.0, 80), (49.4, -51.6, 80), (59.8, -30.0, 80), (63.6, -4, 80),
             (64.6, 9, 80), (64.5, 27, 82), (57.0, 53, 82), (36, 75, 82), (0, 84.5, 82)]),
    ("cheek", [(0, -76.2, 60), (15.5, -74.2, 60.5), (33, -66.2, 62), (48.8, -49.8, 63.5), (57.4, -26.5, 66), (60.4, -3.5, 69),
               (60.8, 9, 71), (60.0, 25, 71), (52.5, 47, 68), (33.5, 65.5, 65), (0, 73.5, 63.5)]),
    ("mouth", [(0, -79.0, 36), (13.8, -75.8, 36.5), (29.8, -62.8, 38), (43.8, -43, 41), (51.9, -20.5, 46), (56.0, -1, 53),
               (56.0, 9, 57.5), (53.5, 22.5, 57), (46, 41, 54.5), (29.5, 56, 52), (0, 62.5, 51)]),
    ("chin", [(0, -76.6, 11), (11.2, -69.4, 12.6), (24.6, -51.5, 16.0), (36.6, -31.5, 22.5), (46.4, -13.5, 32), (52.8, 1.5, 43.5),
              (53.4, 9, 49.0), (48.5, 20.5, 48.0), (39.5, 36, 45.0), (25.5, 48, 43), (0, 53.5, 42)]),
    ("jaw", [(0, -69.6, -0.6), (8.4, -54.0, 2.2), (17.4, -36.8, 6.6), (28.2, -20.0, 13.8), (39.2, -7.5, 23.4), (48.8, 3.5, 36),
             (49.5, 10, 41), (43.0, 20.5, 40.0), (34.5, 33, 37.5), (21.5, 42, 35.5), (0, 46, 34.5)]),
    ("under", [(0, -52, 1.6), (8.0, -44.5, 2.6), (15.5, -33.5, 6.2), (24.0, -20.5, 11.5), (32.0, -9, 18.5), (39.0, 2.5, 28.5),
               (39.5, 10, 33.5), (37.0, 19.5, 34.5), (30.5, 31, 32.5), (19.5, 38.5, 30.5), (0, 41.5, 29)]),
    ("neck0", [(0, -35.0, 2.2), (6.8, -33.6, 2.2), (14.2, -29.5, 3.0), (21.2, -21.8, 5.0), (26.0, -10.5, 8.5), (28.8, 2, 14),
               (29.6, 9, 17), (29.6, 17, 18), (25.0, 27.5, 17.5), (15.5, 34, 16.5), (0, 36.5, 16)]),
    ("neck1", _ell(-30.0, 2, 32.0, 27.3, -9, 2.05, 2.1, 1.0)),
    ("neck2", _ell(-25.0, 4, 32.5, 27.2, -27, 2.05, 2.1, 2.0)),
    ("neck3", _ell(-20.0, 8, 37.0, 28.8, -46, 2.05, 2.1, 3.0)),
]
RNAME = [r[0] for r in RINGS]
RP0 = np.array([r[1] for r in RINGS], float)         # (rows, cols, 3) as traced on F01 (front contour) and F03 (profile)

# --- front-side planes ----------------------------------------------------------------
# F01 and F03 fix the width and the profile, not what lies between.  F02 (pose solved from eyes, nose, mouth, chin: yaw 35.9 deg, roll 12.2 deg)
# shows that the plane from the cheek bone to the outer eye corner is fuller than an ellipse: the cross-section turns the corner later.
# FILL = gain (mm) of every ring in the direction of the far contour of F02; the front contour and the profile stay as traced.
FAR = np.array([np.cos(np.radians(35.9)), np.sin(np.radians(35.9))])
FILL = dict(f3=2.2, f2=3.8, f1=4.3, brow=5.8, eye=3.6, cheek=2.1, mouth=6.0)          # solved: front contour within 1 mm of F01, far contour 1 - 2 mm inside of F02


def _super(gain, W, D, S0):
    """exponents of the super-ellipse (half axes W, D) whose support towards F02 is S0 and S0 + gain"""
    f = lambda n: ((W * FAR[0]) ** (n / (n - 1)) + (D * FAR[1]) ** (n / (n - 1))) ** ((n - 1) / n); g = np.linspace(1.35, 9, 1500); v = np.array([f(n) for n in g]); return np.interp(S0, v, g), np.interp(S0 + gain, v, g)


def fill(P, gain):
    """One ring with a later turning corner between front and side."""
    P = P.copy(); d = np.linspace(0, 92, 400); q = CubicSpline(np.r_[-PHI[1:4][::-1], PHI], np.vstack([P[1:4][::-1] * [-1, 1, 1], P]))(d); W = P[:7, 0].max(); yc = P[6, 1]; D = yc - P[0, 1]; S0 = ((q[:, 0] * FAR[0]) + (yc - q[:, 1]) * FAR[1]).max(); n0, n1 = _super(gain, W, D, S0)
    r = lambda c, s, n: (np.abs(c / W) ** n + np.abs(s / D) ** n) ** (-1 / n)
    for k in range(1, 6): X, Y = P[k, 0], yc - P[k, 1]; l = np.hypot(X, Y); c, s = X / l, Y / l; m = r(c, s, n1) / r(c, s, n0); P[k, 0] = min(X * m, W * (1 - .0009 * (92 - PHI[k]))); P[k, 1] = yc - Y * m
    return P


# --- spline network -------------------------------------------------------------------
# columns: even/odd symmetry at phi = 0 and 180
_phi_ext = np.concatenate([-PHI[1:4][::-1], PHI, 360 - PHI[-4:-1][::-1]])


def _ext(a, sign):
    return np.concatenate([sign * a[:, 1:4][:, ::-1], a, sign * a[:, -4:-1][:, ::-1]], axis=1)


def setup(gains=FILL):
    global RP, _cx, _cy, _cz, TK, ROW
    RP = np.array([fill(p, gains[n]) if gains.get(n) else p for n, p in zip(RNAME, RP0)])
    _cx = CubicSpline(_phi_ext, _ext(RP[:, :, 0], -1), axis=1); _cy = CubicSpline(_phi_ext, _ext(RP[:, :, 1], 1), axis=1); _cz = CubicSpline(_phi_ext, _ext(RP[:, :, 2], 1), axis=1)
    # rows: common knot vector from the mean chord length of the traced rings
    _ch = np.sqrt(np.linalg.norm(np.diff(RP0, axis=0), axis=2)).mean(axis=1); TK = np.concatenate([[0], np.cumsum(_ch)]); TK = TK / TK[-1]; ROW = dict(zip(RNAME, TK))


setup()


def base_surface(phi, t):
    """phi (deg, may be negative), t in [0, 1] -> points (N, 3); vectorised."""
    phi = np.asarray(phi, float).ravel(); t = np.asarray(t, float).ravel()
    s = np.where(phi < 0, -1.0, 1.0); p = np.abs(phi)
    ux = _cx(p); uy = _cy(p); uz = _cz(p)            # (rows, N)
    out = np.empty((len(p), 3))
    # evaluate the row splines for every sample (natural cubic, solved per column)
    for k, u in enumerate((ux, uy, uz)):
        cs = CubicSpline(TK, u, axis=0, bc_type="natural")
        idx = np.clip(np.searchsorted(TK, t, side="right") - 1, 0, len(TK) - 2)
        dt = t - TK[idx]; c = cs.c; n = np.arange(len(p))
        out[:, k] = ((c[0, idx, n] * dt + c[1, idx, n]) * dt + c[2, idx, n]) * dt + c[3, idx, n]
    out[:, 0] *= s
    return out


# --- facial features, displacement of the y coordinate -----------------------------------
# measured centre line (F03): z, y
PROFILE = np.array([
    (110, -76.6), (100, -77.2), (92, -76.2), (85.5, -74.4), (79, -73.5), (74.5, -74.4), (70.5, -76.8), (67, -80.6),
    (64, -86.0), (61.4, -92.0), (59.8, -94.6), (58.4, -94.9), (56.4, -94.0), (53.5, -92.0), (50.5, -89.6), (47.5, -87.0),
    (44.6, -85.2), (41.8, -84.9), (39.0, -86.0), (36.8, -86.1), (34.4, -84.4), (32.6, -82.2), (31.2, -81.0), (29.4, -81.4),
    (27.4, -82.0), (25.0, -81.4), (21.8, -78.8), (18.0, -76.9), (13.5, -76.2), (8.0, -76.4)])


def _base_center():
    t = np.linspace(ROW["f1"], ROW["jaw"], 900)
    p = base_surface(np.zeros_like(t), t)
    o = np.argsort(p[:, 2])
    return p[o, 2], p[o, 1]


_bz, _by = _base_center()


def _bump(q, k=2.0):
    q = np.abs(q)
    return np.where(q < 1, (1 - np.minimum(q, 1) ** k) ** 2, 0.0)


_prof = PchipInterpolator(PROFILE[::-1, 0], PROFILE[::-1, 1])


def features(p, nose=.94, lips=.95, socket=1.0):
    """Add nose, lips and eye sockets to base points p (mm)."""
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    front = np.clip((-y - 20) / 25, 0, 1)
    prof = _prof(np.clip(z, PROFILE[-1, 0], PROFILE[0, 0]))
    base = np.interp(z, _bz, _by)
    d = np.where((z < 110) & (z > 8), prof - base, 0.0)
    # vertical split: nose above the philtrum, mouth mound below
    wn = np.clip((z - 41.5) / 6.0, 0, 1); wn = wn * wn * (3 - 2 * wn)
    half_n = np.interp(z, [40, 45, 50, 55, 59, 64, 70, 78, 90, 110], [15.5, 13.6, 12.4, 11.4, 10.4, 9.6, 9.6, 11.5, 17, 24])
    half_m = np.interp(z, [8, 14, 22, 28, 32, 38, 44, 50], [16, 17, 17, 16.5, 16, 16.5, 16.5, 16])
    fn = _bump(x / half_n, 1.45); fm = _bump(x / half_m, 2.0)
    dy = d * (wn * fn * nose + (1 - wn) * fm * lips)
    # inner eye socket: the bridge falls away towards the inner canthus
    ax = np.abs(x)
    e = ((ax - 18.5) / 13.5) ** 2 + ((z - 81) / 17.0) ** 2
    dy += socket * 4.4 * np.exp(-1.15 * e) * np.clip(ax / 9.0, 0, 1)
    # shallow plane under the brow so the lid crease reads
    e2 = ((ax - 38) / 22.0) ** 2 + ((z - 92) / 7.5) ** 2
    dy += socket * 0.35 * np.exp(-1.2 * e2)
    q = p.copy(); q[:, 1] = y + dy * front
    return q


def surface(phi, t, **kw):
    return features(base_surface(phi, t), **kw)


def front_to_param(x, z, n_iter=30):
    """Invert the front projection: (x, z) in mm -> (phi, t) on the face side."""
    x = np.atleast_1d(np.asarray(x, float)); z = np.atleast_1d(np.asarray(z, float))
    s = np.where(x < 0, -1.0, 1.0); ax = np.abs(x)
    # coarse table
    ph = np.linspace(0, 95, 96); tt = np.linspace(ROW["f3"], ROW["jaw"], 260)
    PP, TT = np.meshgrid(ph, tt, indexing="ij")
    G = surface(PP.ravel(), TT.ravel())
    from scipy.spatial import cKDTree
    tree = cKDTree(G[:, [0, 2]])
    _, i = tree.query(np.stack([ax, z], 1), k=1)
    p = PP.ravel()[i].copy(); t = TT.ravel()[i].copy()
    for _ in range(n_iter):
        P = surface(p, t); e = 1e-3
        dp = (surface(p + 0.05, t) - P) / 0.05
        dt = (surface(p, t + e) - P) / e
        a, b, c, d = dp[:, 0], dt[:, 0], dp[:, 2], dt[:, 2]
        rx, rz = ax - P[:, 0], z - P[:, 2]
        det = a * d - b * c; det = np.where(np.abs(det) < 1e-9, 1e-9, det)
        sp = (d * rx - b * rz) / det; st = (-c * rx + a * rz) / det
        p = np.clip(p + np.clip(sp, -4, 4) * 0.9, 0, 110); t = np.clip(t + np.clip(st, -0.03, 0.03) * 0.9, 0.0, 1)
    return p * s, t
