"""夜里的海，一条月光。封面看远处的海平线，背面低头看脚边的水。

    python3 paint.py                         # 在这个夹子里重画 cover.jpg、back.jpg、tray.jpg，几分钟
    python3 paint.py --size 360 --out /tmp   # 先看小图

海面是七十四道波叠起来的起伏。每个像素顺着视线找到它看见的那一点水，照那一点的坡度把视线弹回天上，弹到月亮就亮。
片名是海平线上的一排灯，所以水里也照得见。要 numpy、scipy、Pillow。
"""
import argparse
import os
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

SS = 2                                   # 每个像素横竖各算两点
EYE = 3.4                                # 眼睛离水面几米
FOV = 46                                 # 镜头张开几度
MOON_AZ, MOON_EL = np.radians(9.6), np.radians(12.4)
MOON = np.array([np.sin(MOON_AZ) * np.cos(MOON_EL), np.cos(MOON_AZ) * np.cos(MOON_EL), np.sin(MOON_EL)])
MOON_R = np.radians(1.42)
TITLE_AZ, TITLE_EL = (-19.0, -1.2), 1.5  # 片名占天上哪一段（度）
FONTS = ["/System/Library/Fonts/Optima.ttc", "C:/Windows/Fonts/Candara.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]


# ---- 天 ----

@lru_cache(None)
def title(text="Nocturnes", gap=34):
    """片名那排灯：回清楚的一份，和化开的一份（灯自己的光晕）。"""
    path = next((f for f in FONTS if os.path.exists(f)), None)
    font = ImageFont.truetype(path, 300) if path else ImageFont.load_default(300)
    im = Image.new("L", (2600, 520))
    d = ImageDraw.Draw(im)
    x = 30
    for c in text:
        d.text((x, 400), c, font=font, fill=255, anchor="ls")
        x += d.textlength(c, font=font) + gap
    lit = np.asarray(im.crop((0, 0, int(x - gap + 30), 520))).astype(np.float32) / 255
    return lit, gaussian_filter(lit, 16)


def lamps(az, el):
    """天上这个方向有没有片名的灯。"""
    lit, halo = title()
    h, w = lit.shape
    wide = TITLE_AZ[1] - TITLE_AZ[0]
    u = (np.degrees(az) - TITLE_AZ[0]) / wide * w
    v = h - (np.degrees(el) - TITLE_EL + .95) / (wide * h / w) * h
    inside = (u >= 0) & (u < w - 1) & (v >= 0) & (v < h - 1)
    ui, vi = np.clip(u, 0, w - 1).astype(int), np.clip(v, 0, h - 1).astype(int)
    return np.where(inside, lit[vi, ui], 0), np.where(inside, halo[vi, ui], 0)


def noise(x, y, seed):
    g = np.random.default_rng(seed).random((256, 256)).astype(np.float32)
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - xi, y - yi
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    at = lambda i, j: g[j % 256, i % 256]
    return ((at(xi, yi) * (1 - u) + at(xi + 1, yi) * u) * (1 - v)
            + (at(xi, yi + 1) * (1 - u) + at(xi + 1, yi + 1) * u) * v)


def clouds(x, y, seed, octaves=6):
    return sum(noise(x * 2 ** i, y * 2 ** i, seed + i) * .5 ** (i + 1) for i in range(octaves)) / (1 - .5 ** octaves)


def sky(d, words, mirrored=False):
    """方向 → 光。mirrored 是水里照见的那一份：月亮和灯按真的那么亮算，直接看见的收一收，免得糊成一片白。"""
    az, el = np.arctan2(d[..., 0], d[..., 1]), np.arcsin(np.clip(d[..., 2], 0, 1))
    t = np.clip(el / .9, 0, 1)[..., None]
    base = np.array([.034, .046, .090]) * (1 - t) ** 3 + np.array([.0040, .0092, .0300]) * (1 - (1 - t) ** 3)

    u, v = az * 3.4 + 9, el * 11 + 3
    cl = np.clip((clouds(u + .9 * clouds(u * 1.3, v * 1.1, 40), v, 20) - .47) / .20, 0, 1)
    cl = cl * cl * (3 - 2 * cl) * np.exp(-((el - .23) / .24) ** 2)

    off = np.arccos(np.clip(d @ MOON, -1, 1))        # 离月亮多远
    glow = .55 * np.exp(-off / .018) + .10 * np.exp(-off / .080) + .022 * np.exp(-off / .30)
    disc = np.clip((MOON_R - off) / np.radians(.05) + .5, 0, 1)
    face = (.93 + .07 * noise(az * 160 + 7, el * 160 + 3, 77)
            - .26 * np.clip((clouds(az * 46 + 3, el * 46 + 8, 90, 4) - .50) / .16, 0, 1))
    warm = np.array([1., .955, .86])
    light = (disc * face * (24. if mirrored else 1.))[..., None] * warm * (1 - .42 * cl[..., None])
    if words:
        lit, halo = lamps(az, el)
        light = light + (lit * (1.5 if mirrored else .92) + halo * (.06 if mirrored else .10))[..., None] * np.array([1., .93, .80])
    lined = (cl * (.020 + glow))[..., None] * np.array([.92, .94, 1.])
    return (base * (1 - .45 * cl[..., None])
            + (glow * (1 - .35 * cl))[..., None] * warm * np.array([.80, .88, 1.]) * .62 + lined * .55 + light)


# ---- 水 ----

@lru_cache(None)
def waves(n=74, seed=5):
    """一道一道的波：波长从十六厘米到二十六米，方向围着一个风向散开，长的高、短的低。"""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        lam = .16 * (26 / .16) ** (i / (n - 1))
        th = np.pi / 2 + .35 + rng.normal(0, .55)
        k = 2 * np.pi / lam
        amp = .0070 * lam ** .92 * rng.uniform(.6, 1.35)
        out.append((k * np.cos(th), k * np.sin(th), amp, rng.uniform(0, 6.28), lam))
    return out


def slope(x, y, footprint):
    """水面这一点往哪边斜。比一个像素还短的波看不清，不算进坡度，记成「有多碎」。"""
    sx, sy, rough = np.zeros_like(x), np.zeros_like(x), np.zeros_like(x)
    for kx, ky, amp, phase, lam in waves():
        seen = np.clip(lam / (footprint * 2.6) - .35, 0, 1)
        c = np.cos(kx * x + ky * y + phase) * amp
        sx += c * kx * seen
        sy += c * ky * seen
        rough += (1 - seen) * .5 * amp * amp * (kx * kx + ky * ky)
    return sx, sy, rough * 2.6 + .00045


def band(job):
    """横着的一条画面。"""
    y0, y1, size, back, rays = job
    rng = np.random.default_rng(100 + y0)
    f = .5 * size / np.tan(np.radians(FOV / 2))
    horizon = (-.10 if back else .405) * size
    yy, xx = np.mgrid[y0:y1, 0:size].astype(np.float32)
    X = (xx + .5 - size / 2) / f
    D = np.stack([X, np.ones_like(X), -(yy + .5 - horizon) / f], -1)
    D /= np.linalg.norm(D, axis=-1, keepdims=True)
    out = np.zeros((*xx.shape, 3))

    sea = D[..., 2] < -1e-4
    if (~sea).any():
        out[~sea] = sky(D[~sea], not back)
    if sea.any():
        d = D[sea]
        t = np.minimum(-EYE / np.minimum(d[:, 2], -1e-4), 4000)
        sx, sy, rough = slope(d[:, 0] * t, d[:, 1] * t, t / f * np.clip(1 / np.maximum(-d[:, 2], .02), 1, 60))
        total, weight = np.zeros((len(d), 3)), np.full(len(d), 1e-6)
        q0, q1 = rng.random(len(d)), rng.random(len(d))
        for i in range(rays):                        # 看不清的小波：按它们有多碎，把坡度抖几十下，平均起来就是一片碎光
            u = (i + q0) / rays
            turn = 2 * np.pi * ((i * .61803399 + q1) % 1)
            far = np.sqrt(-2 * np.log(np.clip(1 - u * .997, 1e-4, 1))) * np.sqrt(rough)
            n = np.stack([-(sx + far * np.cos(turn)), -(sy + far * np.sin(turn)), np.ones(len(d))], -1)
            n /= np.linalg.norm(n, axis=-1, keepdims=True)
            c = np.clip(-(d * n).sum(-1), .018, 1)
            r = d + 2 * c[:, None] * n
            w = c / n[:, 2] * np.where(r[:, 2] < 0, .25, 1.)
            r[:, 2] = np.abs(r[:, 2])
            r /= np.linalg.norm(r, axis=-1, keepdims=True)
            fresnel = (.02 + .98 * (1 - c) ** 5)[:, None]
            weight += w
            total += w[:, None] * (np.minimum(sky(r, not back, True), 24) * fresnel + np.array([.0010, .0032, .0052]) * (1 - fresnel))
        haze = np.exp(-t / 900)[:, None]
        out[sea] = total / weight[:, None] * haze + np.array([.030, .044, .084]) * (1 - haze) * .8
    return out.astype(np.float32)


# ---- 一张 ----

def paint(n, back, rays, jobs):
    size = n * SS
    step = max(8, size // 60 // SS * SS)
    work = [(y, min(y + step, size), size, back, rays) for y in range(0, size, step)]
    with ProcessPoolExecutor(jobs) as pool:
        out = np.concatenate(list(pool.map(band, work)), 0)
    out = out.reshape(n, SS, n, SS, 3).mean((1, 3))
    s = n / 700
    hot = np.clip(out - .35, 0, None)                # 最亮的地方往外化开一点
    out = out + .10 * gaussian_filter(hot, (5 * s, 5 * s, 0)) + .07 * gaussian_filter(hot, (22 * s, 22 * s, 0))
    out = out * 1.55
    out = out / (1 + out * .36)
    out = np.where(out <= .0031308, 12.92 * out, 1.055 * np.power(np.maximum(out, 1e-9), 1 / 2.4) - .055)
    out += np.random.default_rng(1).normal(0, .0035, out.shape[:2])[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype("uint8"))


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--size", type=int, default=1440, help="边长几个像素")
    p.add_argument("--out", default=here, help="出到哪个夹子")
    p.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 2), help="几个进程一起算")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)

    paint(a.size, False, 36, a.jobs).save(os.path.join(a.out, "cover.jpg"), quality=88, optimize=True)
    print("cover.jpg")
    back = paint(a.size, True, 30, a.jobs)
    back.save(os.path.join(a.out, "back.jpg"), quality=88, optimize=True)
    print("back.jpg")
    k = a.size / 1440                                # 正面左边透出来的那一条，从背面最左边裁
    back.crop((0, round(60 * k), round(186 * k), round(1435 * k))).resize((178, 1316)).save(os.path.join(a.out, "tray.jpg"), quality=88)
    print("tray.jpg")
