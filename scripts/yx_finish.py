# -*- coding: utf-8 -*-
"""银星 - last step of the build, run inside Blender on the finished scene:
outliner structure, hair guide curves for the rigging stage, cameras that match the sheets of the art book,
viewport and scene settings, a note in the text editor, packed textures, save as Yinxing_v1_master.blend."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yx_mat
from yx_common import *

FILE = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".blend") else ROOT + "/Yinxing_v1_master.blend"
INNER = ("YX_Bodice", "YX_Belt", "YX_Skirt", "YX_Collar", "YX_Shorts", "YX_Bow", "YX_Petticoat")
OUTER = ("YX_Sleeve", "YX_Train", "YX_Streamer")
from yx_finish_cams import CAMS

def structure():
    """银星 > head, face, body, hair, dress (inner / outer), boots, trim, accessories, guides, cameras"""
    s = bpy.context.scene; root = coll("银星_Yinxing"); order = ["YX_Head", "YX_Face", "YX_Body", "YX_Hair", "YX_Dress", "YX_Boots", "YX_Trim", "YX_Accessories", "YX_HairGuides", "YX_Cameras"]
    for n in order:
        c = coll(n)
        for p in [s.collection] + list(bpy.data.collections):
            if c.name in p.children and p != root: p.children.unlink(c)
        if c.name not in root.children: root.children.link(c)
    for n, pre in (("YX_Dress_Inner", INNER), ("YX_Dress_Outer", OUTER)):
        c = bpy.data.collections.get(n) or coll(n, "YX_Dress")
        for o in [q for q in bpy.data.objects if q.name.startswith(pre) and "Band" not in q.name]:
            for u in list(o.users_collection): u.objects.unlink(o)
            c.objects.link(o)
    tag = {"YX_Head": "COLOR_01", "YX_Face": "COLOR_01", "YX_Body": "COLOR_02", "YX_Hair": "COLOR_06", "YX_Dress": "COLOR_05", "YX_Boots": "COLOR_05", "YX_Trim": "COLOR_03", "YX_Accessories": "COLOR_03", "YX_HairGuides": "COLOR_04", "YX_Cameras": "COLOR_08"}
    for k, v in tag.items(): bpy.data.collections[k].color_tag = v


def guides():
    """Centre lines of the clumps (root -> tip, 12 points) as hidden poly curves: ready for spring bones."""
    purge("YX_Guide")
    for k, L in json.load(open(HERE + "/data/hair_guides.json")).items():
        cu = bpy.data.curves.new("YX_Guide_" + k, "CURVE"); cu.dimensions = "3D"
        for P in L: sp = cu.splines.new("POLY"); sp.points.add(len(P) - 1); sp.points.foreach_set("co", [v for p in P for v in (*p, 1.0)])
        o = bpy.data.objects.new("YX_Guide_" + k, cu); coll("YX_HairGuides").objects.link(o); o.hide_render = True
    bpy.data.collections["YX_HairGuides"].hide_render = True; lc = bpy.context.view_layer.layer_collection.children["银星_Yinxing"].children["YX_HairGuides"]; lc.hide_viewport = True


def cameras():
    purge("CAM_"); purge("YX_Preview")
    for n, (yaw, cx, cy, cz, w, h, res, d) in CAMS.items():
        c = view_cam(n, yaw, cx, cz, w, h, cy=cy, persp=d); c["yaw"] = yaw; c["resolution"] = (int(res * w / h), res); c.data.display_size = .12; c.data.name = n


def settings():
    s = setup_scene(); yx_mat.scene_light(); s.name = "Yinxing"; s.camera = bpy.data.objects["CAM_KV_Full"]; w, h = s.camera["resolution"]; s.render.resolution_x, s.render.resolution_y = int(w), int(h); s.render.engine = "BLENDER_EEVEE"; s.render.film_transparent = False; s.render.filepath = "//renders/"
    try: s.eevee.taa_render_samples = 64; s.eevee.taa_samples = 16
    except Exception as e: print("eevee", e)
    s.cycles.samples = 48
    t = bpy.data.texts.get("银星_说明") or bpy.data.texts.new("银星_说明"); t.clear(); t.write("""银星 / Yinxing  v1  静态建模母版（未绑定）

单位 1 = 1 米，Z 轴向上，角色面朝 -Y，角色左侧为 +X，头发顶端 1.70 米。
材质全部为自发光卡通着色，不需要灯光。主光方向 = 场景自定义属性 yx_light（指向光源的世界向量）。
描边 = 每个物体上的 YX_Outline（实体化修改器，反转法线）。
YX_Body 的 YX_HideCovered 只是隐藏被衣服盖住的皮肤，关闭后可见完整素体。
YX_Dress_Inner = 折领、双腰带、短裙；YX_Dress_Outer = 宽袖、外摆、垂片。隐藏 Outer 即得到内层服装。
头发物体名对应设定集 L01-L08。顶点属性 LAO / RING / STRAND / HL 是烘焙用数据。
YX_HairGuides 是每一束头发的中心线，留给下一阶段的骨骼与弹簧。
脚本化重建方法见仓库 README。
""")
    for sc in bpy.data.screens:
        for a in sc.areas:
            if a.type != "VIEW_3D": continue
            v = a.spaces.active; v.shading.type = "RENDERED"; v.overlay.show_floor = False; v.overlay.show_axis_x = v.overlay.show_axis_y = False; v.overlay.show_extras = False; v.clip_start = .01; v.clip_end = 50; v.region_3d.view_perspective = "CAMERA"; v.lens = 85


def tidy():
    for m in list(bpy.data.materials):
        if m.users == 0 or m.name.startswith("YXR_"): bpy.data.materials.remove(m)
    for g in list(bpy.data.node_groups):
        if g.users == 0: bpy.data.node_groups.remove(g)
    for im in list(bpy.data.images):
        if im.users == 0 or im.name in ("Render Result", "Viewer Node"):
            if im.name not in ("Render Result", "Viewer Node"): bpy.data.images.remove(im)
    for _ in range(3): bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    for o in bpy.data.objects: o.select_set(False)


def save():
    bpy.ops.wm.save_as_mainfile(filepath=FILE, compress=True)
    for im in bpy.data.images:
        if im.source != "FILE": continue
        im.filepath = bpy.path.relpath(yx_mat.TEX + "/" + im.name)
        if im.packed_file is None: im.pack()
    bpy.ops.wm.save_as_mainfile(filepath=FILE, compress=True)


structure(); guides(); cameras(); tidy(); settings(); save(); tri = 0
for o in bpy.data.objects:
    if o.type == "MESH": o.data.calc_loop_triangles(); tri += len(o.data.loop_triangles)
print("saved", os.path.basename(FILE), round(os.path.getsize(FILE) / 1e6, 1), "MB  objects", len([o for o in bpy.data.objects if o.type == "MESH"]), " triangles", tri, " images", [i.name for i in bpy.data.images if i.packed_file is None and i.source == "FILE"])
