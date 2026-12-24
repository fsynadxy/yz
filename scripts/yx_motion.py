# -*- coding: utf-8 -*-
"""银星 - four test clips for the rig: 待机 idle, 挥手 wave, 行礼 bow, 说话 talk.  Rotations are written in model axes (degrees):
x nods forward, y tilts (her left up), z turns to her left.  Hair and cloth chains are simulated (yx_spring) and baked into the clips; an engine with
spring bones of its own simply overrides these tracks."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yx_common import *
from mathutils import Euler, Matrix, Quaternion
FPS = 30
w = lambda t, T, p=0.0: np.sin(2 * np.pi * (t / T + p))
bump = lambda t, a, b, c, d: float(smoothstep(a, b, t) * (1 - smoothstep(c, d, t)))


def breath(t, T=4.0):
    b = w(t, T); return {"spine": (.5 * b, 0, 0), "chest": (-.9 * b, 0, 0), "upperChest": (-.8 * b, 0, 0), "neck": (.7 * b, 0, 0), "leftShoulder": (0, -.9 * b, 0), "rightShoulder": (0, .9 * b, 0), "leftUpperArm": (0, .7 * b, 0), "rightUpperArm": (0, -.7 * b, 0)}


def add(*d):
    o = {}
    for q in d:
        for k, v in q.items(): o[k] = tuple(np.add(o.get(k, (0, 0, 0)), v))
    return o


FING = {}


def fingers(S, close, straight, open=0.0):
    """Away from the relaxed pose of the modelled hand: fingers parallel (close), stretched at their two outer joints (straight), raised in line with the palm (open), 0 - 1 each."""
    if not FING:
        B = bpy.data.objects["YX_Rig"].data.bones; d = lambda n: (B[n].tail_local - B[n].head_local).normalized()
        for s in ("left", "right"):
            across = (B[s + "LittleProximal"].head_local - B[s + "IndexProximal"].head_local).normalized(); m = d(s + "MiddleProximal"); palm = m.cross(across).normalized()
            for F in ("Index", "Middle", "Ring", "Little"):
                a, b, c = (d(f"{s}{F}{q}") for q in ("Proximal", "Intermediate", "Distal")); side = lambda v: v.dot(m.cross(palm).normalized()); fl = lambda v: (v - palm * v.dot(palm)).normalized(); FING[s, F, "Proximal"] = (0, fl(a).rotation_difference(fl(m)).to_exponential_map(), a.rotation_difference(d(s + "Hand")).to_exponential_map()); FING[s, F, "Intermediate"] = (1, b.rotation_difference(a).to_exponential_map(), None); FING[s, F, "Distal"] = (1, c.rotation_difference(b).to_exponential_map(), None)
    out = {}
    for (s, F, j), (k, v, o) in FING.items():
        if s == S:
            w_ = v * straight if k else v * close + o * open; a = w_.length; out[f"{s}{F}{j}"] = tuple(np.degrees(Quaternion(w_ / a, a).to_euler("XYZ"))) if a > 1e-5 else (0, 0, 0)
    return out


def idle(t):
    return add(breath(t), fingers("left", 0, .06 + .06 * w(t, 8), .04 * w(t, 8, .1)), fingers("right", 0, .06 + .06 * w(t, 8, .4), .04 * w(t, 8, .5)), {"spine": (0, .9 * w(t, 8), .8 * w(t, 8, .2)), "chest": (0, -.5 * w(t, 8), 0), "head": (1.0 * w(t, 8, .35), 1.6 * w(t, 8, .1), 2.2 * w(t, 8, .6)), "leftLowerArm": (-1.5 - 1.5 * w(t, 8, .15), 0, 0), "rightLowerArm": (-1.5 - 1.5 * w(t, 8, .55), 0, 0), "leftHand": (0, 1.5 * w(t, 4, .2), 0), "rightHand": (0, -1.5 * w(t, 4, .3), 0)})


def wave(t):
    k = bump(t, .1, .9, 2.7, 3.5); s = np.sin((t - .8) * 2 * np.pi * 1.7) * bump(t, .7, 1.0, 2.5, 2.9)
    return add(breath(t, 3.6), fingers("left", 0, .05), fingers("right", 0, .05 + .55 * k, .72 * k), {"rightShoulder": (0, 7 * k, 0), "rightUpperArm": (-16 * k, 50 * k, 0), "rightLowerArm": (-12 * k, 96 * k + 13 * s, 0), "rightHand": (0, 8 * s, -52 * k), "chest": (0, 2.2 * k, 3 * k), "neck": (0, 3 * k, 0), "head": (2 * k, 7 * k, -4 * k)})


def bow(t):
    k = bump(t, .3, 1.4, 2.3, 3.5); a = bump(t, .0, 1.0, 2.8, 3.8)
    return add(breath(t, 4.2), fingers("left", .5 * a, .05 + .25 * a, .15 * a), fingers("right", .5 * a, .05 + .25 * a, .15 * a), {"spine": (9 * k, 0, 0), "chest": (10 * k, 0, 0), "upperChest": (5 * k, 0, 0), "neck": (5 * k, 0, 0), "head": (8 * k, 0, 0), "leftUpperArm": (-20 * a - 13 * k, -4 * a, 0), "rightUpperArm": (-20 * a - 13 * k, 4 * a, 0),
                                "leftLowerArm": (-34 * a, 0, -44 * a), "rightLowerArm": (-30 * a, 0, 44 * a), "leftHand": (8 * a, -6 * a, -10 * a), "rightHand": (8 * a, 6 * a, 10 * a)})


def talk(t):
    l, r = .5 - .5 * np.cos(2 * np.pi * t / 6), .5 - .5 * np.cos(2 * np.pi * (t / 6 + .5))
    return add(breath(t, 3.0), fingers("left", 0, .05 + .25 * l, .30 * l), fingers("right", 0, .05 + .25 * r, .30 * r), {"leftUpperArm": (-9 * l, -5 * l, 0), "leftLowerArm": (-46 * l + 4 * w(t, 1.5) * l, 0, -14 * l), "leftHand": (0, -10 * l + 6 * w(t, 1.5, .2) * l, 0), "rightUpperArm": (-9 * r, 5 * r, 0), "rightLowerArm": (-46 * r + 4 * w(t, 1.5) * r, 0, 14 * r), "rightHand": (0, 10 * r - 6 * w(t, 1.5, .2) * r, 0), "chest": (0, 0, 2.5 * w(t, 6)), "head": (2.4 * w(t, 2) + 1.0 * w(t, 1.2), 3 * w(t, 6, .1), 5 * w(t, 6, .2))})


CLIPS = (("待机", idle, 8.0), ("挥手", wave, 3.6), ("行礼", bow, 4.2), ("说话", talk, 6.0))


def spring(rig, M, f, n):
    """Second lap of the loop with the spring simulation, keyed every third frame."""
    import json, yx_spring; B = rig.data.bones; S = yx_spring.Springs(json.load(open(HERE + "/data/springs.json")), {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in B}); hum = [b for b in B if not b["yx_spring"]]; H = {b.name: np.array(b.head_local) for b in hum}; T = n / FPS; last = {}; R = {k: np.array(m) for k, m in M.items()}
    def pose(t):
        v = f(t); D = {}
        for b in hum:                                                          # parents come first in the list of bones
            r = np.array(Euler([np.radians(float(x)) for x in v.get(b.name, (0, 0, 0))], "XYZ").to_matrix()); p = D.get(b.parent.name) if b.parent else (np.eye(3), np.zeros(3)); h = p[0] @ H[b.name] + p[1]; q = p[0] @ r; D[b.name] = (q, h - q @ H[b.name])
        return D
    for i in range(-n, n + 1):
        for s in range(2): S.step(pose(((i - .5 * (1 - s)) / FPS) % T if i < n or s == 0 else T), (i - .5 * (1 - s)) / FPS % T, T)
        if i >= 0 and i % 3 == 0:
            for k, L in S.local().items():
                q = Matrix((R[k].T @ L @ R[k]).tolist()).to_quaternion(); b = rig.pose.bones[k]
                if k in last and last[k].dot(q) < 0: q.negate()
                last[k] = q.copy(); b.rotation_quaternion = q; b.keyframe_insert("rotation_quaternion", frame=i + 1, group=k)


def run():
    rig = bpy.data.objects["YX_Rig"]
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    ad = rig.animation_data_create(); M = {b.name: b.matrix_local.to_3x3() for b in rig.data.bones}
    ks = sorted({k for _, f, T in CLIPS for i in range(int(T * 2) + 1) for k in f(i / 2)})          # every clip keys the same bones: nothing of the previous clip is left over
    for name, f, T in CLIPS:
        A = bpy.data.actions.new(name); A.use_fake_user = True; ad.action = A; n = int(round(T * FPS)); step = 3; last = {}
        for i in range(0, n + 1, step):
            v = f(i / FPS)
            for k in ks:
                b = rig.pose.bones[k]; q = (M[k].inverted() @ Euler([np.radians(float(x)) for x in v.get(k, (0, 0, 0))], "XYZ").to_matrix() @ M[k]).to_quaternion()
                if k in last and last[k].dot(q) < 0: q.negate()
                last[k] = q.copy(); b.rotation_quaternion = q; b.keyframe_insert("rotation_quaternion", frame=i + 1, group=k)
        spring(rig, M, f, n)
        A.use_cyclic = True; A.use_frame_range = True; A.frame_start, A.frame_end = 1, n + 1
    ad.action = None
    for b in rig.pose.bones: b.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.scene.render.fps = FPS; print("clips", [(a.name, a.frame_range[:]) for a in bpy.data.actions])


if __name__ == "__main__": run()
