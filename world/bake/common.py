"""星垂之庭 · 贴图生成的公共工具：可平铺噪声、笔触、颜色与存盘。
全部贴图由脚本从零生成，不读取任何外部图片。"""
import os
import numpy as np
from numba import njit
from scipy import ndimage as ndi
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, '..', 'assets')
os.makedirs(OUT, exist_ok=True)


# ---------------------------------------------------------------- colour
def hexc(s):
    s = s.lstrip('#'); return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def lin(c): c = np.asarray(c, np.float32); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(c): c = np.clip(np.asarray(c, np.float32), 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
def lerp(a, b, t): return a + (b - a) * t
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def norm01(a): return (a - a.min()) / max(1e-9, a.max() - a.min())


# ---------------------------------------------------------------- tileable noise
def perlin(h, w, cy, cx, seed):
    """gradient noise in about -1 .. 1, repeats after the whole image"""
    r = np.random.default_rng(seed); a = r.random((cy, cx)) * 2 * np.pi; gx, gy = np.cos(a), np.sin(a)
    y = np.arange(h) * cy / h; x = np.arange(w) * cx / w; yi = y.astype(int); xi = x.astype(int); fy = (y - yi)[:, None]; fx = (x - xi)[None]
    def g(oy, ox): Y = ((yi + oy) % cy)[:, None]; X = ((xi + ox) % cx)[None]; return gx[Y, X] * (fx - ox) + gy[Y, X] * (fy - oy)
    u = fx ** 3 * (fx * (fx * 6 - 15) + 10); v = fy ** 3 * (fy * (fy * 6 - 15) + 10)
    return ((g(0, 0) * (1 - u) + g(0, 1) * u) * (1 - v) + (g(1, 0) * (1 - u) + g(1, 1) * u) * v).astype(np.float32) * 1.5


def fbm(h, w, cy, cx, seed, octaves=5, gain=.5):
    s = np.zeros((h, w), np.float32); a = 1; t = 0
    for i in range(octaves):
        if cy * 2 ** i > h or cx * 2 ** i > w: break
        s += a * perlin(h, w, cy * 2 ** i, cx * 2 ** i, seed + i * 17); t += a; a *= gain
    return s / t


def worley(h, w, cy, cx, seed, jitter=1.0, aspect=1.0):
    """F1, F2 (in cells) and id of the nearest point, repeating"""
    r = np.random.default_rng(seed); py = r.random((cy, cx)) * jitter + (1 - jitter) / 2; px = r.random((cy, cx)) * jitter + (1 - jitter) / 2
    y = (np.arange(h) + .5) * cy / h; x = (np.arange(w) + .5) * cx / w; yi = y.astype(int); xi = x.astype(int)
    f1 = np.full((h, w), 9., np.float32); f2 = f1.copy(); idn = np.zeros((h, w), np.int32); vx = np.zeros((h, w), np.float32); vy = vx.copy()
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            Y = (yi + oy) % cy; X = (xi + ox) % cx
            dy = ((yi + oy)[:, None] + py[np.ix_(Y, X)] - y[:, None]) * aspect; dx = (xi + ox)[None] + px[np.ix_(Y, X)] - x[None]
            d = np.sqrt(dx * dx + dy * dy); n = Y[:, None] * cx + X[None]
            m = d < f1; f2 = np.where(m, f1, np.minimum(f2, d)); idn = np.where(m, n, idn); vx = np.where(m, dx, vx); vy = np.where(m, dy, vy); f1 = np.where(m, d, f1)
    return f1.astype(np.float32), f2.astype(np.float32), idn, vx.astype(np.float32), vy.astype(np.float32)


def warp(img, dy, dx, mode='wrap'):
    h, w = img.shape[:2]; Y, X = np.mgrid[0:h, 0:w].astype(np.float32); c = [Y + dy, X + dx]
    if img.ndim == 2: return ndi.map_coordinates(img, c, order=1, mode='grid-wrap' if mode == 'wrap' else mode).astype(np.float32)
    return np.stack([ndi.map_coordinates(img[..., i], c, order=1, mode='grid-wrap' if mode == 'wrap' else mode) for i in range(img.shape[2])], -1).astype(np.float32)


def blur(a, s, mode='wrap'):
    s = (s, s) if np.isscalar(s) else s
    return ndi.gaussian_filter(a, tuple(s) + (0,) * (a.ndim - 2), mode=mode).astype(np.float32)


# ---------------------------------------------------------------- brush strokes (gouache look)
def _bristles(seed=5, n=64):
    r = np.random.default_rng(seed); b = r.random((n, n)).astype(np.float32); b = ndi.gaussian_filter(b, (.7, 9), mode='wrap'); return norm01(b).astype(np.float32)


BR = _bristles()


@njit(cache=True, fastmath=True)
def _paint(cv, base, ang, mask, n, L, W, jv, jh, ja, op, seed, BR, wrap, thr):
    H, Wd, C = cv.shape; np.random.seed(seed); nb = BR.shape[0]
    for _ in range(n):
        x = np.random.random() * Wd; y = np.random.random() * H; xi = int(x); yi = int(y)
        if mask[yi, xi] < np.random.random(): continue
        if thr > 0:
            e = 0.
            for c in range(C): e += abs(cv[yi, xi, c] - base[yi, xi, c])
            if e < thr: continue
        l = L * (.6 + .8 * np.random.random()); w = W * (.6 + .8 * np.random.random()); a = ang[yi, xi] + ja * np.random.randn(); ca = np.cos(a); sa = np.sin(a)
        v = jv * np.random.randn(); k = np.random.random() * nb; bend = .35 * np.random.randn()
        col = np.empty(C)
        for c in range(C): col[c] = base[yi, xi, c] + v + jh * np.random.randn()
        r = int(.5 * np.sqrt(l * l + w * w)) + 2
        for dy in range(-r, r + 1):
            Y = yi + dy
            if wrap: Y %= H
            elif Y < 0 or Y >= H: continue
            for dx in range(-r, r + 1):
                u = (dx * ca + dy * sa) / (l * .5); q = (-dx * sa + dy * ca) / (w * .5) + bend * (u * u - .33)
                if abs(u) > 1.15 or abs(q) > 1: continue
                X = xi + dx
                if wrap: X %= Wd
                elif X < 0 or X >= Wd: continue
                b = BR[int((q * .5 + .5) * (nb - 1)), int((u * .5 + .5) * (nb - 1) * .5 + k) % nb]
                e = 1 - abs(q) ** 4; t = (1.02 + .3 * (b - .5) - abs(u)) / .28
                if t <= 0: continue
                if t > 1: t = 1.
                al = op * e * t * (.62 + .5 * b)
                if al > 1: al = 1.
                for c in range(C): cv[Y, X, c] += (col[c] - cv[Y, X, c]) * al


def paint(base, ang, passes, seed=1, wrap=True, mask=None, start=None):
    """repaints an image with strokes. passes: (coverage, length, width, value jitter, hue jitter, angle jitter, opacity, threshold)"""
    base = base.astype(np.float32); two = base.ndim == 2
    if two: base = base[..., None]
    cv = (blur(base, 6, 'wrap' if wrap else 'nearest') if start is None else (start[..., None] if start.ndim == 2 else start)).astype(np.float32).copy(); h, w = base.shape[:2]
    if np.isscalar(ang): ang = np.full((h, w), ang, np.float32)
    m = np.ones((h, w), np.float32) if mask is None else mask.astype(np.float32)
    for i, (cov, L, W, jv, jh, ja, op, thr) in enumerate(passes):
        _paint(cv, base, ang.astype(np.float32), m, int(cov * h * w / (L * W)), L, W, jv, jh, ja, op, seed * 101 + i, BR, wrap, thr)
    return cv[..., 0] if two else cv


# ---------------------------------------------------------------- files
def save(name, img, q=88, lossless=False):
    a = np.clip(img, 0, 1); a = (a * 255 + .5).astype(np.uint8); p = os.path.join(OUT, name); im = Image.fromarray(a)
    if name.endswith('.webp'): im.save(p, quality=q, method=6, lossless=lossless, exact=True)
    else: im.save(p, optimize=True)
    print(f'{name:28s} {a.shape} {os.path.getsize(p) / 1024:.0f} KB'); return p


def planes(name, chans, q=86):
    """several grey channels under one another in a single picture; the loader puts them back into RGBA. Keeps every channel sharp and small"""
    return save(name, np.concatenate([np.asarray(c, np.float32) for c in chans], 0), q)


def peek(name, img):                                                             # working copies for looking at, not part of the project
    d = os.environ.get('PEEK', '/tmp'); a = (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(a).save(os.path.join(d, name))
