# -*- coding: utf-8 -*-
"""Small anti-aliased painter on float canvases (numpy + OpenCV)."""
import numpy as np, cv2


def hexc(h):
    h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


class Canvas:
    """RGB(A) float canvas addressed in user units: x0..x1 left to right, y0..y1 bottom to top."""

    def __init__(self, x0, x1, y0, y1, ppu, color=(1, 1, 1), alpha=None, ppv=None):
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1
        self.sx = ppu; self.sy = ppv or ppu
        self.w = int(round((x1 - x0) * self.sx)); self.h = int(round((y1 - y0) * self.sy))
        self.rgb = np.empty((self.h, self.w, 3), np.float32); self.rgb[:] = np.asarray(color, np.float32)
        self.a = None if alpha is None else np.full((self.h, self.w), alpha, np.float32)

    def px(self, P):
        P = np.asarray(P, float)
        return np.stack([(P[..., 0] - self.x0) * self.sx, (self.y1 - P[..., 1]) * self.sy], -1)

    def grid(self):
        x = self.x0 + (np.arange(self.w) + 0.5) / self.sx; y = self.y1 - (np.arange(self.h) + 0.5) / self.sy
        return np.meshgrid(x.astype(np.float32), y.astype(np.float32))

    # ---- compositing
    def comp(self, mask, color, opacity=1.0, mode="normal", roi=None, erase=False):
        c = hexc(color) if isinstance(color, str) else np.asarray(color, np.float32)
        ys, xs = (slice(None), slice(None)) if roi is None else roi
        m = (mask * opacity).astype(np.float32); d = self.rgb[ys, xs]
        if mode == "normal": t = c
        elif mode == "mul": t = d * c
        elif mode == "screen": t = 1 - (1 - d) * (1 - c)
        elif mode == "add": t = d + c
        if self.a is None:
            self.rgb[ys, xs] = d + (t - d) * m[..., None]
        else:
            a = self.a[ys, xs]; na = a + m - a * m
            k = np.where(na > 1e-6, m / np.maximum(na, 1e-6), 0)[..., None]
            self.rgb[ys, xs] = d + (t - d) * k; self.a[ys, xs] = na

    def _mask(self, polys, blur=0.0):
        P = [np.asarray(p, float) for p in polys]
        A = np.vstack(P); pad = 3 + int(blur * 3)
        x0 = max(int(np.floor(A[:, 0].min())) - pad, 0); y0 = max(int(np.floor(A[:, 1].min())) - pad, 0)
        x1 = min(int(np.ceil(A[:, 0].max())) + pad, self.w); y1 = min(int(np.ceil(A[:, 1].max())) + pad, self.h)
        if x1 <= x0 or y1 <= y0: return None, None
        SS = 4
        m = np.zeros(((y1 - y0) * SS, (x1 - x0) * SS), np.uint8)
        q = [np.round((p - np.array([x0, y0])) * SS * 16).astype(np.int32) for p in P]
        for k in q: cv2.fillPoly(m, [k], 255, lineType=cv2.LINE_AA, shift=4)
        m = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        if blur > 0: m = cv2.GaussianBlur(m, (0, 0), blur)
        return m, (slice(y0, y1), slice(x0, x1))

    def poly(self, pts, color, opacity=1.0, blur=0.0, mode="normal"):
        m, roi = self._mask([self.px(pts)], blur * self.sx)
        if m is not None: self.comp(m, color, opacity, mode, roi)

    def stroke(self, pts, width, color, opacity=1.0, taper=(0.0, 0.0), blur=0.0, mode="normal", n=48, wfn=None):
        """Smooth stroke through control points; width in user units, taper = fraction of length at each end."""
        q = curve(pts, n); t = np.linspace(0, 1, n)
        w = np.full(n, float(width)) if wfn is None else width * np.interp(t, np.linspace(0, 1, len(wfn)), wfn)
        if taper[0] > 0: w = w * np.clip(t / taper[0], 0, 1) ** 0.8
        if taper[1] > 0: w = w * np.clip((1 - t) / taper[1], 0, 1) ** 0.8
        p = self.px(q); d = np.gradient(p, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
        nrm = np.stack([-d[:, 1], d[:, 0]], 1) * (w * 0.5 * self.sx)[:, None]
        m, roi = self._mask([np.vstack([p + nrm, (p - nrm)[::-1]])], blur * self.sx)
        if m is not None: self.comp(m, color, opacity, mode, roi)

    def blob(self, cx, cy, rx, ry, color, opacity=1.0, power=2.0, rot=0.0, mode="normal"):
        """Gaussian-ish ellipse."""
        r = 3.0; ex = max(rx, ry) * r
        p0 = self.px([cx - ex, cy + ex]); p1 = self.px([cx + ex, cy - ex])
        x0, y0 = np.maximum(np.floor(p0).astype(int), 0); x1 = min(int(np.ceil(p1[0])), self.w); y1 = min(int(np.ceil(p1[1])), self.h)
        if x1 <= x0 or y1 <= y0: return
        X = self.x0 + (np.arange(x0, x1) + 0.5) / self.sx - cx; Yy = self.y1 - (np.arange(y0, y1) + 0.5) / self.sy - cy
        X, Yy = np.meshgrid(X, Yy); c, s = np.cos(rot), np.sin(rot)
        u = (X * c + Yy * s) / rx; v = (-X * s + Yy * c) / ry
        m = np.exp(-0.5 * (np.sqrt(u * u + v * v)) ** power * 2.0)
        self.comp(m.astype(np.float32), color, opacity, mode, (slice(y0, y1), slice(x0, x1)))

    def save(self, path, size=None):
        im = np.clip(self.rgb, 0, 1)
        if self.a is not None: im = np.dstack([im, np.clip(self.a, 0, 1)])
        save(path, im, size)


def curve(pts, n):
    from scipy.interpolate import CubicSpline
    P = np.asarray(pts, float)
    if len(P) == 2:
        t = np.linspace(0, 1, n)[:, None]; return P[0] * (1 - t) + P[1] * t
    d = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), 1e-9) ** 0.5)]
    return CubicSpline(d, P, bc_type="natural")(np.linspace(0, d[-1], n))


def save(path, im, size=None):
    im = np.clip(im, 0, 1)
    if size is not None and (im.shape[1], im.shape[0]) != tuple(size): im = cv2.resize(im, size, interpolation=cv2.INTER_AREA)
    u = (im * 255 + 0.5).astype(np.uint8)
    u = cv2.cvtColor(u, cv2.COLOR_RGBA2BGRA if u.ndim == 3 and u.shape[2] == 4 else cv2.COLOR_RGB2BGR) if u.ndim == 3 else u
    cv2.imwrite(path, u, [cv2.IMWRITE_PNG_COMPRESSION, 6])


def load(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    if im.ndim == 3: im = im[..., [2, 1, 0] + ([3] if im.shape[2] == 4 else [])]
    return im


def fbm(h, w, cells, seed=0, octaves=4, aspect=1.0):
    """Smooth value noise in 0..1."""
    r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); a = 1; tot = 0
    for o in range(octaves):
        g = r.random((max(2, int(cells * 2 ** o)), max(2, int(cells * aspect * 2 ** o)))).astype(np.float32)
        out += a * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); tot += a; a *= 0.5
    return np.clip(out / tot, 0, 1)
