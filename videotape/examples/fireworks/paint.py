"""海边看烟花，自己录的那一卷里的一帧。

    python3 paint.py              # 在这个夹子里重画 still.jpg，二十来秒
    python3 paint.py --out /tmp

火星一粒一粒撒出去，往下坠一点，再化开成光；水面把上面的光倒下来，一道道拉长错开；
最后过一遍录像带的毛病：颜色糊、往右错，横纹，右边一点抖。要 numpy、scipy、Pillow。
"""
import argparse
import os

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

W, H = 1440, 1080
SHORE = int(H * .70)                     # 水面从哪一行开始

# 每一朵：(左右, 上下, 多大, 几条, 起头的颜色, 收尾的颜色, 坠多少, 种子, 几分亮)
FLOWERS = [(500, 300, 250, 230, (1., .72, .34), (1., .42, .16), .20, 1, 1.),
           (930, 210, 190, 190, (1, .55, .62), (.95, .20, .40), .16, 2, 1.),
           (1120, 430, 120, 120, (.65, .8, 1), (.35, .55, 1), .14, 3, .8),
           (760, 470, 80, 90, (1, .95, .8), (1, .8, .5), .12, 4, .55)]


def burst(cx, cy, size, n, first, last, droop, seed, steps=46):
    """一朵：n 条线从当中炸开，每条走四十六步，越走越慢、越亮、越往下坠。"""
    rng = np.random.default_rng(seed)
    out = np.zeros((H, W, 3), np.float32)
    turn = rng.uniform(0, 2 * np.pi, n)
    reach = np.sin(np.arccos(rng.uniform(-1, 1, n))) * rng.uniform(.86, 1.04, n)     # 球面上匀着撒，正对着人的就短
    for t, s in zip(turn, reach):
        for q in np.linspace(.16, 1, steps):
            far = 1 - (1 - q) ** 2.1
            x = cx + np.cos(t) * s * size * far
            y = cy + np.sin(t) * s * size * far + droop * size * q * q
            i, j = int(y), int(x)
            if 1 <= i < H - 2 and 1 <= j < W - 2:
                c = (np.array(first) * (1 - q) + np.array(last) * q) * (.35 + 1.5 * q ** 3) * (1.1 - .25 * q)
                fx, fy = x - j, y - i
                out[i, j] += c * (1 - fx) * (1 - fy)
                out[i, j + 1] += c * fx * (1 - fy)
                out[i + 1, j] += c * (1 - fx) * fy
                out[i + 1, j + 1] += c * fx * fy
    return out


def night():
    """天、烟花、水、岸。回来的是光，还没变成屏幕上的颜色。"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    up = np.clip(1 - yy / SHORE, 0, 1)[..., None]
    light = np.zeros((H, W, 3), np.float32)
    light += (np.array([.010, .013, .030]) * (1.2 - up * .7)
              + np.array([.030, .016, .020]) * np.exp(-((yy - SHORE) / 90) ** 2)[..., None])

    fire = sum(k * burst(*f) for *f, k in FLOWERS)
    for cx, x0, top in ((500, 540, 300), (930, 900, 210)):                           # 升上去的那一道
        for q in np.linspace(0, 1, 260):
            x, y = x0 + (cx - x0) * q + 6 * np.sin(q * 9), SHORE - (SHORE - top) * q
            fire[int(y), int(x)] += np.array([1, .6, .3]) * .18 * q
    glow = lambda r: gaussian_filter(fire, (r, r, 0))
    fire = fire * .55 + glow(1.2) * 1.7 + glow(6) * 1.5 + glow(30) * 1.5 + glow(110) * 1.9
    light += fire * .62 * (yy < SHORE)[..., None]

    above, n, across = light[:SHORE][::-1], H - SHORE, np.arange(W)
    water = np.zeros((n, W, 3), np.float32)
    for i in range(n):                                                               # 水面：一行一行照见上面，越近错开越多
        d = (i + 1) / n
        src = min(SHORE - 1, int(i * 2.1))
        row = above[max(0, src - 3):src + 18].mean(0)
        shift = int(14 * d * np.sin(i * .55 + 3 * np.sin(i * .11)))
        ripple = .55 + .45 * np.sin(across * (.050 - .030 * d) + i * 1.7 + 5 * np.sin(across * .011 + i * .23))
        water[i] = np.roll(row, shift, 0) * (.42 + .75 * ripple[:, None]) * (1.05 - .35 * d)
    light[SHORE:] = gaussian_filter(water, (1.1, 3.2, 0)) + np.array([.006, .008, .018])

    shore = np.zeros((H, W), np.float32)
    shore[yy > H * .945 + 7 * np.sin(xx * .006 + 1) + 3 * np.sin(xx * .021)] = 1
    return light * (1 - gaussian_filter(shore, 1.6)[..., None] * .93)


def on_tape(light, rng):
    """录像带：亮度还算清楚，颜色糊而且往右错；隔两行暗一点；每一行左右抖一抖；雪花。"""
    s = np.clip(light, 0, None)
    s = s / (1 + s * .55)
    s = np.where(s <= .0031308, 12.92 * s, 1.055 * np.power(np.maximum(s, 1e-9), 1 / 2.4) - .055)
    Y = s @ np.array([.299, .587, .114])
    C = np.roll(gaussian_filter(s - Y[..., None], (1.5, 9, 0)), 7, 1)
    Y = gaussian_filter(Y, (.6, 1.1))
    Y = Y + .35 * (Y - gaussian_filter(Y, (0, 3.5)))
    lines = 1 - .055 * (np.arange(H) % 4 < 2)[:, None]
    jitter = np.cumsum(rng.normal(0, .10, H))
    jitter -= gaussian_filter(jitter, 40)
    out = np.empty_like(s)
    for i in range(H):
        out[i] = np.roll(Y[i][:, None] * lines[i] + C[i] * 1.18, int(round(jitter[i] * 2)), 0)
    return out + rng.normal(0, .020, (H, W))[..., None] + gaussian_filter(rng.normal(0, 1, (H, W, 3)), (.5, 5, 0)) * .035


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default=here, help="出到哪个夹子")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    im = np.clip(on_tape(night(), np.random.default_rng(8)), 0, 1)
    im = Image.fromarray((np.clip(im ** .82 * 1.06, 0, 1) * 255).astype("uint8"))    # 印在纸上要亮一点
    im.resize((1290, 968), Image.LANCZOS).crop((8, 4, 1282, 960)).save(os.path.join(a.out, "still.jpg"), quality=86, optimize=True)
    print("still.jpg")
