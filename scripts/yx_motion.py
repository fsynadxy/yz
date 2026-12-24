# -*- coding: utf-8 -*-
"""银星 - five test clips for the rig: 待机 idle, 挥手 wave, 行礼 bow, 说话 talk, 转身 turn around.  Rotations are written in model axes (degrees):
x nods forward, y tilts (her left up), z turns to her left; "@hips" is a shift of the whole figure in metres.  Hair and cloth are simulated
(yx_physics) and baked into the clips; an engine with physics of its own simply overrides these tracks."""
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


STEPS = ((0, 0, 0), (90, 0, 45), (90, 180, 135), (270, 180, 225), (270, 360, 315), (360, 360, 360))      # yaw of left foot, right foot, hips after every step
T0, DT = .40, .48


def turn_round(t):
    """Once around on the spot to her left: five small steps, the planted foot keeps its place on the ground."""
    from scipy.interpolate import PchipInterpolator as Pc
    k = np.clip((t - T0) / DT, 0, 5); S = np.array(STEPS, float); psi = float(Pc(np.arange(6), S[:, 2])(k)); b = bump(t, .15, .7, 2.4, 3.4); i = min(int(k), 4); f = k - i; e = float(smoothstep(.12, .88, f)); up = np.sin(np.pi * np.clip((f - .06) / .88, 0, 1)) if 0 < k < 5 else 0
    Rz = lambda a: np.array(Matrix.Rotation(np.radians(a), 3, "Z")); out = {}
    for s, sx, c in (("left", 1, 0), ("right", -1, 1)):
        a, z = S[i, c], S[i + 1, c]; phi = a + (z - a) * e; lift = up if z != a else 0; J, A = np.array([.070 * sx, 0, 0]), np.array([.031 * sx, -.003, 0]); want = (1 - e) * Rz(a) @ A + e * Rz(z) @ A; got = Rz(psi) @ J + Rz(phi) @ (A - J); d = Rz(-psi) @ (want - got); w_ = Vector((-d[1], d[0], 0)) / -.807; tilt = np.array(Quaternion(w_.normalized(), w_.length).to_matrix()) if w_.length > 1e-6 else np.eye(3)
        out[s + "UpperLeg"] = tilt @ Rz(phi - psi) @ np.array(Euler([np.radians(-17 * lift), 0, 0]).to_matrix()); out[s + "LowerLeg"] = (34 * lift, 0, 0); out[s + "Foot"] = (6 * lift, 0, 0)
    lead = bump(t, .10, .55, 1.2, 2.3); o = add(breath(t, 5.4), fingers("left", .75, .5), fingers("right", .75, .5), {"spine": (0, 0, 5 * lead), "chest": (-2 * b, 0, 6 * lead), "neck": (0, 0, 8 * lead), "head": (2 * b, -3 * b, 14 * lead), "leftUpperArm": (0, -15 * b, 0), "rightUpperArm": (0, 15 * b, 0), "leftLowerArm": (-12 * b, 0, 0), "rightLowerArm": (-12 * b, 0, 0), "leftHand": (0, 8 * b, 0), "rightHand": (0, -8 * b, 0)})
    o.update(out); o["hips"] = (0, 0, psi); o["@hips"] = (0, 0, -.006 * b - .004 * up); return o


CLIPS = (("待机", idle, 8.0), ("挥手", wave, 3.6), ("行礼", bow, 4.2), ("说话", talk, 6.0), ("转身", turn_round, 5.4))


def rotm(v):
    """Rotation in model axes from degrees, or a matrix that is passed on."""
    return v if isinstance(v, np.ndarray) else np.array(Euler([np.radians(float(x)) for x in v], "XYZ").to_matrix())


class Body:
    """Rigid motion x -> R x + o of the body bones for a pose of a clip."""
    def __init__(self, rig): self.b = [(b.name, b.parent.name if b.parent else None, np.array(b.head_local)) for b in rig.data.bones if not b["yx_spring"]]

    def __call__(self, v):
        D = {}
        for k, p, h in self.b: P = D[p] if p else (np.eye(3), np.asarray(v.get("@hips", (0, 0, 0)), float)); q = P[0] @ rotm(v.get(k, (0, 0, 0))); D[k] = (q, P[0] @ h + P[1] - q @ h)
        return D


def physics(rig, M, f, n):
    """Second lap of the clip with the simulation at 120 Hz, keyed every third frame; the last half second runs into the first frame."""
    import json, yx_physics; S = yx_physics.Physics(json.load(open(HERE + "/data/physics.json"))); B = Body(rig); T = n / FPS; last, first = {}, {}; R = {k: np.array(m) for k, m in M.items()}; S.reset(B(f(0.0)))
    for i in range(1 - n, n + 1):
        for s in (.5, 1): t = (i - 1 + s) / FPS; S.advance(B(f(T if i == n and s == 1 else t % T)), 2, (t - .5 / FPS) % T, T=T)
        if i >= 0 and i % 3 == 0:
            for k, L in S.local().items():
                if k not in rig.pose.bones: continue                             # table of the other detail level
                q = Matrix((R[k].T @ L @ R[k]).tolist()).to_quaternion(); b = rig.pose.bones[k]; q0 = first.setdefault(k, q.copy()); q = q.slerp(q0, float(smoothstep(n - 15, n, i))) if i > n - 15 and i else q
                if k in last and last[k].dot(q) < 0: q.negate()
                last[k] = q.copy(); b.rotation_quaternion = q; b.keyframe_insert("rotation_quaternion", frame=i + 1, group=k)


def run(only=None, bake=True):
    """only: names of clips to renew, the others stay.  bake=False leaves hair and cloth out (quick look, the web page simulates by itself)."""
    rig = bpy.data.objects["YX_Rig"]
    for a in list(bpy.data.actions):
        if not only or a.name in only: bpy.data.actions.remove(a)
    ad = rig.animation_data_create(); M = {b.name: b.matrix_local.to_3x3() for b in rig.data.bones}
    ks = sorted({k for _, f, T in CLIPS for i in range(int(T * 2) + 1) for k in f(i / 2) if k[0] != "@"})          # every clip keys the same bones: nothing of the previous clip is left over
    for name, f, T in CLIPS:
        if only and name not in only: continue
        A = bpy.data.actions.new(name); A.use_fake_user = True; ad.action = A; n = int(round(T * FPS)); step = 2; last = {}
        for i in range(0, n + 1, step):
            v = f(i / FPS)
            for k in ks:
                b = rig.pose.bones[k]; q = (M[k].inverted() @ Matrix(rotm(v.get(k, (0, 0, 0))).tolist()) @ M[k]).to_quaternion()
                if k in last and last[k].dot(q) < 0: q.negate()
                last[k] = q.copy(); b.rotation_quaternion = q; b.keyframe_insert("rotation_quaternion", frame=i + 1, group=k)
            b = rig.pose.bones["hips"]; b.location = M["hips"].inverted() @ Vector(v.get("@hips", (0, 0, 0))); b.keyframe_insert("location", frame=i + 1, group="hips")
        if bake: physics(rig, M, f, n)
        for fc in [fc for l in A.layers for st in l.strips for bag in st.channelbags for fc in bag.fcurves]: fc.keyframe_points.foreach_set("interpolation", np.ones(len(fc.keyframe_points), np.int32)); fc.update()          # straight lines between dense keys: engines then blend rotations on the sphere, also across half a turn
        A.use_cyclic = True; A.use_frame_range = True; A.frame_start, A.frame_end = 1, n + 1
    ad.action = None
    for b in rig.pose.bones: b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)
    bpy.context.scene.render.fps = FPS; print("clips", [(a.name, a.frame_range[:]) for a in bpy.data.actions])


if __name__ == "__main__": A_ = [a for a in sys.argv[1:] if a != "nobake"]; run(A_[0].split(",") if A_ else None, "nobake" not in sys.argv)
