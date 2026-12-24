# -*- coding: utf-8 -*-
"""银星 - everything that sits on the dress: gold piping, collar band, stars, chains, choker, boot ornaments."""
import numpy as np
from yx_common import *
from yx_geo import *
from yx_orn import *

COL = "YX_Trim"
A = lambda px, py: ((px - 306.5) * 1.799e-3, (990 - py) * 1.799e-3)        # A01 pixel -> X, Z


class Surf:
    """Ray target made of one or more (nv, nu, 3) grids."""

    def __init__(self, *grids, closed=True):
        V, F, k = [], [], 0
        for G in grids:
            c = closed; nv, nu = G.shape[:2]; V += [tuple(p) for p in G.reshape(-1, 3)]
            F += [(i * nu + j + k, i * nu + (j + 1) % nu + k, (i + 1) * nu + (j + 1) % nu + k, (i + 1) * nu + j + k) for i in range(nv - 1) for j in range(nu if c else nu - 1)]; k += nv * nu
        self.t = BVHTree.FromPolygons(V, F)

    def front(self, x, z, d=(0, 1, 0), o=None):
        o = Vector((x, -1.0, z)) if o is None else Vector(o); h = self.t.ray_cast(o, Vector(d))
        if h[0] is None:
            h = self.t.find_nearest(Vector((x, -.25, z)), .30)
            if h[0] is None or abs(h[0].x - x) > .03 or abs(h[0].z - z) > .03: return None, None
        n = np.array(h[1]); n = n if n @ np.array(d) < 0 else -n; return np.array(h[0]), n


def on(S, pts, off):
    """Project A01 pixels on the first surface seen from the front."""
    P, N = [], []
    for px, py in pts:
        x, z = A(px, py); p, n = S.front(x, z)
        if p is None: continue
        P.append(p + n * off); N.append(n)
    return np.array(P), np.array(N)


def dens(pts, n): return curve2(np.array(pts, float), n)


def curve2(P, n):
    return spline(P, n) if len(P) > 2 else P[0] * (1 - np.linspace(0, 1, n)[:, None]) + P[1] * np.linspace(0, 1, n)[:, None]


def piping(bag, P, N, w=.0022, th=.0011, m=0, taper=None):
    V, F, U = ribbon(P, N, w, th, taper); bag.add(V, F, U, m)


def grid_line(G, us, vs, off, closed=False, out=1):
    """Polyline on a grid with normals."""
    P = grid_sample(G, us, vs, closed); N = grid_normals(G, closed) * out; n = grid_sample(N, us, vs, closed); return P + unit(n) * off, unit(n)


def build(S, boot, mats):
    O = []; bod, sk, cg, sl, sp, bp, st, ov = [S[k] for k in ("bodice", "skirt", "collar", "sleeve", "side", "back", "streamer", "overlay")]
    # ================================================= collar band
    import yx_dress; B = Bag(); u, v0, w = yx_dress.collar_band(cg, S["collar_t"]); P, N = grid_line(cg, u, v0, .0012, out=-1)
    n_ = len(P); F = [(i * 6 + j, i * 6 + (j + 1) % 6, (i + 1) * 6 + (j + 1) % 6, (i + 1) * 6 + j) for i in range(n_ - 1) for j in range(6)]; U = np.array([(j / 5, i / n_) for i in range(n_) for j in range(6)])
    T_, N_, B_ = frame_path(P, N); prof = np.array([(-1, 0), (-.9, .8), (0, 1), (.9, .8), (1, 0), (0, -.5)])
    V = (P[:, None] + B_[:, None] * (prof[:, 0] / 2)[None, :, None] * w[:, None, None] + N[:, None] * (prof[:, 1] * .0008)[None, :, None]).reshape(-1, 3)
    B.add(V, F, U); B.mirror(); O.append(B.make("YX_CollarBand", COL, [mats["leather"]]))
    # ================================================= gold piping
    G = Parts("Bodice"); fr = Surf(bod); sf = Surf(sk)
    for pts in ([(283, 263), (287.5, 283), (292.5, 300), (293.5, 318), (293.8, 332)], [(331.5, 263), (328.5, 283), (324, 300), (323.4, 318), (323.2, 332)]):
        P, N = on(fr, dens(pts, 34), .0008); piping(G, P, N, .0021, .0010)
    # skirt seams follow the pleat crests: constant u, picked at the hem pixel
    G.to("Skirt"); nuS = sk.shape[1]; hem = sk[-1]; crest = {}
    for px in (237, 280, 339, 382):
        x = A(px, 0)[0]; f = np.where(hem[:, 1] < -.05)[0]; r = np.hypot(hem[f, 0], hem[f, 1] + .018)
        j = f[np.argmin(np.abs(hem[f, 0] - x) - 0.6 * (r - r.mean()))]; us = np.full(30, j / nuS); vs = np.linspace(.045, 1, 30); P, N = grid_line(sk, us, vs, .0011, True, -1); piping(G, P, N, .0024, .0010, taper=np.r_[np.linspace(.6, 1, 6), np.ones(24)])
        crest[px] = (P, N)
    # train: inset line along the front edge and the hem, plus a rolled border
    def inset(Gr, d, out):
        u_, v_ = arc_uv(Gr, False); nv, nu = Gr.shape[:2]; W = u_[:, -1]; H = v_[-1].mean()
        a = np.array([(np.interp(d, u_[i], np.linspace(0, 1, nu)), i / (nv - 1)) for i in np.linspace(int(nv * .22), nv - 1, 40).astype(int)]); vb = 1 - d / H; a = a[a[:, 1] < vb - .004]
        uu = np.linspace(a[-1, 0], 1, 150); b = np.c_[uu, np.full(150, vb)]; q = np.vstack([a, b]); return grid_line(Gr, q[:, 0], q[:, 1], .0014, False, out)
    e = np.vstack([np.c_[np.zeros(60), np.linspace(.12, 1, 60)], np.c_[np.linspace(0, 1, 190), np.ones(190)]]); P, N = grid_line(sp, e[:, 0], e[:, 1], 0, False, -1); V, F = tube(P, .0014, 6); Gm = Parts("Train"); Gm.add(V, F, m=1)
    P0, N0 = inset(sp, .0140, -1); piping(Gm, P0, N0, .0022, .0009, m=0)
    Gm.to("Sleeve")                                                               # sleeve hem: cream rolled border + fine gold line
    us = np.linspace(0, 1, 200, endpoint=True); P, N = grid_line(sl, us % 1.0, np.ones(200), 0, True, 1); V, F = tube(P, .0021, 6, caps=False); Gm.add(V, F, m=1)
    P, N = grid_line(sl, us, np.full(200, .962), .0012, True, 1); piping(Gm, P, N, .0016, .0008)
    for k in ("tier1", "tier2"):
        P, N = grid_line(S[k], us, np.ones(200), 0, True, 1); V, F = tube(P, .0010, 5, caps=False); Gm.add(V, F, m=1)
    P, N = grid_line(cg, np.linspace(0, 1, 120), np.ones(120), 0, False, 1); V, F = tube(P, .0011, 5); Gm.to("Collar").add(V, F, m=1); Gm.to("Train")
    # pointed overlay: rolled edge on its three free sides
    e = np.vstack([np.c_[np.zeros(40), np.linspace(.30, 1, 40)], np.c_[np.linspace(0, 1, 70), np.ones(70)], np.c_[np.ones(40), np.linspace(1, .35, 40)]]); P, N = grid_line(ov, e[:, 0], e[:, 1], 0, False, -1); V, F = tube(P, .0010, 5); Gm.add(V, F, m=1)
    e = np.c_[np.linspace(.04, .97, 60), np.full(60, .975)]; P, N = grid_line(ov, e[:, 0], e[:, 1], .0012, False, -1); piping(Gm, P, N, .0014, .0007)
    # streamer borders
    for j in (0., 1.):
        P, N = grid_line(st, np.full(40, j), np.linspace(0, 1, 40), 0, False, 1); V, F = tube(P, .0009, 4); Gm.add(V, F, m=1)
    Gm.mirror(); O += Gm.make("YX_Piping", COL, [mats["gold"], mats["cream"]]) + G.make("YX_Piping", COL, [mats["gold"], mats["cream"]]); Gb = Bag(); P, N = grid_line(bp, np.linspace(0, 1, 120), np.ones(120), 0, False, 1); V, F = tube(P, .0013, 6); Gb.add(V, F); O.append(Gb.make("YX_Piping_TrainBack", COL, [mats["cream"]]))
    # ================================================= stars and crosses (mirrored set)
    M = Parts("Collar"); slv = Surf(S["tier1"], S["tier2"], sl); col = Surf(cg, closed=False)
    def put(px, py, part, surf, off=.0025, tilt=None, up=None, bag=M, face=.55):
        """Ornament at an A01 pixel; face: how far it turns from the surface normal towards the front view."""
        x, z = A(px, py); p, n = surf.front(x, z)
        if p is None: return None
        m = unit(n * (1 - face) + np.array([0, -1.0, .05]) * face); w = np.ptp(part[0][:, 0]) * .5; o = off + w * np.sqrt(max(0, 1 - float(n @ m) ** 2)) * .55
        u_ = np.array([0, 0, 1.0]) if up is None else np.array(up, float); bag.add(*place(part, p + n * o, m, u_)); return p + n * o
    dn = lambda a, b: np.array([A(*a)[0] - A(*b)[0], 0, A(*a)[1] - A(*b)[1]])
    # arm: large cross on the collar flap, then a ladder of stars down to the cuff (A01 right half)
    put(395, 268, cross(.086, .036, "A"), col, .0030, up=dn((395, 268), (398, 315)))
    M.to("Sleeve"); lad = [((383, 306), .036, .021), ((386.5, 322), .034, .017), ((390, 336), .034, .023), ((394, 351), .036, .023)]
    for (px, py), h, w in lad: put(px, py, cross(h, w, "B"), slv, .0030, up=dn((384, 311), (396, 360)))
    put(398, 367, cross(.060, .028, "B"), slv, .0030, up=dn((398, 371), (403, 399)))
    P, N = on(slv, dens([(403, 398), (407, 405), (413, 414), (420, 421)], 20), .0028); chain(M, P)
    for (px, py), h, w in (((419.5, 411), .044, .027), ((426.5, 434), .040, .027), ((433, 455), .030, .022)): put(px, py, cross(h, w, "B"), slv, .0030, up=dn((419, 411), (436, 466)))
    # swags on the sleeve
    P, N = on(slv, dens([(361, 306), (366, 319), (374, 326), (381, 321), (385, 314)], 26), .0030); chain(M, P, scale=.85)
    P, N = on(col, dens([(393, 283), (384, 277), (374, 272), (364, 266)], 22), .0030); chain(M.to("Collar"), P, scale=.85); M.to("Train")
    # train: three clusters on the front panel
    tr = Surf(sp, closed=False); tro = Surf(sp, ov, closed=False)
    put(427.5, 590, cross(.167, .036, "A"), tro, .0035, up=dn((427, 590), (438, 682)))
    put(415, 706, cross(.170, .040, "A"), tr, .0035, up=dn((415, 706), (426, 803)))
    put(427, 834, cross(.238, .050, "C"), tr, .0035, up=dn((427, 834), (440, 966)))
    P, N = on(tr, dens([(426, 745), (437, 764), (449, 779), (464, 795), (483, 809)], 44), .0032); chain(M, P, bead_every=9, bm=1)
    P, N = on(tro, dens([(401, 664), (409, 688), (423, 705), (438, 710), (448, 700), (453, 676)], 44), .0032); chain(M, P, bead_every=11, bm=1)
    # back of the train (A04): cross with thorn arms near the slit, swag over the hip
    Bk = lambda px, py: ((277.5 - px) * 1.799e-3, (1003 - py) * 1.799e-3)
    def back(px, py, S_=tr):
        x, z = Bk(px, py); h = S_.t.ray_cast(Vector((x, 1.0, z)), Vector((0, -1, 0)))
        if h[0] is None:
            h = S_.t.find_nearest(Vector((x, .25, z)), .40)
            if h[0] is None: return None, None
        n = np.array(h[1]); return np.array(h[0]), (n if n[1] > 0 else -n)
    for (px, py), h, w, k in (((176, 738), .120, .036, "A"), ((156, 612), .125, .024, "A")):
        p, n = back(px, py)
        if p is not None: M.add(*place(cross(h, w, k), p + n * .003, n, (-.12 if px > 170 else -.05, 0, 1)))
    Q = [back(*q) for q in dens([(192, 590), (184, 612), (168, 630), (150, 640), (138, 618), (132, 598)], 30)]; Q = [p + n * .003 for p, n in Q if p is not None]
    if len(Q) > 6: chain(M, np.array(Q), bead_every=9, bm=1)
    M.to("Sleeve")                                                                # sleeve back swags
    for pts in ([(184, 262), (196, 296), (183, 322), (176, 352), (170, 380), (152, 418)], [(120, 440), (138, 428), (152, 420), (168, 428), (184, 448)]):
        Q = [back(px, py, slv) for px, py in dens(pts, 34)]; Q = [p + n * .003 for p, n in Q if p is not None]
        if len(Q) > 6: chain(M, np.array(Q), bead_every=8, bm=1)
    p, n = back(153, 420, slv); M.add(*place(cross(.095, .030, "A"), p + n * .003, n))
    p, n = back(181, 318, slv); M.add(*place(cross(.040, .024, "B"), p + n * .003, n))
    # streamer pendants
    e = st[-1].mean(0) + np.array([0, 0, .010]); M.to("Train").add(*place(cross(.098, .020, "A", .7), e + np.array([0, -.003, .026]), (.15, -1, 0)))
    M.mirror(); O += M.make("YX_Stars", COL, [mats["gold"], mats["pearl"]], smooth=False)
    # ================================================= centre pieces
    K = C = Parts("CollarBrooch"); f2 = Surf(cg, cg * np.array([-1, 1, 1]), closed=False); fb = Surf(bod)
    # brooch over the crossing of the lapels, the pendant hangs free in front of the bodice (A01 Z 1.361-1.256)
    zz = np.linspace(1.252, 1.345, 20); yy = np.array([min([q[0][1] for q in (f2.front(.0008, h), fb.front(.0008, h)) if q[0] is not None and abs(q[0][2] - h) < .006] or [-.10]) for h in zz]); k = np.polyfit(zz, yy, 1)[0]; c0 = np.min(yy - k * zz) - .0045; ln = lambda h: np.array([.0008, k * h + c0, h]); up_ = unit(ln(1.36) - ln(1.26)); nn_ = unit(np.array([0, -1.0, k])); nn_ = unit(nn_ - up_ * (nn_ @ up_))
    C.add(*place(cross(.104, .036, "C"), ln(1.3600) + nn_ * .0005, nn_, up_)); C.add(*place(star(.031, .052, .0070), ln(1.3370) + nn_ * .0020, nn_, up_)); C.add(*ball(.0034, ln(1.3370) + nn_ * .0085, 8, 6), m=2)
    for sx in (-1, 1):
        x_ = .0008 + sx * .0300; q, nn = f2.front(x_, 1.3185); a_ = q + nn * .0025; q, nn2 = fb.front(.0008 + sx * .0150, 1.2905); b_ = q + nn2 * .0045; m_ = ln(1.2915) + nn_ * .001; chain(C, catenary(a_, b_, .005, out=(0, -.002, 0)), scale=.70); chain(C, catenary(b_, m_, .002), scale=.70)
        C.add(*place(cross(.022, .009, "B"), b_ + np.array([0, -.0005, .003]), nn2)); C.add(*place(cross(.022, .010, "B"), a_ + np.array([0, -.001, .006]), nn))
    C.to("Belt")
    for nm, zc in (("YX_Belt1", 1.2265), ("YX_Belt2", 1.1785)):
        s1 = Surf(S[nm])
        for x, w_, h_ in ((-.0235, .0125, .0270), (.0300, .0235, .0315)):
            p, n = s1.front(x, zc); C.add(*place(star(w_, h_, .0036), p + n * .0012, n))
            for dx, dz in ((0, h_ / 2), (0, -h_ / 2), (w_ / 2, 0), (-w_ / 2, 0)):
                if w_ > .02: C.add(*ball(.00125, p + n * .0012 + np.array([dx, 0, dz]), 6, 5))
        h = s1.t.ray_cast(Vector((.0004, 1.0, zc - .005)), Vector((0, -1, 0))); C.add(*place(star(.0180, .0270, .0034), np.array(h[0]) + np.array([0, .0012, 0]), (0, 1, 0)))        # back of the belt (U03)
    # skirt swags with a star pendant (A01 left half)
    C.to("Skirt"); sk1 = Surf(sk)
    P, N = on(sk1, dens([(293, 343), (289, 360), (281, 374), (268, 386)], 26), .0045); chain(C, P); P, N = on(sk1, dens([(268, 386), (260, 381), (254, 372), (257, 360)], 18), .0045); chain(C, P)
    P, N = on(sk1, dens([(268, 386), (278, 394), (290, 395), (302, 388), (311, 374)], 30), .0045); chain(C, P)
    p, n = sk1.front(*A(267, 388)); C.add(*place(cross(.066, .022, "A"), p + n * .005, n, (.06, 0, 1)))
    # long pendant below the hem on her left thigh
    P, N = crest[339]; b = P[-1] + N[-1] * .003; C.add(*place(cross(.030, .010, "B"), b + np.array([0, 0, .018]), N[-1])); y = b[1] - .001; x = b[0]
    chain(C, np.array([(x, y, b[2] - .004), (x, y, b[2] - .048)]), scale=1.1)
    for dz, r in ((.012, .0030), (.050, .0040), (.066, .0034)): C.add(*ball(r, (x, y, b[2] - dz), 8, 6))
    C.add(*place(cross(.118, .046, "B", .6), (x, y, b[2] - .058)))
    # ================================================= choker
    import yx_head_surface as H; C.to("Choker")
    ph = np.arange(72) / 72 * 360 - 180; ring_ = H.surface(ph, np.full(72, H.ROW["neck2"] * .55 + H.ROW["neck1"] * .45)) * 1e-3; ring_[:, 2] += CHIN_Z; c = np.array([0, .004, 0]); rows = []
    d = ring_ - c; d[:, 2] = 0; d = unit(d); zc = 1.4390 + .0030 * -np.cos(np.radians(ph)) * -1; zc = 1.4400 - .0045 * np.cos(np.radians(ph))
    for dz, o in ((-.0047, .0006), (-.0036, .0019), (.0036, .0019), (.0047, .0006)): q = ring_ + d * o; q[:, 2] = zc + dz; rows.append(q)
    o = shell("YX_Choker", np.array(rows), COL, (mats["leather"],) * 3, thick=.0012, closed=True, out=1); O.append(o)
    fy = rows[1][36, 1] - .0010; z0 = 1.4365; a = np.arange(16) / 16 * 2 * np.pi
    V = np.vstack([np.stack([r * np.cos(a), np.full(16, y_), r * np.sin(a)], 1) for r, y_ in ((.0050, .001), (.0050, -.0012), (.0040, -.0020), (.0032, -.0012))]); C.add(V + np.array([0, fy, z0]), [f[::-1] for f in grid_faces(4, 16, close_v=True)])
    C.add(*place(star(.0060, .0060, .0015), (0, fy - .0016, z0)), m=2); skin = Surf(np.load(WORK + "/body_cache.npz")["V"][None][:, :2], closed=False) if False else None
    from mathutils.bvhtree import BVHTree as _B; d_ = np.load(WORK + "/body_cache.npz"); bt = _B.FromPolygons([tuple(v) for v in d_["V"]], [[int(i) for i in f if i >= 0] for f in d_["F"]])
    yb = lambda z_: bt.ray_cast(Vector((.0004, -1, z_)), Vector((0, 1, 0)))[0].y
    top = np.array([0, fy - .0022, z0 - .0045]); low = np.array([0, min(yb(1.384), yb(1.392)) - .0040, 1.374]); up_ = top - low; nrm = np.cross(np.array([1.0, 0, 0]), unit(up_)); nrm = nrm if nrm[1] < 0 else -nrm
    C.add(*place(cross(.058, .030, "S", .60), top, nrm, up_)); C.add(*ball(.0022, top - unit(up_) * .018 + nrm * .003, 8, 6), m=2)
    O += C.make("YX_Stars", COL, [mats["gold"], mats["pearl"], mats["crystal"]], smooth=False)
    # ================================================= boots
    Bt = Bag(); bg, cu = boot["boot"], boot["cuff"]; bs = Surf(bg); cs = Surf(cu)
    def bp_(z, dx=0.0, S_=bs):
        h = S_.t.ray_cast(Vector((.030 + dx, -1, z)), Vector((0, 1, 0))); n = np.array(h[1]); return np.array(h[0]), (n if n[1] < 0 else -n)
    p, n = bp_(.330, 0, cs); Bt.add(*place(cross(.082, .034, "A", .5), np.array([.030, p[1] - .003, .3440]), (0, -1, 0)))
    for z in (.2700, .2300, .1900):
        p, n = bp_(z); k = np.array([(0, .0175), (.0060, 0), (0, -.0175), (-.0060, 0)]); V = np.array([p + n * .0012 + np.array([a_, 0, b_]) for a_, b_ in k] + [p + n * .0030])
        Bt.add(V, [(0, 1, 4)[::-1], (1, 2, 4)[::-1], (2, 3, 4)[::-1], (3, 0, 4)[::-1]], m=1); Bt.add(*place(star(.0050, .0080, .0012), p + n * .0032, n)); Bt.add(*ball(.0014, bp_(z + .0195)[0] + n * .0012, 6, 5))
    p, n = bp_(.150); Bt.add(*place(cross(.082, .036, "A", .5), p + n * .0035, (n[0], n[1], n[2]), (0, -.18, 1)))
    # rear diamonds and side chain
    for z in (.2560, .2160):
        h = bs.t.ray_cast(Vector((.030, 1, z)), Vector((0, -1, 0))); p = np.array(h[0]); n = np.array([0, 1.0, 0]); k = np.array([(0, .0175), (-.0060, 0), (0, -.0175), (.0060, 0)])
        V = np.array([p + n * .0012 + np.array([a_, 0, b_]) for a_, b_ in k] + [p + n * .0030]); Bt.add(V, [(0, 1, 4)[::-1], (1, 2, 4)[::-1], (2, 3, 4)[::-1], (3, 0, 4)[::-1]], m=1); Bt.add(*place(star(.0050, .0080, .0012), p + n * .0032, n))
    sd = lambda z, y_: (lambda h: np.array(h[0]) + np.array([.0035, 0, 0]))(bs.t.ray_cast(Vector((1, y_, z)), Vector((-1, 0, 0))))
    Q = np.array([sd(z, -.022 - .004 * i / 12) for i, z in enumerate(np.linspace(.276, .205, 13))]); chain(Bt, Q, scale=.95); Bt.add(*place(cross(.066, .020, "A"), Q[-1] + np.array([.001, 0, .006]), (1, 0, 0)))
    # gold border on the cuff
    P = np.vstack([cu[-1], cu[-1][:1]]); V, F = tube(P, .0015, 6, caps=False); Bt.add(V, F, m=2)
    Bt.mirror(); O.append(Bt.make("YX_BootStars", COL, [mats["gold"], mats["patent"], mats["gold2"]], smooth=False))
    return [o for o in O if o]
