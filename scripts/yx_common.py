# -*- coding: utf-8 -*-
"""银星 / Yinxing - shared helpers (scene, meshes, cameras, preview renders).

World space: 1 unit = 1 m, Z up, the character faces -Y, her left side is +X.
z = 0 is the ground under the boot toe, the hair top is at z = 1.70.
"""
import bpy, bmesh, math, os, time
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("YX_ROOT", os.path.dirname(HERE))              # repository
WORK = os.environ.get("YX_WORK", ROOT + "/_work")                     # caches, bakes and previews (not versioned)
REF = os.environ.get("YX_REF", ROOT + "/_ref/img")                    # images extracted from the art book, only for the comparison sheets
os.makedirs(WORK, exist_ok=True)

# ---------------------------------------------------------------- calibration
# A-sheet: 945 px between hair top and sole <-> 1.70 m
MM_A = 1.70 / 945.0          # m per px, full body sheets A01..A06
CHIN_Z = 1.4607              # world height of the chin
MM_H = 0.0002929             # m per px, 1254 px head sheets (H01)
MM_F = 0.0005006             # m per px, face sheets (F01/F03)
MM_U = 1.70 / 981.0          # m per px, inner dress sheets U01..U03
MM_M = 0.002183              # m per px, the nude mannequin supplied by the user
LIFT = 0.065                 # heel lift between the flat mannequin and the boots


# mesh density: 1 = review master, 2 = realtime (every second grid line, lighter sections)
LOD = int(os.environ.get("YX_LOD", "1"))


# ---------------------------------------------------------------- collections
def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (bpy.data.collections[parent] if parent else bpy.context.scene.collection).children.link(c)
    return c


def purge(prefix):
    """Remove every object (and its orphaned mesh) whose name starts with prefix."""
    for o in list(bpy.data.objects):
        if o.name.startswith(prefix):
            d = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if d is not None and getattr(d, "users", 1) == 0:
                try:
                    if isinstance(d, bpy.types.Mesh):
                        bpy.data.meshes.remove(d)
                    elif isinstance(d, bpy.types.Curve):
                        bpy.data.curves.remove(d)
                except Exception:
                    pass


def link(obj, collection):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll(collection).objects.link(obj)
    return obj


# ---------------------------------------------------------------- mesh building
def mesh_obj(name, verts, faces, uvs=None, collection=None, mat=None, smooth=True,
             normals=None, colors=None, mat_index=None, mats=None):
    """uvs: per-vertex (N,2) or per-loop (L,2). normals: per-vertex custom normals.
    colors: dict name -> per-vertex float or RGBA arrays."""
    old = bpy.data.objects.get(name)
    if old is not None:
        od = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if od is not None and od.users == 0 and isinstance(od, bpy.types.Mesh):
            bpy.data.meshes.remove(od)
    me = bpy.data.meshes.new(name)
    verts = np.asarray(verts, dtype=float)
    if isinstance(faces, np.ndarray):
        faces = faces.tolist()
    me.from_pydata(verts.tolist(), [], faces)
    me.update()
    if uvs is not None:
        uvs = np.asarray(uvs, dtype=np.float32)
        lay = me.uv_layers.new(name="UVMap")
        if len(uvs) == len(verts) and len(uvs) != len(me.loops):
            li = np.empty(len(me.loops), dtype=np.int32)
            me.loops.foreach_get("vertex_index", li)
            uvs = uvs[li]
        elif len(uvs) == len(verts):
            li = np.empty(len(me.loops), dtype=np.int32)
            me.loops.foreach_get("vertex_index", li)
            uvs = uvs[li]
        lay.data.foreach_set("uv", uvs.ravel())
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), dtype=bool))
    if colors:
        for k, arr in colors.items():
            set_attr(me, k, arr)
    obj = bpy.data.objects.new(name, me)
    (coll(collection) if collection else bpy.context.scene.collection).objects.link(obj)
    if mats:
        for m in mats:
            me.materials.append(m)
        if mat_index is not None:
            me.polygons.foreach_set("material_index", np.asarray(mat_index, dtype=np.int32))
    elif mat is not None:
        me.materials.append(mat)
    if normals is not None:
        n = np.asarray(normals, dtype=float)
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        me.normals_split_custom_set_from_vertices(n.tolist())
    me.update()
    return obj


def set_attr(me, name, arr):
    arr = np.asarray(arr, dtype=np.float32)
    a = me.attributes.get(name)
    if a is not None:
        me.attributes.remove(a)
    if arr.ndim == 1:
        a = me.attributes.new(name, "FLOAT", "POINT")
        a.data.foreach_set("value", arr)
    elif arr.shape[1] == 3:
        a = me.attributes.new(name, "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", arr.ravel())
    else:
        a = me.attributes.new(name, "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", arr.ravel())


def get_co(me):
    v = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    return v.reshape(-1, 3)


def set_co(me, v):
    me.vertices.foreach_set("co", np.asarray(v, dtype=float).ravel())
    me.update()


def grid_faces(nu, nv, close_u=False, close_v=False, flip=False, offset=0):
    """Faces of a (nu x nv) vertex grid, index = i*nv + j."""
    f = []
    for i in range(nu if close_u else nu - 1):
        i2 = (i + 1) % nu
        for j in range(nv if close_v else nv - 1):
            j2 = (j + 1) % nv
            q = (i * nv + j, i2 * nv + j, i2 * nv + j2, i * nv + j2)
            f.append(tuple(offset + k for k in (q[::-1] if flip else q)))
    return f


# ---------------------------------------------------------------- maths
def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def unit(v, axis=-1):
    v = np.asarray(v, dtype=float)
    return v / np.maximum(np.linalg.norm(v, axis=axis, keepdims=True), 1e-12)


def spline(pts, n, tension=0.5, closed=False, param="centripetal"):
    """Resample control points with a cubic spline, uniform in arc length."""
    from scipy.interpolate import CubicSpline
    P = np.asarray(pts, dtype=float)
    if closed:
        P = np.vstack([P, P[:1]])
    d = np.linalg.norm(np.diff(P, axis=0), axis=1)
    d = np.maximum(d, 1e-9) ** (0.5 if param == "centripetal" else 1.0)
    t = np.concatenate([[0], np.cumsum(d)])
    if len(P) == 2:
        s = np.linspace(0, 1, n)[:, None]
        return P[0] * (1 - s) + P[1] * s
    cs = CubicSpline(t, P, bc_type="periodic" if closed else "natural")
    tt = np.linspace(0, t[-1], max(400, n * 12))
    Q = cs(tt)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
    s = np.linspace(0, L[-1], n + (1 if closed else 0))
    R = np.stack([np.interp(s, L, Q[:, k]) for k in range(P.shape[1])], 1)
    return R[:-1] if closed else R


def interp1(xs, ys, x, kind="pchip"):
    from scipy.interpolate import PchipInterpolator, CubicSpline
    xs = np.asarray(xs, float); ys = np.asarray(ys, float)
    o = np.argsort(xs)
    f = PchipInterpolator(xs[o], ys[o], axis=0, extrapolate=True) if kind == "pchip" else CubicSpline(xs[o], ys[o], axis=0)
    x = np.clip(np.asarray(x, float), xs.min(), xs.max())
    return f(x)


# ---------------------------------------------------------------- cameras
def camera(name, loc, target, ortho=None, lens=85, roll=0.0):
    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        coll("YX_Cameras").objects.link(cam)
    loc = Vector(loc); target = Vector(target)
    q = (target - loc).to_track_quat("-Z", "Y")
    cam.matrix_world = Matrix.Translation(loc) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, "Z")
    if ortho:
        cam.data.type = "ORTHO"; cam.data.ortho_scale = ortho
    else:
        cam.data.type = "PERSP"; cam.data.lens = lens
    cam.data.clip_start = 0.01; cam.data.clip_end = 50
    return cam


def view_cam(name, yaw, cx, cz, width, height, cy=0.0, pitch=0.0, roll=0.0, dist=6.0, persp=None):
    """Orthographic camera. yaw: 0 front, 90 = her left side towards the viewer, 180 back.
    (cx, cy, cz) is the point at the image centre, width/height the framed size in metres."""
    a = math.radians(yaw); p = math.radians(pitch)
    d = Vector((math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)))
    c = Vector((cx, cy, cz))
    if persp:
        dist = persp
        cam = camera(name, c + d * dist, c, lens=36.0 * dist / max(width, height), roll=math.radians(roll))
        cam.data.sensor_width = 36.0
        return cam
    return camera(name, c + d * dist, c, ortho=max(width, height), roll=math.radians(roll))


# ---------------------------------------------------------------- rendering
def setup_scene():
    s = bpy.context.scene
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.view_settings.exposure = 0; s.view_settings.gamma = 1
    s.display_settings.display_device = "sRGB"
    s.render.film_transparent = False
    if s.world is None:
        s.world = bpy.data.worlds.new("YX_World")
    w = s.world
    nt = w.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg is None:
        bg = nt.nodes.new("ShaderNodeBackground")
        out = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None) or nt.nodes.new("ShaderNodeOutputWorld")
        nt.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1
    s.unit_settings.system = "METRIC"
    return s


def render(cam, w, h, path, engine="CYCLES", samples=12, transparent=False):
    s = bpy.context.scene
    s.camera = cam
    s.render.resolution_x = int(w); s.render.resolution_y = int(h); s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.render.film_transparent = transparent
    s.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    s.render.filepath = path
    s.render.engine = engine
    if engine == "CYCLES":
        c = s.cycles
        c.device = "CPU"; c.samples = samples; c.use_adaptive_sampling = False
        c.use_denoising = False
        c.max_bounces = 0; c.diffuse_bounces = 0; c.glossy_bounces = 0
        c.transmission_bounces = 0; c.volume_bounces = 0; c.transparent_max_bounces = 24
        c.pixel_filter_type = "BLACKMAN_HARRIS"; c.filter_width = 1.5
        s.render.use_persistent_data = False
    elif engine == "BLENDER_EEVEE":
        s.eevee.taa_render_samples = samples
    elif engine == "BLENDER_WORKBENCH":
        sh = s.display.shading
        sh.light = "STUDIO"; sh.color_type = "SINGLE"; sh.single_color = (0.86, 0.85, 0.88)
        sh.show_cavity = True; sh.cavity_type = "BOTH"
        sh.show_shadows = False
        s.display.render_aa = "8"
    t = time.time()
    bpy.ops.render.render(write_still=True)
    return time.time() - t
