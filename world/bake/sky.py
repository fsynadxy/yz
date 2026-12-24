"""银河：沿一条大圆展开的光带，只在夜里使用（加在天空渐变上）。R 银河的亮度，G 尘带与色彩变化，B 细碎的星屑。"""
import numpy as np
from common import *

H, W = 512, 2048
if __name__ == '__main__':
    v = (np.arange(H)[:, None] + .5) / H * 2 - 1; u = np.arange(W)[None] / W; big = fbm(H, W, 1, 4, 7, 5); w1 = fbm(H, W, 2, 8, 8, 6); w2 = fbm(H, W, 4, 16, 9, 6); c = .13 * np.sin(2 * np.pi * u * 2 + .6) + .20 * fbm(4, W, 1, 3, 10, 3)[:1]; d = v - c + .10 * w1
    wid = .20 + .10 * (np.sin(2 * np.pi * u + 1.2) * .5 + .5) + .06 * fbm(4, W, 1, 6, 11, 3)[:1]; core = np.exp(-(d / wid) ** 2); halo = np.exp(-(d / (wid * 2.3)) ** 2)
    cl = np.clip(.5 + 1.15 * w2 + .5 * big, 0, 1.4); lane = sstep(.17, 0, np.abs(d + .05 + .16 * warp(w2, w1 * 40, w1 * 60))) * np.clip(.62 + 1.1 * w1 + .5 * big, 0, 1); f1, f2, *_ = worley(H, W, 6, 24, 12, .95); branch = sstep(.22, .0, warp(f2 - f1, w1 * 50, w2 * 50)) * sstep(-.05, .25, big) * core
    m = (.80 * core * cl + .30 * halo * (.7 + .6 * w1)) * (1 - .78 * lane) * (1 - .40 * branch); m = np.clip(m, 0, 1); hue = np.clip(.5 + .9 * fbm(H, W, 2, 7, 13, 4) + .25 * w1, 0, 1); r = np.random.default_rng(3); dust = np.zeros((H, W), np.float32); n = 26000; y = np.clip((c.ravel()[0] * 0 + r.normal(size=n) * .30 + np.interp(r.random(n), np.linspace(0, 1, W), c.ravel())), -1, 1)
    xs = r.random(n); y = np.interp(xs, np.linspace(0, 1, W), c.ravel()) + r.normal(size=n) * .27; ok = np.abs(y) < .97; np.maximum.at(dust, (((y[ok] + 1) / 2 * H).astype(int), (xs[ok] * W).astype(int)), (r.random(n) ** 5)[ok].astype(np.float32)); dust = np.clip(blur(dust, .55) * 2.6, 0, 1) * (1 - .6 * lane)
    p = paint(np.stack([m, hue], -1).astype(np.float32), (.5 * w1).astype(np.float32), [(2., 60, 18, .010, .01, .5, .7, 0), (2.4, 28, 9, .014, .01, .6, .65, .03)], 5, start=np.stack([m, hue], -1).astype(np.float32)); fade = sstep(1., .80, np.abs(v)); m = np.clip(p[..., 0], 0, 1) * fade; hue = np.clip(p[..., 1], 0, 1); dust = dust * fade
    planes('galaxy.webp', [m, hue, dust], 84); col = lerp(hexc('#5a6be0'), hexc('#f0a9d8'), hue[..., None]); col = lerp(col, hexc('#fff3ea'), (m ** 1.6)[..., None]); peek('galaxy.png', hexc('#1f2560') + col * (m[..., None] * .75 + dust[..., None] * .8))
