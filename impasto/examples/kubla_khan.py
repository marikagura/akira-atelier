"""示例：忽必烈汗 (Kubla Khan) —— 柯勒律治梦里得了一首长诗，醒来写到一半有人敲门，后面的再也想不起来。
一根孔雀毛的笔，插在一只圆顶的水晶墨水瓶里，瓶身是梦里那座宫；地上那几圈墨，第三圈没合上。

    python3 -I examples/kubla_khan.py <前缀> <K>      # K=1 试看，K=1.6 成稿
"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "oleum"))
from pavo import *

materia("roseum", "5c1232 94294f c5557e e58ca8 f4b5c2 fbd8d8 fff4ef", ink="4a0e28", gloss=.26, lift=.03, soft=.7)
materia("glacies", "5a5f92 8f98c4 bcc4e2 dadeef eee9f4 f9f0f2 ffffff", ink="2a2c5a", gloss=.10, lift=.12, soft=.3)
RAD.update(roseum=7.4, glacies=9.0); SEG.update(roseum=34, glacies=70); TIP.update(roseum=dict(g=.05, d=0), glacies=dict(g=.05, d=0))
lin = np.linspace

# ── 墨水瓶：X 右，Y 上，Z 朝人；正中落在 O ──
O, PIT, DS, YAW = np.array([1838.0, 780.0]), math.radians(13), 4200.0, math.radians(9)
SP, CP = math.sin(PIT), math.cos(PIT)


def pj(X, Y, Z, dz=0.0):
    X, Y, Z = np.broadcast_arrays(*(np.asarray(v, float) for v in (X, Y, Z))); d = Y * SP + Z * CP; k = DS / (DS - d); return np.stack([O[0] + k * X, O[1] - k * (Y * CP - Z * SP), d + dz], -1)


xy = lambda *a: pj(*a)[..., :2]
Y0, Y1, AP = 42.0, 300.0, 200.0                           # 水晶身子从哪儿到哪儿，正中到一面有多远
apo = lambda Y: AP + 10 * (1 - (np.asarray(Y, float) - Y0) / (Y1 - Y0))
FAC = [math.radians(a) for a in (-81, -36, 9, 54)]        # 看得见的四面


def fac(i, u, Y, d=0.0):
    """第 i 面上的一点。u 从左边 (-1) 到右边 (1)，d 往里陷。"""
    a = FAC[i]; Y = np.asarray(Y, float); u = np.asarray(u, float); r = apo(Y) - d; h = apo(Y) * math.tan(math.pi / 8) * u; return pj(r * math.sin(a) + h * math.cos(a), Y, r * math.cos(a) - h * math.sin(a))


def rev(F, prof, mat, z, n=(40, 61), a=(-92, 92), hoop=False, lobes=0, dep=0.0, **k):
    """转出来的一圈。prof (高, 半径)。lobes 几瓣，瓣缝陷下去几成。"""
    Yp, R = np.array(prof, float).T; s = lin(0, 1, n[0]); d = np.r_[0, np.cumsum(np.hypot(np.diff(Yp), np.diff(R)))]; d /= d[-1]; y, r = np.interp(s, d, Yp), np.interp(s, d, R); r = ndi.gaussian_filter1d(r, 1.0, mode="nearest"); t = np.radians(lin(*a, n[1])); T, S = np.meshgrid(t, s); f = 1 - dep * (1 - np.abs(np.cos(lobes * (T - YAW) / 2)) ** .7) if lobes else 1.0; rr = r[:, None] * f; P = pj(rr * np.sin(T), y[:, None], rr * np.cos(T)); q = k.pop("tone", None); P = P.transpose(1, 0, 2) if hoop else P
    if callable(q): q = q(S, T); q = q.T if hoop else q
    F.patch(P, mat, tone=q, **k); lev(F, z)


# ── 拱门 ──
ARC = np.array([(1, 0), (.985, .26), (.88, .50), (.66, .68), (.40, .80), (.20, .885), (.07, .97), (0, 1.10)])
UB, YB, YS, YA = .71, 66.0, 178.0, 246.0
MARE = (0, 150, 142, 154)                                 # 每一面里墨有多高


def arcus(k=1.0, n=28):
    """拱门的边 (u, Y)：左脚往上，到尖，再下到右脚。中间那一点是尖。"""
    P = np.array(spl([tuple(p) for p in ARC], False, 4 / 100)); P = P[np.linspace(0, len(P) - 1, n).astype(int)]; r = np.stack([P[:, 0] * UB * k, YS + (YA - YS) * P[:, 1] * (1 + (k - 1) * .6)], 1); leg = np.stack([np.full(6, UB * k), lin(YB - 2, YS - 14, 6)], 1); r = np.vstack([leg, r]); return np.vstack([r * [-1, 1], r[::-1][1:]])


def crystallum(F, M):
    """水晶身子：上头一道菱形的刻花，角上的棱，三个拱门，里头是冰和墨。"""
    g = M.g; A = arcus(); hi = A[:len(A) // 2 + 1]; top = lambda u: np.interp(-abs(u), hi[:, 0], hi[:, 1])
    for i, lt in enumerate((.93, 1.0, .99, .93)):
        U, V = np.meshgrid(lin(-1, 1, 9), lin(Y1, Y0, 24)); F.patch(fac(i, U, V), "glacies", tone=np.full(U.shape, .06 if i else -.12) - .05 * U, grain=(6, 6), ga=.04); F.rec.pop(); c = lambda h: hex_(h) * lt; w = np.linalg.norm(fac(i, 1, 150)[:2] - fac(i, -1, 150)[:2]) / 2
        ns = max(3, int(round(2 * w / 12)))
        for k in range(ns):                                 # 面上的底色：粉的、白的、冰的，一条一条
            u = -1 + 2 * (k + .5) / ns; ys = np.r_[Y1, np.sort(g.uniform(Y0 + 30, Y1 - 30, 2))[::-1], Y0]
            for a, b in zip(ys[:-1], ys[1:]): M(fac(i, [u] * 3, [a + 3, (a + b) / 2, b - 3]), w / ns * 1.22, c(("fdf4f2", "ffffff", "f6eaf0", "e9ebf7", "fbe6e6", "dfe4f4", "f4f1fa")[int(g.integers(7))]) * (1 - .05 * (u + 1)) if i else c(("c3cbe8", "a9b4dc", "e6e9f6")[int(g.integers(3))]), 101, l=1.1)
        nd = 0 if i == 0 else max(1, int(round(2 * w / 27))); ya, yb = Y1 - 5, YA + 15; ym = (ya + yb) / 2       # 菱形刻花
        for k in range(nd):
            u0, u1 = -1 + 2 * k / nd, -1 + 2 * (k + 1) / nd; um = (u0 + u1) / 2; L_, R_, T_, B_, C_ = (fac(i, u, y)[:2] for u, y in ((u0, ym), (u1, ym), (um, ya), (um, yb), (um, ym))); ro = (0, 1, 0, 3, 2, 0, 3)[(k * 5 + i * 3) % 7]; pal = ("ffffff", ("f9dfe2", "e8ecf9", "fbe9dc")[k % 3], ("a9b4e0", "c0c9ea", "d3b9d6")[(k + i) % 3], ("414c92", "5b67ab", "39407e")[(k * 2 + i) % 3])
            for j, tri in enumerate(((L_, T_, C_), (T_, R_, C_), (R_, B_, C_), (B_, L_, C_))):
                p, q, r_ = tri; col_ = pal[(0, 1, 3, 2)[(j + ro) % 4]]
                for t in (.16, .40, .66): M([p + (r_ - p) * t, q + (r_ - q) * t], 2.5, c(col_), 146 + .1 * t, l=1.2)
                M([(p + q) / 2 * .2 + r_ * .8, r_], 1.6, c(col_), 146.1, l=1.2)
            for p, q in ((L_, T_), (T_, R_)): M([p, q], 1.2, "ffffff", 147, l=1.35)
            for p, q in ((L_, B_), (B_, R_)): M([p, q], 1.0, "7682bd", 146.8)
        for Y, r, col_, z in () if i == 0 else ((ya + 5, 3.0, "ffffff", 154), (ya + 1.5, 1.6, "5a66a8", 153), (yb - 4, 1.6, "5a66a8", 148), (yb - 8, 2.4, "ffffff", 148.2)): M(fac(i, lin(-1, 1, 5), np.full(5, Y)), r, col_, z, l=1.25)
        for k in range(max(2, int(w * 2 / 10)) if i else 0): u = -1 + 2 * (k + .5) / max(2, int(w * 2 / 10)); M(fac(i, [u, u], [YB - 7, Y0 + 3]), 5.4, c(("ffffff", "bcc6e8", "f9e3e6", "6f7cbc", "ffffff", "dfe5f6", "a3aedc")[(k * 3 + i) % 7]), 146, l=1.2)       # 底下一圈短棱
        if i: M(fac(i, lin(-1, 1, 5), np.full(5, YB - 5)), 2.2, "ffffff", 148, l=1.3); M(fac(i, lin(-1, 1, 5), np.full(5, YB - 8.5)), 1.4, "4c5698", 147.8); M(fac(i, lin(-1, 1, 5), np.full(5, Y0 + 1)), 3.0, "5a3a52", 148)
        if i == 0:
            for u, r, col_ in ((-.7, 3.0, "ffffff"), (-.1, 3.4, "8b97cc"), (.5, 3.0, "f3eef8")): M(fac(0, [u] * 3, [yb - 10, 150, YB - 3]), r, col_, 121, l=1.2)
            continue
        n = max(7, int(w * UB * 2 / 8.5)); su = lin(-UB * .97, UB * .97, n); sea = MARE[i]
        for u in su:                                       # 冰的洞
            t = top(u); y = lin(t, sea - 3, 7); r = w * UB / n * 1.25
            for a, b, col_, c2 in ((0, 3, "6272b2", "8392cc"), (2, 5, "a9b8e2", "cad5f0"), (4, 7, "e8eaf8", "fde8e2")): M(fac(i, np.full(b - a, u + g.normal(0, .010)), y[a:b]), r, c(col_) + g.normal(0, 5, 3), 130 + .1 * a, c2=c(c2), g=.2)
        nk = max(5, int(w * UB * 2 / 12))
        for k in range(nk):                                 # 冰柱子
            u = -UB * .88 + 1.76 * UB * (k + .5) / nk + g.normal(0, .025); t = top(u); l = g.uniform(.34, .80) * (t - sea) * (1.0 if k % 2 else .60); q = fac(i, [u] * 4, [t + 2, t - l * .3, t - l * .7, t - l]); M(q + [2.4, 1.5, 0], 4.2, c("5665a8"), 134, t=.9); M(q, 4.2, c("fbfcff"), 135, c2=c("d3dcf4"), t=.92, l=1.35)
        for k, Y in enumerate(np.arange(YB + 1, sea, 6.0)):  # 不见阳光的海
            for a, b in ((-.98, .12), (-.10, .98)): v = lin(a, b, 5) * UB; M(fac(i, v, np.full(5, Y) + g.normal(0, .6, 5)), 4.4, ("0d0f2c", "13163a", "1a1e4c", "232860")[min(3, int(k / 14 * 4) + int(g.integers(2)))], 137 + .05 * k, c2="0a0b22" if g.random() < .5 else "2a3070")
        M(fac(i, lin(-.96, .96, 7) * UB, np.full(7, sea)), 2.2, c("dbe3f9"), 139, l=1.3)
        PRF = np.array([(0, .46), (.05, .50), (.09, .40), (.16, .47), (.30, .56), (.44, .54), (.58, .42), (.70, .26), (.78, .15), (.84, .14), (.88, .26), (.94, .20), (1, .04)])      # 圆顶的倒影浮在浪当中
        for k in range(17):
            f = (k + .5) / 17; Y = sea - 5 - f * (sea - YB - 14); hw = np.interp(f, PRF[:, 0], PRF[:, 1]) * UB * (1.0 if i == 2 else .92); of = .035 * math.sin(k * 1.9 + i) + (.0, .10, .0, -.12)[i]; gd = f < .10 or .74 < f < .96
            for a, b, sh in ((-1, -.34, 1), (-.40, .36, 1.06), (.30, 1, .78)):
                if g.random() < .10 + .10 * f: continue
                col_ = hex_(("f4c86e", "e2a64a")[k % 2] if gd else ("f3a9ba", "e88ba6", "f9c6cc")[int(g.integers(3))]) * sh * (1 - .30 * f); M(fac(i, [of + hw * (a + g.normal(0, .04)), of + hw * (a + b) / 2, of + hw * (b + g.normal(0, .04))], [Y] * 3), 1.75, col_, 139.4 + .01 * k, l=1.2, a=.95)
        for s0, r, z in ((1.13, 2.4, 141), (1.065, 5.0, 142), (.985, 2.3, 143)):              # 拱门的边，切进去的一圈
            Bq = arcus(s0); m = len(Bq) // 2; P = fac(i, Bq[:, 0], Bq[:, 1])[:, :2]; J0, J1 = np.unique(np.r_[np.arange(0, m, 3), m]), np.unique(np.r_[np.arange(m, len(P), 3), len(P) - 1])
            if z != 142: M(P[J0], r, c("39407e" if z == 141 else "20255a"), z); M(P[J1], r, c("6a77b6" if z == 141 else "20255a"), z); continue
            M(P[J0], r, c("9ba7d8"), z, c2=c("7a88c6")); M(P[J1], r, c("ffffff"), z, l=1.35); M(P[J0[1:-2]] + [-1.4, 0], 1.6, c("f1f4ff"), z + .2, l=1.3)
        for u, r, col_ in ((-.985, 3.4, "ffffff"), (-.905, 2.2, "97a3d4"), (.895, 2.8, "fadfe2"), (.97, 3.0, "4a5494")): M(fac(i, [u] * 3, [yb - 10, 160, YB - 3]), r, c(col_), 145, l=1.25)
        M(fac(i, [.935] * 2, [124, YB - 1]), 2.2, "1d2154", 145.5)
    for i in (0, 1, 2):                                    # 角上的棱
        for du, r, col_, z in ((.985, 3.4, "3f4a8e", 150), (1.025, 3.6, "ffffff", 151)): M(fac(i, [du] * 3, [Y1 - 1, 170, Y0 + 2]), r, col_, z, l=1.25)
    R1 = AP / math.cos(math.pi / 8); pt = lambda r, a, y: pj(r * math.sin(a), y, r * math.cos(a))[:2]                       # 肩上：一片一片的平面
    for i in range(-3, 5):
        a = YAW + i * math.pi / 4; bk = math.cos(a) < 0; z = 90 if bk else 160; U, V = np.meshgrid(lin(-math.pi / 8, math.pi / 8, 9), lin(0, 1, 6)); r = 118 + (AP / np.cos(U) - 118) * V; F.patch(pj(r * np.sin(a + U), Y1 + 14 * (1 - V), r * np.cos(a + U)), "glacies", tone=np.full(U.shape, .05), grain=(3, 6), ga=.03); F.rec.pop()
        for h, cs in ((-1, ("ffffff", "dfe5f6", "f8e7ea", "eef1fb")), (1, ("b4bfe4", "f5cfd5", "cbd3ee", "9aa6d8"))): e0, e1 = a, a + h * math.pi / 8 * .985; facies(M, (pt(126, e0, Y1 + 13), pt(126, e1, Y1 + 13)), (pt(AP - 4, e0, Y1 + 1.2), pt(R1 - 6, e1, Y1 + 1.2)), cs[i % 4], z, r=4.6, l=1.15)
        M([pt(126, a, Y1 + 13), pt(AP - 1, a, Y1 + 1)], 1.5, "ffffff", z + 1, l=1.35); M([pt(126, a + math.pi / 8, Y1 + 13), pt(R1 - 1, a + math.pi / 8, Y1 + 1)], 1.7, "5663a6", z + 1); M([pt(126, a + math.pi / 8 - .012, Y1 + 13), pt(R1 - 1, a + math.pi / 8 - .012, Y1 + 1)], 1.3, "ffffff", z + 1.2, l=1.35); M([pt(R1, a - math.pi / 8, Y1), pt(R1, a + math.pi / 8, Y1)], 2.6, "ffffff", z + 2, l=1.35)
    for t in np.radians(np.arange(-46, 79, 14.0)): M(pj(147 * np.sin(t + np.array([-.14, 0, .14])), Y1 + 12, 147 * np.cos(t + np.array([-.14, 0, .14]))), 4.0, "9a6a92", 163, a=.36, l=.6)      # 圆顶落在肩上的影子


def cupola(F, M):
    """圆顶：一颗罂粟的荚子。十道瓣，金筋，颈子上一圈小窗，顶上张着的那顶冠。"""
    g = M.g; n = 10
    rev(F, [(8, 214), (12, 224), (20, 231), (30, 229), (38, 220), (43, 212)], "gold", 60, n=(10, 81), hoop=True, grain=(20, 3))
    q = np.radians(lin(-90, 90, 31))
    for a, b in ((0, 9), (8, 17), (15, 24), (22, 31)): t = q[a:b]; k = 1.0 - .22 * max(0, math.sin(t.mean())) ; M(pj(219 * np.sin(t), 41, 219 * np.cos(t)), 3.4, "7a4214", 156); M(pj(219 * np.sin(t), 38.5, 219 * np.cos(t)), 3.0, hex_("e4ae50") * k, 156.5, c2=hex_("f6d88c") * k); M(pj(219 * np.sin(t[1:-2]), 39.5, 219 * np.cos(t[1:-2])), 1.3, hex_("fff6d0") * k, 157, l=1.4)
    for t in np.radians(np.arange(-86, 87, 6.4)):           # 一圈绞绳
        e = lambda y, o: pj(230.5 * np.sin(t + o), y, 230.5 * np.cos(t + o))[:2]; k = float(np.clip(.98 - .34 * math.sin(t + .15), .5, 1.0)); w = max(1.4, 5.0 * math.cos(t) ** .7); M([e(31, -.030), e(21, .0), e(11, .030)], w * 1.25, hex_("7c4414") * k, 64); M([e(30, -.034), e(21, -.004), e(12, .026)], w, hex_("dca044") * k, 65, c2=hex_("f2cd7c") * k, l=1.2); M([e(28, -.040), e(22, -.020)], w * .42, hex_("fff3c6") * k, 66, l=1.45)
    for a in (-58, -8, 42):                                 # 三只圆脚
        p = pj(212 * math.sin(math.radians(a)), 2, 212 * math.cos(math.radians(a)))[:2]; M([p + [-1, 0], p + [1, 0]], 14.5, "6e3a10", 55); M([p + [-2, -1.5], p + [0, -1.5]], 12, "c98a34", 56, c2="e6b258"); M([p + [-5, 5], p + [1, 8], p + [7, 5]], 3.2, "8c4a16", 56.4); M([p + [-6, -4], p + [-3, -6]], 3.6, "fff4c8", 57, l=1.4)
    rev(F, [(312, 118), (317, 134), (325, 140), (333, 134), (338, 126)], "gold", 230, n=(10, 81), hoop=True, grain=(20, 3))
    rev(F, [(338, 124), (344, 133), (352, 135), (359, 128)], "gold", 232, n=(8, 81), hoop=True, grain=(20, 3))
    for t in np.radians(np.arange(-84, 85, 10.5)): p = pj(141 * math.sin(t), 332, 141 * math.cos(t))[:2]; k = .82 + .18 * math.cos(t + .6); M([p + [-1, .4], p + [1, .4]], 6.0, "6a3410", 235); M([p + [-1, -.4], p + [.6, -.4]], 5.0, hex_("f3e4de") * k, 236, c2="ffffff"); M([p + [-2, -2.2], p + [-.8, -2.4]], 1.8, "ffffff", 237, l=1.5)      # 一圈小珠子
    PR = [(357, 127), (374, 145), (398, 158), (428, 163), (460, 160), (492, 149), (520, 130), (545, 104), (566, 78), (584, 60), (598, 51)]; Yp, R = np.array(PR, float).T
    rev(F, PR, "roseum", 250, n=(60, 121), lobes=n, dep=.085, tone=lambda S, T: -.10 * S + .17 * (1 - S) ** 1.4 - .05 + .26 * np.exp(-((T - 1.25) / .22) ** 2) + .05 * np.exp(-((T + 1.35) / .16) ** 2), grain=(4, 30), ga=.03)
    y = lin(358, 597, 16); r = np.interp(y, Yp, R) * .93
    for j in range(-3, 4):                                  # 瓣缝里的金筋
        t = YAW + (j + .5) * 2 * math.pi / n
        if abs(t) > 1.52: continue
        P = pj(r * math.sin(t), y, r * math.cos(t))[:, :2]; e = abs(math.sin(t)); M(P + [1.8 * (1 if t > 0 else -1), .6], 4.2 - 1.4 * e, "7a2c30", 262); M(P, 3.4 - 1.3 * e, "dca045", 263, c2="f3cd82"); M(P[2:11] + [-.8, 0], 1.4, "fff6cf", 264, l=1.4)
    on = lambda x, Y: pj(x, Y, math.sqrt(max(0, np.interp(Y, Yp, R) ** 2 - x * x)))[:2]
    for P_, r_, c_, l_, t_ in (([(-72, 505), (-84, 474), (-90, 440), (-88, 408)], 7.0, "fffaf7", 1.45, .75), ([(-70, 508), (-58, 532), (-42, 554)], 7.0, "fffaf7", 1.45, .7), ([(-112, 478), (-122, 446), (-122, 410)], 3.2, "fde3e2", 1.2, .6), ([(8, 520), (6, 480), (4, 440)], 3.0, "fde9e6", 1.2, .7), ([(143, 470), (148, 434), (142, 396)], 3.4, "f6b0bc", 1.2, .6)): M(np.array([on(x, Y) for x, Y in P_]), r_, c_, 265, l=l_, t=t_)      # 珐琅上的亮
    rev(F, [(594, 53), (600, 56), (606, 52)], "gold", 268, n=(6, 41), hoop=True, grain=(8, 3)); rev(F, [(606, 45), (630, 43)], "gold", 266, n=(8, 41), tone=lambda S, T: -.08 + 0 * S, grain=(3, 8))
    for t in np.radians(np.arange(-72, 73, 24.0)): p = pj(45 * math.sin(t), [609, 620, 626], 45 * math.cos(t))[:, :2]; w = 3.8 * math.cos(t) ** .5; M(p, w, "3c1014", 270); M(p[:2] + [.6, 1], w * .5, "f7a65a", 271, l=1.3)
    rev(F, [(630, 48), (636, 60), (640, 64)], "gold", 272, n=(6, 41), hoop=True, tone=lambda S, T: -.18 + 0 * S, grain=(8, 3))
    for k in np.argsort([math.cos(YAW + k * 2 * math.pi / n) for k in range(n)]):                                          # 冠：十道
        a = YAW + k * 2 * math.pi / n; V, S = np.meshgrid(lin(-1, 1, 9), lin(0, 1, 16)); rr = 12 + 84 * S * (1 - .07 * V ** 2); h = np.interp(S, [0, .5, .8, 1], [652, 654, 647, 635]) + 7 * (1 - V ** 2) * S; d = a + V * math.pi / n * np.interp(S, [0, .7, .90, .97, 1], [.98, .97, .90, .70, .46]); F.patch(pj(rr * np.sin(d), h, rr * np.cos(d)), "gold", tone=-.12 - .30 * np.abs(V) ** 3 + .06 * math.cos(a), grain=(3, 8)); z = 280 + 4 * math.cos(a); lev(F, z); q = np.array([20, 52, 88]); M(pj(q * math.sin(a), [656, 661, 647], q * math.cos(a))[:, :2], 1.9, "fff3c0", z + 6, l=1.4); d = a + math.pi / n; M(pj(q[:2] * math.sin(d), [652, 653], q[:2] * math.cos(d))[:, :2], 1.7, "7a4212", z + 5)
    p = pj(0, 664, 0)[:2]; M([p + [-2, 0], p + [2, 0]], 12, "a87a72", 295); M([p + [-2, -1.4], p + [1, -1.4]], 10.4, "f3e2dc", 296, c2="ffffff"); M([p + [-4.4, -4.6], p + [-2, -5.2]], 3.2, "ffffff", 297, l=1.5)


# ── 孔雀毛 ──
HOLE = pj(-128, Y1 + 5, 104)[:2]                          # 肩上插笔的那个孔
SPI = [tuple(HOLE + [6, 34]), tuple(HOLE), (1688, 410), (1636, 312), (1540, 224), (1396, 170), (1218, 154), (1040, 176), (884, 238), (772, 330), (716, 420)]
VERSUS = 54                                                # 松着的羽枝：一行诗一根


def calamus(M):
    """插在孔里的那根孔雀毛。"""
    S = pavo(M, SPI, 122.0, VERSUS, 215, 9); hz = 520
    M(np.array([HOLE + [18 * math.cos(t), 6.0 * math.sin(t)] for t in lin(0, 2 * math.pi, 15)]), 4.6, "8c4a16", hz - 6); M([HOLE + [-13, 0], HOLE + [13, 0]], 5.2, "1c1440", hz - 5)
    M(np.array([HOLE + [18 * math.cos(t), 6.0 * math.sin(t)] for t in lin(.05, math.pi - .05, 9)]), 4.4, "7a4212", hz + 4); M(np.array([HOLE + [18 * math.cos(t), 6.0 * math.sin(t) - .8] for t in lin(.05, math.pi - .05, 9)]), 3.0, "e8b450", hz + 5, c2="f8dc94"); M(np.array([HOLE + [18 * math.cos(t), 6.0 * math.sin(t) - 1.6] for t in lin(1.7, 2.6, 4)]), 1.5, "fffbe4", hz + 6, l=1.5)
    return [(S, 9), ([HOLE + [-20, 1], HOLE + [20, 1]], 8)]


# ── 墨线 ──
def orbes(K):
    """书页上的那道墨：绕着瓶子走三圈，往跟前走的那一段重，往回的细；第三圈走到跟前断了，后头只剩几点。"""
    g = np.random.default_rng(9)

    def via(ph):
        t = (ph - math.pi) / (2 * math.pi); xR, xL, zF, zB = 296 + 52 * t, -(300 + 300 * t), 270 + 70 * t, -(268 + 40 * t); return np.stack([(xR + xL) / 2 + (xR - xL) / 2 * np.sin(ph), (zF + zB) / 2 + (zF - zB) / 2 * np.cos(ph)], -1)
    end = math.radians(1040); ph = lin(math.pi, end, 3000); G_ = via(ph); P = pj(G_[:, 0], 0, G_[:, 1])[:, :2]; dv = np.gradient(G_, axis=0); dv /= np.linalg.norm(dv, axis=1, keepdims=True); w = 1.25 + 6.6 * np.clip(dv[:, 1], 0, 1) ** 1.7; w = w + 1.1 * np.clip((ph - end + .5) / .5, 0, 1) ** 2; Q = [(P[-1] + [2, .5], 8.5, 5.2)]
    for dph, r in ((.045, 3.6), (.085, 2.2), (.135, 4.4), (.20, 1.8), (.255, 3.0), (.33, 1.5), (.41, 2.3), (.52, 1.2), (.64, 1.6)): c = via(end + dph) + g.normal(0, 1, 2) * [4, 14]; Q.append((pj(c[0], 0, c[1])[:2], r * 1.35, r * .85))
    return atramentum(P, w, K, Q)


def build():
    F = Forma((1560, 90, 2120, 860)); M = Manus(5); crystallum(F, M); cupola(F, M); return F, M, calamus(M)


if __name__ == "__main__":
    F, M, T = build(); K = float(sys.argv[2]); pinge(F, sys.argv[1], K, extra=M.S, sub=orbes(K), tego=T, hue=.018)
