"""一只空的 CD 盒，照真尺寸一块块搭出来，从正上方渲。make.py 会叫 Blender 跑它：

    blender -b --factory-startup -P scene.py -- <front|back|spine> <white|black> <出到哪个 .npy>

盒子里外的纸和底下的地都换成全白、全黑，各渲一次；两张一比，就知道塑料透过去剩多少、自己反出来多少光。
没有外来的模型和贴图，形状、料子、灯都写在这里。在 Blender 5.2 上测过。
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

VIEW, GROUND_IS, OUT = sys.argv[sys.argv.index("--") + 1:]
PPM = 12                                 # 每毫米几个像素
SAMPLES = 160
MARGIN = 8.                              # 四边留几毫米，给影子
U = .01                                  # 场景里一毫米有多长
W, H, D = 142., 125., 10.4               # 盒子：宽、高、厚（毫米），合页在左
T = 1.15                                 # 塑料多厚
STRIP = 12.6                             # 左边合页那一条多宽


# ---- 场景 ----

def use_gpu():
    """有显卡就用上；没有就用处理器，慢一些。"""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            return True
    return False


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
cy = sc.cycles
cy.device = "GPU" if use_gpu() else "CPU"
cy.samples = SAMPLES
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces, cy.transmission_bounces, cy.transparent_max_bounces, cy.glossy_bounces = 24, 20, 24, 10
cy.caustics_reflective = cy.caustics_refractive = False
cy.sample_clamp_indirect = 6
sc.view_settings.view_transform = "Standard"
root = bpy.data.objects.new("root", None)
sc.collection.objects.link(root)


# ---- 料子 ----

def clear_plastic(name, rough=.012, ior=1.59, tint=(.985, .99, .992)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree
    b, o = n.nodes["Principled BSDF"], n.nodes["Material Output"]
    b.inputs["Base Color"].default_value = (*tint, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["IOR"].default_value = ior
    b.inputs["Transmission Weight"].default_value = 1
    # 影子穿过去：透明的东西不挡灯
    lp, tr, mx = (n.nodes.new(k) for k in ("ShaderNodeLightPath", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader"))
    tr.inputs[0].default_value = (.965, .97, .972, 1)
    n.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0])
    n.links.new(b.outputs[0], mx.inputs[1])
    n.links.new(tr.outputs[0], mx.inputs[2])
    n.links.new(mx.outputs[0], o.inputs[0])
    return m


def flat(name, v):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (v, v, v, 1)
    b.inputs["Roughness"].default_value = .85
    b.inputs["Specular IOR Level"].default_value = 0
    return m


PLASTIC = clear_plastic("plastic")
PAPER = flat("paper", 1. if GROUND_IS == "white" else 0.)
GROUND = flat("ground", 1. if GROUND_IS == "white" else 0.)


# ---- 形状 ----

def finish(name, bm, mat):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    me.materials.append(mat)
    ob.parent = root
    return ob


def solid(name, outline, z0, z1, mat, bevel=.22, segments=3):
    """一圈轮廓（毫米）拉起来，从 z0 到 z1，棱倒圆。"""
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x * U, y * U, z0 * U)) for x, y in outline])
    top = [v for v in bmesh.ops.extrude_face_region(bm, geom=[face])["geom"] if isinstance(v, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top, vec=(0, 0, (z1 - z0) * U))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel * U, segments=segments, profile=.5, affect="EDGES", clamp_overlap=True)
    ob = finish(name, bm, mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.modifiers.new("wn", "WEIGHTED_NORMAL").keep_sharp = False
    return ob


def block(name, x0, y0, z0, x1, y1, z1, mat=PLASTIC, bevel=.22):
    return solid(name, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1, mat, bevel)


def ribs(x0, x1, y0, y1, z0, z1, pitch, deep):
    """一条矮台，上面一道道细棱。"""
    n, steps = int((x1 - x0) / pitch), 8
    side = [(x0, z0)]
    for i in range(n * steps + 1):
        side.append((x0 + (x1 - x0) * i / (n * steps), z1 - deep + deep * (.5 + .5 * math.cos(2 * math.pi * i / steps + math.pi))))
    side.append((x1, z0))
    bm = bmesh.new()
    a, b = ([bm.verts.new((x * U, y * U, z * U)) for x, z in side] for y in (y0, y1))
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(len(side)):
        j = (i + 1) % len(side)
        bm.faces.new((a[i], b[i], b[j], a[j]))
    for p in finish("ribs", bm, PLASTIC).data.polygons:
        p.use_smooth = len(p.vertices) == 4 and abs(p.normal.z) > .2


def half_moon(cx, cy, r, turn):
    """盖子里头卡小册子的半月。"""
    pts = []
    for i in range(21):
        t = math.pi * i / 20
        x, y = r * math.cos(t), r * .62 * math.sin(t)
        pts.append((cx + x * math.cos(turn) - y * math.sin(turn), cy + x * math.sin(turn) + y * math.cos(turn)))
    solid("tab", pts, D - T - 1.7, D - T - .75, PLASTIC, .12)


# 底壳：背板，左右两道墙，左墙就是脊
block("back", .15, 1.5, 0, W - .15, H - 1.5, T)
block("wall-left", .15, 5.4, T + .02, .15 + T, H - 5.4, D - .35)
block("wall-right", W - .15 - T, 1.8, T + .02, W - .15, H - 1.8, D - 1.5)
# 盖子：面板从合页那一条右边开始，上下两道墙
block("lid", STRIP + .1, 0, D - T, W, H, D, bevel=.3)
for name, y0, y1 in (("arm-bottom", 0, T), ("arm-top", H - T, H)):
    block(name, STRIP + .1, y0, 1.6, W, y1, D - T - .02)
# 合页的耳朵，上面三道棱。从背面看过去只剩边上那一窄条，别伸进纸里
EAR = 1.42 if VIEW == "back" else 5.
for name, y0 in (("ear-bottom", 0), ("ear-top", H - EAR)):
    block(name, 0, y0, 0, STRIP - .2, y0 + EAR, D, bevel=.3 if VIEW == "back" else .5)
    for k in ((1.35, 2.45, 3.55) if VIEW == "front" else ()):
        block(f"{name}-{k}", 1.2, y0 + k - .16, D, STRIP - 1.4, y0 + k + .16, D + .22, bevel=.1)
# 托盘：露在左边的那一条有细棱，右边一整块在小册子底下
block("tray-foot", 1.75, 5.6, T + .5, STRIP - .1, H - 5.6, T + 1.6, bevel=.2)
ribs(1.75, 4.95, 5.6, H - 5.6, D - 2.4, D - .45, .64, .34)
ribs(9.3, STRIP - .1, 5.6, H - 5.6, D - 2.4, D - .45, .64, .34)
block("tray-top", 4.97, 5.6, D - 2.2, 9.28, H - 5.6, D - .62, bevel=.2)
block("tray", STRIP + .2, 2.2, T + .5, W - 2.4, H - 2.2, T + 1.7, bevel=.3)
for x in (46., 106.):
    half_moon(x, T, 6.2, 0)
    half_moon(x, H - T, 6.2, math.pi)
for y in (30., 95.):                     # 右边拇指抠的两处
    block(f"nib-{y}", W - T - 1.35, y - 3.6, D - T - 1.6, W - T - .2, y + 3.6, D - T - .02, bevel=.3)
# 纸：小册子；托盘纸在最底下，左右各折起来一截，左边那截就是脊；当中挡一块，不让光从碟片的位置漏过来
block("booklet", 16., 2.5, D - T - .34, 136., 122.5, D - T - .06, PAPER, 0)
block("inlay", 1.42, 3.4, T + .06, W - 1.42, H - 3.4, T + .24, PAPER, 0)
block("fold-left", 1.36, 5.5, T + .06, 1.56, H - 5.5, D - .5, PAPER, 0)
block("fold-right", W - 1.56, 3.4, T + .06, W - 1.36, H - 3.4, D - 1.8, PAPER, 0)
block("disc", 20, 4, T + 1.8, 134, H - 4, T + 2., PAPER, 0)


# ---- 摆好 ----

centre = Matrix.Translation(Vector((-W / 2 * U, -H / 2 * U, 0)))
quarter = lambda axis, n: Matrix.Rotation(math.pi / 2 * n, 4, axis)
if VIEW == "front":
    root.matrix_world, w, h, top, ground = centre, W, H, D, -.0002
elif VIEW == "back":                     # 左右翻过来
    root.matrix_world, w, h, top, ground = Matrix.Translation(Vector((0, 0, D * U))) @ quarter("Y", 2) @ centre, W, H, D, -.0002
else:                                    # 脊朝上、横躺，盒顶朝左；盒身往下伸，地面取在一个盒厚那么深
    root.matrix_world = (Matrix.Translation(Vector((0, 0, W * U))) @ quarter("Z", 1) @ quarter("Y", 1)
                         @ Matrix.Translation(Vector((0, -H / 2 * U, -D / 2 * U))))
    w, h, top, ground = H, D, W, (W - D) * U
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, ground))
bpy.context.object.data.materials.append(GROUND)


# ---- 灯 ----

s = max(w, h) * U / .2


def lamp(name, at, size, energy, tall=None):
    l = bpy.data.lights.new(name, "AREA")
    l.energy, l.size = energy, size
    if tall:
        l.shape, l.size_y = "RECTANGLE", tall
    o = bpy.data.objects.new(name, l)
    base = Vector((0, 0, top * U))
    o.location = Vector(at) + base
    o.rotation_euler = (base - o.location).to_track_quat("-Z", "Y").to_euler()
    o.visible_glossy = o.visible_transmission = False
    sc.collection.objects.link(o)


lamp("key", (-.42 * s, .50 * s, .95 * s), .95 * s, 17 * s * s, .7 * s)
lamp("fill", (.5 * s, -.4 * s, .7 * s), .9 * s, 3 * s * s)


def ramp(nodes, stops, tint=1.):
    r = nodes.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    for i, (at, v) in enumerate(stops):
        el = e[i] if i < len(e) else e.new(at)
        el.position, el.color = at, (v, v, v * tint, 1)
    return r


# 四周：漫反射看见一片匀的亮；光滑的面看见一段一段深浅，边和棱才有东西可照
sc.world = world = bpy.data.worlds.new("world")
world.use_nodes = True
n = world.node_tree
n.nodes.clear()
even, banded = n.nodes.new("ShaderNodeBackground"), n.nodes.new("ShaderNodeBackground")
even.inputs[0].default_value, even.inputs[1].default_value = (.96, .97, 1, 1), .62
banded.inputs[1].default_value = 1.15
sep, span = n.nodes.new("ShaderNodeSeparateXYZ"), n.nodes.new("ShaderNodeMapRange")
span.inputs["From Min"].default_value, span.inputs["From Max"].default_value = -1, 1
bands = ramp(n.nodes, [(0, .55), (.48, .60), (.52, 1.35), (.62, 1.25), (.655, .10), (.70, .08), (.735, 1.15), (.86, .95), (.93, .10), (1, .04)], 1.01)
mix = n.nodes.new("ShaderNodeMixShader")
n.links.new(n.nodes.new("ShaderNodeTexCoord").outputs["Generated"], sep.inputs[0])
n.links.new(sep.outputs["Z"], span.inputs[0])
n.links.new(span.outputs[0], bands.inputs[0])
n.links.new(bands.outputs[0], banded.inputs[0])
n.links.new(n.nodes.new("ShaderNodeLightPath").outputs["Is Diffuse Ray"], mix.inputs[0])
n.links.new(banded.outputs[0], mix.inputs[1])
n.links.new(even.outputs[0], mix.inputs[2])
n.links.new(mix.outputs[0], n.nodes.new("ShaderNodeOutputWorld").inputs[0])

# 头顶一块只给反光看的板，上面两道斜的光带：平的盖子照见的就是它
big = max(w, h) * U
bpy.ops.mesh.primitive_plane_add(size=big * 3, location=(0, 0, top * U + .5 * s), rotation=(math.pi, 0, 0))
board = bpy.context.object
for k in ("visible_camera", "visible_diffuse", "visible_shadow", "visible_volume_scatter", "visible_transmission"):
    setattr(board, k, False)
m = bpy.data.materials.new("band")
m.use_nodes = True
n = m.node_tree
n.nodes.clear()
along, span, glow = n.nodes.new("ShaderNodeVectorMath"), n.nodes.new("ShaderNodeMapRange"), n.nodes.new("ShaderNodeEmission")
along.operation = "DOT_PRODUCT"
along.inputs[1].default_value = (math.cos(math.radians(-26)), -math.sin(math.radians(-26)), 0)
span.inputs["From Min"].default_value, span.inputs["From Max"].default_value = -.75 * big, .75 * big
bands = ramp(n.nodes, [(0, .05), (.30, .06), (.40, .62), (.455, .50), (.53, .06), (.70, .05), (.715, .34), (.73, .05), (1, .05)])
bands.color_ramp.interpolation = "EASE"
glow.inputs[1].default_value = 1.15
n.links.new(n.nodes.new("ShaderNodeTexCoord").outputs["Object"], along.inputs[0])
n.links.new(along.outputs["Value"], span.inputs[0])
n.links.new(span.outputs[0], bands.inputs[0])
n.links.new(bands.outputs[0], glow.inputs[0])
n.links.new(glow.outputs[0], n.nodes.new("ShaderNodeOutputMaterial").inputs[0])
board.data.materials.append(m)


# ---- 出图 ----

cam = bpy.data.cameras.new("cam")
cam.type = "ORTHO"
cam.ortho_scale = (max(w, h) + 2 * MARGIN) * U
cam.clip_start, cam.clip_end = .001, 50
sc.camera = bpy.data.objects.new("cam", cam)
sc.camera.location = (0, 0, 10)
sc.collection.objects.link(sc.camera)
sc.render.resolution_x, sc.render.resolution_y = round((w + 2 * MARGIN) * PPM), round((h + 2 * MARGIN) * PPM)
sc.render.image_settings.file_format = "OPEN_EXR"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.color_depth = "32"
sc.render.filepath = path = os.path.abspath(OUT) + ".exr"
bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(path)
im.colorspace_settings.name = "Non-Color"
a = np.empty(im.size[0] * im.size[1] * im.channels, np.float32)
im.pixels.foreach_get(a)
np.save(OUT, a.reshape(im.size[1], im.size[0], im.channels)[::-1, :, :3])
os.remove(path)
print("OK", VIEW, GROUND_IS, flush=True)
