# -*- coding: utf-8 -*-
"""UV layout of the head skin (shared by the mesh builder and the texture painter; no bpy)."""
import numpy as np
import yx_head_surface as H

_PHI = np.linspace(0, 180, 361)
_P = H.base_surface(_PHI, np.full_like(_PHI, 0.5 * (H.ROW["eye"] + H.ROW["cheek"])))
_ARC = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_P, axis=0), axis=1))]
_A100 = np.interp(100, _PHI, _ARC)
_FT = H.ROW["f1"] + (H.ROW["brow"] - H.ROW["f1"]) * 0.6
_TS = np.array([0, H.ROW["f2"], _FT, H.ROW["jaw"], H.ROW["neck0"], H.ROW["neck2"], 1.0])
_VS = np.array([0.865, 0.80, 0.745, 0.155, 0.085, 0.02, 0.005])


def head_uv(ph, t):
    a = np.interp(np.abs(ph), _PHI, _ARC)
    g = np.where(a < _A100, a / _A100 * 0.42, 0.42 + (a - _A100) / (_ARC[-1] - _A100) * 0.075)
    return np.stack([0.5 + np.sign(ph) * g, np.interp(t, _TS, _VS)], 1)


def uv_to_param(u, v):
    g = np.abs(u - 0.5)
    a = np.where(g < 0.42, g / 0.42 * _A100, _A100 + (g - 0.42) / 0.075 * (_ARC[-1] - _A100))
    return np.interp(a, _ARC, _PHI) * np.sign(u - 0.5), np.interp(v, _VS[::-1], _TS[::-1])
