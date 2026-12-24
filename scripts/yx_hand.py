# -*- coding: utf-8 -*-
"""银星 - the hands, modelled on their own.  Pure numpy, no Blender needed.

A hand is described in its own frame in millimetres: L along the hand from the wrist to the finger tips, R towards the thumb, D out of the
back of the hand.  It is built flat with slightly spread fingers (quad cage: 20 columns around the palm, 8 around each finger, diamonds in the
webs), split once, laid onto a smooth body of ellipses and capsules (knuckle ridge, ball of the thumb, finger pads) and then bent into the
relaxed pose of the art book with its own joints and weights.  graft() cuts the old hand off the body at the lower arm, lofts the lower arm to
its full length and joins everything to one closed skin.  Right hand = mirror image."""
import numpy as np
from scipy.interpolate import PchipInterpolator as Pc

FINGERS = ("Index", "Middle", "Ring", "Little"); ALL = ("Thumb",) + FINGERS
#          joint at the knuckle (L, R, D), spread while modelling (degrees, + to the thumb), lengths of the three bones, thickness
SHAPE = {"Index": ((63.0, 17.6, .8), 6.5, (35, 22.5, 18.5), .97), "Middle": ((65.5, 5.4, 2.2), 1.2, (38.5, 25.5, 19.5), 1.0), "Ring": ((62.0, -6.6, 1.2), -5.0, (35.5, 24, 19), .95), "Little": ((55.0, -17.2, -1.4), -12.0, (27.5, 18.5, 16.5), .84)}
THUMB = np.array([(8.0, 10.5, -5.0), (43.0, 24.0, -14.5), (71.5, 28.0, -20.0), (95.5, 26.0, -23.0)]); THUMB_NAIL = np.array([.10, .90, .42])
#          rest pose: sideways angle, bend at the three joints (degrees)
REST = {"Index": (-.6, 27, 13, 6), "Middle": (-.4, 31, 18, 9), "Ring": (.2, 35, 23, 12), "Little": (-.6, 38, 28, 14)}
#          profile along a finger: position in bone lengths, half width, height of the back, height of the pad (mm)
PROF = [(0, 6.7, 6.6, 6.2), (.40, 6.05, 5.6, 6.1), (.78, 5.75, 5.35, 5.5), (1.0, 6.0, 5.95, 5.2), (1.22, 5.55, 5.15, 5.3), (1.6, 5.2, 4.75, 5.25), (2.0, 5.15, 4.75, 4.6), (2.28, 4.9, 4.25, 4.85), (2.6, 4.45, 3.75, 4.6), (2.80, 3.6, 3.1, 3.7), (2.88, 2.55, 2.3, 2.6), (3.0, .5, .5, .5)]
PROF_T = [(0, 9.5, 8.5, 9.0), (.5, 8.4, 7.4, 8.4), (1.0, 7.3, 6.9, 6.7), (1.4, 6.5, 5.8, 6.1), (1.75, 6.3, 5.7, 5.6), (2.0, 6.6, 6.0, 5.4), (2.35, 6.5, 4.9, 6.0), (2.62, 5.7, 4.2, 5.5), (2.80, 4.6, 3.4, 4.4), (2.88, 3.3, 2.6, 3.2), (3.0, .6, .5, .6)]
#          the hand on the arm: wrist (m, her left), direction of the hand, turn of the back of the hand to the front (degrees)
WRIST = np.array([.2240, -.0100, .9530]); AXIS = np.array([.395, -.030, -.918]); TURN = 16.0
S8 = np.arange(8) * np.pi / 4


def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def st(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def rot(ax, deg):
    a = np.radians(deg); x, y, z = unit(ax); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


# ------------------------------------------------------------------ joints and local frames of the flat hand
def flat(f):
    """-> joints (4, 3), frames per bone (3, 3, 3): rows direction, side (towards the thumb), back."""
    if f == "Thumb":
        J = THUMB; d = unit(np.diff(J, axis=0)); n = unit(THUMB_NAIL - (d @ THUMB_NAIL)[:, None] * d); return J, np.stack([d, np.cross(n, d), n], 1)
    o, a, l, _ = SHAPE[f]; a = np.radians(a); d = np.array([np.cos(a), np.sin(a), 0]); J = np.array(o) + np.r_[0, np.cumsum(l)][:, None] * d; return J, np.repeat(np.array([[d, [-np.sin(a), np.cos(a), 0], [0, 0, 1]]]), 3, 0)


def scale(f): return 1.0 if f == "Thumb" else SHAPE[f][3]


def profile(f, u):
    """half width, back, pad at the position u (bone units 0 .. 3)"""
    A = np.array(PROF_T if f == "Thumb" else PROF); return [Pc(A[:, 0], A[:, k])(np.clip(u, 0, 3)) * scale(f) for k in (1, 2, 3)]


def locate(f, P):
    """Position of points against a finger: u along the bones, side and height over the axis (mm)."""
    J, B = flat(f); L = np.linalg.norm(np.diff(J, axis=0), axis=1); best = np.full(len(P), 1e9); u, s, h = np.zeros((3, len(P)))
    for i in range(3):
        q = P - J[i]; t = q @ B[i, 0] / L[i]; tc = np.clip(t, -9 if i == 0 else 0, 9 if i == 2 else 1); r = q - (tc * L[i])[:, None] * B[i, 0]; d = np.linalg.norm(r, axis=1); m = d < best - 1e-9; best = np.where(m, d, best); u = np.where(m, i + tc, u); s = np.where(m, r @ B[i, 1], s); h = np.where(m, r @ B[i, 2], h)
    if f == "Thumb":                                                             # rounded bends instead of polygon corners
        for i in (1, 2):
            k = st(.22, 0, np.abs(u - i)); q = P - J[i]; a, b = q @ B[i - 1, 1], q @ B[i, 1]; c, d = q @ B[i - 1, 2], q @ B[i, 2]; s = s * (1 - k) + .5 * (a + b) * k; h = h * (1 - k) + .5 * (c + d) * k
    return u, s, h


def on_finger(f, u, th, grow=0.0):
    """Surface point: angle th from the back of the finger over the thumb side."""
    J, B = flat(f); L = np.linalg.norm(np.diff(J, axis=0), axis=1); i = np.clip(np.floor(u).astype(int), 0, 2); w, b, p = profile(f, u); c, s = np.cos(th), np.sin(th); D, S, N = B[i, 0], B[i, 1], B[i, 2]
    if f == "Thumb":
        for j in (1, 2): k = (.5 * st(.25, 0, np.abs(u - j)))[:, None]; o = np.where(u < j, j, j - 1); S = unit(S * (1 - k) + B[o, 1] * k); N = unit(N * (1 - k) + B[o, 2] * k)
    e = lambda x: np.sign(x) * np.abs(x) ** .92; return J[i] + ((u - i) * L[i])[:, None] * D + (e(s) * (w + grow))[:, None] * S + (e(c) * (np.where(c > 0, b, p) + grow))[:, None] * N


# ------------------------------------------------------------------ smooth body of the hand
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def tube(P, a, b, ra, rb):
    """Capsule with elliptic section: ra, rb = (half width, back, palm side) at both ends."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; l = np.linalg.norm(d); d = d / l; n = unit(np.array([0, 0, 1.0]) - d[2] * d); s = np.cross(n, d); q = P - a; t = np.clip(q @ d / l, 0, 1); r = q - (t * l)[:, None] * d; ra, rb = np.array(ra, float), np.array(rb, float); R = ra + (rb - ra) * t[:, None]
    x, y, z = r @ s, r @ n, r @ d; v = np.where(y > 0, R[:, 1], R[:, 2]); m = np.minimum(R[:, 0], v); k = np.sqrt((x / R[:, 0]) ** 2 + (y / v) ** 2 + (z / m) ** 2); g = np.sqrt((x / R[:, 0] ** 2) ** 2 + (y / v ** 2) ** 2 + (z / m ** 2) ** 2) + 1e-9; return k * (k - 1) / np.maximum(g, 1e-6)


def ball(P, c, r, ax=None):
    q = P - np.array(c, float); r = np.array(r, float); q = q if ax is None else q @ np.array(ax).T; k = np.linalg.norm(q / r, axis=1); g = np.linalg.norm(q / r ** 2, axis=1); return k * (k - 1) / np.maximum(g, 1e-6)


def finger_field(f, P):
    u, s, h = locate(f, P); J, _ = flat(f); L = np.linalg.norm(np.diff(J, axis=0), axis=1); w, b, p = profile(f, u); v = np.where(h > 0, b, p); k = np.sqrt((s / w) ** 2 + (h / v) ** 2); g = np.sqrt((s / w ** 2) ** 2 + (h / v ** 2) ** 2) + 1e-9; d = k * (k - 1) / g; a = np.where(u < 0, -u * L[0], 0); return np.where(u < 0, np.hypot(np.maximum(d, 0), a) + np.minimum(d, 0) * (a < 1e-6), d)


def field(P):
    """Signed distance (mm, approximate) to the flat hand."""
    F = None
    for f in FINGERS: d = finger_field(f, P); F = d if F is None else smin(F, d, 2.6)
    M = None
    for f, r0 in zip(FINGERS, (9.0, 4.0, -3.5, -9.5)):                            # metacarpals: slightly arched back
        o = np.array(SHAPE[f][0]); k = scale(f); d = tube(P, (6, r0, -.5), o + [-2, 0, -.5], (6.6, 8.2, 8.6), (6.5 * k, 6.7 * k, 7.0 * k)); M = d if M is None else smin(M, d, 7.0)
    M = smin(M, tube(P, (-30, 0, 0), (9, .4, -.3), (17.6, 12.6, 12.6), (17.4, 10.6, 11.2)), 8.0)                                 # wrist
    M = smin(M, ball(P, (33, -14.0, -6.0), (24, 8.5, 8.0)), 6.0)                 # heel of the hand
    T = tube(P, THUMB[0], THUMB[1], (8.8, 8.0, 8.0), (7.2, 7.4, 6.9)); T = smin(T, ball(P, (29, 13.5, -9.5), (19, 9.5, 8.0)), 5.0); T = smin(T, finger_field("Thumb", P), 3.0)
    H = smin(M, F, 4.0); H = smin(H, T, 5.5)
    H = smin(H, ball(P, (43, 16.0, -7.0), (17, 9.0, 5.0)), 8.0)                  # skin between thumb and index finger
    for f in FINGERS: o = np.array(SHAPE[f][0]); H = smin(H, ball(P, o + [1.0, 0, 3.3], (6.0, 4.6 * scale(f), 4.6 * scale(f))), 2.4)                                          # knuckles
    return H


def project(P, it=5, lim=2.5):
    for _ in range(it):
        f = field(P); g = np.stack([(field(P + e) - field(P - e)) / .4 for e in np.eye(3) * .2], 1); s = np.clip(f / np.maximum((g * g).sum(1), .15), -lim, lim); P = P - g * s[:, None]
    return P


# ------------------------------------------------------------------ quad cage
ROWS = (-8.0, 2.0, 13.0, 24.0, 36.0, 47.0, 57.5)                                  # rows of the palm along L; the thumb grows out of rows 2 - 4
RING = (.83, 1.17, 1.84, 2.16, 2.62)                                             # rings of a finger behind its base ring, bone units
RING_T = (.80, 1.15, 1.86, 2.14, 2.62)
#          columns: 0 thumb side corner of the back, 1 - 7 back, 8 corner, 9 little finger edge, 10 .. 18 palm, 19 thumb edge


def section(l):
    """Rough outline of the palm at the height l: 20 points."""
    k = np.interp(l, [-8, 10, 30, 55, 66], [17.4, 17.6, 20.5, 24.0, 24.5]); t = np.interp(l, [-8, 10, 40, 66], [11.5, 11, 9, 7]); c = np.interp(l, [-8, 66], [0, .5]); x = np.linspace(.86, -.86, 9) * k + c; up = np.sqrt(np.clip(1 - (x - c) ** 2 / (k * 1.05) ** 2, 0, 1)) * t
    return np.array([(l, a, b) for a, b in zip(x, up)] + [(l, -k * 1.02 + c, -.5)] + [(l, a, -b * 1.05) for a, b in zip(x[::-1], up[::-1])] + [(l, k * 1.02 + c, -.5)])


def cage():
    V, F, tag = [], [], []; n = len(ROWS); G = np.arange(20 * n).reshape(n, 20)
    for l in ROWS: V += list(section(l)); tag += [("palm", l)] * 20
    V = [np.array(v) for v in V]; hole = {(2, 18), (2, 19), (3, 18), (3, 19)}
    for i in range(n - 1):
        for j in range(20):
            if (i, j) not in hole: F.append((G[i, j], G[i, (j + 1) % 20], G[i + 1, (j + 1) % 20], G[i + 1, j]))
    def add(p, t): V.append(np.array(p, float)); tag.append(t); return len(V) - 1
    top = {"Index": (0, 1, 2), "Middle": (2, 3, 4), "Ring": (4, 5, 6), "Little": (6, 7, 8)}; bot = {"Index": (18, 17, 16), "Middle": (16, 15, 14), "Ring": (14, 13, 12), "Little": (12, 11, 10)}; web = {}
    def limb(f, base, rings):
        prev = base
        for u in rings: r = [add(p, (f, u)) for p in on_finger(f, np.full(8, u), S8)]; F.extend((prev[k], r[k], r[(k + 1) % 8], prev[(k + 1) % 8]) for k in range(8)); prev = r
        u = np.array([2.93]); J, B = flat(f); w, b, p = profile(f, u); c = add(J[2] + (u[0] - 2) * np.linalg.norm(J[3] - J[2]) * B[2, 0] + (b[0] - p[0]) * .5 * B[2, 2], (f, 3.0)); F.extend((c, prev[k], prev[(k - 1) % 8], prev[(k - 2) % 8]) for k in (1, 3, 5, 7))
    for a, b in zip(FINGERS[:-1], FINGERS[1:]): u = .43; pa, pb = on_finger(a, np.full(1, u), np.array([-np.pi / 2]))[0], on_finger(b, np.full(1, u), np.array([np.pi / 2]))[0]; web[a, b] = add((pa + pb) / 2 - [0, 0, .8], ("web", a, b))
    base = {}
    for i, f in enumerate(FINGERS):
        u = np.array([.27, .36, .44, .44, .44, .44, .44, .36]); p = on_finger(f, u, S8); r = [None] * 8
        for k in range(8):
            if k == 2 and i > 0: r[k] = web[FINGERS[i - 1], f]
            elif k == 6 and i < 3: r[k] = web[f, FINGERS[i + 1]]
            else: r[k] = add(p[k], (f, u[k]))
        base[f] = r; a, b, c = (G[-1, q] for q in top[f]); F += [(a, b, r[0], r[1]), (b, c, r[7], r[0])]; a, b, c = (G[-1, q] for q in bot[f]); F += [(b, a, r[3], r[4]), (c, b, r[4], r[5])]
        if i: q = base[FINGERS[i - 1]]; F += [(G[-1, top[f][0]], r[1], r[2], q[7]), (G[-1, bot[f][0]], q[5], r[2], r[3])]
        limb(f, r, RING)
    r = base["Index"]; F += [(G[-1, 19], G[-1, 0], r[1], r[2]), (G[-1, 18], G[-1, 19], r[2], r[3])]; r = base["Little"]; F += [(G[-1, 8], G[-1, 9], r[6], r[7]), (G[-1, 9], G[-1, 10], r[5], r[6])]
    # thumb: ring 0 is the border of the hole; its nail side looks to the wrist and to the thumb edge
    b = [G[2, 19], G[2, 18], G[3, 18], G[4, 18], G[4, 19], G[4, 0], G[3, 0], G[2, 0]]
    P0 = on_finger("Thumb", np.array([.30, .34, .46, .60, .62, .60, .46, .34]), S8)
    for k, v in enumerate(b): V[v] = P0[k]; tag[v] = ("palm", V[v][0])
    limb("Thumb", b, RING_T); used = np.zeros(len(V), bool); used[[i for f in F for i in f]] = True; ix = np.cumsum(used) - 1
    return np.array(V)[used], [tuple(int(ix[i]) for i in f) for f in F], [t for t, k in zip(tag, used) if k]


def split(V, F):
    """One Catmull-Clark split.  -> points, faces, edge table"""
    n = len(V); E = {}
    for f in F:
        for a, b in zip(f, f[1:] + f[:1]): E.setdefault((min(a, b), max(a, b)), len(E))
    fc = {}; e = np.array(list(E)); cnt = np.zeros(len(e)); M = np.zeros((len(e), 3)); C = np.array([V[list(f)].mean(0) for f in F])
    for i, f in enumerate(F):
        for a, b in zip(f, f[1:] + f[:1]): k = E[min(a, b), max(a, b)]; cnt[k] += 1; M[k] += C[i]
    mid = V[e].mean(1); ep = np.where((cnt == 2)[:, None], .5 * mid + .25 * M, mid); val = np.zeros(n); Q = np.zeros((n, 3)); R = np.zeros((n, 3)); nf = np.zeros(n); bd = np.zeros(n, bool); bs = np.zeros((n, 3))
    for i, f in enumerate(F): Q[list(f)] += C[i]; nf[list(f)] += 1
    for (a, b), m, c in zip(e, mid, cnt):
        for v in (a, b): R[v] += m; val[v] += 1
        if c == 1: bd[[a, b]] = True; bs[a] += V[b]; bs[b] += V[a]
    k = val[:, None]; S = (Q / nf[:, None] + 2 * R / k + (k - 3) * V) / k; S = np.where(bd[:, None], .75 * V + .125 * bs, S); W = np.vstack([S, ep, C]); G = []
    for i, f in enumerate(F):
        for j, a in enumerate(f): b, p = f[(j + 1) % len(f)], f[j - 1]; G.append((a, n + E[min(a, b), max(a, b)], n + len(e) + i, n + E[min(a, p), max(a, p)]))
    return W, G, E


def neighbours(F, n):
    E = np.array(sorted({(min(a, b), max(a, b)) for f in F for a, b in zip(f, f[1:] + f[:1])})); return E, np.maximum(np.bincount(E.ravel(), minlength=n), 1)[:, None]


def average(P, E, deg): S = np.zeros_like(P); np.add.at(S, E[:, 0], P[E[:, 1]]); np.add.at(S, E[:, 1], P[E[:, 0]]); return S / deg


# ------------------------------------------------------------------ pose
def weights(P, F):
    """(n, 16): hand, then three bones for each of ALL.  Each joint is blended over its three loops."""
    n = len(P); W = np.zeros((n, 16)); own = np.zeros((n, 5)); U = {}
    for j, f in enumerate(ALL): u, s, h = locate(f, P); w, b, p = profile(f, np.maximum(u, 0)); U[f] = u; own[:, j] = np.sqrt((s / w) ** 2 + (h / np.where(h > 0, b, p)) ** 2) * (1 if f != "Thumb" else 1.0)
    q = np.exp(-(own - own.min(1, keepdims=True)) * 3.2); q /= q.sum(1, keepdims=True)
    for j, f in enumerate(FINGERS):
        u = U[f]; g = q[:, j + 1] * st(-.26, .36, u); a, b = st(.84, 1.16, u), st(1.84, 2.16, u); c = 4 + 3 * j; W[:, c] = g * (1 - a); W[:, c + 1] = g * a * (1 - b); W[:, c + 2] = g * b
    u = U["Thumb"]; g = q[:, 0] * st(-.10, .60, u) * st(2.4, 1.1, own[:, 0]); a, b = st(.80, 1.20, u), st(1.82, 2.18, u); W[:, 1] = g * (1 - a); W[:, 2] = g * a * (1 - b); W[:, 3] = g * b; W[:, 0] = 1 - W[:, 1:].sum(1); W = np.clip(W, 0, 1)
    E, deg = neighbours(F, n); m = st(.62, .30, np.max([U[f] * (own[:, j] < 1.6) for j, f in enumerate(ALL)], 0))[:, None]                                      # palm and webs: soft hand-over
    for _ in range(7): W = W * (1 - .5 * m) + average(W, E, deg) * .5 * m
    return W / W.sum(1, keepdims=True)


def bend(pose, side=1.0):
    """Rigid maps (R, o) of the 16 bones for a pose: name -> sideways angle, three bends; the thumb: three rotation vectors (degrees)."""
    M = [(np.eye(3), np.zeros(3))]
    for f in ALL:
        J, B = flat(f); R, o = np.eye(3), np.zeros(3); a = pose.get(f)
        for i in range(3):
            if a is None: K = np.eye(3)
            elif f == "Thumb": v = np.array(a[i], float); l = np.linalg.norm(v); K = rot(v, l) if l > 1e-6 else np.eye(3)
            else: K = rot(B[i, 1], a[i + 1]); K = K @ rot((0, 0, 1), a[0] - SHAPE[f][1]) if i == 0 else K          # B[1] = side axis: bends into the palm
            c = R @ J[i] + o; R = R @ K; o = c - R @ J[i]; M.append((R, o))
    return M


def skin(P, W, M): return sum(W[:, i:i + 1] * (P @ R.T + o) for i, (R, o) in enumerate(M))


def nails():
    """Nail plates: points on the flat hand, faces, material (0 plate, 1 light), finger index."""
    V, F, m, own = [], [], [], []
    for j, f in enumerate(ALL):
        J, B = flat(f); L = np.linalg.norm(J[3] - J[2]); th = f == "Thumb"; xs = np.array([.40, .445, .54, .70, .82, .93, 1.015, 1.045]) if not th else np.array([.36, .41, .52, .68, .81, .92, 1.005, 1.035]); wd = np.array([.34, .62, .81, .86, .84, .74, .50, .20]); w0 = profile(f, np.array([2.5]))[0][0] * .97
        def pt(x, a, up):
            u = 2 + min(x, .74); w, b, _ = (q[0] for q in profile(f, np.array([u]))); w = max(w, w0 * .90); t = b + max(x - .74, 0) * L * -.20; z = t * np.sqrt(max(1 - (a / (w * 1.12)) ** 2, .05)); return J[2] + x * L * B[2, 0] + a * B[2, 1] + (z + up) * B[2, 2]
        c = np.linspace(-1, 1, 7); g = [[pt(x, a * w * w0, .42 * (1 - .5 * abs(a) ** 3) * min(1, (x - xs[0]) / .06 + .1)) for a in c] for x, w in zip(xs, wd)]; k = len(V); nr = len(xs); V += [p for r in g for p in r]; F += [(k + i * 7 + q, k + i * 7 + q + 7, k + i * 7 + q + 8, k + i * 7 + q + 1) for i in range(nr - 1) for q in range(6)]; m += [0] * (6 * (nr - 1))
        rim = [i * 7 for i in range(nr)] + [(nr - 1) * 7 + q for q in range(1, 7)] + [i * 7 + 6 for i in range(nr - 2, -1, -1)]; s = len(V); V += [V[k + i] - B[2, 2] * .75 - (0 if i < (nr - 2) * 7 else .35) * B[2, 0] for i in rim]; F += [(k + rim[q], k + rim[q + 1], s + q + 1, s + q) for q in range(len(rim) - 1)]; m += [0] * (len(rim) - 1)
        s = len(V); q = [(x, a) for x in (.54, .64, .76, .86) for a in (-.50, -.33)]; V += [pt(x, a * .86 * w0 * (.75 if x in (.54, .86) and a < -.4 else 1), .50) for x, a in q]; F += [(s + 2 * i, s + 2 * i + 2, s + 2 * i + 3, s + 2 * i + 1) for i in range(3)]; m += [1] * 3; own += [j] * (len(V) - k)
    return np.array(V), F, m, np.array(own)


def model():
    """-> dict: points of the flat and of the relaxed hand, faces, weights, joints (rest), nails, uv."""
    V, F, tag = cage(); W, G, E = split(V, F); n0 = len(V); n = len(W); Eg, deg = neighbours(G, n)
    U = np.array([locate(f, W)[0] for f in ALL]); far = np.zeros(n)                                         # finger rings stay where the profile puts them, the rest finds its place on the surface
    kind = [t[0] for t in tag]; fing = np.zeros(n0, bool); fing[[i for i, t in enumerate(tag) if t[0] in ALL and t[1] > .7]] = True; lab = np.zeros(n, bool); lab[:n0] = fing
    e = np.array(list(E)); lab[n0:n0 + len(e)] = fing[e].all(1); lab[n0 + len(e):] = [all(fing[i] for i in f) for f in F]; P = W.copy()
    for j, f in enumerate(ALL):                                                  # exact rings
        own = np.zeros(n0, bool); own[[i for i, t in enumerate(tag) if t[0] == f and t[1] > .7]] = True; o = np.zeros(n, bool); o[:n0] = own; o[n0:n0 + len(e)] = own[e].all(1); o[n0 + len(e):] = [all(own[i] for i in q) for q in F]; i = np.flatnonzero(o); u, s, h = locate(f, V.mean(0) + (P[i] - V.mean(0))); w, b, p = profile(f, u); a = np.arctan2(s / w, h / np.where(h > 0, b, p)); k = u < 2.70; P[i[k]] = on_finger(f, u[k], a[k])
        t = i[~k]; c = np.hypot(s[~k], h[~k]) < .8; P[t] = on_finger(f, np.where(c, 3.0, 2.87), a[~k])          # rounded tip
    free = ~lab; base = [i for i in range(n) if P[i, 0] < ROWS[0] + .5]; bd = np.zeros(n, bool); bd[base] = True
    for it in range(60): A = average(P, Eg, deg); Q = P + .5 * (A - P); Q[bd, 0] = ROWS[0]; P = np.where(free[:, None], Q, P); P[free] = project(P[free], 1, 1.5)
    P[free] = project(P[free], 4); P[bd, 0] = ROWS[0]
    Wt = weights(P, G); M = bend(REST); R = skin(P, Wt, M); m = (free * st(ROWS[0] + 6, ROWS[0] + 22, P[:, 0]) * .45)[:, None]
    for _ in range(5): R = R + m * (average(R, Eg, deg) - R); R = R - .5 * m * (average(R, Eg, deg) - R)
    nv, nf, nm, no = nails(); D = [M[3 + 3 * j] for j in range(5)]; nr = np.array([D[j][0] @ p + D[j][1] for p, j in zip(nv, no)])
    J = {}
    for j, f in enumerate(ALL): q, _ = flat(f); J[f] = np.array([M[1 + 3 * j + i][0] @ q[i] + M[1 + 3 * j + i][1] for i in range(3)] + [M[3 + 3 * j][0] @ q[3] + M[3 + 3 * j][1]])
    nw = np.zeros((len(nv), 16)); nw[np.arange(len(nv)), 3 + 3 * no] = 1
    cl = [(tag[f[0]][0] if tag[f[0]][0] in ALL else tag[f[2]][0] if tag[f[2]][0] in ALL else "") if any(tag[i][0] in ALL and tag[i][1] > .7 for i in f) else "" for f in F]; limb = [c for c in cl for _ in range(4)]; limbv = np.full(n, -1)
    for f, c in zip(G, limb):
        if c: limbv[list(f)] = ALL.index(c)
    return dict(limb=limb, limbv=limbv, flat=P, P=R, F=G, W=Wt, J=J, NV=nr, NF=nf, NM=nm, NW=nw, NO=no, wrist=np.flatnonzero(bd), n0=n0)


BONES = ["Hand"] + [f"Thumb{q}" for q in ("Metacarpal", "Proximal", "Distal")] + [f"{f}{q}" for f in FINGERS for q in ("Proximal", "Intermediate", "Distal")]


def frame():
    """Hand frame on her left arm: columns L, R, D in world axes, origin at the wrist joint."""
    L = unit(AXIS); D = np.array([1.0, 0, 0]); D = unit(D - (D @ L) * L); D = rot(L, TURN) @ D; D = D if D[1] < 0 else rot(L, -2 * TURN) @ D; R = np.cross(D, L); R = R if R[1] < 0 else -R; return np.stack([L, R, D], 1)


# ------------------------------------------------------------------ joining with the arm
def ring_of(F, sel):
    """Orders the border edges of the faces sel to one closed loop."""
    E = {}
    for i in sel:
        f = F[i]
        for a, b in zip(f, list(f[1:]) + [f[0]]): E[a, b] = 1
    nx = {a: b for a, b in E if (b, a) not in E}; s = next(iter(nx)); L = [s]
    while nx[L[-1]] != s: L.append(nx[L[-1]])
    return L


def arm_loop(V, F, z):
    """Edge loop of the lower arm (her left) nearest to the height z, and the faces beyond it."""
    E = {}; nb = {}
    for k, f in enumerate(F):
        for a, b in zip(f, list(f[1:]) + [f[0]]): E.setdefault((min(a, b), max(a, b)), []).append(k); nb.setdefault(a, set()).add(b); nb.setdefault(b, set()).add(a)
    key = lambda a, b: (min(a, b), max(a, b)); best = None; cand = [i for i in nb if V[i, 0] > .15 and abs(V[i, 2] - z) < .012]
    for i in cand:
        for j in nb[i]:
            if abs(V[i, 2] - V[j, 2]) > .008: continue
            L = [i, j]
            while len(L) < 60:
                p, q = L[-2:]; fs = set(E[key(p, q)]); c = [r for r in nb[q] if r != p and not set(E[key(q, r)]) & fs]
                if len(nb[q]) != 4 or len(c) != 1: L = None; break
                if c[0] == L[0]: break
                L.append(c[0])
            if L and 12 < len(L) < 40:
                d = abs(V[L][:, 2].mean() - z)
                if best is None or d < best[0] - 1e-9: best = (d, L)
    L = best[1]; cut = {key(a, b) for a, b in zip(L, L[1:] + L[:1])}; low = min((i for i in nb if V[i, 0] > .15), key=lambda i: V[i, 2] + 10 * (V[i, 2] < .80)); todo = [k for k, f in enumerate(F) if low in f]; far = set(todo)
    while todo:
        f = F[todo.pop()]
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            if key(a, b) in cut: continue
            for k in E[key(a, b)]:
                if k not in far: far.add(k); todo.append(k)
    return L, far


def chart(m, box):
    """UV per face corner of one hand (hand faces, then the loft faces): five finger strips over one strip for palm and lower arm."""
    u0, v0, w, h = box; P = m["flat"]; out = []; g = .004; loc = {f: locate(f, P) for f in ALL}; fw = w / 5; ang = {f: np.arctan2(loc[f][1], loc[f][2]) for f in ALL}; r = {f: np.hypot(loc[f][1], loc[f][2]) for f in ALL}; phi = np.arctan2(P[:, 2] + 2, P[:, 1])
    def turn(a, bad=None):
        a = np.array(a, float); ok = np.ones(len(a), bool) if bad is None else ~np.array(bad); c = np.arctan2(np.sin(a[ok]).mean(), np.cos(a[ok]).mean()); a = np.where(ok, a, c); return c + (a - c + np.pi) % (2 * np.pi) - np.pi
    for f, own in zip(m["F"], m["limb"]):
        f = list(f)
        if own: q = turn(ang[own][f], r[own][f] < .8); j = ALL.index(own); a = np.clip((q + np.pi * 1.06) / (2.12 * np.pi), 0, 1); b = np.clip((loc[own][0][f] - .25) / 2.75, 0, 1); out += [(u0 + j * fw + g + x * (fw - 2 * g), v0 + h * .52 + g + y * (h * .48 - 2 * g)) for x, y in zip(a, b)]
        else: q = turn(phi[f]); a = np.clip((q + np.pi * 1.06) / (2.12 * np.pi), 0, 1); b = np.clip((P[f, 0] - ROWS[0]) / 95, 0, 1); out += [(u0 + g + x * (w - 2 * g), v0 + h * .22 + y * (h * .30 - g)) for x, y in zip(a, b)]
    n, nr = m["loft"]
    for i in range(nr - 1):
        for j in range(n): out += [(u0 + g + (j + x) / n * (w - 2 * g), v0 + g + (i + y) / (nr - 1) * (h * .22 - 2 * g)) for x, y in ((0, 0), (0, 1), (1, 1), (1, 0))]
    return np.array(out)


def tint(m):
    """Colour of the skin (sRGB): warm knuckles and finger tips, a cool line in the webs."""
    P = m["flat"]; c = np.tile([.980, .934, .945], (len(P), 1)).astype(float); own = m["owner"]
    def mix(w, rgb): c[:] = c * (1 - w[:, None]) + np.array(rgb) * w[:, None]
    for j, f in enumerate(ALL):
        u, s, h = locate(f, P); near = (own == j) | ((u < .5) & (np.abs(s) < 8) & (np.abs(h) < 11)); w = profile(f, np.maximum(u, 0))[0]; back = st(-.1, .7, h / np.maximum(np.hypot(s, h), 1e-6)); side = np.exp(-(s / (w * .75)) ** 2)
        for a, r, k in (((0, .26, .42), (1, .13, .50), (2, .12, .30)) if f != "Thumb" else ((1, .20, .30), (2, .14, .40))): mix(near * back * side * k * np.exp(-((u - a) / r) ** 2), (.962, .858, .880))
        mix((own == j) * .62 * st(2.25, 2.95, u), (.957, .842, .868)); mix((own == j) * st(-.2, -.8, h / np.maximum(np.hypot(s, h), 1e-6)) * .30, (.968, .885, .903))
        if f in FINGERS: mix((own != j) * 0 + near * .45 * np.exp(-((u - .42) / .12) ** 2) * st(.80, 1.0, np.abs(s) / w), (.930, .825, .860))
    mix(.35 * st(-5, -9, P[:, 2]) * st(10, 25, P[:, 0]) * (own < 0), (.968, .885, .903)); return c


def graft(V, F, vs, luv, warm, whand, z=1.0275, rows=10):
    """Both hands onto the body.  luv: list of uv arrays, one per face.  -> dict with the new arrays and the data for the rig (metres)."""
    m = model(); own = np.full(len(m["P"]), -1); U = [locate(f, m["flat"]) for f in ALL]; lim = m["limbv"]
    m["owner"] = lim; A = frame(); toW = lambda q: WRIST + (np.asarray(q) @ A.T) * 1e-3; B = [f for f in F]; UV = [np.asarray(u, float) for u in luv]; V = V.copy(); names = ["LowerArm"] + BONES; col = tint(m); N = []; out = dict(names=names, joints={}, nails=[], idx=[], W=[], col=[])
    for sg, S, box in ((1, "left", (.776, .505, .218, .485)), (-1, "right", (.776, .010, .218, .485))):
        X = V * [sg, 1, 1]; L, far = arm_loop(X, B, z); E = {(a, b) for a, b in zip(L, L[1:] + L[:1])}; keep = [k for k in range(len(B)) if k not in far]; n = len(L); hb = [int(i) for i in ring_of(m["F"], range(len(m["F"])))]; H = toW(m["P"])          # border of the hand, 2 n points
        mid = .5 * (X[L] + X[L[1:] + L[:1]]); R0 = np.empty((2 * n, 3)); R0[0::2], R0[1::2] = X[L], mid; c0, c1 = R0.mean(0), H[hb].mean(0); assert len(hb) == 2 * n, (len(hb), n); best = None
        for rev in (0, 1):
            q = hb[::-1] if rev else hb
            for k in range(2 * n):
                r = q[k:] + q[:k]; e = ((unit(H[r] - c1) - unit(R0 - c0)) ** 2).sum()
                if best is None or e < best[0]: best = (e, r)
        hb = best[1]; R1 = H[hb]; nx = {}
        for f in m["F"]:
            for a, b in zip(f, f[1:] + f[:1]): nx.setdefault(a, set()).add(b); nx.setdefault(b, set()).add(a)
        sb = set(hb); T1 = np.array([H[next(iter(nx[i] - sb))] - H[i] for i in hb]); vf = {}
        for k in keep:
            for a, b in zip(B[k], list(B[k][1:]) + [B[k][0]]): vf.setdefault(a, set()).add(b); vf.setdefault(b, set()).add(a)
        sl = set(L); up = np.array([X[i] - np.mean([X[j] for j in vf[i] - sl], 0) for i in L]); T0 = np.empty((2 * n, 3)); T0[0::2] = up; T0[1::2] = .5 * (up + np.roll(up, -1, 0)); D = np.linalg.norm(R1 - R0, axis=1).mean(); T0, T1 = unit(T0) * D, unit(T1) * D; t = np.linspace(0, 1, rows)[:, None, None]
        G = (2 * t ** 3 - 3 * t ** 2 + 1) * R0 + (t ** 3 - 2 * t ** 2 + t) * T0 + (3 * t ** 2 - 2 * t ** 3) * R1 + (t ** 3 - t ** 2) * T1
        # vertices: kept body, midpoints of the loop, inner rings, hand
        used = sorted({i for k in keep for i in B[k]}); ix = {v: i for i, v in enumerate(used)}; nb = len(used); im = nb + np.arange(n); ir = nb + n + np.arange((rows - 2) * 2 * n).reshape(rows - 2, 2 * n); ih = nb + n + ir.size + np.arange(len(H)); ring = np.empty((rows, 2 * n), int); ring[0, 0::2] = [ix[i] for i in L]; ring[0, 1::2] = im; ring[1:-1] = ir; ring[-1] = ih[hb]
        Y = np.vstack([X[used], mid, G[1:-1].reshape(-1, 3), H]); NF, NU = [], []; pos = {v: i for i, v in enumerate(L)}
        for k in keep:                                                           # faces along the loop take the midpoint in
            f, u, a, b = list(B[k]), UV[k], [], []
            for q in range(len(f)):
                v, w = f[q], f[(q + 1) % len(f)]; a.append(ix[v]); b.append(u[q])
                if (v, w) in E: a.append(int(im[pos[v]])); b.append((u[q] + u[(q + 1) % len(f)]) / 2)
                elif (w, v) in E: a.append(int(im[pos[w]])); b.append((u[q] + u[(q + 1) % len(f)]) / 2)
            NF.append(a); NU.append(np.array(b))
        ed = {(a, b) for f in NF for a, b in zip(f, f[1:] + f[:1])}; loft = [(ring[i, j], ring[i + 1, j], ring[i + 1, (j + 1) % (2 * n)], ring[i, (j + 1) % (2 * n)]) for i in range(rows - 1) for j in range(2 * n)]; flip = (int(ring[0, 0]), int(ring[1, 0])) and (int(ring[0, 1]), int(ring[0, 0])) in ed
        hand = [[int(ih[i]) for i in f] for f in m["F"]]; m["loft"] = (2 * n, rows); uv = chart(m, box); k = 0; hf = hand + [list(map(int, f)) for f in loft]; hu = []
        for f in hf: hu.append(uv[k:k + len(f)]); k += len(f)
        if flip: hf = hf[:len(hand)] + [f[::-1] for f in hf[len(hand):]]; hu = hu[:len(hand)] + [u[::-1] for u in hu[len(hand):]]
        ch = {(a, b) for f in hf[len(hand):] for a, b in zip(f, f[1:] + f[:1])}; he = {(a, b) for f in hand for a, b in zip(f, f[1:] + f[:1])}
        if ch & he: hf = [f[::-1] for f in hand] + hf[len(hand):]; hu = [u[::-1] for u in hu[:len(hand)]] + hu[len(hand):]
        B, UV = NF + hf, NU + hu; new = np.arange(nb, len(Y)); Eg, deg = neighbours([tuple(f) for f in hf], len(Y)); l = ((Y - WRIST) @ A[:, 0]) * 1e3; q = (st(-62, -40, l) * st(26, 8, l) * .55)[:, None]; q[ring[0]] = 0; q[:nb] = 0
        for i in range(24): Y = Y + q * (average(Y, Eg, deg) - Y) * (1 if i % 2 == 0 else -.85)          # wrist: one flowing line from the arm to the thumb
        l = l[new]; h = st(-16, 12, l); W = np.zeros((len(new), 17)); W[:, 0] = 1 - h; W[:, 1] = h; k = len(new) - len(H); W[k:, 1:] = m["W"] * h[k:, None]; W[k:, 0] = 1 - h[k:]
        # arrays that run along with the vertices
        vs = np.r_[vs[used], -np.ones(len(new), int)]; warm = np.r_[warm[used], np.ones(len(new))]; whand = np.r_[whand[used], h]; V = Y * [sg, 1, 1]; out["idx"] = [np.array([ix[i] for i in q]) for q in out["idx"]] + [new]; out["W"].append(W); out["col"].append(np.vstack([np.tile([.980, .934, .945], (k, 1)), col]))
        for f in ALL:
            J = toW(m["J"][f]) * [sg, 1, 1]
            for i, q in enumerate(("Metacarpal", "Proximal", "Distal") if f == "Thumb" else ("Proximal", "Intermediate", "Distal")): out["joints"][S + f + q] = np.stack([J[i], J[i + 1]])
        out["joints"][S + "Hand"] = np.stack([WRIST * [sg, 1, 1], out["joints"][S + "MiddleProximal"][0]]); out["nails"].append((toW(m["NV"]) * [sg, 1, 1], m["NF"] if sg < 0 else [f[::-1] for f in m["NF"]], m["NM"], m["NW"]))
    out.update(V=V, F=B, UV=UV, vs=vs, warm=warm, whand=whand); return out


def save(path, g):
    """Weights and joints for yx_rig."""
    z = dict(names=np.array(g["names"]), jn=np.array(list(g["joints"])), jv=np.array(list(g["joints"].values())))
    for k, S in enumerate(("left", "right")): z["idx_" + S], z["W_" + S], z["nail_" + S] = g["idx"][k], g["W"][k], g["nails"][k][3]
    np.savez_compressed(path, **z)


def capsules():
    """Collision shapes of both hands for the physics: (bone, from, to, radius) with rest pose points in metres (Blender axes)."""
    m = model(); A = frame(); toW = lambda q: WRIST + (np.asarray(q) @ A.T) * 1e-3; J = m["J"]; out = []
    L = [("Hand", toW([4, 6, -2]), toW(J["Index"][0] + [-3, 0, -1]), .0098), ("Hand", toW([4, -6, -1]), toW(J["Little"][0] + [-2, 0, 0]), .0095), ("Hand", toW([4, 0, -1]), toW((J["Middle"][0] + J["Ring"][0]) / 2 + [-3, 0, -1]), .0100)]
    for f in ALL:
        for i, q in enumerate(("Metacarpal", "Proximal", "Distal") if f == "Thumb" else ("Proximal", "Intermediate", "Distal")): r = np.mean(profile(f, np.array([i + .25, i + .6]))) * 1e-3; a, b = toW(J[f][i]), toW(J[f][i + 1]); L.append((f + q, a, b if i < 2 else b - unit(b - a) * r, r))
    for sg, S in ((1, "left"), (-1, "right")): out += [(S + n, (a * [sg, 1, 1]).round(5).tolist(), (b * [sg, 1, 1]).round(5).tolist(), round(float(r), 5)) for n, a, b, r in L]
    return out
