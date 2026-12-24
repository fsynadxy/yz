# -*- coding: utf-8 -*-
"""Build the YX_Body object (skin + fitted base layer) and cache its arrays for the garment fitting."""
import importlib
import numpy as np
import yx_common; from yx_common import *
import yx_body as BD


def build():
    P, F, I = BD.build(); V, F2, vs = BD.trimmed(P, F, I)
    uv_all = BD.uvs(); luv = []; k = 0; keep = set(vs.tolist()); idx = {int(v): i for i, v in enumerate(vs)}
    fs = {tuple(f) for f in F2}
    for f in F:
        n = len(f)
        if all(i in idx for i in f) and tuple(idx[i] for i in f) in fs: luv.append(uv_all[k:k + n])
        k += n
    luv = np.concatenate(luv)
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
        blob((s * .232, -.05, .875), (.045, .05, .035), (.960, .865, .885), .5)       # knuckles
        blob((s * .240, -.055, .805), (.05, .05, .035), (.955, .840, .868), .65)      # finger tips
        blob((s * .040, -.060, 1.386), (.045, .03, .010), (.965, .905, .925), .30)    # clavicle shade
        blob((s * .012, -.045, 1.383), (.010, .02, .012), (.930, .840, .872), .45)
    g = np.exp(-((z - .870) / .045) ** 2) * (z < .95); c *= 1 - g[:, None] * np.array([.055, .085, .055])
    gn = np.clip((z - 1.395) / .03, 0, 1); c = c * (1 - gn[:, None]) + c * np.array([.925, .870, .905]) * gn[:, None]
    inner = np.exp(-((ax - .004) / .010) ** 2) * np.clip((.88 - z) / .05, 0, 1) * np.clip((z - .22) / .1, 0, 1); c *= 1 - inner[:, None] * np.array([.05, .085, .055])
    # finger nails: soft pink, glossy edge
    import json
    ng = json.load(open(BD.HERE + "/data/mh_groups.json")); nail = np.isin(vs, ng["fingernails"])
    c[nail] = np.array([.965, .835, .862])
    srgb2lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    col[:, :3] = srgb2lin(np.clip(c, 0, 1)); set_attr(me, "Col", col)
    set_attr(me, "AO", np.ones(len(V)))
    arm = I["warm"][vs]; np.savez_compressed(WORK + "/body_cache.npz", V=V, F=np.array([list(f) + [-1] * (4 - len(f)) for f in F2]), warm=arm, whand=I["whand"][vs])
    return o


def shorts(mats):
    """Fitted safety shorts under the pleated skirt, offset from the body faces so they follow every pose."""
    o = bpy.data.objects["YX_Body"]; me = o.data; V = get_co(me); n = np.empty(len(V) * 3); me.vertices.foreach_get("normal", n); n = n.reshape(-1, 3); w = np.load(WORK + "/body_cache.npz")["warm"]
    F = [tuple(p.vertices) for p in me.polygons]; k = (V[:, 2] > .918) & (V[:, 2] < 1.168) & (w < .4); F = [f for f in F if all(k[i] for i in f)]; u = sorted({i for f in F for i in f}); m = {v: i for i, v in enumerate(u)}
    P = V[u] + n[u] * .0022; G = [[m[i] for i in f] for f in F]
    # leg openings: order the border loops and even out their steps
    from yx_geo import tube, Bag
    from scipy.ndimage import gaussian_filter1d
    e = {}
    for f in G:
        for i in range(len(f)): a = tuple(sorted((f[i], f[(i + 1) % len(f)]))); e[a] = e.get(a, 0) + 1
    nb = {}
    for (a, b), c in e.items():
        if c == 1 and P[a, 2] < .965: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    seen = set(); loops = []
    for s in list(nb):
        if s in seen: continue
        L = [s]; seen.add(s)
        while True:
            q = [x for x in nb[L[-1]] if x not in seen]
            if not q: break
            L.append(q[0]); seen.add(q[0])
        if len(L) > 8: loops.append(L); P[L] = gaussian_filter1d(P[L], 3.0, axis=0, mode="wrap")
    r = mesh_obj("YX_Shorts", P, G, uvs=np.c_[P[:, 0] * 3 + .5, P[:, 2] * 3 % 1], collection="YX_Dress", mats=[mats["white_in"]]); set_attr(r.data, "AO", np.ones(len(P))); B = Bag()
    for L in loops: t, f = tube(P[np.array(L + [L[0]])], .0016, 5, caps=False); B.add(t, f)
    B.make("YX_ShortsHem", "YX_Dress", [mats["leather"]]); return r
