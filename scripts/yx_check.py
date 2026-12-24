# -*- coding: utf-8 -*-
"""银星 - does hair (or an ornament) stick in skin or clothes?  Runs inside Blender on the evaluated, posed meshes, about 1 - 2 s per pose.

    bmcp exec scripts/yx_check.py                                   rest pose, all hair and hair ornaments
    bmcp exec scripts/yx_check.py 待机:120 挥手:30-70/10 行礼:64    clip:frame, clip:first-last/step
    options   orn=1              hair against the hair ornaments as well (clips and flower stems sit in the hair on purpose)
              hair=L03,L04   only these layers (part of the object name)      solid=Collar,Body   only these surfaces (solid=Head also tests the fringe, whose roots lie in the scalp)      min=0.5   smallest depth in mm
              gap=5          also count vertices that are outside but closer than 5 mm (`near`, `min` = smallest distance)
              acc=0          without the hair ornaments                       where=1             print where (mean position, CLUMP)      json=FILE

Per pair: `in` vertices behind the surface, `max` deepest one in mm, `cut` faces that cross the surface."""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yx_common import *
from mathutils.bvhtree import BVHTree
SOLID = ("YX_Body", "YX_Hand", "YX_Under", "YX_Head", "YX_Bodice", "YX_Skirt", "YX_Belt", "YX_Bow", "YX_Collar", "YX_Sleeve", "YX_Train", "YX_Streamer", "YX_Choker", "YX_Boot", "YX_Stars", "YX_Piping")
THICK = {"YX_Body": .030, "YX_Head": .012, "YX_Stars": .0015, "YX_Piping": .0015, "YX_Bow": .006, "YX_Hand": .0015, "YX_Acc": .0015, "YX_Choker": .003}                                      # how far behind the surface a vertex still counts as inside


def mesh(o, dg):
    me = o.evaluated_get(dg).data; V = get_co(me); n = len(me.loops); q = np.empty(n, np.int32); me.loops.foreach_get("vertex_index", q); s = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", s); return V, [tuple(f) for f in np.split(q, s[1:])]


def inside(V, tree, th, eps):
    """depth (m) behind the nearest surface, 0 outside."""
    d = np.zeros(len(V))
    for i, p in enumerate(V):
        q, n, _, l = tree.find_nearest(p, th)
        if q is not None and l > eps:
            e = (Vector(p) - q).dot(n)
            if e < -.5 * l: d[i] = l
    return d


def check(hair=None, solid=None, eps=.0005, acc=True, where=False, gap=0.0, orn=False):
    dg = bpy.context.evaluated_depsgraph_get(); obs = [o for o in bpy.data.objects if o.type == "MESH" and o.users_collection]; pick = lambda o, k: not k or any(q in o.name for q in k)
    A = [o for o in obs if (o.name.startswith("YX_Hair_") and "L08" not in o.name or acc and o.name.startswith("YX_Acc")) and pick(o, hair)]; B = [o for o in obs if o.name.startswith(SOLID + (("YX_Acc",) if orn else ())) and pick(o, solid)]; T = []; out = {}
    for o in B: V, F = mesh(o, dg); T.append((o.name, BVHTree.FromPolygons(V.tolist(), F), V.min(0), V.max(0)))
    for a in A:
        V, F = mesh(a, dg); t = BVHTree.FromPolygons(V.tolist(), F); K = np.zeros(len(V), np.int32)
        if "CLUMP" in a.data.attributes: a.data.attributes["CLUMP"].data.foreach_get("value", K)
        for n, s, lo, hi in T:
            if n == "YX_Head" and not solid and ("L01" in a.name or "L02" in a.name) or n.startswith("YX_Acc") and a.name.startswith("YX_Acc"): continue
            i = np.flatnonzero(((V > lo - .001 - gap) & (V < hi + .001 + gap)).all(1))
            if not len(i): continue
            d = inside(V[i], s, next((v for k, v in THICK.items() if n.startswith(k)), .012), eps); c = len({x for x, _ in t.overlap(s)}); m = d > 0
            if gap: q = np.array([s.find_nearest(p, gap)[3] or 9 for p in V[i]]); near = (q < gap) & ~m
            if m.any() or c or gap and near.any(): r = {"in": int(m.sum()), "max": round(float(d.max()) * 1e3, 1), "cut": c}; out[f"{a.name[3:]} > {n[3:]}"] = r
            if gap and near.any(): r["near"] = int(near.sum()); r["min"] = round(float(q[near].min()) * 1e3, 1)
            if m.any() and where: r["at"] = np.round(V[i][m].mean(0), 3).tolist(); r["clump"] = {int(k): int(v) for k, v in zip(*np.unique(K[i][m], return_counts=True))}
    return out


def frames(a):
    clip, _, f = a.partition(":"); f, _, st = (f or "1").partition("/"); x, _, y = f.partition("-"); return [(clip, k) for k in range(int(x), int(y or x) + 1, int(st or 1))]


def main(args):
    opt = dict(a.split("=", 1) for a in args if "=" in a); P = [q for a in args if "=" not in a for q in frames(a)] or [(None, 1)]; rig = bpy.data.objects.get("YX_Rig"); sc = bpy.context.scene; keep = sc.frame_current; act = rig.animation_data.action if rig and rig.animation_data else None; off = []; res = {}
    for o in bpy.data.objects:                                                  # outline, thickness and smoothing are not needed
        for m in o.modifiers:
            if m.type != "ARMATURE" and m.show_viewport: m.show_viewport = False; off.append(m)
    try:
        for clip, f in P:
            t0 = time.time()
            if rig:
                ad = rig.animation_data_create(); ad.action = bpy.data.actions[clip] if clip and clip != "rest" else None
                if ad.action: ad.action_slot = ad.action.slots[0]; sc.frame_set(f)
                else:
                    for b in rig.pose.bones: b.rotation_quaternion = (1, 0, 0, 0)
            bpy.context.view_layer.update(); r = check(*(opt[k].split(",") if k in opt else None for k in ("hair", "solid")), float(opt.get("min", .5)) * 1e-3, opt.get("acc", "1") != "0", "where" in opt, float(opt.get("gap", 0)) * 1e-3, "orn" in opt); n = clip and f"{clip}:{f}" or "rest"; res[n] = r
            print(f"{n}  in {sum(q['in'] for q in r.values())}  max {max([q['max'] for q in r.values()] or [0])} mm  cut {sum(q['cut'] for q in r.values())}  ({time.time() - t0:.1f}s)"); [print("   ", k, q) for k, q in sorted(r.items(), key=lambda q: -q[1]["in"] - q[1]["cut"])]
    finally:
        for m in off: m.show_viewport = True
        if rig:
            rig.animation_data.action = act; sc.frame_set(keep)
            if act is None:
                for b in rig.pose.bones: b.rotation_quaternion = (1, 0, 0, 0)
    if "json" in opt: json.dump(res, open(opt["json"], "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__": main(sys.argv[1:])
