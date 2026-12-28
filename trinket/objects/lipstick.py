"""口红：一支带细竖纹的金属管，膏体旋出来一截、斜斜的头；盖子搁在旁边。
动作：旋下去，停一下，再旋上来，底下那一截管子跟着拧。
"""
import math

from mathutils import Matrix

import motion
from stage import basket, grid, lacq, lathe2, plain, put_in

DEFAULTS = {"turn": -34, "size": .44, "flat": .6}


def action(night):
    def step(t):
        """放第几格（0 到 40）：旋下去，停一下，旋回来，回来略慢一点。"""
        return min(40., t * 60) if t < .80 else max(0., 40 - (t - .80) * 60 * .92)

    # 每一格旋下去多少（0 到 1）：两头慢当中快
    steps = [.5 - .5 * math.cos(math.pi * i / 40) for i in range(41)]
    return {"seconds": .80 + 40 / 60 / .92 + .02, "steps": steps, "rest": 0., "run": step,
            # 膏体在挪，影子也要一串
            "shadow_steps": [i / 15 for i in range(16)],
            "shadow_run": lambda t: 15 * (.5 - .5 * math.cos(math.pi * step(t) / 40))}


def build(own, night):
    day = not night
    metal = plain("metal", (.955, .935, .905) if day else (1., .735, .385), rough=.13, metal=1)
    wax = lacq("lip", (.30, .010, .032) if day else (.34, .014, .040), rough=.28, coat=.35, sub=.06)

    def ridges(z, a):                  # 四十道细竖纹
        return 1. + .020 * math.cos(40 * a)

    stick = own(basket("stick"))
    stick.location = (-.30, 0, 0)
    cap = own(basket("lid"))
    cap.location, cap.rotation_euler = (1.35, .0, -.55), (0, math.radians(38), 0)
    in_stick, in_cap = put_in(stick), put_in(cap)

    # 管子。做动作时分成上下两截，只有下面那截跟着拧
    in_stick(lathe2([(0, -2.0), (.40, -2.0), (.45, -1.97), (.46, -1.92), (.44, -1.88)], metal, "tube0", 96, 4))
    top = -1.14 if motion.acting else -.52
    lower = in_stick(lathe2([(.435, -1.88), (.435, top)], metal, "tube", 240, 6, ridges))
    if motion.acting:
        in_stick(lathe2([(.435, -1.14), (.435, -.52)], metal, "tubeup", 240, 6, ridges))
    in_stick(lathe2([(.44, -.52), (.462, -.49), (.462, -.43), (.445, -.40), (.36, -.385), (.355, .30), (.37, .315),
                     (.37, .345), (.345, .36), (.31, .36)], metal, "inner", 96, 4))
    in_stick(lathe2([(.446, -1.20), (.470, -1.185), (.470, -1.095), (.446, -1.08)], metal, "girdle", 96, 3))

    # 膏体：直的一段，顶上一个斜切的圆头
    radius = .298

    def bullet_point(u, v):
        a = 2 * math.pi * u
        lean = .44 * math.cos(a - math.radians(25))
        if v < .5:
            r, z = radius, .33 + (1.18 + lean - .06 - .33) * (v / .5)
        else:
            q = (v - .5) / .5
            r = radius * math.cos(q * math.pi / 2) ** .55
            z = 1.18 + lean * (r / radius) - .06 + .10 * math.sin(q * math.pi / 2)
        return r * math.cos(a), r * math.sin(a), z

    bullet = in_stick(grid(bullet_point, 96, 60, wax, "bullet", closed=True))

    # 盖子
    in_cap(lathe2([(0, .92), (.40, .92), (.455, .89), (.470, .84), (.455, .80)], metal, "cap0", 96, 4))
    in_cap(lathe2([(.450, .80), (.450, -.72)], metal, "cap", 240, 6, ridges))
    in_cap(lathe2([(.455, -.72), (.476, -.75), (.476, -.82), (.455, -.85), (.41, -.85), (.40, -.60), (.0, -.58)],
                  metal, "capr", 96, 3))

    def act(d):                        # d：旋下去多少（0 到 1）
        twist = (Matrix.Translation((-.30, 0, 0)) @ Matrix.Rotation(math.radians(-66 * d), 4, "Z")
                 @ Matrix.Translation((.30, 0, 0)))
        sink = Matrix.Translation((0, 0, -1.22 * d))
        motion.pose(lambda o: twist if o == lower else sink if o == bullet else None)

    return {"act": act}
