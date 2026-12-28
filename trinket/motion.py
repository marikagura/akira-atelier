"""动作里用得上的几样：缓动和插值，调屋里的灯和东西自己带的灯，调发光料子，挪部件、藏部件。

物件文件里 `from motion import ...`。缓动和插值随时能用；动灯、动部件的那几个要等 scene.py
搭完景、用 bind() 把场景里的东西交进来以后才有东西可调，所以只在 build() 回的 act(q) 里调。
"""
import bpy
from mathutils import Matrix, Vector

acting = False        # 这一趟在渲动作的格子（scene.py 设）
lit_by_day = False    # 这一样的动作白天也要点灯（scene.py 从 action() 里读）


def lit(night):
    """灯要不要点：夜里总是点着；白天只有渲动作、而且动作要亮灯的时候才点。"""
    return bool(night) or (acting and lit_by_day)


def ss(t, a=0., b=1.):
    """慢起慢收：t 从 a 走到 b，回 0 到 1。"""
    x = min(1., max(0., (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


def find(values, v):
    """v 落在 values（从小到大排好的那几格）的第几格，可以带小数。"""
    if v <= values[0]:
        return 0.
    for i, (a, b) in enumerate(zip(values, values[1:])):
        if v <= b:
            return i + (v - a) / (b - a)
    return len(values) - 1.


# ── 下面这些要等 bind() 以后 ──
_rig = {}


def bind(**rig):
    """scene.py 用：部件和它们压扁前的网格、压扁的矩阵、自己带的灯、屋里的灯。"""
    _rig.clear()
    _rig.update(rig, k=1., move=Vector((0, 0, 0)))


def set_room(f):
    """屋里的灯（两盏面光、一圈反光板、天光）调到原来的几成。"""
    for light, watts in _rig["room_lights"]:
        light.data.energy = watts * f
    for node, strength in _rig["cards"]:
        node.inputs["Strength"].default_value = strength * f
    socket, strength = _rig["sky"]
    socket.default_value = strength * f


def set_glow(prefix, k):
    """名字以 prefix 开头的发光料子（emission() 做的那种），亮到原来的 k 倍。"""
    for m in bpy.data.materials:
        if not (m.use_nodes and m.name.startswith(prefix)):
            continue
        for node in m.node_tree.nodes:
            if node.type == "EMISSION":
                if "rest" not in node:
                    node["rest"] = node.inputs["Strength"].default_value
                node.inputs["Strength"].default_value = node["rest"] * k


def set_lamps(k, move=(0, 0, 0)):
    """东西自己带的点光源：亮到原来的 k 倍，顺便挪 move（物件自己的坐标）。"""
    _rig.update(k=k, move=Vector(move))
    _place_lamps()


def _place_lamps():
    squash, dy = _rig["squash"], _rig["dy"]
    for light, (at, watts) in _rig["lamps"].items():
        light.matrix_world = Matrix.Translation(squash @ (at + _rig["move"]) + Vector((0, dy - .10, 0)))
        light.data.energy = watts * _rig["k"]


def pose(move=None):
    """部件摆回原样；给了 move 就按 move(部件) 回的矩阵再挪一下（物件自己的坐标，压扁以前），
    回 None 的部件不动。有东西挪到纸背后去的话，整样往前让。"""
    top = _rig["rest_top"]
    for o in _rig["parts"]:
        old, me = o.data, _rig["raw"][o].copy()
        m = move(o) if move else None
        me.transform(_rig["squash"] @ m @ _rig["world"][o] if m else _rig["squash"] @ _rig["world"][o])
        o.data = me
        if old.users == 0:
            bpy.data.meshes.remove(old)
        if o.name.split(".")[0] not in _rig["skip"]:
            top = max(top, max(v.co.y for v in me.vertices))
    _rig["dy"] = -top + _rig["lift"]
    for o in _rig["parts"]:
        o.data.transform(Matrix.Translation((0, _rig["dy"], 0)))
        o.data.update()
    _place_lamps()


def show(part, on=True):
    part.hide_render = not on
