"""石材、岩壁、草地、树皮：八张可平铺的手绘底纹。都画成接近中性的灰，颜色由顶点色决定，这样换氛围或换材质不需要新贴图。"""
import sys
import numpy as np
from common import *

N = 1024; MID = .735                                                              # sRGB .735 = half in linear light, the shader doubles it


def tone(v, warm=0., green=None):
    """value image + warm/cool shift -> picture around the neutral grey. Warm goes to rose, cool goes to periwinkle"""
    v = np.clip(MID + v, 0, 1); w = np.broadcast_to(np.asarray(warm, np.float32), v.shape); p = np.maximum(w, 0); q = np.maximum(-w, 0); c = np.stack([v + p * .85 - q * .45, v - p * .22 - q * .22, v - p * .10 + q * .75], -1)
    if green is not None: c = c + green[..., None] * np.array([-.085, .004, -.055], np.float32)
    return c.astype(np.float32)


def along(D, base, near, s=2.5):
    """stroke direction: along the nearest edge close to it, free elsewhere"""
    gy, gx = np.gradient(blur(np.minimum(D, near * 2), s)); t = np.arctan2(gx, -gy); k = sstep(near, near * .35, D); d = (t - base + np.pi / 2) % np.pi - np.pi / 2; return (base + d * k).astype(np.float32)


def rows(seed, hs, wmin, wmax, n=N):
    """courses of blocks: id, distance to the joint (px), position inside of the block"""
    r = np.random.default_rng(seed); hs = np.array(hs, float); hs = np.round(hs / hs.sum() * n).astype(int); hs[-1] += n - hs.sum(); idm = np.zeros((n, n), np.int32); D = np.zeros((n, n), np.float32); U = D.copy(); V = D.copy(); y0 = 0; k = 0; Y, X = np.mgrid[0:n, 0:n]
    for h in hs:
        xs = [0.]
        while xs[-1] < 1: xs.append(xs[-1] + r.uniform(wmin, wmax))
        xs = np.array(xs[:-1]) if 1 - xs[-2] > wmin * .7 else np.array(xs[:-2]); xs = np.append(xs, 1.); xs = np.round(xs * n).astype(int); off = r.integers(0, n)
        for a, b in zip(xs[:-1], xs[1:]):
            x = np.arange(a, b); sx = (x + off) % n; u = np.minimum(x - a + .5, b - x - .5)[None]; v = np.minimum(np.arange(h) + .5, h - np.arange(h) - .5)[:, None]; rr = 9.; dd = np.where((u < rr) & (v < rr), rr - np.hypot(np.maximum(rr - u, 0), np.maximum(rr - v, 0)), np.minimum(u, v))
            ys = np.arange(y0, y0 + h); idm[np.ix_(ys, sx)] = k; D[np.ix_(ys, sx)] = dd; U[np.ix_(ys, sx)] = ((x - a) / (b - a))[None]; V[np.ix_(ys, sx)] = (np.arange(h) / h)[:, None]; k += 1
        y0 += h
    return idm, D, U, V, k


def blocks(seed, hs, wmin, wmax, joint=4., bevel=11., vary=.045, crack=.5, moss=.5, rough=1.):
    idm, D, U, V, k = rows(seed, hs, wmin, wmax); r = np.random.default_rng(seed + 1); big = fbm(N, N, 3, 3, seed + 2, 5); fine = fbm(N, N, 14, 14, seed + 3, 5); wob = fbm(N, N, 12, 12, seed + 4, 3)
    D = D + wob * 3.2; h = sstep(joint * .4, joint + bevel, D); tilt = r.normal(size=(k, 2)) * .05; val = r.normal(size=k) * vary; warm = r.normal(size=k) * .022
    hh = blur(h, 1.2) * 9; gy, gx = np.gradient(hh); light = np.clip(-(gx * .55 + gy * .85), -1, 1)                       # light from the upper left of the picture
    v = val[idm] + tilt[idm, 0] * (U - .5) + tilt[idm, 1] * (V - .5) + .060 * big + .045 * fine * rough + .13 * np.maximum(light, 0) - .15 * np.maximum(-light, 0)
    chips = sstep(.18, .42, fbm(N, N, 22, 22, seed + 6, 3)) * sstep(26, 4, D); v = v + .07 * chips
    f1, f2, *_ = worley(N, N, 5, 5, seed + 7, .95); f1w = warp(f2 - f1, wob * 26, fine * 26); cr = sstep(.030, .004, f1w) * sstep(-.05, .22, fbm(N, N, 4, 4, seed + 8, 3)) * crack; v = v - .16 * cr
    j = sstep(joint + 1.5, joint * .2, D); v = lerp(v, -.29 + .05 * fine, j); g = np.clip((j * 1.2 + sstep(20, 2, D) * .5) * sstep(-.05, .30, fbm(N, N, 4, 4, seed + 9, 4)) * moss, 0, 1)
    img = tone(v, warm[idm] + .016 * big, g); a = along(D, r.uniform(-.5, .5, k)[idm] + .5 * big, 24); return img, a, D


def painted(img, ang, seed, L=1., det=1., D=None):
    """large strokes first, small ones last; near the joints the drawing stays clean"""
    J = .30 if D is None else None; P = [(2.0, 74 * L, 30 * L, .012, .005, .22, .80, 0), (2.4, 40 * L, 15 * L, .014, .005, .20, .75, .035), (2.6 * det, 22 * L, 7 * L, .011, .004, .16, .75, .050), (2.6 * det, 12 * L, 4 * L, .008, .003, .12, .75, .070)]
    o = paint(img, ang, P, seed)
    if D is not None: k = (sstep(16, 5, D) * .62)[..., None]; o = o * (1 - k) + blur(img, .7) * k
    return o


def plain():
    a = fbm(N, N, 3, 3, 401, 5); b = fbm(N, N, 9, 9, 402, 5); c = warp(fbm(N, N, 5, 5, 403, 4), a * 90, b * 60); vein = sstep(.045, 0, np.abs(c)) * sstep(0, .3, a); v = .055 * a + .040 * b - .045 * vein; return painted(tone(v, .016 * b), (a * 1.6 + .4).astype(np.float32), 41, 1.2, .8)


def rock():
    """broken cliff: tall leaning planes, larger ones carry smaller ones, lines only here and there"""
    wx = fbm(N, N, 3, 3, 511, 4) * 46; wy = fbm(N, N, 3, 3, 512, 4) * 60; r = np.random.default_rng(505); v = np.zeros((N, N), np.float32); warm = v.copy(); E = v.copy(); ang = v.copy()
    for (cy, cx, amp, seed, ln) in ((3, 6, .105, 521, .08), (6, 13, .060, 522, .05), (13, 25, .034, 523, .03)):
        f1, f2, idn, vx, vy = worley(N, N, cy, cx, seed, .95); f1, f2, vx, vy = (warp(q, wy * (3 / cy + .2), wx * (3 / cy + .2)) for q in (f1, f2, vx, vy)); Y, X = np.mgrid[0:N, 0:N].astype(np.float32); idn = idn[(Y + wy * (3 / cy + .2)).round().astype(int) % N, (X + wx * (3 / cy + .2)).round().astype(int) % N]
        q = r.normal(size=(cy * cx, 3)); v += amp * np.clip(.8 * q[idn, 0] + 1.1 * vy * -1 * .8 - .7 * vx, -1.5, 1.5); warm += .007 * q[idn, 1]; m = sstep(-.10, .30, fbm(N, N, 5, 5, seed + 40, 3)); E += -ln * 1.8 * sstep(.09, 0, f2 - f1) * m + ln * 1.2 * sstep(.05, .12, f2 - f1) * sstep(.24, .12, f2 - f1) * m
        if cy == 3: ang = np.pi / 2 + .45 * q[idn, 2].clip(-1, 1)
    v += E + .06 * fbm(N, N, 3, 3, 531, 5) + .03 * fbm(N, N, 14, 14, 532, 4); moss = sstep(.12, .46, fbm(N, N, 4, 4, 533, 5)) * .4; return painted(tone(v, warm + .012 * fbm(N, N, 4, 4, 534, 3), moss), ang.astype(np.float32), 51, 1.1)


def ground():
    a = fbm(N, N, 3, 3, 601, 5); b = fbm(N, N, 10, 10, 602, 4); c = fbm(N, N, 34, 34, 603, 3); v = .07 * a + .07 * b + .10 * c; img = tone(v, .03 * b + .03 * a); ang = (np.pi / 2 + .9 * b).astype(np.float32)
    o = paint(img, ang, [(2.0, 60, 26, .02, .012, .5, .8, 0), (2.4, 34, 9, .035, .016, .45, .75, .02), (3.0, 24, 5, .055, .02, .40, .75, .03)], 61); return o


def bark():
    """silver bark: long flowing ridges and a few dark slits"""
    wx = fbm(N, N, 2, 3, 701, 4) * 60 + fbm(N, N, 5, 5, 702, 3) * 16; a = warp(fbm(N, N, 2, 14, 703, 4), wx * 0, wx); b = warp(fbm(N, N, 3, 34, 704, 3), wx * 0, wx); rid = 1 - np.abs(warp(fbm(N, N, 2, 11, 705, 3), wx * 0, wx)) * 2.6; rid = np.clip(rid, 0, 1)
    v = .085 * a + .055 * b - .15 * rid ** 5 + .02 * rid; f1, *_ = worley(N, N, 9, 5, 706, .9, aspect=3.2); slit = sstep(.20, .08, np.hypot(warp(f1, wx * .1, wx * .3), 0)) * sstep(-.1, .15, fbm(N, N, 3, 3, 707, 3)); v = v - .20 * slit
    return painted(tone(v, .05 * a), (np.pi / 2 + np.gradient(blur(wx, 3), axis=0) * -1).astype(np.float32), 71, 1.0)


def cobble():
    f1, f2, idn, vx, vy = worley(N, N, 9, 9, 801, .72); e = f2 - f1 + .04 * fbm(N, N, 16, 16, 803, 3); r = np.random.default_rng(802); q = r.normal(size=(81, 2)); h = sstep(.05, .30, e); gy, gx = np.gradient(blur(h, 2) * 20); light = np.clip(-(gx * .55 + gy * .85), -1, 1)
    v = q[idn, 0] * .045 + .13 * np.maximum(light, 0) - .13 * np.maximum(-light, 0) + .05 * fbm(N, N, 8, 8, 804, 4); j = sstep(.11, .03, e); v = lerp(v, -.25 + .06 * fbm(N, N, 20, 20, 805, 3), j); return painted(tone(v, q[idn, 1] * .02, j * .8), along(e * 60, q[idn, 0] * .6, 16), 81, .8, D=e * 60)


def mosaic():
    """fish-scale tiles for the floor of the pool"""
    n = 8; y = np.arange(N)[:, None] * n * 2 / N; x = np.arange(N)[None] * n / N; best = np.full((N, N), 9., np.float32); idm = np.zeros((N, N), int)
    done = np.zeros((N, N), bool); ry = np.floor(y).astype(int)
    for k in (1, 0, -1):
        cy = ry + k; ox = (cy % 2) * .5; cx = np.round(x - ox) + ox; d = np.hypot((x - cx) * 1.0, (y - cy) * .5 * 1.0); m = (d < .5) & (~done) & (y - cy <= .02 * 0 + 1); best = np.where(m, d, best); idm = np.where(m, (cy % (2 * n)) * 97 + (np.round(cx * 2) % (2 * n)).astype(int), idm); done |= m
    r = np.random.default_rng(901); q = r.normal(size=(4000, 2)); e = .5 - best; v = q[idm % 4000, 0] * .07 + .10 * sstep(.16, .05, e) * sstep(.03, .06, e) - .22 * sstep(.045, .01, e) + .06 * fbm(N, N, 5, 5, 903, 4); return painted(tone(v, q[idm % 4000, 1] * .03), along(e * 128, np.full((N, N), .4, np.float32), 22), 91, .75, D=e * 128)


def drawn(seed, *a):
    img, ang, D = blocks(*a); return painted(img, ang, seed, D=D)


MAKE = {
    'plain': plain,
    'wall': lambda: drawn(12, 11, [1, .82, 1.1, .9, 1.05, .95, 1], .20, .42, 3.5, 9, .036, .35, .45),
    'paving': lambda: drawn(32, 31, [1.1, .8, 1.25, .9, 1.0], .17, .40, 5., 10, .042, .8, .9),
    'rock': rock, 'ground': ground, 'bark': bark, 'cobble': cobble, 'mosaic': mosaic}

if __name__ == '__main__':
    for k in (sys.argv[1:] or MAKE): img = np.clip(MAKE[k](), 0, 1); img = np.clip(img + (srgb(.5) - srgb(lin(img).mean())), 0, 1); save(f't_{k}.webp', img, 82); peek(f't_{k}.png', img)
