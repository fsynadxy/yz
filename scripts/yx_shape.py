# -*- coding: utf-8 -*-
"""银星 - final proportions of the head, applied to everything that sits on it (skin, eyes, lashes, hair, ornaments).

The face keeps the contour of the drawings: F01 in front view, F03 in profile, F02 in between (see FILL in yx_head_surface).  Nothing is stretched
sideways; what made the face look small was the volume of hair beside it, which is pulled in here to the width of A01.
Head-local millimetres (x her left, y depth, z up from the chin)."""
import numpy as np
from scipy.interpolate import PchipInterpolator

_z = [-60, -20, 0, 12, 25, 38, 50, 65, 80, 100, 125, 150, 200, 270]
_k = PchipInterpolator(_z, [1, 1, 1, 1, 1, 1, 1.004, 1.012, 1.016, 1.018, 1.018, 1.018, 1.015, 1.01])              # width of face and skull
_h = PchipInterpolator(_z, [30, 30, 34, 44, 50, 54, 58, 62, 64, 67, 71, 71, 52, 50])                                          # half width of the skull: outside of it is hair
_Z = PchipInterpolator([-60, -20, 104, 160, 200, 270], [-60, -20, 104, 160, 199, 266])


def _s(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def _sp(x, k): return k * np.logaddexp(0, x / k)


def warp(p, hair=False):
    """hair=False: skin, eyes, ears.  hair=True: the same map on the skull, but the volume beside it is pulled in (A01: hair half width 112 mm at the
    eyes) and everything fades out slowly down to the shoulders, so that long strands get no bend at the chin."""
    p = np.asarray(p, float); x, y, z = p[..., 0], p[..., 1], p[..., 2]; ax = np.abs(x); zc = np.clip(z, -60, 270)
    if hair: f = _s(-115, 20, z); k = _k(np.maximum(zc, 22)); h = np.maximum(_h(zc), 62) + 2; X = k * ax - (k - .84) * _sp(ax - h, 5.0)
    else: f = np.maximum(_s(4, 20, z), _s(-26, 2, z) * np.clip((-y - 36) / 12, 0, 1)); k = _k(zc); h = _h(zc) + 4; X = k * ax - (k - .6) * _sp(ax - h, 1.6) * _s(-4, 6, y) * _s(26, 36, z)          # ears stay close (F01)
    X = np.maximum(ax + f * (X - ax), 0); c = y - 10; Y = 10 + np.where(c < 0, c, c * (1 - .05 * f * _s(0, 40, c)))
    if not hair:                                                                 # a touch rounder than the drawing: blunt tip, soft hand-over from chin to jaw
        q = _s(-16, -3, z) * _s(27, 7, z) * _s(-34, -48, y); X = X + q * 1.5 * np.exp(-((ax - 19) / 9.0) ** 2) * _s(0, 6, ax); Y = Y + q * (2.2 * np.exp(-(ax / 6.0) ** 2) - 2.6 * np.exp(-((ax - 15) / 8.0) ** 2)); z = z + 1.3 * np.exp(-(ax / 7.5) ** 2) * _s(9, 1, z) * _s(-34, -48, y) * _s(-16, -4, z); zc = np.clip(z, -60, 270)
    Z = np.where((z > -60) & (z < 270), _Z(zc), z + np.where(z >= 270, -4.0, 0)); return np.stack([np.sign(x) * X, Y, Z], -1)
