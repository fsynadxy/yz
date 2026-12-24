# -*- coding: utf-8 -*-
"""银星 - physics of hair, cloth and pendants: extended position based dynamics (XPBD) in metres and seconds.  Pure numpy; tools/viewer/physics.js
runs the same passes in the same order from the same table (data/physics.json), both give the same positions.

Every loose part is a chain of particles that hangs on a bone of the body.  Forces: gravity 9.81 m/s2, air drag against the moving air (wind).
Constraints: fixed length of every link, bending towards the modelled curve, lateral threads between neighbouring chains (skirt ring, train,
sleeves, hair), contact with friction between the links and the dressed figure, the floor.
A real strand keeps its curve because of its own stiffness and the hair below it.  That share is solved once (calibrate): a constant support
force per particle that makes the modelled, standing figure an exact equilibrium under gravity.  It turns with the heading of the figure only, so
everything still falls, swings and lags like a hanging body as soon as she moves."""
import json
import numpy as np
HZ, ITER, G = 120, 2, 9.81
#            bend root, bend tip (1/s2), air drag, inner friction (1/s), wind share, contact friction, bend limit (deg), thread pull, thread push, thickness (m, 0 = measured), colliders
PARAM = {"hair_fringe": (900, 700, 3.0, 9.0, .30, 0, 30, 0, 0, .001, ""), "hair_side": (420, 260, 3.0, 7.0, .45, 0, 40, 0, 0, .001, ""),
         "hair_front": (75, 26, 2.0, 3.2, .75, .25, 55, .10, .03, 0, "neck torso skirt arm sleeve hand"), "hair_back": (70, 14, 1.9, 2.6, 1.0, .20, 50, .16, .05, 0, "neck torso skirt arm sleeve train hand"),
         "hair_sweep": (85, 20, 1.9, 2.8, .9, .20, 50, .08, .02, 0, "neck torso skirt arm sleeve hand"), "hair_ahoge": (1500, 1100, 3.0, 24.0, .8, 0, 35, 0, 0, .001, ""),
         "acc_ribbon": (60, 26, 3.0, 3.0, 1.0, .2, 60, 0, 0, .003, "neck torso arm"), "acc_bead": (8, 4, .8, .8, .3, 0, 80, 0, 0, .002, ""), "choker": (10, 10, 1.2, 3.0, .1, .3, 85, 0, 0, .003, "torso"),
         "skirt_pendant": (6, 4, .7, .8, .15, .2, 80, 0, 0, .006, "leg"), "skirt": (260, 150, 3.2, 7.0, .35, .15, 45, .55, .25, .006, "leg hand"), "train": (230, 120, 3.0, 6.5, .7, .10, 28, .55, .42, .008, "leg skirt hand"),
         "streamer": (120, 60, 3.0, 5.0, .8, .2, 50, 0, 0, .004, "leg skirt"), "bow": (150, 70, 2.8, 3.6, .5, .2, 50, 0, 0, .005, "skirt torso"), "sleeve": (12, 7, 3.0, 5.0, .5, .20, 100, .06, 0, .006, "torso skirt leg fore hand")}


def param(k): return next(PARAM[q] for q in sorted(PARAM, key=len, reverse=True) if k.startswith(q))


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def turn(a, b):
    """(n, 3, 3) shortest rotations that take the unit vectors a to b."""
    c = np.cross(a, b); d = np.clip((a * b).sum(1), -.9999, 1); K = np.zeros((len(a), 3, 3)); K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -c[:, 2], c[:, 1], c[:, 2], -c[:, 0], -c[:, 1], c[:, 0]; return np.eye(3) + K + K @ K / (1 + d)[:, None, None]


def rot(M, v): return np.einsum("nij,nj->ni", M, v)


def table(C, rest, colliders=None, thick=None, links=(), rows=()):
    """C chain -> (parent bone, joints); rest bone -> (head, tail); colliders {"pts": [[x, y, z, r, [bone, weight, ...]]], "caps": [[i, j, kind, outward direction]]};
    a capsule with an outward direction is a piece of a surface: links behind it are inside of the figure and get pushed out;
    thick bone -> inner half thickness of what hangs on it; links [[chain a, chain b, share, slant]] threads between chains, level by level; slant: also crosswise to the next level (shear);
    rows [[chains side by side in one cloth], closed]: their links turn about their own axis with the cloth."""
    B = []
    for k, (p, Q) in C.items():
        n = len(Q) - 1; q = param(k)
        for i in range(n):
            u = i / max(n - 1, 1); b = f"{k}_{i + 1}"; B.append([b, f"{k}_{i}" if i else p, round(q[0] * (q[1] / max(q[0], 1e-9)) ** u, 2), q[2], q[3], q[4] * (.35 + .65 * (i + 1) / n), q[5], q[6], round(q[9] or (thick or {}).get(b, .006), 5), q[10]])
    ix = {b[0]: i for i, b in enumerate(B)}; T = []; side = [[-1, -1] for _ in B]
    for names, closed in rows:
        for j, k in enumerate(names):
            a, b = (names[(j - 1) % len(names)], names[(j + 1) % len(names)]) if closed else (names[max(j - 1, 0)], names[min(j + 1, len(names) - 1)])
            for i in range(len(C[k][1]) - 1): side[ix[f"{k}_{i + 1}"]] = [ix[f"{q}_{min(i + 1, len(C[q][1]) - 1)}"] for q in (a, b)]
    for a, b, f, *sl in links:
        n = min(len(C[a][1]), len(C[b][1])) - 1; q = param(a)
        for i in range(n):
            T.append([ix[f"{a}_{i + 1}"], ix[f"{b}_{i + 1}"], round(q[7] * f, 3), round(q[8] * f, 3)])
            if sl and i + 1 < n: T += [[ix[f"{a}_{i + 1}"], ix[f"{b}_{i + 2}"], round(q[7] * f * sl[0], 3), round(q[8] * f * sl[0], 3)], [ix[f"{a}_{i + 2}"], ix[f"{b}_{i + 1}"], round(q[7] * f * sl[0], 3), round(q[8] * f * sl[0], 3)]]
    # threads that share no particle can be solved together: colour by greedy matching
    col, left = [], T
    while left:
        used, g, r = set(), [], []
        for t in left: (r if t[0] in used or t[1] in used else g).append(t); used |= {t[0], t[1]} if t in g else set()
        col.append(g); left = r
    D = {"hz": HZ, "iter": ITER, "bones": B, "side": side, "threads": col, "pts": (colliders or {}).get("pts", []), "caps": (colliders or {}).get("caps", []), "rest": {k: np.round(np.r_[v[0], v[1]], 5).tolist() for k, v in rest.items()}}
    P = Physics(D); D["support"] = np.round(P.calibrate(), 6).tolist(); return D


class Physics:
    def __init__(self, D):
        self.D = D; self.h = 1 / D["hz"]; self.it = D["iter"]; B = D["bones"]; self.names = [b[0] for b in B]; self.ix = ix = {n: i for i, n in enumerate(self.names)}; J = {k: (np.array(v[:3]), np.array(v[3:])) for k, v in D["rest"].items()}; self.J = J; n = self.n = len(B)
        self.par = np.array([ix.get(b[1], -1) for b in B]); self.anchor = [b[1] if b[1] not in ix else None for b in B]; lv = np.zeros(n, int)
        for i in range(n): lv[i] = lv[self.par[i]] + 1 if self.par[i] >= 0 else 0
        self.levels = [np.flatnonzero(lv == l) for l in range(lv.max() + 1)]; self.K, self.drag, self.fric, self.wind, self.mu, lim, self.rad = (np.array([b[j] for b in B], float) for j in range(2, 9)); self.cl, self.sl = np.cos(np.radians(lim)), np.sin(np.radians(lim)); self.kinds = [b[9].split() for b in B]
        self.h0 = np.array([J[k][0] for k in self.names]); self.t0 = np.array([J[k][1] for k in self.names]); d = self.t0 - self.h0; self.len = np.linalg.norm(d, axis=1); self.dir = d / self.len[:, None]; q = self.K * self.h ** 2; self.kb = q / (1 + q)
        self.gap = self.h0 - np.array([self.t0[p] if p >= 0 else self.h0[i] for i, p in enumerate(self.par)])          # a pendant may hang beside the end of its parent
        self.th = [np.array(g, float).reshape(-1, 4) for g in D["threads"]]; self.th = [(g[:, 0].astype(int), g[:, 1].astype(int), np.linalg.norm(self.t0[g[:, 0].astype(int)] - self.t0[g[:, 1].astype(int)], axis=1), g[:, 2], g[:, 3]) for g in self.th]
        self.f = np.array(D["support"]) if "support" in D else self.guess(); self.body = [k for k in J if k not in ix]; self.phase = self.h0[:, 0] * 4 + self.h0[:, 1] * 3
        self.contact = True
        q = np.array(D.get("side", [[-1, -1]] * n)); self.tw = np.flatnonzero(q[:, 0] >= 0); self.ta, self.tb = q[self.tw].T if len(self.tw) else (self.tw, self.tw); self.ts0 = self.t0[self.tb] - self.t0[self.ta]
        self.hair = np.array([n.startswith(("hair_", "acc_")) for n in self.names])          # only hair and its ornaments get pushed out from behind a surface
        # colliders: end points are bound to bones like vertices
        P = D["pts"]; self.pr = np.array([p[3] for p in P]).reshape(-1); self.p0 = np.array([p[:3] for p in P], float).reshape(-1, 3); self.pb = [[(b, w / sum(p[4][1::2])) for b, w in zip(p[4][::2], p[4][1::2])] for p in P]; self.ca, self.cb = (np.array([c[j] for c in D["caps"]], int) for j in (0, 1)); self.ck = [c[2] for c in D["caps"]]; m = len(self.ck); self.cn0 = np.array([c[3:6] if len(c) > 3 else (0, 0, 0) for c in D["caps"]], float).reshape(-1, 3); self.sheet = np.abs(self.cn0).sum(1) > 0; at = self.body + self.names; at = {k: i for i, k in enumerate(at)}; self.wi = np.array([([at[b] for b, _ in q] + [0] * 4)[:4] for q in self.pb], int).reshape(-1, 4); self.ww = np.array([([w for _, w in q] + [0.0] * 4)[:4] for q in self.pb]).reshape(-1, 4)
        self.ok = np.array([[k in q for k in self.ck] for q in self.kinds], bool).reshape(n, m)
        if m: a = (self.h0 + self.t0)[:, None, :2]; b = (self.p0[self.ca] + self.p0[self.cb])[None, :, :2]; self.ok &= ((a * b).sum(2) > -.35 * np.linalg.norm(a, axis=2) * np.linalg.norm(b, axis=2)) | ~np.isin(self.ck, ("torso", "skirt", "train"))          # rings around the trunk: only the half on the side where the chain hangs
        self.sub = np.zeros((n, m))
        if m: s, u, d, P_, C_ = self.near(self.h0[:, None], self.t0[:, None], self.p0[self.ca][None], self.p0[self.cb][None]); d = np.where(self.sheet[None] & (((P_ - C_) * self.cn0[None]).sum(2) < 0), -d, d); need = self.pr[self.ca] * (1 - u) + self.pr[self.cb] * u + self.rad[:, None]; self.sub = np.maximum(need - d + 8e-4, 0); self.ok &= self.sub < .55 * need          # nothing pushes in the modelled pose, a link that starts deep in a collider ignores it; .8 mm is more than gravity moves a particle in one substep
        self.reset({k: (np.eye(3), np.zeros(3)) for k in self.body})

    # ---- statics
    def guess(self):
        """Support that holds every link sideways in the standing pose; the pull along the links is left to the length constraints."""
        g = np.array([0, 0, -G]); f = np.zeros((self.n, 3)); T = np.zeros((self.n, 3))
        for L in self.levels[::-1]:
            F = g + T[L]; a = (F * self.dir[L]).sum(1, keepdims=True) * self.dir[L]; f[L] = a - F
            for i, v in zip(L, a):
                if self.par[i] >= 0: T[self.par[i]] += v
        return f

    def calibrate(self, rounds=260):
        """Corrects the support until one step of the solver leaves the modelled pose untouched."""
        I = {k: (np.eye(3), np.zeros(3)) for k in self.body}
        self.contact = False
        for r in range(rounds): self.reset(I); self.step(I, I, 1.0, 0, 0, 1); d = self.x - self.t0; self.f -= .8 * d / self.h ** 2
        self.contact = True; self.left = np.abs(d).max(); return self.f

    # ---- state
    def reset(self, D):
        """Everything rigidly with the body."""
        self.R = np.tile(np.eye(3), (self.n, 1, 1)); self.x = self.t0.copy()
        for i in range(self.n): R, o = D[self.anchor[i]] if self.par[i] < 0 else (self.R[self.par[i]], self._o[self.par[i]]); self.R[i] = R; self._set(i, o); self.x[i] = R @ self.t0[i] + o
        self.aH = None; self.cB = None; self.p = self.x.copy(); self.cA = self.points(D); self.cP = self.cA.copy(); self.last = D

    def _set(self, i, o):
        if not hasattr(self, "_o") or len(self._o) != self.n: self._o = np.zeros((self.n, 3))
        self._o[i] = o

    def points(self, D):
        """World position of the collider points for a pose of the body; points on cloth follow the last state of the chains."""
        R = np.concatenate([np.array([D[k][0] for k in self.body]), self.R]); o = np.concatenate([np.array([D[k][1] for k in self.body]), self._o]); return ((np.einsum("pkij,pj->pki", R[self.wi], self.p0) + o[self.wi]) * self.ww[..., None]).sum(1)

    def outward(self, D):
        """Outward direction of the surface pieces, turned with the first bone of their first point."""
        R = np.concatenate([np.array([D[k][0] for k in self.body]), self.R]); return np.einsum("cij,cj->ci", R[self.wi[self.ca, 0]], self.cn0)

    @staticmethod
    def near(H, X, A, B):
        """Closest points of the segments H-X and A-B (arrays that broadcast against each other): s, u, distance, both points."""
        d1, d2, r = X - H, B - A, H - A; a = (d1 * d1).sum(-1) + 1e-12; e = (d2 * d2).sum(-1) + 1e-12; f = (d2 * r).sum(-1); c = (d1 * r).sum(-1); b = (d1 * d2).sum(-1); den = a * e - b * b
        s = np.where(den > 1e-12, np.clip((b * f - c * e) / np.maximum(den, 1e-12), 0, 1), .5); u = (b * s + f) / e; s = np.where(u < 0, np.clip(-c / a, 0, 1), np.where(u > 1, np.clip((b - c) / a, 0, 1), s)); u = np.clip(u, 0, 1); P = H + d1 * s[..., None]; C = A + d2 * u[..., None]; return s, u, np.linalg.norm(P - C, axis=-1), P, C

    def broad(self, steps):
        """Pairs of link and collider that can touch within the next frame: overlapping boxes, then spheres."""
        r_ = self.par < 0; h = np.where(r_[:, None], self.last_head(), self.x[self.par]); sp = np.abs(self.x - self.p).max(1); w = (self.rad + .015 + 2 * steps * np.maximum(sp, np.where(r_, 0, sp[self.par])))[:, None]; lo, hi = np.minimum(h, self.x) - w, np.maximum(h, self.x) + w; cB = self.cA if self.cB is None else self.cB; E = np.stack([self.cA[self.ca], self.cA[self.cb], cB[self.ca], cB[self.cb]]); r = np.maximum(self.pr[self.ca], self.pr[self.cb])[:, None]; q = -.06 * self.cN; a, b = E.min(0) + np.minimum(q, 0) - r, E.max(0) + np.maximum(q, 0) + r          # surface pieces reach 6 cm inwards
        m = self.ok.copy()
        for k in range(3): m &= (lo[:, None, k] < b[None, :, k]) & (hi[:, None, k] > a[None, :, k])
        i, j = np.nonzero(m); c, R = (a + b) / 2, np.linalg.norm(b - a - 2 * r, axis=1) / 2 + r[:, 0]; k = np.linalg.norm(c[j] - (h[i] + self.x[i]) / 2, axis=1) < R[j] + self.len[i] / 2 + w[i, 0]; i, j = i[k], j[k]; lv = np.empty(self.n, int)
        for l, L in enumerate(self.levels): lv[L] = l
        self.pairs = [(i[q], j[q]) for q in (lv[i] == l for l in range(len(self.levels)))]

    def last_head(self): return self.h0 if self.aH is None else self.aH

    @staticmethod
    def heading(R):
        """Turn about the vertical axis (cos, sin) contained in a rotation."""
        c, s = R[0, 0] + R[1, 1], R[1, 0] - R[0, 1]; l = np.hypot(c, s); return (c / l, s / l) if l > 1e-6 else (1.0, 0.0)

    def air(self, t, wind, T=None):
        """Velocity of the air at every particle (m/s): a breeze that comes and goes and small eddies."""
        w = lambda f: 2 * np.pi * (round(f * T) / T if T else f) * t; a = np.sin(w(.25) + .35 * self.phase); b = np.sin(w(.6) + 1.7 * self.phase); c = np.sin(w(1.15) + 2.9 * self.phase); s = wind * self.wind; return np.stack([s * (.22 * a + .12 * b), s * (.14 * a + .07 * c), s * .03 * b], 1)

    def step(self, D0, D1, s, t=0.0, wind=1.0, grav=1.0, T=None, gust=None):
        """One substep; the body moves from pose D0 to D1 and has reached the share s (0 - 1] of the way."""
        h = self.h; it = self.it; n = self.n; x, R = self.x, self.R; mix = lambda k: self.blend(D0[k], D1[k], s) if D0 is not D1 else D1[k]; A = {k: mix(k) for k in dict.fromkeys(a for a in self.anchor if a)}; c, sn = self.heading(A["hips"][0] if "hips" in A else mix("hips")[0])
        aR = np.array([A[a][0] if a else np.eye(3) for a in self.anchor]); aH = np.array([A[a][0] @ self.h0[i] + A[a][1] if a else np.zeros(3) for i, a in enumerate(self.anchor)]); root = self.par < 0; par = self.par
        if self.aH is None: self.aH = aH
        v = (x - self.p) / h; vp = np.where(root[:, None], (aH - self.aH) / h, v[par]); self.aH = aH; v = v + (vp - v) * np.minimum(self.fric * h, .5)[:, None]; W = self.air(t, wind, T) + (0 if gust is None else np.outer(self.wind, gust)); k = (self.drag * h)[:, None]; f = np.stack([self.f[:, 0] * c - self.f[:, 1] * sn, self.f[:, 0] * sn + self.f[:, 1] * c, self.f[:, 2]], 1); f = f + [0, 0, -G * grav]
        v = (v + k * W) / (1 + k) + f * h; l = np.linalg.norm(v, axis=1, keepdims=True); v = v * np.minimum(1, 9.0 / np.maximum(l, 1e-9)); self.p = x.copy(); x = x + v * h
        if len(self.ck): Pn = self.cA + (self.cB - self.cA) * s if self.cB is not None else self.cA; Pd = Pn - self.cP; self.cP = Pn
        for _ in range(it):
            for L in self.levels:                                                # bending and length, from the root to the tip
                r = root[L]; q = par[L]; H = np.where(r[:, None], aH[L], x[q] + rot(R[q], self.gap[L])); Rp = np.where(r[:, None, None], aR[L], R[q]); own = rot(Rp, self.dir[L]); ln = self.len[L]; X = x[L]; X = X + (H + own * ln[:, None] - X) * self.kb[L, None]
                d = X - H; l = np.linalg.norm(d, axis=1); wp = np.where(r, 0.0, 1.0); m = ((l - ln) / np.maximum(l, 1e-9) / (1 + wp))[:, None] * d; x[L] = X - m; g = ~r
                if g.any(): x[q[g]] += m[g]
                H = H + m * wp[:, None]; R[L] = turn(own, unit(x[L] - H)) @ Rp
            for i, j, l0, ks, kc in self.th:                                     # threads
                d = x[i] - x[j]; l = np.linalg.norm(d, axis=1); e = l - l0; m = (np.where(e > 0, ks, kc) * e / np.maximum(l, 1e-9) * .5)[:, None] * d; x[i] -= m; x[j] += m
            for l_, L in enumerate(self.levels):                                 # contact: the deepest collider of every link, then the floor
                r = root[L]; q = par[L]
                if len(self.ck) and self.contact and len(self.pairs[l_][0]):
                    i, j = self.pairs[l_]; ri = root[i]; H = np.where(ri[:, None], aH[i], x[par[i]]); a, u, d, P, C = self.near(H, x[i], Pn[self.ca[j]], Pn[self.cb[j]]); dep = self.pr[self.ca[j]] * (1 - u) + self.pr[self.cb[j]] * u + self.rad[i] - self.sub[i, j] - d; sh = self.sheet[j] & self.hair[i]; cn = self.cN[j]; sid = ((P - C) * cn).sum(1); inn = sh & (sid < 0); lat = np.sqrt(np.maximum(d * d - sid * sid, 0)); dep = np.where(inn, -1.0, dep)
                    if sh.any():                                                 # behind the nearest surface piece: inside of the figure
                        q = np.flatnonzero(sh); q = q[np.argsort(d[q], kind="stable")]; q = q[np.unique(i[q], return_index=True)[1]]; q = q[inn[q] & (d[q] < .07) & (lat[q] < self.pr[self.ca[j[q]]] + .02)]; dep[q] = 9 + d[q]
                    k = np.argsort(-dep, kind="stable"); k = k[np.unique(i[k], return_index=True)[1]]; k = k[(dep[k] > 0) & (~ri[k] | (a[k] > .12))]
                    if len(k):
                        I, j, r_, a, u, dep = i[k], j[k], ri[k], a[k], u[k], dep[k]; q_ = par[I]; ins = dep > 8; N = np.where(ins[:, None], cn[k], (P[k] - C[k]) / np.maximum(d[k], 1e-6)[:, None]); dep = np.where(ins, d[k] + self.pr[self.ca[j]] * (1 - u) + self.pr[self.cb[j]] * u + self.rad[I] - self.sub[I, j], dep); bx = a; bh = np.where(r_, 0.0, 1 - a); w = bx * bx + bh * bh; lam = np.minimum(dep, .02) / np.maximum(w, .02); mv = Pd[self.ca[j]] * (1 - u)[:, None] + Pd[self.cb[j]] * u[:, None]; dx = x[I] - self.p[I]; dh = np.where(r_[:, None], 0, x[q_] - self.p[q_]); rel = bx[:, None] * dx + bh[:, None] * dh - mv * (bx + bh)[:, None]
                        tg = rel - (rel * N).sum(1, keepdims=True) * N; lt = np.linalg.norm(tg, axis=1); fr = np.minimum(1, self.mu[I] * dep / np.maximum(lt, 1e-9)) / np.maximum(w, .02); mvx = N * lam[:, None] - tg * fr[:, None]; x[I] += mvx * bx[:, None]; g = ~r_; x[q_[g]] += (mvx * bh[:, None])[g]; e = N * (lam * ins)[:, None]; self.p[I] += e * bx[:, None]; self.p[q_[g]] += (e * bh[:, None])[g]          # getting out of the body gives no speed
                low = x[L, 2] < .012
                if low.any(): I = L[low]; x[I, 2] = .012; x[I, :2] -= (x[I, :2] - self.p[I, :2]) * .25
        for L in self.levels:                                                    # exact lengths, bend limit, final orientation
            r = root[L]; q = par[L]; H = np.where(r[:, None], aH[L], x[q] + rot(R[q], self.gap[L])); Rp = np.where(r[:, None, None], aR[L], R[q]); own = rot(Rp, self.dir[L]); N = unit(x[L] - H); c_ = (own * N).sum(1); m = c_ < self.cl[L]
            if m.any(): N[m] = own[m] * self.cl[L][m, None] + unit(N[m] - own[m] * c_[m, None]) * self.sl[L][m, None]
            x[L] = H + N * self.len[L, None]; R[L] = turn(own, N) @ Rp; self._o[L] = H - rot(R[L], self.h0[L]); self.Rp = None
        self.x = x; self.aR = aR

    @staticmethod
    def blend(a, b, s):
        """Between two rigid poses: the rotation is blended and made orthogonal again, the origin of the model moves on a line."""
        if s >= 1: return b
        M = a[0] * (1 - s) + b[0] * s; U, _, V = np.linalg.svd(M); return U @ V, a[1] * (1 - s) + b[1] * s

    def advance(self, D1, steps, t0, wind=1.0, grav=1.0, T=None, gust=None):
        """The body goes from its last pose to D1 in so many substeps."""
        D0 = self.last; self.cB = self.points(D1)
        if len(self.ck): self.cN = self.outward(D1); self.broad(steps)
        for i in range(steps): self.step(D0, D1, (i + 1) / steps, t0 + (i + 1) * self.h, wind, grav, T, gust)
        self.cA = self.cB; self.cB = None; self.last = D1

    def drawn(self):
        """Orientation of the links for drawing: links of a cloth are turned about their axis until the cloth between the neighbouring ribs lies flat."""
        R = self.R.copy(); i = self.tw
        if len(i):
            n = rot(R[i], self.dir[i]); flat = lambda v: v - (v * n).sum(1, keepdims=True) * n; s = flat(self.x[self.tb] - self.x[self.ta]); t = flat(rot(R[i], self.ts0)); a = np.arctan2((np.cross(t, s) * n).sum(1), (t * s).sum(1)); L = np.linalg.norm(self.ts0, axis=1); a = a * np.clip(np.minimum(np.linalg.norm(s, axis=1), np.linalg.norm(t, axis=1)) / (.25 * L) - .4, 0, 1)
            K = np.zeros((len(i), 3, 3)); K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -n[:, 2], n[:, 1], n[:, 2], -n[:, 0], -n[:, 1], n[:, 0]; R[i] = (np.eye(3) + np.sin(a)[:, None, None] * K + (1 - np.cos(a))[:, None, None] * K @ K) @ R[i]
        return R

    def local(self):
        """Rotation of every bone against its parent, in model axes."""
        R = self.drawn(); return {k: (self.aR[i] if self.par[i] < 0 else R[self.par[i]]).T @ R[i] for i, k in enumerate(self.names)}
