"""星盘：登场点地面的镶嵌图案。线条和星形存成距离场，近看也不糊。
R 金线的距离场，G 银星的距离场，B 底色：星形的两面明暗、放射石板缝、笔触起伏。范围 12.8 米见方，中心是星盘圆心，图的下方是 +Z（面向观众）。"""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from common import *

SIZE, HALF, n = 4096, 6.4, 2048; K = SIZE / (2 * HALF); C = SIZE / 2; RANGE = .055      # metres of distance which fit into the 8 bits, on either side


def px(x, z): return (C + x * K, C + z * K)
def polar(r, a): return (r * np.sin(a), -r * np.cos(a))                          # a = 0 points to the back (-z), clockwise from above
def field(mask): d = ndi.distance_transform_edt(mask) - ndi.distance_transform_edt(~mask); return np.clip(d / K / RANGE * .5 + .5, 0, 1)


def star_pts(arms, waist, rot=0., bow=.0, steps=10):
    """four points with edges which bend inwards. arms: length towards back, right, front, left"""
    P = []; q = []
    for i in range(4):
        a = rot + i * np.pi / 2; tip = np.array(polar(arms[i], a)); mid = np.array(polar(waist, a + np.pi / 4)); nxt = np.array(polar(arms[(i + 1) % 4], a + np.pi / 2))
        for (p, r) in ((tip, mid), (mid, nxt)):
            for t in np.linspace(0, 1, steps, endpoint=False): c = p + (r - p) * t; c = c * (1 - bow * np.sin(np.pi * t)); P.append(tuple(c))
    return P


gold = Image.new('L', (SIZE, SIZE), 0); g = ImageDraw.Draw(gold); sil = Image.new('L', (SIZE, SIZE), 0); s = ImageDraw.Draw(sil); half = Image.new('L', (SIZE, SIZE), 0); hd = ImageDraw.Draw(half)
def ring(d, r, w): d.ellipse([*px(-r - w / 2, -r - w / 2), *px(r + w / 2, r + w / 2)], outline=255, width=max(2, int(round(w * K))))
def line(d, a, b, w): d.line([px(*a), px(*b)], fill=255, width=max(2, int(round(w * K))))
def dot(d, p, r, v=255): d.ellipse([*px(p[0] - r, p[1] - r), *px(p[0] + r, p[1] + r)], fill=v)
def star(d, p, r, rot=0., v=255, k=.17): d.polygon([px(p[0] + x, p[1] + z) for x, z in star_pts([r, r * .72, r * 1.25, r * .72], r * k, rot, .10)], fill=v)

for r, w in ((5.93, .050), (5.50, .022), (4.62, .034), (4.50, .014), (1.42, .030), (1.30, .012)): ring(g, r, w)
for i in range(180):                                                               # graduation of the outer circle
    a = i * np.pi / 90; L = .30 if i % 15 == 0 else .17 if i % 5 == 0 else .085; line(g, polar(5.50, a), polar(5.50 + L, a), .020 if i % 5 == 0 else .012)
for i in range(24):
    a = i * np.pi / 12 + np.pi / 24
    if i % 2 == 0: star(s, polar(5.06, a), .17, -a)
rng = np.random.default_rng(12); FIG = [[(0, -.24), (.22, -.1), (.12, .12), (-.14, .24)], [(-.2, -.2), (0, 0), (.24, -.16)], [(-.24, 0), (-.05, -.2), (.2, -.12), (.05, .18), (-.24, 0)], [(-.25, .16), (-.08, -.04), (.1, .06), (.26, -.2)], [(0, -.26), (0, .02), (-.2, .22)], [(-.22, -.14), (.02, -.22), (.2, 0), (0, .2)]]
for i in range(12):                                                                # little star figures between the two rings
    a = i * np.pi / 6 + np.pi / 24 + np.pi / 12; f = FIG[i % 6]; ca, sa = np.cos(a), np.sin(a); Q = [np.array(polar(5.06, a)) + np.array([x * 1.45 * ca - y * sa, x * 1.45 * sa + y * ca]) for x, y in f]
    for p, q in zip(Q[:-1], Q[1:]): line(g, p, q, .011)
    for j, p in enumerate(Q): dot(s, p, .040 if j % 3 == 1 else .026)
for i in range(8):                                                                 # phases of the moon on the middle circle
    a = i * np.pi / 4 + np.pi / 8; p = polar(3.35, a); dot(g, p, .225); dot(g, p, .205, 0)
    m = Image.new('L', (SIZE, SIZE), 0); md = ImageDraw.Draw(m); dot(md, p, .165); t = (i + .5) / 8 * 2 - 1; ux, uz = polar(1, a + np.pi / 2); dot(md, (p[0] + ux * t * .34, p[1] + uz * t * .34), .165 if abs(t) > .2 else .0, 0) if abs(t) > .2 else None; sil.paste(255, mask=m)
for i in range(96):
    a = i * np.pi / 48; da = abs((a - np.pi / 8 + np.pi / 8) % (np.pi / 4) - np.pi / 8)
    if da < .30 and abs(((a) % (np.pi / 2)) - np.pi / 4) < .70 and da > .02: dot(g, polar(3.35, a), .014)
ring(g, 2.62, .012)
P2 = star_pts([2.55] * 4, .46, np.pi / 4, .04); s.polygon([px(*p) for p in P2], fill=255)
big = [px(*p) for p in star_pts([4.42, 4.42, 4.42, 4.42], .62, 0, .05)]
s.polygon([px(*p) for p in star_pts([4.52] * 4, .72, 0, .05)], fill=0); s.polygon(big, fill=255)
g.polygon([px(*p) for p in star_pts([4.52] * 4, .72, 0, .05)], fill=0)
for i in range(4):                                                                 # veins in gold along the ridges
    a = i * np.pi / 2; line(g, polar(.62, a), polar(4.36, a), .012); b = a + np.pi / 4; line(g, polar(.62, b), polar(2.50, b), .010) if False else None
ring(g, .62, .024); dot(s, (0, 0), .60, 0); star(s, (0, 0), .50, 0, 255, .26)
GD = np.array(gold) > 127; SD = np.array(sil) > 127; f = lambda a: np.array(Image.fromarray((a * 255).astype(np.uint8)).resize((n, n), Image.LANCZOS), np.float32) / 255
R = f(field(GD)); G = f(field(SD))
yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); X = (xx + .5 - n / 2) * 2 * HALF / n; Z = (yy + .5 - n / 2) * 2 * HALF / n; r = np.hypot(X, Z); a = np.arctan2(X, -Z) % (2 * np.pi)
def facet(rot): t = (a - rot) % (np.pi / 2); return np.where(t < np.pi / 4, 1., 0.)          # each arm has a bright and a dark side
isbig = np.array(Image.fromarray(np.zeros((8, 8), np.uint8)).resize((n, n))) * 0.; m = Image.new('L', (SIZE, SIZE), 0); ImageDraw.Draw(m).polygon(big, fill=255); isbig = np.array(m.resize((n, n), Image.LANCZOS), np.float32) / 255
fa = lerp(facet(np.pi / 4), facet(0.), isbig); fa = np.where(r < .60, facet(0.), fa); fa = blur(fa.astype(np.float32), .8, 'nearest')
big_n = fbm(n, n, 4, 4, 5, 5); fine = fbm(n, n, 22, 22, 6, 5); K2 = [(0, 1.36, 1), (1.36, 2.62, 8), (2.62, 4.56, 16), (4.56, 5.5, 24), (5.5, 9, 48)]; J = np.full((n, n), 9., np.float32); idv = np.zeros((n, n), np.float32); q = np.random.default_rng(4)
for i, (r0, r1, k) in enumerate(K2):
    sel = (r >= r0) & (r < r1); da = 2 * np.pi / k; o = (.5 * da if i % 2 else 0) + (da / 4 if i == 4 else 0); t = (a + o) / da; u = np.abs(t - np.round(t)) * da * r if k > 1 else np.full_like(r, 9.); d = np.minimum(u, np.minimum(np.abs(r - r0), np.abs(r1 - r))); J = np.where(sel, d, J); idv = np.where(sel, q.normal(size=k + 1)[np.floor(t).astype(int) % k], idv)
base = .50 + .070 * idv.clip(-1.6, 1.6) + .16 * big_n + .10 * fine; base = lerp(base, .16, sstep(.016, .004, J)); base = base + .10 * sstep(.018, .03, J) * sstep(.07, .035, J); base = paint(np.clip(base, 0, 1).astype(np.float32), (a + np.pi / 2 + .6 * big_n).astype(np.float32), [(2., 60, 22, .02, 0, .3, .7, .02), (2.4, 30, 10, .025, 0, .3, .65, .04)], 3, start=np.clip(base, 0, 1).astype(np.float32))
star_v = np.clip(.40 + .42 * fa + .10 * fine + .10 * big_n, 0, 1); B = lerp(base, star_v, sstep(.47, .53, G))
if __name__ == '__main__':
    planes('dial.webp', [R, G, B], 90); gm = sstep(.47, .53, R)[..., None]; sm = sstep(.47, .53, G)[..., None]; c = lerp(hexc('#4c4570'), hexc('#7f78a8'), np.clip(B, 0, 1)[..., None]); c = lerp(c, lerp(hexc('#a9a3c8'), hexc('#efeaf6'), B[..., None]), sm); c = lerp(c, hexc('#d8c08c'), gm); c = np.where((r < 6.0)[..., None], c, hexc('#cfc9dc')); peek('dial.png', c)
