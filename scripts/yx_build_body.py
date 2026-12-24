# -*- coding: utf-8 -*-
"""Build the YX_Body object (skin + fitted base layer) and cache its arrays for the garment fitting."""
import importlib
import numpy as np
import yx_common; from yx_common import *
import yx_body as BD


from yx_parts import suit_top


def build(mats=None):
    P, F, I = BD.build(); V, F2, vs = BD.trimmed(P, F, I); warm, whand = I["warm"][vs], I["whand"][vs]
    uv_all = BD.uvs(); luv = []; k = 0; keep = set(vs.tolist()); idx = {int(v): i for i, v in enumerate(vs)}
    fs = {tuple(f) for f in F2}
    for f in F:
        n = len(f)
        if all(i in idx for i in f) and tuple(idx[i] for i in f) in fs: luv.append(uv_all[k:k + n])
        k += n
    import yx_hand; importlib.reload(yx_hand); hand = yx_hand.graft(V, F2, vs, luv, warm, whand); yx_hand.save(WORK + "/hand_cache.npz", hand); V, F2, vs, warm, whand = (hand[q] for q in ("V", "F", "vs", "warm", "whand")); luv = np.concatenate(hand["UV"])          # the modelled hands replace those of the base mesh
    o = mesh_obj("YX_Body", V, F2, uvs=luv, collection="YX_Body")
    me = o.data; assert len(luv) == len(me.loops), (len(luv), len(me.loops))
    x, y, z = V.T; ax = np.abs(x)
    # painted skin tint: warm knees, knuckles, shoulders, elbows; cool shade under the skirt and jaw
    col = np.ones((len(V), 4), np.float32); base = np.array([0.980, 0.934, 0.945])
    c = np.tile(base, (len(V), 1))
    def blob(p, r, rgb, a):
        d = np.linalg.norm((V - np.array(p)) / np.array(r), axis=1); w = np.exp(-d ** 2)[:, None] * a
        c[:] = c * (1 - w) + np.array(rgb) * w
    for s in (-1, 1):
        blob((s * .038, -.10, .635), (.045, .06, .055), (.968, .885, .903), .50)      # knee
        blob((s * .110, -.02, 1.375), (.045, .05, .035), (.972, .902, .916), .45)     # shoulder
        blob((s * .150, .02, 1.150), (.04, .04, .04), (.957, .855, .878), .5)         # elbow
        blob((s * .040, -.060, 1.386), (.045, .03, .010), (.965, .905, .925), .30)    # clavicle shade
        blob((s * .012, -.045, 1.383), (.010, .02, .012), (.930, .840, .872), .45)
    gn = np.clip((z - 1.395) / .03, 0, 1); c = c * (1 - gn[:, None]) + c * np.array([1.002, .989, .993]) * gn[:, None]
    inner = np.exp(-((ax - .004) / .010) ** 2) * np.clip((.88 - z) / .05, 0, 1) * np.clip((z - .22) / .1, 0, 1); c *= 1 - inner[:, None] * np.array([.05, .085, .055])
    # hands: tints of the hand model
    for i, q in zip(hand["idx"], hand["col"]): c[i] = q
    srgb2lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    col[:, :3] = srgb2lin(np.clip(c, 0, 1)); col[:, 3] = 1 - warm; set_attr(me, "Col", col)
    set_attr(me, "AO", np.ones(len(V)))
    np.savez_compressed(WORK + "/body_cache.npz", V=V, F=np.array([list(f) + [-1] * (5 - len(f)) for f in F2]), warm=warm, whand=whand, vs=vs)
    NV, NF, NM, k = [], [], [], 0                                                # finger nails: plates with a small painted light
    for v, f, m, _ in hand["nails"]: NV.append(v); NF += [[i + k for i in q] for q in f]; NM += list(m); k += len(v)
    n = mesh_obj("YX_HandNails", np.vstack(NV), NF, uvs=np.zeros((k, 2)), collection="YX_Body", mats=mats, mat_index=NM); set_attr(n.data, "AO", np.ones(k))
    return o, n


FOOT = ([-.14, -.10, -.06, -.01, .04, .09], [.7337, .7189, .6965, .8585, .9993, 1.0], [.1914, -.0021, -.2245, .0068, .0378, .0006], -.4964, .9149, -.445, -1.7907)          # depth knots; width; shift (cm); toes: drop (cm), height, forward (cm); instep forward (cm)


def fit_feet():
    """The boots are cut narrower than the bare foot.  A smooth narrowing (found by a search that ray-tests every vertex against the boot)
    puts the whole foot inside, so that the body can stay complete under the boots."""
    from scipy.interpolate import PchipInterpolator
    o = bpy.data.objects["YX_Body"]; me = o.data; P = get_co(me); yk, sx, dx, tz, th, ty, iy = FOOT; sg = np.where(P[:, 0] < 0, -1.0, 1.0); x = np.abs(P[:, 0]); low = P[:, 2] < .292
    f = smoothstep(.20, .09, P[:, 2]) * low; y = np.clip(P[:, 1], yk[0], yk[-1]); toe = smoothstep(-.02, -.075, P[:, 1]); Q = P.copy(); c = .030
    Q[:, 0] = np.maximum(x * (1 - f) + (c + (x - c) * PchipInterpolator(yk, sx)(y) + PchipInterpolator(yk, dx)(y) * .01) * f, 0) * sg; Q[:, 2] += toe * f * (tz * .01 + (P[:, 2] - .012) * (th - 1)); Q[:, 1] += toe * f * ty * .01 + f * (1 - toe) * iy * .01
    me.vertices.foreach_set("co", Q.ravel()); me.update()


def on_body(lo, hi, gap, top):
    """Stretch cloth cut out of the body surface between two level curves lo(phi, x, y) and hi(phi, x, y) -> points, faces, border loops.
    Smoothed like stretched jersey, never under the skin; the borders lie exactly on the curves.  gap: offset (m), top: largest offset."""
    from mathutils.bvhtree import BVHTree
    from scipy.ndimage import gaussian_filter1d
    o = bpy.data.objects["YX_Body"]; me = o.data; V = get_co(me); n = np.empty(len(V) * 3); me.vertices.foreach_get("normal", n); n = n.reshape(-1, 3); w = np.load(WORK + "/body_cache.npz")["warm"]; F = [tuple(p.vertices) for p in me.polygons]; tree = BVHTree.FromPolygons([tuple(v) for v in V], F)
    ph = lambda P: np.degrees(np.abs(np.arctan2(P[:, 0], -(P[:, 1] + .030)))); L0, H0 = lo(ph(V), V[:, 0], V[:, 1]), hi(ph(V), V[:, 0], V[:, 1]); k = (V[:, 2] > L0 - .001) & (V[:, 2] < H0 + .001) & (w < .4); F = [f for f in F if all(k[i] for i in f)]; u = sorted({i for f in F for i in f}); m = {v: i for i, v in enumerate(u)}; B0, N0 = V[u], n[u]; G = [[m[i] for i in f] for f in F]
    e = {}
    for f in G:
        for i in range(len(f)): a = tuple(sorted((f[i], f[(i + 1) % len(f)]))); e[a] = e.get(a, 0) + 1
    E = np.array(list(e)); deg = np.bincount(E.ravel(), minlength=len(B0)).astype(float); nb = {}
    for (a, b), c in e.items():
        if c == 1: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    seen = set(); loops = []
    for s in list(nb):
        if s in seen: continue
        L = [s]; seen.add(s)
        while True:
            q = [x for x in nb[L[-1]] if x not in seen]
            if not q: break
            L.append(q[0]); seen.add(q[0])
        if len(L) > 8: loops.append(L)
    for L in loops:                                                              # borders: onto the level curve, evened out, back onto the skin
        P = B0[L].copy()
        for _ in range(3):
            up = P[:, 2].mean() > (L0.mean() + H0.mean()) / 2; P[:, 2] = (hi if up else lo)(ph(P), P[:, 0], P[:, 1]); P = gaussian_filter1d(P, 1.6, axis=0, mode="wrap")
            for i, p in enumerate(P): q, nn, _, _ = tree.find_nearest(Vector(p)); P[i] = q; N0[L[i]] = nn
        B0[L] = P
    P = B0 + N0 * gap
    for _ in range(26):
        S = np.zeros_like(P); np.add.at(S, E[:, 0], P[E[:, 1]]); np.add.at(S, E[:, 1], P[E[:, 0]]); P = P + .5 * (S / deg[:, None] - P)
        for L in loops: P[L] = B0[L] + N0[L] * gap
        d = ((P - B0) * N0).sum(1); P = P + N0 * (np.clip(d, gap, top) - d)[:, None]
    return P, G, loops


def underwear(mats):
    """Plain two-piece underwear of the base model: strapless top and short trunks, white jersey with a lavender binding.  It stays on under every garment."""
    from yx_geo import tube, Bag
    from scipy.interpolate import CubicSpline; from scipy.ndimage import gaussian_filter1d; from mathutils.bvhtree import BVHTree
    skin = bpy.data.objects["YX_Body"].data; S = get_co(skin); tree = BVHTree.FromPolygons([tuple(v) for v in S], [tuple(p.vertices) for p in skin.polygons])
    st = lambda a, b, x: smoothstep(a, b, x)
    leg = lambda ph, x, y: .8845 + .016 * st(.050, .110, np.abs(x)) + .008 * st(.0, .05, y)
    for name, (P, G, loops), r in (("YX_UnderShorts", on_body(leg, lambda ph, x, y: np.full(len(ph), 1.102), .0018, .0030), .0017), ("YX_UnderTop", on_body(lambda ph, x, y: 1.084 + .004 * np.cos(np.radians(ph)), lambda ph, x, y: suit_top(ph), .0017, .0028), .0017)):
        k = st(1.066, 1.080, P[:, 2]) * .0013 if name.endswith("Shorts") else st(1.092, 1.108, P[:, 2]) * st(1.185, 1.160, P[:, 2]) * .0011; d = np.c_[P[:, 0], P[:, 1] - .004]; P = P - np.c_[d / np.linalg.norm(d, axis=1, keepdims=True) * k[:, None], np.zeros(len(P))]          # close fit below the belts
        B = Bag(); B.add(P, G, np.c_[P[:, 0] * 3 + .5, P[:, 2] * 3 % 1])
        for L in loops:
            if name.endswith("Shorts") and P[L][:, 2].mean() > 1.0: continue                          # waist: lies under the hem of the top
            q = P[np.array(L[-3:] + L + L[:4])]; u = np.arange(len(q)); q = CubicSpline(u, q)(np.linspace(3, len(L) + 3, 3 * len(L) + 1))          # finer than the skin below, laid onto it
            for i, x in enumerate(q): h, nn, _, _ = tree.find_nearest(Vector(x)); q[i] = np.array(h) + np.array(nn) * .0021
            q = gaussian_filter1d(q[:-1], 1.0, axis=0, mode="wrap"); t, f = tube(np.vstack([q, q[:1]]), r, 5, caps=False); B.add(t, f, m=1)
        o = B.make(name, "YX_Dress", [mats["under"], mats["under_trim"]]); me = o.data
        # plain cloth: the front and back panels are shaded like one smooth drum, without any modelling below
        V = get_co(me); N = np.empty(len(V) * 3, np.float32); me.vertex_normals.foreach_get("vector", N); N = N.reshape(-1, 3); D = np.c_[V[:, 0] / .115 ** 2, np.where(np.where((np.abs(V[:, 0]) < .045) & (V[:, 2] < .935), N[:, 1], V[:, 1] - .004) > 0, 1, -1) * np.maximum(np.abs(V[:, 1] - .004), .045 * st(.060, .020, np.abs(V[:, 0]))) / .085 ** 2, np.zeros(len(V))]; D /= np.linalg.norm(D, axis=1, keepdims=True); k = (st(1.060, .985, V[:, 2]) * .9)[:, None] if name.endswith("Shorts") else np.zeros((len(V), 1))
        N = N * (1 - k) + D * k; me.normals_split_custom_set_from_vertices((N / np.linalg.norm(N, axis=1, keepdims=True)).tolist())
    # the skin below lies 3 mm deeper: it can never show through, whatever the pose
    if not skin.get("yx_inset"):
        n = np.empty(len(S) * 3, np.float32); skin.vertices.foreach_get("normal", n); n = n.reshape(-1, 3); w = np.load(WORK + "/body_cache.npz")["warm"]; ph = np.degrees(np.abs(np.arctan2(S[:, 0], -(S[:, 1] + .030)))); a, b = leg(ph, S[:, 0], S[:, 1]), suit_top(ph); d = .0030 * st(.001, .012, S[:, 2] - a) * st(.001, .012, b - S[:, 2]) * (w < .4)
        set_co(skin, S - n * d[:, None]); skin["yx_inset"] = 1
