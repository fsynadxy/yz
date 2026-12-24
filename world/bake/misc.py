"""通用噪声与高空卷云，都可平铺。
noise：R 柔和起伏，G 水面焦散，B 干笔触的断续。cirrus：单通道，拉长的丝状云。"""
import numpy as np
from common import *

if __name__ == '__main__':
    n = 512; a = norm01(fbm(n, n, 4, 4, 1, 6)); w1, w2 = fbm(n, n, 4, 4, 2, 3) * 26, fbm(n, n, 4, 4, 3, 3) * 26; f1, f2, *_ = worley(n, n, 7, 7, 4, .95); c = sstep(.34, 0, warp(f2 - f1, w1, w2)) ** 1.6; g1, g2, *_ = worley(n, n, 13, 13, 5, .95); c = np.clip(.75 * c + .4 * sstep(.3, 0, warp(g2 - g1, w2, w1)) ** 2, 0, 1)
    b = np.random.default_rng(6).random((n, n)).astype(np.float32); b = norm01(blur(b, (1.0, 7)) + .35 * norm01(fbm(n, n, 8, 8, 7, 4)) * .1); b = np.clip((b - .5) * 1.7 + .5, 0, 1); planes('noise.webp', [a, c, b], 90)
    H, W = 512, 1024; f = fbm(H, W, 2, 2, 11, 5); g = fbm(H, W, 9, 3, 12, 6); s = warp(fbm(H, W, 22, 3, 13, 5), f * 80, f * 160); m = sstep(-.12, .55, f + .35 * g) * np.clip(.35 + 1.5 * s + .6 * g, 0, 1); m = np.clip(m, 0, 1); m = paint(m, np.clip(.9 * f, -.7, .7).astype(np.float32), [(2.2, 90, 9, .02, 0, .10, .7, 0), (2.6, 46, 4.5, .03, 0, .12, .65, .02)], 7, start=m.astype(np.float32)); planes('cirrus.webp', [m], 84); peek('cirrus.png', lerp(np.broadcast_to(hexc('#8493dc'), (H, W, 3)), hexc('#ffe6e6'), np.clip(m, 0, 1)[..., None] * .8)); peek('noise.png', np.stack([a, c, b], -1))
