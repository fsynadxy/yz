# -*- coding: utf-8 -*-
"""银星 - body: CC0 base topology re-posed and re-proportioned to the supplied mannequin.

1. joints are re-fitted to the slender female base,
2. every bone gets its own frame + scale towards the mannequin joints (blended with skin weights),
3. torso / legs / arms are slice-fitted to the front and side silhouettes of the mannequin,
4. the surface is relaxed so the body stays a plain, featureless mannequin.
"""
import os, json
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
D = np.load(HERE + "/data/mh_rig.npz"); B0 = np.load(HERE + "/data/mh_base.npz")
MM, LIFT = 0.002183, 0.065
CX, CY = 385.25, 914.0


def m2w_z(y): return (792.0 - np.asarray(y, float)) * MM + LIFT


def silhouettes():
    J = json.load(open(HERE + "/data/mannequin_silhouette.json")); F, S = J["front"], J["side"]
    tor, leg_in, arm, sid = [], [], [], []
    for k in F:
        y = int(k); z = float(m2w_z(y)); r = F[k]
        for a, b in r:
            c = (a + b) / 2
            if abs(c - CX) < 12 and b - a > 24: tor.append((z, (b - a) / 2 * MM))
        if 246 <= y <= 424:
            R = [q for q in r if (q[0] + q[1]) / 2 > CX + 30]
            if R: arm.append((z, (min(q[0] for q in R) - CX) * MM, (max(q[1] for q in R) - CX) * MM))
        s = S.get(k)
        if s: a, b = s[0]; sid.append((z, (a - CY) * MM, (b - CY) * MM))
    return [np.array(sorted(v)) for v in (tor, arm, sid)]


def joints():
    n = list(D["names"]); W = D["W"].astype(float); bs, co = D["basis"], D["co"]
    J = {}
    for i, k in enumerate(n):
        w = W[:, i]; m = w > .2
        if m.sum() < 8: m = w > 0
        a, b, ww = bs[m], co[m], w[m] / w[m].sum()
        ca, cb = (a * ww[:, None]).sum(0), (b * ww[:, None]).sum(0)
        H = ((a - ca) * ww[:, None]).T @ (b - cb); U, S, Vt = np.linalg.svd(H); R = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T
        s = np.sqrt((ww * ((b - cb) ** 2).sum(1)).sum() / (ww * ((a - ca) ** 2).sum(1)).sum())
        # the rig lives in the basis frame of the armature: find the offset basis->rig once
        J[k] = (R, s, ca, cb)
    off = np.array([0, 0, 0.0])
    return J


def rot_to(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = a @ b
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def fitted_joints():
    n = list(D["names"]); J = joints(); bh, bt = D["bh"].copy(), D["bt"].copy()
    bs = D["basis"]
    # rig frame -> basis frame: compare the ankle bone with the centre of the ankle slice
    zoff = bs[:, 2].min() - (-0.8245)                       # sole of the basis mesh vs. rig sole
    H, T = {}, {}
    for i, k in enumerate(n):
        R, s, ca, cb = J[k]
        for src, dst in ((bh, H), (bt, T)):
            p = src[i].copy(); p[2] += zoff
            dst[k] = (R @ (p - ca)) * s + cb
    return H, T



# ------------------------------------------------------------------ upper torso as blended volumes (mm, world)
def _smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def _caps(p, a, b, ra, rb, sq=(1, 1, 1)):
    a, b, q = np.array(a, float), np.array(b, float), np.array(sq, float)
    p = p * q; a = a * q; b = b * q; ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)


def _ell(p, c, r):
    c, r = np.array(c, float), np.array(r, float); q = (p - c) / r; k0 = np.linalg.norm(q, axis=1); k1 = np.linalg.norm(q / r, axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def torso_sdf(p):
    """Mannequin bust, shoulders and neck. p in mm, mirrored in x."""
    p = p.copy(); p[:, 0] = np.abs(p[:, 0])
    rib = _ell(p, (0, -39, 1272), (84, 72, 118))
    back = _ell(p, (0, -2, 1306), (98, 56, 104))
    d = _smin(rib, back, 34)
    chest = _ell(p, (0, -30, 1330), (92, 50, 66)); d = _smin(d, chest, 30)
    trap = _caps(p, (6, 18, 1412), (92, 3, 1366), 20, 19); d = _smin(d, trap, 26)
    neck = _caps(p, (0, 4, 1480), (0, 11, 1384), 27.6, 31, (1, .97, 1)); d = _smin(d, neck, 24)
    delt = _ell(p, (103.5, -5, 1345), (32, 32, 37)); arm = _caps(p, (104, -5, 1350), (150, -4.5, 1150), 27.5, 23.5)
    d = _smin(d, _smin(delt, arm, 18), 16)
    bust = _smin(_ell(p, (48, -78, 1287), (41, 42.5, 40)), _ell(p, (46, -60, 1320), (38, 33, 46)), 26); d = _smin(d, bust, 18)
    clav = _caps(p, (13, -30.5, 1388), (88, -13, 1385), 7.5, 7.0); d = _smin(d, clav, 9)
    notch = np.linalg.norm((p - np.array([0, -36, 1391])) / np.array([1, 1, 1.1]), axis=1) - 7; d = -_smin(-d, notch, 9)
    return d


def sdf_project(P, w, M, deg, rounds=26):
    """Relax tangentially on the blended volume; w is the per vertex influence."""
    m = w > 0; Q = P.copy()
    for it in range(rounds):
        L = (M @ Q) / deg[:, None] - Q; q = Q[m] + L[m] * (.45 * w[m])[:, None]
        for _ in range(3):
            pm = q * 1000; d = torso_sdf(pm); e = .4
            g = np.stack([torso_sdf(pm + np.eye(3)[i] * e) - torso_sdf(pm - np.eye(3)[i] * e) for i in range(3)], 1) / (2 * e)
            g /= np.maximum((g * g).sum(1, keepdims=True), .3); q = q - (np.clip(d, -12, 12)[:, None] * g) * 1e-3 * w[m][:, None]
        Q[m] = q
    return Q


# ------------------------------------------------------------------ target joints (her left side), metres, boots pose
ARM_T = dict(sh=(0.1060, -0.0060, 1.3560), el=(0.1520, -0.0045, 1.1480), wr=(0.2200, -0.0260, 0.9590))
LEG_T = dict(hip=(0.0750, -0.0150, 0.9650), kn=(0.0415, -0.0460, 0.6300), an=(0.0300, -0.0310, 0.1620))


def frame(d, up):
    """Orthonormal frame, column 0 = d, column 1 ~ up."""
    d = d / np.linalg.norm(d); u = up - (up @ d) * d; u /= np.linalg.norm(u)
    return np.stack([d, u, np.cross(d, u)], 1)


def bone_map(h, t, h2, t2, up, up2, cross=1.0, along=None):
    F1 = frame(t - h, up); F2 = frame(t2 - h2, up2)
    la = np.linalg.norm(t2 - h2) / np.linalg.norm(t - h) if along is None else along
    A = F2 @ np.diag([la, cross, cross]) @ F1.T
    return lambda p: (p - h) @ A.T + h2


def recentre(p, d, mask, co, it=4, half=.012):
    """Move a joint to the centre of the limb slice perpendicular to d."""
    d = d / np.linalg.norm(d); p = p.copy(); c = co[mask]
    for _ in range(it):
        m = (np.abs((c - p) @ d) < half) & (np.linalg.norm(c - p, axis=1) < .11)
        if m.sum() < 6: break
        q = c[m]; e = frame(d, np.array([.1, -1, .2])); uv = (q - p) @ e[:, 1:]
        p = p + e[:, 1:] @ ((uv.min(0) + uv.max(0)) / 2)
    return p


def soft_weights(it=26):
    """Diffuse the skin weights over the surface (not on the fingers): smooth shoulders, elbows, knees."""
    n = list(D["names"]); W = D["W"].astype(float); F = faces(); M, d = adjacency(F, len(W))
    fing = [i for i, k in enumerate(n) if k.startswith(("thumb", "index", "middle", "ring", "pinky"))]
    hand = {s: n.index("hand" + s) for s in ("_l", "_r")}
    for i in fing: W[:, hand[n[i][-2:]]] += W[:, i]
    W[:, fing] = 0
    toe = {s: (n.index("foot" + s), n.index("ball" + s)) for s in ("_l", "_r")}
    for k in range(it): W = .5 * W + .5 * (M @ W) / d[:, None]
    return W / W.sum(1, keepdims=True)


def pose(flat=False):
    """Skinning with per-bone scale. Returns (13380, 3)."""
    H, T = fitted_joints(); n = list(D["names"]); W = soft_weights(); co = D["co"].astype(float)
    V = lambda a: np.array(a, float)
    out = np.zeros_like(co)
    # torso chain: one smooth map of height, depth follows the mannequin posture
    zs = [0.70, H["thigh_l"][2], H["spine_02"][2], H["spine_03"][2] + .04, H["upperarm_l"][2], 1.285, 1.318, 1.345, 1.42, 1.56]
    zt = [0.84, 0.965, 1.125, 1.235, 1.352, 1.396, 1.420, 1.447, 1.53, 1.66]
    zm = PchipInterpolator(zs, zt, extrapolate=True)
    yo = PchipInterpolator([0.80, 0.965, 1.08, 1.17, 1.27, 1.36, 1.42, 1.60], [-.012, -.016, -.034, -.042, -.030, -.010, .012, .020], extrapolate=True)
    def torso(p):
        z = zm(p[:, 2]); return np.stack([p[:, 0] * .90, p[:, 1] * .92 + yo(z), z], 1)
    maps = {}
    for sfx, sx in (("_l", 1), ("_r", -1)):
        m = V((sx, 1, 1))
        sh, el, wr = [V(ARM_T[k]) * m for k in ("sh", "el", "wr")]; hip, kn, an = [V(LEG_T[k]) * m for k in ("hip", "kn", "an")]
        j = lambda k: (H if k[0] == "h" else T)[k[1:] + sfx]
        Hs, He, Hw = H["upperarm" + sfx], .5 * (T["upperarm" + sfx] + H["lowerarm" + sfx]), .5 * (T["lowerarm" + sfx] + H["hand" + sfx])
        side = np.sign(co[:, 0]) == sx; W0 = D["W"]; w_ = lambda ks: sum(W0[:, n.index(k + sfx)] for k in ks) > .5
        He = recentre(He, Hw - Hs, side & w_(("upperarm", "lowerarm")), co); Hw = recentre(Hw, Hw - He, side & w_(("lowerarm", "hand")), co)
        # elbow plane: keep the crease of the elbow facing forward
        n0 = -sx * np.cross(He - Hs, Hw - He); n0 /= np.linalg.norm(n0)
        n1 = V((sx * 1.0, 0.25, 0.30)); n1 /= np.linalg.norm(n1)
        maps["upperarm" + sfx] = bone_map(Hs, He, sh, el, n0, n1, .80)
        maps["lowerarm" + sfx] = bone_map(He, Hw, el, wr, n0, n1, .88)
        # hand: palm towards the thigh, fingers slightly relaxed
        mid = T["middle_03" + sfx]; hd = mid - Hw
        nh = H["index_01" + sfx] - H["pinky_01" + sfx]
        d2 = V((sx * .13, -.13, -.98)); d2 /= np.linalg.norm(d2)
        nh2 = V((sx * -.30, -1.0, .06))
        L = 0.166 / np.linalg.norm(hd)
        hm = bone_map(Hw, mid, wr, wr + d2 * .166, nh, nh2, L * .88)
        HANDMAP[sfx] = hm
        for k in n:
            if k.endswith(sfx) and (k.startswith(("hand", "thumb", "index", "middle", "ring", "pinky"))): maps[k] = hm
        Hh, Hk, Ha = H["thigh" + sfx], .5 * (T["thigh" + sfx] + H["calf" + sfx]), .5 * (T["calf" + sfx] + H["foot" + sfx])
        side_l = side & w_(("thigh", "calf", "foot"))
        Hk = recentre(Hk, V((0, 0, 1)), side_l, co); Ha = recentre(Ha + V((0, 0, .022)), V((0, 0, 1)), side_l, co)
        up = V((0, -1, 0))
        maps["thigh" + sfx] = bone_map(Hh, Hk, hip, kn, up, up, .90)
        maps["calf" + sfx] = bone_map(Hk, Ha, kn, an, up, up, .86)
        ft_ = co[side & (co[:, 2] < .05)]; yb, yt = ft_[:, 1].max(), ft_[:, 1].min(); yc = yb + (yt - yb) * .70
        fx = lambda y, hw=.012: (lambda q: .5 * (q[:, 0].min() + q[:, 0].max()))(ft_[np.abs(ft_[:, 1] - y) < hw])
        ba = V((fx(yc), yc, .016)); te = V((fx(yt + .012), yt, .010))
        fo = V((sx * .06, -1, 0))
        if flat:
            b2 = an + V((sx * .007, -.106, -.070)); t2 = b2 + V((sx * .004, -.062, -.002))
        else:
            b2 = an + V((sx * .005, -.062, -.128)); t2 = b2 + V((sx * .002, -.056, -.010))
        maps["foot" + sfx] = bone_map(Ha, ba, an, b2, V((0, 0, 1)), V((0, 0, 1)), .92)
        maps["ball" + sfx] = bone_map(ba, te, b2, t2, V((0, 0, 1)), V((0, 0, 1)), .92)
    for i, k in enumerate(n):
        w = W[:, i]; m = w > 0
        f = maps.get(k, torso)
        out[m] += f(co[m]) * w[m, None]
    return out


HANDMAP = {}
#            spread, knuckle, middle and end joint in degrees; thickness, length
FINGERS = {"index": (-1.0, 11, 13, 7, .82, 1.06), "middle": (.5, 15, 16, 8, .82, 1.05), "ring": (1.5, 19, 19, 9, .81, 1.06), "pinky": (2.0, 23, 21, 10, .80, 1.08)}


def hand_pose(P):
    """Slender relaxed hand of A01: the fingers close up and curl a little more towards the little finger, the thumb rests
    beside the palm.  Works on the posed mesh with the original finger weights."""
    H, T = fitted_joints(); n = list(D["names"]); W = D["W"].astype(float); W = W / W.sum(1, keepdims=True); P = P.copy(); u_ = lambda v: v / np.linalg.norm(v)
    def rot(ax, deg): a = np.radians(deg); ax = u_(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
    for sfx in ("_l", "_r"):
        jo = lambda v: HANDMAP[sfx](np.asarray(v, float)[None])[0]; wr = jo(H["hand" + sfx]); kn = {f: jo(H[f + "_01" + sfx]) for f in FINGERS}
        lo = u_(np.mean(list(kn.values()), 0) - wr); ac = kn["index"] - kn["pinky"]; ac = u_(ac - (ac @ lo) * lo); pal = u_(np.cross(lo, ac)); tip = jo(T["thumb_03" + sfx]) - wr; pal = pal if tip @ pal > 0 else -pal
        def slim(p): q = np.atleast_2d(p) - wr; a = q @ lo; k = smo((a - .004) / .040)[:, None]; return wr + q - (1 - .85) * k * np.outer(q @ ac, ac) - (1 - .90) * k * np.outer(q @ pal, pal)
        ih = [n.index(k) for k in n if k.endswith(sfx) and k.startswith(("hand", "thumb", "index", "middle", "ring", "pinky"))]; m = W[:, ih].sum(1) > 1e-3; Q = slim(P[m]); wh = W[m][:, ih].sum(1, keepdims=True); base = P[m] * (1 - wh) + Q * wh; out = base.copy()
        def chain(f, ang, c, l, spread=None, face=None):
            j = [slim(jo(H[f"{f}_0{i}{sfx}"]))[0] for i in (1, 2, 3)] + [slim(jo(T[f + "_03" + sfx]))[0]]; d = u_(j[1] - j[0]); M = np.eye(3); o = j[0]
            if spread is not None: M = rot(pal, 1.0) @ M; s0 = np.degrees(np.arctan2(d @ ac, d @ lo)); t_ = np.degrees(np.arctan2((rot(pal, 1.0) @ d) @ ac, (rot(pal, 1.0) @ d) @ lo)) - s0; M = rot(pal, (spread - s0) / t_)
            ax = np.cross(M @ d, pal) if face is None else face; cur = np.degrees(np.arcsin(np.clip((M @ d) @ pal, -1, 1))); first = True
            for i, a in enumerate(ang):
                di = u_(j[i + 1] - j[i]); M = rot(ax, a - (cur if first and spread is not None else 0)) @ M; first = False; S = c * np.eye(3) + (l - c) * np.outer(di, di); A = M @ S; w = W[m][:, n.index(f"{f}_0{i + 1}{sfx}")][:, None]
                out[:] += w * ((Q - j[i]) @ A.T + o - Q); o = o + A @ (j[i + 1] - j[i])
        for f, (sp, a1, a2, a3, c, l) in FINGERS.items(): chain(f, (a1, a2, a3), c, l, spread=sp)
        chain("thumb", (13, 10, 8), .84, 1.03, spread=27)
        P[m] = out
    return P


def faces():
    return [[int(i) for i in f if i >= 0] for f in B0["F"]]


def smo(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def adjacency(F, N):
    from scipy.sparse import coo_matrix
    a = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))])
    M = coo_matrix((np.ones(len(a) * 2), (np.r_[a[:, 0], a[:, 1]], np.r_[a[:, 1], a[:, 0]])), shape=(N, N)).tocsr(); M.data[:] = 1
    d = np.asarray(M.sum(1)).ravel(); d[d == 0] = 1
    return M, d


def smooth(P, M, d, w, it, taubin=False):
    P = P.copy(); w = np.asarray(w, float)[:, None]
    for k in range(it):
        L = (M @ P) / d[:, None] - P; P += L * w * .5
        if taubin: L = (M @ P) / d[:, None] - P; P -= L * w * .52
    return P


def edges_of(F, keep):
    e = np.array([(f[i], f[(i + 1) % len(f)]) for f in F if all(keep[j] for j in f) for i in range(len(f))]); return np.unique(np.sort(e, 1), axis=0)


def extents(P, E, zq, axis, sign=1, absx=False):
    """Exact extreme of a coordinate over the horizontal slices zq (edge / plane intersections)."""
    A, B = P[E[:, 0]], P[E[:, 1]]; out = np.full(len(zq), np.nan)
    for i, z in enumerate(zq):
        a, b = A[:, 2] - z, B[:, 2] - z; m = a * b <= 0
        if not m.any(): continue
        t = np.where(np.abs(a[m] - b[m]) < 1e-12, .5, a[m] / np.where(np.abs(a[m] - b[m]) < 1e-12, 1, a[m] - b[m])); v = A[m][:, axis] + (B[m][:, axis] - A[m][:, axis]) * t
        if absx: v = np.abs(v)
        out[i] = (v * sign).max() * sign
    ok = ~np.isnan(out); return np.interp(zq, zq[ok], out[ok])


# ------------------------------------------------------------------ silhouette of the drawings
# The mannequin gives the base.  Its side view hides the small of the back behind the arm, and waist, rib cage, seat, calves and shoulder line of the
# outfit without hair and sleeves (U01 - U03) and of the main sheet (A01) are different: the finished body follows those.
#                  height, half width, front, back (mm)
ART_TRUNK = np.array([(885, 119.6, -117, 32), (900, 121.9, -117, 34), (925, 124.4, -116.5, 43), (950, 125.4, -115, 54), (1000, 124, -112, 70), (1050, 113, -114.5, 58), (1090, 98, -112.5, 36), (1120, 82, -108, 20), (1150, 66.5, -104, 12), (1173.5, 61, -102, 11),
                      (1200, 61.8, -101, 16.5), (1221.5, 65.3, -101.5, 24), (1240, 71.3, -103, 32), (1260, 79, -106.5, 40), (1280, 86, -114.6, 46.5), (1290, 89.5, -116.2, 48.8), (1300, 92, -115.2, 50), (1330, 98, -101, 52)], float) * 1e-3
#                  height, width and depth factor of one leg
ART_LEG = np.array([(120, .95, 1), (150, .94, .95), (190, .87, .84), (220, .86, .79), (260, .87, .77), (300, .89, .77), (340, .93, .78), (380, .955, .79), (420, .93, .80), (460, .935, .825), (500, .91, .83), (520, .885, .835), (540, .85, .84), (560, .825, .85),
                    (580, .815, .87), (600, .845, .875), (620, .88, .88), (660, .92, .88), (700, .94, .885), (740, .945, .875), (780, .95, .87), (820, .955, .885), (860, .965, .905), (885, .98, .925), (925, 1, .95)], float) * [1e-3, 1, 1]          # between U01 / U02 and the slimmer A01
SHOULDER = .0145


def to_art(P, F, warm, whead, whand, wfoot, M, deg, side, trunk_only=False):
    from scipy.interpolate import PchipInterpolator as PI; from scipy.ndimage import gaussian_filter1d as gf
    P = P.copy(); arm = np.clip((.5 - warm) / .45, 0, 1); T = [PI(ART_TRUNK[:, 0], ART_TRUNK[:, i]) for i in (1, 2, 3)]; Lx, Ly = PI(ART_LEG[:, 0], ART_LEG[:, 1]), PI(ART_LEG[:, 0], ART_LEG[:, 2])
    zt = np.linspace(.885, 1.33, 180); zl = np.linspace(.125, .925, 200); EB = edges_of(F, (warm < .35) & (whead < .2)); s = np.where(side == 0, np.where(P[:, 0] < 0, -1.0, 1.0), side); EL = edges_of(F, (warm < .3) & (s > 0)); leg = {}          # side: +1 / -1 by skin weight, a few vertices of the toes and thighs lie across the middle
    for it in range(2 if trunk_only else 4):
        z = P[:, 2]; kt = arm * smo((z - .85) / .075) * smo((1.352 - z) / .030); kl = (warm < .3) * smo((.925 - z) / .075) * (not trunk_only)
        wc, fc, bc = extents(P, EB, zt, 0, 1, True), extents(P, EB, zt, 1, -1), extents(P, EB, zt, 1, 1); q = np.clip(z, zt[0], zt[-1]); w0, f0, b0 = [np.interp(q, zt, a) for a in (wc, fc, bc)]; w1, f1, b1 = [np.interp(q, zt, a + gf(t(zt) - a, 4.5, mode="nearest")) for t, a in zip(T, (wc, fc, bc))]          # soft correction: no corner of the table may show on the surface
        in_, ou, lf, lb = extents(P, EL, zl, 0, -1), extents(P, EL, zl, 0, 1), extents(P, EL, zl, 1, -1), extents(P, EL, zl, 1, 1)
        if it == 0:                                                             # goal of the legs, from the mannequin shape; the inner contour stays, both legs keep close
            h, d = (ou - in_) / 2 * Lx(zl), (lb - lf) / 2 * Ly(zl); kb = smo((.335 - zl) / .045); ky = kb * smo((zl - .135) / .04)          # below the cuff the ankle sits in the axis of the boot, clear of its wall
            cb, B = .030, np.array([(.150, .0300, .0400, -.0300), (.166, .0188, .0280, -.0316), (.197, .0186, .0252, -.0327), (.231, .0195, .0268, -.0331), (.265, .0205, .0290, -.0336), (.318, .0219, .0296, -.0333), (.365, .2, .2, -.0300)]); Bz = [np.interp(zl, B[:, 0], B[:, k]) for k in (1, 2, 3)]
            c = in_ + h - .003 * smo((.76 - zl) / .14); leg = dict(c=c * (1 - kb) + cb * kb, h=np.minimum(h, Bz[0]), y=(lf + lb) / 2 * (1 - ky) + Bz[2] * ky, d=np.minimum(d, Bz[1]))
        ql = np.clip(z, zl[0], zl[-1]); I = lambda a: np.interp(ql, zl, a); x = P[:, 0] * s
        nx = P[:, 0] * (1 + (w1 / w0 - 1) * kt); lx = I(leg["c"]) + (x - I((in_ + ou) / 2)) * I(leg["h"]) / I((ou - in_) / 2)
        ny = P[:, 1] + ((f1 + b1) / 2 + (P[:, 1] - (f0 + b0) / 2) * (b1 - f1) / (b0 - f0) - P[:, 1]) * kt; ly = I(leg["y"]) + (P[:, 1] - I((lf + lb) / 2)) * I(leg["d"]) / I((lb - lf) / 2)
        P[:, 0] = nx + (np.maximum(lx, .0016) * s - P[:, 0]) * kl; P[:, 1] = ny + (ly - P[:, 1]) * kl
        if it < 3 and not trunk_only: P = smooth(P, M, deg, np.clip(kt + kl, 0, 1) * (wfoot < .2) * .5, 2, taubin=True)
    if trunk_only: return P
    ax = np.abs(P[:, 0]); P[:, 2] += SHOULDER * smo((ax - .026) / .058) * smo((P[:, 2] - 1.288) / .084) * (whead < .5); return P


def plain_front(P, F, warm, whead, s=.021):
    """The front of the trunk as one continuous mannequin surface: a local quadratic fit of the radius over angle and height, weighted by
    vertex area.  Neither the uneven density of the base mesh nor any small relief can show through."""
    c = np.array([0, -.030]); d = P[:, :2] - c; r = np.hypot(d[:, 0], d[:, 1]); a = np.arctan2(d[:, 0], -d[:, 1]); u = a * .095; z = P[:, 2]; A = np.zeros(len(P))
    for f in F: v = P[list(f)]; e = .5 * np.linalg.norm(np.cross(v[2] - v[0], v[-1] - v[1])) / len(f); A[list(f)] += e
    m = smo((1.50 - np.abs(a)) / .50) * smo((z - 1.150) / .05) * smo((1.410 - z) / .05) * np.clip((.30 - warm) / .2, 0, 1) * (whead < .2); T = np.flatnonzero(m > 1e-4); S = np.flatnonzero((warm < .45) & (whead < .3) & (np.abs(a) < 2.1) & (z > 1.08) & (z < 1.46)); new = np.empty(len(T))
    for k in range(0, len(T), 256):
        t = T[k:k + 256]; du, dz = (u[S][None] - u[t][:, None]) / s, (z[S][None] - z[t][:, None]) / s; w = A[S][None] * np.exp(-.5 * (du ** 2 + dz ** 2)); B = np.stack([np.ones_like(du), du, dz, du * du, du * dz, dz * dz], -1)
        N_ = np.einsum("tsi,ts,tsj->tij", B, w, B); b = np.einsum("tsi,ts,s->ti", B, w, r[S]); N_ += np.eye(6)[None] * 1e-6 * N_[:, :1, :1]; new[k:k + 256] = np.linalg.solve(N_, b[..., None])[:, 0, 0]
    q = P.copy(); r2 = r[T] + (new - r[T]) * m[T]; q[T, :2] = c + d[T] / r[T][:, None] * r2[:, None]; return q


def build(flat=False, stage=9):
    P = pose(flat); F = faces(); N = len(P); n = list(D["names"]); W = D["W"].astype(float)
    M, deg = adjacency(F, N)
    grp = lambda keys: sum(W[:, i] for i, k in enumerate(n) if k.startswith(keys))
    warm = grp(("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")); whead = grp(("head",)); whand = grp(("hand", "thumb", "index", "middle", "ring", "pinky"))
    wfoot = grp(("foot", "ball")); wleg = grp(("thigh", "calf", "foot", "ball")); sx = np.sign(P[:, 0]); ax = np.abs(P[:, 0])
    trunk = np.clip(1 - warm * 1.5, 0, 1) * (whead < .5) * (1 - np.clip(wfoot * 2, 0, 1))
    P = smooth(P, M, deg, np.where(whand > .3, 0, .35) * (whead < .5), 3)
    wrist = np.exp(-((P[:, 2] - .962) / .016) ** 2) * (warm > .5); P = smooth(P, M, deg, wrist, 14)
    crotch = np.exp(-(P[:, 0] / .030) ** 2 - ((P[:, 2] - .962) / .045) ** 2); P = smooth(P, M, deg, np.clip(crotch * 1.3, 0, 1), 120)
    P = smooth(P, M, deg, trunk * .6, 10)
    tor, arm, sid = silhouettes(); z = P[:, 2].copy()
    def env(zv, val, zq, q, bw=.007):
        """robust upper envelope of val along z"""
        o = np.array([np.quantile(val[np.abs(zv - a) < bw], q) if (np.abs(zv - a) < bw).sum() > 5 else np.nan for a in zq])
        ok = ~np.isnan(o); return np.interp(zq, zq[ok], o[ok])
    if stage == 1: return P, F, dict(M=M, deg=deg)
    zq = np.linspace(.17, 1.41, 190); body = (warm < .35) & (whead < .2) & (wfoot < .35)
    EB = edges_of(F, body | ((warm < .35) & (P[:, 2] > .165) & (whead < .2)))
    ft = np.interp(zq, sid[:, 0], sid[:, 1]); bt = np.interp(zq, sid[:, 0], sid[:, 2]); wt = np.interp(zq, tor[:, 0], tor[:, 1])
    from scipy.ndimage import gaussian_filter1d as gf
    # front / back: push only the surface that faces the silhouette
    for it in range(4):
        fc = extents(P, EB, zq, 1, -1); bc = extents(P, EB, zq, 1, 1)
        f0, b0, f1, b1 = [np.interp(P[:, 2], zq, q) for q in (fc, bc, ft, bt)]
        c0 = .5 * (f0 + b0); h0 = np.maximum(.5 * (b0 - f0), .01); u = np.clip((P[:, 1] - c0) / h0, -1.2, 1.2)
        dy = np.where(u < 0, (f1 - f0) * np.abs(u) ** 1.35, (b1 - b0) * np.abs(u) ** 1.35)
        k = np.clip((.5 - warm) / .45, 0, 1) * (1 - np.clip(wfoot * 2.2, 0, 1)) * np.clip((1.25 - P[:, 2]) / .06, 0, 1) * np.clip((P[:, 2] - .17) / .04, 0, 1)
        bust = np.exp(-((P[:, 2] - 1.285) / .055) ** 2) * (u < 0); lat = .16 + .84 * np.exp(-((np.abs(P[:, 0]) - .056) / .040) ** 2)
        k = k * (1 - bust * (1 - lat))
        P[:, 1] += np.clip(dy, -.03, .03) * k * .8
        if it == 1: P = smooth(P, M, deg, trunk * .55, 8)
    # width of the trunk
    for it in range(3):
        wc = extents(P, EB, zq, 0, 1, True); s0, s1 = np.interp(P[:, 2], zq, wc), np.interp(P[:, 2], zq, wt)
        k = np.clip((.5 - warm) / .45, 0, 1) * np.clip((1.275 - P[:, 2]) / .05, 0, 1) * np.clip((P[:, 2] - .86) / .10, 0, 1)
        P[:, 0] += P[:, 0] * (np.clip(s1 / np.maximum(s0, 1e-3), .7, 1.4) - 1) * k * .8
    # legs: scale each slice about its own axis, inner contour with a hair's breadth of air
    gz = np.linspace(.165, .95, 120)
    it_ = np.interp(gz, [.165, .30, .45, .55, .63, .70, .80, .88, .95], [.0085, .0100, .0060, .0052, .0036, .0055, .0070, .0055, .0010]); ot = np.interp(gz, tor[:, 0], tor[:, 1]) + .002
    EL = edges_of(F, (P[:, 0] > 0) & (P[:, 2] < 1.02) & (warm < .3))
    for it in range(6):
        a_ = np.abs(P[:, 0]); inn = extents(P, EL, gz, 0, -1); outr = extents(P, EL, gz, 0, 1)
        i0, o0, i1, o1 = [np.interp(P[:, 2], gz, q) for q in (inn, outr, it_, ot)]
        a2 = i1 + (a_ - i0) * (o1 - i1) / np.maximum(o0 - i0, .015)
        k = (warm < .3) * np.clip((.94 - P[:, 2]) / .07, 0, 1) * np.clip((P[:, 2] - .15) / .05, 0, 1) * (1 - np.clip(wfoot * 1.3, 0, 1))
        P[:, 0] = np.where(P[:, 2] < .95, np.sign(P[:, 0]) * (a_ + (a2 - a_) * k * .85), P[:, 0])
    # arms: slice widths of the mannequin on our own (slightly more abducted) arm axis
    for it in range(2):
        am = (warm > .8) & (whand < .35); az = np.linspace(.975, 1.25, 60); a_ = np.abs(P[:, 0])
        ai = gf(-env(P[am, 2], -a_[am], az, .985, .009), 2); ao = gf(env(P[am, 2], a_[am], az, .985, .009), 2)
        wa = np.interp(az, arm[:, 0], arm[:, 2] - arm[:, 1]) * 1.0; cc = (ai + ao) / 2; r = np.clip(wa / np.maximum(ao - ai, 1e-3), .75, 1.35)
        k = np.clip((warm - .5) / .4, 0, 1) * np.clip((1.25 - P[:, 2]) / .06, 0, 1) * np.clip((P[:, 2] - .955) / .04, 0, 1)
        c_ = np.interp(P[:, 2], az, cc); r_ = np.interp(P[:, 2], az, r)
        P[:, 0] += k * sx * ((a_ - c_) * (r_ - 1)); cy = np.interp(P[:, 2], [.96, 1.148, 1.36], [-.026, -.0045, -.008]); P[:, 1] += k * (P[:, 1] - cy) * (r_ - 1)
    # plain mannequin surface: relax everything but hands and feet, strongest on the chest
    g = json.load(open(HERE + "/data/mh_groups.json")); nip = np.zeros(N)
    for sg in (-1, 1):
        q = [i for i in g["nippleTip"] if P[i, 0] * sg > 0]; c = P[q].mean(0); r = np.linalg.norm(P - c, axis=1)
        nip = np.maximum(nip, np.clip((.030 - r) / .006, 0, 1) * (P[:, 1] < -.03))
    P = smooth(P, M, deg, nip, 1600)
    navel = np.exp(-(P[:, 0] / .018) ** 2 - ((P[:, 2] - 1.125) / .022) ** 2) * (P[:, 1] < -.05); P = smooth(P, M, deg, navel, 40)
    P = smooth(P, M, deg, np.where((whand > .2) | (wfoot > .3) | (whead > .5), 0, .45), 6, taubin=True)
    w = smo((P[:, 2] - 1.185) / .06) * smo((1.446 - P[:, 2]) / .012) * (whead < .6) * (whand < .05)
    P = sdf_project(P, w, M, deg)
    elb = np.exp(-((P[:, 2] - 1.185) / .045) ** 2) * np.clip(warm * 1.5, 0, 1); P = smooth(P, M, deg, elb, 22)
    wst = np.exp(-((P[:, 2] - 1.200) / .030) ** 2) * (warm < .3); P = smooth(P, M, deg, wst, 30)
    lr = [sum(W[:, i] for i, k in enumerate(n) if k.startswith(("thigh", "calf", "foot", "ball")) and k.endswith(e)) for e in ("_l", "_r")]; side = np.sign(lr[0] - lr[1]) * (np.maximum(*lr) > .25); side = side * np.sign((side * P[:, 0]).sum())
    if stage > 8:
        P = to_art(P, F, warm, whead, whand, wfoot, M, deg, side)
        for _ in range(2): P = plain_front(P, F, warm, whead)
        P = plain_front(to_art(P, F, warm, whead, whand, wfoot, M, deg, side, True), F, warm, whead, .019)          # back to the silhouette, plain surface last
    P = hand_pose(P); P = smooth(P, M, deg, np.clip(whand * 1.6 - .5, 0, 1) * .8, 7, taubin=True)
    # exact mirror symmetry
    t = cKDTree(P * np.array([1, 1, 1])); d_, m_ = t.query(P * np.array([-1, 1, 1]))
    good = d_ < .004; Pm = P.copy(); Pm[good] = .5 * (P[good] + P[m_[good]] * np.array([-1, 1, 1])); P = Pm
    return P, F, dict(warm=warm, whead=whead, whand=whand, wfoot=wfoot, M=M, deg=deg)


def trimmed(P, F, info):
    """Drop the head above the choker line and weld the neck to the head surface."""
    import yx_head_surface as HS
    CH = 1.4607; zcut = CH - .0275
    keep_v = P[:, 2] < zcut + .004
    Fk = [f for f in F if all(keep_v[i] for i in f)]
    used = np.zeros(len(P), bool); used[[i for f in Fk for i in f]] = True
    # neck ring blending towards the head sculpt surface
    ph = np.linspace(0, 180, 181); L = []
    for t in np.linspace(HS.ROW["neck2"], 1.0, 24):
        q = HS.surface(ph, np.full_like(ph, t)); L.append(q)
    L = np.array(L).reshape(-1, 3) * 1e-3 + np.array([0, 0, CH])
    L = np.vstack([L, L * np.array([-1, 1, 1])]); tr = cKDTree(L); near = (np.abs(P[:, 0]) < .06) & (P[:, 2] > CH - .075) & used
    d, i = tr.query(P[near], k=6); w = 1 / np.maximum(d, 1e-5); w /= w.sum(1, keepdims=True); tg = (L[i] * w[..., None]).sum(1)
    k = np.clip((P[near][:, 2] - (CH - .062)) / .030, 0, 1); k = k * k * (3 - 2 * k)
    P = P.copy(); P[near] += (tg - P[near]) * k[:, None]
    cnt = {}
    for f in Fk:
        for a in range(len(f)): e = (f[a], f[(a + 1) % len(f)]); cnt[tuple(sorted(e))] = cnt.get(tuple(sorted(e)), 0) + 1
    bd = sorted({v for e, c in cnt.items() if c == 1 for v in e})
    # top border exactly on the ring of the head
    ring = HS.surface(np.linspace(-180, 180, 721), np.full(721, HS.ROW["neck2"])) * 1e-3 + np.array([0, 0, CH])
    az = np.arctan2(ring[:, 0], -(ring[:, 1] - .004)); o = np.argsort(az)
    for v in bd:
        if P[v, 2] > CH - .06 and abs(P[v, 0]) < .06:
            a = np.arctan2(P[v, 0], -(P[v, 1] - .004)); P[v] = [np.interp(a, az[o], ring[o, j]) for j in range(3)]
    # even out the neck between the weld and the collar bones: no pleats at the seam
    E = np.array(sorted({tuple(sorted((f[a], f[(a + 1) % len(f)]))) for f in Fk for a in range(len(f))})); m = np.zeros(len(P)); z = P[:, 2] - CH; m[used] = (np.clip((z[used] + .098) / .030, 0, 1) * (np.hypot(P[used][:, 0], P[used][:, 1] - .01) < .085)); m[[v for v in bd if P[v, 2] > CH - .06]] = 0; deg = np.maximum(np.bincount(E.ravel(), minlength=len(P)), 1)[:, None]
    for it in range(8):
        S = np.zeros_like(P); np.add.at(S, E[:, 0], P[E[:, 1]]); np.add.at(S, E[:, 1], P[E[:, 0]]); P = P + (S / deg - P) * m[:, None] * (.55 if it % 2 == 0 else -.30)
    idx = -np.ones(len(P), int); vs = np.where(used)[0]; idx[vs] = np.arange(len(vs))
    return P[vs], [[int(idx[i]) for i in f] for f in Fk], vs


def uvs(F_keep_mask=None):
    return np.load(HERE + "/data/mh_uv.npz")["uv"]


if __name__ == "__main__":
    import time; t = time.time(); P, F, I = build(); print("body", P.min(0), P.max(0), time.time() - t)
    V, F2, vs = trimmed(P, F, I); print(len(V), len(F2), V[:, 2].max())
