# -*- coding: utf-8 -*-
"""银星 - skeleton and skin weights, run inside Blender on the assembled scene.

54 humanoid bones (VRM / Unity names), fingers and eyes included, plus chains for hair, skirt, sleeves, train, ribbons and pendants.
The joints come from the finished body: the rig of the CC0 base mesh is carried over by a local rigid fit around every joint.
Garments take their weights from the skin below them, loose parts from the chain that runs through them, ornaments move as rigid pieces."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yx_common import *
from mathutils.bvhtree import BVHTree
from mathutils import Matrix

RIG = "YX_Rig"
MAP = {"pelvis": "hips", "spine_01": "spine", "spine_02": "chest", "spine_03": "upperChest", "neck_01": "neck", "head": "head"}
for _s, _S in (("_l", "left"), ("_r", "right")):
    MAP.update({"clavicle" + _s: _S + "Shoulder", "upperarm" + _s: _S + "UpperArm", "lowerarm" + _s: _S + "LowerArm", "hand" + _s: _S + "Hand", "thigh" + _s: _S + "UpperLeg", "calf" + _s: _S + "LowerLeg", "foot" + _s: _S + "Foot", "ball" + _s: _S + "Toes"})
    for f, F in (("index", "Index"), ("middle", "Middle"), ("ring", "Ring"), ("pinky", "Little")): MAP.update({f"{f}_0{i}{_s}": f"{_S}{F}{n}" for i, n in ((1, "Proximal"), (2, "Intermediate"), (3, "Distal"))})
    MAP.update({f"thumb_0{i}{_s}": f"{_S}Thumb{n}" for i, n in ((1, "Metacarpal"), (2, "Proximal"), (3, "Distal"))})
PARENT = {"spine": "hips", "chest": "spine", "upperChest": "chest", "neck": "upperChest", "head": "neck"}
for _S in ("left", "right"):
    PARENT.update({_S + "Shoulder": "upperChest", _S + "UpperArm": _S + "Shoulder", _S + "LowerArm": _S + "UpperArm", _S + "Hand": _S + "LowerArm", _S + "UpperLeg": "hips", _S + "LowerLeg": _S + "UpperLeg", _S + "Foot": _S + "LowerLeg", _S + "Toes": _S + "Foot", _S + "Eye": "head"})
    for F in ("Index", "Middle", "Ring", "Little"): PARENT.update({f"{_S}{F}Proximal": _S + "Hand", f"{_S}{F}Intermediate": f"{_S}{F}Proximal", f"{_S}{F}Distal": f"{_S}{F}Intermediate"})
    PARENT.update({_S + "ThumbMetacarpal": _S + "Hand", _S + "ThumbProximal": _S + "ThumbMetacarpal", _S + "ThumbDistal": _S + "ThumbProximal"})
TORSO = ("hips", "spine", "chest", "upperChest", "neck")


def obj(n): return bpy.data.objects.get(n)


# ------------------------------------------------------------------ joints
def fit_joints(V, vs):
    """Head and tail of every bone of the base rig, carried to the finished body by a weighted similarity fit of its surroundings."""
    ok = vs >= 0; V, vs = V[ok], vs[ok]; D = np.load(HERE + "/data/mh_rig.npz"); n = [str(k) for k in D["names"]]; B = D["basis"][vs].astype(float); W = D["W"][vs].astype(float); W = W / W.sum(1, keepdims=True); zo = D["basis"][:, 2].min() + .8245; J = {}
    def carry(p, ks, r):
        p = p + [0, 0, zo]; w = np.exp(-(np.linalg.norm(B - p, axis=1) / r) ** 2) * (.02 + W[:, [n.index(k) for k in ks]].sum(1)); w = w / w.sum(); a, b = (B * w[:, None]).sum(0), (V * w[:, None]).sum(0); H = ((B - a) * w[:, None]).T @ (V - b); U, S, T = np.linalg.svd(H); d = np.diag([1, 1, np.sign(np.linalg.det(T.T @ U.T))]); R = T.T @ d @ U.T
        s = (S * np.diag(d)).sum() / (w * ((B - a) ** 2).sum(1)).sum(); return R @ (p - a) * s + b
    for i, k in enumerate(n):
        fine = k.startswith(("thumb", "index", "middle", "ring", "pinky")); r = .016 if fine else .035 if k.startswith("hand") else .055
        J[MAP[k]] = (carry(D["bh"][i], [k], r), carry(D["bt"][i], [k], r))
    return J


def hand_joints():
    """Wrist and finger joints of the modelled hands (yx_hand)."""
    H = np.load(WORK + "/hand_cache.npz"); return {str(k): (v[0], v[1]) for k, v in zip(H["jn"], H["jv"])}


def hand_weights(W, ix, lower=None):
    """Rows of the modelled hands and lower arms; the arm of the base mesh above them has no share in the hand."""
    H = np.load(WORK + "/hand_cache.npz"); nm = [str(k) for k in H["names"]]
    for S in ("left", "right"):
        c = [ix[S + k] for k in nm]; a = W[:, c[1:]].sum(1); W[:, c[0]] += a; W[:, c[1:]] = 0; i = H["idx_" + S]; W[i] = 0; W[np.ix_(i, c)] = H["W_" + S]
    return W


def slice_centre(V, w, z, h=.010):
    m = (np.abs(V[:, 2] - z) < h) & (w > .5); q = V[m]; return (q.min(0) + q.max(0)) / 2


def skeleton(V, vs, Wb, names):
    """-> dict bone: (head, tail, parent)"""
    J = fit_joints(V, vs); J.update(hand_joints()); B = {}; ix = {k: i for i, k in enumerate(names)}
    for k, h, t in (("hips", (0, -.022, .945), 1.035), ("spine", (0, -.024, 1.035), 1.135), ("chest", (0, -.028, 1.135), 1.240), ("upperChest", (0, -.014, 1.240), 1.385), ("neck", (0, .010, 1.385), 1.452), ("head", (0, .006, 1.452), 1.660)): B[k] = [np.array(h, float), np.array((0, h[1], t), float)]
    for a, b in (("hips", "spine"), ("spine", "chest"), ("chest", "upperChest"), ("upperChest", "neck"), ("neck", "head")): B[a][1] = B[b][0].copy()
    for S, sx in (("left", 1), ("right", -1)):
        m = np.array([sx, 1, 1]); arm = Wb[:, [ix[S + k] for k in ("UpperArm", "LowerArm", "Hand")]].sum(1) * (V[:, 0] * sx > 0); leg = Wb[:, [ix[S + k] for k in ("UpperLeg", "LowerLeg")]].sum(1)
        sh = np.array([.106, -.004, 1.356]) * m; el = slice_centre(V, arm, 1.150) + np.array([0, .004, 0]); wr = J[S + "Hand"][0]; hip = np.array([.070, -.020, .925]) * m; kn = slice_centre(V, leg, .628) + np.array([0, .006, 0]); an = slice_centre(V, leg + Wb[:, ix[S + "Foot"]], .118) + np.array([0, .004, 0]); ft = V[(V[:, 0] * sx > 0) & (V[:, 2] < .10)]; at = lambda y: (lambda q: np.array([(q[:, 0].min() + q[:, 0].max()) / 2, y, (q[:, 2].min() + q[:, 2].max()) / 2]))(ft[np.abs(ft[:, 1] - y) < .006]); y0 = ft[:, 1].min(); ball, tip = at(y0 + .040), at(y0 + .006)
        for k, h, t in (("Shoulder", np.array([.022, -.004, 1.372]) * m, sh), ("UpperArm", sh, el), ("LowerArm", el, wr), ("Hand", wr, J[S + "MiddleProximal"][0]), ("UpperLeg", hip, kn), ("LowerLeg", kn, an), ("Foot", an, ball), ("Toes", ball, tip)): B[S + k] = [np.array(h), np.array(t)]
        for F in ("Index", "Middle", "Ring", "Little"):
            a, b, c = (f"{S}{F}{q}" for q in ("Proximal", "Intermediate", "Distal")); B[a], B[b], B[c] = [J[a][0], J[b][0]], [J[b][0], J[c][0]], [J[c][0], J[c][1]]
        a, b, c = (f"{S}Thumb{q}" for q in ("Metacarpal", "Proximal", "Distal")); B[a], B[b], B[c] = [J[a][0], J[b][0]], [J[b][0], J[c][0]], [J[c][0], J[c][1]]
        # the eye turns around a point far behind the flat anime iris: 1 degree of the bone moves the iris by about 1 mm
        o = obj("YX_Iris_" + S[0].upper()); P = get_co(o.data); c = P.mean(0); u, s_, vt = np.linalg.svd(P - c); nn = vt[2] * np.sign(-vt[2][1]); B[S + "Eye"] = [c - nn * .058, c]
    return {k: (h, t, PARENT.get(k)) for k, (h, t) in B.items()}


# ------------------------------------------------------------------ chains: name -> (parent, joints)
def by_height(P, zs, h=.02, side=None):
    """Mean path of a cloud of points at given heights."""
    out = []
    for z in zs: m = np.abs(P[:, 2] - z) < h; q = P[m] if m.sum() > 3 else P[np.argsort(np.abs(P[:, 2] - z))[:12]]; c = (q.min(0) + q.max(0)) / 2; out.append((c[0], c[1], z))
    return np.array(out)


def resample(P, k):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = np.linspace(0, d[-1], k + 1); return np.stack([np.interp(s, d, P[:, j]) for j in range(3)], 1)


def chains():
    C = {}; S = dict(np.load(WORK + "/dress_surf.npz")); co = lambda n: get_co(obj(n).data); mir = np.array([-1, 1, 1.0])
    # ---- hair
    fr = co("YX_Hair_L01_Fringe"); sf = co("YX_Hair_L02_SideFringe"); lk = co("YX_Hair_L03_FrontLocks")
    for k, x in (("C", 0), ("L", .040), ("R", -.040)): C["hair_fringe" + k] = ("head", by_height(fr[np.abs(fr[:, 0] - x) < .016], (1.625, 1.580, 1.530), .008))
    m = np.abs(sf) * [1, 0, 0] + sf * [0, 1, 1]; q = by_height(m[(m[:, 0] > .055)], (1.620, 1.575, 1.530, 1.485), .010); C["hair_sideL"], C["hair_sideR"] = ("head", q), ("head", q * mir)
    m = np.abs(lk) * [1, 0, 0] + lk * [0, 1, 1]; q = by_height(m, (1.500, 1.410, 1.320, 1.230, 1.150, 1.095), .012); C["hair_frontL"], C["hair_frontR"] = ("head", q), ("head", q * mir)
    G = json.load(open(HERE + "/data/hair_guides.json")); G = [np.array(g) for k in ("L04", "L05") for g in G[k]]; zs = np.array([1.500, 1.350, 1.190, 1.030, .870, .710, .560]); X = []
    for g in G:
        o = np.argsort(g[:, 2])
        if g[:, 2].min() < .75 and g[:, 2].max() > 1.5: X.append(np.stack([np.interp(zs, g[o, 2], g[o, j]) for j in range(3)], 1))
    X = np.array(X); X = np.concatenate([X, X * mir]); a = X[:, 4, 0]
    for k, lo, hi in (("C", -.045, .045), ("1", .045, .125), ("2", .125, .225), ("3", .225, .320), ("4", .320, .60)):
        p = X[(a > lo) & (a < hi)].mean(0)
        if k == "C": p[:, 0] = 0; C["hair_backC"] = ("head", p)
        else: C["hair_backL" + k], C["hair_backR" + k] = ("head", p), ("head", p * mir)
    ar = co("YX_Hair_L06_TopArc"); c = ar.mean(0); C["hair_ahoge"] = ("head", np.array([(-.003, c[1], 1.664), (-.008, c[1], 1.700), (.010, c[1], 1.742)]))
    # ---- ornaments of the hair
    for i, k in ((0, 3), (1, 4)): t = co(f"YX_Acc_RibbonTail{i}"); z = np.linspace(t[:, 2].max() - .004, t[:, 2].min() + .004, 13); C[f"acc_ribbon{i}"] = ("head", resample(by_height(t, z, .010), k))
    bs, cf = co("YX_Acc_BlackStar"), co("YX_Acc_CrystalFlower"); q = bs[bs[:, 2] < 1.552]; C["acc_beadL"] = ("head", by_height(q, (1.552, 1.513, 1.474), .006)); q = cf[(cf[:, 2] < 1.545)]; C["acc_beadR"] = ("head", by_height(q, (1.560, 1.520, 1.490), .008))
    # ---- skirt, eight ribs
    sk = S["skirt"]; az = np.degrees(np.arctan2(sk[-1, :, 0], -(sk[-1, :, 1] + .040)))
    for i in range(8): j = int(np.argmin(np.abs((az - i * 45 + 180) % 360 - 180))); g = sk[:, max(j - 5, 0):j + 6].mean(1) if 5 < j < sk.shape[1] - 6 else sk[:, j]; C[f"skirt_{i}"] = ("hips", np.stack([np.interp((1.120, 1.005, .885), g[::-1, 2], g[::-1, c]) for c in range(3)], 1))
    st = co("YX_Stars_Skirt"); q = st[st[:, 2] < .872]; C["skirt_pendant"] = ("skirt_0_2", by_height(q, (.878, .706), .008))
    # ---- train: ribs are columns of the pattern pieces
    sp, bp, sm = S["side"], S["back"], S["streamer"]; pick = lambda g, u: g[:, int(round(u * (g.shape[1] - 1)))]
    def rib(g, z0, k): o = np.argsort(g[:, 2]); z = np.linspace(z0, g[:, 2].min() + .01, 40); return resample(np.stack([np.interp(z, g[o, 2], g[o, j]) for j in range(3)], 1), k)
    for i, u in enumerate((.10, .50, .90)): p = rib(pick(sp, u), 1.080, 5); C[f"train_L{i}"], C[f"train_R{i}"] = ("hips", p), ("hips", p * mir)
    p = rib(pick(bp, .5), 1.080, 4); p[:, 0] = 0; C["train_C"] = ("hips", p); p = rib(pick(bp, .93), 1.080, 4); p = p * np.sign(p[-1, 0]) * [1, 0, 0] + p * [0, 1, 1]; C["train_CL"], C["train_CR"] = ("hips", p), ("hips", p * mir)
    p = rib(sm[:-1].mean(1), .945, 4); C["streamer_L"], C["streamer_R"] = ("hips", p), ("hips", p * mir)
    for k in "LR": t = co("YX_Bow_Tail" + k); C["bow_" + k] = ("hips", by_height(t, np.linspace(1.140, t[:, 2].min() + .006, 4), .012))
    # ---- hanging point of the wide sleeves
    for k, n in (("L", "left"), ("R", "right")):
        t = co("YX_Sleeve_" + k); low = t[t[:, 2] < .72].mean(0); top = np.array([.222 * np.sign(low[0]), low[1] * .35, .960]); mid = t[np.abs(t[:, 2] - .84) < .015]; mid = mid[mid[:, 1] > np.median(mid[:, 1])].mean(0); q = np.array([top, mid * [1, 1, 0] + [0, 0, .84], low * [1, 1, 0] + [0, 0, .684]]); C["sleeve_" + k] = (n + "LowerArm", resample(q, 3))
    C["choker_cross"] = ("neck", np.array([(0, -.0375, 1.4340), (0, -.062, 1.386)])); return C


# ------------------------------------------------------------------ weights
class Weights:
    def __init__(self, bones): self.names = list(bones); self.ix = {k: i for i, k in enumerate(self.names)}; self.n = len(self.names)

    def one(self, k, bone): W = np.zeros((k, self.n)); W[:, self.ix[bone]] = 1; return W

    def chain(self, P, C, keys, base, sig, start=0.0):
        """Loose part: blend of the nearest two chains, along each chain from bone to bone; above the first joint the weights of `base` (n, bones)."""
        k = len(P); D, T = np.empty((k, len(keys))), np.empty((k, len(keys)))
        for c, key in enumerate(keys):
            Q = C[key][1]; best = np.full(k, 1e9); s = np.zeros(k); m = len(Q) - 1
            for i in range(m):
                a, d = Q[i], Q[i + 1] - Q[i]; u = ((P - a) @ d) / (d @ d); u = np.clip(u, -9 if i == 0 else 0, 9 if i == m - 1 else 1); e = np.linalg.norm(P - a - np.clip(u, 0, 1)[:, None] * d, axis=1); b = e < best - 1e-7; best = np.where(b, e, best); s = np.where(b, i + u, s)
            # sideways distance only: a vertex below the last joint still belongs to it
            i = np.clip(s.astype(int), 0, m - 1); f = np.clip(s - i, -1, 3); q = Q[i] + (Q[i + 1] - Q[i]) * f[:, None]; D[:, c] = np.linalg.norm(P - q, axis=1); T[:, c] = np.minimum(s, m - .5)
        o = np.argsort(D, 1)[:, :3]; d = np.take_along_axis(D, o, 1); w = np.exp(-(d - d[:, :1]) * (d + d[:, :1]) / (2 * sig ** 2)); w = np.clip(w - (w[:, 2:3] if len(keys) > 2 else 0), 0, None)[:, :2]; w /= np.maximum(w.sum(1, keepdims=True), 1e-9); W = np.zeros((k, self.n)); r = np.arange(k)
        for j in range(min(2, len(keys))):
            c = o[:, j]; t = T[r, c] - .5 - start; lo = np.floor(t).astype(int); f = smoothstep(0, 1, t - lo)
            for idx, g in ((lo, 1 - f), (lo + 1, f)):
                g = g * w[:, j]; up = idx < 0; W[up] += base[up] * g[up, None]
                for cc in np.unique(c): m_ = len(C[keys[cc]][1]) - 1; q = (~up) & (c == cc); np.add.at(W, (r[q], np.array([self.ix[f"{keys[cc]}_{b + 1}"] for b in range(m_)])[np.clip(idx[q], 0, m_ - 1)]), g[q])
        return W


def tidy(W, k=4):
    """At most four bones per vertex, sum 1."""
    o = np.argpartition(-W, k, 1)[:, :k]; Q = np.zeros_like(W); np.put_along_axis(Q, o, np.take_along_axis(W, o, 1), 1); Q[Q < .004] = 0; return Q / np.maximum(Q.sum(1, keepdims=True), 1e-9)


def adjacency(me):
    from scipy.sparse import coo_matrix
    n = len(me.vertices); E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); M = coo_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)).tocsr(); return M, np.maximum(np.asarray(M.sum(1)).ravel(), 1)


def diffuse(W, me, it):
    M, d = adjacency(me)
    for _ in range(it): W = .5 * W + .5 * (M @ W) / d[:, None]
    return W


def components(me):
    from scipy.sparse.csgraph import connected_components
    return connected_components(adjacency(me)[0], directed=False)


def assign(o, W, names):
    W = tidy(W)
    for g in [g for g in o.vertex_groups if g.name not in ("OL", "HiddenByOutfit")]: o.vertex_groups.remove(g)
    for j in np.flatnonzero(W.max(0) > 0):
        g = o.vertex_groups.new(name=names[j]); q = np.round(W[:, j] * 250).astype(int); i = np.flatnonzero(q); s = np.argsort(q[i], kind="stable"); i = i[s]; v, a = np.unique(q[i], return_index=True)
        for x, c in zip(v, np.split(i, a[1:])): g.add(c.tolist(), float(x) / 250, "REPLACE")


def skin(rig, C):
    b = obj("YX_Body"); V = get_co(b.data); d = np.load(WORK + "/body_cache.npz"); vs = d["vs"]; Q = Weights([q.name for q in rig.data.bones]); N = Q.n; ix = Q.ix
    WB = body_weights(b, V, vs, Q); F = [tuple(p.vertices) for p in b.data.polygons]; T = [(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)]; TA = np.array(T)
    trees = {}
    def tree(key, keep):
        if key not in trees: t = np.array([i for i, f in enumerate(T) if all(keep[j] for j in f)]); trees[key] = (BVHTree.FromPolygons([tuple(v) for v in V], [T[i] for i in t]), t)
        return trees[key]
    arm = [ix[S + k] for S in ("left", "right") for k in ("UpperArm", "LowerArm", "Hand")]; wa = WB[:, arm].sum(1); hip_only = [ix[k] for k in TORSO]
    def near(P, key="all", keep=None):
        t, ids = tree(key, np.ones(len(V), bool) if keep is None else keep); W = np.zeros((len(P), N))
        for i, p in enumerate(P):
            q, _, k, _ = t.find_nearest(Vector(p)); f = TA[ids[k]]; A = V[f]; m = np.linalg.lstsq(np.vstack([A.T, np.ones(3)]), np.r_[np.array(q), 1], rcond=None)[0]; m = np.clip(m, 0, 1); W[i] = (WB[f] * (m / m.sum())[:, None]).sum(0)
        return W
    def torso(P):
        W = near(P, "torso", wa < .5); K = np.zeros(N, bool); K[hip_only] = True; W[:, ~K] = 0; s = W.sum(1); W[s < 1e-6, ix["hips"]] = 1; return W / W.sum(1, keepdims=True)
    def f_bodice(P):
        """Bodice: like the skin of the trunk below it, the part that goes along with a raised arm included."""
        W = near(P, "torso", wa < .5); K = [i for i, n in enumerate(Q.names) if n in TORSO or n.endswith(("Shoulder", "UpperArm"))]; Z = np.zeros_like(W); Z[:, K] = W[:, K]; s = Z.sum(1); Z[s < 1e-6, ix["hips"]] = 1; return Z / Z.sum(1, keepdims=True)
    head_w = lambda P: neck_blend(P, Q)
    back = [k for k in C if k.startswith("hair_back")]; ribs = [k for k in C if k.startswith("skirt_") and k != "skirt_pendant"]; tr = {s: [k for k in C if k.startswith("train_" + s) and k[6:] not in ("C", "CL", "CR")] for s in "LR"}; trc = ["train_C", "train_CL", "train_CR"]
    def f_skirt(P): return Q.chain(P, C, ribs, torso(P), .055, -.35)
    def f_train(P):
        W = np.zeros((len(P), N)); hips = torso(P); s = P[:, 0] > 0
        for k, m in (("L", s), ("R", ~s)):
            if m.any(): W[m] = Q.chain(P[m], C, tr[k] + ["train_C" + k], hips[m], .060, -.2)
        return W
    f_back = lambda P: Q.chain(P, C, trc, torso(P), .055, -.2)
    def f_arm(P, k):
        S = {"L": "left", "R": "right"}[k]; sx = 1 if k == "L" else -1; W = near(P, "arm" + k, (V[:, 0] * sx > .02) & (wa > .30)); hd = [i for i, n in enumerate(Q.names) if n.startswith(S) and (n.endswith("Hand") or any(z in n for z in ("Thumb", "Index", "Middle", "Ring", "Little")))]; W[:, ix[S + "LowerArm"]] += W[:, hd].sum(1); W[:, hd] = 0; return W
    def f_sleeve(P, k):
        W = f_arm(P, k); c = f"sleeve_{k}"; X = Q.chain(P, C, [c], W, .05); g = smoothstep(.985, .900, P[:, 2])[:, None]; return W * (1 - g) + X * g
    R = {}
    def put(name, W, it=0, rigid=False):
        o = obj(name)
        if o is None: return
        if rigid: n, lab = components(o.data); M = np.zeros((n, N)); np.add.at(M, lab, W); c = np.bincount(lab, minlength=n); W = (M / c[:, None])[lab]
        elif it: W = diffuse(W, o.data, it)
        assign(o, W, Q.names); R[name] = W
    P_ = lambda n: get_co(obj(n).data)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("YX_")]:
        n = o.name; P = get_co(o.data)
        if n == "YX_Body": put(n, WB)
        elif n == "YX_HandNails":
            H = np.load(WORK + "/hand_cache.npz"); W = np.zeros((len(P), N)); k = len(H["nail_left"]); nm = [str(q) for q in H["names"]][1:]
            for S, a in (("left", 0), ("right", k)): W[a:a + k, [ix[S + q] for q in nm]] = H["nail_" + S]
            put(n, W)
        elif n == "YX_Head": put(n, head_w(P))
        elif n.startswith(("YX_Iris", "YX_EyeLight")): put(n, Q.one(len(P), ("left" if n.endswith("L") else "right") + "Eye"))
        elif n.startswith(("YX_Eye", "YX_Lash", "YX_Brow", "YX_Teeth", "YX_Tongue", "YX_Hair_L08")): put(n, Q.one(len(P), "head"))
        elif n.startswith("YX_Under"): put(n, near(P))
        elif n == "YX_Choker": put(n, near(P, "neck", (V[:, 2] > 1.38) & (np.abs(V[:, 0]) < .06)) * 0 + head_w(P))
        elif n.startswith("YX_Stars_Choker"): m = (P[:, 2] < 1.434)[:, None]; put(n, np.where(m, Q.chain(P, C, ["choker_cross"], Q.one(len(P), "neck"), .05, -.5), head_w(P)), rigid=True)
        elif n.startswith(("YX_Bodice", "YX_Piping_Bodice")): put(n, f_bodice(P))
        elif n.startswith("YX_Belt"): put(n, torso(P), 6)
        elif n.startswith(("YX_Stars_Belt", "YX_Stars_CollarBrooch")): put(n, torso(P), rigid=True)
        elif n.startswith("YX_Bow_Tail"): put(n, Q.chain(P, C, ["bow_" + n[-1]], torso(P), .05))
        elif n.startswith("YX_Bow"): put(n, torso(P), rigid=True)
        elif n in ("YX_Collar", "YX_CollarBand", "YX_Piping_Collar"): put(n, f_collar(P, near, Q, V, wa), 14 if n == "YX_Collar" else 6)
        elif n == "YX_Stars_Collar": put(n, f_collar(P, near, Q, V, wa), rigid=True)
        elif n.startswith(("YX_Skirt", "YX_Petticoat", "YX_Piping_Skirt")): put(n, f_skirt(P), 2)
        elif n == "YX_Stars_Skirt": W = f_skirt(P); m = P[:, 2] < .876; W[m] = Q.one(int(m.sum()), "skirt_pendant_1"); put(n, W, rigid=True)
        elif n.startswith("YX_SleeveTier"): put(n, f_arm(P, n[-1]), 12)
        elif n.startswith("YX_Sleeve_"): put(n, f_sleeve(P, n[-1]), 10)
        elif n in ("YX_Piping_Sleeve", "YX_Stars_Sleeve"):
            W = np.zeros((len(P), N)); s = P[:, 0] > 0
            for k, m in (("L", s), ("R", ~s)): W[m] = f_sleeve(P[m], k)
            put(n, W, 0 if "Stars" in n else 3, rigid="Stars" in n)
        elif n == "YX_TrainBack" or n == "YX_Piping_TrainBack": put(n, f_back(P), 2)
        elif n.startswith(("YX_Train", "YX_Piping_Train")): put(n, f_train(P), 2)
        elif n == "YX_Stars_Train": W = f_train(P); m = (np.abs(P[:, 0]) < .150) & (P[:, 1] < .0) & (P[:, 2] < .36); W[m & (P[:, 0] > 0), :] = Q.one(1, "streamer_L_4"); W[m & (P[:, 0] < 0), :] = Q.one(1, "streamer_R_4"); put(n, W, rigid=True)
        elif n.startswith("YX_Streamer"): put(n, Q.chain(P, C, ["streamer_" + n[-1]], Q.one(len(P), "hips"), .05))
        elif n.startswith("YX_Boot"):
            W = np.zeros((len(P), N))
            for sx, S in ((1, "left"), (-1, "right")):
                m = np.full(len(P), n[-1] == S[0].upper()) if n[-2:] in ("_L", "_R") else P[:, 0] * sx > 0
                if m.any(): W[m] = f_boot(P[m], S, Q, rig)
            put(n, W, 0, rigid="Stars" in n or "Heel" in n)
        elif n in ("YX_Hair_L01_Fringe",): put(n, Q.chain(P, C, ["hair_fringeC", "hair_fringeL", "hair_fringeR"], Q.one(len(P), "head"), .020))
        elif n in ("YX_Hair_L02_SideFringe", "YX_Hair_L03_FrontLocks"): put(n, sided(P, Q, C, "hair_side" if "L02" in n else "hair_front", .03))
        elif n in ("YX_Hair_L04_BackInner", "YX_Hair_L04_BackMantle", "YX_Hair_L05_Flyaway", "YX_Hair_L05_Sweep"): put(n, Q.chain(P, C, back, Q.one(len(P), "head"), .050))
        elif n == "YX_Hair_L06_TopArc": W = Q.chain(P, C, ["hair_ahoge"], Q.one(len(P), "head"), .05); put(n, W)
        elif n.startswith("YX_Acc_RibbonTail"): put(n, Q.chain(P, C, ["acc_ribbon" + n[-1]], Q.one(len(P), "head"), .05))
        elif n == "YX_Acc_BlackStar": put(n, np.where((P[:, 2] < 1.556)[:, None], Q.chain(P, C, ["acc_beadL"], Q.one(len(P), "head"), .05), Q.one(len(P), "head")), rigid=True)
        elif n == "YX_Acc_CrystalFlower": put(n, np.where((P[:, 2] < 1.565)[:, None], Q.chain(P, C, ["acc_beadR"], Q.one(len(P), "head"), .05), Q.one(len(P), "head")), rigid=True)
        elif n.startswith("YX_Acc"): put(n, Q.one(len(P), "head"))
        else: print("no weights:", n)
    return R


def neck_blend(P, Q):
    """Head and neck: one function of position for the head mesh, the top of the body and the choker, so that no seam can open."""
    h = smoothstep(1.428, 1.470, P[:, 2] + .35 * np.maximum(-(P[:, 1] + .035), 0)); u = smoothstep(1.372, 1.402, P[:, 2]); W = np.zeros((len(P), Q.n)); W[:, Q.ix["head"]] = h * u; W[:, Q.ix["neck"]] = (1 - h) * u; W[:, Q.ix["upperChest"]] = 1 - u; return W


def body_weights(o, V, vs, Q):
    D = np.load(HERE + "/data/mh_rig.npz"); W0 = D["W"][vs].astype(float); W = np.zeros((len(vs), Q.n))
    for i, k in enumerate(D["names"]): W[:, Q.ix[MAP[str(k)]]] += W0[:, i]
    W[vs < 0] = 0; W = hand_weights(W, Q.ix); W /= np.maximum(W.sum(1, keepdims=True), 1e-9); fing = [i for i, n in enumerate(Q.names) if any(z in n for z in ("Thumb", "Index", "Middle", "Ring", "Little"))]; soft = diffuse(W, o.data, 8); f = np.clip(W[:, fing].sum(1) * 3, 0, 1)[:, None]; W = hand_weights(soft * (1 - f) + W * f, Q.ix)
    # spine by height: the base rig puts its joints elsewhere on this figure
    z = V[:, 2]; tr = [Q.ix[k] for k in TORSO + ("head",)]; t = W[:, tr].sum(1); S = np.zeros_like(W); e = [("hips", None, 1.035), ("spine", 1.035, 1.135), ("chest", 1.135, 1.240), ("upperChest", 1.240, None)]
    for k, lo, hi in e: S[:, Q.ix[k]] = (smoothstep(lo - .045, lo + .045, z) if lo else 1) * (1 - (smoothstep(hi - .045, hi + .045, z) if hi else 0))
    r = np.hypot(V[:, 0], V[:, 1] - .008); c = (smoothstep(1.372, 1.400, z) * smoothstep(.070, .045, r))[:, None]; S = S * (1 - c) + neck_blend(V, Q) * c; W[:, tr] = 0; W = W + S * t[:, None]; top = (smoothstep(1.395, 1.415, z) * (r < .055))[:, None]; return W * (1 - top) + neck_blend(V, Q) * top


def sided(P, Q, C, pre, sig):
    W = np.zeros((len(P), Q.n)); s = P[:, 0] > 0; H = Q.one(len(P), "head")
    for k, m in (("L", s), ("R", ~s)): W[m] = Q.chain(P[m], C, [pre + k], H[m], sig)
    return W


def f_collar(P, near, Q, V, wa):
    """Off-shoulder collar: rests on chest and back, follows the upper arm only partly, never the forearm."""
    W = near(P); hd = [i for i, n in enumerate(Q.names) if n.startswith(("left", "right")) and not n.endswith(("Shoulder", "UpperArm"))]
    for S in ("left", "right"): k = [i for i in hd if Q.names[i].startswith(S)]; W[:, Q.ix[S + "UpperArm"]] += W[:, k].sum(1)
    W[:, hd] = 0; return W


def f_boot(P, S, Q, rig):
    """Shaft on the lower leg, foot, toes; the sole bends only at the ball."""
    B = rig.data.bones; an, to = np.array(B[S + "Foot"].head_local), np.array(B[S + "Toes"].head_local); W = np.zeros((len(P), Q.n)); t = smoothstep(to[1] + .012, to[1] - .016, P[:, 1]) * (P[:, 2] < .09); l = smoothstep(an[2] - .030, an[2] + .040, P[:, 2]); W[:, Q.ix[S + "Toes"]] = t; W[:, Q.ix[S + "LowerLeg"]] = l * (1 - t); W[:, Q.ix[S + "Foot"]] = (1 - l) * (1 - t); return W


# ------------------------------------------------------------------ armature
COLL = (("骨骼_身体", lambda n: True), ("骨骼_手指", lambda n: any(z in n for z in ("Thumb", "Index", "Middle", "Ring", "Little"))), ("骨骼_头发", lambda n: n.startswith("hair_")), ("骨骼_衣物", lambda n: n.startswith(("skirt_", "train_", "streamer_", "bow_", "sleeve_", "choker_"))), ("骨骼_发饰", lambda n: n.startswith("acc_")))
COLOR = {"骨骼_身体": "THEME04", "骨骼_手指": "THEME09", "骨骼_头发": "THEME06", "骨骼_衣物": "THEME03", "骨骼_发饰": "THEME01"}


def armature(B, C):
    old = obj(RIG)
    if old: a = old.data; bpy.data.objects.remove(old, do_unlink=True); bpy.data.armatures.remove(a)
    arm = bpy.data.armatures.new(RIG); o = bpy.data.objects.new(RIG, arm); coll("YX_Rig").objects.link(o); vl = bpy.context.view_layer; vl.objects.active = o
    for q in vl.objects: q.select_set(q is o)
    bpy.ops.object.mode_set(mode="EDIT"); E = arm.edit_bones
    for k, (h, t, p) in B.items():
        e = E.new(k); e.head, e.tail = Vector(h), Vector(t); e.align_roll(Vector((0, -1, 0)) if abs((Vector(t) - Vector(h)).normalized().y) < .8 else Vector((0, 0, 1)))
    for k, (h, t, p) in B.items():
        if p: E[k].parent = E[p]; E[k].use_connect = (E[p].tail - E[k].head).length < 1e-5
    for k, (p, Q) in C.items():
        for i in range(len(Q) - 1):
            e = E.new(f"{k}_{i + 1}"); e.head, e.tail = Vector(Q[i]), Vector(Q[i + 1]); e.align_roll(Vector((0, -1, 0)))
    for k, (p, Q) in C.items():
        for i in range(len(Q) - 1): e = E[f"{k}_{i + 1}"]; e.parent = E[f"{k}_{i}"] if i else E[p]; e.use_connect = bool(i)
    bpy.ops.object.mode_set(mode="OBJECT"); arm.display_type = "STICK"; o.show_in_front = True
    cs = {n: arm.collections.new(n) for n, _ in COLL}
    for b in arm.bones:
        n = [c for c, f in COLL if f(b.name)][-1]; cs[n].assign(b); b.color.palette = COLOR[n]
        b["yx_spring"] = int(n in ("骨骼_头发", "骨骼_衣物", "骨骼_发饰"))
    for b in o.pose.bones: b.rotation_mode = "QUATERNION"
    return o


def run():
    b = obj("YX_Body"); V = get_co(b.data); vs = np.load(WORK + "/body_cache.npz")["vs"]; D = np.load(HERE + "/data/mh_rig.npz"); names = [MAP[str(k)] for k in D["names"]]; W = D["W"][vs].astype(float); W[vs < 0] = 0; W = hand_weights(W, {k: i for i, k in enumerate(names)}); W /= W.sum(1, keepdims=True)
    B = skeleton(V, vs, W, names); C = chains(); rig = armature(B, C); skin(rig, C)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("YX_")]:
        m = o.modifiers.get("YX_Armature") or o.modifiers.new("YX_Armature", "ARMATURE"); m.object = rig; o.modifiers.move(o.modifiers.find("YX_Armature"), 0); o.parent = rig
    import yx_spring; json.dump(yx_spring.table(C, {b.name: (b.head_local, b.tail_local) for b in rig.data.bones}), open(HERE + "/data/springs.json", "w"), ensure_ascii=False, separators=(",", ":")); print("bones", len(rig.data.bones), "humanoid", len(B), "chains", len(C)); return rig, B, C


if __name__ == "__main__":
    rig, B, C = run()
    if "v" in sys.argv: [print(k, np.round(h, 3).tolist(), np.round(t, 3).tolist()) for k, (h, t, p) in B.items() if not k.startswith("right")]; [print(k, p, np.round(Q[0], 3).tolist(), np.round(Q[-1], 3).tolist(), len(Q) - 1) for k, (p, Q) in C.items()]
