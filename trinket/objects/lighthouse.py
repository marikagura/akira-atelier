"""灯塔：白珐琅塔身，三道白、两道酒红，顶上一圈栏杆、一间玻璃灯室和金属尖顶。
夜里灯室里的透镜亮起来。
动作：灯亮到头，一道光从左扫到右，灭。夜里本来亮着，只扫那道光。

取自一段梦：梦在灯塔底下收尾。
"""
import math

from mathutils import Vector

from motion import lerp, lit, set_glow, set_lamps, set_room, ss
from stage import ball, emission, g, lacq, lathe2, obj, plain, point, thin_glass, tube, turn

DEFAULTS = {"look": 16, "turn": 9, "size": .44, "tx": 0., "tz": -.10}


def action(night):
    def on(t):
        return ss(t, 0, .22) * (1 - ss(t, 1.30, 1.75))

    act = {"seconds": 1.8,
           # 光柱不进 Blender，后期画在页面上：从灯室 (x, z) 出来，turn 是朝哪边（弧度，屏幕坐标）
           "beam": {"at": (0, 1.55), "turn": lambda t: lerp(-2.75, -.38, ss(t, .10, 1.50)), "power": on}}
    if not night:
        act.update(steps=[None, .35, 1.], rest="still", run=lambda t: 2 * on(t), soft=True, lit=True,
                   halo=((0, 1.55), 1.7, (255, 242, 216), .55), dim=lambda t: .20 * on(t))
    return act


def build(own, night):
    day = not night
    on = lit(night)          # 夜里总亮着；白天只有做动作的时候点
    metal = plain("metal", (.955, .935, .905) if day else (1., .735, .385), rough=.13, metal=1)
    wine = lacq("wine", (.165, .010, .028) if day else (.21, .014, .036))
    ebony = lacq("ebony", (.018, .012, .014) if day else (.030, .022, .028), rough=.22)
    enamel = lacq("enamel", (.90, .885, .865) if day else (.74, .72, .77), rough=.22, coat=.8, sub=.05)

    def radius_at(z):
        """塔身半径随高度收窄。"""
        return .66 - .235 * (z + 1.55) / 2.55

    # 底座（名字带下划线，避免被场景清理按 'plinth' 删掉）
    own(turn([(0, -2.05), (.98, -2.05), (1.02, -2.0), (1.0, -1.93), (.88, -1.90), (.88, -1.90), (.84, -1.80),
              (.80, -1.74), (.80, -1.74), (.74, -1.70), (.70, -1.62), (.67, -1.56)], metal, "plinth_", 120, 6))
    # 塔身五段，白、酒红交替；相邻两段共用同一个半径函数，接缝对得上
    for i, (z0, z1) in enumerate(((-1.56, -1.05), (-1.05, -.54), (-.54, -.03), (-.03, .48), (.48, .99))):
        own(lathe2([(radius_at(z0), z0), (radius_at(z1), z1)], (enamel, wine)[i % 2], "tower", 128, 8))

    # 灯室下面挑出来的那圈檐，加两道栏杆
    own(turn([(.42, .98), (.44, 1.0), (.52, 1.04), (.60, 1.08), (.64, 1.10), (.64, 1.10), (.64, 1.16),
              (.64, 1.16), (.60, 1.18), (0, 1.18)], metal, "gallery", 120, 5))
    for k in range(20):
        a = 2 * math.pi * k / 20
        own(tube([Vector((.60 * math.cos(a), .60 * math.sin(a), 1.17)),
                  Vector((.60 * math.cos(a), .60 * math.sin(a), 1.44))], .011, metal, 8, "baluster"))
    for z in (1.44, 1.31):
        ring = [Vector((.60 * math.cos(2 * math.pi * i / 100), .60 * math.sin(2 * math.pi * i / 100), z))
                for i in range(101)]
        own(tube(ring, .014 if z > 1.4 else .008, metal, 8, "rail"))

    # 灯室：窗台、薄玻璃筒、八根窗棂
    own(turn([(0, 1.18), (.36, 1.18), (.37, 1.24), (.37, 1.24), (.35, 1.27), (0, 1.27)], metal, "sill", 72, 4))
    own(lathe2([(.33, 1.26), (.33, 1.84)],
               thin_glass("lantern", (.58, .60, .66) if day else (.80, .66, .44), (.98, .98, .98)), "lantern", 72, 4))
    for k in range(8):
        a = 2 * math.pi * (k + .5) / 8
        own(tube([Vector((.335 * math.cos(a), .335 * math.sin(a), 1.25)),
                  Vector((.335 * math.cos(a), .335 * math.sin(a), 1.85))], .012, metal, 8, "mull"))

    # 透镜：一圈圈收放的棱；白天是玻璃，夜里自己发光
    lens_m = (emission("lensn", (1, .80, .46), g("fs", 3.2)) if on
              else thin_glass("lens", (.55, .62, .66), (.94, .96, .97), .9))
    own(lathe2([(.0, 1.30), (.10, 1.31), (.17, 1.37), (.155, 1.395), (.20, 1.42), (.18, 1.445), (.225, 1.47),
                (.24, 1.55), (.225, 1.63), (.18, 1.655), (.20, 1.68), (.155, 1.705), (.17, 1.73), (.10, 1.79),
                (0, 1.80)], lens_m, "lens", 56, 4))
    # 尖顶
    own(turn([(.40, 1.83), (.43, 1.85), (.43, 1.89), (.43, 1.89), (.38, 1.93), (.33, 2.03), (.22, 2.14),
              (.10, 2.21), (.05, 2.24), (.05, 2.24), (.09, 2.30), (.09, 2.36), (.045, 2.41), (.018, 2.46),
              (.010, 2.64), (0, 2.65)], metal, "cap", 96, 6))

    # 塔身上两扇拱顶小窗，贴在弧面上，带金属窗框
    for z in (-.28, .72):
        rw = radius_at(z) + .004
        outline = ([(-.052, -.10), (.052, -.10)]
                   + [(.052 * math.cos(math.pi * i / 14), .05 + .052 * math.sin(math.pi * i / 14)) for i in range(15)])
        pane = emission("win" + str(z), (1, .74, .40), 1.3) if on else ebony
        own(obj([Vector((x, -math.sqrt(rw * rw - x * x) - .004, z + y)) for x, y in outline],
                [tuple(range(len(outline)))], pane, "window", False))
        own(tube([Vector((x * 1.22, -math.sqrt(rw * rw - x * x) - .008, z + y * 1.12))
                  for x, y in outline + [outline[0]]], .010, metal, 8, "wframe"))

    # 门和门把
    door = ([(-.13, -.0), (.13, -.0)]
            + [(.13 * math.cos(math.pi * i / 18), .30 + .13 * math.sin(math.pi * i / 18)) for i in range(19)])
    own(obj([Vector((x, -math.sqrt(.66 ** 2 - x * x) - .010, -1.56 + y)) for x, y in door],
            [tuple(range(len(door)))], ebony, "door", False))
    own(tube([Vector((x * 1.12, -math.sqrt(.66 ** 2 - x * x) - .014, -1.56 + y * 1.04))
              for x, y in door[1:] + [door[0]]], .014, metal, 8, "dframe"))
    own(ball(.018, (.085, -.68, -1.38), metal, name="knobd"))

    if on:
        own(point((0, -.6, 1.55), g("pw", 9. if night else 30.), (1, .74, .40), .15))

    def act(s):              # s：灯亮到几成
        if day:
            set_room(1 - .16 * s)
        set_glow("lensn", s)
        set_glow("win", s)
        set_lamps(s)

    return {"act": act, **({"halo": ((0, 1.55), 1.7, (255, 192, 104), .44)} if night else {})}
