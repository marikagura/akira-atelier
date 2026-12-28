"""示例：晚点 (Running Late) —— 只给了一句「画个版头，题目叫《晚点》」。
一只蜗牛趴在怀表的分针上，把它往回坠，表就慢了；链子那头拴着一张二十点整的车票，票号是慢掉的分钟数。

    python3 -I examples/running_late.py <前缀> <K>      # K=1 试看，K=1.6 成稿
"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "oleum"))
from minutiae import *

materia("email", "a8948c c8b6aa e2d4c6 f2e8da faf3e8 fffaf2 ffffff", ink="6a5448", gloss=.10, lift=.04, soft=.5)
materia("rosee", "a85870 c87c90 e2a0ae f2bcc4 fad6d8 feeaea fff8f6", ink="6a3040", gloss=.18, lift=.04, soft=.6)
materia("concha", "7a4410 aa6a18 d89a2c f0c04c f9da7c fdeeb4 fffbe6", ink="4a2808", gloss=.34, lift=.04, soft=.7)
materia("fascia", "1e0c08 38180e 582a14 7a401e 9c5c30 c08858 e8c8a0", ink="1e0c08", gloss=.34, soft=.7)
materia("limax", "704440 9c6660 c08c7c d8ac94 eac8ac f6e0c8 fff4e6", ink="5a302c", gloss=.30, lift=.02, soft=.7)
materia("virens", "4c6a58 6e8e74 92ae90 b2c8a8 cedcc0 e4ecd6 f8faee", ink="34483a", gloss=.04, lift=.06, soft=.5)
RAD.update(email=8, rosee=6, concha=7, fascia=6, limax=6, virens=9, gold=5)
SEG.update(email=60, rosee=40, concha=50, fascia=50, limax=44, virens=110)
for n_ in ("email", "rosee", "concha", "fascia", "limax", "virens"): TIP[n_] = dict(g=.06, d=.01)


def run(base, K):
    F = Forma((0, 0, W, H), 1); M = Manus(5); g = M.g
    C = np.array([800.0, 535.0]); R = 200.0
    pol = lambda a, r, c=C: c + np.array([math.sin(a), -math.cos(a)]) * np.asarray(r, float)[..., None]      # 钟面角：0 是十二点

    def ring(c, r0, r1, z, mat, bulge, lv, n=14):
        th = lin(0, 2 * math.pi, 181); s = lin(0, 1, n); S, T = np.meshgrid(s, th, indexing="ij"); rr = r0 + (r1 - r0) * S
        P = np.zeros((*S.shape, 3)); P[..., 0] = c[0] + rr * np.sin(T); P[..., 1] = c[1] - rr * np.cos(T); P[..., 2] = z + bulge * np.sin(S * math.pi)
        F.patch(P.transpose(1, 0, 2), mat, ga=.02); lev(F, lv)

    # 表壳、表盘
    ring(C, R * .90, R, 2, "gold", 20, 8)
    ring(C, R * .86, R * .905, 3, "gold", 7, 10)
    ring(C, R * .71, R * .87, 1, "rosee", 3, 4)
    ring(C, 2, R * .715, 1, "email", 2, 2, n=26)
    for i in range(60):
        a = i * math.pi / 30; M([pol(a, R * (.680 if i % 5 else .665)), pol(a, R * .705)], 1.4 if i % 5 else 2.6, "6a4a40", 22, t=0)
    for i in range(72):                                                     # 金圈上的一圈小珠
        a = i * math.pi / 36; p = pol(a, R * .884); M([p - [1.6, 0], p + [1.6, 0]], 3.4, "8a5218", 23); M([p - [1.8, 1.2], p + [0, -1.4]], 2.0, "fff0bc", 23.4)
    for rr_, w_, c_ in ((R + 1, 2.2, "8a5214"), (R * .902, 1.6, "9a6418"), (R * .862, 1.6, "b07a26"), (R * .712, 1.6, "b88030")):
        M([pol(a, rr_) for a in lin(0, 2 * math.pi, 90)], w_, c_, 24, t=0)
    M([pol(a, R * .955) for a in lin(-1.5, -.2, 30)], 5.0, "fff4c8", 24.5, t=.9, l=1.4); M([pol(a, R * .955) for a in lin(1.8, 2.7, 24)], 3.6, "fff4c8", 24.5, t=.9, l=1.4)
    # 罗马数字，写在粉圈上
    ROM = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    for i, s in enumerate(ROM):
        a = i * math.pi / 6; o = pol(a, R * .788); h = 34; wid = dict(I=9, V=19, X=19); tot = sum(wid[c] for c in s); x = -tot / 2
        up = np.array([math.sin(a), -math.cos(a)]); rt = np.array([math.cos(a), math.sin(a)])
        Q = lambda u, v: o + rt * u + up * v
        for c in s:
            w = wid[c]
            if c == "I": M([Q(x + w / 2, h / 2), Q(x + w / 2, -h / 2)], 2.6, "4a2430", 24, t=0)
            if c == "V": M([Q(x + 3, h / 2), Q(x + w / 2, -h / 2)], 3.0, "4a2430", 24, t=0); M([Q(x + w - 3, h / 2), Q(x + w / 2, -h / 2)], 1.6, "4a2430", 24, t=0)
            if c == "X": M([Q(x + 3, h / 2), Q(x + w - 3, -h / 2)], 3.0, "4a2430", 24, t=0); M([Q(x + w - 3, h / 2), Q(x + 3, -h / 2)], 1.6, "4a2430", 24, t=0)
            x += w
        for v in (h / 2, -h / 2): M([Q(-tot / 2, v), Q(tot / 2, v)], 1.2, "4a2430", 24.2, t=0)
    # 小秒针盘
    sc = C + [0, R * .36]
    ring(sc, R * .150, R * .175, 3, "gold", 4, 14)
    for i in range(12): a = i * math.pi / 6; M([pol(a, R * .11, sc), pol(a, R * .137, sc)], 1.3, "6a4a40", 26, t=0)
    M([sc - [8, -10], sc + [18, -23]], 1.8, "8c2c44", 28, t=0); M([sc - [1, 0], sc + [1, 0]], 4.5, "a06a20", 28.5)
    # 时针：七点五十二
    ah = (7 + 49 / 60) * math.pi / 6; am = 49 * math.pi / 30
    def hand(a, L, w, z, q=.75):
        d = pol(a, 1.0) - C; n = np.array([-d[1], d[0]])
        filum(M, [C - d * 34, C + d * L * q * .5, C + d * L * (q - .03)], w, z, "14163c", "2c3a7c", "9cb0e8")
        h = C + d * L * q                                                   # 针上那个镂空的圈 (宝玑针)
        M([h + np.array([math.cos(v), math.sin(v)]) * w * 2.3 for v in lin(0, 6.4, 18)], w * .75, "2c3a7c", z + .4, t=0)
        M([C + d * (L * q + w * 2.6), C + d * L], w * .8, "2c3a7c", z + .5, t=.8)
    hand(ah, R * .50, 6.0, 32)
    hand(am, R * 1.24, 6.4, 38, .36)
    M([C - [3, 0], C + [3, 0]], 12, "8a5218", 44); M([C - [4, 3], C + [1, -4]], 5, "fff0bc", 44.5)
    # 表冠和提环
    top = C + [0, -R]
    F.tube([top + [0, 6], top + [0, -26]], [17, 14], "gold", z=6); lev(F, 9)
    F.tube([top + [0, -26], top + [0, -34], top + [0, -52]], [20, 31, 24], "gold", z=8); lev(F, 11)
    for x in range(-21, 24, 7): M([top + [x, -34], top + [x * .86, -50]], 1.7, "6a3a10", 34, t=0)
    bow = top + [0, -68]
    ring(bow, 24, 37, 4, "gold", 9, 7)

    # 表链：从提环出去，一道长弯，末了穿过车票上的孔
    T0 = np.array([1925.0, 486.0]); ang = math.radians(-8); rt = np.array([math.cos(ang), math.sin(ang)]); dn = np.array([-math.sin(ang), math.cos(ang)])
    tk = lambda u, v: T0 + rt * u + dn * v
    hole = tk(-218, -4)
    ch = S_([bow + [30, -12], (895, 150), (1030, 105), (1185, 178), (1290, 380), (1390, 590), (1500, 690), (1600, 648), tuple(hole + [-54, 20]), tuple(hole + [-12, 3])])
    L_ = alen(ch)[-1]; n = int(L_ / 22); Q = rs(ch, n * 6)
    for i in range(n):
        J = Q[i * 6:i * 6 + 6]; c = J.mean(0); d = J[-1] - J[0]; d /= np.linalg.norm(d) + 1e-9; nn = np.array([-d[1], d[0]])
        if i % 2 == 0:                                                        # 正着的一环
            E = [c + d * math.cos(v) * 16 + nn * math.sin(v) * 10 for v in lin(0, 6.35, 20)]
            M(np.array(E) + [1.4, 2.2], 4.6, "70400e", 16, t=0); M(E, 3.5, "d69a38", 16.5, t=0); M(E[10:17], 1.6, "fff2c0", 17, t=.2)
        else:                                                                  # 侧着的一环
            E = [c - d * 14, c, c + d * 14]; M(np.array(E) + [1.2, 2.0], 5.6, "70400e", 18, t=0); M(E, 4.2, "e6b04c", 18.5, t=0); M([c - d * 9 - [0, 1.8], c + d * 6 - [0, 1.8]], 1.7, "fff2c0", 19)

    # 车票：57 × 30.5 毫米的硬纸板票
    hw, hh = 250, 134
    u = lin(-hw, hw, 40); v = lin(-hh, hh, 24); U, V = np.meshgrid(u, v, indexing="ij"); P = np.zeros((*U.shape, 3)); P[..., :2] = T0 + rt * U[..., None] + dn * V[..., None]; P[..., 2] = 4
    F.patch(P, "virens", tone=.10 - .05 * (V / hh), ga=.015); lev(F, 3)
    B = lambda pts, r, c, z=30, **k: M([tk(*p) for p in pts], r, c, z, **k)
    for y in (-28, -21, -14, -7, 0, 7, 14, 21):
        xs = -hw + 62
        B([(xs, y), (-60, y), (60, y), (hw - 6, y)], 6.0, "eba2b0", 24, t=0)
    ink = "38222c"
    for a, b in ((-hh + 12, hh - 12),):
        for y in (a, b): B([(-hw + 14, y), (0, y), (hw - 14, y)], 1.8, ink, 30, t=0)
        for x in (-hw + 14, hw - 14): B([(x, a), (x, 0), (x, b)], 1.8, ink, 30, t=0)
    DG = {"0": [[(.5, 0), (.12, .14), (0, .5), (.12, .86), (.5, 1), (.88, .86), (1, .5), (.88, .14), (.5, 0)]], "2": [[(.04, .22), (.3, 0), (.75, 0), (.98, .24), (.85, .48), (.02, 1), (1, 1)]],
          "1": [[(.18, .2), (.58, 0), (.58, 1)]], "4": [[(.74, 1), (.74, 0), (0, .7), (1, .7)]], "7": [[(0, 0), (1, 0), (.36, 1)]], "5": [[(.92, 0), (.12, 0), (.06, .46), (.6, .4), (.96, .66), (.8, .95), (.06, .96)]], "8": [[(.5, 0), (.12, .2), (.5, .48), (.92, .74), (.5, 1), (.08, .74), (.5, .48), (.88, .2), (.5, 0)]]}
    def num(s, x, y, h, w, c=ink):
        for ch_ in s:
            if ch_ == ".": B([(x + 2, y + h - 3), (x + 6, y + h - 3)], w * 1.5, c, 32); x += h * .28; continue
            for st in DG[ch_]:
                for a, b in zip(st[:-1], st[1:]): B([(x + a[0] * h * .56, y + a[1] * h), (x + b[0] * h * .56, y + b[1] * h)], w, c, 32, t=0)
            x += h * .80
    num("20.00", -118, -38, 70, 6.0)
    num("24.12", -168, -104, 34, 3.0, "8c2c44")
    num("0011", 62, 72, 34, 3.0)
    # 一辆小蒸汽车头 (票角上的印记)
    ox, oy = 128, -76; bk = "3a2430"
    B([(ox - 34, oy), (ox, oy), (ox + 26, oy)], 12, bk, 31, t=0); B([(ox + 28, oy - 24), (ox + 28, oy + 8)], 13, bk, 31.2, t=0); B([(ox - 28, oy - 10), (ox - 28, oy - 26)], 5, bk, 31.3, t=0)
    for x, r in ((-24, 9), (0, 9), (25, 12)): B([(ox + x + math.cos(a) * r, oy + 20 + math.sin(a) * r) for a in lin(0, 6.4, 14)], 2.8, bk, 32, t=0)
    for x, y, r in ((-30, -38, 6), (-12, -46, 8), (12, -49, 10)): B([(ox + x + math.cos(a) * r, oy + y + math.sin(a) * r * .8) for a in lin(0, 5.6, 12)], 2.0, "7a6a74", 32, t=0)
    # 剪票口
    pass
    # 孔和链头的横档
    B([(-220, -4), (-216, -4)], 17, "fbf1ea", 33)
    M([hole + [15 * math.cos(a), 15 * math.sin(a)] for a in lin(0, 6.4, 20)], 2.6, "5a6a54", 33.5, t=0)
    bar = np.array([hole + [-5, -48], hole + [1, 0], hole + [7, 48]])
    filum(M, bar, 7.5, 36, "5a300a", "d69a38", "fff2c0")
    for p in (bar[0], bar[-1]): M([p - [2, 0], p + [2, 0]], 10.5, "c8892c", 37); M([p - [4, 3], p - [1, 4]], 4, "fff2c0", 37.5)

    # 蜗牛：脚踩在分针上，头探出表壳
    d = pol(am, 1.0) - C; up = np.array([-d[1], d[0]])
    if up[1] > 0: up = -up
    at_ = lambda r, h: C + d * r + up * h
    body = [(at_(46, 10), 3), (at_(84, 18), 11), (at_(126, 28), 21), (at_(178, 35), 28), (at_(228, 38), 29), (at_(268, 53), 28), (at_(294, 84), 25), (at_(308, 104), 22)]
    V_ = Vermis([(p[0], p[1], r) for p, r in body], sm=60); V_.tube(F, "limax", z=34, n=33); lev(F, 62)
    for i in range(150):                                                      # 皮上的小颗粒
        l = g.uniform(.06, .97) * V_.LEN; th = g.uniform(-1.2, 1.2); p = V_.ad(l, th); r = float(V_.R(l))
        if r > 7: M([p - [1.2, 0], p + [1.2, 0]], g.uniform(1.6, 3.0), "fbe8d6" if g.random() < .6 else "b4807a", 86, a=.8)
    head = at_(308, 104)
    def horn(P, w, z, eye=0):
        P = S_(P); n = len(P)
        for f0, f1, k in ((0, .45, 1.0), (.35, .75, .72), (.65, 1.0, .50)):
            J = P[int(f0 * (n - 1)):int(f1 * (n - 1)) + 1]; J = rs(J, 10)
            M(J + [1.6, 2.2], w * k + 1.2, "8a544e", z, t=0); M(J, w * k, "dcb098", z + .3, t=0); M(J - [w * k * .3, w * k * .3], w * k * .35, "fbe6d4", z + .5, t=.2)
        if eye: p = P[-1]; M([p - [1.5, 0], p + [1.5, 0]], eye, "c89484", z + 1); M([p + [-2, -2], p + [2, -2]], eye * .55, "3a1c22", z + 1.5)
    horn([head + [8, -8], head + [20, -52], head + [36, -92]], 6.6, 84, 7.4)
    horn([head + [-6, -8], head + [-24, -58], head + [-30, -106]], 8.0, 90, 8.6)
    horn([head + [-16, 4], head + [-34, -4], head + [-48, -14]], 5.4, 90)
    horn([head + [-10, 14], head + [-24, 24], head + [-34, 36]], 4.6, 90)
    # 脚底一道边，压在分针上
    foot = np.array([V_.ad(l, 0) for l in lin(.04, .93, 40) * V_.LEN]); rad = np.array([V_.R(l) for l in lin(.04, .93, 40) * V_.LEN]); foot = foot - up * (rad * .92)[:, None]
    M(foot, 5.0, "a8685e", 88, t=.5); M(foot + up * 5, 2.6, "f6d8c2", 89, t=.6)

    # 壳：一圈套一圈的螺旋，黄底褐带
    O = at_(138, 137); A = 90.0
    t = lin(0, 3.3, 420); s = lin(-1, 1, 41); T, S = np.meshgrid(t, s, indexing="ij")
    rho = A * np.exp(-T * math.log(1.95)); wid = rho * .46
    th = math.radians(112) - T * 2 * math.pi
    rr = rho + S * wid
    P = np.zeros((*T.shape, 3)); sh_ = 1 - np.exp(-1.3 * T); P[..., 0] = O[0] + 20 * sh_ + rr * np.cos(th); P[..., 1] = O[1] - 22 * sh_ + rr * np.sin(th); P[..., 2] = 50 + 14 * T + np.sqrt(np.clip(1 - S ** 2, 0, 1)) * wid * .95
    band = sum(np.clip(1.6 - np.abs(S - c) / w, 0, 1) for c, w in ((.52, .085), (.10, .055), (-.34, .045)))
    growth = .07 * np.clip(np.sin(T * 2 * math.pi * 17 + S * 2), 0, 1) ** 6
    F.patch(P, "concha", "fascia", q=np.clip(band, 0, 1), tone=-growth - .13 * np.clip((np.abs(S) - .78) / .22, 0, 1), grain=(9, 8), ga=.05); lev(F, 76)
    for k in (.0, 1.0, 2.0):                                                  # 缝合线和亮处
        tt = lin(k + .02, k + .98, 60); ro = A * np.exp(-tt * math.log(1.95)); a_ = math.radians(112) - tt * 2 * math.pi
        sh_ = 1 - np.exp(-1.3 * tt); line = lambda f: np.stack([O[0] + 20 * sh_ + ro * f * np.cos(a_), O[1] - 22 * sh_ + ro * f * np.sin(a_)], 1)
        M(line(.56), max(1.2, 3.2 - k), "5a300a", 100, t=.5, a=.9)
        i0, i1 = 30, 54
        M(line(1.26)[i0:i1], max(1.5, 5.0 - k * 1.6), "fff6cc", 101, t=.8, l=1.4)
    for k in (0.0, 1.0):
        tt = lin(k + .04, k + 1.0, 90); ro = A * np.exp(-tt * math.log(1.95)); a_ = math.radians(112) - tt * 2 * math.pi
        for c_, w_ in ((.52, 6.0), (.10, 4.2), (-.34, 3.2)):
            rr_ = ro * (1 + .46 * c_); sh_ = 1 - np.exp(-1.3 * tt); Lb = np.stack([O[0] + 20 * sh_ + rr_ * np.cos(a_), O[1] - 22 * sh_ + rr_ * np.sin(a_)], 1)
            for i0 in range(0, 90, 15): seg = Lb[i0:i0 + 18]; M(seg, max(1.2, w_ * math.exp(-tt[i0] * .6)), "6a3414" if i0 % 30 else "7e441c", 99, t=.15, a=.93)
    mouth = S_([at_(212, 72), at_(198, 52), at_(190, 30), at_(196, 16)])          # 壳口的一道唇
    M(mouth + [2.5, 1.0], 5.0, "8a4a18", 104, t=.6); M(mouth, 3.6, "f2cc6c", 105, t=.6); M(mouth - [2, 1], 1.4, "fff4d0", 106, t=.6)
    # 它爬过的地方：分针靠轴那一段上一层银亮的黏液
    wet = [at_(r_, 1 + 2.5 * math.sin(r_ / 9)) for r_ in lin(22, 92, 16)]
    M(wet[9:], 1.8, "f4f6ff", 46, a=.9, t=.8, l=1.3)
    for r_, h_ in ((66, -13), (86, -18), (104, -12)): p = at_(r_, h_); M([p - [1, 0], p + [1, 0]], 4.0, "a8a4c8", 46); M([p - [2, 1.8], p - [1, 2.2]], 1.8, "ffffff", 46.5)

    pinge(F, base, K, extra=M.S, line=.55, lume=2, sub=umbra(K, [(C[0] - 190, C[0] + 250, 784, 15, 70), (1735, 2180, 668, 12, 52)]))


if __name__ == "__main__": run(sys.argv[1], float(sys.argv[2]))
