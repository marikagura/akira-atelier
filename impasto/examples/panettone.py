"""示例：帕内托内 (Panettone) —— 出炉以后要头朝下吊一整夜的圣诞面包。
杆子底下是米兰的雪，杆子上头是秘鲁的盛夏，一杯滚烫的热巧克力；最左边包好的那一片，留到二月三号。

    python3 -I examples/panettone.py <前缀> <K>      # K=1 试看，K=1.6 成稿
"""
import os
import sys
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "oleum"))
from minutiae import *
from scaena import littera

materia("crusta", "3c1808 7a3c14 b46a28 dc9a4c f2c480 fce6bc fffaf0", ink="34140a", gloss=.16, lift=.0, soft=.75); materia("carta", "4a2a18 7c5030 ac7c50 d0a678 ecd0a8 faeace fffaf0", ink="3a2012", gloss=.02, lift=.0, soft=.6)
for n_, r_, l_ in (("crusta", 8, 44), ("carta", 6, 80)): RAD[n_] = r_; SEG[n_] = l_; TIP[n_] = dict(g=.08, d=.02)
YP = 226.0; sg = lambda x: YP + 16 * math.sin((x - 150) / 2350 * math.pi)


def panis(F, M, x, k, rot, h, g, cut=False):
    """一只帕内托内，头朝下。h 吊绳多长。"""
    o = np.array([x, sg(x) + 10.0]); t = lambda P: o + (np.asarray(P, float) * k + [0, h]) @ rot2(rot); u, v = lin(-math.pi / 2, math.pi / 2, 61), lin(0, 1, 40); U, V = np.meshgrid(u, v, indexing="ij"); W = 108 + 8 * V + 2.4 * np.cos(U * 34); P = np.zeros((61, 40, 3)); P[..., :2] = t(np.stack([W * np.sin(U), 6 + 150 * V + 15 * np.cos(U)], -1)); P[..., 2] = 60 + W * np.cos(U) * k; F.patch(P.transpose(1, 0, 2), "carta", tone=(.07 * np.cos(U * 34)).T, grain=(4, 14)); lev(F, 60)          # 那一圈纸
    U, V = np.meshgrid(u, lin(0, 1, 34), indexing="ij"); a = V * math.pi / 2; W = 134 * np.cos(a) ** .72; W = np.where(V < .12, 116 + (V / .12) * 16, W); P = np.zeros((61, 34, 3)); P[..., :2] = t(np.stack([W * np.sin(U), 152 + 128 * np.sin(a) ** 1.05 + 15 * np.cos(U) * np.cos(a) + 4 * np.sin(U * 5 + x)], -1)); P[..., 2] = 60 + W * np.cos(U) * k; F.patch(P, "crusta", tone=.04 * np.sin(U * 9 + V * 11 + x), grain=(7, 6), ga=.10); lev(F, 58); return t, k


def farcimen(M, t, k, x, g, cut):
    for i in range(26):                                        # 葡萄干、糖渍果皮
        a, r = g.uniform(-1.2, 1.2), g.uniform(.10, .92); yy = 152 + 128 * math.sin(r * math.pi / 2); w = 134 * math.cos(r * math.pi / 2) ** .72; p = t([(w * math.sin(a), yy + 13 * math.cos(a) * math.cos(r * 1.57))])[0]
        if i % 3 == 0: M([p + [-6 * k, -3 * k], p + [6 * k, 3 * k]], 5.0 * k, "8a4a10", 84, t=.2); M([p + [-5 * k, -4 * k], p + [5 * k, 2 * k]], 3.6 * k, ("f8a83c", "a8c850", "f0c040")[i % 9 // 3], 84.2, t=.2)
        else: lapillus(M, p, g.uniform(5, 8) * k, "4a2438", 84, li=.8, base="1c0a14")
    for s in ((-1, 1), (1, 1)): W = S_([tuple(t([(s[0] * 96, 176)])[0]), tuple(t([(s[0] * 30, 238)])[0]), tuple(t([(-s[0] * 34, 262)])[0])], d=3); M(W[::5], 5.4 * k, "7a3c14", 82, a=.8, t=.8); M(W[::5] - [1.5, 1.5], 3.6 * k, "fce6bc", 82.2, a=.9, t=.8)          # 顶上那两刀
    for y in (34, 126): M(t([(110 * math.sin(a), y + 15 * math.cos(a)) for a in lin(-1.5, 1.5, 20)]), 2.0 * k, "7c5030", 83, a=.8, t=.05, l=1.0)
    for i, a in enumerate(lin(-1.15, 1.15, 7)): p = t([(112 * math.sin(a), 80 + 15 * math.cos(a))])[0]; q = k * (.45 + .55 * math.cos(a)); [M([p + 13 * q * np.array([math.cos(v), math.sin(v)]), p + 3 * q * np.array([math.cos(v), math.sin(v)])], 3.0 * q, "b4434a", 83.2, t=.7) for v in lin(0, 5.5, 8)]; M([p - [.5, 0], p + [.5, 0]], 3.6 * q, "f0c866", 83.4)          # 纸上印的小花
    for y in (26, 48): a, b = t([(-152, y)])[0], t([(152, y + 6)])[0]; M([a, (a + b) / 2, b], 3.2 * k, "3a3c50", 56, t=.03, l=1.0); M([a - [0, 1], (a + b) / 2 - [0, 1], b - [0, 1]], 1.6 * k, "d0d6e4", 56.1, t=.03, l=1.0); [M([a_, a_ + (b_ - a_) * .16], 3.0 * k, "d0d6e4", 86, t=.03, l=1.0) if False else None for a_, b_ in ((a, b),)]; lapillus(M, a, 5.4 * k, "e8c068", 57, base="4a2c10")
    for s in (-1, 1): e = t([(s * 142, 30)])[0]; top = np.array([x + s * 92 * k, sg(x) - 4]); filum(M, np.array([e + (top - e) * f for f in lin(0, 1, 18)]), 2.6, 55, dk="6a4a2a", md="dcc08c", lt="fff6dc", tw=6); [M([top + [o * 5, -13], top + [o * 5 + 1, 13]], 2.4, c, 92, t=.1) for o in (-1, 0, 1) for c in ("6a4a2a", "e8d0a0")]


def build(M):
    F = Forma((100, 0, 2560, 930)); g = np.random.default_rng(1919); x = lin(150, 2500, 90); F.tube(np.column_stack([x, [sg(v) for v in x], np.full(90, 340.0)]), 15, "lignum", n=15, grain=(16, 5)); lev(F, 88)
    PN = [(420, 1.24, .05, 60, False), (850, 1.12, -.04, 128, False), (1285, 1.34, .02, 62, False), (1730, 1.14, .05, 140, False), (2160, 1.26, -.05, 58, False)]; T_ = [panis(F, M, a, k, r, h, g) for a, k, r, h, c in PN]; F.paint(); [farcimen(M, t, k, a[0], g, a[4]) for (t, k), a in zip(T_, PN)]
    for x_ in (170, 2482): M([(x_, sg(x_) - 15), (x_, sg(x_) + 15)], 5, "e8c068", 93, t=.1); lapillus(M, (x_ + (-16 if x_ < 999 else 16), sg(x_)), 17, "d29a38", 93, base="4a2410")
    # 杆子上头：秘鲁的夏天
    s = np.array([2236.0, 100.0]); glow(M, s, 120, 60, 20, col=("ffd880", "ffe49a", "fff0bc"), a=.7, w=3.6, r0=.50, g=g)
    for i in range(16): a = i * math.pi / 8; d = np.array([math.cos(a), math.sin(a)]); n = np.array([-d[1], d[0]]); r1 = (78, 66)[i % 2]; P = [s + d * (46 + (r1 - 46) * f) + n * 4 * math.sin(f * 6.3) * (i % 2) for f in lin(0, 1, 8)]; M(P, 5.6, "c8782c", 21, t=.85); M(P, 4.0, ("fbc044", "f8a838")[i % 2], 21.2, t=.85)
    for i in g.permutation(60): k = math.sqrt((i + .5) / 60); a = i * 2.4; p = s + 40 * k * np.array([math.cos(a), math.sin(a)]); M([p - [5, 0], p + [5, 1]], 4.6, mixr(("e07a24", "f8b43c", "fde07c", "fffbe0"), np.clip(1 - .8 * k + g.normal(0, .06), 0, 1)), 22 + (1 - k) * .1, t=.2)
    c = np.array([1905.0, sg(1905) - 66.0])                    # 热巧克力
    for i, f in enumerate(lin(0, 1, 13)): w = 46 * (1 - .20 * f ** 2); [M([c + [w * math.sin(a), 52 * f + 10 * math.cos(a)] for a in lin(a0, a0 + .8, 5)], 4.2, mixr(NIX, np.clip(.96 - .5 * max(0, math.sin(a0 + .6)) - .14 * f, 0, 1)), 90, t=.02, l=1.0) for a0 in lin(-1.5, .72, 4)]
    M([c + [44 + 26 * math.sin(a), 24 - 20 * math.cos(a)] for a in lin(.1, 3.0, 14)], 6.4, "8a86a4", 89.5, t=.05, l=1.0); M([c + [44 + 26 * math.sin(a), 23 - 20 * math.cos(a)] for a in lin(.1, 3.0, 14)], 4.4, "ffffff", 89.6, t=.05, l=1.0)
    for v in lin(-.85, .85, 6): w = 43 * math.sqrt(1 - v * v); M([c + [-w, 9 * v], c + [w, 9 * v]], 2.2, mixr(("2c120c", "5c2c1c", "8c4c30"), np.clip(.5 + .4 * v + g.normal(0, .08), 0, 1)), 91, t=.05, l=1.0)
    M([c + [46 * math.cos(a), 10 * math.sin(a)] for a in lin(0, 6.283, 30)], 3.2, "ffffff", 91.4, t=0, l=1.0); [M([c + [w_ * math.sin(a), y + 9 * math.cos(a)] for a in lin(-1.4, 1.4, 12)], 2, "d0607c", 91.2, a=.9, t=.1) for y, w_ in ((20, 45.6), (25, 45))]
    for j, dx in enumerate((-16, 4, 20)): M(S_([tuple(c + [dx, -8]), tuple(c + [dx - 9, -34]), tuple(c + [dx + 8, -62]), tuple(c + [dx - 2, -96 - 8 * j])], d=3)[::4], 4.2, "d0c8d8", 30, a=.7, t=.8)          # 热气
    # 留到二月三号的那一片
    b = np.array([228.0, sg(228) - 15.0]); Y = [(-58, 0), (60, 0), (66, -34), (30, -66), (-20, -74), (-56, -50)]; implere(M, S_([tuple(b + p) for p in np.array(Y, float)], True, 3), 4.2, lambda p: mixr(("8c7c70", "c4b4a0", "e8dcc8", "fbf4e6"), np.clip(.74 - .008 * ((p - b) @ [.7, .4]) + g.normal(0, .07), 0, 1)), 90, ang=.5)
    for P in ([(-50, -44), (-10, -30), (4, -2)], [(-18, -72), (-6, -40), (-10, -4)], [(32, -64), (16, -36), (20, -2)], [(62, -34), (34, -26), (30, -2)]): M([b + p for p in np.array(P, float)], 1.6, "8c7c70", 91, a=.8, t=.4)
    for P in ([(-60, -24), (0, -34), (66, -22)], [(6, -72), (2, -36), (8, 0)]): M([b + p for p in np.array(P, float)], 3.4, "a83048", 92, t=.05, l=1.0); M([b + p - [.6, 1] for p in np.array(P, float)], 1.4, "f0a0a8", 92.1, a=.9, t=.1)
    for s_ in (-1, 1): M(S_([tuple(b + [3, -36]), tuple(b + [3 + s_ * 20, -54]), tuple(b + [3 + s_ * 26, -38]), tuple(b + [3, -34])], d=2)[::3], 3.0, "c8485c", 93, t=.1)
    M([b + [6, -34], b + [84, -56]], 1.6, "a83048", 93); T = [b + p for p in np.array([(84, -76), (146, -76), (146, -40), (84, -40), (74, -58)], float)]; implere(M, T, 3.4, "f6e6c4", 94, ang=0); M(T + T[:1], 1.8, "7a4c28", 94.5, t=0, l=1.0); littera(SimpleNamespace(M=M), "3 II", b[0] + 116, b[1] - 67, 18, "7a2034", z=95, cen=True, r=1.6)
    for x, y, R, st in ((176, 560, 20, 5), (640, 690, 24, 6), (640, 372, 12, 3), (1064, 560, 15, 4), (1064, 820, 20, 5), (1510, 740, 23, 6), (1506, 440, 11, 3), (1950, 700, 18, 5), (1946, 420, 12, 3), (2386, 640, 22, 5), (2464, 430, 14, 4), (2440, 812, 14, 4), (330, 780, 14, 4), (820, 868, 11, 3), (1720, 868, 13, 4)): nix(M, (x, y), R, st, g.uniform(0, 1), 20, g)          # 杆子底下：米兰的雪
    for _ in range(46): p = np.array([g.uniform(130, 2520), g.uniform(300, 900)]); r_ = g.uniform(1.6, 3.8); M([p - [.4, 0], p + [.4, 0]], r_ + .9, "9cc0dc", 18); M([p - [.4, 0], p + [.4, 0]], r_, "f4fafe", 18.2)
    return F


if __name__ == "__main__": M = Manus(5); F = build(M); pinge(F, sys.argv[1], float(sys.argv[2]), extra=M.S, hue=.012)
