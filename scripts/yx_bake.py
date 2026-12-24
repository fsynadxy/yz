# -*- coding: utf-8 -*-
"""Occlusion and painted-shadow bake (Embree, runs outside Blender).
in : scene.npz written by yx_assemble.export_scene()
out: ao.npz (per vertex occlusion), T_YX_Skin_Head.png with the fringe shadow painted in"""
import sys, os, time
import numpy as np
if os.environ.get("YX_PYLIB"): sys.path.insert(0, os.environ["YX_PYLIB"])          # folder that holds embreex
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

SCN, OUT, TEX = sys.argv[1], sys.argv[2], sys.argv[3]; MODE = sys.argv[4] if len(sys.argv) > 4 else "ao,face"
D = np.load(SCN, allow_pickle=True); names = list(D["names"]); V, N, F = D["V"].astype(np.float32), D["N"].astype(np.float32), D["F"]; vr, fr = D["vr"], D["fr"]; rng = np.random.default_rng(1)


def scene(keep):
    f = np.concatenate([F[fr[i, 0]:fr[i, 1]] for i, n in enumerate(names) if keep(n)]); s = rtcs.EmbreeScene(); TriangleMesh(s, V[f].astype(np.float32)); return s


def cosine_dirs(n, k):
    """k stratified cosine directions per normal -> (len(n)*k, 3)."""
    m = len(n); u = (np.arange(k)[None] + rng.random((m, k))) / k; v = rng.random((m, k)); r = np.sqrt(u); a = 2 * np.pi * (v + np.arange(k)[None] * .618); h = np.where(np.abs(n[:, 2:3]) < .9, [[0, 0, 1.0]], [[1.0, 0, 0]]); t = np.cross(h, n); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); b = np.cross(n, t)
    return ((r * np.cos(a))[..., None] * t[:, None] + (r * np.sin(a))[..., None] * b[:, None] + np.sqrt(1 - u)[..., None] * n[:, None]).reshape(-1, 3).astype(np.float32)


def occlusion(s, P, Nn, R, k, eps=6e-4):
    out = np.empty(len(P), np.float32); B = 60000
    for i in range(0, len(P), B):
        p, n = P[i:i + B], Nn[i:i + B]; d = cosine_dirs(n, k); o = np.repeat(p + n * eps, k, 0).astype(np.float32); t = s.run(o, d, query="DISTANCE").reshape(-1, k); out[i:i + B] = np.clip(1 - t / R, 0, 1).mean(1)
    return out


t0 = time.time()
if "ao" in MODE:
    skip = ("YX_Lash", "YX_Brow", "YX_EyeLight", "YX_Iris", "YX_EyeWhite", "YX_Teeth", "YX_Tongue"); S = scene(lambda n: not n.startswith(skip)); ao = np.ones(len(V), np.float32)
    for i, n in enumerate(names):
        a, b = vr[i]
        if n.startswith(skip) or n.startswith(("YX_Stars", "YX_Boot", "YX_Acc_Silver", "YX_Piping")) and "Stars" in n: continue
        R, k = (.040, 20) if "Hair" in n else (.055, 40) if n == "YX_Head" else (.110, 40) if n == "YX_Body" else (.085, 26); ao[a:b] = 1 - occlusion(S, V[a:b], N[a:b], R, k)
    # shade from anything overhead (collar on sleeve, skirt on thigh, hair on shoulder), independent of the view
    up = np.zeros((len(V), 3), np.float32); nh = N.copy(); nh[:, 2] = 0; up = np.array([0, 0, 1.0], np.float32) + nh * .62; up /= np.linalg.norm(up, axis=1, keepdims=True); hit = np.zeros(len(V), np.float32); K = 8
    for j in range(K):
        d = up + rng.normal(size=3).astype(np.float32) * .07; r = S.run((V + N * 1.6e-3).astype(np.float32), d.astype(np.float32), query="DISTANCE"); hit += np.clip(1 - r / .30, 0, 1) ** .5 * (r < .30)
    hit /= K
    for i, n in enumerate(names):
        a, b = vr[i]
        if n.startswith(skip) or n in ("YX_Head",) or "Stars" in n: continue
        k = .22 if "Hair" in n else .50 if n.startswith(("YX_Skirt", "YX_Sleeve", "YX_Train", "YX_Bod", "YX_Collar")) else .35; q = ao[a:b] * (1 - k * hit[a:b])
        if "Hair" not in n:                                                    # relax over the surface: no vertex blotches
            f = F[fr[i, 0]:fr[i, 1]] - a; m = b - a
            for _ in range(3):
                w = np.zeros(m); c = np.zeros(m)
                for x, y in ((0, 1), (1, 2), (2, 0)): np.add.at(w, f[:, x], q[f[:, y]]); np.add.at(c, f[:, x], 1); np.add.at(w, f[:, y], q[f[:, x]]); np.add.at(c, f[:, y], 1)
                q = np.where(c > 0, .5 * q + .5 * w / np.maximum(c, 1), q)
        ao[a:b] = q
    np.savez_compressed(OUT, ao=ao); print("ao %.1fs" % (time.time() - t0), len(V), flush=True)
if "face" in MODE:
    import cv2
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import yx_head_surface as H, yx_head_uv as HU
    n = 1400; uu, vv = np.meshgrid((np.arange(n) + .5) / n, 1 - (np.arange(n) + .5) / n); ph, t = HU.uv_to_param(uu.ravel(), vv.ravel()); m = (np.abs(ph) < 112) & (vv.ravel() < .80); P = np.zeros((n * n, 3), np.float32); I = np.where(m)[0]
    for i in range(0, len(I), 1 << 17): q = I[i:i + (1 << 17)]; P[q] = H.surface(ph[q], t[q])
    G = P.reshape(n, n, 3); du = np.gradient(G, axis=1); dv = np.gradient(G, axis=0); nn = np.cross(dv, du).reshape(-1, 3); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); nn = np.where((nn * (P - np.array([0, 10, 90.0]))).sum(1, keepdims=True) < 0, -nn, nn)
    import yx_shape; W = (yx_shape.warp(P[I]) * 1e-3 + np.array([0, 0, 1.4607])).astype(np.float32); Nn = nn[I]; S = scene(lambda q: q.startswith(("YX_Hair", "YX_Acc_Crystal", "YX_Acc_Black"))); L = np.array([-.22, -.80, .72]); L /= np.linalg.norm(L); k = 7; hit = np.zeros(len(I), np.float32)
    for j in range(k):
        d = np.tile((L + rng.normal(size=3) * .035), (len(I), 1)).astype(np.float32); r = S.run((W + Nn * 8e-4).astype(np.float32), d, query="DISTANCE"); hit += (r < .075)
    sh = np.zeros(n * n, np.float32); sh[I] = hit / k; sh = sh.reshape(n, n); occ = np.zeros(n * n, np.float32); occ[I] = occlusion(S, W.astype(np.float32), Nn.astype(np.float32), .040, 14, 8e-4); occ = cv2.GaussianBlur(occ.reshape(n, n), (0, 0), 2.2)
    zz = (P[:, 2]).reshape(n, n); fw = np.clip((zz - 60) / 26, 0, 1); fw = fw * fw * (3 - 2 * fw); fw = np.where(zz < 2, .55, fw); sh = cv2.GaussianBlur(sh, (0, 0), 1.6) * fw; occ = occ * np.where(zz > 2, np.clip((zz - 34) / 40, .25, 1), 1); base = cv2.imread(TEX + "/src/T_YX_Skin_Head_base.png").astype(np.float32) / 255; N4 = base.shape[0]; up = lambda a: cv2.resize(a, (N4, N4), interpolation=cv2.INTER_CUBIC)[..., None]; s4, o4 = np.clip(up(sh), 0, 1), np.clip(up(occ), 0, 1)
    tint = np.array([0xE4, 0xD7, 0xEB][::1], np.float32) / 255; tint = np.array([.905, .845, .905], np.float32)          # BGR multiply: cool rose lavender
    im = base * (1 - .46 * s4 * (1 - tint)) * (1 - .55 * np.clip(o4 * 1.25, 0, 1) * (1 - np.array([.90, .82, .88], np.float32))); cv2.imwrite(TEX + "/T_YX_Skin_Head.png", (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)); print("face %.1fs" % (time.time() - t0))

if "body" in MODE:
    import cv2
    B = np.load(os.path.dirname(SCN) + "/body_uv.npz"); n = 2048; bv, bn, T, UV, C = B["V"], B["N"], B["T"], B["UV"], B["C"]; pos = np.zeros((n, n, 3), np.float32); nor = np.zeros((n, n, 3), np.float32); col = np.zeros((n, n, 3), np.float32); arm = np.zeros((n, n), np.float32); cov = np.zeros((n, n), bool); px = np.stack([UV[..., 0] * n - .5, (1 - UV[..., 1]) * n - .5], -1)
    for t in range(len(T)):                                                     # barycentric raster of the body UV map
        a, b, c = px[t]; x0, y0 = np.floor(px[t].min(0) - 1).astype(int); x1, y1 = np.ceil(px[t].max(0) + 1).astype(int); x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, n - 1), min(y1, n - 1); d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9 or x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); w1 = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / d; w2 = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / d; w0 = 1 - w1 - w2; m = (w0 > -.02) & (w1 > -.02) & (w2 > -.02)
        if not m.any(): continue
        W = np.stack([w0[m], w1[m], w2[m]], 1); yy, xx = Y[m], X[m]; pos[yy, xx] = W @ bv[T[t]]; nor[yy, xx] = W @ bn[T[t]]; col[yy, xx] = W @ C[T[t]][:, :3]; arm[yy, xx] = 1 - W @ C[T[t]][:, 3]; cov[yy, xx] = True
    I = np.where(cov.ravel())[0]; Pp = pos.reshape(-1, 3)[I]; Nn = nor.reshape(-1, 3)[I]; Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9); S = scene(lambda q: not q.startswith(("YX_Lash", "YX_Brow", "YX_Stars", "YX_Body", "YX_Hair", "YX_Acc", "YX_Eye", "YX_Iris"))); nh = Nn.copy(); nh[:, 2] = 0; low = (arm.ravel()[I] > .5) & (Pp[:, 2] < .956); up = np.array([0, 0, 1.0], np.float32) + nh * np.where(low, .35, 2.1)[:, None].astype(np.float32); reach = np.where(low, .055, .15); up /= np.linalg.norm(up, axis=1, keepdims=True); hit = np.zeros(len(I), np.float32); K = 9          # hands: only the cuff right above casts its shadow
    for j in range(K): r = S.run((Pp + Nn * 1.2e-3).astype(np.float32), (up + rng.normal(size=3) * .030).astype(np.float32), query="DISTANCE"); hit += (r < reach)
    sh = np.zeros(n * n, np.float32); sh[I] = hit / K; sh = cv2.GaussianBlur(sh.reshape(n, n), (0, 0), 1.3); az = np.arctan2(pos[..., 0], -pos[..., 1] - .02); hem = .859 + .0045 * np.cos(az * 9 + .6) + .003 * np.cos(az * 17 + 2); th = np.clip((pos[..., 2] - hem) / .0035, 0, 1); leg = cov & (pos[..., 2] < .96) & (np.abs(pos[..., 0]) < .178); sh = np.where(leg, cv2.GaussianBlur(np.where(leg, th, 0).astype(np.float32), (0, 0), .9), sh); lin = np.where(col <= .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-6) ** (1 / 2.4) - .055); SHADE = 1 - .85 * sh[..., None] * (1 - np.array([.925, .855, .905]))
    # lining: under the underwear the body carries the colour of the cloth, so that nothing can flash through when the figure moves
    from yx_parts import suit_top
    px_, py_, pz_ = pos[..., 0], pos[..., 1], pos[..., 2]; hi = suit_top(np.degrees(np.abs(np.arctan2(px_, -(py_ + .030))))) - .007; lo = .925 - .039 * np.exp(-(px_ / .036) ** 2)
    e = np.where(cov, np.minimum(np.minimum(pz_ - lo, hi - pz_), (.30 - arm) * .10), -1.0).astype(np.float32); bl = np.clip(e / .0016 + .5, 0, 1)[..., None]
    lin = lin * (1 - bl) + np.array([.955, .930, .955]) * bl
    def paint(im, path):
        """pencil marks on clavicles and knees, bleed past the islands, save"""
        z = pos[..., 2]; x = pos[..., 0]; y = pos[..., 1]; ax = np.abs(x)                                                      # pencil marks: clavicles, knees
        def mark(im, P, w, c_, o, ycond):
            q = np.array(P, float); best = np.full((n, n), 9.0, np.float32); tt = np.zeros((n, n), np.float32); m = cov & ycond
            for i in range(len(q) - 1): A, D_ = q[i], q[i + 1] - q[i]; u = np.clip(((ax - A[0]) * D_[0] + (z - A[1]) * D_[1]) / (D_ @ D_), 0, 1); e = np.hypot(ax - A[0] - u * D_[0], z - A[1] - u * D_[1]); k_ = e < best; best = np.where(k_, e, best); tt = np.where(k_, (i + u) / (len(q) - 1), tt)
            a = np.clip(1 - best / (w * np.clip(np.minimum(tt, 1 - tt) * 5, .15, 1)), 0, 1) * m * o; return im * (1 - a[..., None] * (1 - np.array(c_)))
        im = mark(im, [(.012, 1.3850), (.030, 1.3910), (.052, 1.3965), (.078, 1.4045)], .0010, (.84, .71, .77), .58, y < -.02); im = mark(im, [(.014, 1.3800), (.032, 1.3850), (.050, 1.3905)], .0048, (.945, .875, .905), .50, y < -.02)
        im = mark(im, [(.022, .652), (.029, .640), (.040, .636), (.052, .641)], .0012, (.86, .74, .79), .55, y < -.06); im = mark(im, [(.024, .606), (.037, .598), (.051, .607)], .0010, (.88, .77, .82), .45, y < -.06); im = mark(im, [(.0105, 1.330), (.0100, 1.350)], .0009, (.88, .76, .81), .0, y < -.02)
        k = np.ones((3, 3), np.uint8); m = cov.astype(np.uint8)                                                                   # bleed past the island borders
        for _ in range(10): bl = cv2.blur(im.astype(np.float32) * m[..., None], (3, 3)); wt = cv2.blur(m.astype(np.float32), (3, 3)); g = (m == 0) & (wt > 0); im[g] = (bl / np.maximum(wt, 1e-6)[..., None])[g]; m = np.maximum(m, g.astype(np.uint8))
        im[m == 0] = [.975, .93, .942]; cv2.imwrite(path, (np.clip(im[..., ::-1], 0, 1) * 255 + .5).astype(np.uint8))
    g = np.exp(-((pos[..., 2] - .870) / .045) ** 2) * (pos[..., 2] < .95) * (np.abs(pos[..., 0]) < .178); band = 1 - g[..., None] * np.array([.055, .085, .055])                    # cool half tone under the skirt, only in the dressed skin
    paint(lin * SHADE * band, TEX + "/T_YX_Skin_Body.png"); os.makedirs(TEX + "/src", exist_ok=True); paint(lin * 1.0, TEX + "/src/T_YX_Skin_Body_base.png")      # base: without the shadows of the outfit, for other costumes
    print("body %.1fs" % (time.time() - t0))
