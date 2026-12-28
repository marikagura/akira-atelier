"""一卷录像带、它的纸套和卡片：照真尺寸搭出来，从正上方渲。make.py 会叫 Blender 跑它：

    blender -b --factory-startup -P scene.py -- parts  <哪一样> <壳色> <看到哪 0–10> <出到哪个夹子>
    blender -b --factory-startup -P scene.py -- layers <哪一样> <壳色> <看到哪 0–10> <出到哪个 .npz>

哪一样：tape 带子正面，tape-spine 带子的脊，sleeve 纸套正面，sleeve-spine 纸套的脊，card 索引卡。
parts：整张渲一次，贴标签的地方放一张白纸；另把白纸上的受光和反光单独存下来，印的画就照这两样合进去。
layers：透明壳用。底下垫黑、垫白各渲一次，解成「乘」（底子透过它剩多少）和「加」（它自己的光）。

单位是米。没有外来的模型和贴图，形状、料子、灯都写在这里。在 Blender 5.2 上测过。
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

MM = 0.001
PPM = 12.0              # 每毫米几个像素
MARGIN = 6.0            # 四边留几毫米，给影子
SHADE_MAX = 4.0         # 受光存成 值 / SHADE_MAX
GLOSS_MAX = 1.0

# 八种壳色（线性 RGB）
TINTS = {
    'clear': (0.95, 0.965, 0.98),
    'ice': (0.82, 0.91, 1.0),
    'mist': (0.82, 0.83, 0.85),
    'rose': (1.0, 0.82, 0.85),
    'amber': (1.0, 0.72, 0.45),
    'sea': (0.78, 0.94, 0.86),
    'amethyst': (0.87, 0.82, 1.0),
    'wine': (0.90, 0.50, 0.56),
}

# 带子的尺寸（毫米）：长、深、厚；+y 是门，-y 是脊，+z 是贴面标签的那一面
L, D, T = 187.0, 103.0, 25.0
WALL = 1.6
REEL_X, REEL_Y = 47.0, 2.0
HUB_R, PACK_MAX = 13.0, 37.5
TAPE_W = 12.65
LABEL = (-40.0, 40.0, -21.5, 25.0)       # 面标签的凹槽
SPINE = (-74.0, 74.0, 2.5, 22.5)         # 脊标签的凹槽：x，和离底多高
DOOR = (-78.0, 78.0, 1.6, 23.4)
SCREWS = [(-83.5, -40.5), (83.5, -40.5), (-83.5, 41.0), (83.5, 41.0), (0.0, 44.0)]


def mm(v):
    return v * MM


def pack_r(frac):
    """带子卷了几成，那一卷多大。"""
    return math.sqrt(HUB_R ** 2 + max(0.0, min(1.0, frac)) * (PACK_MAX ** 2 - HUB_R ** 2))


# ---- 场景 ----

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    return sc


def use_gpu():
    """有显卡就用上；没有就用处理器，慢一些。"""
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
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


def setup_render(samples, transparent=True):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'GPU' if use_gpu() else 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 12
    sc.cycles.transmission_bounces = 12
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.blur_glossy = 0.5
    sc.render.film_transparent = transparent
    sc.render.resolution_percentage = 100
    # 印的东西要照原色：不用 AgX / Filmic 那种把高光压灰的曲线
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    return sc


def world_plain(color=(0.5, 0.5, 0.52), strength=0.16):
    """匀的环境光：正上方看下去时，平的透明面照见的是这一片匀的灰。"""
    wd = bpy.data.worlds.new("Wp")
    bpy.context.scene.world = wd
    wd.use_nodes = True
    bg = wd.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (*color, 1)
    bg.inputs['Strength'].default_value = strength
    return wd


def area_light(name, loc, target=(0, 0, 0), size=0.3, energy=30.0, color=(1, 1, 1), shape='DISK', size_y=None, spread=180):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.color = color
    ld.shape = shape
    ld.size = size
    if size_y is not None:
        ld.size_y = size_y
    ld.spread = math.radians(spread)
    ob = bpy.data.objects.new(name, ld)
    bpy.context.collection.objects.link(ob)
    ob.location = Vector(loc)
    look_at(ob, Vector(target))
    return ob


def look_at(ob, target, up=Vector((0, 0, 1))):
    d = (Vector(target) - ob.location).normalized()
    # -Z 朝向目标，Y 朝上
    if abs(d.dot(up)) > 0.999:
        up = Vector((0, 1, 0))
    rot = d.to_track_quat('-Z', 'Y')
    ob.rotation_euler = rot.to_euler()


def camera_ortho(name, loc, rot_euler_deg, scale):
    cd = bpy.data.cameras.new(name)
    cd.type = 'ORTHO'
    cd.ortho_scale = scale
    cd.clip_start = 0.001
    cd.clip_end = 10
    ob = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(ob)
    ob.location = Vector(loc)
    ob.rotation_euler = [math.radians(a) for a in rot_euler_deg]
    bpy.context.scene.camera = ob
    return ob


def shadow_catcher(z=0.0, size=2.0, loc=(0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(loc[0], loc[1], z))
    p = bpy.context.active_object
    p.name = "ShadowCatcher"
    p.is_shadow_catcher = True
    m = bpy.data.materials.new("catcher")
    m.use_nodes = True
    p.data.materials.append(m)
    return p


# ---- 料子 ----

def _principled(m):
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    return nt, bsdf


def mat_plastic(name, color=(0.012, 0.012, 0.013), rough=0.42, bump=0.15, bump_scale=900.0, spec=0.5, coat=0.0):
    """注塑的塑料：一层细的颗粒（磨砂纹），可以叠一层清漆。"""
    m = bpy.data.materials.new(name)
    nt, b = _principled(m)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.08
    if bump:
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = bump_scale
        nz.inputs['Detail'].default_value = 2.0
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.00004
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_clear(name, tint=(1, 1, 1), rough=0.02, ior=1.52, absorb=None, density=0.0):
    """透明塑料 / 玻璃：真折射；absorb 给了就按厚度着色（有色透明壳）。"""
    m = bpy.data.materials.new(name)
    nt, b = _principled(m)
    b.inputs['Base Color'].default_value = (*tint, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['IOR'].default_value = ior
    b.inputs['Transmission Weight'].default_value = 1.0
    # 影子穿过去：透明的东西不挡灯（不然膜下的封套、窗里的带卷、透明壳里的东西全在影子里，Cycles 不算焦散）
    out0 = nt.nodes.get('Material Output')
    lp = nt.nodes.new('ShaderNodeLightPath')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    tr.inputs['Color'].default_value = (*[min(1.0, 0.15 + 0.85 * c) for c in tint], 1)
    mixs = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Shadow Ray'], mixs.inputs['Fac'])
    nt.links.new(b.outputs['BSDF'], mixs.inputs[1])
    nt.links.new(tr.outputs['BSDF'], mixs.inputs[2])
    nt.links.new(mixs.outputs['Shader'], out0.inputs['Surface'])
    if absorb is not None and density > 0:
        out = nt.nodes.get('Material Output')
        va = nt.nodes.new('ShaderNodeVolumeAbsorption')
        va.inputs['Color'].default_value = (*absorb, 1)
        va.inputs['Density'].default_value = density
        nt.links.new(va.outputs['Volume'], out.inputs['Volume'])
    return m


def mat_metal(name, color=(0.62, 0.62, 0.64), rough=0.28):
    m = bpy.data.materials.new(name)
    nt, b = _principled(m)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = rough
    return m


def mat_tape(name="tape"):
    """卷着的磁带：平的，一圈一圈极细；光从圆心放射出去，跟唱片一样。"""
    m = bpy.data.materials.new(name)
    nt, b = _principled(m)
    b.inputs['Base Color'].default_value = (0.030, 0.021, 0.016, 1)
    b.inputs['Roughness'].default_value = 0.36
    b.inputs['Specular IOR Level'].default_value = 0.75
    b.inputs['Anisotropic'].default_value = 0.88
    b.inputs['Anisotropic Rotation'].default_value = 0.25
    tg = nt.nodes.new('ShaderNodeTangent'); tg.direction_type = 'RADIAL'; tg.axis = 'Z'
    nt.links.new(tg.outputs[0], b.inputs['Tangent'])
    # 一圈一圈：半径上的细纹，有深有浅
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    cx = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(sep.outputs['X'], cx.inputs['X']); nt.links.new(sep.outputs['Y'], cx.inputs['Y'])
    ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(cx.outputs[0], ln.inputs[0])
    rr = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(ln.outputs['Value'], rr.inputs['X'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1500.0; nz.inputs['Detail'].default_value = 5.0; nz.inputs['Roughness'].default_value = 0.72
    nt.links.new(rr.outputs[0], nz.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position, e[0].color = 0.30, (0.014, 0.0095, 0.0075, 1); e[1].position, e[1].color = 0.72, (0.060, 0.043, 0.034, 1)
    nt.links.new(nz.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.18; bp.inputs['Distance'].default_value = 0.00006
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_image(name, image, rough=0.55, coat=0.0, bump=0.0, bump_scale=600.0):
    """印刷品：一张图贴上去。coat = 覆膜的亮；bump = 纸的纤维。"""
    m = bpy.data.materials.new(name)
    nt, b = _principled(m)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = image
    tex.interpolation = 'Cubic'
    tex.extension = 'EXTEND'
    nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.06
    if bump:
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = bump_scale
        nz.inputs['Detail'].default_value = 4.0
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.00003
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


# ---- 形状 ----

AXES = ['+x', '-x', '+y', '-y', '+z', '-z']


def _dominant(n):
    ax = max(range(3), key=lambda i: abs(n[i]))
    return ('+' if n[ax] >= 0 else '-') + 'xyz'[ax]


def _uv_for(axis, co, mn, mx):
    dx, dy, dz = (mx[i] - mn[i] for i in range(3))
    x, y, z = co
    if axis == '+z':
        return ((x - mn[0]) / dx, (y - mn[1]) / dy)
    if axis == '-z':
        return ((mx[0] - x) / dx, (y - mn[1]) / dy)
    if axis == '-y':
        return ((x - mn[0]) / dx, (z - mn[2]) / dz)
    if axis == '+y':
        return ((mx[0] - x) / dx, (z - mn[2]) / dz)
    if axis == '+x':
        return ((y - mn[1]) / dy, (z - mn[2]) / dz)
    if axis == '-x':
        return ((mx[1] - y) / dy, (z - mn[2]) / dz)


def box(name, dims, bevel=0.0008, segments=4, mats=None, default=None, loc=(0, 0, 0), uv_override=None):
    """倒角盒子；每一面一种材质、各自 0–1 的 UV（从外面看字是正的）：
       +z 顶（俯看，上 = +y）；-y 前（正看，上 = +z）；+y 后；±x 两头。倒角那一圈跟着它最近的那一面。"""
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * dims[0], v.co.y * dims[1], v.co.z * dims[2]))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=bevel, segments=segments,
                        profile=0.5, affect='EDGES', clamp_overlap=True)
    mats = mats or {}
    slot = {}
    order = []
    for ax in AXES:
        m = mats.get(ax, default)
        if m is None:
            continue
        if m.name not in slot:
            slot[m.name] = len(order)
            order.append(m)
    for m in order:
        me.materials.append(m)
    uv = bm.loops.layers.uv.new("UVMap")
    mn = [-d / 2 for d in dims]
    mx = [d / 2 for d in dims]
    bm.normal_update()
    for f in bm.faces:
        ax = _dominant(f.normal)
        m = mats.get(ax, default)
        if m is not None:
            f.material_index = slot[m.name]
        for l in f.loops:
            l[uv].uv = _uv_for(ax, l.vert.co, mn, mx)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob.location = Vector(loc)
    return ob


def plane(name, w, h, mat, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    """平面，UV 0–1，法线朝 +z（再按 rot 转）。"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new((x * w / 2, y * h / 2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new("UVMap")
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l[uv].uv = c
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    ob.location = Vector(loc)
    ob.rotation_euler = [math.radians(a) for a in rot_deg]
    return ob


def cylinder(name, r, h, mat, loc=(0, 0, 0), verts=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.modifiers.new("ws", 'WEIGHTED_NORMAL')
    return ob


def ring(name, r_out, r_in, h, mat, loc=(0, 0, 0), verts=128):
    """空心圆柱（卷着的磁带那一圈、齿轮外圈）。"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    top_o, top_i, bot_o, bot_i = [], [], [], []
    for i in range(verts):
        a = 2 * math.pi * i / verts
        c, s = math.cos(a), math.sin(a)
        top_o.append(bm.verts.new((r_out * c, r_out * s, h / 2)))
        top_i.append(bm.verts.new((r_in * c, r_in * s, h / 2)))
        bot_o.append(bm.verts.new((r_out * c, r_out * s, -h / 2)))
        bot_i.append(bm.verts.new((r_in * c, r_in * s, -h / 2)))
    for i in range(verts):
        j = (i + 1) % verts
        bm.faces.new((top_o[i], top_o[j], top_i[j], top_i[i]))
        bm.faces.new((bot_o[j], bot_o[i], bot_i[i], bot_i[j]))
        bm.faces.new((bot_o[i], bot_o[j], top_o[j], top_o[i]))
        bm.faces.new((top_i[i], top_i[j], bot_i[j], bot_i[i]))
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    ob.location = Vector(loc)
    return ob


def cutter(name, x0, x1, y0, y1, z0, z1):
    """切凹槽、切缝用的一块（毫米）。"""
    ob = box(name, (mm(x1 - x0), mm(y1 - y0), mm(z1 - z0)), bevel=0.0)
    ob.location = Vector((mm((x0 + x1) / 2), mm((y0 + y1) / 2), mm((z0 + z1) / 2)))
    return ob


def boolean_cut(target, cutter):
    md = target.modifiers.new("cut_" + cutter.name, 'BOOLEAN')
    md.operation = 'DIFFERENCE'
    md.object = cutter
    md.solver = 'EXACT'
    cutter.hide_render = True
    cutter.hide_viewport = True


def bake(ob):
    """把修改器（布尔、倒角）烘进网格，删掉用过的刀。东西挪动以前要烘，不然刀留在原地。"""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    cutters = [m.object for m in ob.modifiers if m.type == 'BOOLEAN' and m.object]
    ob.modifiers.clear()
    old = ob.data
    ob.data = me
    for p in me.polygons:
        p.use_smooth = True
    # 平的面照平的算：按角度分出硬边（不然烘出来的大多边形会糊出一片片三角的光）
    try:
        me.set_sharp_from_angle(angle=math.radians(32))
    except Exception:
        pass
    for c in cutters:
        if c.name in bpy.data.objects:
            bpy.data.objects.remove(c, do_unlink=True)
    return ob


def parent_all(name, objs):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    for o in objs:
        o.parent = e
    return e


# ---- 带子和纸套 ----

def cassette(name, tint, face_label, spine_label, progress=0.5):
    """一卷带子，居中在原点（z 从 -T/2 到 T/2），顶面朝 +z、门朝 +y。返回父物体。"""
    objs = []
    # 有色透明的壳：真折射，颜色照厚度深浅
    shell_m = mat_clear("shell_clear", tint=tint, rough=0.035, ior=1.52, absorb=tint, density=6.0)
    # 壳：外盒减内盒，空心
    outer = box(name + "_shell", (mm(L), mm(D), mm(T)), bevel=mm(1.1), segments=4, default=shell_m)
    inner = box(name + "_inner", (mm(L - 2 * WALL), mm(D - 2 * WALL), mm(T - 2 * WALL)), bevel=mm(0.6), default=shell_m)
    boolean_cut(outer, inner)
    # 面标签凹槽、脊标签凹槽、门缝、上下壳的接缝
    lab = cutter(name + "_labcut", LABEL[0], LABEL[1], LABEL[2], LABEL[3], T / 2 - 0.35, T / 2 + 1)
    boolean_cut(outer, lab)
    sp = cutter(name + "_spcut", SPINE[0], SPINE[1], -D / 2 - 1, -D / 2 + 0.35, -T / 2 + SPINE[2], -T / 2 + SPINE[3])
    boolean_cut(outer, sp)
    for (x0, x1, y0, y1, z0, z1) in [
        (DOOR[0], DOOR[1], D / 2 - 0.45, D / 2 + 1, -T / 2 + DOOR[3] - 0.0, -T / 2 + DOOR[3] + 0.35),  # 门的上缝
        (DOOR[0], DOOR[1], D / 2 - 0.45, D / 2 + 1, -T / 2 + DOOR[2] - 0.35, -T / 2 + DOOR[2]),        # 门的下缝
        (DOOR[0] - 0.35, DOOR[0], D / 2 - 0.45, D / 2 + 1, -T / 2 + DOOR[2], -T / 2 + DOOR[3]),
        (DOOR[1], DOOR[1] + 0.35, D / 2 - 0.45, D / 2 + 1, -T / 2 + DOOR[2], -T / 2 + DOOR[3]),
    ]:
        g = cutter(name + "_door", x0, x1, y0, y1, z0, z1)
        boolean_cut(outer, g)
    # 接缝：一圈细槽，离底 10
    seam_o = box(name + "_seamo", (mm(L + 2), mm(D + 2), mm(0.4)), bevel=0, default=shell_m)
    seam_i = box(name + "_seami", (mm(L - 0.7), mm(D - 0.7), mm(0.6)), bevel=0, default=shell_m)
    seam_o.location.z = mm(-T / 2 + 10.0)
    seam_i.location.z = mm(-T / 2 + 10.0)
    bm_ = seam_o.modifiers.new("hole", 'BOOLEAN'); bm_.operation = 'DIFFERENCE'; bm_.object = seam_i; bm_.solver = 'EXACT'
    seam_i.hide_render = True; seam_i.hide_viewport = True
    boolean_cut(outer, seam_o)
    # 写保护片的缺口：脊那条边的左头
    tab = cutter(name + "_tab", -89.0, -79.5, -D / 2 - 1, -D / 2 + 1.6, -T / 2 + 7.5, -T / 2 + 17.5)
    boolean_cut(outer, tab)
    bake(outer)
    objs.append(outer)

    # 里面：两只卷盘（下边的黑圆片、白的轴、卷着的带、上面一片透明的圆片）
    tape_m = mat_tape()
    hub_m = mat_plastic("hub", color=(0.82, 0.81, 0.78), rough=0.38, bump=0.0)
    flange_m = mat_clear("flange_low", tint=tint, rough=0.12, ior=1.52)
    flange_up = mat_clear("flange_up", tint=(0.96, 0.97, 1.0), rough=0.12, ior=1.52)
    floor_z = -T / 2 + WALL
    z_low = floor_z + 0.5
    z_pack0 = z_low + 0.6
    z_pack1 = z_pack0 + TAPE_W
    for side, frac in ((-1, 1.0 - progress), (1, progress)):
        cx, cy = side * REEL_X, REEL_Y
        lf = cylinder(f"{name}_lf{side}", mm(PACK_MAX + 1.0), mm(0.6), flange_m, loc=(mm(cx), mm(cy), mm(z_low + 0.3)), verts=128)
        r_out = pack_r(frac)
        if r_out > HUB_R + 0.05:
            pk = ring(f"{name}_pack{side}", mm(r_out), mm(HUB_R), mm(TAPE_W), tape_m, loc=(mm(cx), mm(cy), mm((z_pack0 + z_pack1) / 2)), verts=160)
            objs.append(pk)
        hb = ring(f"{name}_hub{side}", mm(HUB_R), mm(6.4), mm(TAPE_W + 1.6), hub_m, loc=(mm(cx), mm(cy), mm((z_low + z_pack1 + 1.0) / 2)), verts=96)
        # 轴心里的六个齿
        for k in range(6):
            a = k * math.pi / 3
            tooth = box(f"{name}_tooth{side}{k}", (mm(1.6), mm(2.4), mm(TAPE_W)), bevel=mm(0.2), segments=1, default=hub_m)
            tooth.location = Vector((mm(cx + 5.6 * math.cos(a)), mm(cy + 5.6 * math.sin(a)), mm((z_low + z_pack1) / 2)))
            tooth.rotation_euler = (0, 0, a)
            objs.append(tooth)
        objs += [lf, hb]
        uf = cylinder(f"{name}_uf{side}", mm(PACK_MAX + 1.0), mm(0.7), flange_up, loc=(mm(cx), mm(cy), mm(z_pack1 + 0.45)), verts=128)
        uf.visible_shadow = False
        objs.append(uf)
    # 带走的路：两头的导轮、门里那一段带
    guide_m = mat_metal("guide", color=(0.75, 0.75, 0.76), rough=0.22)
    for gx in (-82.0, 82.0):
        g = cylinder(f"{name}_guide{gx}", mm(2.6), mm(TAPE_W + 1.0), guide_m, loc=(mm(gx), mm(D / 2 - 7.0), mm((z_pack0 + z_pack1) / 2)), verts=48)
        objs.append(g)
    strip = box(name + "_strip", (mm(164.0), mm(0.18), mm(TAPE_W)), bevel=0, default=tape_m)
    strip.location = Vector((0, mm(D / 2 - 4.5), mm((z_pack0 + z_pack1) / 2)))
    objs.append(strip)
    for side in (-1, 1):  # 卷盘到导轮那两段
        r_out = pack_r((1.0 - progress) if side < 0 else progress)
        sx, sy = side * REEL_X, REEL_Y
        gx, gy = side * 82.0, D / 2 - 7.0
        a0 = Vector((sx + side * r_out * 0.25, sy + r_out * 0.97, 0))
        a1 = Vector((gx - side * 1.6, gy + 2.0, 0))
        mid = (a0 + a1) / 2
        ln = (a1 - a0).length
        s = box(f"{name}_leg{side}", (mm(ln), mm(0.18), mm(TAPE_W)), bevel=0, default=tape_m)
        s.location = Vector((mm(mid.x), mm(mid.y), mm((z_pack0 + z_pack1) / 2)))
        s.rotation_euler = (0, 0, math.atan2(a1.y - a0.y, a1.x - a0.x))
        objs.append(s)
    # 压卷盘的那片簧片
    spring_m = mat_metal("spring", color=(0.45, 0.45, 0.47), rough=0.35)
    spr = box(name + "_spring", (mm(84.0), mm(3.6), mm(0.25)), bevel=mm(0.1), segments=1, default=spring_m)
    spr.location = Vector((0, mm(REEL_Y), mm(T / 2 - WALL - 0.5)))
    objs.append(spr)
    # 五颗螺丝：透明柱子里一根螺杆，底下一个头
    screw_m = mat_metal("screw", color=(0.66, 0.66, 0.68), rough=0.3)
    boss_m = shell_m
    for (sx, sy) in SCREWS:
        bo = cylinder(f"{name}_boss{sx}{sy}", mm(3.0), mm(T - 2 * WALL), boss_m, loc=(mm(sx), mm(sy), 0), verts=32)
        sh = cylinder(f"{name}_screw{sx}{sy}", mm(1.1), mm(T - 2 * WALL - 2), screw_m, loc=(mm(sx), mm(sy), 0), verts=24)
        hd = cylinder(f"{name}_head{sx}{sy}", mm(2.6), mm(1.2), screw_m, loc=(mm(sx), mm(sy), mm(-T / 2 + 0.7)), verts=32)
        objs += [bo, sh, hd]
    # 标签
    lm = mat_image(name + "_facelab", face_label, rough=0.62, bump=0.25)
    objs.append(plane(name + "_face", mm(79.0), mm(44.0), lm, loc=(0, mm((LABEL[2] + LABEL[3]) / 2), mm(T / 2 - 0.2))))
    sm = mat_image(name + "_spinelab", spine_label, rough=0.62, bump=0.25)
    objs.append(plane(name + "_spinel", mm(146.0), mm(19.0), sm, loc=(0, mm(-D / 2 + 0.2), mm(-T / 2 + (SPINE[2] + SPINE[3]) / 2)), rot_deg=(90, 0, 0)))
    # 里面的零件不往地上投影（不然透过壳看上来是一片黑影），壳本身投一层淡的接触影
    for o in objs:
        if o is not outer:
            o.visible_shadow = False
    return parent_all(name, objs)


def sleeve(name, front, spine, back, dims=(107.0, 28.0, 190.5)):
    """纸套（站着）：宽 x、厚 y、高 z；正面朝 -y，脊在 -x，顶上开口。覆过膜，亮的。"""
    W, Dp, H = dims
    coat, rough = 0.55, 0.32
    mf = mat_image(name + "_front", front, rough=rough, coat=coat, bump=0.05)
    mb = mat_image(name + "_back", back, rough=rough, coat=coat, bump=0.05)
    ms = mat_image(name + "_spine", spine, rough=rough, coat=coat, bump=0.05)
    edge = mat_plastic(name + "_edge", color=(0.1, 0.1, 0.1), rough=0.6, bump=0.0)
    ob = box(name + "_box", (mm(W), mm(Dp), mm(H)), bevel=mm(0.7), segments=3,
             mats={'-y': mf, '+y': mb, '-x': ms, '+x': edge, '+z': edge, '-z': edge})
    # 顶上开口：挖掉一块（留 0.5 的纸壁）
    cut = box(name + "_open", (mm(W - 1.0), mm(Dp - 1.0), mm(20)), bevel=0, default=edge)
    cut.location = Vector((0, 0, mm(H / 2 + 0.5)))
    md = ob.modifiers.new("open", 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut; md.solver = 'EXACT'
    cut.hide_render = True; cut.hide_viewport = True
    bake(ob)
    # 里面暗
    inner = box(name + "_dark", (mm(W - 1.2), mm(Dp - 1.2), mm(H - 3)), bevel=0, default=mat_plastic(name + "_in", color=(0.02, 0.02, 0.02), rough=0.9, bump=0))
    inner.location = Vector((0, 0, mm(-1.0)))
    return parent_all(name, [ob, inner])


# ---- 摆好、打光、对准 ----

def turn(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


SLEEVE_FRONT = [turn('X', -90)]
SLEEVE_SPINE = [turn('Y', 90), turn('Z', 90)]
TAPE_SPINE = [turn('X', -90)]


def place(ob, rot_mats):
    M = Matrix.Identity(3)
    for r in rot_mats:
        M = r @ M
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = M.to_quaternion()
    bpy.context.view_layer.update()
    zs, xs, ys = [], [], []
    for c in [ob] + list(ob.children_recursive):
        if c.type != 'MESH' or c.hide_render:
            continue
        for v in c.bound_box:
            w = c.matrix_world @ Vector(v)
            zs.append(w.z); xs.append(w.x); ys.append(w.y)
    ob.location.z += -min(zs)
    ob.location.x += -(min(xs) + max(xs)) / 2
    ob.location.y += -(min(ys) + max(ys)) / 2
    bpy.context.view_layer.update()
    return (max(xs) - min(xs), max(ys) - min(ys))


def strip_reflector(extent):
    """头顶一块只给反光看的板：上面一道斜的光带，塑料和覆膜照见的就是它。"""
    W = max(extent) * 3.0
    bpy.ops.mesh.primitive_plane_add(size=W, location=(0, 0, 0.5))
    pl = bpy.context.active_object
    pl.name = "reflector"
    pl.rotation_euler = (math.radians(180), 0, 0)
    for attr in ('visible_camera', 'visible_diffuse', 'visible_shadow', 'visible_transmission', 'visible_volume_scatter'):
        setattr(pl, attr, False)
    pl.visible_glossy = True
    m = bpy.data.materials.new("reflector")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    ang = math.radians(-26)
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; mx.inputs[1].default_value = math.cos(ang)
    my = nt.nodes.new('ShaderNodeMath'); my.operation = 'MULTIPLY'; my.inputs[1].default_value = -math.sin(ang)
    nt.links.new(sep.outputs['X'], mx.inputs[0]); nt.links.new(sep.outputs['Y'], my.inputs[0])
    d = nt.nodes.new('ShaderNodeMath'); d.operation = 'ADD'
    nt.links.new(mx.outputs['Value'], d.inputs[0]); nt.links.new(my.outputs['Value'], d.inputs[1])
    e = max(extent)

    def band(center, width, peak):
        sub = nt.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = center * e
        nt.links.new(d.outputs['Value'], sub.inputs[0])
        dv = nt.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = width * e
        nt.links.new(sub.outputs['Value'], dv.inputs[0])
        sq = nt.nodes.new('ShaderNodeMath'); sq.operation = 'POWER'; sq.inputs[1].default_value = 2.0
        nt.links.new(dv.outputs['Value'], sq.inputs[0])
        neg = nt.nodes.new('ShaderNodeMath'); neg.operation = 'MULTIPLY'; neg.inputs[1].default_value = -1.0
        nt.links.new(sq.outputs['Value'], neg.inputs[0])
        ex = nt.nodes.new('ShaderNodeMath'); ex.operation = 'EXPONENT'
        nt.links.new(neg.outputs['Value'], ex.inputs[0])
        pk = nt.nodes.new('ShaderNodeMath'); pk.operation = 'MULTIPLY'; pk.inputs[1].default_value = peak
        nt.links.new(ex.outputs['Value'], pk.inputs[0])
        return pk
    b1 = band(-0.16, 0.16, 0.75)
    a2 = nt.nodes.new('ShaderNodeMath'); a2.operation = 'ADD'; a2.inputs[1].default_value = 0.06
    nt.links.new(b1.outputs['Value'], a2.inputs[0])
    nt.links.new(a2.outputs['Value'], em.inputs['Strength'])
    em.inputs['Color'].default_value = (1, 1, 1, 1)
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    pl.data.materials.append(m)
    return pl


def lights_flat(extent):
    s = max(extent) / 0.2
    world_plain()
    k = area_light("key", (-0.36 * s, 0.40 * s, 0.62 * s), target=(0, 0, 0), size=0.6 * s, energy=13.0 * s * s, shape='RECTANGLE', size_y=0.4 * s)
    f = area_light("fill", (0.42 * s, -0.30 * s, 0.30 * s), target=(0, 0, 0), size=0.7 * s, energy=2.4 * s * s)
    r = area_light("rim", (0.10 * s, 0.55 * s, 0.22 * s), target=(0, 0, 0), size=0.3 * s, energy=1.6 * s * s)
    for l in (k, f, r):
        l.visible_glossy = False
    strip_reflector(extent)


def cam_top(w_m, h_m):
    W = w_m + 2 * MARGIN * MM
    H = h_m + 2 * MARGIN * MM
    sc = bpy.context.scene
    sc.render.resolution_x = int(round(W / MM * PPM))
    sc.render.resolution_y = int(round(H / MM * PPM))
    camera_ortho("cam", (0, 0, 1.0), (0, 0, 0), scale=max(W, H))


def build(what, shell, progress):
    """搭一样东西。回来：放平以后多大（米）、贴纸那块料子的名字、那块纸多大（毫米）。"""
    white = bpy.data.images.new("white", 16, 16)
    white.pixels[:] = [1.0] * (16 * 16 * 4)
    if what == 'tape':
        c = cassette("tape", TINTS[shell], white, white, progress)
        return place(c, []), "tape_facelab", (79.0, 44.0)
    if what == 'tape-spine':
        c = cassette("tape", TINTS[shell], white, white, 0.5)
        return place(c, TAPE_SPINE), "tape_spinelab", (146.0, 19.0)
    if what == 'sleeve':
        return place(sleeve("sl", white, white, white), SLEEVE_FRONT), "sl_front", (107.0, 190.5)
    if what == 'sleeve-spine':
        return place(sleeve("sl", white, white, white), SLEEVE_SPINE), "sl_spine", (28.0, 190.5)
    if what == 'card':
        paper = mat_image("card", white, rough=0.68, bump=0.25)
        card = box("cardB", (mm(187.0), mm(80.5), mm(0.4)), bevel=mm(0.15), segments=1, mats={'+z': paper},
                   default=mat_plastic("cardE", color=(0.93, 0.91, 0.87), rough=0.8, bump=0))
        card.location = Vector((0, 0, mm(0.2)))
        return (mm(187.0), mm(80.5)), "card", (187.0, 80.5)
    raise SystemExit(f"不认得：{what}")


# ---- 出图 ----

LIGHT_PASSES = ('diffuse_direct', 'diffuse_indirect', 'diffuse_color', 'glossy_direct', 'glossy_indirect', 'glossy_color')


def render_exr(path, passes):
    """渲一次，存成多层 EXR，再一个通道一个通道读回来。"""
    sc = bpy.context.scene
    vl = sc.view_layers[0]
    vl.use_pass_combined = True
    for p in LIGHT_PASSES:
        setattr(vl, 'use_pass_' + p, passes)
    sc.render.use_compositing = False
    sc.render.use_sequencer = False
    sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
    sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
    sc.render.image_settings.color_depth = '32'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    ch = read_exr(path)
    os.remove(path)
    return ch


def read_exr(path):
    """多层 EXR：Blender 5 按通道分成几个 part（subimage），一个一个读。"""
    import OpenImageIO as oiio
    inp = oiio.ImageInput.open(path)
    out = {}
    sub = 0
    while inp.seek_subimage(sub, 0):
        spec = inp.spec()
        px = inp.read_image(sub, 0, 0, spec.nchannels, oiio.FLOAT)
        arr = np.asarray(px).reshape(spec.height, spec.width, spec.nchannels)
        for i, n in enumerate(spec.channelnames):
            out[n] = arr[:, :, i]
        sub += 1
    inp.close()
    return out


def layer(ch, name, parts='RGB'):
    out = []
    for c in parts:
        out.append(next(v for k, v in ch.items() if k.split('.')[-2:] == [name, c]))
    return np.stack(out, -1)


def to_screen(x):
    x = np.clip(x, 0, None)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def save_png(path, a):
    import OpenImageIO as oiio
    out = oiio.ImageOutput.create(path)
    out.open(path, oiio.ImageSpec(a.shape[1], a.shape[0], a.shape[2], oiio.UINT8))
    out.write_image(np.ascontiguousarray(np.clip(a, 0, 1).astype(np.float32)))
    out.close()


def soften(x, mask, r):
    """在纸的范围里头轻轻糊一下去噪：纸上的光本来就是平的。"""
    k = np.ones((2 * r + 1,), np.float32) / (2 * r + 1)

    def blur(z):
        z = np.apply_along_axis(lambda v: np.convolve(v, k, mode='same'), 0, z)
        return np.apply_along_axis(lambda v: np.convolve(v, k, mode='same'), 1, z)
    out = np.stack([blur(x[..., i] * mask) for i in range(3)], -1) / np.maximum(blur(mask), 1e-4)[..., None]
    return np.where(mask[..., None] > 0.01, out, 0)


def only_paper(name):
    """把别的都换成看不见的料子，只剩那块纸发白光：渲出来就是纸的范围。"""
    hold = bpy.data.materials.new("hold")
    glow = bpy.data.materials.new("glow")
    for m, kind, port in ((hold, 'ShaderNodeHoldout', 'Holdout'), (glow, 'ShaderNodeEmission', 'Emission')):
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        nt.links.new(nt.nodes.new(kind).outputs[port], nt.nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    for ob in list(bpy.data.objects):
        if ob.type == 'LIGHT' or ob.name.startswith('ShadowCatcher') or ob.name == 'reflector':
            ob.hide_render = True
        elif ob.type == 'MESH':
            for slot in ob.material_slots:
                if slot.material:
                    slot.material = glow if slot.material.name == name else hold
    bpy.context.scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0


def parts(what, shell, progress, out):
    os.makedirs(out, exist_ok=True)
    reset()
    sc = setup_render(samples=160)
    sc.cycles.film_transparent_glass = True
    sc.cycles.film_transparent_roughness = 0.1
    ext, paper, size = build(what, shell, progress)
    shadow_catcher(z=0.0, size=2.0)
    lights_flat(ext)
    cam_top(*ext)

    ch = render_exr(os.path.join(out, "all.exr"), True)
    a = np.clip(layer(ch, 'Combined', 'A'), 0, 1)
    save_png(os.path.join(out, "base.png"), np.concatenate([to_screen(np.where(a > 1e-5, layer(ch, 'Combined') / np.maximum(a, 1e-5), 0)), a], -1))
    shade = layer(ch, 'Diffuse Color') * (layer(ch, 'Diffuse Direct') + layer(ch, 'Diffuse Indirect'))
    gloss = layer(ch, 'Glossy Color') * (layer(ch, 'Glossy Direct') + layer(ch, 'Glossy Indirect'))

    only_paper(paper)
    sc.cycles.samples = 48
    sc.cycles.use_denoising = False
    mask = np.clip(layer(render_exr(os.path.join(out, "mask.exr"), False), 'Combined', 'A'), 0, 1)[..., 0]
    save_png(os.path.join(out, "shade.png"), to_screen(np.clip(soften(shade, mask, 2) / SHADE_MAX, 0, 1)))
    save_png(os.path.join(out, "gloss.png"), to_screen(np.clip(soften(gloss, mask, 1) / GLOSS_MAX, 0, 1)))
    save_png(os.path.join(out, "mask.png"), mask[..., None])
    ys, xs = np.where(mask > 0.5)
    with open(os.path.join(out, "meta.json"), "w") as f:
        json.dump({"progress": progress, "tint": TINTS.get(shell, TINTS['clear']), "shade_max": SHADE_MAX, "gloss_max": GLOSS_MAX, "mm": size,
                   "rect": [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]}, f)


def layers(what, shell, progress, out):
    reset()
    sc = setup_render(samples=96, transparent=False)
    sc.cycles.film_transparent_glass = False
    ext, _, _ = build(what, shell, progress)
    lights_flat(ext)
    cam_top(*ext)
    # 底下一块自己发光的板，只有镜头和透过去的光看得见它
    bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, -.0005))
    back = bpy.context.active_object
    for k in ("visible_diffuse", "visible_glossy", "visible_shadow", "visible_volume_scatter"):
        setattr(back, k, False)
    m = bpy.data.materials.new("back")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    glow = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(glow.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    back.data.materials.append(m)
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_depth = "32"
    sc.render.image_settings.color_mode = "RGB"
    seen = []
    for v in (0., 1.):
        glow.inputs["Color"].default_value = (v, v, v, 1)
        sc.render.filepath = path = f"{out}-{int(v)}.exr"
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(path)
        im.colorspace_settings.name = "Non-Color"
        a = np.empty(im.size[0] * im.size[1] * im.channels, np.float32)
        im.pixels.foreach_get(a)
        seen.append(a.reshape(im.size[1], im.size[0], im.channels)[::-1, :, :3].copy())
        os.remove(path)
    np.savez(out, mul=np.clip(seen[1] - seen[0], 0, 1).astype(np.float16), add=np.clip(seen[0], 0, 4).astype(np.float16), progress=progress)


if __name__ == "__main__":
    how, what, shell, progress, out = sys.argv[sys.argv.index("--") + 1:]
    {"parts": parts, "layers": layers}[how](what, shell, int(progress) / 10, os.path.abspath(out))
    print("OK", how, what, shell, progress, flush=True)
