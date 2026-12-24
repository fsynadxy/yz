"""植物图集：花簇、叶簇、垂花、草丛、晶花。2048 x 1024，八格，每格 512。
R 明暗，G 不透明度，B 每片花叶自己的随机数（用来做色相变化）。颜色由氛围和实例决定。"""
import numpy as np
from PIL import Image, ImageDraw
from common import *

SS = 3; T = 512


class Cell:
    """three grey pictures drawn at triple size"""
    def __init__(s): s.im = [Image.new('L', (T * SS, T * SS), 0) for _ in range(3)]; s.d = [ImageDraw.Draw(i) for i in s.im]
    def poly(s, P, v, h):
        q = [(x * SS, y * SS) for x, y in P]
        for d, c in zip(s.d, (v, 1, h)): d.polygon(q, fill=int(np.clip(c, 0, 1) * 255))
    def line(s, P, w, v, h):
        q = [(x * SS, y * SS) for x, y in P]
        for d, c in zip(s.d, (v, 1, h)): d.line(q, fill=int(np.clip(c, 0, 1) * 255), width=max(1, int(w * SS)), joint='curve')
    def out(s, spread=10):
        a = [np.array(i.resize((T, T), Image.LANCZOS), np.float32) / 255 for i in s.im]; m = a[1]; k = np.maximum(m, 1e-3); hard = np.array(s.im[1].resize((T, T), Image.BOX), np.float32) / 255
        for j in (0, 2): c = blur(a[j], spread, 'nearest') / np.maximum(blur(hard, spread, 'nearest'), 1e-3); a[j] = np.where(hard > .5, a[j] / np.maximum(hard, .5), c)          # colour bleeds outwards so that no dark rim shows
        return np.stack([np.clip(q, 0, 1) for q in a], -1)


def petal(cx, cy, a, L, W, tip=.75, n=9):
    """pointed petal which starts at (cx, cy)"""
    t = np.linspace(0, 1, n); w = np.sin(np.pi * t ** tip) * W * .5; x = np.concatenate([t * L, (t * L)[::-1]]); y = np.concatenate([w, -w[::-1]]); return list(zip(cx + x * np.cos(a) - y * np.sin(a), cy + x * np.sin(a) + y * np.cos(a)))


def blossoms(seed, n=430, size=(15, 25), petals=5, spread=1.0, tip=.62, wide=.62):
    c = Cell(); r = np.random.default_rng(seed); P = []
    lobes = [(256 + np.cos(k * 1.05 + seed) * r.uniform(60, 118), 258 + np.sin(k * 1.05 + seed) * r.uniform(46, 100), r.uniform(92, 128)) for k in range(6)]
    for i in range(n):
        lx, ly, lr = lobes[r.integers(0, 6)]; a = r.random() * 6.283; q = lr * r.random() ** .6; x, y = lx + np.cos(a) * q * spread, ly + np.sin(a) * q * .84; P.append((x, y, (y - ly) / lr))
    P.sort(key=lambda p: r.random() * .8 - p[2] * .55)                              # upper flowers last
    for i, (x, y, e) in enumerate(P):
        t = i / n; s = r.uniform(*size) * (1 - .12 * t); base = .30 + .42 * t - .17 * e + r.normal() * .05; h = r.random(); a0 = r.random() * 6.28; sq = r.uniform(.55, 1)
        if x < 28 or x > 484 or y < 28 or y > 484: continue
        for k in range(petals): a = a0 + k * 6.283 / petals + r.normal() * .1; ax, ay = np.cos(a), np.sin(a) * sq; c.poly(petal(x, y, np.arctan2(ay, ax), s * np.hypot(ax, ay), s * wide, tip, 7), base + .09 * np.dot((ax, ay), (-.6, -.8)) + r.normal() * .02, h)
        c.poly([(x + np.cos(b) * s * .14, y + np.sin(b) * s * .14) for b in np.linspace(0, 6.28, 7)[:-1]], base + .16, h)
    return c.out()


def leaves(seed, n=420, L=(20, 34)):
    c = Cell(); r = np.random.default_rng(seed); P = []
    for i in range(n): a = r.random() * 6.283; q = r.random() ** .55 * 205; P.append((256 + np.cos(a) * q, 258 + np.sin(a) * q * .92))
    P.sort(key=lambda p: r.random() * 260 - p[1] * .8)
    for i, (x, y) in enumerate(P):
        t = i / n; a = np.arctan2(y - 300, x - 256) + r.normal() * .7; l = r.uniform(*L); v = .22 + .46 * t - .16 * (y - 256) / 205 + r.normal() * .05; h = r.random(); p = petal(x, y, a, l, l * .42, .7, 7)
        if min(q[0] for q in p) < 8 or max(q[0] for q in p) > 504 or min(q[1] for q in p) < 8 or max(q[1] for q in p) > 504: continue
        c.poly(p, v, h); c.line([(x, y), (x + np.cos(a) * l * .9, y + np.sin(a) * l * .9)], .8, v + .10, h)
    return c.out()


def raceme(seed, cx, c, r, length=440, top=24):
    """hanging flowers, full above and thin towards the tip"""
    ph = r.random() * 6.28; ax = lambda t: cx + 9 * np.sin(t * 2.2 + ph) * t; c.line([(ax(t), top + t * length) for t in np.linspace(0, .96, 14)], 1.8, .30, .5); P = []
    for i in range(170): t = r.random() ** 1.25; w = (1 - t) ** .75 * 58 + 5; P.append((ax(t) + r.uniform(-1, 1) * w, top + 8 + t * length, t))
    P.sort(key=lambda p: -p[1] + r.random() * 70)
    for i, (x, y, t) in enumerate(P):
        s = 19 * (1 - .55 * t) * r.uniform(.8, 1.2); v = .34 + .36 * i / len(P) + r.normal() * .06 + .10 * (1 - t); h = r.random(); a = r.uniform(.2, 2.9)
        for k in range(3): c.poly(petal(x, y, a + (k - 1) * .75, s, s * .62, .6, 7), v + .05 * (1 - k), h)


def racemes(seed):
    c = Cell(); r = np.random.default_rng(seed); raceme(seed, 96, c, r, 455); raceme(seed + 1, 256, c, r, 380); raceme(seed + 2, 416, c, r, 425); return c.out()


def tuft(seed, n=34, hmax=440, w=13, flowers=0):
    c = Cell(); r = np.random.default_rng(seed); B = []
    for i in range(n): x = np.clip(256 + r.normal() * 88, 60, 452); B.append((x, hmax * r.uniform(.42, 1.) * (1 - .35 * abs(x - 256) / 200), np.clip(r.normal() * 60 + (x - 256) * .5, 12 - x, 500 - x), r.uniform(.6, 1.2) * w))
    B.sort(key=lambda b: -b[1] + r.random() * 120)
    for i, (x, h, lean, bw) in enumerate(B):
        k = 12; v = .52 + .26 * i / n + r.normal() * .07; hh = r.random(); m = 9
        for j in range(m):                                                       # dark root, light tip
            ts = np.linspace(j / m, (j + 1) / m + (.02 if j < m - 1 else 0), 4); L = [(x + lean * t ** 2.1 - bw * .5 * (1 - t) ** .75, 511 - h * t * (1 - .10 * t * abs(lean) / 100)) for t in ts]; R = [(x + lean * t ** 2.1 + bw * .5 * (1 - t) ** .75, 511 - h * t * (1 - .10 * t * abs(lean) / 100)) for t in ts]; t = (j + .5) / m; c.poly([(np.clip(a, 3, 509), b) for a, b in L + R[::-1]], v * (.42 + .62 * t), hh)
    return c.out(6)


def lilies(seed):
    """four stems of crystal flowers for the distance, 256 wide each half: two rows are not needed, the flowers stand side by side"""
    c = Cell(); r = np.random.default_rng(seed)
    for i in range(4):
        x0 = 64 + 128 * i; top = r.uniform(96, 170); lean = r.uniform(-16, 16); st = [(x0 + lean * t * t, 511 - (511 - top) * t) for t in np.linspace(0, 1, 12)]; c.line(st, 3.6, .34, .9)
        for k in range(3): a = -np.pi / 2 + r.uniform(-.55, .55); L = r.uniform(110, 210); y = 511 - r.uniform(0, 30); c.poly([(np.clip(p[0], x0 - 60, x0 + 60), p[1]) for p in petal(x0, y, a, L, 17, .8, 9)], r.uniform(.28, .46), .95)
        x, y = st[-1]; sq = r.uniform(.62, .9); a0 = -np.pi / 2 + r.uniform(-.2, .2)
        for ring, (n, L, W, v) in enumerate(((6, 58, 25, .56), (6, 47, 20, .74))):
            for k in range(n): a = a0 + (k + .5 * ring) * 6.283 / n; ax, ay = np.cos(a), np.sin(a) * sq; l = L * np.hypot(ax, ay) * r.uniform(.92, 1.06); aa = np.arctan2(ay, ax); vv = v + .15 * np.dot((ax, ay), (-.5, -.85)) + r.normal() * .02; c.poly(petal(x, y, aa, l, W, .85, 9), vv, .2 + .1 * ring); c.line([(x + np.cos(aa) * l * .15, y + np.sin(aa) * l * .15), (x + np.cos(aa) * l * .86, y + np.sin(aa) * l * .86)], .9, vv + .12, .2)
        for k in range(7): b = k * 6.283 / 6; q = 0 if k == 6 else 6.4; c.poly([(x + np.cos(b) * q + np.cos(e) * 3.6, y + np.sin(b) * q * sq + np.sin(e) * 3.6) for e in np.linspace(0, 6.28, 9)[:-1]], .97, 0.)
    return c.out(6)


if __name__ == '__main__':
    A = np.concatenate([np.concatenate([blossoms(1), blossoms(2, 380, (17, 28)), leaves(3), racemes(4)], 1), np.concatenate([tuft(5), tuft(6, 24, 400, 16), lilies(7), leaves(8, 300, (30, 50))], 1)], 0); planes('flora.webp', [A[..., 0], A[..., 1], A[..., 2]], 88)
    v, a, h = A[..., :1], A[..., 1:2], A[..., 2:]; peek('flora.png', lerp(np.broadcast_to(hexc('#5d66a8'), v.shape[:2] + (3,)), lerp(lerp(hexc('#7d74b4'), hexc('#8a86c8'), h), lerp(hexc('#fbf3fb'), hexc('#efe2f6'), h), v), a))
