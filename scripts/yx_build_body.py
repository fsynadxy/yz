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
    gn = np.clip((z - 1.395) / .03, 0, 1); c = c * (1 - gn[:, None]) + c * np.array([1.002, .989, .993]) * gn[:, None]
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


FOOT = ([-.14, -.10, -.06, -.01, .04, .09], [.7337, .7189, .6965, .8585, .9993, 1.0], [.1914, -.0021, -.2245, .0068, .0378, .0006], -.4964, .9149, -.445, -1.7907)          # depth knots; width; shift (cm); toes: drop (cm), height, forward (cm); instep forward (cm)


def fit_feet():
    """The boots are cut narrower than the bare foot.  A smooth narrowing (found by a search that ray-tests every vertex against the boot)
    puts the whole foot inside, so that the body can stay complete under the boots."""
    from scipy.interpolate import PchipInterpolator
    o = bpy.data.objects["YX_Body"]; me = o.data; P = get_co(me); yk, sx, dx, tz, th, ty, iy = FOOT; sg = np.where(P[:, 0] < 0, -1.0, 1.0); x = np.abs(P[:, 0]); low = P[:, 2] < .292
    f = smoothstep(.20, .09, P[:, 2]) * low; y = np.clip(P[:, 1], yk[0], yk[-1]); toe = smoothstep(-.02, -.075, P[:, 1]); Q = P.copy(); c = .030
    Q[:, 0] = np.maximum(x * (1 - f) + (c + (x - c) * PchipInterpolator(yk, sx)(y) + PchipInterpolator(yk, dx)(y) * .01) * f, 0) * sg; Q[:, 2] += toe * f * (tz * .01 + (P[:, 2] - .012) * (th - 1)); Q[:, 1] += toe * f * ty * .01 + f * (1 - toe) * iy * .01
    me.vertices.foreach_set("co", Q.ravel()); me.update()


def base_suit(mats, lo=.918, hi=1.297):
    """Strapless one-piece worn directly on the body under every garment: offset from the body faces, smoothed like stretched cloth."""
    from yx_geo import tube, Bag
    from scipy.ndimage import gaussian_filter1d
    o = bpy.data.objects["YX_Body"]; me = o.data; V = get_co(me); n = np.empty(len(V) * 3); me.vertices.foreach_get("normal", n); n = n.reshape(-1, 3); w = np.load(WORK + "/body_cache.npz")["warm"]
    F = [tuple(p.vertices) for p in me.polygons]; phi = np.degrees(np.abs(np.arctan2(V[:, 0], -(V[:, 1] + .030)))); top = hi + np.interp(phi, [0, 48, 72, 88, 104, 128, 180], [0, 0, -.022, -.038, -.036, -.018, -.012]); k = (V[:, 2] > lo) & (V[:, 2] < top) & (w < .4); F = [f for f in F if all(k[i] for i in f)]; u = sorted({i for f in F for i in f}); m = {v: i for i, v in enumerate(u)}; B0, N0 = V[u], n[u]; G = [[m[i] for i in f] for f in F]; P = B0 + N0 * .0012
    e = {}
    for f in G:
        for i in range(len(f)): a = tuple(sorted((f[i], f[(i + 1) % len(f)]))); e[a] = e.get(a, 0) + 1
    E = np.array(list(e)); deg = np.bincount(E.ravel(), minlength=len(P)).astype(float); nb = {}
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
    for _ in range(26):                                                          # stretch: smooth, but never under the skin
        S = np.zeros_like(P); np.add.at(S, E[:, 0], P[E[:, 1]]); np.add.at(S, E[:, 1], P[E[:, 0]]); P = P + .5 * (S / deg[:, None] - P)
        for L in loops: P[L] = gaussian_filter1d(B0[L] + N0[L] * .0012, 4.5 if B0[L][:, 2].mean() > 1.1 else 3.0, axis=0, mode="wrap")
        d = ((P - B0) * N0).sum(1); hi_ = np.interp(B0[:, 2], [.95, 1.10, 1.14, 1.29], [.0045, .0034, .0014, .0014]); lo_ = np.interp(B0[:, 2], [1.10, 1.14, 1.25, 1.29], [.0018, .0009, .0009, .0012]); P = P + N0 * (np.clip(d, lo_, np.maximum(hi_, lo_)) - d)[:, None]
    r = mesh_obj("YX_BaseSuit", P, G, uvs=np.c_[P[:, 0] * 3 + .5, P[:, 2] * 3 % 1], collection="YX_Dress", mats=[mats["suit"]]); set_attr(r.data, "AO", np.ones(len(P))); B = Bag()
    for L in loops: t, f = tube(P[np.array(L + [L[0]])], .0011, 5, caps=False); B.add(t, f)
    B.make("YX_BaseSuitHem", "YX_Dress", [mats["leather"]]); return r
