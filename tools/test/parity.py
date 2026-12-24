# -*- coding: utf-8 -*-
"""Python side of the comparison with tools/viewer/physics.js: body poses of every clip at 60 Hz and the positions that yx_physics gives.
    tools/session.sh Yinxing_v1_master.blend - "bmcp exec tools/test/parity.py"  &&  YX_WORK=... node tools/test/parity.mjs"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts"))
from yx_common import *
import yx_motion as M, yx_physics as P
from mathutils import Matrix
D = json.load(open(HERE + "/data/physics.json")); B = M.Body(bpy.data.objects["YX_Rig"]); flat = lambda d: {k: [*Matrix(R.tolist()).to_quaternion()[:], *o] for k, (R, o) in d.items()}
for name, f, T in M.CLIPS:
    S = P.Physics(D); d = B(f(0)); S.reset(d); rec = {"frames": [], "x": [], "init": flat(d)}
    for i in range(1, int(min(T, 4.8) * 60) + 1):
        d = B(f(i / 60)); rec["frames"].append(flat(d)); S.advance(d, 2, (i - 1) / 60)
        if i % 30 == 0: rec["x"].append([i, S.x.ravel().tolist(), S.drawn().ravel().tolist()])
    json.dump(rec, open(WORK + f"/cmp_{name}.json", "w")); print(name, len(rec["frames"]))
