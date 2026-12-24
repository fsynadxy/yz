"""云：用成千上万个小球堆出积云，算出受光、层次、边缘，再用笔触重画一遍。
通道 R 受光，G 暗部层次，B 不透明度。颜色在着色器里按氛围上，所以同一张图可以用在夜里和清晨。
明暗分两层算：大形体决定大块的亮面和暗面，小球只负责边缘和少量起伏。"""
import sys
import numpy as np
from numba import njit
from common import *

LIGHT = np.array([-.58, -.60, .55]); LIGHT /= np.linalg.norm(LIGHT)              # image space: x right, y down, z towards the viewer


@njit(cache=True, fastmath=True)
def splat(S, H, W, k, wrapx):
    """soft z-buffer: depth, normal and coverage of a heap of balls"""
    Z = np.full((H, W), -1e9, np.float32); N = np.zeros((H, W, 3), np.float32); T = np.zeros((H, W), np.float32); ZS = np.zeros((H, W), np.float32)
    for p in range(2):
        for i in range(S.shape[0]):
            cx, cy, cz, r = S[i]; y0 = max(0, int(cy - r)); y1 = min(H - 1, int(cy + r) + 1)
            for y in range(y0, y1 + 1):
                dy = (y - cy) / r
                for xx in range(int(cx - r), int(cx + r) + 2):
                    dx = (xx - cx) / r; q = 1 - dx * dx - dy * dy
                    if q <= 0: continue
                    x = xx
                    if wrapx: x = xx % W
                    elif x < 0 or x >= W: continue
                    nz = np.sqrt(q); z = cz + nz * r
                    if p == 0:
                        if z > Z[y, x]: Z[y, x] = z
                    else:
                        d = (z - Z[y, x]) / k
                        if d < -5: continue
                        w = np.exp(d) * (.25 + q); N[y, x, 0] += dx * w; N[y, x, 1] += dy * w; N[y, x, 2] += nz * w; T[y, x] += w; ZS[y, x] += z * w
    for y in range(H):
        for x in range(W):
            if T[y, x] > 0: ZS[y, x] /= T[y, x]
    return Z, N, T, ZS


@njit(cache=True, fastmath=True)
def march(Z, lx, ly, lz, steps, size, soft, wrapx):
    """how much of the light reaches each point, marching over the depth image"""
    H, W = Z.shape; out = np.ones((H, W), np.float32); s = size / np.sqrt(lx * lx + ly * ly)
    for y in range(H):
        for x in range(W):
            z0 = Z[y, x]
            if z0 < -1e8: continue
            m = 0.
            for i in range(1, steps + 1):
                t = s * i; X = int(x + lx * t); Y = int(y + ly * t)
                if Y < 0 or Y >= H: break
                if wrapx: X %= W
                elif X < 0 or X >= W: break
                d = (Z[Y, X] - (z0 + lz * t)) / (soft + .45 * t)
                if d > m: m = d
                if m >= 1: break
            out[y, x] = max(0., 1 - m)
    return out


def heap(rng, blobs, kids=(8, 7, 6), shrink=((.46, .74), (.34, .58), (.26, .46)), up=.6, front=.35):
    """grows smaller balls out of the upper and front side of larger ones; returns the levels one after another"""
    L = [list(blobs)]; cur = list(blobs)
    for lv, n in enumerate(kids):
        nxt = []
        for (x, y, z, r) in cur:
            for _ in range(n if rng.random() < .85 else n // 2):
                v = rng.normal(size=3); v[1] = -abs(v[1]) * (1 + up) + .20; v[2] += front; v /= np.linalg.norm(v); q = r * rng.uniform(*shrink[lv])
                nxt.append((x + v[0] * r * .90, y + v[1] * r * .84, z + v[2] * r * .70, q))
        L.append(nxt); cur = nxt
    return L


def nrm(n): return n / np.maximum(1e-6, np.linalg.norm(n, axis=2, keepdims=True))


def finish(L, H, W, seed, base_y, wrapx=False, fade=.30, wisp=1.0, stroke=1.0, light=LIGHT, gather=1.0):
    mode = 'wrap' if wrapx else 'nearest'; u = H / 512
    full = np.array([b for l in L for b in l], np.float64); big = np.array([b for l in L[:2] for b in l], np.float64)
    Z, N, T, ZS = splat(full, H, W, 5. * u, wrapx); cov = (T > 0).astype(np.float32); n = nrm(N)
    mid = np.array([b for l in L[:3] for b in l], np.float64); _, Nm, Tm, _ = splat(mid, H, W, 8. * u, wrapx); nm = nrm(blur(nrm(Nm) * (Tm > 0)[..., None], 5 * u, mode) + 1e-6)
    _, Nb, Tb, Zb = splat(big, H, W, 16. * u, wrapx); cb = blur((Tb > 0).astype(np.float32), 12 * u, mode); nb = nrm(blur(nrm(Nb) * (Tb > 0)[..., None], 12 * u, mode) + 1e-6); ZB = blur(np.where(Tb > 0, Zb, 0), 9 * u, mode) / np.maximum(.03, blur((Tb > 0).astype(np.float32), 9 * u, mode))
    cy, cx = max(2, int(H // (60 * u))), max(4, int(W // (60 * u))); f = fbm(H, W, cy, cx, seed + 3, 5); f2 = fbm(H, W, cy * 2, cx * 2, seed + 9, 4)
    edge = 1 - blur(cov, 9 * u, mode); edge = np.clip(edge * 2, 0, 1)                             # small shapes matter near the outline only
    k = (.16 + .55 * edge)[..., None]; m = nrm((nb * .62 + nm * .38) * (1 - k) + n * k); ndl = m @ light + .10 * f
    sh = march(np.where(cov > 0, ZB, -1e9).astype(np.float32), light[0], light[1], light[2], int(70), 2.6 * u, 16. * u, wrapx); sh = blur(sh, 5 * u, mode)
    lit = sstep(.02, .50, ndl) * (.12 + .88 * sstep(.15, .85, sh))
    zf = np.where(cov > 0, ZS, 0); bl = lambda s: blur(zf, s * u, mode) / np.maximum(.02, blur(cov, s * u, mode)); cav = np.clip(.5 + (bl(2) - bl(20)) / (50 * u), 0, 1)
    lit = lit * (.58 + .42 * sstep(.22, .60, cav)); lit = np.maximum(lit, .40 * sstep(.2, .95, edge) * sstep(.25, .8, n @ light))                # a hint of light on the shaded side of heads
    y = np.arange(H)[:, None] / H; low = sstep(base_y - .46, base_y + .04, y + .05 * f); lit = lit * (1 - .80 * low * gather)
    inner = np.clip(.10 + .55 * cav + .36 * np.clip(-m[..., 1], 0, 1) + .12 * f, 0, 1) * (1 - .35 * low)
    a = blur(cov, .9 * u, mode); foot = sstep(base_y - fade, base_y + .05, y + .10 * f + .05 * f2); a = np.clip(a * (1 - foot * wisp) - .35 * foot * (f2 * .5 + .5), 0, 1)
    an = np.arctan2(m[..., 0], -m[..., 1]); ang = np.arctan2(blur(np.sin(an), 4 * u, mode), blur(np.cos(an), 4 * u, mode))      # strokes follow the roundness
    img = np.stack([lit, inner, a], -1).astype(np.float32); bg = blur(img[..., :2] * cov[..., None], 9 * u, mode) / np.maximum(.02, blur(cov, 9 * u, mode)[..., None]); img[..., :2] = np.where(cov[..., None] > 0, img[..., :2], bg)
    s = stroke * u; P = [(2.2, 44 * s, 17 * s, .010, .010, .28, .85, 0), (2.6, 24 * s, 10 * s, .014, .014, .32, .80, .050), (3.0, 12 * s, 5.5 * s, .012, .010, .35, .75, .070)]
    al = img[..., 2].copy(); out = paint(img, ang, P, seed, wrap=wrapx, mask=np.clip(cov + .12, 0, 1), start=blur(img, 2 * u, mode))
    out[..., 2] = np.clip(.40 * out[..., 2] + .60 * al, 0, 1) * (al > .004)
    return np.clip(out, 0, 1)


def tower(seed, W, H, peaks, base=.86, stroke=1.0, **kw):
    """peaks: (x, height, radius) in units of the picture height"""
    rng = np.random.default_rng(seed); B = []
    for (px, ph, pr) in peaks:
        n = max(2, int(round(ph / (pr * .62)))); dx = 0
        for i in range(n):
            t = i / (n - 1); dx += rng.normal() * pr * .16; r = pr * (1.10 - .42 * t) * rng.uniform(.80, 1.16); B.append(((px + dx) * H, (base - max(0, ph - pr) * t - r * .1) * H, rng.normal() * pr * .3 * H - 6 * i, r * H))
    return finish(heap(rng, B), H, W, seed, base, stroke=stroke, **kw)


def bank(seed, W, H, n, top=.25, base=.80, rough=1.0, stroke=1.3, **kw):
    """a long row of heads which repeats sideways"""
    rng = np.random.default_rng(seed); B = []; prof = fbm(4, W, 1, 2, seed, 4)[0]; prof = norm01(prof)
    for i in range(n):
        x = (i + rng.uniform(-.35, .35)) / n * W; ht = (base - top) * (.25 + .85 * prof[int(x) % W] * rough) * rng.uniform(.7, 1.1); r = H * rng.uniform(.10, .21) * (.6 + .6 * prof[int(x) % W])
        for j in range(3): B.append((x + rng.normal() * r * .6, H * (base - max(0, ht - r / H) * j / 2) - r * .1, rng.normal() * r * .4 - j * 4, r * (1.15 - .20 * j)))
    return finish(heap(rng, B, kids=(8, 7, 5)), H, W, seed, base, wrapx=True, fade=.20, stroke=stroke, **kw)


def comp(a, lit='#ffe9e4', mid='#cbbbe8', sh='#9c98d6', sky='#8f9fe0'):
    L, M, D = hexc(lit), hexc(mid), hexc(sh); c = lerp(D, M, sstep(.10, .85, a[..., 1:2])); c = lerp(c, L, sstep(.08, .92, a[..., :1])); return lerp(np.broadcast_to(hexc(sky), c.shape), c, a[..., 2:])


def wisp(seed, W, H, n, thick=.10):
    """thin torn streaks"""
    f = fbm(H, W, 3, 4, seed, 6); g = fbm(H, W, 8, 4, seed + 5, 5); y = np.arange(H)[:, None] / H; x = np.arange(W)[None] / W; a = np.zeros((H, W), np.float32); rng = np.random.default_rng(seed)
    for i in range(n):
        cx, cy, L, t = rng.uniform(.35, .65), rng.uniform(.35, .68), rng.uniform(.18, .30), thick * rng.uniform(.5, 1.2); d = ((y - cy - .10 * f - .05 * g) / t) ** 2 + np.clip(np.abs(x - cx) / L - .25, 0, 9) ** 2 * 2.2; a = np.maximum(a, np.exp(-d * 1.6))
    a = np.clip(a * 1.25 - .30 * np.clip(g + .15, 0, 1) - .10, 0, 1); win = sstep(0, .16, x) * sstep(1, .84, x) * sstep(0, .2, y) * sstep(1, .8, y); a = a * win; gy = np.gradient(blur(a, 4))[0] * 26
    lit = np.clip(.45 + gy + .25 * g, 0, 1); img = np.stack([lit, np.clip(.45 + .4 * g + gy, 0, 1), a], -1).astype(np.float32); ang = np.clip(f * .8, -.6, .6).astype(np.float32)
    o = paint(img, ang, [(2.5, 70, 9, .01, .01, .12, .7, 0), (2.5, 34, 5, .01, .01, .15, .7, .04)], seed, wrap=False, start=img); o[..., 2] = np.clip(o[..., 2], 0, 1) * win; return np.clip(o, 0, 1)


def sea(n=1024, seed=71):
    """the sea of clouds from above, repeats in both directions. R light from the front left, G depth between the heads, B height"""
    def puff(c, s, w): f1, f2, *_ = worley(n, n, c, c, s, .92); h = np.sqrt(np.clip(1 - (f1 / .82) ** 2, 0, 1)); return warp(h, fbm(n, n, c, c, s + 3, 4) * w, fbm(n, n, c, c, s + 7, 4) * w)
    big = fbm(n, n, 2, 2, seed, 3); h = .52 * puff(4, seed + 1, 60) + .30 * puff(9, seed + 2, 28) + .15 * puff(21, seed + 3, 12) + .06 * puff(47, seed + 4, 6) + .34 * big; h = norm01(blur(h, 1.2))
    m = blur(h, 5); gy, gx = np.gradient(m * 90); gys, gxs = np.gradient(blur(h, 1.4) * 60); nx, ny = -(gx * .75 + gxs * .35), -(gy * .75 + gys * .35); q = np.sqrt(nx * nx + ny * ny + 1); L = np.array([-.52, .62, .58]); L /= np.linalg.norm(L)      # picture y = world z: the light comes from -x, +z
    ndl = (nx * L[0] + ny * L[1] + L[2]) / q; sh = np.ones_like(h)
    for i in range(1, 34): t = i * 3.0; sh = np.minimum(sh, 1 - np.clip((np.roll(m, (-int(round(L[1] * t)), -int(round(L[0] * t))), (0, 1)) - m - t * .0036) * 9, 0, 1))
    lit = sstep(.18, .74, ndl) * (.18 + .82 * blur(sh, 3)); cav = np.clip(.5 + (h - blur(h, 26)) * 2.0, 0, 1); lit *= .45 + .55 * sstep(.25, .6, cav); img = np.stack([lit, cav, h], -1).astype(np.float32); a = np.arctan2(gy, gx) + np.pi / 2
    o = paint(img[..., :2], a.astype(np.float32), [(2.2, 46, 18, .012, .01, .3, .85, 0), (2.6, 26, 10, .014, .012, .35, .8, .05), (2.6, 13, 6, .012, .01, .35, .75, .07)], seed, start=img[..., :2]); return np.concatenate([np.clip(o, 0, 1), h[..., None]], -1)


if __name__ == '__main__':
    A = np.zeros((2048, 2048, 3), np.float32)
    A[0:512, 0:1024] = tower(11, 1024, 512, [(.36, .24, .13), (.66, .50, .17), (.98, .76, .20), (1.26, .50, .17), (1.55, .30, .13), (1.76, .16, .09)])
    A[0:512, 1024:] = tower(29, 1024, 512, [(.26, .20, .10), (.50, .34, .14), (.80, .46, .17), (1.10, .62, .17), (1.36, .76, .18), (1.62, .40, .14), (1.80, .18, .08)])
    A[512:1024, 0:1024] = tower(47, 1024, 512, [(.24, .16, .10), (.44, .28, .13), (.72, .38, .15), (1.02, .34, .14), (1.30, .44, .16), (1.56, .30, .13), (1.76, .18, .09)])
    A[512:1024, 1024:] = tower(83, 1024, 512, [(.34, .40, .15), (.62, .64, .19), (.88, .54, .17), (1.16, .34, .14), (1.42, .26, .12), (1.66, .18, .10)])
    A[1024:1280] = bank(21, 2048, 256, 19); A[1280:1536] = bank(57, 2048, 256, 24, top=.38, rough=.8)
    for i in range(4): A[1536 + 256 * (i // 2):1792 + 256 * (i // 2), 512 * (i % 2):512 * (i % 2) + 512] = tower(130 + i, 512, 256, [(.40, .22 + .08 * i % .3, .12), (.72, .40, .17), (1.05, .50 - .08 * i % .3, .18), (1.36, .34, .14), (1.62, .18, .10)], base=.80, stroke=1.4)
    A[1536:2048, 1024:] = np.concatenate([np.concatenate([wisp(201, 512, 256, 3), wisp(202, 512, 256, 4)], 1), np.concatenate([wisp(203, 512, 256, 5, .07), wisp(204, 512, 256, 2, .15)], 1)], 0)
    for b in (0, 512, 1024, 1280, 1536, 1792):                                    # keep neighbours apart
        A[b:b + 3, :, 2] = 0; A[b - 3 if b else 2045:b if b else 2048, :, 2] = 0
    A[:1024, 1021:1027, 2] = 0; A[:1024, :3, 2] = 0; A[:1024, -3:, 2] = 0; A[1536:, 1021:1027, 2] = 0; A[1536:, 509:515, 2] = 0; A[1536:, 1533:1539, 2] = 0; A[1536:, :3, 2] = 0; A[1536:, -3:, 2] = 0
    planes('clouds.webp', [A[..., 0], A[..., 1], A[..., 2]], 84); S = sea(); planes('cloudsea.webp', [S[..., 0], S[..., 1], S[..., 2]], 86)
    peek('atlas.png', comp(A)); s = S; peek('sea.png', comp(np.concatenate([s[..., :2], np.ones_like(s[..., :1])], -1)))
