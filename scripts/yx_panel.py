# 银星 部件面板  (3D 视图右侧 N 面板 > 银星)
# 逐件穿上 / 取下衣物与饰件，检查素体和每一层的内部建模。打开文件时若没有自动出现：在文本编辑器里打开本文件，点"运行脚本"。
import bpy

STATE = {"busy": False}


def parts():
    c = [c for c in bpy.data.collections if "yx_part" in c]; return sorted(c, key=lambda c: c["yx_step"])


def layer(c, root=None):
    root = root or bpy.context.view_layer.layer_collection
    if root.collection == c: return root
    for q in root.children:
        r = layer(c, q)
        if r: return r


def is_on(c): return not c.hide_viewport


def show(c, on):
    c.hide_viewport = not on; c.hide_render = not on; l = layer(c)
    if l: l.hide_viewport = False


def refresh(ctx):
    """Baked shade belongs to the complete outfit: use the open set as soon as something is taken off."""
    ctx.scene["yx_open"] = 0.0 if all(is_on(c) for c in parts()) else 1.0; ctx.scene.update_tag(); ctx.view_layer.update()
    for w in ctx.window_manager.windows:
        for a in w.screen.areas: a.tag_redraw()


def on_step(self, ctx):
    if STATE["busy"]: return
    for c in parts(): show(c, c["yx_step"] <= self.yx_step)
    refresh(ctx)


def on_clay(self, ctx):
    m = bpy.data.materials.get("YX_M_Clay") if self.yx_clay else None; ctx.view_layer.material_override = m


def on_wire(self, ctx):
    for w in ctx.window_manager.windows:
        for a in w.screen.areas:
            if a.type == "VIEW_3D": o = a.spaces.active.overlay; o.show_overlays = True; o.show_wireframes = self.yx_wire; o.wireframe_threshold = 1.0; o.wireframe_opacity = .7


def on_line(self, ctx):
    for o in bpy.data.objects:
        m = o.modifiers.get("YX_Outline") if o.type == "MESH" else None
        if m: m.show_viewport = m.show_render = self.yx_line


class YX_OT_part(bpy.types.Operator):
    bl_idname = "yx.part"; bl_label = "部件"; bl_description = "穿上或取下这一件"; bl_options = {"REGISTER", "UNDO"}
    name: bpy.props.StringProperty(); mode: bpy.props.EnumProperty(items=[("TOGGLE", "切换", ""), ("SOLO", "单独", ""), ("ALL", "全部", ""), ("NONE", "素体", "")], default="TOGGLE")

    def execute(self, ctx):
        P = parts()
        if self.mode == "ALL": [show(c, True) for c in P]
        elif self.mode == "NONE": [show(c, c["yx_step"] <= 1) for c in P]
        elif self.mode == "SOLO": [show(c, c.name == self.name) for c in P]
        else: c = bpy.data.collections[self.name]; show(c, not is_on(c))
        refresh(ctx); return {"FINISHED"}


class YX_PT_parts(bpy.types.Panel):
    bl_idname = "YX_PT_parts"; bl_label = "银星 部件"; bl_space_type = "VIEW_3D"; bl_region_type = "UI"; bl_category = "银星"

    def draw(self, ctx):
        l = self.layout; s = ctx.scene; l.prop(s, "yx_step", slider=True); r = l.row(align=True); r.operator("yx.part", text="全部穿上").mode = "ALL"; r.operator("yx.part", text="只留素体").mode = "NONE"; b = l.box()
        for c in parts():
            r = b.row(align=True); o = r.operator("yx.part", text=c.name[3:], icon="HIDE_OFF" if is_on(c) else "HIDE_ON", depress=is_on(c)); o.name = c.name; o.mode = "TOGGLE"; o = r.operator("yx.part", text="", icon="SOLO_ON"); o.name = c.name; o.mode = "SOLO"
        l.prop(s, "yx_clay", toggle=True); l.prop(s, "yx_wire", toggle=True); l.prop(s, "yx_line", toggle=True)


C = (YX_OT_part, YX_PT_parts)


def register():
    for c in C:
        try: bpy.utils.unregister_class(getattr(bpy.types, c.bl_idname) if hasattr(bpy.types, c.bl_idname) else c)
        except Exception: pass
        bpy.utils.register_class(c)
    S = bpy.types.Scene; S.yx_step = bpy.props.IntProperty(name="穿到第几件", min=0, max=11, default=11, update=on_step); S.yx_clay = bpy.props.BoolProperty(name="素模材质", update=on_clay); S.yx_wire = bpy.props.BoolProperty(name="显示布线", update=on_wire); S.yx_line = bpy.props.BoolProperty(name="描边", default=True, update=on_line)


def unregister():
    for c in C: bpy.utils.unregister_class(c)


if __name__ == "__main__": register()
