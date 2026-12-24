# -*- coding: utf-8 -*-
"""银星 - facial expressions as shape keys, run inside Blender after yx_rig.

Eyelids: one displacement field over the front view (upper and lower lid line move to new curves, the skin around follows), evaluated on skin,
lashes and corner hatching alike and laid back onto the sculpted surface.  Mouth: the lip line opens to a given outline, the skin around it is a
smooth (biharmonic) solution on the mesh, teeth, tongue and the inside of the mouth follow.  Every key exists under the same name on all parts of the face."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yx_common import *
import yx_shape, yx_head as HD, yx_head_topo as T
O = np.array([0, 0, CHIN_Z]); X0, X1 = T.EYE_X - 18.6, T.EYE_X + 19.2
#        key, label
KEYS = [("blink", "眨眼"), ("blinkLeft", "左眼闭"), ("blinkRight", "右眼闭"), ("happy", "微笑"), ("joy", "开心"), ("angry", "生气"), ("sad", "难过"), ("surprised", "惊讶"), ("relaxed", "放松"), ("aa", "口型 啊"), ("ih", "口型 衣"), ("ou", "口型 乌"), ("ee", "口型 诶"), ("oh", "口型 哦")]
# eyes: closing line or lid shifts; t = -1 inner corner .. 1 outer corner, u / l upper and lower lid line
arc = lambda t: np.clip(1 - t * t, 0, 1)
base_line = lambda t: 74.9 + (77.0 - 74.9) * (t + 1) / 2
EYES = {"blink": lambda t, u, l: (l + 1.1 * arc(t) - .25, l + 1.1 * arc(t)), "joy": lambda t, u, l: (base_line(t) + 5.2 * arc(t) ** .8 - .25, base_line(t) + 5.2 * arc(t) ** .8),
        "happy": lambda t, u, l: (u - 1.1 * arc(t), l + 1.7 * arc(t)), "relaxed": lambda t, u, l: (u - .42 * (u - l), l + .5 * arc(t)), "surprised": lambda t, u, l: (u + 2.3 * arc(t), l - .9 * arc(t)),
        "angry": lambda t, u, l: (u - (u - l) * (.10 + .24 * smoothstep(.7, -.8, t)), l + 1.0 * arc(t)), "sad": lambda t, u, l: (u - (u - l) * (.06 + .24 * smoothstep(-.6, .9, t)) + .5 * smoothstep(.0, -.8, t) * arc(t), l + .3 * arc(t))}
IRIS = {"surprised": .88}
#        brows: lift inner end, middle, outer end; shift towards the centre at the inner end (mm)
BROWS = {"happy": (.8, 1.4, .8, 0), "joy": (2.0, 3.0, 1.6, 0), "angry": (-5.4, -3.2, .6, 1.8), "sad": (4.4, 1.2, -2.0, .8), "surprised": (4.6, 5.4, 4.2, 0), "relaxed": (.4, .2, -.6, 0)}
#        mouth: half width, upper lip up, lower lip down, corner (out, up), jaw drop, pucker forward; half width None = the closed slit
MOUTH = {"aa": (7.6, 1.4, 8.6, 0, 0, 3.4, 0), "ih": (8.4, .8, 2.7, 0, .3, 1.0, 0), "ou": (3.4, 1.2, 2.5, 0, 0, 1.0, 1.8), "ee": (8.8, 1.0, 4.0, 0, .5, 1.5, 0), "oh": (4.7, 1.9, 5.4, 0, 0, 2.6, 1.0),
         "happy": (None, .10, -.40, 2.0, 2.5, 0, 0), "joy": (9.8, .2, 6.6, 0, 2.6, 2.2, 0), "angry": (None, .5, -.5, -.6, -1.5, 0, 0), "sad": (None, .4, -.3, -.9, -1.7, 0, 0), "surprised": (4.0, 1.5, 3.8, 0, 0, 2.0, .3), "relaxed": (None, .05, -.1, .7, .8, 0, 0)}
_s = np.linspace(0, .5, 200); _u = T.eye_curve(_s); _l = T.eye_curve(np.linspace(.5, 1, 200)); _g = np.linspace(X0, X1, 240)
_o = np.argsort(_u[:, 0]); U0 = np.interp(_g, _u[_o, 0], _u[_o, 1]); _o = np.argsort(_l[:, 0]); L0 = np.interp(_g, _l[_o, 0], _l[_o, 1])


def get(o):
    a = o.data.attributes.get("co0"); V = np.empty(len(o.data.vertices) * 3); a.data.foreach_get("vector", V); return (V.reshape(-1, 3) - O) * 1e3


def val(o, n): a = o.data.attributes[n]; v = np.empty(len(o.data.vertices), np.float32); a.data.foreach_get("value", v); return v


def surf(ax, z): return HD.S_xz(np.clip(ax, 0, 61.5), np.clip(z, 4, 140))[:, 1]


def lid_shift(key, ax, z):
    """dz of the lid field at front view points."""
    t = (_g - T.EYE_X) / 18.9; uT, lT = EYES[key](t, U0, L0); I = lambda c: np.interp(ax, _g, c); u, l, du, dl = I(U0), I(L0), I(uT - U0), I(lT - L0); f = lambda q: 1 - smoothstep(0, 1, q)
    d = np.where(z >= u, du * f((z - u) / 15.0), np.where(z <= l, dl * f((l - z) / 13.0), dl + (du - dl) * (z - l) / np.maximum(u - l, .05))); return np.where((ax < X0) | (ax > X1), 0, d)


def on_skin(P, dz, dx=None, cw=1.0):
    """Moves points sideways / up over the face and keeps their distance from the surface."""
    Q = P.copy(); m = (np.abs(dz) > 1e-4) | (np.abs(dx) > 1e-4 if dx is not None else False); s = np.where(P[:, 0] < 0, -1, 1); ax = np.abs(P[:, 0]); nx = ax + (0 if dx is None else dx); nz = P[:, 2] + dz; Q[m, 0] = (nx * s)[m]; Q[m, 2] = nz[m]; Q[m, 1] += (surf(nx[m], nz[m]) - surf(ax[m], P[m, 2])) * (cw if np.isscalar(cw) else cw[m]); return Q


def lash(key, P):
    """Upper strip 8 x 44, lower strip 5 x 34, corner hatching 3 x 14 (see yx_head.build_lashes)."""
    Q = P.copy(); s = np.sign(P[:, 0].mean()); a = P * [s, 1, 1]; U = a[:352].reshape(8, 44, 3); path = U[2]; x, z = path[:, 0], path[:, 2]; end = int(np.argmin(np.abs(x - 49.6))); d = lid_shift(key, x, np.maximum(z, 0)); k = np.linspace(0, 1, 44 - end); d[end:] = d[end] * (1 - .52 * k); i0 = int(np.argmax(x > 21.6)); d[:i0] = d[i0] * np.clip((z[:i0] - 73.6) / (z[i0] - 73.6), 0, 1); d = np.convolve(np.pad(d, 2, "edge"), [.1, .2, .4, .2, .1], "valid")          # hairs of the inner corner and the wing swing with the lid
    close = np.clip(-d / np.maximum(np.interp(x, _g, U0 - L0), 3), 0, 1); close[end:] = close[end]; new = on_skin(path, d); q = U - path[None]; q = q * np.stack([np.ones(44), np.ones(44), 1 - .30 * close], 1)[None]; UN = new[None] + q; UN[..., 1] -= (.35 * close)[None]
    C = a[522:]; o = np.argsort(new[:, 0]); line = np.interp(C[:, 0], new[o, 0], new[o, 2]); dc = lid_shift(key, C[:, 0], np.minimum(C[:, 2], np.interp(C[:, 0], _g, U0))); t = np.array([(x[end] - T.EYE_X) / 18.9]); u, l = np.interp(x[end], _g, U0), np.interp(x[end], _g, L0); uT, lT = EYES[key](t, u, l); shut = float(np.clip(1 - (uT - lT)[0] / (u - l), 0, 1)) ** 2
    W = a[352:522].reshape(5, 34, 3); p = W[1]; dl = lid_shift(key, p[:, 0], np.minimum(p[:, 2], np.interp(p[:, 0], _g, L0))); dl = dl + (np.interp(p[:, 0], new[o, 0], new[o, 2]) - p[:, 2] - dl) * shut * smoothstep(47, 52, p[:, 0]); WN = on_skin(p, dl)[None] + (W - p[None]) * (1 - .7 * shut * smoothstep(47, 52, p[:, 0]))[None, :, None]
    zc = C[:, 2] + dc; zc = line + (zc - line) * (1 - .94 * shut); CN = on_skin(C, zc - C[:, 2])
    return np.vstack([UN.reshape(-1, 3), WN.reshape(-1, 3), CN]) * [s, 1, 1]


# ------------------------------------------------------------------ mouth
class Mouth:
    def __init__(self, o, P):
        from scipy.sparse import coo_matrix, diags; from scipy.sparse.linalg import splu
        self.P = P; me = o.data; n = len(P); rg = np.round(val(o, "region")); self.s, self.r = val(o, "mo_s"), np.round(val(o, "mo_r")).astype(int); self.rim = np.flatnonzero(self.r == 0); self.inside = np.flatnonzero(self.r > 0)
        d = np.linalg.norm((P - [0, -80, 28]) / [1, 1, 1], axis=1); skin = (rg == 0) & (d < 62) & (P[:, 1] < -8); act = skin & (self.r < 0) & (d < 50) & (P[:, 2] < 52 - .12 * np.abs(P[:, 0])) & (P[:, 2] > 9)
        E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); E = E[skin[E].all(1)]; w = 1 / np.maximum(np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1), .25); M = coo_matrix((np.r_[w, w], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)).tocsr(); deg = np.asarray(M.sum(1)).ravel(); Lp = diags(1 / np.maximum(deg, 1e-9)) @ M - diags((deg > 0).astype(float))
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; self.jaw = smoothstep(33, 11, z) * smoothstep(56, 14, x) * smoothstep(-26, -5, z) * smoothstep(-8, -52, y); self.jaw[rg != 0] = 0; self.front = smoothstep(4.0, 1.5, np.abs(y - surf(x, z))) * smoothstep(46, 34, x); self.free = np.flatnonzero(act); fx = np.flatnonzero(~act); K = Lp.T @ Lp * 40 - Lp * .12; K = K.tocsr(); self.Kfx = K[self.free][:, fx]; self.fx = fx; self.lu = splu(K[self.free][:, self.free].tocsc()); self.n = n

    def solve(self, key):
        w, hu, hl, cx, cz, jaw, fwd = MOUTH[key]; P = self.P; D = np.zeros((self.n, 3)); a = np.pi * self.s; r = self.rim; R = P[r]; sg = np.where(R[:, 0] < 0, -1, 1); ax = np.abs(R[:, 0]); c, s = np.cos(a[r]), np.sin(a[r]); lift = cz * np.abs(s) ** (3 if w is None else 2); vz = np.where(c > 0, hu * np.abs(c) ** .8, -hl * np.abs(c) ** .8)
        if w is None: nx = ax * (1 + cx / 7.4); nz = R[:, 2] + lift + vz
        else: nx = w * np.abs(s) ** .85; nz = np.where(True, 29.9 + vz + lift, 0)
        jr = jaw * self.jaw[r]; D[r, 0] = (nx - ax) * sg; D[r, 2] = nz - R[:, 2]; B = np.zeros((self.n, 3)); B[r] = D[r]; B[r, 2] += jr
        D[self.free] = self.lu.solve(-(self.Kfx @ B[self.fx])); D[r, 2] += jr; m = np.r_[r, np.flatnonzero((self.r < 0) & (np.abs(D).sum(1) + jaw * self.jaw > 1e-3))]; s_ = np.where(P[m, 0] < 0, -1, 1); q = on_skin(P[m], D[m, 2], D[m, 0] * s_, self.front[m]); q[:, 2] -= jaw * self.jaw[m]; q[:, 1] += .30 * jaw * self.jaw[m]; Q = P.copy(); Q[m] = q
        if fwd: f = np.exp(-((P[m, 0] / 9.0) ** 2 + ((P[m, 2] - 30) / 7.0) ** 2)); Q[m, 1] -= fwd * f
        # inside: every ring follows the lip line of its own position along the slit, less and less towards the throat
        ro = {round(float(self.s[i]), 5) * (1 if P[i, 0] >= 0 else -1) or 0.0: Q[i] - P[i] for i in r}; cen = {round(float(self.s[i]), 5): Q[i] - P[i] for i in r}; k = np.array([1, 1, 1.0, .92, .62, .35, .12]); i = self.inside
        dd = np.array([ro.get(round(float(self.s[j]), 5) * (1 if P[j, 0] >= 0 else -1), cen[round(float(self.s[j]), 5)]) for j in i]); Q[i] += dd * k[self.r[i]][:, None] * [1, 1, 1]; Q[i, 2] -= np.where((self.s[i] > .5) & (self.r[i] > 1), .8 if hl > 1 else 0, 0); return Q


def key(o, name, W):
    """Stores target coordinates (world) as a shape key relative to the finished face."""
    me = o.data
    if me.shape_keys is None: o.shape_key_add(name="Basis", from_mix=False)
    k = me.shape_keys.key_blocks.get(name) or o.shape_key_add(name=name, from_mix=False); k.data.foreach_set("co", W.astype(np.float32).ravel()); k.value = 0; k.slider_min, k.slider_max = 0, 1


def world(P): return yx_shape.warp(P) * 1e-3 + O


def run():
    names = ["YX_Head"] + [f"YX_{k}_{s}" for k in ("EyeWhite", "Iris", "EyeLight", "Lash", "Brow") for s in "LR"] + ["YX_TeethUpper", "YX_TeethLower", "YX_Tongue"]; ob = {n: bpy.data.objects[n] for n in names}
    for o in ob.values():
        if o.data.shape_keys: o.shape_key_clear()
    P = {n: get(o) for n, o in ob.items()}; H = ob["YX_Head"]; rg = np.round(val(H, "region")); Mo = Mouth(H, P["YX_Head"]); hp = P["YX_Head"]; eye = ((rg == 0) | (rg == 2)) & (np.abs(np.abs(hp[:, 0]) - T.EYE_X) < 24) & (hp[:, 2] > 50) & (hp[:, 2] < 104) & (hp[:, 1] < -12); worst = {}
    for k, _ in KEYS:
        src = "blink" if k.startswith("blink") else k; only = {"blinkLeft": 1, "blinkRight": -1}.get(k, 0); Q = {n: p.copy() for n, p in P.items()}
        if src in MOUTH:
            Q["YX_Head"] = Mo.solve(src); w, hu, hl, cx, cz, jaw, fwd = MOUTH[src]
            if w: Q["YX_TeethLower"][:, 2] -= hl * .95 + .4; Q["YX_TeethUpper"][:, 2] += .2 if src in ("aa", "joy", "ee", "ih") else 1.6; q = P["YX_Tongue"]; Q["YX_Tongue"][:, 2] -= hl * (.58 + .10 * smoothstep(-50, -70, q[:, 1]))
        if src in EYES:
            m = np.flatnonzero(eye & ((hp[:, 0] * only > 0) | (only == 0))); d = lid_shift(src, np.abs(hp[m, 0]), hp[m, 2]); e = on_skin(hp[m], d); Q["YX_Head"][m] += e - hp[m]
            for s, sx in (("L", 1), ("R", -1)):
                if only and only != sx: continue
                Q["YX_Lash_" + s] = lash(src, P["YX_Lash_" + s])
                if src in IRIS:
                    c = P["YX_Iris_" + s].mean(0)
                    for n in ("YX_Iris_", "YX_EyeLight_"): p = P[n + s]; q = c + (p - c) * IRIS[src]; Q[n + s] = np.c_[q[:, 0], p[:, 1] + (q[:, 0] - p[:, 0]) * sx * .45, q[:, 2]]
        if src in BROWS:
            a, b, c, inw = BROWS[src]
            for s in "LR": p = P["YX_Brow_" + s]; ax = np.abs(p[:, 0]); Q["YX_Brow_" + s] = on_skin(p, np.interp(ax, [13, 34, 60], [a, b, c]), -inw * smoothstep(40, 13, ax))
        for n, o in ob.items(): key(o, k, world(Q[n]))
        worst[k] = round(float(max(np.linalg.norm(Q[n] - P[n], axis=1).max() for n in Q)), 1)
    print("expressions", worst)
    for o in ob.values(): o.active_shape_key_index = 0


if __name__ == "__main__": run()
