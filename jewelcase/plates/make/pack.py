"""把 scene.py 渲的六张并成 case.webp。make.py 会叫它。

从上往下四面：正面、背面、脊、侧边，每毫米十个像素。三个通道各管一样：
    红  塑料透过去剩多少（贴着纸的地方，就是纸上的受光）
    绿  反光
    蓝  盒子自己的亮边：棱、合页的耳朵、拇指缺口。这一层是量着尺寸画的，缩到手机那么大还认得出是一只盒子
"""
import os

import numpy as np
from PIL import Image

K = 12                                   # 渲的时候每毫米几个像素
OUT = 10                                 # 存成几个
M = 8                                    # 四边留给影子的毫米
SIZE = {"front": (142, 125), "back": (142, 125), "spine": (125, 10.4)}
PAPER = {"front": (16.1, 2.6, 135.9, 122.4), "back": (1.5, 3.5, 140.5, 121.5), "spine": (5.2, .3, 119.8, 10.1)}
LEVEL = {"front": (40, 40, 110, 90), "back": (40, 40, 110, 90), "spine": (30, 3, 95, 7)}      # 拿纸上哪一块当标准


def to_light(x):
    return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)


def to_screen(x):
    x = np.clip(x, 0, None)
    return np.where(x <= .0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - .055)


def grid(w, h):
    """每个像素在盒子的哪里（毫米，左上角是零）。"""
    yy, xx = np.mgrid[0:round((h + 2 * M) * K), 0:round((w + 2 * M) * K)].astype(np.float32)
    return (xx + .5) / K - M, (yy + .5) / K - M


def cut(x0, y0, x1, y1):
    at = lambda v: int(round((M + v) * K))
    return slice(at(y0), at(y1)), slice(at(x0), at(x1))


# ---- 白、黑两张 → 乘、加 ----

def solve(folder, view):
    """底子是白的那张减去底子是黑的那张，是塑料透过去的；底子是黑的那张，是它自己的光。"""
    white, black = (np.load(os.path.join(folder, f"{view}-{g}.npy")) for g in ("white", "black"))
    w, h = SIZE[view]
    x, y = grid(w, h)
    level = np.median((white - black)[cut(*LEVEL[view])])
    white, black = white / level * .985, black / level * .985
    paper = np.zeros((*x.shape, 1))
    paper[cut(*PAPER[view])] = 1

    through = white - black                                      # 纸上的明暗收一半，塑料自己的光不动
    lum = through.mean(-1, keepdims=True)
    through = np.where(paper > 0, through * (1 + (np.clip(lum, .05, None) - 1) * .5) / np.clip(lum, .05, None), through)
    white, black = to_screen(black + through), to_screen(black)
    mul, add = np.clip(white - black, 0, 1), np.clip(black, 0, 1)

    inside = ((x > 0) & (y > 0) & (x < w) & (y < h))[..., None]
    if view != "spine":                                          # 纸盖不到的那几条缝提亮：透明塑料里头不是死黑
        mul = np.where(inside & (paper < .5), 1 - (1 - mul) * .50, mul)
    edge = np.median(mul[:2 * K].reshape(-1, 3), 0)              # 盒子外头只留影子，淡到图边是零
    mul, add = np.where(inside, mul, np.clip(mul / edge, 0, 1)), np.where(inside, add, 0)
    f = np.clip(np.minimum(np.minimum(x + M, y + M), np.minimum(w + M - x, h + M - y)) / 4, 0, 1)[..., None]
    f = f * f * (3 - 2 * f)
    mul = np.where(inside, mul, mul * f + (1 - f))
    return [to_light(np.round(q * 255) / 255).mean(-1, keepdims=True) for q in (mul, add)]


# ---- 亮边 ----

def box(x, y, x0, y0, x1, y1, r=0., soft=0.):
    """一块圆角矩形，边上化开 soft 毫米。"""
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 - r, (y1 - y0) / 2 - r
    qx, qy = np.abs(x - cx) - hx, np.abs(y - cy) - hy
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    return np.clip(.5 - d / max(1 / K, soft), 0, 1)[..., None]


def ring(x, y, x0, y0, x1, y1, r, t):
    return box(x, y, x0, y0, x1, y1, r) - box(x, y, x0 + t, y0 + t, x1 - t, y1 - t, max(.05, r - t))


def windows(x, y, areas):
    """露出纸来的那几块。"""
    return np.clip(sum(box(x, y, a, b, a + w, b + h) for a, b, w, h in areas), 0, 1)


def front(folder):
    x, y = grid(142, 125)
    mul, add = solve(folder, "front")
    seen = windows(x, y, [(1.3, 5.4, 14.8, 114.2), (134, 3.4, 6.6, 118.2), (16, 2.5, 120, 120)])
    through = (1 - (1 - mul) * .24) * seen + (1 - (1 - mul) * .30) * (1 - seen)
    through = through * (1 - .19 * box(x, y, 15.45, 2, 136.75, 123.3, .2, 1.1) * (1 - box(x, y, 16, 2.5, 136, 122.5)))      # 小册子四边的一点影
    line = np.zeros_like(seen)
    for y0, y1 in ((0, 5.), (120., 125.)):                       # 合页的两只耳朵，各三道棱
        line += box(x, y, .05, y0 + .05, 12.45, y1 - .05, .5) * .10 + ring(x, y, .05, y0 + .05, 12.45, y1 - .05, .5, .22) * .42
        for z in (1.35, 2.5, 3.65):
            line += box(x, y, 1.1, y0 + z - .17, 11.4, y0 + z + .17, .16) * .40
    line += box(x, y, 12.62, .1, 12.98, 124.9, .05) * .55 + box(x, y, 12.98, .1, 14.1, 124.9, .05, .6) * .05                # 盖子左边那道棱
    line += box(x, y, 12.8, .08, 141.6, .42, .1) * .60 + box(x, y, 141.55, .5, 141.9, 124.5, .1) * .46
    line += box(x, y, 12.8, 124.6, 141.6, 124.92, .1) * .30 + box(x, y, .05, 5.2, .34, 119.8, .1) * .40
    line += ring(x, y, 14.2, 1.45, 139.6, 123.55, .5, .16) * .26
    for at in (30., 95.):                                        # 拇指抠的两处
        line += box(x, y, 140.25, at - 3.7, 141.35, at + 3.7, .4) * .42
    return through, shine(add), line, 142, 125


def back(folder):
    x, y = grid(142, 125)
    mul, add = solve(folder, "back")
    seen = windows(x, y, [(1.4, 3.4, 139.2, 118.2)])
    through = (1 - (1 - mul) * .24) * seen + (1 - (1 - mul) * .30) * (1 - seen)
    line = ring(x, y, .06, .06, 141.94, 124.94, .9, .34) * .46 + box(x, y, 1., .08, 141., .42, .1) * .18
    line = line + ring(x, y, 1.15, 3.1, 140.85, 121.9, .3, .18) * .24
    for x0 in (.05, 129.55):
        line = line + box(x, y, x0, .05, x0 + 12.4, 1.45, .3) * .10
    return through, shine(add), line, 142, 125


def spine(folder):
    x, y = grid(125, 10.4)
    mul, add = solve(folder, "spine")
    seen = windows(x, y, [(5, .2, 115, 10)])
    line = np.zeros_like(seen)
    for x0 in (0, 120.):
        line += ring(x, y, x0 + .05, .05, x0 + 4.95, 10.35, .45, .24) * .46
        for z in (1.35, 2.5, 3.65):
            line += box(x, y, x0 + z - .17, 1.1, x0 + z + .17, 9.3, .16) * .42
    line += box(x, y, 5, .05, 120, .42, .05) * .42 + box(x, y, 5, 9.98, 120, 10.35, .05) * .17 + box(x, y, 30, .2, 47, 10.2, 0, 9.) * .035
    return (1 - (1 - mul) * .2) * seen + .95 * (1 - seen), shine(add) * (.64 * seen + .6 * (1 - seen)), line, 125, 10.4


def side(_):
    """合着的时候的上沿：只有两道纸边，不用渲。这一面的绿是露出来的纸。"""
    x, y = grid(142, 10.4)
    sheets = box(x, y, 3, 1.5, 139, 2.2, .1) * .55 + box(x, y, 3, 7.9, 139, 8.9, .1) * .55
    line = ring(x, y, .05, .05, 141.95, 10.35, .6, .26) * .46 + box(x, y, 1, 3., 141, 3.25, .05) * .22
    return .90 * (1 - sheets), sheets, line, 142, 10.4


def shine(add):
    """反光里减掉到处都有的那一层灰。"""
    return np.maximum(0, add - to_light(np.array(.078)))


def trim(through, gloss, line, w, h):
    out = []
    for a in (through, gloss, np.clip(line, 0, 1)):
        a = np.broadcast_to(a, (*through.shape[:2], 1))[M * K:M * K + round(h * K), M * K:M * K + round(w * K), 0].astype(np.float32)
        a = np.asarray(Image.fromarray(a).resize((round(w * OUT), round(h * OUT)), Image.LANCZOS))
        out.append(to_screen(np.clip(a, 0, 1)))
    return (np.stack(out, -1) * 255 + .5).astype("uint8")


def case(folder, path):
    faces = [trim(*f(folder)) for f in (front, back, spine, side)]
    wide = max(f.shape[1] for f in faces)
    Image.fromarray(np.concatenate([np.pad(f, ((0, 0), (0, wide - f.shape[1]), (0, 0))) for f in faces], 0)).save(path, lossless=True, quality=100, method=6)
