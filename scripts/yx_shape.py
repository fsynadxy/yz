# -*- coding: utf-8 -*-
"""银星 - proportions of the head, applied to everything that sits on it (skin, eyes, lashes, hair, ornaments).

The parts are traced on the flat drawings F01 / F03 / H01.  Taken literally those give a deep, narrow face in the round,
so the finished head is remodelled as one block: larger and wider face, fuller cheeks and jaw, taller eyes, less hair
volume beside the face.  Head-local millimetres (x her left, y depth, z up from the chin)."""
import numpy as np
from scipy.interpolate import PchipInterpolator

_z = [-60, -20, 0, 12, 25, 38, 50, 65, 80, 100, 125, 150, 200, 270]
_k = PchipInterpolator(_z, [1, 1, 1.09, 1.150, 1.172, 1.168, 1.152, 1.13, 1.115, 1.10, 1.085, 1.07, 1.04, 1.02])              # width of face and skull
_h = PchipInterpolator(_z, [30, 30, 34, 44, 50, 54, 58, 62, 64, 67, 71, 71, 52, 50])                                          # half width of the skull: outside of it is hair
_Z = PchipInterpolator([-60, -20, 0, 29, 50, 62, 70, 85, 95, 104, 130, 160, 200, 270], [-60, -20, 0, 29.0, 49.0, 60.0, 67.6, 85.6, 96.4, 105.4, 131, 160, 199, 266])


def _s(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def _sp(x, k): return k * np.logaddexp(0, x / k)


def warp(p, hair=False):
    """hair=False: skin, eyes, ears.  hair=True: the same map on the skull, but the volume beside it is pulled in (A01: hair half width 97 mm at the
    eyes) and everything fades out slowly down to the shoulders, so that long strands get no bend at the chin."""
    p = np.asarray(p, float); x, y, z = p[..., 0], p[..., 1], p[..., 2]; ax = np.abs(x); zc = np.clip(z, -60, 270)
    if hair: f = _s(-115, 20, z); k = _k(np.maximum(zc, 22)); h = np.maximum(_h(zc), 62) + 2; X = k * ax - (k - .45) * _sp(ax - h, 5.0)
    else: f = np.maximum(_s(4, 20, z), _s(-26, 2, z) * np.clip((-y - 36) / 12, 0, 1)); k = _k(zc); h = _h(zc) + 4; X = k * ax - (k - .6) * _sp(ax - h, 1.6) * _s(-4, 6, y) * _s(26, 36, z)          # ears stay close (F01)
    X = np.maximum(ax + f * (X - ax), 0); c = y - 10; Y = 10 + np.where(c < 0, c * (1 + .045 * f), c * (1 - .05 * f * _s(0, 40, c)))
    fr = np.clip((-y - 12) / 26, 0, 1); Y = Y - f * fr * 3.6 * np.exp(-((ax - 37) / 17.0) ** 2 - ((z - 40) / 20.0) ** 2)                      # cheeks
    Z = np.where((z > -60) & (z < 270), _Z(zc), z + np.where(z >= 270, -4.0, 0)); return np.stack([np.sign(x) * X, Y, Z], -1)
