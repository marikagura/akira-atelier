"""吕库古杯：白天像放久了的玉，夜里灯绕到后头，一下子变红。杯身缠着葡萄藤。

这是一只真实存在的杯子：四世纪的罗马玻璃杯，藏在大英博物馆，玻璃里混了极细的金、银颗粒，
反射光下发绿，透射光下发红。

取自一段梦：梦里这只杯子换个打光就换了颜色。
动作：一盏灯从它背后走过去，白天绿的红一下，夜里红的绿一下。
"""
import math

import numpy as np
from mathutils import Vector

import motion
from motion import lerp, ss
from relief import box_blur, vine_relief
from stage import N, attr_mesh, g, grid, lathe2, mat, plain, point, sm_, tube

DEFAULTS = {"look": 15, "turn": -9, "size": .50, "tz": .20}


def action(night):
    lamp = [lerp(-1.35, 1.35, i / 12) for i in range(13)]        # 灯在左右哪儿
    act = {"seconds": 1.65, "steps": [None] + lamp[1:-1] + [None], "rest": lamp[0],
           "run": lambda t: 12 * lerp(t / 1.65, ss(t / 1.65), .5), "soft": True,
           # 这一格光晕有几成：白天灯走到当中最亮，夜里当中最暗
           "level": (lambda q: 1 - math.exp(-(q / .62) ** 2)) if night else (lambda q: math.exp(-(q / .62) ** 2))}
    if not night:
        act.update(halo=((0, .20), 1.5, (246, 120, 108), .34),
                   dim=lambda t: .07 * math.exp(-((t - .82) / .34) ** 2))
    return act


def _glass_set(nt, day):
    """双色玻璃的一套颜色（day：绿的那套；不是就是红的）。回着色器的输出口。"""
    L = nt.links.new
    bsdf = N(nt, "ShaderNodeBsdfPrincipled",
             **{"Base Color": (.235, .335, .150, 1) if day else (.40, .012, .016, 1), "Roughness": .24,
                "Subsurface Weight": .35 if day else .2, "Coat Weight": .6, "Coat Roughness": .10})
    noise_n = N(nt, "ShaderNodeTexNoise", Scale=2.4, Detail=5)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    L(coord.outputs["Object"], noise_n.inputs["Vector"])
    base = nt.nodes.new("ShaderNodeMix")
    base.data_type = "RGBA"
    base.inputs["A"].default_value, base.inputs["B"].default_value = (
        ((.175, .275, .115, 1), (.345, .430, .215, 1)) if day else ((.20, .004, .012, 1), (.50, .012, .022, 1)))
    L(noise_n.outputs[0], base.inputs["Factor"])
    L(base.outputs["Result"], bsdf.inputs["Base Color"])

    glow = None
    if not day:
        bsdf.inputs["Emission Color"].default_value = (1, .020, .030, 1)
        facing = N(nt, "ShaderNodeLayerWeight", Blend=.42)
        glow = nt.nodes.new("ShaderNodeMapRange")
        glow.inputs[3].default_value, glow.inputs[4].default_value = g("em", .16), .02
        L(facing.outputs["Facing"], glow.inputs[0])
        L(glow.outputs[0], bsdf.inputs["Emission Strength"])

    def attribute(name):
        node = nt.nodes.new("ShaderNodeAttribute")
        node.attribute_name = name
        return node.outputs["Fac"]

    def remap(socket, low, high):
        node = nt.nodes.new("ShaderNodeMapRange")
        node.inputs[3].default_value, node.inputs[4].default_value = low, high
        L(socket, node.inputs[0])
        return node.outputs[0]

    rel, cav = attribute("rel"), attribute("cav")
    lifted = nt.nodes.new("ShaderNodeMix")
    lifted.data_type = "RGBA"
    L(remap(rel, 0., g("lift_", .62)), lifted.inputs["Factor"])
    L(base.outputs["Result"], lifted.inputs["A"])
    lifted.inputs["B"].default_value = (.50, .60, .335, 1) if day else (.80, .045, .040, 1)

    shaded = nt.nodes.new("ShaderNodeMix")
    shaded.data_type = "RGBA"
    shaded.blend_type = "MULTIPLY"
    L(remap(cav, 0., g("cav_", .72)), shaded.inputs["Factor"])
    L(lifted.outputs["Result"], shaded.inputs["A"])
    shaded.inputs["B"].default_value = (.36, .46, .30, 1) if day else (.42, .16, .20, 1)
    L(shaded.outputs["Result"], bsdf.inputs["Base Color"])

    if not day:
        total = nt.nodes.new("ShaderNodeMath")
        total.operation = "MULTIPLY"
        L(glow.outputs[0], total.inputs[0])
        by_relief = nt.nodes.new("ShaderNodeMath")
        by_relief.operation = "MULTIPLY"
        L(remap(rel, 1., 2.0), by_relief.inputs[0])
        L(remap(cav, 1., .30), by_relief.inputs[1])
        L(by_relief.outputs[0], total.inputs[1])
        L(total.outputs[0], bsdf.inputs["Emission Strength"])

    return bsdf.outputs[0]


def _dichroic(day):
    """双色玻璃：底色带一点噪声的深浅；两个顶点属性 rel（隆起多少）和 cav（贴着花纹的暗沟）
    把隆起处提亮、轮廓边压暗。夜里自己发光，正对镜头的地方亮、侧边暗。
    没有这两个属性的部件（内壁）读出来是 0，不受影响。"""
    m, nt, out = mat("dichro")
    nt.links.new(_glass_set(nt, day), out.inputs[0])
    return m


def _dichroic_behind(day, size):
    """做动作用：绿、红两套按灯走到哪儿掺在一起，灯走到哪儿那一块先变。
    回 (料子, [灯在左右哪儿, 多亮, 照多宽] 三个可以改的值节点)。"""
    m, nt, out = mat("dichro")
    L = nt.links.new
    lamp = [nt.nodes.new("ShaderNodeValue") for _ in range(3)]
    for node, value in zip(lamp, (0., 0. if day else 1., 1.1)):
        node.outputs[0].default_value = value

    def math_node(op, a, b=0.):
        node = nt.nodes.new("ShaderNodeMath")
        node.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                node.inputs[i].default_value = v
            else:
                L(v, node.inputs[i])
        return node.outputs[0]

    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    L(coord.outputs["Object"], sep.inputs[0])
    off = math_node("DIVIDE", math_node("SUBTRACT", math_node("DIVIDE", sep.outputs[0], size), lamp[0].outputs[0]),
                    lamp[2].outputs[0])
    spot = math_node("EXPONENT", math_node("MULTIPLY", math_node("MULTIPLY", off, off), -1.))
    red = math_node("MINIMUM", math_node("MULTIPLY", spot, math_node("MULTIPLY", lamp[1].outputs[0], 1.7)), 1.)
    mix = nt.nodes.new("ShaderNodeMixShader")
    L(red, mix.inputs[0])
    L(_glass_set(nt, True), mix.inputs[1])
    L(_glass_set(nt, False), mix.inputs[2])
    L(mix.outputs[0], out.inputs[0])
    return m, lamp


def build(own, night):
    day = not night
    metal = plain("metal", (.955, .935, .905) if day else (1., .735, .385), rough=.13, metal=1)
    if motion.acting:
        glass, (lamp_at, lamp_power, lamp_wide) = _dichroic_behind(day, g("size", DEFAULTS["size"]))
    else:
        glass = _dichroic(day)

    # 杯身外壁的侧影 (半径, 高度)，先磨圆
    profile = sm_([(.0, -.98), (.26, -.96), (.50, -.84), (.68, -.58), (.80, -.20), (.875, .24), (.92, .70),
                   (.95, 1.10)], 10)

    def radius_at(z):
        return float(np.interp(z, [p[1] for p in profile], [p[0] for p in profile]))

    # 内壁
    own(lathe2([(.95, 1.10), (.90, 1.12), (.86, .70), (.80, .24), (.70, -.20), (.0, -.70)], glass, "inner", 144, 1))

    # 外壁：按侧影的弧长均匀取行，算出高低图，再沿每一行的法线隆起来
    q = np.array(profile, float)
    arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    rows, cols = g("nr", 560), g("nc", 1500)
    ts = np.linspace(.004, arc[-1], rows)
    pr, pz = np.interp(ts, arc, q[:, 0]), np.interp(ts, arc, q[:, 1])
    tr, tz = np.gradient(pr, ts), np.gradient(pz, ts)
    length = np.hypot(tr, tz)
    nr, nz = tz / length, -tr / length

    theta = np.linspace(-math.pi, math.pi, cols, endpoint=False)
    raw = vine_relief(theta, pz, np.maximum(pr, .05), lip=g("lip", 0))
    height = box_blur(raw, 1)
    cavity = np.clip((box_blur(raw, 6) - height) / .016, 0, 1)
    angle = theta - math.pi / 2          # 图的正中（角度 0）转到正对镜头
    rr = pr[:, None] + nr[:, None] * height
    zz = pz[:, None] + nz[:, None] * height
    index = np.arange(rows * cols).reshape(rows, cols)
    faces = np.stack([index[:-1], np.roll(index, -1, 1)[:-1], np.roll(index, -1, 1)[1:], index[1:]], -1).reshape(-1, 4)
    verts = np.stack([rr * np.cos(angle)[None], rr * np.sin(angle)[None], zz], -1).reshape(-1, 3)
    own(attr_mesh(verts, faces, glass, "bowl", rel=np.clip(height / .050, 0, 1), cav=cavity))

    def petal(at, run, width0, m, name, ridge=.030, nu=16, nv=28, power=1.7, round_=.62):
        """一枚实心小瓣：当中起一道脊，两面往下斜，尖收住。at(v, x, up) 回那一点。"""
        def f(u, v):
            x = u * 2 - 1
            w = width0 * max(0., math.cos(math.pi / 2 * v ** power)) ** round_
            up = .004 + ridge * (.78 * (1 - math.sqrt(x * x + .006))
                                 + .30 * math.sqrt(max(0., 1 - x * x))) * (1 - .40 * v)
            return at(v * run, x * w, up)
        return own(grid(f, nu, nv, m, name))

    # 镀金口沿
    own(lathe2([(.945, 1.05), (.975, 1.06), (.985, 1.10), (.975, 1.15), (.945, 1.17), (.915, 1.16), (.905, 1.10)],
               metal, "rim", 144, 4))
    if g("lip", 0) == 0:
        # 口沿下面一道细金圈，挂一圈细金线弯出来的弧形花边
        own(lathe2([(.944, .990), (.958, .995), (.962, 1.004), (.958, 1.013), (.944, 1.018)], metal, "rim2", 144, 4))
        arcs = 26
        half = math.pi / arcs
        points = [(-math.pi / 2 + (2 * k + 1) * half + half * math.sin(t), 1.0 - .115 * max(0., math.cos(t)) ** .75)
                  for k in range(arcs) for t in [math.pi * (j / 16 - .5) for j in range(16)]]
        own(tube([Vector(((radius_at(z) + .012) * math.cos(a), (radius_at(z) + .012) * math.sin(a), z))
                  for a, z in points], .0115, metal, 10, "lamb"))

    # 镀金高脚，脚面上铺一圈大瓣
    own(lathe2([(0, -.90), (.20, -.92), (.34, -.90), (.30, -.98), (.16, -1.05), (.12, -1.14), (.19, -1.20),
                (.21, -1.24), (.18, -1.28), (.115, -1.33), (.12, -1.44), (.22, -1.58), (.44, -1.70), (.66, -1.78),
                (.74, -1.83), (.75, -1.89), (.70, -1.93), (0, -1.93)], metal, "foot", 120, 5))

    def foot_z(r):
        return float(np.interp(r, [.12, .22, .44, .66, .74], [-1.44, -1.58, -1.70, -1.78, -1.83]))

    for k in range(10):
        a = 2 * math.pi * k / 10 - math.pi / 2

        def at(v, x, h, c=math.cos(a), s=math.sin(a)):
            r = .20 + v
            x *= .42 + 1.5 * v
            return Vector((r * c - x * s, r * s + x * c, foot_z(r) + .006 + h * .9))

        petal(at, .47, .150, metal, "footleaf", .052, 18, 36, round_=.70)

    if night or motion.acting:
        own(point((0, 0, .30), g("pw", 5.), (1, .16, .08), .3))

    def act(q):              # q：灯走到左右哪儿（-1.35 到 1.35），走到当中时白天最红、夜里最绿
        power = math.exp(-(q / .62) ** 2) if day else 1 - math.exp(-(q / .62) ** 2)
        x = q * 1.1 if day else -math.copysign(2.1 * math.exp(-(q / .5) ** 2), q or 1)
        lamp_at.outputs[0].default_value = x
        lamp_power.outputs[0].default_value = power
        lamp_wide.outputs[0].default_value = 1.15 if day else 1.5
        motion.set_lamps(power, (x * .55, 0, 0))

    return {"act": act, **({"halo": ((0, .20), 1.5, (206, 28, 32), .24)} if night else {})}
