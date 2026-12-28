"""搭景的家伙:材质、形状、灯、相机,算出来的光(Blender/Cycles),不是贴图拼出来的。

场景脚本开头这样用:

    from stage import *
    S = stage(exposure=.1, sky=(.6, .66, .78), sky_strength=.3)
    ...
    camera(at=(0, -8, 3), look=(0, 0, 1), lens=66, focus=(0, 0, 1), fstop=.3)
    shoot()

跑的方式(本机,CPU 或 GPU 都行,见 render.py):

    blender -b --factory-startup --python-expr "import sys; sys.path.insert(0, '<这个文件所在目录>')" \
        --python <场景.py> -- <out.png> <宽> <高> <采样数> [GPU|CPU] [名字=值 ...]

单位用米还是厘米都行,自己前后一致就好;z 朝上,约定相机默认看向 +y。
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector, noise  # noqa: F401  (场景脚本里直接用)
from mathutils.bvhtree import BVHTree

_A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = _A[0] if _A else "/tmp/stage.png"
RX, RY, SPP = (int(_A[1]), int(_A[2]), int(_A[3])) if len(_A) > 3 else (960, 720, 64)
DEVICE = _A[4] if len(_A) > 4 else "CPU"
# "--" 之后、前五个位置参数再往后的,都是 名字=值 的形式;用 g() 按一个默认值的类型转回来
SET = dict(a.split("=", 1) for a in _A[5:])
HERE = os.path.dirname(os.path.abspath(__file__))
S = None


def g(key, default):
    """取一个 --set=key=value 递进来的参数,转成和 default 一样的类型;没给就用 default。"""
    return type(default)(SET[key]) if key in SET else default


# ── 开场 ──
def stage(seed=7, exposure=0.1, look="AgX - Medium High Contrast", sky=(.6, .66, .78), sky_strength=.3,
          bounces=12, transmission=10, volume=2, clamp=8, noise_floor=.02, clear=False, true_color=False):
    """清空场景,开一张 Cycles 的台子。
    玻璃、宝石这类会多次反射折射的料子,把 bounces / transmission 调大一点,不然看着发闷。
    clear=True 背景透明(渲单独一样东西,之后要贴到别的画面上);true_color=True 不过胶片曲线,
    贴图上去的颜色不会被银幕观感的对比度拉扯走样。"""
    global S
    random.seed(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    S.render.engine = "CYCLES"
    c, r = S.cycles, S.render
    if DEVICE == "GPU" and _enable_gpu(c):
        pass
    else:
        c.device = "CPU"
        r.threads_mode, r.threads = "FIXED", max(1, (os.cpu_count() or 4) - 1)
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = SPP, True, noise_floor
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.max_bounces, c.transmission_bounces, c.volume_bounces = bounces, transmission, volume
    c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces = 5, max(6, bounces // 2), 12
    c.sample_clamp_indirect, c.use_auto_tile, c.tile_size = clamp, True, 600
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath = RX, RY, 100, OUT
    r.image_settings.file_format = "PNG"
    r.use_stamp = False  # 别把机器名、路径这类渲染信息当文字戳烧进图里
    v = S.view_settings
    v.view_transform, v.look, v.exposure = ("Standard", "None", exposure) if true_color else ("AgX", look, exposure)
    if clear:
        r.film_transparent, r.image_settings.color_mode = True, "RGBA"
    w = bpy.data.worlds.new("w")
    S.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value, bg.inputs[1].default_value = (*sky, 1), sky_strength
    return S


def _enable_gpu(c):
    """挑一种这台机器有的 GPU 后端(METAL / OPTIX / CUDA / HIP);都没有就回 False,外面退回 CPU。"""
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
    except KeyError:
        return False
    for kind in ("METAL", "OPTIX", "CUDA", "HIP"):
        p.compute_device_type = kind
        p.get_devices()
        devices = [d for d in p.devices if d.type == kind]
        if devices:
            for d in p.devices:
                d.use = d.type == kind
            c.device = "GPU"
            return True
    return False


def shoot(name=None):
    """渲。name 给了就另存一张(一趟渲几个样子时用):shoot("back") → <out>-back.png。"""
    if name:
        S.render.filepath = f"{os.path.splitext(OUT)[0]}-{name}.png"
    bpy.ops.render.render(write_still=True)
    print("done", name or "", S.cycles.device, RX, RY, SPP)


# ── 料子 ──
def mat(name):
    """一块空料子:回 (材质, 节点树, 输出节点)。"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    return m, nt, nt.nodes.new("ShaderNodeOutputMaterial")


def N(nt, kind, **values):
    """加一个节点,顺手填输入:N(nt, 'ShaderNodeTexNoise', Scale=4, Detail=6)。"""
    n = nt.nodes.new(kind)
    for k, v in values.items():
        n.inputs[k].default_value = v
    return n


def _where(nt, scale=(1, 1, 1)):
    geo, m = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMapping")
    m.inputs["Scale"].default_value = scale
    nt.links.new(geo.outputs["Position"], m.inputs[0])
    return m.outputs[0]


def _bump(nt, height, normal, strength, distance):
    b = N(nt, "ShaderNodeBump", Strength=strength, Distance=distance)
    nt.links.new(height, b.inputs["Height"])
    nt.links.new(b.outputs[0], normal)


def plain(name, color, rough=.7, metal=0, coat=0, glow=None, glow_strength=0):
    """素的:漆、哑光皮、木器这一类的底子。glow 给了就是自己发光的颜色(灯芯、火苗、灯丝)。"""
    m, nt, o = mat(name)
    b = N(nt, "ShaderNodeBsdfPrincipled",
          **{"Base Color": (*color, 1), "Roughness": rough, "Metallic": metal, "Coat Weight": coat})
    if glow:
        b.inputs["Emission Color"].default_value = (*glow, 1)
        b.inputs["Emission Strength"].default_value = glow_strength
    nt.links.new(b.outputs[0], o.inputs[0])
    return m


def metal_brushed(name="metal", color=(.83, .82, .80), rough=(.06, .18), scale=60):
    """抛过光但不是镜面的金属:表面带一点使用痕迹的粗糙度起伏。铂色约 (.83,.82,.80),金色约 (.95,.68,.30)。"""
    m, nt, o = mat(name)
    b = N(nt, "ShaderNodeBsdfPrincipled", **{"Base Color": (*color, 1), "Metallic": 1})
    n, r = N(nt, "ShaderNodeTexNoise", Scale=scale, Detail=6), nt.nodes.new("ShaderNodeMapRange")
    r.inputs[3].default_value, r.inputs[4].default_value = rough
    nt.links.new(n.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs["Roughness"])
    nt.links.new(b.outputs[0], o.inputs[0])
    return m


def glass(name="glass", color=(.985, .995, .99), ior=1.48, rough=0):
    """透的:玻璃约 1.48,水约 1.333,钻石约 2.418。渲的时候 stage() 的 transmission 记得调大。"""
    m, nt, o = mat(name)
    bs = N(nt, "ShaderNodeBsdfGlass", Color=(*color, 1), Roughness=rough, IOR=ior)
    nt.links.new(bs.outputs[0], o.inputs[0])
    return m


def thin_glass(name="thin-glass", edge=(.62, .60, .64), body=(.975, .97, .975), gloss=.5):
    """薄玻璃(灯罩、杯壁这种厚度几乎为零的):迎着看基本透明,侧边(掠射角)收一圈深一点的反光边。
    这样写是因为纯用 Glass BSDF 渲又薄又弯的曲面,很容易因为光线反复折射算不干净而发灰。
    留一条"落在阴影光线上直接当透明处理"的捷径,阴影不会被这层玻璃压得死黑一片。"""
    m, nt, o = mat(name)
    L = nt.links.new
    lw = N(nt, "ShaderNodeLayerWeight", Blend=.10)
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs["A"].default_value, mx.inputs["B"].default_value = (*body, 1), (*edge, 1)
    L(lw.outputs["Facing"], mx.inputs["Factor"])
    tp = nt.nodes.new("ShaderNodeBsdfTransparent")
    L(mx.outputs["Result"], tp.inputs[0])
    gl = N(nt, "ShaderNodeBsdfGlossy", Roughness=.03)
    fr = N(nt, "ShaderNodeFresnel", IOR=1.28)
    mu = nt.nodes.new("ShaderNodeMath")
    mu.operation = "MULTIPLY"
    mu.inputs[1].default_value = gloss * 2
    L(fr.outputs[0], mu.inputs[0])
    ms = nt.nodes.new("ShaderNodeMixShader")
    L(mu.outputs[0], ms.inputs[0])
    L(tp.outputs[0], ms.inputs[1])
    L(gl.outputs[0], ms.inputs[2])
    lp = nt.nodes.new("ShaderNodeLightPath")
    t2 = N(nt, "ShaderNodeBsdfTransparent", Color=(.965, .96, .965, 1))
    m2 = nt.nodes.new("ShaderNodeMixShader")
    L(lp.outputs["Is Shadow Ray"], m2.inputs[0])
    L(ms.outputs[0], m2.inputs[1])
    L(t2.outputs[0], m2.inputs[2])
    L(m2.outputs[0], o.inputs[0])
    return m


def emission(name, color, strength):
    """纯发光,不反射别的光:灯丝、小火苗、一点点自己亮的高光。"""
    m, nt, o = mat(name)
    e = N(nt, "ShaderNodeEmission", Color=(*color, 1), Strength=strength)
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def satin(name="satin", color=(.86, .79, .70), rough=.36, sheen=.28):
    """缎子、丝绒:顺着一个方向有一条会跑的高光(各向异性),表面再搭一点绒感(sheen)。"""
    m, nt, o = mat(name)
    b = N(nt, "ShaderNodeBsdfPrincipled",
          **{"Base Color": (*color, 1), "Roughness": rough, "Anisotropic": .55, "Sheen Weight": sheen})
    n = N(nt, "ShaderNodeTexNoise", Scale=90, Detail=2)
    nt.links.new(_where(nt, (1, .12, 1)), n.inputs["Vector"])
    _bump(nt, n.outputs[0], b.inputs["Normal"], .06, .01)
    nt.links.new(b.outputs[0], o.inputs[0])
    return m


def silk(name, color):
    """缎子的另一种做法,专配"横着有细细的织纹、两边一道锁边"的料子(眼罩这类):
    织纹用 UV 的 u 方向走一条正弦波压出来的细高光;v 方向(布的宽度)两边各往中间收一点,
    颜色也顺着往中间变浅一点点,看起来像一条收了边的带子,不是无限铺开的一整块布。
    这里的网格要自己先铺好 UV(见 strip())。"""
    m, nt, o = mat(name)
    L = nt.links.new
    uv_node = nt.nodes.new("ShaderNodeUVMap")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(uv_node.outputs[0], sep.inputs[0])
    b = N(nt, "ShaderNodeBsdfPrincipled",
          **{"Base Color": (*color, 1), "Roughness": .36, "Anisotropic": .6, "Sheen Weight": .30, "Specular IOR Level": .45})

    weave_freq = nt.nodes.new("ShaderNodeMath")
    weave_freq.operation = "MULTIPLY"
    weave_freq.inputs[1].default_value = 2 * math.pi * 30
    L(sep.outputs[0], weave_freq.inputs[0])
    weave_wave = nt.nodes.new("ShaderNodeMath")
    weave_wave.operation = "SINE"
    L(weave_freq.outputs[0], weave_wave.inputs[0])
    bp = N(nt, "ShaderNodeBump", Strength=.11, Distance=.008)
    L(weave_wave.outputs[0], bp.inputs["Height"])
    L(bp.outputs[0], b.inputs["Normal"])

    edge_fold = nt.nodes.new("ShaderNodeMath")
    edge_fold.operation = "PINGPONG"
    edge_fold.inputs[1].default_value = .5
    L(sep.outputs[1], edge_fold.inputs[0])
    edge_range = nt.nodes.new("ShaderNodeMapRange")
    edge_range.inputs[1].default_value, edge_range.inputs[2].default_value = .030, .055
    edge_range.inputs[3].default_value, edge_range.inputs[4].default_value = .62, 1.
    L(edge_fold.outputs[0], edge_range.inputs[0])
    edge_mix = nt.nodes.new("ShaderNodeMix")
    edge_mix.data_type = "RGBA"
    edge_mix.blend_type = "MULTIPLY"
    edge_mix.inputs["Factor"].default_value = 1.
    edge_mix.inputs["A"].default_value = (*color, 1)
    L(edge_range.outputs[0], edge_mix.inputs["B"])
    L(edge_mix.outputs["Result"], b.inputs["Base Color"])
    L(b.outputs[0], o.inputs[0])
    return m


def lacq(name, color, rough=.16, coat=1., sub=0.):
    """漆器、珐琅这一类光可鉴人的硬壳:在 plain() 的底子上,把清漆层自己的粗糙度收得更细
    (哑光的漆面也该有一层细腻的清漆,不是整体一样糙),再留一个 sub(表面下散射)的口子给
    半透的料子(象牙、蜡)用。"""
    m = plain(name, color, rough=rough, coat=coat)
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Coat Roughness"].default_value = .05
    bsdf.inputs["Subsurface Weight"].default_value = sub
    return m


# ── 形状 ──
def obj(verts, faces, m, name="o", smooth=True):
    """自己给顶点和面。"""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    me.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    S.collection.objects.link(ob)
    return ob


def attr_mesh(verts, faces, m, name="o", **point_attrs):
    """跟 obj() 一样建一块网,但顶点、面用 numpy 数组整批灌进去(大网格——几十万顶点那种——
    一个个 Python 循环建太慢),还能顺手给每个顶点挂几个自定义的浮点属性(point_attrs 里按
    名字给跟顶点数一样长的数组),材质节点树里拿 ShaderNodeAttribute(那个名字) 就能读出来,
    用来把"算出来的浮雕隆起多少""沟有多深"这类数据直接连去调颜色——见 relief.py。
    faces 里每个面几个顶点都行(这里只用得上四边面)。"""
    verts = np.asarray(verts, dtype=np.float32)
    faces = np.asarray(faces, dtype=np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.ravel())
    k = faces.shape[1]
    me.loops.add(faces.size)
    me.loops.foreach_set("vertex_index", faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, k, dtype=np.int32))
    me.update(calc_edges=True)
    me.materials.append(m)
    me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    for key, arr in point_attrs.items():
        a = me.attributes.new(key, "FLOAT", "POINT")
        a.data.foreach_set("value", np.asarray(arr, dtype=np.float32).ravel())
    ob = bpy.data.objects.new(name, me)
    S.collection.objects.link(ob)
    return ob


def uv(ob, f):
    """给物体铺 UV:f(顶点的坐标) 回 (u, v)。"""
    me = ob.data
    lay = me.uv_layers.new(name="uv")
    for lp in me.loops:
        lay.data[lp.index].uv = f(me.vertices[lp.vertex_index].co)
    return ob


def rect(w, h, m, at=(0, 0, 0), facing="-y", tilt=0, name="rect"):
    """一张竖着的平面,自带 UV。facing 是朝哪边(-y 朝着默认相机的方向)。tilt 是在自己平面里歪几度。"""
    ob = obj([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)],
             [(0, 1, 2, 3)], m, name, False)
    uv(ob, lambda c: (c.x / w + .5, c.z / h + .5))
    ob.rotation_euler = (0, math.radians(tilt), math.pi if facing == "+y" else 0)
    ob.location = at
    return ob


def grid(f, nu, nv, m, name="grid", closed=False):
    """一张网:f(u, v) 回 (x, y, z),u v 都是 0→1。closed 是 u 那头首尾接上。"""
    k = nu if closed else nu + 1
    vs = [f(i / nu, j / nv) for j in range(nv + 1) for i in range(k)]
    return obj(vs, [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i)
                     for j in range(nv) for i in range(nu)], m, name)


def strip(f, nu, nv, m, name, uv_length=1.):
    """一条带子：f(u, v) 回三维点，铺好 UV（u 方向长 uv_length，给 silk() 的织纹用），再给一点厚度。"""
    ob = grid(f, nu, nv, m, name)
    me = ob.data
    layer = me.uv_layers.new(name="UVMap")
    k = nu + 1
    for loop in me.loops:
        i = loop.vertex_index
        layer.data[loop.index].uv = ((i % k) / nu * uv_length, (i // k) / nv)
    th = ob.modifiers.new("th", "SOLIDIFY")
    th.thickness = .012
    th.offset = 0
    return ob


def ball(r, at, m, scale=(1, 1, 1), name="ball"):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=r)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    S.collection.objects.link(ob)
    ob.location, ob.scale = at, scale
    return ob


def bz(points, n=40):
    """三次贝塞尔的一条链:第一个点是起点,之后每三个点补一段(两个控制柄、一个端点)——
    4 个点一段、7 个点两段、10 个点三段,以此类推。回的是描出来的点列(2D,(x, z) 这种)。"""
    out = [points[0]]
    for i in range(0, len(points) - 1, 3):
        a, b, c, d = points[i:i + 4]
        for k in range(1, n + 1):
            t = k / n
            u = 1 - t
            out.append(tuple(u**3 * a[j] + 3 * u * u * t * b[j] + 3 * u * t * t * c[j] + t**3 * d[j] for j in (0, 1)))
    return out


def sm_(points, k=10):
    """车床轮廓线磨圆:过每一个控制点的样条(Catmull-Rom),相邻两个点写成完全一样的坐标,
    那个地方就留一道不被磨圆的硬棱。回的点列比输入多 k 倍左右,交给 lathe2() 车。"""
    out = []
    n = len(points)
    for i in range(n - 1):
        p1, p2 = points[i], points[i + 1]
        if p1 == p2:
            continue
        p0 = points[i - 1] if i and points[i - 1] != p1 else (2 * p1[0] - p2[0], 2 * p1[1] - p2[1])
        p3 = points[i + 2] if i + 2 < n and points[i + 2] != p2 else (2 * p2[0] - p1[0], 2 * p2[1] - p1[1])
        for q in range(k):
            u = q / k
            out.append(tuple(.5 * (2 * p1[j] + (p2[j] - p0[j]) * u
                                    + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u * u
                                    + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * u**3)
                              for j in (0, 1)))
    out.append(points[-1])
    return [(max(0., r), z) for r, z in out]


def lathe2(profile, m, name="turn", n=72, k=5, flute=None):
    """车出来的东西(杯、瓶、柱):profile 是一串 (半径, 高度),从下往上写。段与段之间再用一条
    三次曲线细分 k 份,插得细一点,侧影不生硬(跟 sm_() 的磨圆是两回事:这里管的是段内插值,
    sm_() 管的是整条轮廓线松紧)。flute(半径, 角度弧度) 可以在圆周方向压出凹槽,比如竖纹;
    不需要就不传。想要"先用 sm_() 磨一道圆,再车"这种更平滑的版本,见 turn()。"""
    pts = []
    for i, (p1, p2) in enumerate(zip(profile, profile[1:])):
        p0 = profile[max(0, i - 1)]
        p3 = profile[min(len(profile) - 1, i + 2)]
        for q in range(k):
            t = q / k
            radius = .5 * (2 * p1[0] + (p2[0] - p0[0]) * t * .55
                            + (3 * (p2[0] - p1[0]) * 2 - 2 * .55 * (p2[0] - p0[0]) - .55 * (p3[0] - p1[0])) * t * t
                            + (-(p2[0] - p1[0]) * 4 + .55 * (p2[0] - p0[0]) + .55 * (p3[0] - p1[0])) * t**3)
            height = p1[1] + (p2[1] - p1[1]) * t
            pts.append((max(0., radius), height))
    pts.append(profile[-1])
    f = flute or (lambda z, a: 1.)
    vs = [(radius * f(z, 2 * math.pi * i / n) * math.cos(2 * math.pi * i / n),
           radius * f(z, 2 * math.pi * i / n) * math.sin(2 * math.pi * i / n), z)
          for radius, z in pts for i in range(n)]
    fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
          for j in range(len(pts) - 1) for i in range(n)]
    return obj(vs, fs, m, name)


def turn(profile, m, name="turn", n=128, k=10, flute=None):
    """先用 sm_() 把整条轮廓线磨出一道圆润的样条,再车——比直接调 lathe2() 平滑,适合没有
    硬棱、通体圆润的东西(灯塔塔身、瓶盖那种)。"""
    return lathe2(sm_(profile, k), m, name, n, 1, flute)


def beads(points, r, m, name="beads", a=14, b=9):
    """一串小珠子穿成的链子(项链、藤蔓上的葡萄):points 给穿珠子的路径,r 是每颗珠子的半径
    (定值,或者 (t: 0→1) → 半径 的函数,穿起来大小可以渐变)。"""
    base = ([(0, 0, 1)]
             + [(math.sin(math.pi * j / b) * math.cos(2 * math.pi * i / a),
                 math.sin(math.pi * j / b) * math.sin(2 * math.pi * i / a),
                 math.cos(math.pi * j / b)) for j in range(1, b) for i in range(a)]
             + [(0, 0, -1)])
    n = len(base)
    faces = ([(0, 1 + i, 1 + (i + 1) % a) for i in range(a)]
              + [(1 + (j - 1) * a + i, 1 + j * a + i, 1 + j * a + (i + 1) % a, 1 + (j - 1) * a + (i + 1) % a)
                 for j in range(1, b - 1) for i in range(a)]
              + [(n - 1, 1 + (b - 2) * a + (i + 1) % a, 1 + (b - 2) * a + i) for i in range(a)])
    rf = r if callable(r) else (lambda t: r)
    vs, fs = [], []
    for k, p in enumerate(points):
        q = rf(k / max(1, len(points) - 1))
        vs += [(p[0] + x * q, p[1] + y * q, p[2] + z * q) for x, y, z in base]
        fs += [tuple(i + k * n for i in f) for f in faces]
    return obj(vs, fs, m, name)


def along(points, step, closed=False):
    """沿着一条折线等距离取点,重新采样成固定间距的点列——给一条手画的路径配一个稳定的"每隔
    多远一个点"的版本,再去穿珠子、量角度这类需要均匀间距的活。"""
    Q = list(points) + ([points[0]] if closed else [])
    cum = [0.]
    for a, b in zip(Q, Q[1:]):
        cum.append(cum[-1] + (Vector(b) - Vector(a)).length)
    n = max(1, round(cum[-1] / step))
    out, j = [], 0
    for i in range(n if closed else n + 1):
        d = cum[-1] * i / n
        while j < len(cum) - 2 and cum[j + 1] < d:
            j += 1
        out.append(Vector(Q[j]).lerp(Vector(Q[j + 1]), (d - cum[j]) / max(1e-9, cum[j + 1] - cum[j])))
    return out


def off2(points, d):
    """一条平面(2D)折线,整条往外(法线方向)让开 d 那么远——镶个边、滚一道线,常用来给一个
    轮廓"长胖"或者"瘦身"一圈。"""
    n = len(points)
    out = []
    for i in range(n):
        (x0, z0), (x1, z1) = points[i - 1], points[(i + 1) % n]
        length = math.hypot(x1 - x0, z1 - z0) or 1
        out.append((points[i][0] + (z1 - z0) / length * d, points[i][1] - (x1 - x0) / length * d))
    return out


def plate(outer, holes, y, thickness, m, name, bevel=.008):
    """一块挖了洞的平板,边缘带一点倒角(用 Blender 的 2D 曲线挤出来,不是自己拼顶点)——
    奖牌、花边卡片这类"剪影加厚度"的东西。outer/holes 都是闭合的平面轮廓((x, z) 点列);
    holes 给几个就挖几个洞。"""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions, curve.fill_mode = "2D", "BOTH"
    curve.extrude, curve.bevel_depth, curve.bevel_resolution = max(.001, thickness / 2 - bevel), bevel, 4
    for pts in (outer, *holes):
        spline = curve.splines.new("POLY")
        spline.points.add(len(pts) - 1)
        spline.use_cyclic_u = True
        for pt, (x, z) in zip(spline.points, pts):
            pt.co = (x, z, 0, 1)
    tmp = bpy.data.objects.new(name, curve)
    S.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    me.transform(Matrix.Translation((0, y + thickness / 2, 0)) @ Matrix.Rotation(math.radians(90), 4, "X"))
    ob = bpy.data.objects.new(name, me)
    S.collection.objects.link(ob)
    me.materials.clear()
    me.materials.append(m)
    for p in me.polygons:
        p.material_index = 0
    return ob


def tube(points, r, m, seg=16, name="tube"):
    """顺着一串点的管子:提手、框线、杆子、藤蔓。r 是定值半径,或者 (t: 0→1) → 半径 的函数(两头细、中间粗这种)。"""
    P = [Vector(p) for p in points]
    k = len(P)
    rf = r if callable(r) else (lambda _t: r)
    vs, side = [], None
    for i, p in enumerate(P):
        t = (P[min(k - 1, i + 1)] - P[max(0, i - 1)]).normalized()
        side = (side - t * side.dot(t)).normalized() if side else t.orthogonal().normalized()
        up, w = t.cross(side), rf(i / max(1, k - 1))
        vs += [p + (side * math.cos(a) + up * math.sin(a)) * w for a in (2 * math.pi * j / seg for j in range(seg))]
    fs = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j)
          for i in range(k - 1) for j in range(seg)]
    return obj(vs, fs + [tuple(range(seg))[::-1], tuple(range((k - 1) * seg, k * seg))], m, name)


# ── 筐:把属于同一样东西的所有部件收在一起,方便整体挪动、整体变形 ──
def basket(name="item"):
    """开一个空物体当筐。"""
    e = bpy.data.objects.new(name, None)
    S.collection.objects.link(e)
    return e


def put_in(the_basket):
    """回一个 own(ob) 函数:把 ob 收进 the_basket,再把 ob 原样传回去,方便链式写
    own(lathe2(profile, m, 'body'))。搭一样东西时,每个形状调用外面都套一层 own(),
    最后就能一次性把"这样东西的全部部件"当一个整体来挪动、旋转、缩放。"""
    def own(ob):
        ob.parent = the_basket
        return ob
    return own


# ── 活物这类圆润形体：几团椭球熔成一团，五官贴着表面放，花纹按顶点画 ──
def ellipsoid(center, radii, rot=None, seg=48):
    """一团椭球的 (顶点, 面)，先不建物体，交给 fuse() 或 obj()。radii 是三个方向的半径。"""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg * 2 // 3, radius=1.)
    transform = Matrix.Translation(center) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*radii, 1))
    bm.verts.index_update()
    verts = [tuple(transform @ v.co) for v in bm.verts]
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return verts, faces


def fuse(parts, m, name="blob", voxel=.018, smooth=28):
    """几团 (顶点, 面) 熔成一整块：体素重网格，再磨几下，交接处自然过渡。
    voxel 越小越细也越慢；smooth 是磨的次数，越大越圆。"""
    verts, faces, offset = [], [], 0
    for v, f in parts:
        verts += v
        faces += [[i + offset for i in face] for face in f]
        offset += len(v)
    source = obj(verts, faces, m, name + "_src")
    remesh = source.modifiers.new("remesh", "REMESH")
    remesh.mode, remesh.voxel_size = "VOXEL", voxel
    soften = source.modifiers.new("smooth", "SMOOTH")
    soften.factor, soften.iterations = .6, smooth
    mesh = bpy.data.meshes.new_from_object(source.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(source)
    mesh.materials.clear()
    mesh.materials.append(m)
    for p in mesh.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, mesh)
    S.collection.objects.link(ob)
    return ob


def surface(*objects):
    """回一个 hit(x, z, lift=0)：从正前方（-y）朝这几块网打一根线，回最靠前的那个点，
    再朝镜头抬起 lift。眼睛、鼻子、嘴、胡子根都贴着它放。打空了就回离得最近的表面点。"""
    bpy.context.view_layer.update()
    trees = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices],
                                  [list(p.vertices) for p in o.data.polygons]) for o in objects]

    def hit(x, z, lift=0.):
        found = [loc for loc in (t.ray_cast(Vector((x, -50, z)), Vector((0, 1, 0)))[0] for t in trees) if loc]
        if found:
            best = min(found, key=lambda p: p.y)
        else:
            probe = Vector((x, -.5, z))
            best = min((t.find_nearest(probe)[0] for t in trees), key=lambda p: (p - probe).length)
        return Vector((best.x, best.y - lift, best.z))

    return hit


def coords(ob):
    """网格全部顶点的 (n, 3) 坐标数组，画花纹时照它算每个顶点的浓淡。"""
    co = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def paint(ob, key, values):
    """给每个顶点记一个 0~1 的数（虎斑、腮红、肚皮……），painted() 料子按同名属性上色。"""
    attr = ob.data.attributes.new(key, "FLOAT", "POINT")
    attr.data.foreach_set("value", np.clip(np.asarray(values, dtype=np.float32), 0, 1).ravel())


def painted(name, base, layers, rough=.32, coat=.6):
    """带花纹的瓷釉：底色上按顶点属性一层层叠色。layers 是 [(属性名, 颜色), ...]，
    属性用 paint() 写；没写过这个属性的部件读出来是 0，就是底色。"""
    m, nt, out = mat(name)
    b = N(nt, "ShaderNodeBsdfPrincipled", **{"Roughness": rough, "Coat Weight": coat, "Coat Roughness": .16})
    b.inputs["Base Color"].default_value = (*base, 1)
    color = None
    for key, rgb in layers:
        attr = nt.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = key
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(attr.outputs["Fac"], mix.inputs["Factor"])
        if color is None:
            mix.inputs["A"].default_value = (*base, 1)
        else:
            nt.links.new(color, mix.inputs["A"])
        mix.inputs["B"].default_value = (*rgb, 1)
        color = mix.outputs["Result"]
    if color is not None:
        nt.links.new(color, b.inputs["Base Color"])
    nt.links.new(b.outputs[0], out.inputs[0])
    return m


# ── 灯 ──
def _aim(ob, at, look):
    ob.location = at
    ob.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()


def _lamp(name, data):
    ob = bpy.data.objects.new(name, data)
    S.collection.objects.link(ob)
    return ob


def area(at, look, size, watts, color=(1, .96, .9)):
    """一块柔光:size 是 (宽, 高),给一个数就是圆的。"""
    light = bpy.data.lights.new("area", "AREA")
    light.energy, light.color = watts, color
    if isinstance(size, (tuple, list)):
        light.shape, light.size, light.size_y = "RECTANGLE", *size
    else:
        light.shape, light.size = "DISK", size
    ob = _lamp("area", light)
    _aim(ob, at, look)
    return ob


def point(at, watts, color=(1, 1, 1), radius=.1, name="point"):
    """一个点光源,放在物件自己里头当"内发光"用(灯芯、灯丝、火苗旁边提一口气)。"""
    light = bpy.data.lights.new(name, "POINT")
    light.energy, light.color, light.shadow_soft_size = watts, color, radius
    ob = _lamp(name, light)
    ob.location = at
    return ob


def shadow_only(ob):
    """只留影子:挡光但自己拍不到(窗格、栏杆投影这类)。"""
    ob.visible_camera = ob.visible_glossy = ob.visible_transmission = ob.visible_diffuse = False
    return ob


# ── 相机 ──
def camera(at, look, lens=66, focus=None, fstop=None, tall=True):
    """focus 是对焦的那一点;fstop 越小,前后虚得越厉害(从 .3 左右试起)。"""
    c = bpy.data.cameras.new("cam")
    ob = _lamp("cam", c)
    S.camera = ob
    _aim(ob, at, look)
    c.lens, c.sensor_fit = lens, "VERTICAL" if tall else "HORIZONTAL"
    c.sensor_width = c.sensor_height = 36
    if fstop:
        c.dof.use_dof, c.dof.aperture_fstop = True, fstop
        c.dof.focus_distance = (Vector(focus or look) - Vector(at)).length
    return ob
