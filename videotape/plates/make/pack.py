"""把 scene.py 渲出来的几份并成一张 webp。make.py 会叫它。

一种壳一张，从上往下六层，每毫米十个像素：
    带子正面，两个带卷都是满的：乘、加
    带子正面，两个带卷都是空的：乘、加
    带子的脊：乘、加
用的时候 lib/compose.js 按看到哪，从满的那份里露出多大一圈。

带卷和轮毂的光在这里另画一遍。渲出来的带卷像充了气的胶圈，真的带卷是平的，一圈一圈，光从圆心往外散成两把扇子；
轮毂是平的白塑料，外沿一道倒角，里头一道台阶。只动圆环里的像素，壳、螺丝柱、标签、影子都不碰。
"""
import json
import os

import numpy as np
from PIL import Image

Z = 2                                            # 渲的时候每毫米十二个像素：六分之一毫米一格，一格两个
K = 6 * Z
OUT = 10                                         # 存成每毫米十个像素
CX, CY = 597, 345                                # 带子正中在图上哪里（格）
REEL_X, REEL_Y, HUB, FULL = 47.0, 2.0, 13.0, 37.5
LIT = 1.25                                       # 纸上的受光存之前先除一下，免得截平
DARK = np.array([.0215, .0165, .0140])           # 磁带自己的颜色
KEY, FILL = np.radians(135), np.radians(38)      # 两盏灯从哪边来


def to_light(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def to_screen(c):
    return np.where(c <= .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)


def clip(v, a=0., b=1.):
    return np.clip(v, a, b)


def smooth(t):
    return t * t * (3 - 2 * t)


def step(v, a, b):
    return smooth(clip((v - a) / (b - a)))


def wound(frac):
    """带子卷了几成，那一卷多大（毫米）。"""
    return np.sqrt(HUB ** 2 + frac * (FULL ** 2 - HUB ** 2))


def grid(h, w):
    """每个像素在哪。u、v 从图的左上角量，一格六分之一毫米；x、y 从带子正中量，毫米，往右往上为正。"""
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    v, u = (v + .5) / Z - .5, (u + .5) / Z - .5
    return u, v, (u + .5 - CX) / 6, -(v + .5 - CY) / 6


def label(u, v):
    """面标签那一块。"""
    return (u >= 360) & (u < 834) & (v >= 202) & (v < 467)


def pins(u, v):
    """标签两边露出来的那两小截簧片。"""
    return (((u >= 344) & (u < 360)) | ((u >= 834) & (u < 850))) & (v >= 320) & (v < 346)


def from_edge(u, v, h, w):
    """离带子的边多远，往里为正（格）。"""
    return np.minimum(np.minimum(u - 36, w / Z - 37 - u), np.minimum(v - 36, h / Z - 37 - v))


def fill(img, known):
    """已知的地方照旧，空的地方从四周慢慢补过来：一层层缩小，再一层层放大。"""
    h, w = known.shape
    if min(h, w) < 4:
        return np.where(known[..., None] > 0, img, (img * known[..., None]).sum((0, 1)) / max(known.sum(), 1e-6))
    H, W = (h + 1) // 2, (w + 1) // 2

    def halve(a):
        a = np.pad(a, [(0, H * 2 - h), (0, W * 2 - w)] + [(0, 0)] * (a.ndim - 2), mode="edge")
        return a.reshape(H, 2, W, 2, *a.shape[2:]).sum((1, 3))
    k = halve(known)
    low = fill(halve(img * known[..., None]) / np.maximum(k, 1e-6)[..., None], (k > 0).astype(float))
    up = np.stack([np.asarray(Image.fromarray(low[..., c].astype("float32")).resize((W * 2, H * 2), Image.BILINEAR))[:h, :w]
                   for c in range(img.shape[2])], -1)
    return np.where(known[..., None] > 0, img, up)


# ---- 带卷和轮毂 ----

def rings(seed, per_mm, octaves, r, n=8192, span=48.0):
    """一圈一圈的深浅：每毫米大约几圈，宽窄差几个八度。"""
    noise = np.fft.rfft(np.random.default_rng(seed).standard_normal(n))
    f = np.fft.rfftfreq(n, span / n)
    line = np.fft.irfft(noise * np.exp(-.5 * (np.log2(np.maximum(f, 1e-6) / per_mm) / octaves) ** 2), n)
    return np.interp(r, np.linspace(0, span, n, endpoint=False), line / line.std())


def reel(x, y, side, frac, seed):
    """一只轮子：反出来的光、盖住多少、离圆心多远、带卷多大、在哪个方向。"""
    dx, dy = x - side * REEL_X, y - REEL_Y
    r, th = np.hypot(dx, dy), np.arctan2(dy, dx)
    edge = wound(frac)
    facing = np.cos(th - KEY)

    fine, mid, slow = rings(seed, 1.35, .45, r), rings(seed + 1, .42, .6, r), rings(seed + 2, .11, .6, r)
    jitter = np.radians(3.2) * mid + np.radians(2.2) * fine        # 每一圈的边高低差一点点，光就错开一点点

    def fan(a, w, skirt):
        turn = lambda q: np.angle(np.exp(1j * q))
        blade = lambda q: np.exp(-(q / w) ** 2) + skirt * np.exp(-(q / (w * 2.6)) ** 2)
        return blade(turn(th - a - jitter)) + .72 * blade(turn(th - a - np.pi - jitter))
    grain = clip(1 + .16 * fine + .20 * mid + .12 * slow, .35, 2)
    sheen = ((.168 * fan(KEY, np.radians(12.5), .30) + .042 * fan(FILL, np.radians(11), .28)) * grain
             * (.72 + .28 * step(r, HUB, HUB + 9)) * (1 - .22 * step(r, edge - 4, edge)))
    tape = DARK * (1 + .20 * mid + .16 * fine)[..., None] + sheen[..., None] * np.array([1.0, .955, .92])
    tape = tape * (1 - .62 * np.exp(-np.maximum(r - HUB, 0) / .55))[..., None]                 # 挨着轮毂那一线暗
    rim = np.exp(-((r - edge + .16) / .13) ** 2) * (.020 + .12 * (.5 + .5 * facing) ** 2)      # 最外一圈的边
    tape = tape + rim[..., None] * np.array([1, .97, .94])

    ridge = lambda at, w: np.exp(-((r - at) / w) ** 2)
    hub = .790 + .055 * facing * clip(r / HUB)
    hub = hub + ridge(HUB - .32, .20) * (.20 * facing - .06) - ridge(HUB - .75, .16) * .05     # 外沿的倒角
    hub = hub + ridge(10.15, .15) * (-.17 - .10 * facing) + ridge(9.85, .15) * (.10 * facing + .03)
    hub = np.where(r < 9.95, hub - .030, hub)                                                  # 台阶，里头低一层
    hub = hub + ridge(7.05, .24) * (-.20 * facing - .06)
    hub = hub * (1 - .10 * np.exp(-np.maximum(r - 6.6, 0) / .5))

    inside = clip((HUB - r) * K + .5)
    light = tape * (1 - inside[..., None]) + hub[..., None] * np.array([1.0, .985, .955]) * inside[..., None]
    cover = (clip((edge - r) * K + .5) if frac > .001 else inside) * clip((r - 6.62) * K + .5)
    return light, cover, r, edge, th


def read(folder):
    """一份渲好的整张：光（乘过透明度）、透明度、说明。"""
    with open(os.path.join(folder, "meta.json")) as f:
        meta = json.load(f)
    im = np.asarray(Image.open(os.path.join(folder, "base.png")).convert("RGBA")).astype(float) / 255
    return to_light(im[..., :3]) * im[..., 3:], im[..., 3:], meta


def relight(folder):
    """带子正面的一份，把两只轮子换成另画的光。"""
    C, a, meta = read(folder)
    h, w = a.shape[:2]
    u, v, x, y = (q.astype(float) for q in grid(h, w))
    p = float(meta["progress"])
    lab, pin = label(u, v), pins(u, v)
    left, right = np.hypot(x + REEL_X, y - REEL_Y), np.hypot(x - REEL_X, y - REEL_Y)
    wheels = ((left, 1 - p), (right, p))

    # 壳面上浮着的那几道光，从轮子以外补进来
    body = (u >= 48) & (u < w / Z - 48) & (v >= 62) & (v < h / Z - 52)
    posts = np.zeros((h, w), bool)
    for gx, gy in ((-82, 44.5), (82, 44.5), (0, 44.5), (-83.5, -40), (83.5, -40), (-83, 41), (83, 41)):
        posts |= np.hypot(x - gx, y - gy) < 6
    over = fill(C, (body & (np.minimum(left, right) > FULL + 2) & ~lab & ~posts).astype(float))
    n = 41 * Z | 1
    soft = np.hanning(n + 2)[1:-1]
    soft /= soft.sum()
    for ax in (0, 1):
        over = np.apply_along_axis(lambda q: np.convolve(np.pad(q, n // 2, mode="edge"), soft, "valid"), ax, over)
    over = np.minimum(over, np.percentile(over[body], 97))
    tint = np.array(meta["tint"], float) ** 2.12                    # 光透过壳进去一回、出来一回
    tint = tint / max(tint.max(), .80) * min(1, .86 + .14 * tint.mean())
    was = np.zeros((h, w), bool)
    for r, f in wheels:
        was |= (r > HUB + 1.5) & (r < wound(f) - 1)
    was &= ~lab
    lum = C[was].sum(1)
    dark = C[was][lum <= np.percentile(lum, 15)].mean(0)
    want = np.maximum(dark - DARK * tint, .004)
    over = over * np.minimum(want / np.maximum(over[was].mean(0), 1e-4), 1)

    out, al = C.copy(), a.copy()
    for r, f in wheels:                                             # 轮盘顶上有一道横的亮带，是前面那段带子照上去的，压下去
        z = (r > wound(f) + .6) & (r < FULL + .35) & ~lab & ~pin
        if z.sum() < 400:
            continue
        calm = z & (y < REEL_Y + 18) & (y > REEL_Y - 24)
        ref = np.median(out[calm if calm.sum() > 500 else z], 0)
        k = np.where(z, step(y, REEL_Y + 14, REEL_Y + 22), 0)[..., None]
        out = out * (1 - k) + np.minimum(out, ref * 1.04) * k
    for r in (left, right):                                         # 没卷到带子的那片轮盘透一点
        k = (clip((FULL + .7 - r) * 6 + .5) * np.where(lab | pin, 0, 1))[..., None]
        hole = clip((6.3 - r) * 3 + .5)[..., None]
        bright = (C.sum(-1, keepdims=True) > .55 * tint.sum()) & (r < HUB + .4)[..., None]
        t = np.where(bright, 0, (.34 + .18 * hole) * k) * (a > .60)
        cut = np.where(t > 0, np.minimum((1 - t) / np.maximum(al, 1e-3), 1), 1)
        al = al * cut
        out = out * (1 - (1 - cut) * .42)
    for side, f, seed in ((-1, 1 - p, 41), (1, p, 67)):
        light, cover, r, edge, th = reel(x, y, side, f, seed)
        cover = np.where(lab | pin, 0, cover)[..., None]
        away = np.maximum(np.maximum(359.5 - u, u - 834.5), 0) + np.maximum(np.maximum(201.5 - v, v - 467.5), 0)
        away = np.minimum(away, 60)                                 # 挨着标签的地方暗一点
        light = (light * tint + over) * (1 - .42 * np.exp(-away / 2.2) - .16 * np.exp(-away / 7.0))[..., None]
        if f > .001:                                                # 带卷往底下那片轮盘上落的一点影
            sh = np.exp(-np.maximum(r - edge, 0) / 1.1) * (r >= edge) * (.18 + .30 * clip(-np.cos(th - KEY)))
            sh = np.where(lab | pin | (r > FULL + 1), 0, sh)[..., None]
            out = out * (1 - sh * .8)
            al = al + (1 - al) * sh * .55
        out = out * (1 - cover) + light * cover
        al = al * (1 - cover) + cover
    return faded(out, al, u, v)


def faded(out, al, u, v):
    """影子往图边淡到没有。"""
    d = from_edge(u, v, *al.shape[:2])
    f = np.where(d < -1, 1 - smooth(clip(-(d + 1) / 33)), 1)[..., None]
    return out * f, al * f


# ---- 并成一张 ----

def paper_light(folder, contrast=.5):
    """贴纸那块地方的受光（中间值归成一，深浅收一半）、反光、在图上哪里。"""
    with open(os.path.join(folder, "meta.json")) as f:
        meta = json.load(f)
    png = lambda n: to_light(np.asarray(Image.open(os.path.join(folder, n)).convert("RGB")).astype(np.float32) / 255)
    shade, gloss = png("shade.png") * meta["shade_max"], png("gloss.png") * meta["gloss_max"]
    on = np.asarray(Image.open(os.path.join(folder, "mask.png")).convert("L")) > 230
    return 1 + (shade / np.median(shade[..., 1][on]) - 1) * contrast, gloss, meta["rect"]


def resize(a, w, h):
    return np.stack([np.asarray(Image.fromarray(a[..., i].astype(np.float32)).resize((w, h), Image.LANCZOS)) for i in range(3)], -1)


def trim(a, w, h):
    """裁掉四边留给影子的六毫米，缩成每毫米十个像素。"""
    m = 6 * K
    return resize(a[m:m + round(h * K), m:m + round(w * K)], round(w * OUT), round(h * OUT))


def encode(a):
    return (clip(to_screen(np.maximum(a, 0))) * 255 + .5).astype("uint8")


def to_line(x, y, a, b):
    """离一条线段多远。"""
    d = np.array(b) - np.array(a)
    t = clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d))
    return np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1])


def front(folder):
    """带子正面。透明的部分从 clear.npz 来，带卷从满在左、满在右那两份里各取一半。"""
    q = np.load(os.path.join(folder, "clear.npz"))
    mul0, add0, p = q["mul"].astype(np.float32), q["add"].astype(np.float32), float(q["progress"])
    first, last = relight(os.path.join(folder, "start")), relight(os.path.join(folder, "end"))
    h, w = mul0.shape[:2]
    u, v, x, y = grid(h, w)
    lab, pin = label(u, v), pins(u, v)[..., None]
    left, right = np.hypot(x + REEL_X, y - REEL_Y), np.hypot(x - REEL_X, y - REEL_Y)

    # 轮子到导轮那两根带子，看到哪都不一样，先从底子上抹掉，用的时候再画
    def strand(side, f):
        r = wound(f)
        return (side * REEL_X + side * r * .25, REEL_Y + r * .97), (side * 80.4, 46.5)
    near = np.minimum(to_line(x, y, *strand(-1, 1 - p)), to_line(x, y, *strand(1, p))) < 1.1
    near &= (np.minimum(np.hypot(x + 81, y - 45), np.hypot(x - 81, y - 45)) > 5) & ~lab
    known = (~near & ~lab).astype(float)
    mul0 = np.where(near[..., None], fill(mul0, known), mul0)
    add0 = np.where(near[..., None], fill(add0, known), add0)

    shade, gloss, (x0, y0, x1, y1) = paper_light(os.path.join(folder, "start"))
    d = from_edge(u, v, h, w)
    out = []
    for full in (True, False):
        mul, add = mul0.copy(), add0.copy()
        pick = (x < 0)[..., None] == full
        C, a = np.where(pick, first[0], last[0]), np.where(pick, first[1], last[1])
        for r, f, other, g in ((left, 1 - p, right, p), (right, p, left, 1 - p)):           # 原来有带卷的地方，换成旁边空着的轮盘那样
            bare = (r > wound(f) + 1.2) & (r < FULL - .4) & ~lab & ~near
            if bare.sum() < 900 * Z * Z:
                bare = (other > wound(g) + 1.2) & (other < FULL - .4) & ~lab & ~near
            z = ((r > 6.55) & (r <= max(wound(f) + 1.3, HUB + .5)) & ~lab)[..., None]
            mul, add = np.where(z, np.median(mul[bare], 0), mul), np.where(z, np.median(add[bare], 0), add)
        for r in (left, right):                                                             # 再放上满的带卷，或者光一个轮毂
            k = (clip(((FULL if full else HUB) - r) * K + .5) * clip((r - 6.62) * K + .5))[..., None]
            k = np.where(lab[..., None], 0, k)
            mul, add = mul * (1 - k), add * (1 - k) + C * k
        mul, add = np.where(pin, 0, mul), np.where(pin, C, add)
        k = clip(1 - (d - 7) / 3)[..., None] * (d >= -1)[..., None] * .85                   # 壳的边是实的
        mul = clip((mul - .02) / .98) ** .72
        mul, add = clip(mul * (1 - k) + (1 - a) * k) ** .62, add * (1 - k) + C * k
        mul[y0:y1, x0:x1], add[y0:y1, x0:x1] = shade[y0:y1, x0:x1] / LIT, gloss[y0:y1, x0:x1]
        out += [trim(mul, 187, 103), trim(add, 187, 103)]
    return out


def spine(folder):
    q = np.load(os.path.join(folder, "clear-spine.npz"))
    side = os.path.join(folder, "spine")
    C, a, _ = read(side)
    h, w = a.shape[:2]
    u, v, _, _ = grid(h, w)
    C, a = faded(C, a, u, v)
    paper = np.asarray(Image.open(os.path.join(side, "mask.png")).convert("L")).astype(np.float32) / 255
    d = from_edge(u, v, h, w)
    k = clip(1 - (d - 7) / 3)[..., None] * (d >= -1)[..., None] * .25
    mul = clip((q["mul"].astype(np.float32) - .02) / .98) ** .72
    lift = np.percentile(mul[(paper < .05) & (d > 12)], 80, axis=0)
    mul = np.maximum(mul, clip(1 - (d - 4) / 16)[..., None] * lift * .60)
    mul, add = clip(mul * (1 - k) + (1 - a) * k) ** .62, q["add"].astype(np.float32) * (1 - k) + C * k
    shade, gloss, (x0, y0, x1, y1) = paper_light(side)
    mul[y0:y1, x0:x1], add[y0:y1, x0:x1] = shade[y0:y1, x0:x1] / LIT, gloss[y0:y1, x0:x1]
    return [trim(mul, 187, 25), trim(add, 187, 25)]


def shell(folder, path):
    Image.fromarray(np.concatenate([encode(p) for p in front(folder) + spine(folder)], 0)).save(path, quality=90, method=6)


def paper(folder, path):
    """纸套正面、脊、索引卡：上面一排是受光，下面一排是反光。"""
    sheet = np.zeros((1915 + 1905, 1370 + 1870, 3), "uint8")
    for name, x, (w, h) in (("sleeve", 0, (107, 190.5)), ("sleeve-spine", 1080, (28, 190.5)), ("card", 1370, (187, 80.5))):
        shade, gloss, (x0, y0, x1, y1) = paper_light(os.path.join(folder, name))
        for q, y in ((shade / LIT, 0), (gloss, 1915)):
            b = encode(resize(q[y0 + 4:y1 - 4, x0 + 4:x1 - 4], round(w * OUT), round(h * OUT)))
            sheet[y:y + b.shape[0], x:x + b.shape[1]] = b
    Image.fromarray(sheet).save(path, quality=92, method=6)
