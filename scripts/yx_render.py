# -*- coding: utf-8 -*-
"""银星 - review renders, run inside Blender on the master file.
    bmcp exec scripts/yx_render.py OUTDIR name [name ...]        names: a camera (CAM_...), a close-up from CLOSE, inner, clay, wire, layers"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yx_mat
from yx_common import *
from yx_parts import ORDER, part_of, is_bare
for _p in ("yx_open", "yx_bare"): bpy.context.scene.driver_remove(f'["{_p}"]')          # set by hand in wear()

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); SPP = int(os.environ.get("YX_SPP", "24"))
#         yaw, pitch, centre x, y, z, width, height, picture height
CLOSE = {"eyes": (0, 0, 0, 0, 1.541, .148, .052, 900), "bust": (0, 0, 0, 0, 1.25, .56, .42, 1500), "back_hair": (180, 0, 0, 0, .88, .72, .90, 1800), "sleeve": (12, 0, .235, 0, .98, .36, .72, 1800), "train": (28, 0, .27, .10, .40, .60, .80, 1600), "boots": (24, 4, 0, -.03, .185, .36, .42, 1500), "star": (44, 0, .088, -.03, 1.565, .16, .20, 1500),
         "flower": (-44, 0, -.092, -.03, 1.57, .16, .20, 1500), "belt": (6, 0, .01, 0, 1.12, .30, .24, 1200), "hand": (30, 0, .23, 0, .86, .16, .20, 1300), "face34": (30, 0, .0, -.05, 1.525, .20, .20, 1500), "crown": (0, 38, 0, 0, 1.62, .32, .26, 1300)}


def snap(name, yaw, cx, cy, cz, w, h, res, pitch=0, persp=None, path=None, transparent=False, roll=0):
    a = np.radians(yaw); v = np.array([-.38, -.80, .62]); yx_mat.scene_light((v[0] * np.cos(a) - v[1] * np.sin(a), v[0] * np.sin(a) + v[1] * np.cos(a), v[2]))        # the key light turns with the viewer
    c = view_cam("YX_Shot", yaw, cx, cz, w, h, cy=cy, pitch=pitch, persp=persp, roll=roll); render(c, int(round(res * w / h)), res, f"{OUT}/{path or name}.png", "CYCLES", SPP, transparent=transparent); print(name, end=" ")


def show(pre, hide=()):
    for o in bpy.data.objects:
        if o.type == "MESH": o.hide_render = not (o.name.startswith(pre) and not (hide and o.name.startswith(hide)))


def modifiers(name, on):
    for o in bpy.data.objects:
        m = o.modifiers.get(name) if o.type == "MESH" else None
        if m: m.show_render = on; m.show_viewport = on


def wear(keys, hide=()):
    """Only these parts are worn; the shade of everything that is missing is taken away (scene["yx_open"])."""
    k = keys.split()
    for o in bpy.data.objects:
        if o.type == "MESH": o.hide_render = part_of(o.name) not in k or bool(hide and o.name.startswith(hide))
    bpy.context.scene["yx_open"] = 0.0 if len(k) == len(ORDER) else 1.0; bpy.context.scene["yx_bare"] = 1.0 if is_bare(k) else 0.0


F02 = (35.87, (.00204, .00148, 1.5149), .31726, -12.2)                          # camera of the 3/4 view F02, solved from eyes, nose, mouth and chin: yaw, centre, width, roll
#        yaw outside, yaw inside / back, centre x, y, z, width, height
PIECE = {"Base": (24, 200, 0, 0, 1.11, .44, .44), "Bodice": (24, 200, 0, 0, 1.24, .32, .32), "Skirt": (24, 200, 0, 0, .90, .66, .66), "Belt": (24, 200, 0, 0, 1.09, .36, .36), "Collar": (24, 200, 0, 0, 1.30, .44, .30), "Sleeve": (24, 200, 0, 0, .99, .84, .84),
         "Train": (24, 200, 0, .08, .60, 1.24, 1.24), "Boots": (24, 200, 0, 0, .185, .42, .42), "Choker": (24, 200, 0, -.03, 1.41, .14, .14), "Hair": (24, 200, 0, .06, 1.08, 1.32, 1.32), "HairAcc": (24, 200, .02, 0, 1.52, .50, .50)}


def wire(o, r):
    """Edges of a mesh as thin rods (quads stay quads)."""
    me = o.data; V = get_co(me); E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); n = np.empty(len(V) * 3); me.vertices.foreach_get("normal", n); V = V + n.reshape(-1, 3) * r * .4
    a, b = V[E[:, 0]], V[E[:, 1]]; d = unit(b - a); h = np.where(np.abs(d[:, 2:3]) < .9, [[0, 0, 1.0]], [[1.0, 0, 0]]); s = unit(np.cross(d, h)); t = np.cross(d, s); Q = np.stack([p + (s * np.cos(k) + t * np.sin(k)) * r for p in (a, b) for k in (0, 2.094, 4.189)], 1).reshape(-1, 3); i = np.arange(len(E))[:, None] * 6
    F = np.vstack([i + np.array([[k, (k + 1) % 3, 3 + (k + 1) % 3, 3 + k]]) for k in range(3)]); return mesh_obj("YX_TmpWire_" + o.name[3:], Q, F, collection="YX_Tmp", mat=yx_mat.flat("YX_M_TmpWire", "#6D5C86"))


def main(names):
    ALL = ("YX_",)
    for n in names:
        show(ALL); modifiers("YX_Outline", True); bpy.context.scene["yx_open"] = bpy.context.scene["yx_bare"] = 0.0; bpy.context.view_layer.material_override = None
        if n.startswith("CAM_"): import yx_finish_cams as K; yaw, cx, cy, cz, w, h, res, d = K.CAMS[n]; snap(n, yaw, cx, cy, cz, w, h, res, persp=d)
        elif n in CLOSE: yaw, p, cx, cy, cz, w, h, res = CLOSE[n]; snap(n, yaw, cx, cy, cz, w, h, res, pitch=p)
        elif n == "inner":                                                      # U01-U03: only the inner garment
            wear("Body Base Bodice Skirt Belt Collar Boots Choker", ("YX_Petticoat",))
            for k, yaw in (("inner_front", 0), ("inner_right", -90), ("inner_back", 180)): snap(k, yaw, 0, 0, .74, .62, 1.50, 2000)
        elif n == "steps":                                                      # from the base body to the finished figure, one garment after the other
            for i in range(len(ORDER)): wear(" ".join(ORDER[:i + 1])); snap(f"step_{i:02d}", 24, .02, .04, .87, .95, 1.8, 1500)
        elif n == "stepsback":
            for i in (0, 1, 3, 5, 7, 9): wear(" ".join(ORDER[:i + 1])); snap(f"stepback_{i:02d}", 200, 0, .06, .87, .95, 1.8, 1500)
        elif n == "pieces":                                                     # every garment on its own, outside and inside
            for k, box in PIECE.items():
                wear(k); snap(f"piece_{k}", box[0], *box[2:], 1100); snap(f"pieceb_{k}", box[1], *box[2:], 1100)
        elif n == "barehead":                                                   # the head without hair, same framing as the F sheets
            wear("Body"); bpy.context.scene["yx_bare"] = 0.0
            for y in (0, 32, 90, 150): snap(f"bare_{y}", y, 0, 0, 1.5264, .3139, .3139, 1300)
            snap("bare_f02", F02[0], *F02[1], F02[2], F02[2], 1300, roll=F02[3])
        elif n == "mannequin":                                                  # the base body without any garment or ornament
            wear("Body")
            for y in (0, 32, 90, 180): snap(f"mannequin_{y}", y, 0, 0, .87, .62, 1.8, 2000)
            for y in (0, 32, 90): snap(f"mannequin_head_{y}", y, 0, 0, 1.52, .34, .34, 1100)
        elif n == "clay":                                                       # proportions: the plain base body
            show(("YX_Body", "YX_Head", "YX_EyeWhite")); modifiers("YX_Outline", False); m, t = yx_mat.new_mat("YX_M_TmpClay"); d = t.n("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = yx_mat.srgb("#D9D2DC"); t.l(d.outputs[0], t.n("ShaderNodeOutputMaterial").inputs[0])
            vl = bpy.context.view_layer; vl.material_override = m; w = bpy.context.scene.world.node_tree.nodes; bg = next(q for q in w if q.type == "BACKGROUND"); lp = bpy.context.scene.world.node_tree; L = bpy.data.lights.new("YX_TmpSun", "SUN"); L.energy = 2.0; L.angle = .5; su = bpy.data.objects.new("YX_TmpSun", L); coll("YX_Tmp").objects.link(su); tr = bpy.context.scene.render
            bg.inputs[1].default_value = .62; global SPP; spp = SPP; SPP = 96
            for k, yaw in (("clay_front", 0), ("clay_side", 90), ("clay_back", 180)):
                a = np.radians(yaw); v = np.array([-.55, -.75, .75]); su.rotation_euler = Vector((v[0] * np.cos(a) - v[1] * np.sin(a), v[0] * np.sin(a) + v[1] * np.cos(a), v[2])).to_track_quat("Z", "Y").to_euler(); snap(k, yaw, 0, 0, .87, .62, 1.8, 2000, transparent=True)
            bg.inputs[1].default_value = 1; SPP = spp; vl.material_override = None; bpy.data.objects.remove(su, do_unlink=True)
        elif n == "wire":
            show(("YX_Head", "YX_Body", "YX_Eye", "YX_Iris")); modifiers("YX_Outline", False); bpy.context.scene["yx_open"] = 1.0; T = [wire(bpy.data.objects["YX_Head"], .00012), wire(bpy.data.objects["YX_Body"], .00014)]
            snap("wire_face", 0, 0, 0, 1.553, .23, .25, 1500); snap("wire_face34", 48, 0, 0, 1.553, .25, .25, 1500); snap("wire_hand", 30, .23, 0, .86, .16, .20, 1200); bpy.data.objects.remove(T.pop(), do_unlink=True)
            show(("YX_Bodice", "YX_Collar", "YX_Skirt", "YX_Belt", "YX_SleeveTier", "YX_TmpNone")); T += [wire(bpy.data.objects[k], .00016) for k in ("YX_Bodice", "YX_Collar", "YX_Skirt", "YX_Belt1", "YX_Belt2", "YX_SleeveTierA_L", "YX_SleeveTierA_R", "YX_SleeveTierB_L", "YX_SleeveTierB_R")]; bpy.data.objects["YX_CollarBand"].hide_render = True; snap("wire_dress", 14, 0, 0, 1.12, .52, .56, 1500)
            for o in T: bpy.data.objects.remove(o, do_unlink=True)
        elif n == "layers":                                                     # hair layers in key colours
            K = {"L01": "#E79AA8", "L02": "#EFB27E", "L03": "#E8D27A", "L04_BackM": "#8FB8E0", "L04_BackI": "#5F7FA8", "L05": "#8CCDB4", "L06": "#C58AD0", "L08": "#9A93A8"}; show(("YX_Hair", "YX_Head", "YX_Eye", "YX_Iris", "YX_Lash", "YX_Brow")); keep = {}
            for o in bpy.data.objects:
                if o.name.startswith("YX_Hair_") and o.type == "MESH": c = next(v for k, v in K.items() if o.name[8:].startswith(k)); keep[o] = o.data.materials[0]; o.data.materials[0] = yx_mat.toon("YX_M_Tmp_" + o.name[8:], tex="T_YX_Hair.png", tint=c, shade="#D3C9D8", deep="#AEA2B8", ao_strength=.6, wash=.4)
            for k, yaw in (("layers_front", 0), ("layers_side", 90), ("layers_back", 180)): snap(k, yaw, 0, (0, .10, 0)[(0, 90, 180).index(yaw)], .95, .95, 1.62, 1600)
            for o, m in keep.items(): o.data.materials[0] = m


main(sys.argv[2:]); print("done")
