"""油灯：金属灯座和灯头，酒红玻璃的油肚子，细长的玻璃罩，一只圈把手和指托。
白天灭着，夜里点着。
动作：白天点着，晃两下，拧灭；夜里拨暗一点，再拨亮。

取自一段梦：梦停在有人摆弄灯芯的那一刻。
"""
import math

from mathutils import Matrix, Vector

from motion import find, lerp, lit, pose, set_lamps, set_room, show, ss
from stage import N, bz, g, lathe2, mat, plain, point, thin_glass, tube, turn

DEFAULTS = {"look": 13, "turn": 0, "size": .42, "tz": -.08}


def action(night):
    """steps 是火苗多高；run 是每一刻放第几格。"""
    if night:
        steps = [.3, .45, .6, .75, .9, 1., 1.12]

        def height(t):
            a = 1 - .66 * ss(t, .05, .50)
            if t < .68:
                return a
            if t < 1.12:
                return lerp(.34, 1.12, ss(t, .68, 1.12))
            return lerp(1.12, 1., ss(t, 1.12, 1.60)) + .02 * math.sin(t * 29) * (1 - ss(t, 1.3, 1.75))

        return {"seconds": 1.9, "steps": steps, "rest": 1., "run": lambda t: find(steps, height(t)), "soft": True}

    steps = [0, .15, .3, .45, .6, .75, .9, 1.]

    def height(t):
        if t < .30:
            return ss(t, 0, .30)
        down = 1 - ss(t, 1.35, 1.85)
        flicker = .90 + .10 * math.cos((t - .30) * 9) * math.exp(-(t - .30) * 2.2) \
            + .035 * math.sin(t * 23) + .025 * math.sin(t * 37 + 1)
        return max(0., flicker * down)

    return {"seconds": 1.9, "steps": steps, "rest": 0, "run": lambda t: find(steps, height(t)), "soft": True,
            "lit": True, "halo": ((0, 1.02), 1.55, (255, 236, 206), .55), "dim": lambda t: .13 * min(1, height(t))}


def build(own, night):
    day = not night
    on = lit(night)
    flame = None
    metal = plain("metal", (.955, .935, .905) if day else (1., .735, .385), rough=.13, metal=1)

    # 灯座
    own(lathe2([(0, -2.05), (.92, -2.05), (1.02, -2.03), (1.06, -1.98), (1.03, -1.93), (.94, -1.92), (.86, -1.95),
                (.55, -1.90), (.30, -1.78), (.19, -1.62), (.165, -1.48), (.21, -1.42), (.235, -1.38), (.21, -1.34),
                (.165, -1.31), (.21, -1.24), (.33, -1.18), (.36, -1.14), (.33, -1.11)], metal, "base", 120, 5))

    # 油肚子：酒红玻璃，腰上一道箍
    ruby, nt, out = mat("ruby")
    bsdf = N(nt, "ShaderNodeBsdfPrincipled",
             **{"Base Color": (.34, .010, .030, 1) if day else (.42, .016, .042, 1), "Roughness": .05, "IOR": 1.5,
                "Transmission Weight": .55, "Coat Weight": 1., "Coat Roughness": .02})
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    own(turn([(.0, -1.13), (.30, -1.12), (.56, -1.02), (.76, -.82), (.84, -.58), (.80, -.34), (.62, -.12),
              (.40, .00), (.30, .04)], ruby, "belly", 120, 10))
    own(lathe2([(.845, -.62), (.868, -.60), (.868, -.56), (.845, -.54)], metal, "belt", 120, 3))

    # 灯头、灯芯管、托玻璃罩的一圈爪子
    own(lathe2([(.28, .02), (.34, .03), (.36, .07), (.34, .12), (.30, .14), (.30, .22), (.40, .25), (.455, .28),
                (.455, .34), (.40, .36), (.44, .40), (.46, .46), (.43, .50), (.30, .51), (.10, .515)],
               metal, "burner", 96, 4))
    own(lathe2([(.0, .50), (.10, .50), (.10, .66), (.075, .68), (0, .68)], metal, "wickt", 40, 3))
    for k in range(16):
        a = 2 * math.pi * k / 16
        own(tube([Vector((.452 * math.cos(a), .452 * math.sin(a), .40)),
                  Vector((.505 * math.cos(a), .505 * math.sin(a), .52)),
                  Vector((.470 * math.cos(a), .470 * math.sin(a), .62))],
                 lambda q: .016 * (1 - .5 * q), metal, 8, "claw"))

    # 调灯芯的小轮，轮沿带齿
    own(tube([Vector((.30, 0, .18)), Vector((.62, 0, .18))], .022, metal, 12, "stem"))
    wheel = own(lathe2([(0, -.03), (.10, -.03), (.115, -.015), (.115, .015), (.10, .03), (0, .03)], metal, "wheel",
                       48, 3, lambda z, a: 1 + .05 * math.cos(18 * a)))
    wheel.location = (.66, 0, .18)
    wheel.rotation_euler = (0, math.radians(90), 0)

    # 玻璃罩
    own(turn([(.40, .50), (.47, .62), (.54, .82), (.555, 1.00), (.50, 1.22), (.39, 1.44), (.315, 1.66),
              (.285, 1.95), (.280, 2.35), (.295, 2.42), (.305, 2.44)], thin_glass("chimney"), "chimney", 96, 10))

    # 圈把手和指托
    handle = bz([(-.80, -.62), (-1.10, -.40), (-1.52, -.52), (-1.46, -.94), (-1.40, -1.32), (-.96, -1.34),
                 (-.72, -1.02)], 30)
    own(tube([Vector((x, 0, z)) for x, z in handle], lambda q: .052 - .012 * math.sin(math.pi * q), metal, 16, "handle"))
    thumb = bz([(-1.42, -.62), (-1.62, -.44), (-1.52, -.24), (-1.34, -.28)], 16)
    own(tube([Vector((x, 0, z)) for x, z in thumb], lambda q: .040 * (1 - .4 * q), metal, 12, "thumb"))

    # 灯芯
    own(lathe2([(0, .66), (.060, .66), (.060, .76), (0, .77)],
               plain("wick", (.05, .03, .03) if on else (.80, .76, .72), rough=.95), "wick", 24, 2))

    if on:
        # 火苗：中间偏黄、边缘偏橙（按观察角度混色），不投影子
        fire, fnt, fout = mat("fire")
        emit = N(fnt, "ShaderNodeEmission", Strength=g("fs", 5.))
        weight = N(fnt, "ShaderNodeLayerWeight", Blend=.5)
        mix = fnt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value, mix.inputs["B"].default_value = (1, .82, .46, 1), (1, .36, .08, 1)
        fnt.links.new(weight.outputs["Facing"], mix.inputs["Factor"])
        fnt.links.new(mix.outputs["Result"], emit.inputs["Color"])
        fnt.links.new(emit.outputs[0], fout.inputs[0])
        flame = own(lathe2([(0, .745), (.050, .755), (.115, .83), (.150, .94), (.140, 1.06), (.100, 1.19),
                            (.055, 1.32), (.020, 1.42), (0, 1.46)], fire, "fire", 40, 6))
        flame.visible_shadow = False
        own(point((0, -.25, 1.0), g("pw", 26. if night else 60.), (1, .58, .26), .12))

    def act(s):              # s：火苗多高，0 是灭了
        if day:
            set_room(1 - .12 * min(1., s))
        if s < .02:
            show(flame, False)
            set_lamps(0.)
            pose()
            return
        show(flame, True)
        set_lamps(s ** 1.3)
        wide = .55 + .45 * min(1.15, s)
        stretch = (Matrix.Translation((0, 0, .745)) @ Matrix.Diagonal((wide, wide, .25 + .75 * s, 1))
                   @ Matrix.Translation((0, 0, -.745)))
        pose(lambda o: stretch if o == flame else None)

    return {"act": act, **({"halo": ((0, 1.02), 1.55, (255, 164, 80), .42)} if night else {})}
