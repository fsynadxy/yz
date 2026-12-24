# -*- coding: utf-8 -*-
"""银星 - toon materials. Everything is emission based and self contained: the same look in
EEVEE (viewport, real time) and Cycles, no lamps, no add-ons.  The key light direction is the
scene property  scene["yx_light"]  (world vector pointing towards the light)."""
import bpy, os
from yx_common import *

TEX = ROOT + "/textures"


def srgb(h, a=1.0):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (a,)


def image(name, data=False):
    p = f"{TEX}/{name}"; name = os.path.basename(name)
    im = bpy.data.images.get(name)
    if im is None:
        im = bpy.data.images.load(p); im.name = name
    else:
        im.filepath = p; im.reload()
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    return im


class NT:
    """Tiny helper to write node trees compactly."""

    def __init__(self, tree):
        self.t = tree; self.x = 0

    def n(self, kind, **kw):
        nd = self.t.nodes.new(kind); nd.location = (self.x, 0); self.x += 180
        for k, v in kw.items():
            setattr(nd, k, v)
        return nd

    def l(self, a, b):
        self.t.links.new(a, b)

    def math(self, op, a, b=None, c=None, clamp=False):
        nd = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): nd.inputs[i].default_value = v
            else: self.l(v, nd.inputs[i])
        return nd.outputs[0]

    def vmath(self, op, a, b=None, scale=None):
        nd = self.n("ShaderNodeVectorMath", operation=op)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (tuple, list)): nd.inputs[i].default_value = v
            else: self.l(v, nd.inputs[i])
        if scale is not None:
            if isinstance(scale, (int, float)): nd.inputs["Scale"].default_value = scale
            else: self.l(scale, nd.inputs["Scale"])
        return nd.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else nd.outputs["Vector"]

    def smooth(self, x, a, b, lo=0.0, hi=1.0):
        nd = self.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self.l(x, nd.inputs[0])
        for i, v in ((1, a), (2, b), (3, lo), (4, hi)):
            if isinstance(v, (int, float)): nd.inputs[i].default_value = v
            else: self.l(v, nd.inputs[i])
        return nd.outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        nd = self.n("ShaderNodeMix", data_type="RGBA", blend_type=mode, clamp_factor=True)
        s = [i for i in nd.inputs if i.enabled] if any(not i.enabled for i in nd.inputs) else nd.inputs
        fac = nd.inputs[0]; A = [i for i in nd.inputs if i.name == "A" and i.type == "RGBA"][0]; B = [i for i in nd.inputs if i.name == "B" and i.type == "RGBA"][0]
        for sock, v in ((fac, f), (A, a), (B, b)):
            if isinstance(v, (int, float)): sock.default_value = v
            elif isinstance(v, (tuple, list)): sock.default_value = v
            else: self.l(v, sock)
        return [o for o in nd.outputs if o.type == "RGBA"][0]

    def attr(self, name, kind="GEOMETRY"):
        return self.n("ShaderNodeAttribute", attribute_name=name, attribute_type=kind)


# ------------------------------------------------------------------ the toon group
def toon_group():
    g = bpy.data.node_groups.get("YX_Toon")
    if g and "Wash" in [i.name for i in g.interface.items_tree]: return g
    if g: g.name = "YX_Toon_old"
    g = bpy.data.node_groups.new("YX_Toon", "ShaderNodeTree")
    I = g.interface
    def inp(n, k, d=None, lo=None, hi=None):
        s = I.new_socket(name=n, in_out="INPUT", socket_type=k)
        if d is not None: s.default_value = d
        return s
    inp("Base", "NodeSocketColor", (1, 1, 1, 1)); inp("Shade", "NodeSocketColor", (.8, .75, .85, 1)); inp("Deep", "NodeSocketColor", (.6, .55, .7, 1))
    inp("AO", "NodeSocketFloat", 1.0); inp("AO Strength", "NodeSocketFloat", .55)
    inp("Threshold", "NodeSocketFloat", .46); inp("Softness", "NodeSocketFloat", .10)
    inp("Deep Threshold", "NodeSocketFloat", .20); inp("Deep Softness", "NodeSocketFloat", .14)
    inp("Wash", "NodeSocketFloat", .0); inp("Rim", "NodeSocketFloat", .15); inp("Rim Color", "NodeSocketColor", (1, 1, 1, 1)); inp("Normal", "NodeSocketVector")
    I.new_socket(name="Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    I.new_socket(name="Light", in_out="OUTPUT", socket_type="NodeSocketFloat")
    I.new_socket(name="Half", in_out="OUTPUT", socket_type="NodeSocketFloat")
    t = NT(g); gi = t.n("NodeGroupInput"); L = t.attr("yx_light", "VIEW_LAYER")
    geo = t.n("ShaderNodeNewGeometry")
    N = t.vmath("NORMALIZE", gi.outputs["Normal"]); D = t.vmath("NORMALIZE", L.outputs["Vector"])
    half = t.math("MULTIPLY_ADD", t.vmath("DOT_PRODUCT", N, D), 0.5, 0.5)
    ao = t.math("SUBTRACT", 1.0, t.math("MULTIPLY", t.math("SUBTRACT", 1.0, gi.outputs["AO"]), gi.outputs["AO Strength"]))
    v = t.math("MULTIPLY", half, ao)
    lit = t.smooth(v, t.math("SUBTRACT", gi.outputs["Threshold"], gi.outputs["Softness"]), t.math("ADD", gi.outputs["Threshold"], gi.outputs["Softness"]))
    dp = t.smooth(v, t.math("SUBTRACT", gi.outputs["Deep Threshold"], gi.outputs["Deep Softness"]), t.math("ADD", gi.outputs["Deep Threshold"], gi.outputs["Deep Softness"]))
    sh = t.mix(1.0, gi.outputs["Base"], gi.outputs["Shade"], "MULTIPLY"); de = t.mix(1.0, gi.outputs["Base"], gi.outputs["Deep"], "MULTIPLY")
    c = t.mix(dp, de, sh); c = t.mix(lit, c, gi.outputs["Base"])
    w = t.math("MULTIPLY", t.smooth(gi.outputs["AO"], .98, .30), gi.outputs["Wash"], clamp=True); c = t.mix(w, c, t.mix(1.0, c, gi.outputs["Shade"], "MULTIPLY"))
    nv = t.math("ABSOLUTE", t.vmath("DOT_PRODUCT", N, geo.outputs["Incoming"]))
    fr = t.math("POWER", t.math("SUBTRACT", 1.0, nv, clamp=True), 3.0)
    fr = t.math("MULTIPLY", t.math("MULTIPLY", fr, gi.outputs["Rim"]), t.smooth(half, .25, .75), clamp=True)
    c = t.mix(fr, c, gi.outputs["Rim Color"], "SCREEN")
    o = t.n("NodeGroupOutput"); t.l(c, o.inputs["Color"]); t.l(lit, o.inputs["Light"]); t.l(half, o.inputs["Half"])
    return g


def new_mat(name):
    m = bpy.data.materials.get(name)
    if m is None: m = bpy.data.materials.new(name)
    m.use_nodes = True; m.node_tree.nodes.clear()
    return m, NT(m.node_tree)


def finish(m, t, color, alpha=None, cull=False, blend=False):
    em = t.n("ShaderNodeEmission"); t.l(color, em.inputs[0]); sh = em.outputs[0]
    if alpha is not None:
        tr = t.n("ShaderNodeBsdfTransparent"); mx = t.n("ShaderNodeMixShader")
        if isinstance(alpha, (int, float)): mx.inputs[0].default_value = alpha
        else: t.l(alpha, mx.inputs[0])
        t.l(tr.outputs[0], mx.inputs[1]); t.l(sh, mx.inputs[2]); sh = mx.outputs[0]
        m.surface_render_method = "BLENDED" if blend else "DITHERED"
    if cull:
        g = t.n("ShaderNodeNewGeometry"); tr = t.n("ShaderNodeBsdfTransparent"); mx = t.n("ShaderNodeMixShader")
        t.l(g.outputs["Backfacing"], mx.inputs[0]); t.l(sh, mx.inputs[1]); t.l(tr.outputs[0], mx.inputs[2]); sh = mx.outputs[0]
        m.use_backface_culling = True
    o = t.n("ShaderNodeOutputMaterial"); t.l(sh, o.inputs[0])
    return m


def open_ao(t):
    """Baked occlusion of the full outfit; softened when parts are taken off (scene["yx_open"] = 1), otherwise their shade would stay behind."""
    a = t.attr("AO").outputs["Fac"]; o = t.attr("yx_open", "VIEW_LAYER").outputs["Fac"]; s = t.math("MULTIPLY_ADD", a, .22, .80, clamp=True); return t.math("ADD", t.math("MULTIPLY", a, t.math("SUBTRACT", 1.0, o)), t.math("MULTIPLY", s, o))


def toon(name, base="#FFFFFF", shade="#D8CFE2", deep="#B3A6C4", tex=None, alpha_tex=False, ao=True, ao_strength=.55, th=.46, soft=.10,
         dth=.20, dsoft=.14, wash=0.0, rim=.15, rim_color="#FFFFFF", vcol=None, uv=None, tint=None, normal=None, back=None, blend=False, cull=False, tex_open=None, bare=False):
    """Standard surface. tex: image name, multiplied by `tint`; back: colour/texture used on back faces."""
    m, t = new_mat(name); g = t.n("ShaderNodeGroup"); g.node_tree = toon_group(); al = None
    if tex:
        im = t.n("ShaderNodeTexImage", interpolation="Linear", extension="REPEAT"); im.image = image(tex)
        if uv: u = t.n("ShaderNodeUVMap", uv_map=uv); t.l(u.outputs[0], im.inputs[0])
        col = im.outputs[0]; al = im.outputs[1] if alpha_tex else None
        if tex_open and os.path.exists(f"{TEX}/src/{tex_open}"):                                     # skin without the shadows of hair and clothes, used when scene["yx_open"] = 1
            i2 = t.n("ShaderNodeTexImage", interpolation="Linear", extension="REPEAT"); i2.image = image("src/" + tex_open); col = t.mix(t.attr("yx_open", "VIEW_LAYER").outputs["Fac"], col, i2.outputs[0])
        if tint: col = t.mix(1.0, col, srgb(tint), "MULTIPLY")
    else:
        c = t.n("ShaderNodeRGB"); c.outputs[0].default_value = srgb(base); col = c.outputs[0]
    if vcol:
        a = t.attr(vcol); col = t.mix(1.0, col, a.outputs["Color"], "MULTIPLY")
    geo = t.n("ShaderNodeNewGeometry")
    if back:
        c = t.n("ShaderNodeRGB"); c.outputs[0].default_value = srgb(back); col = t.mix(geo.outputs["Backfacing"], col, c.outputs[0])
    t.l(col, g.inputs["Base"]); g.inputs["Shade"].default_value = srgb(shade); g.inputs["Deep"].default_value = srgb(deep)
    if ao: t.l(open_ao(t), g.inputs["AO"])
    else: g.inputs["AO"].default_value = 1.0
    for k, v in (("AO Strength", ao_strength), ("Threshold", th), ("Softness", soft), ("Deep Threshold", dth), ("Deep Softness", dsoft), ("Wash", wash), ("Rim", rim)):
        g.inputs[k].default_value = v
    g.inputs["Rim Color"].default_value = srgb(rim_color)
    t.l(normal or geo.outputs["Normal"], g.inputs["Normal"]); out = g.outputs["Color"]
    if bare:                                                                                 # scene["yx_bare"] = 1: plain porcelain mannequin, shading and the drawing of the face stay as neutral grey
        bw = t.n("ShaderNodeRGBToBW"); t.l(out, bw.inputs[0]); out = t.mix(t.attr("yx_bare", "VIEW_LAYER").outputs["Fac"], out, t.mix(1.0, bw.outputs[0], srgb("#F1ECF6"), "MULTIPLY"))
    return finish(m, t, out, al, cull=cull, blend=blend)


def flat(name, color="#FFFFFF", tex=None, alpha_tex=False, alpha=None, cull=False, blend=False, interp="Linear", bare=None):
    m, t = new_mat(name); al = alpha
    if tex:
        im = t.n("ShaderNodeTexImage", interpolation=interp, extension="EXTEND"); im.image = image(tex); col = im.outputs[0]
        if alpha_tex: al = im.outputs[1]
    else:
        c = t.n("ShaderNodeRGB"); c.outputs[0].default_value = srgb(color); col = c.outputs[0]
    if bare: col = t.mix(t.attr("yx_bare", "VIEW_LAYER").outputs["Fac"], col, srgb(bare))
    return finish(m, t, col, al, cull=cull, blend=blend)


def hair_mat(name="YX_M_Hair"):
    """Toon hair: strand sheet x painted tint (HC), layer occlusion (AO), broken highlight (HL)."""
    m, t = new_mat(name); im = t.n("ShaderNodeTexImage", interpolation="Linear", extension="REPEAT"); im.image = image("T_YX_Hair.png")
    c = t.mix(1.0, im.outputs[0], t.attr("HC").outputs["Color"], "MULTIPLY"); g = t.n("ShaderNodeGroup"); g.node_tree = toon_group(); geo = t.n("ShaderNodeNewGeometry")
    t.l(c, g.inputs["Base"]); g.inputs["Shade"].default_value = srgb("#DAD5E4"); g.inputs["Deep"].default_value = srgb("#BFB9D1"); t.l(open_ao(t), g.inputs["AO"])
    for k, v in (("AO Strength", .72), ("Threshold", .43), ("Softness", .11), ("Deep Threshold", .215), ("Deep Softness", .11), ("Wash", .55), ("Rim", .22)): g.inputs[k].default_value = v
    g.inputs["Rim Color"].default_value = srgb("#FFFAFF"); t.l(geo.outputs["Normal"], g.inputs["Normal"])
    # highlight: painted band x light side, broken up by the strand sheet
    bw = t.n("ShaderNodeRGBToBW"); t.l(im.outputs[0], bw.inputs[0]); hl = t.math("MULTIPLY", t.attr("HL").outputs["Fac"], t.smooth(g.outputs["Half"], .45, .85)); hl = t.math("ADD", hl, t.math("MULTIPLY", t.math("SUBTRACT", bw.outputs[0], .74), 1.1)); hl = t.smooth(hl, .50, .94)
    return finish(m, t, t.mix(t.math("MULTIPLY", hl, .52), g.outputs["Color"], srgb("#FFFFFF")))


def outline_mat(name, color):
    return flat(name, color, cull=True, bare="#8B8694" if name.endswith("_Skin") else None)


def no_outline(name="YX_M_Outline_None"):
    """Invisible slot for the parts of a mesh that must not carry a contour shell."""
    m, t = new_mat(name); tr = t.n("ShaderNodeBsdfTransparent"); o = t.n("ShaderNodeOutputMaterial"); t.l(tr.outputs[0], o.inputs[0]); m.surface_render_method = "DITHERED"; return m


def add_outline(obj, mat, thick, vgroup=None, inner=False):
    """Inverted hull: a Solidify modifier that uses the last material slot."""
    me = obj.data
    if mat.name not in [m.name for m in me.materials if m]: me.materials.append(mat)
    k = [m.name for m in me.materials].index(mat.name)
    md = obj.modifiers.get("YX_Outline") or obj.modifiers.new("YX_Outline", "SOLIDIFY")
    md.thickness = thick; md.offset = 1.0; md.use_flip_normals = True; md.use_rim = False
    md.material_offset = k; md.use_quality_normals = False
    md.use_even_offset = False
    if vgroup: md.vertex_group = vgroup; md.thickness_vertex_group = 0.10
    return md


# ------------------------------------------------------------------ matcap metals, pearls, gems
def matcap(name, tex, tint="#FFFFFF", ao=False, rim=0.0):
    m, t = new_mat(name); geo = t.n("ShaderNodeNewGeometry")
    v = t.n("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="CAMERA"); t.l(geo.outputs["Normal"], v.inputs["Vector"])
    s = t.vmath("MULTIPLY_ADD", v.outputs["Vector"], (0.485, 0.485, 0.0)); s.node.inputs[2].default_value = (0.5, 0.5, 0)
    im = t.n("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND"); im.image = image(tex); t.l(s, im.inputs[0])
    col = im.outputs[0]
    if tint != "#FFFFFF": col = t.mix(1.0, col, srgb(tint), "MULTIPLY")
    if ao:
        a = t.attr("AO"); k = t.smooth(a.outputs["Fac"], .15, .8); col = t.mix(k, t.mix(1.0, col, srgb("#9A8E9E"), "MULTIPLY"), col)
    return finish(m, t, col)


def scene_light(v=(-0.38, -0.80, 0.62)):
    s = bpy.context.scene; s["yx_open"] = s.get("yx_open", 0.0); s["yx_bare"] = s.get("yx_bare", 0.0); s["yx_light"] = [float(x) for x in Vector(v).normalized()]


def build_face_mats():
    scene_light()
    M = {}
    M["skin"] = toon("YX_M_Skin_Head", tex="T_YX_Skin_Head.png", tex_open="T_YX_Skin_Head_base.png", bare=True, shade="#EADDE6", deep="#D8C6D4", th=.33, soft=.13, dth=.13, ao_strength=.35, rim=.10, rim_color="#FFF6F6")
    M["mouth"] = toon("YX_M_MouthInside", tex="T_YX_Skin_Head.png", shade="#D9A5AE", deep="#B98088", ao=False, rim=0)
    M["white"] = flat("YX_M_EyeWhite", tex="T_YX_EyeWhite.png")
    M["iris"] = flat("YX_M_Iris", tex="T_YX_Iris.png")
    M["light"] = flat("YX_M_EyeLight", "#FFFFFF")
    M["lash"] = flat("YX_M_Lash", tex="T_YX_Lash.png", alpha_tex=True)
    M["teeth"] = toon("YX_M_Teeth", "#FBF6F6", shade="#E3D3DB", ao=False); M["tongue"] = toon("YX_M_Tongue", "#E79AA4", shade="#D5808D", ao=False)
    M["ol_skin"] = outline_mat("YX_M_Outline_Skin", "#8C6F7D"); M["ol_none"] = no_outline()
    return M


def assign_face():
    M = build_face_mats(); O = bpy.data.objects
    def one(n, m):
        o = O.get(n)
        if o: o.data.materials.clear(); o.data.materials.append(m)
    for s in "LR":
        one(f"YX_EyeWhite_{s}", M["white"]); one(f"YX_Iris_{s}", M["iris"]); one(f"YX_EyeLight_{s}", M["light"]); one(f"YX_Lash_{s}", M["lash"]); one(f"YX_Brow_{s}", M["lash"])
    one("YX_TeethUpper", M["teeth"]); one("YX_TeethLower", M["teeth"]); one("YX_Tongue", M["tongue"])
    return M
