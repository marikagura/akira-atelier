"""一小管镭：细玻璃管里一撮白粉末和几粒碎屑，软木塞上滴着酒红的蜡，贴一张标签。
白天是白的，夜里发蓝光。
动作：白天屋里暗下来，它亮；夜里先暗到一成，再亮上来。
"""
import math
import os
import random

import bpy
from mathutils import Vector

import motion
from motion import lerp, lit, set_lamps, set_room, ss
from stage import N, beads, g, grid, lacq, lathe2, mat, plain, point, thin_glass, tube, turn

DEFAULTS = {"turn": 40, "size": .46, "flat": .55}

LABEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vial_label.png")


def action(night):
    """白天：格子是粉末里亮点的几种样子，一种接一种。夜里：格子按亮度排，0、1 比静着亮，2 就是静着，
    往后七成、三成、一成。"""
    if night:
        shades = [3, 2, None, -.70, -.34, -.10]          # 传给 act 的值（负数是几成亮）
        glow_level = {3: 1.55, 2: 1.75, -.70: .70, -.34: .36, -.10: .12}

        def step(t):
            if t < .62:
                return lerp(2, 5, ss(t, 0, .55))
            if t < 1.15:
                return lerp(5, 1, ss(t, .66, 1.15))
            return lerp(1, 0, ss(t, 1.15, 1.45)) if t < 1.45 else lerp(0, 2, ss(t, 1.45, 2.0))

        return {"seconds": 2.0, "steps": shades, "rest": "still", "run": step, "soft": True,
                "level": glow_level.get}
    return {"seconds": 2.0, "steps": [None, 0, 1, 2, 3, 4, None], "rest": "still",
            "run": lambda t: 6 * lerp(t / 2.0, ss(t / 2.0), .25), "soft": True, "lit": True,
            # 白天亮起来纸上那团蓝光，比静图的光晕铺得开一点
            "halo": ((0, -1.45), 1.7, (150, 190, 255), .52), "spread": 1.12, "level": lambda q: 1.,
            "dim": lambda t: .34 * ss(t, 0, .45) * (1 - ss(t, 1.45, 2.0))}


def build(own, night):
    day = not night
    on = lit(night)

    # 玻璃管
    glass = thin_glass("tube", (.50, .52, .58) if day else (.60, .66, .86), (.985, .985, .985))
    own(turn([(0, -2.0), (.18, -1.985), (.34, -1.90), (.42, -1.74), (.44, -1.55), (.44, -1.55), (.44, 1.25),
              (.44, 1.25), (.42, 1.34), (.35, 1.42), (.33, 1.50), (.33, 1.50), (.33, 1.66), (.33, 1.66), (.39, 1.69),
              (.395, 1.73), (.37, 1.76)], glass, "glass", 96, 8))

    # 粉末：一层细噪声的疙瘩；点亮时噪声同时决定哪儿亮
    powder, nt, out = mat("radium")
    bsdf = N(nt, "ShaderNodeBsdfPrincipled",
             **{"Base Color": (.55, .75, .95, 1) if on else (.97, .955, .90, 1), "Roughness": .95})
    noise_n = N(nt, "ShaderNodeTexNoise", Scale=26, Detail=8, Roughness=.75)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(coord.outputs["Object"], noise_n.inputs["Vector"])
    bump = N(nt, "ShaderNodeBump", Strength=.8, Distance=.05)
    nt.links.new(noise_n.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    ramp = None
    if on:
        bsdf.inputs["Emission Color"].default_value = (.12, .42, 1, 1)
        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.inputs[1].default_value, ramp.inputs[2].default_value = .35, .68
        ramp.inputs[3].default_value, ramp.inputs[4].default_value = .9, 3.4
        nt.links.new(noise_n.outputs[0], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], bsdf.inputs["Emission Strength"])
    else:
        bsdf.inputs["Emission Color"].default_value = (1, .985, .94, 1)
        bsdf.inputs["Emission Strength"].default_value = .16
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    if motion.acting:
        noise_n.noise_dimensions = "4D"            # 多出来的那一维用来换亮点的样子
    own(turn([(0, -1.955), (.16, -1.94), (.31, -1.865), (.385, -1.73), (.405, -1.55), (.405, -1.55), (.405, -1.06),
              (.405, -1.06), (.36, -.985), (.20, -.93), (0, -.905)], powder, "powder", 72, 8))
    random.seed(7)
    flecks = [(random.uniform(math.pi, 2 * math.pi), -1.0 + abs(random.gauss(0, .42))) for _ in range(60)]
    own(beads([Vector((.395 * math.cos(a), .395 * math.sin(a), z)) for a, z in flecks],
              lambda t: .010 + .012 * ((t * 977) % 1), powder, "grain", 8, 6))

    # 软木塞、蜡封、往下淌的几道蜡
    cork = plain("cork", (.46, .30, .19) if day else (.30, .20, .15), rough=.85)
    own(turn([(0, 1.44), (.315, 1.44), (.325, 1.50), (.325, 1.50), (.345, 1.92), (.345, 1.92), (.325, 1.96),
              (0, 1.965)], cork, "cork", 64, 4))
    wax = lacq("wax", (.215, .008, .026) if day else (.27, .012, .034), rough=.22, coat=.6, sub=.05)
    own(turn([(0, 2.015), (.24, 2.01), (.355, 1.965), (.385, 1.90), (.372, 1.82), (.385, 1.76), (.40, 1.70)], wax,
             "wax", 96, 8, lambda z, a: 1 + (.030 * math.sin(3 * a + 1) + .020 * math.sin(7 * a)) * max(0, (1.95 - z) / .25)))
    for a, length in ((-1.9, .30), (-1.2, .18), (-.7, .36), (-2.5, .16)):
        own(tube([Vector((.415 * math.cos(a), .415 * math.sin(a), 1.78)),
                  Vector((.400 * math.cos(a), .400 * math.sin(a), 1.68 - length * .4)),
                  Vector((.450 * math.cos(a), .450 * math.sin(a), 1.62 - length))],
                 lambda q: .046 + .018 * q, wax, 12, "run"))

    # 标签：朝镜头那一面的一段弧，贴一张图
    paper, pt, pout = mat("label")
    face = N(pt, "ShaderNodeBsdfPrincipled", Roughness=.85)
    image = pt.nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(LABEL)
    pt.links.new(image.outputs[0], face.inputs["Base Color"])
    pt.links.new(face.outputs[0], pout.inputs[0])
    a0, a1 = math.radians(-90 - 62), math.radians(-90 + 62)
    label = grid(lambda u, v: (.449 * math.cos(a0 + (a1 - a0) * u), .449 * math.sin(a0 + (a1 - a0) * u),
                               -.42 + 1.12 * v), 40, 4, paper, "label")
    layer = label.data.uv_layers.new(name="UVMap")
    for loop in label.data.loops:
        i = loop.vertex_index
        layer.data[loop.index].uv = ((i % 41) / 40, (i // 41) / 4)
    own(label)

    if on:
        own(point((0, -.75, -1.45), g("pw", 7. if night else 16.), (.22, .50, 1), .25))

    def act(w):                        # w ≥ 0：第几种亮点样子；w < 0：只有 -w 成亮
        bright = -w if w < 0 else g("kl", .95 if night else .62)
        if day:
            set_room(.42)
        noise_n.inputs["W"].default_value = max(0., w) * .55
        ramp.inputs[3].default_value, ramp.inputs[4].default_value = .9 * bright, 3.4 * bright
        set_lamps(bright)

    return {"act": act, **({"halo": ((0, -1.45), 1.7, (64, 124, 255), .46)} if night else {})}
