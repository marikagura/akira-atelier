"""热气：每一缕是几十根细丝绞成的一片，丝挤在一起的地方亮，散开的地方淡；底下直，往上才慢慢绕。

不用 Blender，直接用 numpy 画在静图上面，可以冒出卡片上沿。夜里淡紫白；白天偏白，往纸上落一点影。
物件文件在 action() 里给：

    "steam": {"wisps": [(x, y, 多高, 晚几秒, 多浓, 相位), ...], "box": (左, 上, 右, 下), "frames": 58}

x、y 是 1338×720 那张成图里冒出来的地方；box 是热气会走到的范围（上沿可以是负数）。
"""
import math

import numpy as np
from scipy import ndimage as nd

Z = .5        # 按一半大小画，放的时候放大一倍


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def frames(spec, night, seconds):
    """回 (一格一格预乘过的 RGBA, (左, 上), Z)。头一格和末一格是空的。"""
    wisps = spec["wisps"]
    x0, y0, x1, y1 = spec.get("box") or (
        min(w[0] for w in wisps) - 190, min(w[1] - w[2] for w in wisps) - 30,
        max(w[0] for w in wisps) + 190, max(w[1] for w in wisps) + 30)
    width, height = int((x1 - x0) * Z), int((y1 - y0) * Z)
    count = spec.get("frames", 58)

    def field(t):
        d = np.zeros((height, width), np.float32)
        for x, y, tall, late, amount, phase in wisps:
            u = t - late
            if u <= 0:
                continue
            head = tall * (1 - math.exp(-u / .62))
            z = np.arange(0, tall, 1 / Z * .9)
            q = z / 690
            live = _smooth(head - z, 0, 150) * _smooth(z, 0, 130) * (1 - .72 * _smooth(z / tall, .35, 1.))
            strands = 90
            s = np.linspace(-1, 1, strands)[:, None]
            wide = 4.2 + 3 * np.exp(-z / 60) + 14 * q ** 1.3
            a1, a2 = 27 * q ** 1.35, 13 * q ** 1.7
            dx = (s * wide * (1 + .35 * np.sin(z / 92 - u * 2.3 + phase))
                  + a1 * np.sin(z / 88 - u * 3.1 + phase + .75 * s)
                  + a2 * np.sin(z / 41 - u * 4.6 + phase * 2.1 + 1.7 * s)
                  + 6 * q * math.sin(u * 1.3 + phase))
            px = (x - x0 + dx) * Z
            py = np.broadcast_to((y - y0 - z) * Z, px.shape)
            weight = np.broadcast_to(live * amount / strands, px.shape)
            ix, iy = np.floor(px).astype(int), np.floor(py).astype(int)
            fx, fy = px - ix, py - iy
            for ox, oy, share in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)),
                                  (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
                jx, jy = ix + ox, iy + oy
                ok = (jx >= 0) & (jx < width) & (jy >= 0) & (jy < height)
                np.add.at(d, (jy[ok], jx[ok]), (share * weight)[ok])
        return nd.gaussian_filter(d, .75)

    def frame(t):
        fade = 1 - _smooth(t, 1.35 * seconds / 2.4, seconds - .05)
        a = (1 - np.exp(-field(t) * 9.5)) * fade
        if night:
            a = a * .62
            return np.dstack([.90 * a, .87 * a, .96 * a, a]).astype(np.float32)
        a = a * .84
        shade = nd.gaussian_filter(np.roll(np.roll(a, int(11 * Z), 1), int(9 * Z), 0), 4.5 * Z) * .46
        under = shade * (1 - a)
        rgb = np.array([1., .995, .985]) * a[..., None] + np.array([.33, .27, .28]) * under[..., None]
        return np.dstack([rgb, a + under]).astype(np.float32)

    return [frame(seconds * i / (count - 1)) for i in range(count)], (x0, y0), Z
