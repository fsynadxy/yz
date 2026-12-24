# -*- coding: utf-8 -*-
"""银星 - master build, run inside Blender (through the Blender MCP bridge).

    bmcp exec scripts/yx_assemble.py [lod1|lod2] head body dress boots trim hair      (any subset, in this order)
    bmcp exec scripts/yx_assemble.py [lod1|lod2] acc                                  (ornaments are seated on the finished hair)
    scripts/bake.sh                                                                   (occlusion, fringe and skirt shadows)
    bmcp exec scripts/yx_finish.py                                                    (collections, cameras, save)"""
import sys, importlib, time, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if "lod2" in sys.argv: os.environ["YX_LOD"] = "2"
elif "lod1" in sys.argv: os.environ["YX_LOD"] = "1"
import yx_common; importlib.reload(yx_common)
from yx_common import *
import yx_mat; importlib.reload(yx_mat)
import yx_geo; importlib.reload(yx_geo)

S_W, D_W = "#E5DCE5", "#C9BDCC"             # shade / deep multipliers for white cloth


CL = dict(ao_strength=.80, th=.50, soft=.13, dth=.24, dsoft=.14, wash=1.0)


def tex_or(name, col, shade, deep, tex=None, **k):
    if name.startswith(("Cloth", "Boot", "Petal")): k = {**CL, **k}
    if tex and os.path.exists(yx_mat.TEX + "/" + tex): k["tex"] = tex
    return yx_mat.toon("YX_M_" + name, base=col, shade=shade, deep=deep, **k)


def materials():
    MT = yx_mat; MT.scene_light(); M = {}
    M["white"] = tex_or("ClothWhite", "#FAF4F8", S_W, D_W, "T_YX_Cloth_White.png"); M["bodice"] = tex_or("ClothBodice", "#FAF4F8", S_W, D_W, "T_YX_Bodice.png"); M["collar"] = tex_or("ClothCollar", "#FAF4F8", S_W, D_W, "T_YX_Collar.png")
    M["skirt"] = tex_or("ClothSkirt", "#FAF4F8", S_W, D_W, "T_YX_Skirt.png"); M["sleeve"] = tex_or("ClothSleeve", "#FAF4F8", S_W, D_W, "T_YX_Sleeve.png"); M["train"] = tex_or("ClothTrain", "#FAF4F8", S_W, D_W, "T_YX_Train.png")
    M["under"] = tex_or("Underwear", "#F6F1F6", S_W, D_W, None); M["under_trim"] = tex_or("UnderwearTrim", "#BDB2CC", "#D0C5D8", "#B3A6C0", None); M["white_in"] = tex_or("ClothWhiteInner", "#DFD5DF", "#D2C7D4", "#B5A8B8", None); M["skirt_in"] = tex_or("ClothSkirtInner", "#DED3DE", "#D0C4D2", "#B2A5B6", None); M["petti"] = tex_or("Petticoat", "#A79CB4", "#C9BED0", "#A397AE", None)
    M["nail"] = tex_or("Nail", "#F6D6DC", "#E9D2DC", "#D6B9C8", None, th=.30, soft=.12, dth=.12, ao_strength=.35, rim=.25, rim_color="#FFFFFF"); M["nail_light"] = MT.flat("YX_M_NailLight", "#FFF6F8")
    M["dark"] = tex_or("Lining", "#5E5669", "#B9AEC1", "#8F849A", "T_YX_Cloth_Dark.png"); M["ribbon"] = tex_or("Ribbon", "#524A5B", "#B4A8BE", "#877B92", "T_YX_Ribbon.png", rim=.35)
    M["leather"] = tex_or("Leather", "#4E4656", "#B0A3BA", "#877B92", None, rim=.45); M["edge"] = tex_or("ClothEdge", "#EFE6E4", "#D8CCD8", "#B9ABBA"); M["cream"] = tex_or("CreamBorder", "#EFE3D8", "#D6C8C8", "#B4A4A6")
    M["boot"] = tex_or("BootLeather", "#F8F1F5", "#E2D8E1", "#C6BAC9", "T_YX_Boot.png"); M["boot_in"] = tex_or("BootInner", "#D9CFDF", "#C6BBCF", "#A99DB5"); M["patent"] = MT.matcap("YX_M_Patent", "T_YX_MC_Black.png", ao=False)
    M["gold"] = MT.matcap("YX_M_Gold", "T_YX_MC_Gold.png"); M["gold2"] = MT.matcap("YX_M_GoldBorder", "T_YX_MC_Gold.png", tint="#FBF1E2"); M["silver"] = MT.matcap("YX_M_Silver", "T_YX_MC_Silver.png")
    M["steel"] = MT.matcap("YX_M_BlackSteel", "T_YX_MC_Black.png"); M["pearl"] = MT.matcap("YX_M_Pearl", "T_YX_MC_Pearl.png"); M["crystal"] = MT.matcap("YX_M_Crystal", "T_YX_MC_Crystal.png")
    M["hair"] = MT.hair_mat()
    M["petal"] = tex_or("Petal", "#F3EFF7", "#DAD3E3", "#BFB6CE", "T_YX_Petal.png", rim=.5)
    M["ol_cloth"] = MT.outline_mat("YX_M_Outline_Cloth", "#8E8299"); M["ol_dark"] = MT.outline_mat("YX_M_Outline_Dark", "#3A3342"); M["ol_gold"] = MT.outline_mat("YX_M_Outline_Gold", "#8B7768"); M["ol_skin"] = MT.outline_mat("YX_M_Outline_Skin", "#8C6F7D"); M["ol_hair"] = MT.outline_mat("YX_M_Outline_Hair", "#A79DBF")
    return M


def outline(objs, mat, th):
    for o in objs:
        if o is not None: yx_mat.add_outline(o, mat, th)


HEADSET = ("YX_Head", "YX_Eye", "YX_Iris", "YX_Lash", "YX_Brow", "YX_Teeth", "YX_Tongue", "YX_Hair")


def proportions(on):
    """Final head proportions (yx_shape). Off: back to the traced coordinates, in which the parts are built and fitted to each other."""
    import yx_shape; importlib.reload(yx_shape); O = np.array([0, 0, CHIN_Z])
    for o in [q for q in bpy.data.objects if q.type == "MESH" and q.name.startswith(HEADSET)]:
        a = o.data.attributes.get("co0"); n = len(o.data.vertices)
        if a is not None: V = np.empty(n * 3); a.data.foreach_get("vector", V); V = V.reshape(-1, 3)
        elif on: V = get_co(o.data)
        else: continue
        if on:
            if a is None: at = o.data.attributes.new("co0", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", V.ravel())
            V = yx_shape.warp((V - O) * 1e3, "YX_Hair" in o.name) * 1e-3 + O
        else: o.data.attributes.remove(o.data.attributes["co0"])
        o.data.vertices.foreach_set("co", V.ravel()); o.data.update()


def run(parts):
    setup_scene(); M = materials(); MT = yx_mat; t0 = time.time(); log = []
    if set(parts) & {"head", "hair"}: proportions(False)
    def tick(n): log.append(f"{n}:{time.time() - t0:.1f}s")
    if "head" in parts:
        import yx_head_surface, yx_head_topo, yx_head_uv, yx_head as HD
        for m in (yx_head_surface, yx_head_topo, yx_head_uv, HD): importlib.reload(m)
        for p in ("YX_Head", "YX_Eye", "YX_Iris", "YX_Lash", "YX_Brow", "YX_Teeth", "YX_Tongue"): purge(p)
        o, mi, info = HD.build_head(); HD.build_eyes(); HD.build_lashes(); HD.build_mouth_parts(); F = MT.assign_face(); me = o.data; me.materials.clear()
        for k in ("skin", "skin", "ol_skin", "ol_none", "mouth", "ol_none"): me.materials.append(F[k])            # the contour shell uses slot + 2: 0 -> line, 1 and 4 -> nothing
        me.polygons.foreach_set("material_index", np.where(np.asarray(mi) == 1, 4, np.where(info["quiet"], 1, 0)).astype(np.int32)); set_attr(me, "AO", np.ones(len(me.vertices))); MT.add_outline(o, F["ol_skin"], .00045, vgroup="OL"); tick("head")
    if "body" in parts:
        import yx_body, yx_build_body; importlib.reload(yx_body); importlib.reload(yx_build_body); purge("YX_Body"); purge("YX_Hand"); o, nails = yx_build_body.build([M["nail"], M["nail_light"]])
        m = MT.toon("YX_M_Skin_Body", base="#FFFFFF", shade="#EADDE6", deep="#D8C6D4", th=.34, soft=.13, dth=.13, ao_strength=.40, rim=.10, rim_color="#FFF6F6", tex_open="T_YX_Skin_Body_base.png", vcol=None if os.path.exists(MT.TEX + "/T_YX_Skin_Body.png") else "Col", tex="T_YX_Skin_Body.png" if os.path.exists(MT.TEX + "/T_YX_Skin_Body.png") else None); o.data.materials.append(m); MT.add_outline(o, M["ol_skin"], .0006); MT.add_outline(nails, M["ol_skin"], .00022); tick("body")
    if "dress" in parts:
        import yx_dress as DR; importlib.reload(DR)
        for p in ("YX_Bodice", "YX_Belt", "YX_Skirt", "YX_Collar_", "YX_Sleeve", "YX_Train", "YX_Petti", "YX_Stream", "YX_Bow", "YX_Under"): purge(p)
        for n in ("YX_Collar",):
            if n in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[n])
        O = DR.build(M); np.savez_compressed(WORK + "/dress_surf.npz", **DR.SURF); dk = [o for o in O if o.name.startswith(("YX_Belt", "YX_Bow", "YX_TrainLining"))]
        outline([o for o in O if o not in dk], M["ol_cloth"], .0008); outline(dk, M["ol_dark"], .0006)
        import yx_build_body; importlib.reload(yx_build_body); yx_build_body.underwear(M); tick("dress")
    if "boots" in parts:
        import yx_boots as BT; importlib.reload(BT); purge("YX_Boot"); O, S = BT.build(M); np.savez_compressed(WORK + "/boot_surf.npz", **S); outline(O, M["ol_cloth"], .0007); import yx_build_body; yx_build_body.fit_feet(); tick("boots")
    if "trim" in parts:
        import yx_orn, yx_trim as TR; importlib.reload(yx_orn); importlib.reload(TR)
        for p in ("YX_CollarBand", "YX_Piping", "YX_Stars", "YX_Choker", "YX_BootStars"): purge(p)
        S = dict(np.load(WORK + "/dress_surf.npz")); O = TR.build(S, dict(np.load(WORK + "/boot_surf.npz")), M); outline([o for o in O if "Stars" in o.name], M["ol_gold"], .00035); outline([o for o in O if o.name in ("YX_Choker", "YX_CollarBand")], M["ol_dark"], .0004); tick("trim")
    if "acc" in parts:
        import yx_orn, yx_acc as AC; importlib.reload(yx_orn); importlib.reload(AC); purge("YX_Acc"); proportions(True); O = AC.build(M); tick("acc")          # seated on the hair in its final shape
    if "hair" in parts:
        import yx_hair as HR; importlib.reload(HR); purge("YX_Hair"); O = HR.build(M); tick("hair")
    hide_under_dress()
    if "export" in parts: log.append(str(export_scene()))
    if "ao" in parts:
        import_ao()
        for q in ("T_YX_Skin_Head.png", "T_YX_Skin_Body.png", "T_YX_Skin_Head_base.png", "T_YX_Skin_Body_base.png"):
            im = bpy.data.images.get(q)
            if im: im.reload()
        b = bpy.data.objects.get("YX_Body")
        if b and os.path.exists(MT.TEX + "/T_YX_Skin_Body.png"):
            MT.toon("YX_M_Skin_Body", base="#FFFFFF", shade="#EADDE6", deep="#D8C6D4", th=.34, soft=.13, dth=.13, ao_strength=.40, rim=.10, rim_color="#FFF6F6", tex_open="T_YX_Skin_Body_base.png", tex="T_YX_Skin_Body.png")
        tick("ao")
    return M, log


def hide_under_dress():
    """The body stays complete under every garment.  The vertex group only tells the occlusion bake which skin is covered by the outfit."""
    o = bpy.data.objects.get("YX_Body")
    if o is None: return
    m = o.modifiers.get("YX_HideCovered")
    if m: o.modifiers.remove(m)
    V = get_co(o.data); d = np.load(WORK + "/body_cache.npz"); w = d["warm"]
    if len(w) != len(V): return
    z = V[:, 2]; h = (z < .296) | ((z > .955) & (z < 1.285) & (w < .5)) | ((w >= .5) & (z > .985) & (z < 1.285)); g = o.vertex_groups.get("HiddenByOutfit") or o.vertex_groups.new(name="HiddenByOutfit"); g.remove(list(range(len(V)))); g.add([int(i) for i in np.where(h)[0]], 1.0, "REPLACE")
    if LOD == 1 and "YX_Smooth" not in o.modifiers: u = o.modifiers.new("YX_Smooth", "SUBSURF"); u.levels = u.render_levels = 1; u.use_limit_surface = False      # round silhouettes in the review build
    if LOD > 1 and "YX_Smooth" in o.modifiers: o.modifiers.remove(o.modifiers["YX_Smooth"])
    i = o.modifiers.find("YX_Smooth")
    if i > 0: o.modifiers.move(i, 0)


def export_scene(path=None):
    """Raw geometry of every YX_ mesh for the external occlusion bake."""
    path = path or WORK + "/scene.npz"; names, V, N, F, vr, fr, v0, f0 = [], [], [], [], [], [], 0, 0
    for o in sorted(bpy.data.objects, key=lambda q: q.name):
        if not o.name.startswith("YX_") or o.type != "MESH": continue
        me = o.data; me.calc_loop_triangles(); k = len(me.vertices); n = np.empty(k * 3, np.float32); me.vertices.foreach_get("normal", n); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t)
        if o.name == "YX_Body" and o.vertex_groups.get("HiddenByOutfit"):          # covered skin must not darken the boots
            gi = o.vertex_groups["HiddenByOutfit"].index; h = np.array([any(g.group == gi for g in v.groups) for v in me.vertices]); q = t.reshape(-1, 3); t = q[~h[q].any(1)].ravel()
        names.append(o.name); V.append(get_co(me).astype(np.float32)); N.append(n.reshape(-1, 3)); F.append(t.reshape(-1, 3) + v0); vr.append((v0, v0 + k)); fr.append((f0, f0 + len(t) // 3)); v0 += k; f0 += len(t) // 3
    b = bpy.data.objects.get("YX_Body"); me = b.data; tl = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tv = np.empty(len(tl), np.int32); me.loop_triangles.foreach_get("vertices", tv); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv)
    c = np.empty(len(me.vertices) * 4, np.float32); me.attributes["Col"].data.foreach_get("color", c); n = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("normal", n)
    np.savez(WORK + "/body_uv.npz", V=get_co(me), N=n.reshape(-1, 3), T=tv.reshape(-1, 3), UV=uv.reshape(-1, 2)[tl].reshape(-1, 3, 2), C=c.reshape(-1, 4))
    np.savez(path, names=np.array(names), V=np.concatenate(V), N=np.concatenate(N), F=np.concatenate(F), vr=np.array(vr), fr=np.array(fr)); return len(names), v0, f0


def hair_ao(me, a):
    """Baked occlusion of the hair, one calm value per ring: vertices that dive into a neighbour must not leave black dots."""
    n = len(a); g = lambda k, t: (lambda v: (me.attributes[k].data.foreach_get("value", v), v)[1])(np.empty(n, t)); lao, ring, st = g("LAO", np.float32), g("RING", np.int32), g("STRAND", np.int32)
    o = np.lexsort((-a, ring)); r = ring[o]; first = np.r_[0, np.flatnonzero(np.diff(r)) + 1]; rank = np.arange(n) - np.repeat(first, np.diff(np.r_[first, n])); m = rank < 3; k = ring.max() + 1
    v = np.bincount(r[m], a[o][m], k) / np.maximum(np.bincount(r[m], minlength=k), 1); sid = np.zeros(k, np.int32); sid[ring] = st; w = np.exp(-(np.arange(-6, 7) / 3.0) ** 2); w /= w.sum()
    cut = np.flatnonzero(np.diff(sid)) + 1
    for q in np.split(np.arange(k), cut):
        if len(q) > 6 and sid[q[0]] >= 0: v[q] = np.convolve(np.pad(v[q], 6, "edge"), w, "valid")
    return lao * np.clip(1.10 - (1 - (.80 * v[ring] + .20 * np.maximum(a, v[ring] - .35))) * .95, .30, 1)


def import_ao(path=None, scene=None):
    A = np.load(path or WORK + "/ao.npz")["ao"]; D = np.load(scene or WORK + "/scene.npz"); vr = D["vr"]
    for i, n in enumerate(D["names"]):
        o = bpy.data.objects.get(str(n))
        if o is None or len(o.data.vertices) != vr[i, 1] - vr[i, 0]: continue
        a = A[vr[i, 0]:vr[i, 1]].copy(); L = o.data.attributes.get("LAO")
        if L is not None: a = hair_ao(o.data, a)
        else: a = np.clip(1.10 - (1 - a) * 1.10, 0, 1)
        g = o.data.attributes.get("region")
        if g is not None: k = np.empty(len(a), np.float32); g.data.foreach_get("value", k); a[np.round(k) == 2] = 1.0          # inside of the lids: no baked shade next to the eye white
        if o.name.startswith("YX_Under"): a = .75 + .25 * a if o.name.endswith("Top") else np.ones_like(a)          # plain cloth, no contact shade
        set_attr(o.data, "AO", a)


def light_for(yaw):
    """Key light that stays up-left of the viewer, for turnarounds."""
    a = np.radians(yaw); v = np.array([-.38, -.80, .62]); c, s = np.cos(a), np.sin(a); yx_mat.scene_light((v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]))


def shot(name, yaw, cx, cz, w, h, res, samples=8, cy=0, pitch=0, roll=0, persp=None, light=True, engine="CYCLES"):
    if light: light_for(yaw)
    c = view_cam("YX_Preview", yaw, cx, cz, w, h, cy=cy, pitch=pitch, roll=roll, persp=persp); return render(c, int(res * w / h), res, f"{WORK}/{name}.png", engine, samples)


if __name__ == "__main__":
    P = sys.argv[1:] if len(sys.argv) > 1 else []
    M, log = run([p for p in P if not p.endswith(".py") and not p.startswith("lod")]); print(" ".join(log))
