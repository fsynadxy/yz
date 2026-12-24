# 银星 部件面板  (3D 视图右侧 N 面板 > 银星)
# 从只穿内衣的底模开始，逐件穿上 / 取下，检查素体和每一层的内部建模。打开文件时若没有自动出现：在文本编辑器里打开本文件，点"运行脚本"。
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
    """The driver of scene["yx_open"] follows the collections: baked shade of missing parts goes away."""
    ctx.scene.update_tag(); ctx.view_layer.update()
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
    name: bpy.props.StringProperty(); mode: bpy.props.EnumProperty(items=[("TOGGLE", "切换", ""), ("SOLO", "单独", ""), ("ALL", "全部", ""), ("NONE", "底模", "")], default="TOGGLE")

    def execute(self, ctx):
        P = parts()
        if self.mode == "ALL": [show(c, True) for c in P]
        elif self.mode == "NONE": [show(c, c["yx_step"] == 0) for c in P]
        elif self.mode == "SOLO": [show(c, c.name == self.name) for c in P]
        else: c = bpy.data.collections[self.name]; show(c, not is_on(c))
        refresh(ctx); return {"FINISHED"}


class YX_PT_parts(bpy.types.Panel):
    bl_idname = "YX_PT_parts"; bl_label = "银星 部件"; bl_space_type = "VIEW_3D"; bl_region_type = "UI"; bl_category = "银星"

    def draw(self, ctx):
        l = self.layout; s = ctx.scene; l.prop(s, "yx_step", slider=True); r = l.row(align=True); r.operator("yx.part", text="全部穿上").mode = "ALL"; r.operator("yx.part", text="底模").mode = "NONE"; b = l.box()
        for c in parts():
            r = b.row(align=True); o = r.operator("yx.part", text=c.name[3:], icon="HIDE_OFF" if is_on(c) else "HIDE_ON", depress=is_on(c)); o.name = c.name; o.mode = "TOGGLE"; o = r.operator("yx.part", text="", icon="SOLO_ON"); o.name = c.name; o.mode = "SOLO"
        l.prop(s, "yx_clay", toggle=True); l.prop(s, "yx_wire", toggle=True); l.prop(s, "yx_line", toggle=True)


FACE = (("blink", "眨眼"), ("blinkLeft", "左眼闭"), ("blinkRight", "右眼闭"), ("happy", "微笑"), ("joy", "开心"), ("angry", "生气"), ("sad", "难过"), ("surprised", "惊讶"), ("relaxed", "放松"), ("aa", "啊"), ("ih", "衣"), ("ou", "乌"), ("ee", "诶"), ("oh", "哦"))


def on_face(self, ctx):
    for k in bpy.data.shape_keys:
        for n, _ in FACE:
            b = k.key_blocks.get(n)
            if b: b.value = getattr(self, "yx_f_" + n)


class YX_OT_face(bpy.types.Operator):
    bl_idname = "yx.face"; bl_label = "表情归零"; bl_description = "所有表情回到 0"

    def execute(self, ctx):
        for n, _ in FACE: setattr(ctx.scene, "yx_f_" + n, 0.0)
        return {"FINISHED"}


class YX_OT_clip(bpy.types.Operator):
    bl_idname = "yx.clip"; bl_label = "播放动作"; bl_description = "播放这段动作；静止 = 回到建模姿势"
    name: bpy.props.StringProperty()

    def execute(self, ctx):
        rig = bpy.data.objects.get("YX_Rig"); a = bpy.data.actions.get(self.name); ad = rig.animation_data_create(); ad.action = a; play = getattr(ctx.screen, "is_animation_playing", False)
        if a:
            ad.action_slot = a.slots[0]; ctx.scene.frame_start, ctx.scene.frame_end = int(a.frame_range[0]), int(a.frame_range[1]) - 1; ctx.scene.frame_set(1)
            if ctx.screen and not play: bpy.ops.screen.animation_play()
        else:
            if play: bpy.ops.screen.animation_cancel(restore_frame=False)
            for b in rig.pose.bones: b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)
        return {"FINISHED"}


class YX_PT_face(bpy.types.Panel):
    bl_idname = "YX_PT_face"; bl_label = "银星 动作与表情"; bl_space_type = "VIEW_3D"; bl_region_type = "UI"; bl_category = "银星"

    def draw(self, ctx):
        r = self.layout.row(align=True)
        for n in ("待机", "挥手", "行礼", "说话", "转身"): r.operator("yx.clip", text=n).name = n
        self.layout.operator("yx.clip", text="静止").name = ""; c = self.layout.column(align=True)
        for n, _ in FACE: c.prop(ctx.scene, "yx_f_" + n, slider=True)
        self.layout.operator("yx.face")


C = (YX_OT_part, YX_PT_parts, YX_OT_face, YX_OT_clip, YX_PT_face)


def register():
    for c in C:
        try: bpy.utils.unregister_class(getattr(bpy.types, c.bl_idname) if hasattr(bpy.types, c.bl_idname) else c)
        except Exception: pass
        bpy.utils.register_class(c)
    for n, t in FACE: setattr(bpy.types.Scene, "yx_f_" + n, bpy.props.FloatProperty(name=t, min=0, max=1, update=on_face))
    S = bpy.types.Scene; S.yx_step = bpy.props.IntProperty(name="穿到第几件", min=0, max=10, default=10, update=on_step); S.yx_clay = bpy.props.BoolProperty(name="素模材质", update=on_clay); S.yx_wire = bpy.props.BoolProperty(name="显示布线", update=on_wire); S.yx_line = bpy.props.BoolProperty(name="描边", default=True, update=on_line)


def unregister():
    for c in C: bpy.utils.unregister_class(c)


if __name__ == "__main__": register()
