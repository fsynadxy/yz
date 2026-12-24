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


def strands(name):
    """Centre line of every strand of a hair mesh: ring centres (r, 3), strand of every ring, ring of every vertex."""
    me = obj(name).data; V = get_co(me); g = lambda n: (lambda a: (me.attributes[n].data.foreach_get("value", a), a)[1])(np.empty(len(V), np.int32)); st, rg = g("STRAND"), g("RING"); n = rg.max() + 1; c = np.zeros((n, 3)); np.add.at(c, rg, V); c /= np.maximum(np.bincount(rg, minlength=n), 1)[:, None]; s = np.zeros(n, int); s[rg] = st; return c, s, rg


def frac(P, f, h=.05, axis=2):
    """by_height for heights given as shares of the extent (0 lowest, 1 highest point)."""
    lo, hi = P[:, 2].min(), P[:, 2].max(); return by_height(P, lo + (hi - lo) * np.array(f), max(h * (hi - lo), .004))


def pieces(o):
    """Connected pieces of a mesh: number per vertex, centres, lowest and highest point per piece."""
    n, lab = components(o.data); P = get_co(o.data); c = np.zeros((n, 3)); np.add.at(c, lab, P); c /= np.bincount(lab)[:, None]; lo = np.full(n, 9.0); hi = np.full(n, -9.0); np.minimum.at(lo, lab, P[:, 2]); np.maximum.at(hi, lab, P[:, 2]); return lab, c, lo, hi


def below(o, z):
    """Vertices of the pieces of an ornament whose middle hangs lower than z."""
    lab, c, _, _ = pieces(o); return (c[:, 2] < z)[lab]


def bundles():
    """Bundles of the long hair from data/hair_bundles.json: name, attribute number, centre line, neighbours."""
    import re
    B = json.load(open(HERE + "/data/hair_bundles.json")); fam = {}
    for k, b in B.items(): m = re.match(r"([a-z]+)_([A-Z])(\d*)", k); fam.setdefault((m[1], m[2]), []).append((int(m[3] or 0), k))
    row = {f: [k for _, k in sorted(v)] for f, v in fam.items()}; links = []
    for (f, sd), v in row.items(): links += [(a, b, 1.0) for a, b in zip(v, v[1:])]; c = row.get((f, "C")); links += [(c[0], v[0], 1.0)] if c and sd != "C" else []
    for sd in "LR":                                                              # the sweeping strands lie beside the outermost bundle of the back
        if ("sweep", sd) in row and ("back", sd) in row: links.append((row["sweep", sd][0], row["back", sd][-1], .5))
    return B, links


B_HEAD = 1.452                                                                   # height of the joint between neck and head, as in skeleton()
LINK = {"front": (.055, 5, 10), "sweep": (.110, 5, 8), "back": (.118, 5, 9)}     # length of a link (m), fewest, most links
SKIRT = 14                                                                       # ribs of the skirt; ribs of a side panel of the train as shares of the angle it covers; ribs of the back panel as shares of its width
TRAIN_U, BACK_U = (.03, .22, .41, .60, .79, .97), (.04, .27, .5, .73, .96)
azim = lambda P: np.arctan2(P[..., 1] + .030, np.abs(P[..., 0]))                # angle around the figure, from the side (0) to the back


def envelope(G):
    """Smooth ribs through a folded panel: the mean of its folds at fixed shares of the angle that every row covers."""
    from scipy.ndimage import gaussian_filter1d
    a = azim(G); lo, hi = a.min(1, keepdims=True), a.max(1, keepdims=True); s_ = (a - lo) / (hi - lo); w = np.exp(-((s_[:, :, None] - np.array(TRAIN_U)) / .085) ** 2); return gaussian_filter1d(np.einsum("rcd,rck->krd", G, w) / w.sum(1).T[..., None], 2, axis=1, mode="nearest")
CUT = {}                                                                         # columns and rows of the patterns that carry ribs


def chains():
    C = {}; S = dict(np.load(WORK + "/dress_surf.npz")); co = lambda n: get_co(obj(n).data); mir = np.array([-1, 1, 1.0]); links = []; seg = lambda P: np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
    # ---- hair: every bundle of the long hair is a chain, number of links by length
    B, near_ = bundles(); top_ = B_HEAD + .050; Hc = [strands(o.name) for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("YX_Hair_L0") and "CLUMP" in o.data.attributes]; Hn = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("YX_Hair_L0") and "CLUMP" in o.data.attributes]
    ring_c = []
    for (c, st_, rg), o in zip(Hc, Hn): a = np.empty(len(rg), np.int32); o.data.attributes["CLUMP"].data.foreach_get("value", a); k = np.zeros(len(c), int); k[rg] = a; ring_c.append((c, k))
    def upward(P, num):
        """A bundle that is only listed from the shoulders on is followed up to the skull: what turns stiffly with the head must not reach the shoulders."""
        q = np.vstack([c[k == num] for c, k in ring_c]); add_ = []
        for z in np.arange(top_, P[0, 2] + .025, -.035): m = np.abs(q[:, 2] - z) < .012; add_ += [np.r_[q[m][:, :2].mean(0), z]] if m.sum() > 1 else []
        return np.vstack([add_, P]) if add_ else P
    for k, b in B.items(): P = upward(np.array(b["points"], float), b["id"]); l, lo, hi = LINK.get(k.split("_")[0], LINK["back"]); C["hair_" + k] = ("head", resample(P, int(np.clip(round(seg(P) / l), lo, hi))))
    links += [("hair_" + a, "hair_" + b, f) for a, b, f in near_]
    for k, b in B.items():                                                       # a wide bundle gets a second chain through its inner half, so that the strands next to the neck and shoulder have a collider line of their own
        P = C["hair_" + k][1]; q = np.vstack([c[a == b["id"]] for c, a in ring_c]); ax_ = np.array([0, AXIS_Y]); off_ = np.zeros((len(P), 3)); far = 0
        for i, x in enumerate(P):
            m = np.abs(q[:, 2] - x[2]) < .030; u = ax_ - x[:2]; u /= np.linalg.norm(u)
            if m.sum() > 5: d = (q[m][:, :2] - x[:2]) @ u; e = np.percentile(d, 85); off_[i, :2] = u * max(e, 0); far = max(far, e if x[2] > B_HEAD - .25 else 0)
        if far > .028: from_ = np.array([np.convolve(np.pad(off_[:, a], 2, "edge"), [.12, .22, .32, .22, .12], "valid") for a in range(3)]).T; C[f"hair_{k}i"] = ("head", P + from_); links.append((f"hair_{k}", f"hair_{k}i", 1.0))
    fr = co("YX_Hair_L01_Fringe"); sf = co("YX_Hair_L02_SideFringe"); w = np.abs(fr[:, 0]).max(); lo, hi = fr[:, 2].min(), fr[:, 2].max()
    for k, x in (("C", 0), ("L", .62), ("R", -.62)): C["hair_fringe" + k] = ("head", by_height(fr[np.abs(fr[:, 0] - x * w) < .25 * w], lo + (hi - lo) * np.array((.73, .43, .09)), .008))
    m = np.abs(sf) * [1, 0, 0] + sf * [0, 1, 1]; q = frac(m[m[:, 0] > .55 * m[:, 0].max()], (.73, .51, .30, .08)); C["hair_sideL"], C["hair_sideR"] = ("head", q), ("head", q * mir); C["hair_ahoge"] = ("head", frac(co("YX_Hair_L06_TopArc"), (.19, .58, 1.0)))
    # ---- ornaments of the hair
    for i in range(9):
        if obj(f"YX_Acc_RibbonTail{i}"): t = co(f"YX_Acc_RibbonTail{i}"); P = frac(t, np.linspace(.97, .03, 13)); C[f"acc_ribbon{i}"] = ("head", resample(P, int(np.clip(round(seg(P) / .045), 3, 7))))
    for k, n in (("L", "YX_Acc_BlackStar"), ("R", "YX_Acc_CrystalFlower")): t = co(n); C["acc_bead" + k] = ("head", frac(t[t[:, 2] < np.quantile([t[:, 2].min(), t[:, 2].max()], HANG)], (1.0, .68, .36, .04)))
    # ---- skirt: a closed ring of ribs from below the waist to the hem
    sk = S["skirt"]; nu = sk.shape[1]; axis = sk[-1].mean(0); az = np.degrees(np.arctan2(sk[-1, :, 0] - axis[0], -(sk[-1, :, 1] - axis[1]))); CUT["skirt"] = []
    for i in range(SKIRT): j = int(np.argmin(np.abs((az - i * 360 / SKIRT + 180) % 360 - 180))); CUT["skirt"].append(j); g = sk[:, [(j + a) % nu for a in range(-5, 6)]].mean(1); r = int(.24 * len(g)); C[f"skirt_{i}"] = ("hips", resample(g[r:], 3)); links.append((f"skirt_{i}", f"skirt_{(i + 1) % SKIRT}", 1.0, .5))
    hem = sk[-1, :, 2].min(); CUT["hem"] = hem; st = obj("YX_Stars_Skirt")
    if st:
        q = co("YX_Stars_Skirt")[below(st, hem)]
        if len(q): c = frac(q, (1.0, .5, .02)); k = min(range(SKIRT), key=lambda i: np.linalg.norm(C[f"skirt_{i}"][1][-1] - c[0])); C["skirt_pendant"] = (f"skirt_{k}_3", c)
    # ---- train: ribs are columns of the pattern pieces, they start one hand below the waist line
    sp, bp, sm = S["side"], S["back"], S["streamer"]; pick = lambda g, u: g[:, int(round(u * (g.shape[1] - 1)))]; top = sk[0, :, 2].mean() - .09
    def rib(g, z0, k): o = np.argsort(g[:, 2]); z = np.linspace(min(z0, g[:, 2].max() - .002), g[:, 2].min() + .004, 40); return resample(np.stack([np.interp(z, g[o, 2], g[o, j]) for j in range(3)], 1), k)
    for i, g in enumerate(envelope(sp)):
        p = rib(g, top, 6); C[f"train_L{i}"], C[f"train_R{i}"] = ("hips", p), ("hips", p * mir)
        if i: links += [(f"train_{s_}{i - 1}", f"train_{s_}{i}", 1.0, .7) for s_ in "LR"]
        if i > 1: links += [(f"train_{s_}{i - 2}", f"train_{s_}{i}", .7) for s_ in "LR"]
    for n, u in enumerate(BACK_U): C[f"train_C{n}"] = ("hips", rib(pick(bp, u), top, 5)); links += [(f"train_C{n - 1}", f"train_C{n}", 1.0, .7)] if n else []
    e = "LR" if bp[-1, 0, 0] > 0 else "RL"; links += [(f"train_{e[0]}{len(TRAIN_U) - 1}", "train_C0", .3), (f"train_{e[1]}{len(TRAIN_U) - 1}", f"train_C{len(BACK_U) - 1}", .3), ("train_C1", "train_C3", .7)]
    p = sm[:-1].mean(1); p = resample(p[np.argsort(-p[:, 2])], 5); C["streamer_L"], C["streamer_R"] = ("hips", p), ("hips", p * mir)
    for k in "LR": C["bow_" + k] = ("hips", frac(co("YX_Bow_Tail" + k), np.linspace(.92, .03, 5)))
    # ---- bell of the wide sleeves: a rib at the tip, one in front of it and one behind
    sl = S["sleeve"]; nv, nu = sl.shape[:2]; c = int(np.argmin(sl[-1, :, 2])); d = int(round(.215 * nu)); CUT["sleeve"] = [c - d, c, c + d]; CUT["row"] = r = int(.31 * nv)
    for k, n, sx in (("L", "left", 1), ("R", "right", -1)):
        for i, c in enumerate(CUT["sleeve"]): C[f"sleeve_{k}{i}"] = (n + "LowerArm", resample(sl[r:, [(c + a) % nu for a in range(-3, 4)]].mean(1), 3) * [sx, 1, 1])
        links += [(f"sleeve_{k}0", f"sleeve_{k}1", 1.0, .6), (f"sleeve_{k}1", f"sleeve_{k}2", 1.0, .6), (f"sleeve_{k}0", f"sleeve_{k}2", .6)]
    ch = co("YX_Choker"); st = obj("YX_Stars_Choker"); q = co("YX_Stars_Choker")[below(st, ch[:, 2].min())]
    if len(q): f = ch[ch[:, 1] < np.percentile(ch[:, 1], 6)]; C["choker_cross"] = ("neck", np.array([(0, f[:, 1].mean(), f[:, 2].mean()), (q[:, 0].mean(), q[:, 1].mean(), q[:, 2].min() + .004)]))
    return C, links


AXIS_Y = -.012                                                                   # depth of the axis of the trunk
HANG = .50                                                                       # share of the height of star and flower from which the bead strings swing


# ------------------------------------------------------------------ colliders of the dressed figure
def fit_colliders(rig, C, R):
    """Tapered capsules, measured on the meshes: rings of short capsules round trunk, collar, skirt and train, tubes for neck, arms with
    sleeves and legs with boots.  Their ends are bound to the bones like the cloth they stand for."""
    pts, caps = [], []; names = [b.name for b in rig.data.bones]; J = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones}
    def bind(w): w = tidy(np.asarray(w)[None])[0]; k = np.argsort(-w)[:4]; return [v for i in k if w[i] > .02 for v in (names[i], round(float(w[i]), 3))]
    def soup(L):
        V, F, W = [], [], []; n = 0
        for o, keep in L:
            me = obj(o).data; v = get_co(me); f = [tuple(p.vertices) for p in me.polygons]
            if keep is not None: f = [q for q in f if all(keep[i] for i in q)]
            V.append(v); W.append(R[o]); F += [tuple(i + n for i in q) for q in f]; n += len(v)
        V, W = np.vstack(V), np.vstack(W); return BVHTree.FromPolygons([tuple(v) for v in V], F), F, W
    def add(p, r, w, more=0.0): pts.append([*np.round(p, 4).tolist(), round(float(r) + more, 4), bind(w)]); return len(pts) - 1
    def ring(Sp, z, az, r, kind, c=(0, -.012), closed=True):
        T, F, W = Sp; idx, nr = [], []
        for a in az:
            n = np.array([np.sin(np.radians(a)), -np.cos(np.radians(a)), 0]); h, nn, k, d = T.ray_cast(Vector(np.array([*c, z]) + n * .6), Vector(-n), .598)
            if h is None: idx.append(None); nr.append(n); continue
            nn = np.array(nn); nn = nn * np.sign(nn @ n) + n * .5; nr.append(nn / np.linalg.norm(nn))
            q = np.array(h); q = np.array([*c, z]) + n * max(np.linalg.norm(q[:2] - c) - r, .002); idx.append(add(q, r, W[list(F[k])].mean(0), .003))          # 3 mm: the surface bulges out between two points of the ring
        for a, i in enumerate(idx):                                              # with the outward direction: whatever gets behind the ring is pushed out again
            b = (a + 1) % len(idx)
            if i is not None and idx[b] is not None and (closed or b): v = nr[a] + nr[b]; caps.append([i, idx[b], kind] + ([] if kind == "train" else np.round(v / np.linalg.norm(v), 3).tolist()))          # the train swings far out: plain tubes, hair may lie on either side of it
        return idx
    b = obj("YX_Body"); V = get_co(b.data); ax = [names.index(s + k) for s in ("left", "right") for k in ("UpperArm", "LowerArm", "Hand")]; wa = R["YX_Body"][:, ax].sum(1); trunk = (wa < .5) & (V[:, 2] > .93)
    full, fine = np.arange(0, 360, 30.0), np.arange(0, 360, 22.5); body = [("YX_Body", trunk), ("YX_Bodice", None), ("YX_Belt1", None), ("YX_Belt2", None)]; col = body + [("YX_Collar", None), ("YX_CollarBand", None)]; bare = [("YX_Body", V[:, 2] > J["upperChest"][0][2]), ("YX_Collar", None), ("YX_CollarBand", None)]
    sp = np.array([J[k][0] for k in ("hips", "spine", "chest", "upperChest", "neck", "head")]); mid_ = lambda z: (0.0, float(np.interp(z, sp[:, 2], sp[:, 1]))); ext = lambda *n: np.vstack([get_co(obj(k).data) for k in n]); zc = ext("YX_Collar", "YX_CollarBand")[:, 2]; zk = ext("YX_Skirt")[:, 2]; hem = CUT["hem"]
    # rings at even distances: bare shoulders above the collar, collar and bust, waist, skirt, train
    A, B_, Cc = soup(bare), soup(col), soup(body); top, c1, c0 = J["neck"][0][2] + .017, zc.max(), zc.min(); even = lambda a, b, d: np.linspace(a, b, max(int(round(abs(a - b) / d)) + 1, 2))
    for z, r in zip(np.linspace(top, c1, 3), (.014, .018, .020)): ring(A, z, fine, r, "torso", mid_(z))
    for z in even(c1 - .025, c0 + .024, .032): ring(B_, z, fine, .026, "torso", mid_(z))
    for z in even(c0 - .013, zk.max() - .065, .046): ring(Cc, z, full, .032, "torso", mid_(z))
    sk = soup([("YX_Skirt", None)]); q = get_co(obj("YX_Skirt").data); q = q[q[:, 2] < hem + .03].mean(0)
    for z, r in zip(np.linspace(zk.max() - .115, hem + .012, 4), (.034, .034, .030, .024)): ring(sk, z, full, r, "skirt", (0, float(q[1])))
    tn = ["YX_TrainBack", "YX_TrainSide_L", "YX_TrainSide_R", "YX_TrainOverlay_L", "YX_TrainOverlay_R"]; tr = soup([(n, None) for n in tn]); zt = ext("YX_TrainBack")[:, 2]
    for z in np.r_[np.linspace(zt.max() - .05, zt.min() + .12, 7), zt.min() + .055, zt.min() - .010]: ring(tr, z, np.arange(62, 299, 13.0), .030 if z > zk.max() - .06 else .036, "train", (0, 0), False)
    # tubes along bones
    def tube_(kind, bone, parts, us, pc=82, dom=.5):
        h, t = J[bone]; d = t - h; l2 = d @ d; ib = names.index(bone); P, W = np.vstack([get_co(obj(n).data) for n in parts]), np.vstack([R[n] for n in parts]); u = (P - h) @ d / l2; m = W[:, ib] > dom; ids = []
        for v in us:
            q = m & (np.abs(u - v) < .14)
            if q.sum() < 8: continue
            e = P[q] - h - u[q][:, None] * d; k = (np.percentile(e, 4, 0) + np.percentile(e, 96, 0)) / 2; r = np.percentile(np.linalg.norm(e - k, axis=1), pc); w = W[q].mean(0); ids.append(add(h + d * v + k, r, w))
        caps.extend([i, j, kind] for i, j in zip(ids, ids[1:]))
    tube_("neck", "neck", ["YX_Body"], (.15, .6, 1.0), 90, .3)
    one = lambda b: np.eye(len(names))[names.index(b)]
    try: import yx_hand; H_ = yx_hand.capsules()                                 # palm and fingers of the modelled hands
    except (ImportError, AttributeError): H_ = []
    for b_, a, c, r in H_: caps.append([add(np.array(a), r, one(b_)), add(np.array(c), r, one(b_)), "hand"])
    for s, S_ in (("left", "L"), ("right", "R")):
        tube_("arm", s + "UpperArm", ["YX_Sleeve_" + S_, "YX_SleeveTierA_" + S_, "YX_SleeveTierB_" + S_], (.12, .45, .75, .97), 88); tube_("arm", s + "LowerArm", ["YX_Sleeve_" + S_, "YX_SleeveTierB_" + S_], (.10, .5, .92), 80, .4); tube_("fore", s + "LowerArm", ["YX_Body"], (.05, .5, .97), 88)
        tube_("leg", s + "UpperLeg", ["YX_Body"], (.08, .5, .96), 90); boot = [f"YX_Boot_{S_}", f"YX_BootCuff_{S_}"]; tube_("leg", s + "LowerLeg", ["YX_Body"] + boot, (.06, .4, .70, .98), 86)
        for i in range(3):
            Q = C[f"sleeve_{S_}{i}"][1]; ids = [add(q, .016, np.eye(len(names))[names.index(f"sleeve_{S_}{i}_{min(k, 3)}")]) for k, q in enumerate(Q) if k]; caps.extend([a, c, "sleeve"] for a, c in zip(ids, ids[1:]))
        if H_: continue
        # without yx_hand: palm and fingers from the joints and the vertices around them
        P, W = V, R["YX_Body"]; K = [J[s + "Hand"][0], J[s + "IndexProximal"][0], J[s + "LittleProximal"][0]]
        def dist(P, a, b): d = b - a; u = np.clip((P - a) @ d / (d @ d), 0, 1); return np.linalg.norm(P - a - u[:, None] * d, axis=1)
        m = W[:, names.index(s + "Hand")] > .6; e = np.stack([dist(P[m], K[a], K[b]) for a, b in ((0, 1), (0, 2), (1, 2))], 1).min(1) if m.any() else np.array([.011]); r = min(np.percentile(e, 85), .014); ids = [add(k, r, one(s + "Hand")) for k in K]; caps.extend([ids[a], ids[b], "hand"] for a, b in ((0, 1), (0, 2), (1, 2)))
        for F in ("Thumb", "Index", "Middle", "Ring", "Little"):
            b3 = [s + F + q for q in (("Metacarpal", "Proximal", "Distal") if F == "Thumb" else ("Proximal", "Intermediate", "Distal"))]; ids = [add(q, .006, one(b_)) for q, b_ in zip((J[b3[0]][0], J[b3[1]][0], J[b3[2]][1]), b3)]; caps.extend([a, c, "hand"] for a, c in zip(ids, ids[1:]))
    return {"pts": pts, "caps": caps}


def thickness(C, R):
    """How far the strands of a bundle lie inside of its centre line (towards the body), per bone."""
    out = {}; BU, _ = bundles()
    for k, (p, Q) in C.items():
        if not k.startswith("hair_") or k[5:].rstrip("i") not in BU: continue
        for i in range(len(Q) - 1): out[f"{k}_{i + 1}"] = []
    for n, (c, W, names) in R.items():
        for k in out:
            m = W[:, names.index(k)] > .45
            if m.any(): a, q = k.rsplit("_", 1); H, X = C[a][1][int(q) - 1], C[a][1][int(q)]; d = X - H; P = c[m]; u = np.clip((P - H) @ d / (d @ d), 0, 1); e = P - H - u[:, None] * d; inw = np.array([0, AXIS_Y, 0]) - (H + X) / 2 * [1, 1, 0]; inw /= np.linalg.norm(inw); out[k] += (e @ inw).tolist()
    return {k: float(np.clip((np.percentile(v, 96) if len(v) > 3 else 0) + .004, .005, .045)) for k, v in out.items()}


# ------------------------------------------------------------------ weights
class Weights:
    def __init__(self, bones): self.names = list(bones); self.ix = {k: i for i, k in enumerate(self.names)}; self.n = len(self.names)

    def one(self, k, bone): W = np.zeros((k, self.n)); W[:, self.ix[bone]] = 1; return W

    def chain(self, P, C, keys, base, sig, start=0.0, own=1.0):
        """Loose part: blend of the nearest two chains, along each chain from bone to bone; above the first joint the weights of `base` (n, bones).
        own < 1 draws everything towards the first chain."""
        k = len(P); D, T = np.empty((k, len(keys))), np.empty((k, len(keys)))
        for c, key in enumerate(keys):
            Q = C[key][1]; best = np.full(k, 1e9); s = np.zeros(k); m = len(Q) - 1
            for i in range(m):
                a, d = Q[i], Q[i + 1] - Q[i]; u = ((P - a) @ d) / (d @ d); u = np.clip(u, -9 if i == 0 else 0, 9 if i == m - 1 else 1); e = np.linalg.norm(P - a - np.clip(u, 0, 1)[:, None] * d, axis=1); b = e < best - 1e-7; best = np.where(b, e, best); s = np.where(b, i + u, s)
            # sideways distance only: a vertex below the last joint still belongs to it
            i = np.clip(s.astype(int), 0, m - 1); f = np.clip(s - i, -1, 3); q = Q[i] + (Q[i + 1] - Q[i]) * f[:, None]; D[:, c] = np.linalg.norm(P - q, axis=1); T[:, c] = np.minimum(s, m - .5)
        D[:, 0] *= own; o = np.argsort(D, 1)[:, :3]; d = np.take_along_axis(D, o, 1); w = np.exp(-(d - d[:, :1]) * (d + d[:, :1]) / (2 * sig ** 2)); w = np.clip(w - (w[:, 2:3] if len(keys) > 2 else 0), 0, None)[:, :2]; w /= np.maximum(w.sum(1, keepdims=True), 1e-9); return self.mix(C, keys, o[:, :min(2, len(keys))], w, T, base, start)

    @staticmethod
    def param(P, Q):
        """Position along a chain, counted in links; before the first and behind the last joint it runs on."""
        k = len(P); best = np.full(k, 1e9); s = np.zeros(k); m = len(Q) - 1
        for i in range(m): a, d = Q[i], Q[i + 1] - Q[i]; u = ((P - a) @ d) / (d @ d); u = np.clip(u, -9 if i == 0 else 0, 9 if i == m - 1 else 1); e = np.linalg.norm(P - a - np.clip(u, 0, 1)[:, None] * d, axis=1); b = e < best - 1e-7; best = np.where(b, e, best); s = np.where(b, i + u, s)
        return np.minimum(s, m - .5)

    def pattern(self, C, keys, G, cols, P, base, start=0.0, closed=False):
        """Cloth cut from a pattern grid (rows, columns, 3) whose ribs are the given columns: every point hangs between the two ribs beside it on
        the pattern, not beside it in space, so folds stay apart and both sides of the cloth move alike."""
        from scipy.spatial import cKDTree
        nv, nu = G.shape[:2]; i, j = np.unravel_index(cKDTree(G.reshape(-1, 3)).query(P)[1], (nv, nu)); m = len(cols); cols = np.asarray(cols, float); R = np.stack([self.param(G[:, int(round(c)) % nu], C[k][1]) for c, k in zip(cols, keys)], 1)
        if closed: x = (j - cols[0]) % nu; e = np.r_[(cols - cols[0]) % nu, nu]; a = np.clip(np.searchsorted(e, x, "right") - 1, 0, m - 1); f = (x - e[a]) / np.maximum(e[a + 1] - e[a], 1e-9); b = (a + 1) % m
        else: a = np.clip(np.searchsorted(cols, j, "right") - 1, 0, m - 2); f = np.clip((j - cols[a]) / (cols[a + 1] - cols[a]), 0, 1); b = a + 1
        f = smoothstep(0, 1, f); return self.mix(C, keys, np.stack([a, b], 1), np.stack([1 - f, f], 1), R[i], base, start), i, j

    def mix(self, C, keys, o, w, T, base, start=0.0):
        """Chains o (n, 2) with shares w at the positions T (n, chains)."""
        k = len(o); W = np.zeros((k, self.n)); r = np.arange(k)
        for j in range(o.shape[1]):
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
    ribs = [k for k in C if k.startswith("skirt_") and k != "skirt_pendant"]; tr = {s: [f"train_{s}{i}" for i in range(len(TRAIN_U))] for s in "LR"}; HS = {}
    BU, NB = bundles(); by_id = {b["id"]: "hair_" + k for k, b in BU.items()}; nbr = {}
    for a, b, _ in NB: nbr.setdefault("hair_" + a, []).append("hair_" + b); nbr.setdefault("hair_" + b, []).append("hair_" + a)
    def f_hair(n, short=(), sig=.03):
        """Hair: one set of weights per ring of a strand, so that strands bend but never get squashed or torn.  A strand hangs on the chain of its
        bundle (attribute CLUMP) and a little on the neighbouring ones; short hair of the head uses the chains `short`."""
        c, s, rg = strands(n); me = obj(n).data; cl = np.zeros(len(rg), np.int32); H = Q.one(len(c), "head"); W = H.copy(); left = np.bincount(s, c[:, 0])[s] > 0
        if "CLUMP" in me.attributes: me.attributes["CLUMP"].data.foreach_get("value", cl)
        cr = np.zeros(len(c), int); cr[rg] = cl
        for k in np.unique(cr):
            m = cr == k
            if k in by_id:
                me_ = by_id[k]; K = [me_] + ([me_ + "i"] if me_ + "i" in C else []) + ([] if me_.startswith("hair_front") else nbr.get(me_, [])); K += [q + "i" for q in K[1:] if q + "i" in C and q + "i" not in K]; q = np.flatnonzero(m); T_ = np.stack([Q.param(c[q], C[a][1]) for a in K], 1); D_ = np.empty((len(q), len(K)))
                for a, b_ in enumerate(K):
                    P_c = C[b_][1]; u = np.clip(T_[:, a], 0, len(P_c) - 1 - 1e-6); e = u.astype(int); D_[:, a] = np.linalg.norm(c[q] - P_c[e] - (P_c[e + 1] - P_c[e]) * (u - e)[:, None], axis=1)
                for v in np.unique(s[q]):                                        # the two chains nearest to the strand as a whole: it never changes its chain on the way down
                    z = s[q] == v; f = (T_[z] > -.2).any(1); d = D_[z][f if f.any() else slice(None)].mean(0); d[0] *= .85; o_ = np.argsort(d)[:2]; w = np.exp(-(d[o_] - d[o_[0]]) * (d[o_] + d[o_[0]]) / (2 * max(sig, .04) ** 2)); w /= w.sum(); g = q[z]; W[g] = Q.mix(C, K, np.tile(o_, (len(g), 1)), np.tile(w, (len(g), 1)), T_[z], H[g])
            elif short:
                for S_, q in (("L", m & left), ("R", m & ~left)):
                    if q.any(): W[q] = Q.chain(c[q], C, [a for a in short if not a.startswith("hair_side") or a.endswith(S_)], H[q], sig)
        W = tidy(W); HS[n] = (c, W, Q.names); return W[rg]
    from scipy.spatial import cKDTree
    DS = dict(np.load(WORK + "/dress_surf.npz")); mir = np.array([-1, 1, 1.0]); MID = {}
    def mid(P): n = len(P) // 2; return (P[:n] + P[n:]) / 2
    def both(name, W):
        """The same weights for the outside and the inside of a double layered cloth; kept for everything that is sewn to it."""
        MID[name] = (cKDTree(mid(get_co(obj(name).data))), W); return np.vstack([W, W])
    def follow(P, names_):
        """Lining, overlay, piping, chains: like the nearest point of the cloth they belong to."""
        q = [MID[n] for n in names_]; d = np.stack([t.query(P)[0] for t, _ in q], 1).argmin(1); W = np.zeros((len(P), N))
        for i, (t, w) in enumerate(q):
            if (d == i).any(): dd, j = t.query(P[d == i], k=3); f = 1 / (dd + 1e-4); W[d == i] = (w[j] * (f / f.sum(1, keepdims=True))[..., None]).sum(1)
        return W
    def f_skirt(P): m = mid(P); return both("YX_Skirt", Q.pattern(C, ribs, DS["skirt"], CUT["skirt"], m, torso(m), -.35, True)[0])
    def f_train(P, k):
        """Folded side panel, its lining and overlay: one smooth function of angle and height for all of them, so that the layers cannot cross."""
        K = np.stack([np.interp(P[:, 2], C[q][1][::-1, 2], azim(C[q][1][::-1])) for q in tr[k]], 1); a = azim(P); m = len(tr[k]); i = np.clip((a[:, None] >= K).sum(1) - 1, 0, m - 2); r = np.arange(len(P)); f = smoothstep(0, 1, np.clip((a - K[r, i]) / np.maximum(K[r, i + 1] - K[r, i], 1e-6), 0, 1))
        return Q.mix(C, tr[k], np.stack([i, i + 1], 1), np.stack([1 - f, f], 1), np.stack([Q.param(P, C[q][1]) for q in tr[k]], 1), torso(P), -.2)
    def f_side(P, k): return both("YX_TrainSide_" + k, f_train(mid(P), k))
    def f_panel(P): m = mid(P); g = DS["back"]; K = [f"train_C{i}" for i in range(len(BACK_U))]; return both("YX_TrainBack", Q.pattern(C, K, g, [u * (g.shape[1] - 1) for u in BACK_U], m, torso(m), -.2)[0])
    def f_arm(P, k):
        S = {"L": "left", "R": "right"}[k]; sx = 1 if k == "L" else -1; W = near(P, "arm" + k, (V[:, 0] * sx > .02) & (wa > .30)); hd = [i for i, n in enumerate(Q.names) if n.startswith(S) and (n.endswith("Hand") or any(z in n for z in ("Thumb", "Index", "Middle", "Ring", "Little")))]; W[:, ix[S + "LowerArm"]] += W[:, hd].sum(1); W[:, hd] = 0; return W
    def f_tier(P, k):
        """Flounces over the elbow: they pass from upper to lower arm in one long, soft bow and never fold into the crook of the arm."""
        W = diffuse(f_arm(P, k), obj(f"YX_SleeveTierB_{k}").data, 12) if len(P) == len(obj(f"YX_SleeveTierB_{k}").data.vertices) else f_arm(P, k); S_ = {"L": "left", "R": "right"}[k]; a, b = ix[S_ + "UpperArm"], ix[S_ + "LowerArm"]; z = rig.data.bones[S_ + "LowerArm"].head_local[2]; t = W[:, a] + W[:, b]; f = .62 * smoothstep(z + .050, z - .085, P[:, 2]); W[:, a], W[:, b] = t * (1 - f), t * f; return W
    def f_sleeve(P, k):
        """Bell of the sleeve: the lower half hangs on its three ribs, the upper half rides on the forearm."""
        m = mid(P); W = f_arm(m, k); X, i, j = Q.pattern(C, [f"sleeve_{k}{i}" for i in range(3)], DS["sleeve"] * (mir if k == "R" else 1), CUT["sleeve"], m, W); a, _, b = CUT["sleeve"]; e = DS["sleeve"].shape[1] * .23; r = CUT["row"]; g = (smoothstep(a - e, a - 2, j) * smoothstep(b + e, b + 2, j) * smoothstep(r - 7, r + 13, i))[:, None]; return both("YX_Sleeve_" + k, W * (1 - g) + X * g)
    SEWN = ["YX_TrainSide_L", "YX_TrainSide_R", "YX_TrainOverlay_L", "YX_TrainOverlay_R", "YX_Streamer_L", "YX_Streamer_R", "YX_TrainBack"]
    R = {}
    def put(name, W, it=0, rigid=False):
        o = obj(name)
        if o is None: return
        if rigid: n, lab = components(o.data); M = np.zeros((n, N)); np.add.at(M, lab, W); c = np.bincount(lab, minlength=n); W = (M / c[:, None])[lab]
        elif it: W = diffuse(W, o.data, it)
        assign(o, W, Q.names); R[name] = W
    P_ = lambda n: get_co(obj(n).data)
    hangs = lambda P: (P[:, 2] < P[:, 2].min() + (HANG + .03) * np.ptp(P[:, 2]))[:, None]
    for o in sorted([o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("YX_")], key=lambda o: o.name.startswith(("YX_Piping", "YX_Stars"))):          # cloth first, then what is sewn to it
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
        elif n.startswith("YX_Stars_Choker"): m = below(o, P_("YX_Choker")[:, 2].min())[:, None]; put(n, head_w(P) if "choker_cross" not in C else np.where(m, Q.chain(P, C, ["choker_cross"], Q.one(len(P), "neck"), .05, -.5), head_w(P)), rigid=True)
        elif n.startswith(("YX_Bodice", "YX_Piping_Bodice")): put(n, f_bodice(P))
        elif n.startswith("YX_Belt"): put(n, torso(P), 6)
        elif n.startswith(("YX_Stars_Belt", "YX_Stars_CollarBrooch")): put(n, torso(P), rigid=True)
        elif n.startswith("YX_Bow_Tail"): put(n, Q.chain(P, C, ["bow_" + n[-1]], torso(P), .05))
        elif n.startswith("YX_Bow"): put(n, torso(P), rigid=True)
        elif n in ("YX_Collar", "YX_CollarBand", "YX_Piping_Collar"): put(n, f_collar(P, near, Q, V, wa), 14 if n == "YX_Collar" else 6)
        elif n == "YX_Stars_Collar": put(n, f_collar(P, near, Q, V, wa), rigid=True)
        elif n == "YX_Skirt": put(n, f_skirt(P))
        elif n == "YX_Petticoat": put(n, Q.chain(P, C, ribs, torso(P), .034, -.35), 2)
        elif n.startswith("YX_Piping_Skirt"): put(n, follow(P, ["YX_Skirt"]))
        elif n == "YX_Stars_Skirt": W = follow(P, ["YX_Skirt"]); m = below(o, CUT["hem"]) if "skirt_pendant" in C else np.zeros(len(P), bool); W[m] = Q.chain(P[m], C, ["skirt_pendant"], Q.one(int(m.sum()), C["skirt_pendant"][0]), .05); put(n, W, rigid=True)
        elif n.startswith("YX_SleeveTier"): W = f_tier(P, n[-1]); h = len(P) // 2; put(n, both(n, (W[:h] + W[h:]) / 2))
        elif n.startswith("YX_Sleeve_"): put(n, f_sleeve(P, n[-1]))
        elif n in ("YX_Piping_Sleeve", "YX_Stars_Sleeve"): put(n, follow(P, ["YX_Sleeve_L", "YX_Sleeve_R", "YX_SleeveTierA_L", "YX_SleeveTierA_R", "YX_SleeveTierB_L", "YX_SleeveTierB_R"]), rigid="Stars" in n)
        elif n == "YX_TrainBack": put(n, f_panel(P))
        elif n == "YX_Piping_TrainBack": put(n, follow(P, ["YX_TrainBack"]))
        elif n.startswith("YX_TrainSide_"): put(n, f_side(P, n[-1]))
        elif n.startswith(("YX_TrainLining_", "YX_TrainOverlay_")): put(n, both(n, f_train(mid(P), n[-1])))
        elif n.startswith("YX_Piping_Train"): put(n, follow(P, SEWN))
        elif n == "YX_Stars_Train": put(n, follow(P, SEWN), rigid=True)
        elif n.startswith("YX_Streamer"): put(n, both(n, Q.chain(mid(P), C, ["streamer_" + n[-1]], Q.one(len(P) // 2, "hips"), .05)))
        elif n.startswith("YX_Boot"):
            W = np.zeros((len(P), N))
            for sx, S in ((1, "left"), (-1, "right")):
                m = np.full(len(P), n[-1] == S[0].upper()) if n[-2:] in ("_L", "_R") else P[:, 0] * sx > 0
                if m.any(): W[m] = f_boot(P[m], S, Q, rig)
            put(n, W, 0, rigid="Stars" in n or "Heel" in n)
        elif n.startswith("YX_Hair_L01"): put(n, f_hair(n, ["hair_fringeC", "hair_fringeL", "hair_fringeR"], .020))
        elif n.startswith("YX_Hair_L02"): put(n, f_hair(n, ["hair_sideL", "hair_sideR"], .03))
        elif n.startswith("YX_Hair_L06"): put(n, f_hair(n, ["hair_ahoge"], .05))
        elif n.startswith("YX_Hair_"): put(n, f_hair(n))
        elif n.startswith("YX_Acc_RibbonTail"): put(n, Q.chain(P, C, ["acc_ribbon" + n[-1]], Q.one(len(P), "head"), .05))
        elif n == "YX_Acc_BlackStar": put(n, np.where(hangs(P), Q.chain(P, C, ["acc_beadL"], Q.one(len(P), "head"), .05), Q.one(len(P), "head")), rigid=True)
        elif n == "YX_Acc_CrystalFlower": put(n, np.where(hangs(P), Q.chain(P, C, ["acc_beadR"], Q.one(len(P), "head"), .05), Q.one(len(P), "head")), rigid=True)
        elif n.startswith("YX_Acc"): put(n, Q.one(len(P), "head"))
        else: print("no weights:", n)
    return R, HS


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
    B = skeleton(V, vs, W, names); C, links = chains(); rig = armature(B, C); R, HS = skin(rig, C)
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("YX_")]:
        m = o.modifiers.get("YX_Armature") or o.modifiers.new("YX_Armature", "ARMATURE"); m.object = rig; o.modifiers.move(o.modifiers.find("YX_Armature"), 0); o.parent = rig
    import yx_physics; T = yx_physics.table(C, {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones}, fit_colliders(rig, C, R), thickness(C, HS), links, [([f"skirt_{i}" for i in range(SKIRT)], True), ([f"train_C{i}" for i in range(len(BACK_U))], False)] + [([f"train_{s_}{i}" for i in range(len(TRAIN_U))], False) for s_ in "LR"] + [([f"sleeve_{s_}{i}" for i in range(3)], False) for s_ in "LR"]); json.dump(T, open(HERE + "/data/physics.json", "w"), ensure_ascii=False, separators=(",", ":")); print("physics", len(T["bones"]), "links", sum(map(len, T["threads"])), "threads", len(T["caps"]), "capsules")
    print("bones", len(rig.data.bones), "humanoid", len(B), "chains", len(C)); return rig, B, C


if __name__ == "__main__":
    rig, B, C = run()
    if "v" in sys.argv: [print(k, np.round(h, 3).tolist(), np.round(t, 3).tolist()) for k, (h, t, p) in B.items() if not k.startswith("right")]; [print(k, p, np.round(Q[0], 3).tolist(), np.round(Q[-1], 3).tolist(), len(Q) - 1) for k, (p, Q) in C.items()]
