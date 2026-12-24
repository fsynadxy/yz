# -*- coding: utf-8 -*-
"""银星 - last step of the build, run inside Blender on the finished scene:
outliner structure, hair guide curves for the rigging stage, cameras that match the sheets of the art book,
viewport and scene settings, a note in the text editor, packed textures, save as Yinxing_v1_master.blend."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yx_mat
from yx_common import *

FILE = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".blend") else ROOT + "/Yinxing_v1_master.blend"
from yx_parts import PARTS, part_of
from yx_finish_cams import CAMS

def structure():
    """银星 > 00 body, 01 base suit, 02.. one collection per garment in the order of dressing, guides, cameras"""
    s = bpy.context.scene; root = coll("银星_Yinxing"); tag = ["COLOR_01", "COLOR_02", "COLOR_05", "COLOR_05", "COLOR_05", "COLOR_05", "COLOR_05", "COLOR_05", "COLOR_05", "COLOR_03", "COLOR_06", "COLOR_03"]
    if root.name not in s.collection.children: s.collection.children.link(root)
    for i, (k, n, _) in enumerate(PARTS): c = coll(f"{i:02d}_{n}"); c["yx_part"] = k; c["yx_step"] = i; c.color_tag = tag[i]
    for o in [q for q in bpy.data.objects if q.type == "MESH" and q.name.startswith("YX_")]:
        k = part_of(o.name)
        if k is None: print("no part:", o.name); continue
        c = next(q for q in bpy.data.collections if q.get("yx_part") == k)
        for u in list(o.users_collection): u.objects.unlink(o)
        c.objects.link(o)
    keep = [q for q in bpy.data.collections if "yx_part" in q]; keep = sorted(keep, key=lambda q: q["yx_step"]) + [coll("YX_Rig"), coll("YX_Cameras")]
    for c in keep:
        for p in [s.collection] + list(bpy.data.collections):
            if c.name in p.children: p.children.unlink(c)
        root.children.link(c)
    for c in [q for q in bpy.data.collections if q != root and q not in keep and not q.all_objects]: bpy.data.collections.remove(c)
    bpy.data.collections["YX_Rig"].color_tag = "COLOR_04"; bpy.data.collections["YX_Cameras"].color_tag = "COLOR_08"
    # the skin follows the outliner without any script: drivers read the visibility of the collections (monitor and eye icon)
    vl = bpy.context.view_layer; part = {c["yx_part"]: c for c in keep if "yx_part" in c}; yx_mat.scene_light();
    for prop, ks, ex in (("yx_open", [k for k in part if k != "Body"], None),):
        s.driver_remove(f'["{prop}"]'); d = s.driver_add(f'["{prop}"]').driver; d.type = "SCRIPTED"
        for k in ks:
            for a, id_, tp, path in (("c", part[k], "COLLECTION", "hide_viewport"), ("l", s, "SCENE", f'view_layers["{vl.name}"].layer_collection.children["{root.name}"].children["{part[k].name}"].hide_viewport')): v = d.variables.new(); v.name = a + k; t = v.targets[0]; t.id_type = tp; t.id = id_; t.data_path = path
        d.expression = ex or "max(" + ",".join(a + k for k in ks for a in "cl") + ")"
        if not d.is_simple_expression: print("driver needs scripts:", prop)
    m = yx_mat.toon("YX_M_Clay", "#D9D4DC", shade="#B9B1C2", deep="#8F869C", ao=False, th=.50, soft=.34, dth=.24, dsoft=.2, rim=.10); m.use_fake_user = True
    t = bpy.data.texts.get("YX_部件面板.py") or bpy.data.texts.new("YX_部件面板.py"); t.clear(); t.write(open(HERE + "/yx_panel.py").read()); t.use_module = True; exec(compile(t.as_string(), "yx_panel", "exec"), {"__name__": "__main__"})


def cameras():
    purge("CAM_"); purge("YX_Preview")
    for n, (yaw, cx, cy, cz, w, h, res, d) in CAMS.items():
        c = view_cam(n, yaw, cx, cz, w, h, cy=cy, persp=d); c["yaw"] = yaw; c["resolution"] = (int(res * w / h), res); c.data.display_size = .12; c.data.name = n


def settings():
    s = setup_scene(); yx_mat.scene_light(); s.name = "Yinxing"; s.camera = bpy.data.objects["CAM_KV_Full"]; w, h = s.camera["resolution"]; s.render.resolution_x, s.render.resolution_y = int(w), int(h); s.render.engine = "BLENDER_EEVEE"; s.render.film_transparent = False; s.render.filepath = "//renders/"
    try: s.eevee.taa_render_samples = 64; s.eevee.taa_samples = 16
    except Exception as e: print("eevee", e)
    s.cycles.samples = 48
    t = bpy.data.texts.get("银星_说明") or bpy.data.texts.new("银星_说明"); t.clear(); t.write("""银星 / Yinxing  v1  绑定母版（骨骼、权重、表情）

单位 1 = 1 米，Z 轴向上，角色面朝 -Y，角色左侧为 +X，头发顶端 1.70 米。
材质全部为自发光卡通着色，不需要灯光。主光方向 = 场景自定义属性 yx_light（指向光源的世界向量）。
描边 = 每个物体上的 YX_Outline（实体化修改器，反转法线）。
大纲从 00_底模 开始，按穿着顺序每件一个集合：衣身、短裙、腰带、翻领、宽袖、外摆、靴、颈带、头发、发饰。
点集合的眼睛就能取下这一件；底模穿普通内衣（抹胸和短裤），在衣服里面是完整的。
骨架 = YX_Rig：54 根人形骨骼（VRM / Unity 命名，含手指和眼睛），其余为头发、裙、袖、外摆、缎带、链饰的骨链，自定义属性 yx_spring = 1，由 yx_physics.py 模拟。
表情 = 脸部各物体上同名的形态键，用 N 面板 > 银星 > 表情 一起推动。动作 = 动作编辑器里的 待机、挥手、行礼、说话、转身。
N 面板 > 银星：逐件穿脱、单独查看、素模材质、布线、描边（面板代码 = 文本 YX_部件面板.py，没有出现时点运行脚本）。
场景属性 yx_open：取下任何一件后变为 1，去掉衣服和头发留下的烘焙阴影。由驱动器跟随大纲，不需要运行脚本。
头发物体名对应设定集 L01-L08。顶点属性 LAO / RING / STRAND / HL 是烘焙用数据。
脚本化重建方法见仓库 README。
""")
    for sc in bpy.data.screens:
        for a in sc.areas:
            if a.type != "VIEW_3D": continue
            v = a.spaces.active; v.shading.type = "RENDERED"; v.overlay.show_floor = False; v.overlay.show_axis_x = v.overlay.show_axis_y = False; v.overlay.show_extras = False; v.clip_start = .01; v.clip_end = 50; v.region_3d.view_perspective = "CAMERA"; v.lens = 85


def tidy():
    for m in list(bpy.data.materials):
        if (m.users == 0 and not m.use_fake_user) or m.name.startswith("YXR_"): bpy.data.materials.remove(m)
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
        im.filepath = bpy.path.relpath(yx_mat.TEX + ("/src/" if im.name.endswith("_base.png") else "/") + im.name)
        if im.packed_file is None: im.pack()
    bpy.ops.wm.save_as_mainfile(filepath=FILE, compress=True)


structure(); cameras(); tidy(); settings(); save(); tri = 0
for o in bpy.data.objects:
    if o.type == "MESH": o.data.calc_loop_triangles(); tri += len(o.data.loop_triangles)
print("saved", os.path.basename(FILE), round(os.path.getsize(FILE) / 1e6, 1), "MB  objects", len([o for o in bpy.data.objects if o.type == "MESH"]), " triangles", tri, " images", [i.name for i in bpy.data.images if i.packed_file is None and i.source == "FILE"])
