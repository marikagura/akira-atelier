#!/usr/bin/env python3
"""渲完以后的两步后期，用普通 Python（不在 Blender 里）的 numpy 和 Pillow 做。

object_layer：东西那一层。夜里会亮的，在它周围加一圈光晕——灯只能照亮网格表面，没法让轮廓外头
              本来全透明的像素跟着亮，所以在图上直接画。
shadow_layer：影子那一层。阴影接收面给出的透明度在没影子的地方也不是干净的 0，减掉底噪、
              四边淡出、整体压到七成二。

两个函数都原地改写，出来的 PNG 不带 Blender 写进去的渲染信息。
"""
import math

import numpy as np
from PIL import Image

VIEW_WIDTH = 5.748   # 机位下画面横向能看到多少个场景单位（14 远、23.2 度）


def _edge_fade(h, w, margin):
    """离四边越近越淡。"""
    yy, xx = np.mgrid[0:h, 0:w]
    fade = np.clip(np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]) / margin, 0, 1)
    return fade, xx, yy


def project(x, z, pose, w, h):
    """东西自己坐标里的 (x, z) 落在 w×h 的图上哪个像素。pose = (size, turn 度, look 度, tx, tz)。"""
    size, turn, look, tx, tz = pose
    unit = w / VIEW_WIDTH
    t = math.radians(turn)
    x1, z1 = size * x, size * z * math.cos(math.radians(look))
    return ((x1 * math.cos(t) + z1 * math.sin(t) + tx) * unit + w / 2,
            h / 2 - (-x1 * math.sin(t) + z1 * math.cos(t) + tz) * unit)


def halo_field(w, h, halo, pose, spread=1.):
    """光晕那一团在 w×h 的图上各处有多浓（0~1，还没乘强度）。跟 object_layer 画的是同一团。"""
    (x, z), rad = halo[0], halo[1]
    cx, cy = project(x, z, pose, w, h)
    fade, xx, yy = _edge_fade(h, w, 60. * w / 1338)
    r = np.hypot(xx - cx, yy - cy) / (rad * pose[0] * (w / VIEW_WIDTH) * 1.55 * spread)
    return np.exp(-(r * 1.75) ** 2) * fade


def object_layer(path, halo=None, pose=None):
    """halo = ((x, z), 半径, (r, g, b 0~255), 强度)，x、z 是东西自己坐标里的灯心。
    pose = (size, turn 度, look 度, tx, tz)，跟渲的时候同一套摆法。"""
    a = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32)
    h, w = a.shape[:2]
    fade, xx, yy = _edge_fade(h, w, 60. * w / 1338)
    alpha = a[..., 3] / 255
    rgb = a[..., :3]
    if halo:
        (x, z), rad, color, strength = halo
        size, unit = pose[0], w / VIEW_WIDTH
        cx, cy = project(x, z, pose, w, h)
        r = np.hypot(xx - cx, yy - cy) / (rad * size * unit * 1.55)
        glow = strength * np.exp(-(r * 1.75) ** 2) * fade
        out = alpha + glow * (1 - alpha)
        rgb = (rgb * alpha[..., None] + np.array(color, np.float32) * (glow * (1 - alpha))[..., None]) \
            / np.maximum(out, 1e-4)[..., None]
        alpha = out
    Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)).save(path)


# 纸色：总览图和 --paper 用的两个底色
PAPER = {"day": (240, 234, 227), "night": (38, 31, 42)}


def composite(obj_path, shadow_path, out_path, paper=None):
    """两层叠成一张，叠法跟前端一样：纸色（可以不铺）→ 影子（放大到东西层的尺寸）→ 东西。"""
    obj = Image.open(obj_path).convert("RGBA")
    base = Image.new("RGBA", obj.size, (*paper, 255) if paper else (0, 0, 0, 0))
    base.alpha_composite(Image.open(shadow_path).convert("RGBA").resize(obj.size, Image.LANCZOS))
    base.alpha_composite(obj)
    base.save(out_path)


def shadow_layer(path):
    s = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32)
    h, w = s.shape[:2]
    fade, _, _ = _edge_fade(h, w, 30. * w / 669)
    alpha = np.clip((s[..., 3] / 255 - .022) / .978, 0, 1) * fade * .72
    Image.fromarray(np.dstack([np.zeros((h, w, 3)), alpha * 255]).astype(np.uint8)).save(path)
