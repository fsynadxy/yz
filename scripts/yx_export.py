# -*- coding: utf-8 -*-
"""银星 - realtime export (GLB + FBX) of whatever density is currently built.

* GLB  : KHR_materials_unlit colours (toon light + occlusion baked into COLOR_0) and PBR ornaments.
* FBX  : same meshes with Principled materials so that the textures are embedded.
The working scene is not modified: everything happens on evaluated copies that are removed again."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yx_mat
from yx_common import *

OUT = ROOT + "/export"
NAME = "Yinxing_v1_realtime"
LIGHT = unit(np.array([-.38, -.80, .62]))
HAIR_GAIN = .90            # the exported hair sheet is brightened by 1/HAIR_GAIN so that COLOR_0 can still paint highlights
#            base colour, metallic, roughness, emission share (keeps ornaments bright in dark environments)
PBR = {"Gold": ("#C6B49E", .60, .36, .16), "GoldBorder": ("#D6C8B4", .50, .40, .20), "Silver": ("#CBC3CC", .60, .30, .16), "BlackSteel": ("#5C5466", .55, .34, .30), "Patent": ("#4A4452", .10, .24, .45), "Pearl": ("#E9E0E8", .0, .22, .22), "Crystal": ("#A9AEEA", .0, .08, .30)}
TEXS = {"Skin_Head": "T_YX_Skin_Head.png", "MouthInside": "T_YX_Skin_Head.png", "Skin_Body": "T_YX_Skin_Body.png", "EyeWhite": "T_YX_EyeWhite.png", "Iris": "T_YX_Iris.png", "Lash": "T_YX_Lash.png", "Hair": "T_YX_Hair_RT.png", "Petal": "T_YX_Petal.png",
        "ClothWhite": "T_YX_Cloth_White.png", "ClothBodice": "T_YX_Bodice.png", "ClothCollar": "T_YX_Collar.png", "ClothSkirt": "T_YX_Skirt.png", "ClothSleeve": "T_YX_Sleeve.png", "ClothTrain": "T_YX_Train.png", "Lining": "T_YX_Cloth_Dark.png", "Ribbon": "T_YX_Ribbon.png", "BootLeather": "T_YX_Boot.png"}
from yx_parts import PARTS
_SUB = {"Body": (("Head", ("Head",)), ("Face", ("Eye", "Iris", "Lash", "Brow", "Teeth", "Tongue")), ("Body", ("Body", "Hand", "Under"))), "Hair": (("Hair_Front", ("Hair_L01", "Hair_L02", "Hair_L03", "Hair_L06")), ("Hair_Back", ("Hair_L04", "Hair_L05", "Hair_L08")))}
GROUPS = {}                                                                     # one mesh per garment (yx_parts), so that every piece can be taken off at runtime
for _k, _n, _pre in PARTS:
    for _g, _p in _SUB.get(_k, ((_k, tuple(q[3:] for q in _pre)),)): GROUPS[_g] = _p


def toon_of(key):
    """Ramp of the master material (shade, deep, ao strength, threshold, softness, deep threshold, deep softness, wash) or None."""
    m = bpy.data.materials.get("YX_M_" + key); g = next((n for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree and n.node_tree.name == "YX_Toon"), None) if m and m.node_tree else None
    if g is None or key in ("Skin_Head", "MouthInside"): return None
    v = lambda k: g.inputs[k].default_value; return np.array(v("Shade")[:3]), np.array(v("Deep")[:3]), v("AO Strength"), v("Threshold"), v("Softness"), v("Deep Threshold"), v("Deep Softness"), v("Wash")


def flat_of(key):
    """Plain base colour (linear) of a master material without texture."""
    m = bpy.data.materials.get("YX_M_" + key); n = next((n for n in m.node_tree.nodes if n.type == "RGB"), None) if m and m.node_tree else None; return tuple(n.outputs[0].default_value) if n else (1, 1, 1, 1)


def hair_sheet():
    """Realtime copy of the hair sheet with head room for the highlight."""
    src = yx_mat.image("T_YX_Hair.png"); w, h = src.size; a = np.empty(w * h * 4, np.float32); src.pixels.foreach_get(a); a = a.reshape(-1, 4)       # sRGB images return encoded values
    c = np.where(a[:, :3] <= .04045, a[:, :3] / 12.92, ((a[:, :3] + .055) / 1.055) ** 2.4) / HAIR_GAIN; c = np.clip(c, 0, 1); a[:, :3] = np.where(c <= .0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - .055)
    p = yx_mat.TEX + "/T_YX_Hair_RT.png"; im = bpy.data.images.new("tmp_hair_rt", w, h, alpha=True); im.pixels.foreach_set(a.ravel()); im.filepath_raw = p; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im); return yx_mat.image("T_YX_Hair_RT.png")


def mat(key, fbx=False):
    """Material in the exact node arrangement that the glTF exporter recognises as unlit."""
    m, t = yx_mat.new_mat("YXR_" + key); o = t.n("ShaderNodeOutputMaterial"); tex = TEXS.get(key); im = None
    if tex: im = t.n("ShaderNodeTexImage"); im.image = yx_mat.image(tex)
    if key in PBR or fbx:
        b = t.n("ShaderNodeBsdfPrincipled"); c, me, ro, em = PBR.get(key, (None, 0, .9, 0)); b.inputs["Base Color"].default_value = yx_mat.srgb(c) if c else flat_of(key); b.inputs["Metallic"].default_value = me; b.inputs["Roughness"].default_value = ro
        if em: b.inputs["Emission Color"].default_value = yx_mat.srgb(c); b.inputs["Emission Strength"].default_value = em
        if im:
            t.l(im.outputs[0], b.inputs["Base Color"])
            if key == "Lash": t.l(im.outputs[1], b.inputs["Alpha"])
        t.l(b.outputs[0], o.inputs[0]); return m
    e = t.n("ShaderNodeEmission"); tr = t.n("ShaderNodeBsdfTransparent"); lp = t.n("ShaderNodeLightPath"); mx = t.n("ShaderNodeMixShader"); vc = t.n("ShaderNodeVertexColor", layer_name="Color")
    if im: t.l(t.mix(1.0, im.outputs[0], vc.outputs[0], "MULTIPLY"), e.inputs[0])
    else: t.l(t.mix(1.0, flat_of(key), vc.outputs[0], "MULTIPLY"), e.inputs[0])
    t.l(lp.outputs["Is Camera Ray"], mx.inputs[0]); t.l(tr.outputs[0], mx.inputs[1]); t.l(e.outputs[0], mx.inputs[2]); sh = mx.outputs[0]
    if key == "Lash":
        m2 = t.n("ShaderNodeMixShader"); t2 = t.n("ShaderNodeBsdfTransparent"); t.l(im.outputs[1], m2.inputs[0]); t.l(t2.outputs[0], m2.inputs[1]); t.l(sh, m2.inputs[2]); sh = m2.outputs[0]; m.surface_render_method = "DITHERED"
    m.use_backface_culling = key in ("Skin_Head", "Skin_Body", "Hair") or key not in OPEN; t.l(sh, o.inputs[0]); return m


def baked_light(me, keys, opened=False):
    """COLOR_0 = the master toon ramp evaluated per vertex (light from the upper left of the viewer).  opened: without the shade of the rest of the outfit (COLOR_1)."""
    n = len(me.vertices); L = len(me.loops); vi = np.empty(L, np.int32); me.loops.foreach_get("vertex_index", vi); cn = np.empty(L * 3, np.float32); me.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3)
    N = np.zeros((n, 3)); np.add.at(N, vi, cn); N = unit(N); a = np.ones(n, np.float32); A = me.attributes.get("AO")
    if A is not None and len(A.data) == n: A.data.foreach_get("value", a)
    if opened: a = np.clip(.22 * a + .80, 0, 1)
    pm = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", pm); ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", ls); vm = np.zeros(n, np.int32); vm[vi] = np.repeat(pm, ls)
    C = np.ones((n, 4), np.float32); half = (N @ LIGHT) * .5 + .5
    for i, k in enumerate(keys):
        p = toon_of(k); w = vm == i
        if p is None or not w.any(): continue
        sh, de, st, th, so, dt, ds, wa = p; v = half[w] * (1 - (1 - a[w]) * st); lit = smoothstep(th - so, th + so, v)[:, None]; dp = smoothstep(dt - ds, dt + ds, v)[:, None]
        c = de * (1 - dp) + sh * dp; c = c * (1 - lit) + lit; q = ((1 - smoothstep(.30, .98, a[w])) * wa)[:, None]; C[w, :3] = c * (1 - q) + c * sh * q
    H = me.attributes.get("HC")
    if H is not None:
        h = np.empty(n * 4, np.float32); H.data.foreach_get("color", h); g = np.empty(n, np.float32); me.attributes["HL"].data.foreach_get("value", g)
        g = np.clip(smoothstep(.36, .98, g * smoothstep(.45, .85, half)), 0, 1)[:, None]; b = C[:, :3] * h.reshape(-1, 4)[:, :3] * HAIR_GAIN; C[:, :3] = b * (1 - g) + g * np.minimum(b + .26, 1)
    return C


def open_materials(src):
    """Materials that are used on open sheets.  All others belong to closed, double walled cloth: only the wall that faces the viewer is drawn, so
    the inner wall cannot show through when a fold is squeezed in motion."""
    out = set()
    for o in src:
        me = o.data; e = np.empty(len(me.loops), np.int32); me.loops.foreach_get("edge_index", e); n = np.bincount(e, minlength=len(me.edges)); s = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", s); mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); b = n[e] == 1
        f = np.add.reduceat(b.astype(int), s) > 0
        for k in np.unique(mi[f]):
            if (f & (mi == k)).sum() > 4 and me.materials[k]: out.add(me.materials[k].name.replace("YX_M_", ""))
    return out


OPEN = set()


def build():
    """Copies of all meshes (weights, shape keys, custom normals kept), joined to one mesh per garment and bound to the rig."""
    C = coll("YX_EXPORT_TMP"); made = []; tris = 0; hair_sheet(); rig = bpy.data.objects["YX_Rig"]; bones = {b.name for b in rig.data.bones}
    src = [q for q in bpy.data.objects if q.name.startswith("YX_") and q.type == "MESH" and q.users_collection and q.users_collection[0].name != "YX_EXPORT_TMP"]
    OPEN.clear(); OPEN.update(open_materials(src)); print("open sheets", sorted(OPEN))
    for o in src:
        q = o.copy(); q.data = me = o.data.copy(); q.name = "R_" + o.name[3:]; C.objects.link(q); q.parent = None; q.hide_render = q.hide_viewport = False; made.append(q); keys = [m.name.replace("YX_M_", "") if m else "ClothEdge" for m in me.materials]
        for m in list(q.modifiers): q.modifiers.remove(m)
        col, col1 = baked_light(me, keys), baked_light(me, keys, True)
        for nm in [x.name for x in me.attributes if x.name in ("AO", "LAO", "HC", "HL", "Col", "region", "hp", "co0", "RING", "STRAND", "mo_s", "mo_r")]: me.attributes.remove(me.attributes[nm])
        ca = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); ca.data.foreach_set("color", col.ravel()); cb = me.color_attributes.new("ColorOpen", "FLOAT_COLOR", "POINT"); cb.data.foreach_set("color", col1.ravel()); me.color_attributes.active_color = me.color_attributes["Color"]; me.color_attributes.render_color_index = me.color_attributes.active_color_index
        for i, k in enumerate(keys): me.materials[i] = bpy.data.materials.get("YXR_" + k) or mat(k) if not k.startswith("Outline") else bpy.data.materials.get("YXR_ClothEdge") or mat("ClothEdge")
        for g in [g for g in q.vertex_groups if g.name not in bones]: q.vertex_groups.remove(g)
        me.calc_loop_triangles(); tris += len(me.loop_triangles)
    fin = []
    for g, pre in GROUPS.items():
        S = [q for q in made if q.name[2:].startswith(pre)]; made = [q for q in made if q not in S]
        if not S: continue
        with bpy.context.temp_override(active_object=S[0], object=S[0], selected_objects=S, selected_editable_objects=S): bpy.ops.object.join()
        S[0].name = "Yinxing_" + g; S[0].data.name = "Yinxing_" + g; fin.append(S[0])
        with bpy.context.temp_override(active_object=S[0], object=S[0], selected_objects=[S[0]], selected_editable_objects=[S[0]]): bpy.ops.object.material_slot_remove_unused()
        m = S[0].modifiers.new("Armature", "ARMATURE"); m.object = rig
    if made: print("not grouped:", [q.name for q in made])
    return C, fin + made, tris


def run():
    os.makedirs(OUT, exist_ok=True)
    for m in [m for m in bpy.data.materials if m.name.startswith("YXR_")]: bpy.data.materials.remove(m)
    C, fin, tris = build(); sel = list(bpy.context.selected_objects); act = bpy.context.view_layer.objects.active
    for q in bpy.context.view_layer.objects: q.select_set(False)
    rig = bpy.data.objects["YX_Rig"]; rig.name = "Yinxing"
    for q in fin + [rig]: q.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.gltf(filepath=f"{OUT}/{NAME}.glb", use_selection=True, export_format="GLB", export_yup=True, export_apply=False, export_vertex_color="ACTIVE", export_all_vertex_colors=True, export_normals=True, export_tangents=False, export_materials="EXPORT", export_image_format="AUTO",
                              export_skins=True, export_influence_nb=4, export_all_influences=False, export_rest_position_armature=True, export_def_bones=False, export_morph=True, export_morph_normal=False, export_try_sparse_sk=True, export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=False, export_optimize_animation_size=True, export_morph_animation=False, export_cameras=False, export_lights=False)
    for m in [m for m in bpy.data.materials if m.name.startswith("YXR_")]: mat(m.name[4:], fbx=True)
    bpy.ops.export_scene.fbx(filepath=f"{OUT}/{NAME}.fbx", use_selection=True, object_types={"MESH", "ARMATURE"}, add_leaf_bones=False, mesh_smooth_type="OFF", path_mode="COPY", embed_textures=True, colors_type="LINEAR", axis_forward="-Z", axis_up="Y", bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0.5)
    rig.name = "YX_Rig"; print("exported tris", tris, "meshes", len(fin), "slots", sum(len(q.data.materials) for q in fin), {f: os.path.getsize(OUT + "/" + f) // 1024 for f in sorted(os.listdir(OUT))})
    for q in fin:
        d = q.data; bpy.data.objects.remove(q, do_unlink=True)
        if d.users == 0: bpy.data.meshes.remove(d)
    bpy.data.collections.remove(C)
    for m in [m for m in bpy.data.materials if m.name.startswith("YXR_")]: bpy.data.materials.remove(m)
    for q in sel: q.select_set(True)
    if act: bpy.context.view_layer.objects.active = act


run()
