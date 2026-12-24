# -*- coding: utf-8 -*-
"""银星 head topology: a quad cage in the (phi, t) parameter plane of the sculpt surface.

Concentric loops around the eyes (48 verts) and mouth (40 verts), a dedicated edge loop
along the jaw line, relaxed with a tangential Laplacian and evaluated on S(phi, t),
so the silhouette of the reference is kept exactly whatever the density.
"""
import numpy as np
import yx_head_surface as H

# ----------------------------------------------------------------- eye and mouth curves (mm)
EYE_X = 35.8            # iris centre, lateral
IRIS_R = 11.4
IRIS_Z = 81.3
PUPIL_Z = 79.4
_k = 1.0
_UP = [(-18.6, 74.9), (-17.9, 76.8), (-16.2, 79.0), (-13.4, 81.3), (-10.0, 83.3), (-6.2, 84.8), (-2.0, 85.6), (2.2, 85.75),
       (6.4, 85.2), (10.4, 84.1), (13.9, 82.5), (16.7, 80.5), (18.5, 78.6), (19.2, 77.0)]                       # peak over the iris, then a long droop to the outer corner
_LO = [(19.2, 77.0), (18.5, 75.2), (16.6, 73.4), (13.5, 71.8), (9.5, 70.7), (5.0, 70.1), (0.6, 69.95), (-4.2, 70.1),
       (-8.8, 70.55), (-13.0, 71.3), (-16.2, 72.4), (-18.0, 73.6), (-18.6, 74.9)]


def _resample(P, n):
    from scipy.interpolate import CubicSpline
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** 0.5)]
    q = CubicSpline(d, P)(np.linspace(0, d[-1], 600))
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, q[:, i]) for i in range(2)], 1)


_U = _resample(_UP, 501); _L = _resample(_LO, 501)


def eye_curve(s):
    """s in [0,1): 0 inner canthus, .5 outer canthus, upper lid first. -> (x, z) mm, her left eye."""
    s = np.mod(np.atleast_1d(np.asarray(s, float)), 1.0)
    out = np.empty((len(s), 2))
    a = s <= 0.5
    for m, C, u in ((a, _U, s * 2), (~a, _L, s * 2 - 1)):
        for i in range(2):
            out[m, i] = np.interp(u[m] * 500, np.arange(501), C[:, i])
    out[:, 0] = EYE_X + out[:, 0] * _k
    return out


MOUTH_HW = 7.0


def mouth_curve(s):
    """half mouth, s 0 upper centre, .5 corner, 1 lower centre -> (x, z)."""
    s = np.atleast_1d(np.asarray(s, float))
    u = np.where(s < 0.5, s * 2, (1 - s) * 2)
    x = MOUTH_HW * np.sin(np.clip(u, 0, 1) * np.pi / 2)
    zc = 30.0 + 0.10 * np.cos(u * np.pi) - 0.30 * u ** 6      # almost straight, corners a touch down
    gap = 0.05 * (1 - u ** 3)
    return np.stack([x, zc + np.where(s < 0.5, gap, -gap)], 1)


# ----------------------------------------------------------------- cage
NC = 20          # columns 0 .. NC (centre front .. centre back)
E_C0, E_C1 = 2, 10
E_R0, E_R1 = 7, 11
M_C1 = 4
M_R0, M_R1 = 14, 16
R_JAW = 19
NR = 24          # rows 0 .. NR
A_C0, A_C1 = 12, 13      # ear root block, 12 coarse / 24 fine boundary vertices
A_R0, A_R1 = 11, 16
# ear root outline seen from the side (y, z) in mm, front bottom -> up -> back -> down
EAR_ROOT = np.array([(9.0, 45.5), (10.0, 52.5), (11.5, 59.5), (13.5, 66.5), (16.5, 73.0), (20.5, 77.0),
                     (25.0, 74.5), (25.5, 68.0), (24.0, 61.5), (21.5, 55.0), (18.0, 49.0), (13.5, 44.5)])


def ear_curve(s):
    s = np.mod(np.atleast_1d(np.asarray(s, float)), 1.0) * len(EAR_ROOT)
    from scipy.interpolate import CubicSpline
    n = len(EAR_ROOT)
    cs = CubicSpline(np.arange(n + 1), np.vstack([EAR_ROOT, EAR_ROOT[:1]]), bc_type="periodic")
    return cs(s)


def side_to_param(y, z):
    ph = np.linspace(70, 130, 121); tt = np.linspace(H.ROW["eye"] - 0.08, H.ROW["jaw"], 240)
    PP, TT = np.meshgrid(ph, tt, indexing="ij"); G = H.surface(PP.ravel(), TT.ravel())
    from scipy.spatial import cKDTree
    d, i = cKDTree(G[:, 1:]).query(np.stack([y, z], 1), k=4)
    w = 1 / np.maximum(d, 1e-6); w /= w.sum(1, keepdims=True)
    return (PP.ravel()[i] * w).sum(1), (TT.ravel()[i] * w).sum(1)


def split_local(V, F, kind, aux, x, z0, z1):
    """Splits the quads inside a front view box into four; their neighbours only receive the extra edge points."""
    P = H.surface(V[:, 0], V[:, 1]); ok = (np.abs(P[:, 0]) < x) & (P[:, 2] > z0) & (P[:, 2] < z1) & (P[:, 1] < -55); sel = [len(f) == 4 and ok[f].all() for f in F]; V2, k2, a2, em = [tuple(v) for v in V], list(kind), list(aux), {}
    def new(p, k): V2.append(tuple(p)); k2.append(k); a2.append(0.0); return len(V2) - 1
    for f, s in zip(F, sel):
        for i in range(4 if s else 0):
            a, b = f[i], f[(i + 1) % 4]; e = (min(a, b), max(a, b))
            if e not in em: em[e] = new((V[a] + V[b]) / 2, 1 if V[a][0] == 0 == V[b][0] else 0)
    out = []
    for f, s in zip(F, sel):
        n = len(f); m = [em.get((min(f[i], f[(i + 1) % n]), max(f[i], f[(i + 1) % n]))) for i in range(n)]
        if s: c = new(V[f].mean(0), 0); out += [[f[i], m[i], c, m[i - 1]] for i in range(4)]
        else: out.append([v for i in range(n) for v in ((f[i], m[i]) if m[i] is not None else (f[i],))])
    return np.array(V2, float), out, np.array(k2), np.array(a2)


def build(levels=1, relax=260, verbose=False):
    ROW = H.ROW
    # initial column phi at three reference levels and initial rows
    col_eye = np.array([0, 3.8, 8.2, 14.5, 21, 28, 35, 42.5, 50, 58, 68, 78, 88, 98, 109, 121, 133, 145, 157, 168.5, 180])
    assert len(col_eye) == NC + 1
    zc = {0: None}
    # centre line heights for the rows on the face
    z_front = {7: 97, 8: 88, 9: 79, 10: 71, 11: 64.6, 12: 58.4, 13: 50.5, 14: 42.3, 15: 30, 16: 20.0, 17: 11.5, 18: 4.0}
    t_center = np.zeros(NR + 1)
    tt = np.linspace(ROW["f1"], ROW["jaw"], 4000)
    zt = H.surface(np.zeros_like(tt), tt)[:, 2]
    for r, z in z_front.items():
        t_center[r] = np.interp(-z, -zt, tt)
    t_center[0] = 0.0
    top = np.linspace(0, t_center[7], 8); t_center[:8] = top
    t_center[19] = ROW["jaw"]; t_center[20] = ROW["under"]; t_center[21] = ROW["neck0"]
    t_center[22] = 0.5 * (ROW["neck0"] + ROW["neck1"]) + 0.004; t_center[23] = ROW["neck1"] + 0.012; t_center[24] = ROW["neck2"]
    # side rows: evenly spread between the brow and the jaw
    t_side = t_center.copy()
    a, b = 7, 19
    t_side[a:b + 1] = np.linspace(t_center[a], t_center[b], b - a + 1)
    idx = -np.ones((NC + 1, NR + 1), int)
    V = []; kind = []; aux = []
    FREE, CENT, BACK, POLE, JAW, BOT, EYE, MOUTH, FIX, EAR = range(10)

    def add(phi, t, k=FREE, x=0.0):
        V.append((phi, t)); kind.append(k); aux.append(x); return len(V) - 1

    pole = add(0, 0.0, POLE)
    for c in range(NC + 1):
        for r in range(NR + 1):
            if r == 0:
                idx[c, r] = pole; continue
            if E_C0 < c < E_C1 and E_R0 < r < E_R1: continue
            if c < M_C1 and M_R0 < r < M_R1: continue
            w = np.clip(col_eye[c] / 60.0, 0, 1)
            t = t_center[r] * (1 - w) + t_side[r] * w
            k = FREE
            if c == 0: k = CENT if r not in (12, 13, 14, 16, 17) else FIX
            elif c == NC: k = BACK
            if r == R_JAW and k == FREE: k = JAW
            if r == R_JAW and c in (0, NC): k = FIX
            if r == NR: k = BOT if 0 < c < NC else FIX
            idx[c, r] = add(col_eye[c], t, k)
    F = []
    for c in range(NC):
        for r in range(NR):
            if E_C0 <= c < E_C1 and E_R0 <= r < E_R1: continue
            if c < M_C1 and M_R0 <= r < M_R1: continue
            if A_C0 <= c < A_C1 and A_R0 <= r < A_R1: continue
            q = [idx[c, r], idx[c + 1, r], idx[c + 1, r + 1], idx[c, r + 1]]
            if r == 0: q = [pole, idx[c + 1, 1], idx[c, 1]]
            F.append(q)
    # ---- eye rings. perimeter order: inner side middle -> up -> top -> down outer side -> bottom -> back
    rm = (E_R0 + E_R1) // 2
    ring = [(E_C0, r) for r in range(rm, E_R0, -1)] + [(c, E_R0) for c in range(E_C0, E_C1)] + \
           [(E_C1, r) for r in range(E_R0, E_R1)] + [(c, E_R1) for c in range(E_C1, E_C0, -1)] + \
           [(E_C0, r) for r in range(E_R1, rm, -1)]
    n = len(ring); assert n == 2 * (E_C1 - E_C0 + E_R1 - E_R0)
    r0 = [idx[c, r] for c, r in ring]
    s = np.arange(n) / n
    # slightly denser at the canthi
    C = eye_curve(s); ph, tq = H.front_to_param(C[:, 0], C[:, 1])
    eye_loops = [r0]; K = 3
    for k in range(1, K + 1):
        f = [0, 0.42, 0.76, 1.0][k]; L = []
        for i in range(n):
            p0 = np.array(V[r0[i]]); p1 = np.array([ph[i], tq[i]])
            q = p0 * (1 - f) + p1 * f
            L.append(add(q[0], q[1], EYE if k == K else FREE, s[i]))
        pv = eye_loops[-1]
        for i in range(n):
            j = (i + 1) % n
            F.append([pv[i], pv[j], L[j], L[i]])
        eye_loops.append(L)
    # ---- mouth rings (half loop, open at the centre line)
    ring = [(c, M_R0) for c in range(0, M_C1)] + [(M_C1, r) for r in range(M_R0, M_R1)] + [(c, M_R1) for c in range(M_C1, -1, -1)]
    m = len(ring); r0 = [idx[c, r] for c, r in ring]
    s = np.arange(m) / (m - 1)
    C = mouth_curve(s); ph, tq = H.front_to_param(C[:, 0], C[:, 1])
    mouth_loops = [r0]; K = 3
    for k in range(1, K + 1):
        f = [0, 0.4, 0.75, 1.0][k]; L = []
        for i in range(m):
            p0 = np.array(V[r0[i]]); p1 = np.array([ph[i], tq[i]])
            q = p0 * (1 - f) + p1 * f
            kd = MOUTH if k == K else (CENT if i in (0, m - 1) else FREE)
            L.append(add(q[0], q[1], kd, s[i]))
        pv = mouth_loops[-1]
        for i in range(m - 1):
            F.append([pv[i], pv[i + 1], L[i + 1], L[i]])
        mouth_loops.append(L)
    # ---- ear root: front column bottom -> top, then back column top -> bottom
    ring = [(A_C0, r) for r in range(A_R1, A_R0 - 1, -1)] + [(A_C1, r) for r in range(A_R0, A_R1 + 1)]
    for i, (c, r) in enumerate(ring):
        kind[idx[c, r]] = EAR; aux[idx[c, r]] = i / len(ring)
    ear_loop = [idx[c, r] for c, r in ring]
    V = np.array(V, float); kind = np.array(kind); aux = np.array(aux)
    # rows above / below the jaw edge may never cross it
    side = np.zeros(len(V))
    for c in range(NC + 1):
        for r in range(NR + 1):
            if idx[c, r] >= 0: side[idx[c, r]] = np.sign(r - R_JAW)
    side[len(V) - (len(V) - (idx.max() + 1)):] = -1

    def constrain(V, kind, aux):
        V[kind == CENT, 0] = 0; V[kind == BACK, 0] = 180
        V[kind == JAW, 1] = ROW["jaw"]; V[kind == BOT, 1] = ROW["neck2"]
        e = kind == EYE
        if e.any():
            C = eye_curve(aux[e]); a, b = H.front_to_param(C[:, 0], C[:, 1]); V[e, 0] = a; V[e, 1] = b
        q = kind == EAR
        if q.any():
            C = ear_curve(aux[q]); a, b = side_to_param(C[:, 0], C[:, 1]); V[q, 0] = a; V[q, 1] = b
        q = kind == MOUTH
        if q.any():
            C = mouth_curve(aux[q]); a, b = H.front_to_param(C[:, 0], C[:, 1]); V[q, 0] = a; V[q, 1] = b
        return V

    def relax_mesh(V, F, kind, aux, side, it, lam=0.5):
        V = constrain(V.copy(), kind, aux)
        E = set()
        for f in F:
            for i in range(len(f)):
                a, b = f[i], f[(i + 1) % len(f)]
                E.add((min(a, b), max(a, b)))
        E = np.array(sorted(E))
        N = len(V)
        free = (kind == FREE); cent = (kind == CENT) | (kind == BACK); jaw = (kind == JAW) | (kind == BOT)
        mov = free | cent | jaw
        deg = np.bincount(E.ravel(), minlength=N).astype(float)
        # the rings around the eye must stay outside the drawn contour, otherwise faces fold over the eye white at the pointed corners
        hop = np.where(kind == EYE, 0, 99)
        for _ in range(3): np.minimum.at(hop, E[:, 0], hop[E[:, 1]] + 1); np.minimum.at(hop, E[:, 1], hop[E[:, 0]] + 1)
        rim = np.flatnonzero(free & (hop <= 3)); step = 2.2 if (kind == EYE).sum() < 40 else 1.15; room = step * (.7 + .3 * hop[rim])
        cs = eye_curve(np.arange(480) / 480); tg = np.roll(cs, -4, 0) - np.roll(cs, 4, 0); cn = np.stack([tg[:, 1], -tg[:, 0]], 1); cn /= np.linalg.norm(cn, axis=1)[:, None]; cn *= np.sign((cn * (cs - [EYE_X, 77.8])).sum(1))[:, None]
        pr = np.array([(a, b) if kind[a] == EYE else (b, a) for a, b in E if (kind[a] == EYE) != (kind[b] == EYE)]); pr = pr[free[pr[:, 1]]]; sc = aux[pr[:, 0]]          # lid vertex, its neighbour outside
        e0, e1 = eye_curve(sc - .012), eye_curve(sc + .012); en = np.stack([(e1 - e0)[:, 1], -(e1 - e0)[:, 0]], 1); en /= np.linalg.norm(en, axis=1)[:, None]; en *= np.sign((en * (eye_curve(sc) - [EYE_X, 77.8])).sum(1))[:, None]
        goal = eye_curve(sc) + en * step * 1.15; pull = .45 * np.exp(-(np.minimum.reduce([np.abs(sc), np.abs(sc - 1), np.abs(sc - .5)]) / .055) ** 2)
        for k in range(it):
            P = H.surface(V[:, 0], V[:, 1])
            S = np.zeros((N, 3))
            np.add.at(S, E[:, 0], P[E[:, 1]]); np.add.at(S, E[:, 1], P[E[:, 0]])
            # mirrored neighbours for the centre line
            A = S / deg[:, None]
            D = (A - P)
            e1, e2 = 0.2, 0.002
            Jp = (H.surface(np.clip(V[:, 0] + e1, 0, 180.2), V[:, 1]) - P) / e1
            Jt = (H.surface(V[:, 0], V[:, 1] + e2) - P) / e2
            a = (Jp * Jp).sum(1) + 1e-6; b = (Jp * Jt).sum(1); d = (Jt * Jt).sum(1) + 1e-6
            r1 = (Jp * D).sum(1); r2 = (Jt * D).sum(1)
            det = a * d - b * b; det = np.maximum(det, 1e-6)
            dp = (d * r1 - b * r2) / det; dt = (a * r2 - b * r1) / det
            dp = np.clip(dp, -3, 3); dt = np.clip(dt, -0.02, 0.02)
            V[free, 0] += lam * dp[free]; V[free, 1] += lam * dt[free]
            V[cent, 1] += lam * (r2 / d)[cent]
            V[jaw, 0] += lam * np.clip((r1 / a), -3, 3)[jaw]
            xz = H.surface(V[rim, 0], V[rim, 1])[:, [0, 2]]; j = np.argmin(((xz[:, None] - cs[None]) ** 2).sum(-1), 1); need = np.maximum(room - ((xz - cs[j]) * cn[j]).sum(1), 0) * .5; g = cn[j] * need[:, None]
            jp, jt = Jp[rim][:, [0, 2]], Jt[rim][:, [0, 2]]; dd = jp[:, 0] * jt[:, 1] - jp[:, 1] * jt[:, 0]; dd = np.where(np.abs(dd) < 1e-3, 1e-3, dd); V[rim, 0] += np.clip((g[:, 0] * jt[:, 1] - g[:, 1] * jt[:, 0]) / dd, -3, 3); V[rim, 1] += np.clip((jp[:, 0] * g[:, 1] - jp[:, 1] * g[:, 0]) / dd, -.02, .02)
            q = pr[:, 1]; g = (goal - H.surface(V[q, 0], V[q, 1])[:, [0, 2]]) * pull[:, None]; jp, jt = Jp[q][:, [0, 2]], Jt[q][:, [0, 2]]; dd = jp[:, 0] * jt[:, 1] - jp[:, 1] * jt[:, 0]; dd = np.where(np.abs(dd) < 1e-3, 1e-3, dd)          # even fan at the corners
            V[q, 0] += np.clip((g[:, 0] * jt[:, 1] - g[:, 1] * jt[:, 0]) / dd, -3, 3); V[q, 1] += np.clip((jp[:, 0] * g[:, 1] - jp[:, 1] * g[:, 0]) / dd, -.02, .02)
            V[:, 0] = np.clip(V[:, 0], 0, 180); V[:, 1] = np.clip(V[:, 1], 0, 1)
            gap = 0.010
            V[side < 0, 1] = np.minimum(V[side < 0, 1], ROW["jaw"] - gap); V[side > 0, 1] = np.maximum(V[side > 0, 1], ROW["jaw"] + gap)
        return V

    V = relax_mesh(V, F, kind, aux, side, relax)
    loops = {"eye": eye_loops, "mouth": mouth_loops, "ear": [ear_loop]}
    for lv in range(levels):
        # topological subdivision in parameter space
        V2 = [tuple(v) for v in V]; k2 = list(kind); a2 = list(aux); s2 = list(side); em = {}

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key in em: return em[key]
            va, vb = V[a], V[b]; ka, kb = kind[a], kind[b]
            p = 0.5 * (va + vb)
            if ka == POLE: p = np.array([vb[0], 0.5 * (va[1] + vb[1])])
            if kb == POLE: p = np.array([va[0], 0.5 * (va[1] + vb[1])])
            kd = FREE; ax = 0.0
            C1 = (CENT, FIX, MOUTH, POLE)
            if ka == EYE and kb == EYE:
                kd = EYE; d = aux[b] - aux[a]; d -= round(d); ax = (aux[a] + 0.5 * d) % 1.0
            elif ka == EAR and kb == EAR:
                kd = EAR; d = aux[b] - aux[a]; d -= round(d); ax = (aux[a] + 0.5 * d) % 1.0
            elif ka == MOUTH and kb == MOUTH:
                kd = MOUTH; ax = 0.5 * (aux[a] + aux[b])
            elif va[0] == 0 and vb[0] == 0 and POLE not in (ka, kb): kd = CENT
            elif POLE in (ka, kb) and p[0] == 0: kd = CENT
            elif p[0] == 180: kd = BACK
            elif abs(va[1] - ROW["jaw"]) < 1e-9 and abs(vb[1] - ROW["jaw"]) < 1e-9: kd = JAW
            elif abs(va[1] - ROW["neck2"]) < 1e-9 and abs(vb[1] - ROW["neck2"]) < 1e-9: kd = BOT
            V2.append(tuple(p)); k2.append(kd); a2.append(ax); s2.append(np.sign(side[a] + side[b])); em[key] = len(V2) - 1
            return em[key]
        F2 = []
        for f in F:
            if len(f) == 4:
                m1 = [mid(f[i], f[(i + 1) % 4]) for i in range(4)]
                V2.append(tuple(V[f].mean(0))); k2.append(FREE); a2.append(0.0); s2.append(np.sign(side[f].sum())); c = len(V2) - 1
                for i in range(4): F2.append([f[i], m1[i], c, m1[i - 1]])
            else:                                       # pole triangles
                p, x, y = f
                a = mid(p, x); b = mid(x, y); c = mid(y, p)
                V2.append(((V[x][0] + V[y][0]) / 2, V[x][1] * 0.5)); k2.append(FREE); a2.append(0.0); s2.append(-1.0); d = len(V2) - 1
                F2 += [[p, a, d], [p, d, c], [a, x, b, d], [c, d, b, y]]
        def sub(L, closed):
            out = []
            for i in range(len(L) if closed else len(L) - 1):
                a, b = L[i], L[(i + 1) % len(L)]
                out += [a, em[(min(a, b), max(a, b))]]
            if not closed: out.append(L[-1])
            return out
        loops = {"eye": [sub(L, True) for L in loops["eye"]], "mouth": [sub(L, False) for L in loops["mouth"]],
                 "ear": [sub(L, True) for L in loops["ear"]]}
        V = np.array(V2, float); kind = np.array(k2); aux = np.array(a2); side = np.array(s2); F = F2
        V = relax_mesh(V, F, kind, aux, side, 40, 0.35) if lv == 0 else constrain(V, kind, aux)
    if levels > 1:                           # the bridge and the tip of the nose turn within a few millimetres: two local splits keep the contour line round
        for x_, z0, z1 in ((15, 42, 74), (7.5, 52, 71)): V, F, kind, aux = split_local(V, F, kind, aux, x_, z0, z1)
    P = H.surface(V[:, 0], V[:, 1])
    F = [f[::-1] for f in F]                 # outward normals
    return dict(param=V, co=P, faces=F, kind=kind, aux=aux, loops=loops,
                kinds=dict(FREE=FREE, CENT=CENT, BACK=BACK, POLE=POLE, JAW=JAW, BOT=BOT, EYE=EYE, MOUTH=MOUTH, FIX=FIX, EAR=EAR))
