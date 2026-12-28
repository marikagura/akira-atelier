"""纸上的小物件：接一个物件文件，把它压扁贴到一张纸上，打两套灯里的一套，渲出来。

    blender -b --factory-startup --python-exit-code 1 \\
        --python-expr "import sys; sys.path.insert(0, '<这个文件所在目录>')" \\
        --python scene.py -- out.png 1338 720 80 CPU what=lighthouse night=1 layer=obj

平时不用自己拼这一长串，render.py 会按名字和参数拼好。

参数（都是 名字=值）：
    what   物件文件的路径（必须有 build(own, night) 函数），或者 objects/ 里的名字
    night  0 或 1：白天 / 夜里两套灯和两种纸色
    layer  both（阴影接收面和东西一起渲；render.py 合成用的是下面两层，不走这条）/ obj（只有东西）/ shadow（只有落在纸上的影子）
    size turn look flat tx tz
           摆法：整体大小、纸面内转几度、往下看的倾角、进深压到几成、左右和上下挪多少。
           不给就用物件文件里自己的 DEFAULTS。
    lift   贴纸面时再挪一点点（缺省 -0.003，离纸一丝；越大越往纸里陷）
    ls     主灯的大小（缺省 11）

做动作时多几个参数（act.py 用；不给 act 就完全不碰物件的 action()）：
    act=spec               照常渲静图，顺带把动作的节拍打出来
    act=frames qs=0,.5,1   按这几个值一格一格摆好、渲出来（<out>-00.png、<out>-01.png……）
    box=左,下,右,上        只渲这一块（0~1，原点在左下）
"""
import importlib.util
import json
import math
import os
import sys

import motion
from stage import *  # noqa: F401,F403
from mathutils import Matrix, Vector

WHAT = g("what", "lighthouse")
NIGHT = bool(int(g("night", 0)))
LAYER = g("layer", "both")
ACT = g("act", "")

S = stage(exposure=g("ev", 0.), true_color=True,
          sky=(.10, .13, .20) if NIGHT else (.80, .76, .72),
          sky_strength=g("sky", .05 if NIGHT else .30),
          clear=True, bounces=10, transmission=6)



def load_object(what):
    """按路径装一个物件文件；它可以放在任何地方，照样能 from stage import ...，也能引自己旁边的模块。"""
    if not what.endswith(".py"):
        return importlib.import_module(f"objects.{what}")
    sys.path.append(os.path.dirname(os.path.abspath(what)))   # 排在最后：不让旁边的同名文件顶掉公用模块
    spec = importlib.util.spec_from_file_location("object_file", what)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mod = load_object(WHAT)
D = getattr(mod, "DEFAULTS", {})
SIZE = g("size", D.get("size", .42))
FLAT = g("flat", D.get("flat", .30))
LOOK = math.radians(g("look", D.get("look", 0.)))
TURN = math.radians(g("turn", D.get("turn", 0.)))
TX = g("tx", D.get("tx", 0.))
TZ = g("tz", D.get("tz", 0.))
LIFT = g("lift", -.003)

action = mod.action(NIGHT) if ACT and hasattr(mod, "action") else None
motion.acting = ACT == "frames"
motion.lit_by_day = bool(action and action.get("lit"))

ITEM = basket("item")
info = mod.build(put_in(ITEM), night=NIGHT) or {}

# ── 压扁了贴在纸上 ──
# 东西照平常的样子搭好（z 朝上，面朝 -y 对着镜头），这里统一处理：
#   x、z 乘 SIZE；进深 y 再乘 FLAT，压成薄薄一层；把 y 漏一点到 z 里（sin LOOK），
#   看起来是从斜上方往下看；然后在纸面内转 TURN 度、挪到 (TX, TZ)。
SQ = (Matrix.Translation((TX, 0, TZ)) @ Matrix.Rotation(TURN, 4, "Y") @ Matrix((
    (SIZE, 0, 0, 0),
    (0, SIZE * FLAT, 0, 0),
    (0, SIZE * math.sin(LOOK), SIZE * math.cos(LOOK), 0),
    (0, 0, 0, 1),
)))

bpy.context.view_layer.update()
stray = [o.name for o in ITEM.children_recursive if o.type not in ("MESH", "LIGHT", "EMPTY")]
if stray:
    raise RuntimeError(f"这些部件不是网格，压扁时会漏掉：{stray}。先转成网格再 own()。")
meshes = [o for o in ITEM.children_recursive if o.type == "MESH"]
lights = [o for o in ITEM.children_recursive if o.type == "LIGHT"]
world_of = {o: o.matrix_world.copy() for o in meshes}
light_pos = {o: o.matrix_world.translation.copy() for o in lights}
depsgraph = bpy.context.evaluated_depsgraph_get()

# 这些名字的部件是装饰（飘带、火苗、眼罩的带子），不参与决定整样东西贴纸面的深度
NOT_FOR_REST = ("bow", "tail", "knot", "fire", "halo", "strap")
top = -9.
raw = {}                     # 做动作时留一份压扁前的网格，好重新摆
for o in meshes:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(depsgraph))
    o.modifiers.clear()
    o.data = me
    if motion.acting:
        raw[o] = me.copy()
    me.transform(SQ @ world_of[o])
    o.parent = None
    o.matrix_world = Matrix.Identity(4)
    if o.name.split(".")[0] not in NOT_FOR_REST:
        top = max(top, max(v.co.y for v in me.vertices))
dy = -top + LIFT
for o in meshes:
    o.data.transform(Matrix.Translation((0, dy, 0)))
    o.data.update()
for o in lights:
    o.parent = None
    o.matrix_world = Matrix.Translation((SQ @ light_pos[o]) + Vector((0, dy - .10, 0)))
    o.data.energy *= SIZE * SIZE
    o.data.shadow_soft_size *= SIZE

# ── 纸：只接影子 ──
CATCH = rect(14., 12., plain("catch", (.10, .08, .13) if NIGHT else (.93, .90, .87), rough=.9),
             at=(0, .002, 0), facing="-y", name="catch")
CATCH.is_shadow_catcher = True

# ── 两盏面光：左上一盏主灯，右下一盏补光 ──
LS = g("ls", 11.)
if NIGHT:
    room = [area((-30, -15, 27), (0, 0, 0), LS, 3600. * 4.2, (1, .93, .84)),
            area((26, -32, -8), (0, 0, 0), (26, 26), 1500., (.84, .86, 1))]
else:
    room = [area((-30, -17., 27), (0, 0, 0), LS, 21000., (1, .965, .92)),
            area((28, -34, -10), (0, 0, 0), (26, 26), 1500., (.86, .92, 1))]

# ── 一圈只给反光看的发光板 ──
# 镜头、漫反射、透射、影子都看不见它们，只有光滑表面照得见：金和银好看不好看全靠这一圈。
# 最后两块强度是 0，是故意放的黑板，让反光里有明有暗。
cards = []
for px, pz, w, h, strength in ((-15, 12, 9, 22, 2.6), (-3, 18, 5, 9, 1.8), (17, 5, 3.2, 30, 2.6),
                               (24, 2, 2.0, 30, 1.6), (0, -24, 26, 4, .7), (9, 10, 6, 20, 0.), (6, -14, 16, 6, 0.)):
    card_m, card_nt, card_out = mat("card")
    emit = N(card_nt, "ShaderNodeEmission", Color=(1, .86, .66, 1) if NIGHT else (1, .985, .965, 1),
             Strength=strength * (1.55 if NIGHT else 1.))
    card_nt.links.new(emit.outputs[0], card_out.inputs[0])
    cards.append((emit, emit.inputs["Strength"].default_value))
    card = rect(w, h, card_m, at=(px, -24, pz), facing="+y", name="card")
    card.rotation_euler = (Vector((0, 0, 0)) - Vector((px, -24, pz))).to_track_quat("-Y", "Z").to_euler()
    card.visible_camera = card.visible_diffuse = card.visible_transmission = card.visible_shadow = False

# ── 分层 ──
if LAYER == "obj":
    CATCH.is_shadow_catcher = False
    CATCH.visible_camera = False
elif LAYER == "shadow":
    for o in S.objects:
        if o is not CATCH and o.type in ("MESH", "CURVE") and o.name.split(".")[0] != "card":
            o.visible_camera = False

# ── 机位：正前方 14 个单位，横向视角 23.2 度，不虚焦 ──
CAM = camera(at=(0, -14, 0), look=(0, 0, 0), lens=18 / math.tan(math.radians(23.2 / 2)), tall=False)
CAM.data.clip_start = .05
if "box" in SET:
    r = S.render
    r.use_border, r.use_crop_to_border = True, False
    r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = (float(v) for v in SET["box"].split(","))

POSE = [SIZE, math.degrees(TURN), math.degrees(LOOK), TX, TZ]


def sample(action):
    """动作里随时间走的几样按每秒六十步取好，连同要渲哪几格一起打给外面（act.py 打包用）。"""
    ticks = round(action["seconds"] * 60)
    times = [i / 60 for i in range(ticks + 1)]
    out = {"ticks": ticks, "pose": POSE}
    for key in ("steps", "rest", "soft", "translucent", "halo", "spread", "steam", "shadow_steps"):
        if action.get(key) is not None:
            out[key] = action[key]
    for key in ("run", "dim", "shadow_run"):
        if action.get(key):
            out[key] = [round(action[key](t), 3) for t in times]
    level = action.get("level") or (lambda q: 1. if NIGHT else q)
    out["level"] = [None if q is None else round(level(q), 4) for q in action.get("steps") or []]
    if action.get("beam"):
        beam = action["beam"]
        out["beam"] = {"at": beam["at"], **{key: [round(beam[key](t), 3) for t in times] for key in ("turn", "power")}}
    return out


if ACT == "frames":
    sky = S.world.node_tree.nodes["Background"].inputs[1]
    motion.bind(parts=meshes, raw=raw, world=world_of, squash=SQ, rest_top=top, dy=dy, lift=LIFT, skip=NOT_FOR_REST,
                lamps={o: (light_pos[o], o.data.energy) for o in lights},
                room_lights=[(o, o.data.energy) for o in room], cards=cards, sky=(sky, sky.default_value))
    S.render.use_persistent_data = False
    for i, q in enumerate(float(v) for v in SET["qs"].split(",")):
        info["act"](q)
        bpy.context.view_layer.update()
        shoot("%02d" % i)
else:
    shoot()
    # 夜里会亮的东西：光晕是渲完以后在图上加的（glow.py），这里把它要用的数打出来给 render.py。
    halo = info.get("halo")
    if halo and LAYER != "shadow":
        (hx, hz), rad, color, strength = halo
        print("HALO", hx, hz, rad, *color, strength, *POSE)
    if action:
        print("ACT", json.dumps(sample(action)))
