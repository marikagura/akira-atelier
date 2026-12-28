"""示例：有云 (There Was a Cloud) —— 伊辛的国王喝了一口烫汤，死了；泥板上最后单独一格写着：有云。
王座空着，汤的热气绕过去，在上头坐成一朵云，戴着王冠。

    python3 -I examples/cloud_on_the_throne.py <前缀> <K>      # K=1 试看，K=1.6 成稿
"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "oleum"))
from minutiae import *

materia("purpura", "3c0a24 74183e ac3458 d4627c eca0a8 fad0ce fff2ee", ink="320820", gloss=.10, lift=.02, soft=.8); materia("argilla", "4a2c1e 7c5038 a8765a c89c7c e0c0a2 f2dec8 fdf4e8", ink="3a2216", gloss=.04, lift=.03, soft=.6); RAD.update(purpura=8, argilla=7); SEG.update(purpura=60, argilla=40); TIP.update({n: dict(g=.07, d=.01) for n in ("purpura", "argilla")})
X0 = 1690.0; PV = ("3c0a24", "74183e", "ac3458", "d4627c", "eca0a8", "fad0ce"); m_ = lambda P: np.concatenate([np.asarray(P, float), (np.asarray(P, float) * [-1, 1])[::-1]])


def thronus(F, M, g):
    """王座：金的，红丝绒的靠背，狮子脚。"""
    T = lambda P: np.asarray(P, float) + [X0, 0]; gol = dict(dk="5a3010", md="d8a040", lt="fff0b8"); fi = lambda P, w, z, s=(1, -1): [filum(M, T(S_(np.asarray(P, float) * [q, 1], d=2)), w, z, **gol) for q in s]
    BK = m_(S_([(0, 118), (52, 122), (92, 150), (120, 196), (150, 214), (160, 260), (150, 400), (146, 560)], d=5)); F.plate(T(BK), 20, 10, "aurum2"); IN = m_(S_([(0, 172), (44, 176), (76, 204), (100, 244), (116, 300), (112, 420), (110, 560)], d=5)); F.plate(T(IN), 34, 8, "purpura")
    for x in np.arange(-92, 93, 46):                           # 丝绒上的菱形扣
        for j, y in enumerate(np.arange(238, 560, 56)):
            xx = x + 23 * (j % 2)
            if abs(xx) > np.interp(y, [172, 204, 244, 300], [20, 66, 92, 106]): continue
            p = T([(xx, y)])[0]; [M([p, p + np.array([s * 11.5, 14]), p + np.array([s * 23, 28 * 2 * .98])], 3.0, "5a1030", 60, a=.75, t=.4) for s in (-1, 1) if abs(xx + s * 23) < 104 and y < 520]; [M([p + np.array([s * 4 - 3, 8]), p + np.array([s * 20 - 3, 48])], 2.2, "f4b4b8", 60.2, a=.6, t=.6) for s in (-1, 1) if abs(xx + s * 23) < 100 and y < 520]; lapillus(M, p, 5.4, "f0c866", 61, base="4a1a10")
    for s in (-1, 1): F.tube(np.column_stack([T(S_([(s * 152, 232), (s * 158, 330), (s * 150, 470), (s * 154, 600)])), np.full(len(S_([(s * 152, 232), (s * 158, 330), (s * 150, 470), (s * 154, 600)])), 40.0)]), [15, 12, 12, 14], "aurum2", n=11); lev(F, 44)
    seat = m_([(0, 566), (186, 566), (206, 600), (200, 640), (0, 646)]); F.plate(T(S_(seat[::1], True, 5)), 90, 22, "purpura"); F.plate(T(m_(S_([(0, 640), (120, 640), (204, 634), (216, 662), (190, 700), (110, 704), (54, 726), (0, 738)], d=4))), 100, 9, "aurum2")
    for s in (-1, 1):                                          # 扶手和腿
        P = S_([(s * 156, 420), (s * 190, 428), (s * 232, 452), (s * 238, 490), (s * 214, 500)]); F.tube(np.column_stack([T(P), np.full(len(P), 160.0)]), [15, 17, 20, 17, 9], "aurum2", n=13); lev(F, 150); P = S_([(s * 226, 486), (s * 206, 540), (s * 222, 600), (s * 208, 656)]); F.tube(np.column_stack([T(P), np.full(len(P), 130.0)]), [13, 11, 14, 17], "aurum2", n=13); lev(F, 146)
        P = S_([(s * 200, 676), (s * 226, 730), (s * 206, 800), (s * 212, 858)]); F.tube(np.column_stack([T(P), np.full(len(P), 130.0)]), [25, 25, 14, 13], "aurum2", n=13); lev(F, 148); c = T([(s * 218, 866)])[0]
        M([c + [-22, 4], c + [22, 4]], 17, "5a3010", 176, t=.1); [M([c + [o * 14, -8], c + [o * 17 + s * 3, 14]], 7, "d8a040", 176.2, c2="f0c866", t=.3) for o in (-1, -.3, .4, 1.1)]; [M([c + [o * 14 - 1.5, -8], c + [o * 17 + s * 3 - 1.5, 8]], 1.9, "fff4cc", 176.4, a=.9, t=.5) for o in (-1, -.3, .4, 1.1)]
    fi([(146, 214), (112, 196), (88, 158), (50, 134), (0, 130)], 4.2, 70); fi([(104, 560), (108, 420), (110, 300), (96, 248), (72, 208), (42, 182), (0, 178)], 3.0, 70); fi([(156, 236), (176, 210), (164, 188), (146, 198), (152, 214)], 4.4, 72)
    for a in lin(-1.15, 1.15, 9): o = T([(0, 128)])[0]; d = np.array([math.sin(a), -math.cos(a)]); [M([o + d * 8 + np.array([k * 2, 0]), o + d * 34 + np.array([k * 2, 0]), o + d * 56], w, c, 74 + dz, t=.45) for k, w, c, dz in ((.5, 8.4, "5a3010", 0), (0, 6.6, "d8a040", .1), (-.7, 2.2, "fff0b8", .2))]          # 顶上一只贝壳
    lapillus(M, T([(0, 126)])[0], 13, "c83a5a", 75, base="4a0a1c"); fi([(196, 652), (120, 660), (60, 684), (30, 706), (0, 712)], 3.4, 130); fi([(60, 684), (84, 700), (104, 690), (96, 674), (82, 682)], 3.0, 131); lapillus(M, T([(0, 690)])[0], 8, "8cb0e0", 132, base="1c2c5c"); [lapillus(M, T([(x, 644 + 2 * abs(x) / 200)])[0], 3.6, "f8e8c8", 131, base="5a3010") for x in lin(-190, 190, 25)]
    for s in (-1, 1): fi([(s * 234, 470), (s * 222, 462), (s * 214, 472), (s * 220, 484), (s * 230, 480)], 3.2, 172, (1,))


def corona(M, c, k, rot, z, g):
    """王冠，歪着戴。"""
    c = np.asarray(c, float); R = rot2(rot); t = lambda P: c + np.asarray(P, float) * k @ R; ri = lambda x, dy=0, b=1: np.array([(x_, dy + b * 13 * math.sqrt(max(0, 1 - (x_ / 74) ** 2))) for x_ in x])
    M(t(ri(lin(-72, 72, 16), -14, -1)), 9 * k, "7a4414", z, t=.05, l=1.0); M(t(ri(lin(-70, 70, 16), -13, -1)), 6 * k, "b87c28", z + .1, t=.05, l=1.0); implere(M, t([(-60, -66), (60, -66), (68, -8), (-68, -8)]), 6 * k, lambda p: mixr(PV, np.clip(.45 + g.normal(0, .15), 0, 1)), z + .2, ang=rot, a=1)
    for a in lin(-1.25, 1.25, 7):                              # 七个尖
        x = 74 * math.sin(a); y = 13 * math.cos(a); top = np.array([x * 1.16, y - 64 - 10 * math.cos(a)]); [M(t([(x - 9 * math.cos(a), y - 14), tuple(top)]), 3.6 * k, "d8a040", z + 1, t=.4), M(t([(x + 9 * math.cos(a), y - 14), tuple(top)]), 3.6 * k, "a8691c", z + 1, t=.4), M(t([(x, y - 14), (x, y - 38), tuple(top)]), 6 * k, "f0c866", z + 1.1, t=.6)]; lapillus(M, t([tuple(top)])[0], 6.4 * k, "f8ece8", z + 1.4, base="6a4a3a")
    for y0, w, c0 in ((4, 14.5, "5a3010"), (3, 12.5, "d8a040")): M(t(ri(lin(-74, 74, 20), y0 - 8)), w * k, c0, z + 1.5, t=.02, l=1.0)
    M(t(ri(lin(-66, 40, 14), -14)), 2.4 * k, "fff4cc", z + 1.7, a=.95, t=.3, l=1.0); M(t(ri(lin(-74, 74, 20), 7)), 3 * k, "8a5018", z + 1.6, t=.05, l=1.0); [lapillus(M, t(ri([74 * math.sin(a)], -4))[0], (7.4 if i % 2 == 0 else 4.6) * k * (.4 + .6 * math.cos(a)), ("c83a5a", "f8ece8", "4a78c4", "f8ece8")[i % 4], z + 2, base="4a2410") for i, a in enumerate(lin(-1.1, 1.1, 9))]


def ius(M, c, k, z, g):
    """那碗汤，烫的。"""
    c = np.asarray(c, float); rx, ry = 122 * k, 34 * k; P_ = lambda a, r=1, dy=0: c + np.array([rx * r * math.sin(a), dy + ry * r * math.cos(a)]); GR_ = ("1c3a5c", "3c6c94", "7cacc8", "c4dee8", "f4fafa", "ffffff")
    for i, f in enumerate(lin(0, 1, 15)): r = math.sqrt(max(.0, 1 - f ** 2.4)) * .97 + .0; r = max(r, .40); y = 92 * k * f; [M([P_(a, r, y) for a in lin(a0, a0 + .62, 5)], 5.6 * k, mixr(NIX, np.clip(.94 - .46 * max(0, math.sin(a0 + .3 + .35)) - .22 * f + g.normal(0, .02), 0, 1)), z, t=.02, l=1.0) for a0 in lin(-1.52, .90, 5)]
    for y, w, cl in ((26, 2.2, "3c6c94"), (32, 1.2, "3c6c94"), (74, 2, "3c6c94")): r = max(.40, math.sqrt(max(0, 1 - (y / 92) ** 2.4)) * .975); M([P_(a, r, y * k) for a in lin(-1.5, 1.5, 20)], w * k, cl, z + .3, a=.85, t=.05, l=1.0)
    for a in lin(-1.1, 1.1, 7): r = .80; p = P_(a, .83, 52 * k); s_ = k * (.4 + .6 * math.cos(a)); [M(S_([tuple(p + s_ * np.array([q * 3, 9])), tuple(p + s_ * np.array([q * 15, 2])), tuple(p + s_ * np.array([q * 12, -10])), tuple(p + s_ * np.array([q * 3, -6]))], d=1.5)[::3], 2.2 * k, "3c6c94", z + .4, t=.5) for q in (-1, 1)]; M([p + [0, -10 * s_], p + [0, 10 * s_]], 2.4 * k, "3c6c94", z + .4, t=.6)
    M([P_(a, .42, 100 * k) for a in lin(-1.5, 1.5, 12)], 9 * k, "a8a8c0", z - .1, t=.02, l=1.0); M([P_(a, .42, 97 * k) for a in lin(-1.5, 1.5, 12)], 6 * k, "eceef4", z, t=.02, l=1.0)
    M([P_(a) for a in lin(0, 6.283, 40)], 7 * k, "6c86a8", z + 1.0, t=0, l=1.0); M([P_(a, 1, -1) for a in lin(0, 6.283, 40)], 5.4 * k, "f8fafc", z + 1.1, t=0, l=1.0)
    for v in lin(-.88, .88, 13): w = math.sqrt(1 - v * v) * .92; M([c + [-rx * w, ry * v], c + [rx * w, ry * v]], 3.2 * k, mixr(("6a2c10", "a8501c", "d88430", "f0b458"), np.clip(.45 + .4 * v + g.normal(0, .07), 0, 1)), z + .7, t=.05, l=1.0)
    for x, y, r, cl in ((-46, 4, 11, "f8d898"), (22, 12, 9, "f8d898"), (58, -4, 8, "f8d898"), (-8, -10, 7, "f8d898")): M([c + np.array([x * k + r * k * math.cos(a), y * k + r * k * .36 * math.sin(a)]) for a in lin(0, 6.283, 14)], 1.4 * k, cl, z + .9, a=.9, t=0)
    for x, y in ((-20, 8), (40, 2), (-64, -4), (6, 2)): M([c + np.array([x, y]) * k, c + np.array([x + 11, y - 2]) * k], 3 * k, ("4c8252", "7eac72")[x > 0], z + .95, t=.6)          # 葱花


def tabula(F, M, c, k, rot, g):
    """泥板：前头几行，隔一道线，底下两行。"""
    c = np.asarray(c, float); R = rot2(rot); t = lambda P: c + np.asarray(P, float) * k @ R; Y = S_([(-84, -112), (0, -120), (86, -110), (96, 0), (88, 112), (0, 122), (-86, 112), (-96, 0)], True, 4); F.plate(t(Y) + [6, 7], 30, 10, "argilla", tone=-.2); F.plate(t(Y), 40, 16, "argilla")
    def cun(p, a, L, z=70): d = np.array([math.cos(a), math.sin(a)]); n = np.array([-d[1], d[0]]); p = np.asarray(p, float); h = L * .34; M(t([p - n * h * .62, p + n * h * .62]), h * .50 * k, "5a3422", z, t=.2); M(t([p, p + d * L]), h * .36 * k, "5a3422", z, t=.85); M(t([p + n * h * .5 + d * 1.5, p + d * L + n * 1.2]), 1.0 * k, "fbe8d0", z + .1, a=.8, t=.6)          # 一个楔子
    def an(x, y): M(t([(x - 2, y), (x + 19, y)]), 2.0 * k, "5a3422", 70, t=.8); M(t([(x + 8, y - 11), (x + 8, y + 10)]), 2.0 * k, "5a3422", 70, t=.8); M(t([(x - 3, y - 2.4), (x - 3, y + 2.4)]), 1.7 * k, "5a3422", 70, t=.2); M(t([(x + 5.4, y - 12), (x + 10.6, y - 12)]), 1.7 * k, "5a3422", 70, t=.2); [M(t([(x + 8 + s * 7, y - 8), (x + 8 - s * 6, y + 8)]), 1.4 * k, "5a3422", 70, t=.8) for s in (-1, 1)]
    for r_, y in enumerate((-92, -66, -40, -14, 12)):
        x = -76
        while x < 62:
            kd = int(g.integers(5))
            if kd == 0: [cun((x + 6 * j, y - 8), math.pi / 2, 15) for j in range(3)]; x += 24
            elif kd == 1: cun((x, y - 5), 0, 17); cun((x, y + 5), 0, 17); cun((x + 13, y - 9), math.pi / 2, 18); x += 27
            elif kd == 2: cun((x + 7, y), 2.5, 8); cun((x + 13, y - 8), math.pi / 2, 16); x += 23
            elif kd == 3: an(x, y); x += 27
            else: cun((x, y), 0, 19); cun((x + 5, y - 9), math.pi / 2, 17); cun((x + 12, y - 9), math.pi / 2, 17); x += 26
    M(t([(-82, 30), (84, 31)]), 2.2 * k, "5a3422", 70, t=.1, l=1.0); M(t([(-82, 33), (84, 34)]), 1.2 * k, "fbe8d0", 70.1, a=.8, t=.1, l=1.0)
    [cun((-60 + 7 * j, 46), math.pi / 2, 20) for j in range(4)]; cun((-62, 56), 0, 32); cun((-24, 52), 0, 18); cun((-24, 60), 0, 18); cun((-10, 44), math.pi / 2, 22); cun((22, 46), math.pi / 2, 20); cun((14, 56), 0, 26); an(-40, 92); cun((-4, 84), 0, 20); cun((-4, 92), 0, 20); cun((-4, 100), 0, 20); cun((26, 80), math.pi / 2, 24); cun((46, 92), 2.5, 9); cun((40, 80), math.pi / 2, 24)


def build(M):
    F = Forma((300, 20, 2360, 930)); g = np.random.default_rng(323); thronus(F, M, g); tabula(F, M, (2170, 752), 1.0, .10, g); F.paint()
    ius(M, (560, 744), 1.05, 60, g)
    W = S_([(560, 716), (520, 640), (590, 560), (560, 470), (640, 360), (800, 330), (900, 420), (1010, 520), (1160, 500), (1260, 400), (1390, 360), (1500, 430)], d=2); m = len(W); N = ndi.gaussian_filter1d(nrm(W)[1], 12, axis=0)          # 汤上的热气，走着走着变成云
    for i in range(620):
        f = g.random(); j = int(f * (m - 60)); w = np.interp(f, [0, .1, .4, .7, 1], [30, 20, 22, 34, 58]); o = g.normal(0, .42); J = np.arange(j, min(m - 1, j + int(g.integers(20, 58))), 6); u = o * w * (1 + .25 * np.sin(J * .03 + o * 5)); li = np.clip(.72 - .5 * o + g.normal(0, .12), 0, 1); M(W[J] + N[J] * np.asarray(u)[:, None], g.uniform(1.6, 4.6) * np.interp(f, [0, .5, 1], [.7, 1, 1.5]), mixr(("a49ab8", "d0c8d8", "f0e8ea", "ffffff"), li), 50 + g.random(), a=round(float(g.uniform(.45, .85)), 2), t=.7)
    cumulus(M, [(X0 + x, y, r) for x, y, r in ((-196, 452, 44), (2, 342, 58), (-54, 382, 58), (60, 384, 56), (2, 412, 68), (-112, 442, 60), (112, 446, 58), (-230, 486, 38), (-176, 500, 52), (-46, 470, 70), (48, 474, 70), (166, 504, 50), (-96, 536, 68), (94, 538, 66), (0, 544, 76), (-152, 580, 50), (150, 582, 48), (-56, 598, 62), (54, 600, 62), (0, 620, 52), (-106, 622, 42), (104, 624, 42))], g, 196)
    corona(M, (X0 + 12, 292), 1.0, .16, 220, g); return F


if __name__ == "__main__": M = Manus(5); F = build(M); pinge(F, sys.argv[1], float(sys.argv[2]), extra=M.S, hue=.012, tego=[([(X0 + x, y), (X0 + x + 1, y)], r) for x, y, r in ((2, 352, 70), (0, 420, 118), (-196, 470, 70), (0, 500, 178), (0, 590, 158), (-140, 570, 74), (140, 570, 72), (-120, 470, 70), (12, 270, 92))], sub=umbra(float(sys.argv[2]), [(440, 690, 850, 7, 90), (1430, 1950, 884, 8, 100), (2070, 2290, 878, 7, 90)]))
