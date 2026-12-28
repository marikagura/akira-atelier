"""雨落在池子上：平平的水面，一圈圈的波，水里照着一片傍晚的天和对岸的垂柳。

    python3 paint.py                         # 在这个夹子里重画 cover.jpg、back.jpg、spine.jpg、tray.jpg，一两分钟
    python3 paint.py --size 360 --out /tmp   # 先看小图

天是先造出来的一张：粉到藕紫的底，几层云，垂下来的柳条。水面上每一点按圈波的坡度往天上看，看见什么就是什么颜色。
盘名浮在水里，圈走过的地方字也跟着弯。要 numpy、scipy、Pillow。
"""
import argparse
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates

SS = 2                                              # 每个像素横竖各算两点
PITCH, FOV = np.radians(41), np.radians(47)         # 低头几度、镜头张开几度；眼睛离水面高 1
SUN = np.array([.34, .905, .26]) / np.linalg.norm([.34, .905, .26])

# 雨点：(左右, 远近, 圈走到多大, 波长, 高)
FRONT = [(-.40, 1.10, .46, .064, 1.0), (.56, 1.34, .38, .058, .95), (.16, .80, .17, .040, .85),
         (-.62, 1.86, .36, .062, .8), (.12, 2.10, .44, .068, .85), (1.02, 2.25, .32, .062, .7),
         (-.60, 2.95, .46, .085, .7), (.62, 3.15, .38, .085, .6), (.78, .80, .11, .032, .7)]
BACK = [(.60, .98, .34, .056, .85), (-.78, 2.35, .42, .072, .8), (.70, 2.30, .40, .070, .75),
        (-.98, .92, .16, .040, .6), (.10, 3.3, .46, .09, .6)]

# 字体：(文件, 第几个)，头一个找得到的就用。斜的写盘名，正的写人名
ITALIC = [("/System/Library/Fonts/Supplemental/Cochin.ttc", 2), ("C:/Windows/Fonts/GARAIT.TTF", 0),
          ("C:/Windows/Fonts/georgiai.ttf", 0), ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf", 0)]
ROMAN = [("/System/Library/Fonts/Supplemental/Cochin.ttc", 0), ("C:/Windows/Fonts/GARA.TTF", 0),
         ("C:/Windows/Fonts/georgia.ttf", 0), ("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 0)]


# ---- 颜色 ----

def to_light(c):
    c = np.asarray(c, np.float32) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def to_screen(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - .055)


def ink(h):
    return to_light([int(h[i:i + 2], 16) for i in (1, 3, 5)])


def ramp(v, stops):
    xs, cs = [a for a, _ in stops], np.array([ink(c) for _, c in stops])
    return np.stack([np.interp(v, xs, cs[:, i]) for i in range(3)], -1).astype(np.float32)


def smooth(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- 天 ----

def noise(rng, shape, sx, sy, octaves=4, fall=.55):
    out, a = np.zeros(shape, np.float32), 1
    for k in range(octaves):
        n = gaussian_filter(rng.standard_normal(shape).astype(np.float32), (sy / 2 ** k, sx / 2 ** k), mode="wrap")
        out += a * n / n.std()
        a *= fall
    return out / out.std()


def make_sky(seed=12, W=2400, H=1200):
    """横是方位 -90 到 90 度，竖是仰角，0 在上沿那一行，90 是头顶。"""
    rng = np.random.default_rng(seed)
    el = (np.arange(H)[:, None] + .5) / H * 90
    az = ((np.arange(W)[None] + .5) / W - .5) * 180
    up = np.repeat(el, W, 1)
    base = ramp(up, [(0, "#FBD9BE"), (9, "#F8C3B8"), (20, "#EFB2C6"), (34, "#CFA9D8"), (52, "#A3A6DE"), (72, "#7F97D2"), (90, "#6B86C4")])
    big, small = noise(rng, (H, W), 150, 34, 5), noise(rng, (H, W), 60, 16, 4)
    cloud = smooth(big + .35 * small, -.1, 1.7)[..., None]
    lit = ramp(up, [(0, "#FFF0DA"), (18, "#FFDCD6"), (40, "#F6D6E6"), (70, "#DAD8F4"), (90, "#C6D0F2")])
    sky = base * (1 - cloud * .72) + lit * cloud * .72

    # 垂柳：从对岸垂下来的一片片，仰角越低越密，一缕一缕竖着，当中留一道空
    edge = 30 + 13 * noise(rng, (1, W), 110, 1, 3)[0] + 6 * np.sin(az[0] / 13 + .6)
    thin, thick = noise(rng, (H, W), 5.5, 110, 3, .6), noise(rng, (H, W), 16, 170, 3)
    gap = smooth(noise(rng, (1, W), 130, 1, 2)[0] + .42 * np.cos((az[0] - 8) / 24), -.55, .75)[None]
    m = (smooth(edge[None] - el + 5.5 * thin + 4 * thick, -7, 9) * (1 - .92 * gap) * .90)[..., None]
    willow = ramp(np.clip(.5 + .23 * thin + .2 * thick, 0, 1), [(0, "#2C4A55"), (.45, "#47706F"), (.75, "#7FA08C"), (1, "#C2C99E")])
    return (sky * (1 - m) + willow * m).astype(np.float32)


# ---- 水 ----

def rings(x, y, drops):
    """圈波：最外一圈最高，往里一圈圈低下去。"""
    h = np.zeros_like(x)
    for x0, y0, R, lam, a in drops:
        r = np.hypot(x - x0, y - y0)
        q = r - R
        inner = max(R * .46, lam * 2.0)
        env = np.where(q > 0, np.exp(-(q / (lam * .75)) ** 2), np.exp(-(np.abs(q) / inner) ** 1.6))
        phase = 2 * np.pi / lam * q * (1 + .20 * np.clip(q / inner, -1.2, 1))
        h += a * lam * .0150 * env * np.cos(phase) * np.clip((R / np.maximum(r, .02)) ** .5, .5, 1.8)
    return h


def breeze(x, y, seed=9, n=26):
    """一点风：二十六道细波。"""
    rng = np.random.default_rng(seed)
    h = np.zeros_like(x)
    for _ in range(n):
        lam = np.exp(rng.uniform(np.log(.05), np.log(.55)))
        th = np.pi / 2 + rng.normal(0, .42)
        h += lam * .00060 * np.sin(2 * np.pi / lam * (x * np.cos(th) + y * np.sin(th)) + rng.uniform(0, 6.28))
    return h


def band(job):
    """横着的一条画面。"""
    size, y0, y1, sky, words, drops = job
    v, u = np.mgrid[y0:y1, 0:size].astype(np.float32)
    f = .5 / np.tan(FOV / 2)
    a, b = (u + .5) / size - .5, .5 - (v + .5) / size
    dx, dy, dz = a, f * np.cos(PITCH) + b * np.sin(PITCH), -f * np.sin(PITCH) + b * np.cos(PITCH)
    l = np.sqrt(dx * dx + dy * dy + dz * dz)
    dx, dy, dz = dx / l, dy / l, dz / l
    x, y = dx * (-1 / dz), dy * (-1 / dz)                    # 看见水面上哪一点

    e = .0012
    height = lambda p, q: rings(p, q, drops) + breeze(p, q)
    sx = (height(x + e, y) - height(x - e, y)) / (2 * e)
    sy = (height(x, y + e) - height(x, y - e)) / (2 * e)
    nz = 1 / np.sqrt(1 + sx ** 2 + sy ** 2)
    nx, ny = -sx * nz, -sy * nz
    d = dx * nx + dy * ny + dz * nz
    rx, ry, rz = dx - 2 * d * nx, dy - 2 * d * ny, np.maximum(dz - 2 * d * nz, .01)

    el, az = np.degrees(np.arcsin(np.clip(rz, 0, 1))), np.degrees(np.arctan2(rx, ry))
    sh, sw = sky.shape[:2]
    at = [np.clip(el / 90 * sh - .5, 0, sh - 1), np.clip((az / 180 + .5) * sw - .5, 0, sw - 1)]
    seen = np.stack([map_coordinates(sky[..., i], at, order=1) for i in range(3)], -1)
    fresnel = .02 + .98 * np.clip(1 + d, 0, 1) ** 5
    mix = np.clip(.70 + fresnel, 0, .97)[..., None]
    deep = ramp(np.clip(y / 3, 0, 1), [(0, "#3D4E86"), (.5, "#5A5C96"), (1, "#6C6A98")])
    out = seen * mix + deep * (1 - mix)
    sun = np.clip(rx * SUN[0] + ry * SUN[1] + rz * SUN[2], 0, 1)
    out = out + (sun ** 1500 * 1.3 + sun ** 160 * .10)[..., None] * ink("#FFF1DA")

    if words is not None:                                   # 字浮在水里：水往哪边斜，字就往哪边错开一点
        th, tw = words.shape
        s, k = tw / size, .050 * tw
        m = map_coordinates(words, [np.clip((v + .5) * s - .5 + sy * k, 0, th - 1), np.clip((u + .5) * s - .5 - sx * k, 0, tw - 1)], order=1)[..., None]
        out = out * (1 - m) + ink("#FFF9F0") * m
    return out.astype(np.float32)


# ---- 字 ----

def letters(n, fonts, lines):
    """白字黑底的一张。lines：(字, 大小, 左, 上, 字距)，按两千四百见方写。"""
    path, index = next(((f, i) for f, i in fonts if os.path.exists(f)), (None, 0))
    im = Image.new("L", (n, n))
    d, k = ImageDraw.Draw(im), n / 2400
    for text, size, x, y, gap in lines:
        size, x, y, gap = size * k, x * k, y * k, gap * k
        font = ImageFont.truetype(path, size, index=index) if path else ImageFont.load_default(size)
        up, down = font.getmetrics()
        base = y + (size - (up + down)) / 2 + up
        for c, after in zip(text, text[1:] + " "):
            d.text((x, base), c, font=font, fill=255, anchor="ls")
            x += font.getlength(c + after) - font.getlength(after) + gap
    return np.asarray(im).astype(np.float32) / 255


# ---- 一张 ----

def paint(n, drops, sky, jobs, words=None, dry=None):
    """words 浮在水里跟着晃，dry 平平地印在上面。"""
    size = n * SS
    step = max(64, size // 24)
    work = [(size, y, min(y + step, size), sky, words, drops) for y in range(0, size, step)]
    with ProcessPoolExecutor(jobs) as pool:
        out = np.concatenate(list(pool.map(band, work)), 0)
    out = to_screen(out.reshape(n, SS, n, SS, 3).mean((1, 3))) * 255
    if dry is not None:
        out = out * (1 - dry[..., None]) + np.array([255, 249, 240]) * dry[..., None]
    return Image.fromarray(np.clip(out + np.random.default_rng(1).random(out.shape), 0, 255).astype("uint8"))


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--size", type=int, default=2400, help="封面先算多大（存成 1440 见方）")
    p.add_argument("--out", default=here, help="出到哪个夹子")
    p.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2), help="几个进程一起算")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    save = lambda im, name, size, q=88: (im.resize(size, Image.LANCZOS).save(os.path.join(a.out, name), quality=q, optimize=True), print(name))

    sky = make_sky()
    words = letters(a.size, ITALIC, [("Jardins", 370, 180, 1560, -3), ("sous la pluie", 370, 350, 1890, -3)])
    dry = letters(a.size, ROMAN, [("CLAUDE DEBUSSY", 70, 192, 188, 19)])
    save(paint(a.size, FRONT, sky, a.jobs, words, dry), "cover.jpg", (1440, 1440))

    back = paint(round(a.size * 139.2 / 120), BACK, sky, a.jobs)
    save(back, "back.jpg", (1670, 1670))
    # 脊和正面左边透出来的那一条，是同一张纸：背面底下裁 125 × 26 毫米，上十六毫米转过来立着，下十毫米是脊
    k, top = back.width / 125, round(back.width * 1440 / 2784)
    side = back.crop((0, top, back.width, top + round(16 * k))).transpose(Image.ROTATE_270)
    save(side.crop((round(.4 * k), round(5.4 * k), round(15.2 * k), round(119.6 * k))), "tray.jpg", (178, 1372), 90)
    save(back.crop((round(5 * k), top + round(16 * k), round(120 * k), top + round(26 * k))), "spine.jpg", (1380, 120))
