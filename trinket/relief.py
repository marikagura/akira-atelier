"""杯身那一圈浮雕：一根藤绕着起伏一圈，不断头；上面的弯里长葡萄叶，下面的弯里垂葡萄，卷须往回卷。

出来的是一张高低图：行是杯身的高度，列是绕一圈的角度（正面是 0）。图在平面上算好了，再由
objects/goblet.py 沿法线从杯壁上隆起来——不是拿一个个小零件往杯壁上贴。
"""
import math

import numpy as np


def spline_through(points, k=8, closed=False):
    """过点的样条（Catmull-Rom），每段细分 k 份。"""
    n = len(points)
    out = []
    for i in range(n if closed else n - 1):
        at = (lambda j: points[j % n]) if closed else (lambda j: points[min(max(j, 0), n - 1)])
        p0, p1, p2, p3 = at(i - 1), at(i), at(i + 1), at(i + 2)
        for q in range(k):
            u = q / k
            out.append(tuple(.5 * (2 * p1[j] + (p2[j] - p0[j]) * u
                                   + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u * u
                                   + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * u ** 3) for j in (0, 1)))
    return out if closed else out + [points[-1]]


# 一片葡萄叶的右半边轮廓（叶柄在下，叶尖在上），镜像成整片
HALF_LEAF = [(0, .10), (.07, .055), (.15, -.02), (.27, -.045), (.36, .035), (.345, .14), (.29, .215),
             (.42, .270), (.565, .400), (.500, .500), (.330, .535), (.275, .60), (.250, .72), (.140, .880)]
LEAF = spline_through(HALF_LEAF + [(0, 1.)] + [(-x, y) for x, y in HALF_LEAF[:0:-1]], 8, True)
VEINS = [((0, .10), (0, .95)), ((0, .13), (.49, .395)), ((0, .13), (-.49, .395)), ((0, .11), (.29, .010)),
         ((0, .11), (-.29, .010)), ((0, .46), (.19, .68)), ((0, .46), (-.19, .68)), ((.22, .245), (.33, .42)),
         ((-.22, .245), (-.33, .42))]


def segment_distance(x, y, a, b):
    """点 (x, y)（可以是整张网格）到线段 ab 的距离，和垂足在线段上的位置 0~1。"""
    (ax, ay), (bx, by) = a, b
    dx, dy = bx - ax, by - ay
    t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy + 1e-12), 0, 1)
    return np.hypot(x - ax - t * dx, y - ay - t * dy), t


def leaf_height(x, y, rim=.10):
    """一片葡萄叶的高低：边上圆下去，叶脉是细沟，脉和脉之间鼓起来。"""
    d = np.full(x.shape, 9.)
    inside = np.zeros(x.shape, bool)
    n = len(LEAF)
    for i in range(n):
        (ax, ay), (bx, by) = LEAF[i], LEAF[(i + 1) % n]
        d = np.minimum(d, segment_distance(x, y, (ax, ay), (bx, by))[0])
        crosses = (ay > y) != (by > y)
        inside ^= crosses & (x < (bx - ax) * (y - ay) / (by - ay + 1e-12) + ax)
    d = np.where(inside, d, 0)
    q = np.minimum(d / rim, 1)
    h = np.sqrt(np.clip(1 - (1 - q) ** 2, 0, 1))
    v = np.full(x.shape, 9.)
    for a, b in VEINS:
        dist, t = segment_distance(x, y, a, b)
        v = np.minimum(v, dist + .012 * t)
    return h * (1 - .30 * np.exp(-(v / .075) ** 2) - .42 * np.exp(-(v / .020) ** 2))


def vine_relief(theta, heights, radii, waves=4, mid=.02, amp=.36, lip=0):
    """整圈浮雕的高低图，形状 (len(heights), len(theta))。
    theta 是绕一圈的角度（均匀），heights/radii 是杯壁从下到上每一行的高度和半径。"""
    H = np.zeros((len(heights), len(theta)), np.float32)
    d_theta = theta[1] - theta[0]
    full = 2 * math.pi

    def window(s, z, rx, rz):
        """(角度 s, 高度 z) 周围一小块的行号、列号（列绕一圈接回来）和这些列的角度。"""
        j0 = np.searchsorted(heights, z - rz)
        j1 = np.searchsorted(heights, z + rz)
        m = int(rx / max(.2, np.interp(z, heights, radii)) / d_theta) + 2
        i0 = int(round((s - theta[0]) / d_theta))
        ii = np.arange(i0 - m, i0 + m + 1)
        return np.arange(j0, j1), ii % len(theta), ii * d_theta + theta[0]

    def put(J, I, h):
        H[np.ix_(J, I)] = np.maximum(H[np.ix_(J, I)], h)

    def stroke(points, r, up=1.):
        """顺着一串 (角度, 高度) 走一根圆梗；r 是粗细，也可以是 r(t)。"""
        n = len(points)
        for i, (s, z) in enumerate(points):
            q = r(i / max(1, n - 1)) if callable(r) else r
            J, I, si = window(s, z, q * 1.05, q * 1.05)
            if len(J):
                put(J, I, np.sqrt(np.clip(q * q - ((si[None] - s) * radii[J][:, None]) ** 2
                                          - (heights[J][:, None] - z) ** 2, 0, None)) * up)

    def dense(points, step=.005):
        out = [points[0]]
        for a, b in zip(points, points[1:]):
            length = math.hypot((b[0] - a[0]) * .86, b[1] - a[1])
            m = max(1, int(length / step))
            out += [(a[0] + (b[0] - a[0]) * q / m, a[1] + (b[1] - a[1]) * q / m) for q in range(1, m + 1)]
        return out

    def vine_z(s):
        return mid - amp * math.cos(waves * s)

    # 主藤
    stroke([(s, vine_z(s)) for s in np.linspace(-math.pi, math.pi, 2600, endpoint=False)], .034, 1.05)

    for k in range(waves):
        s0 = full * k / waves
        # 叶：从弯底往上长
        size = .68
        z0 = mid - amp + .095
        J, I, si = window(s0, z0 + .5 * size, .60 * size, .66 * size)
        x = (si[None] - s0) * radii[J][:, None] / size
        y = (heights[J][:, None] - z0) / size * np.ones_like(x)
        put(J, I, leaf_height(x / .80, y) * .054)
        stroke(dense(spline_through([(s0 - .05, vine_z(s0 - .05)), (s0 - .018, mid - amp + .05), (s0, z0 + .10)], 8)),
               .018, 1.15)

        # 葡萄：从弯顶垂下来，一串十二排成倒三角
        s1 = s0 + math.pi / waves
        zt = mid + amp
        stroke(dense(spline_through([(s1 + .04, vine_z(s1 + .04)), (s1 + .014, zt - .05), (s1, zt - .13)], 8)),
               .017, 1.15)
        r, u = .0505, .090
        r_mid = float(np.interp(zt - .35, heights, radii))
        for row, count in enumerate((3, 4, 5, 4, 3, 2, 1)):
            for q in range(count):
                dx = (q - (count - 1) / 2) * u
                zz = zt - .150 - row * u * .84
                J, I, si = window(s1 + dx / r_mid, zz, r, r)
                put(J, I, np.sqrt(np.clip(r * r - ((si[None] - s1) * radii[J][:, None] - dx) ** 2
                                          - (heights[J][:, None] - zz) ** 2, 0, None)) * 1.05)

        # 卷须：藤往上走到一半，顺着它的方向抽出一根，往回卷
        for side in (1, -1):
            sq = .60 * math.pi / waves
            rq = .87
            tx, tz = rq, amp * waves * math.sin(waves * sq)
            length = math.hypot(tx, tz)
            tx, tz = tx / length, tz / length
            r0 = .165
            a0 = math.atan2(-tx, tz)
            p = (sq * rq, vine_z(sq))
            run = .17
            c = (p[0] + run * tx - r0 * math.cos(a0), p[1] + run * tz - r0 * math.sin(a0))
            path = [p]
            for q in range(80):
                t = q / 79
                rr = min(r0 * (1 - t) ** .85 + .020, r0)
                a = a0 + t * 3.35 * math.pi
                path.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a)))
            stroke(dense([(s0 + side * px / rq, pz) for px, pz in path], .004),
                   lambda t: .0195 * (1 - .42 * t), 1.1)
            e = path[-1]
            J, I, si = window(s0 + side * e[0] / rq, e[1], .03, .03)
            put(J, I, np.sqrt(np.clip(.027 ** 2 - ((si[None] - s0) * radii[J][:, None] - side * e[0]) ** 2
                                      - (heights[J][:, None] - e[1]) ** 2, 0, None)) * 1.05)

    # 杯底托着一圈长瓣
    count = 20
    J = np.arange(np.searchsorted(heights, -.955), np.searchsorted(heights, -.46))
    f = np.abs(((theta / full * count + .5) % 1 - .5) * 2)[None]
    zz = heights[J][:, None]
    t = np.clip((-.47 - zz) / .24, 0, 1)
    w = np.sin(.5 * math.pi * t) ** .72 * .95
    h = np.where((f < w) & (t > 0),
                 np.sqrt(np.clip(1 - (f / np.maximum(w, 1e-3)) ** 2.4, 0, 1)) * .026
                 * np.minimum(1, t * 2.6 + .25) * (1 - .30 * np.exp(-(f / .085) ** 2)), 0)
    put(J, np.arange(len(theta)), h * np.clip((zz + .97) / .10, 0, 1))

    if lip:   # 口沿底下也垂一圈瓣，跟杯底的对着（这只杯子没开）
        count = 24
        J = np.arange(np.searchsorted(heights, .78), len(heights))
        f = np.abs((theta / full * count + .5) % 1 - .5)[None] * 2
        zz = heights[J][:, None]
        t = np.clip((zz - .80) / .17, 0, 1)
        w = np.sin(.5 * math.pi * t) ** .72 * .95
        h = np.where((f < w) & (t > 0),
                     np.sqrt(np.clip(1 - (f / np.maximum(w, 1e-3)) ** 2.4, 0, 1)) * .022
                     * np.minimum(1, t * 2.6 + .25) * (1 - .30 * np.exp(-(f / .085) ** 2)), 0)
        put(J, np.arange(len(theta)), h * np.clip((1.06 - zz) / .04, 0, 1))
    return H


def box_blur(H, n, wrap=True):
    """三遍小方窗，效果接近高斯模糊；列方向绕一圈首尾相接。"""
    for _ in range(3):
        for axis in (0, 1):
            pad = [(0, 0), (0, 0)]
            pad[axis] = (n, n)
            G = np.pad(H, pad, mode="wrap" if axis == 1 and wrap else "edge")
            c = np.cumsum(G, axis=axis, dtype=np.float64)
            c = np.insert(c, 0, 0, axis=axis)
            k = 2 * n + 1
            H = ((np.take(c, np.arange(k, c.shape[axis]), axis=axis)
                  - np.take(c, np.arange(0, c.shape[axis] - k), axis=axis)) / k).astype(np.float32)
    return H
