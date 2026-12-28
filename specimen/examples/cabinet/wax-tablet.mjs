// 象牙蜡板。两片合页，里面一道矮边框围着红棕色的蜂蜡，外面浅浮雕五个尖拱；合上像一本很薄的书。
// 看这几笔：平放着，上片从左边掀起十二度；左端那道楔形的缝里看得见下片的蜡，左边进光，越往合页那头越暗；
// 拱头各一个三叶，拱肩各一个小圆窗，下沿一道三叶草花边。

import { Scene } from "./lib/scene.mjs";
import { clamp, smoothstep, noise2, rng, edgeDist } from "./lib/geom.mjs";
import { contour, hatch, hatch2, line, norm3 } from "./lib/engrave.mjs";
import { alpha, glow, wash } from "./lib/palette.mjs";
import { projector, faceTone } from "./lib/solids.mjs";
import { plate } from "./lib/plate.mjs";

function pathOf(poly) {
  let d = `M${poly[0][0].toFixed(1)} ${poly[0][1].toFixed(1)}`;
  for (let i = 1; i < poly.length; i++) d += `L${poly[i][0].toFixed(1)} ${poly[i][1].toFixed(1)}`;
  return d + "Z";
}

// 一片十厘米乘六厘米、四毫米上下厚（十五个单位一厘米）
const L = 150, D = 90, T = 6;
/** 里面那道矮框的宽、蜡面比框低下去的深 */
const F = 8, WAX = 1.2;
const LIFT = (12 * Math.PI) / 180;
const YAW = (-15 * Math.PI) / 180;
const ELEV = 42;

// 实心的面：一片挡住它后面的东西，不用叠底的淡彩（淡彩不遮，底下的蜡会透上来）
const IVORY = [alpha("#F2E6CC", 1), alpha("#5E5546", 1)];
const IVORY_SIDE = [alpha("#E2D0AE", 1), alpha("#4A4236", 1)];
const WAXC = [alpha("#8A3A22", 1), alpha("#3E1B12", 1)];
const IRON = [alpha("#3B3634", 0.96), alpha("#0E0C0B", 0.96)];

function parisTablet() {
  const cY = Math.cos(YAW), sY = Math.sin(YAW), cL = Math.cos(LIFT), sL = Math.sin(LIFT);
  const yawV = ([x, y, z]) => [x * cY - z * sY, y, x * sY + z * cY];
  const liftV = ([x, y, z]) => [x * cL + y * sL, -x * sL + y * cL, z];
  // 上片：合上时 y ∈ [T, 2T]；绕右端那条合页线 (x = L/2, y = T) 转，左边抬起来
  const lift = (x, y, z) => {
    const [rx, ry] = liftV([x - L / 2, y - T, 0]);
    return [L / 2 + rx, T + ry, z];
  };

  // 先按原点投一遍量外框，再定画框与原点
  const probe = projector({ cx: 0, cy: 0, elev: ELEV });
  const corners = [];
  for (const x of [-L / 2, L / 2]) for (const z of [-D / 2, D / 2]) {
    for (const y of [0, T]) corners.push(probe(...yawV([x, y, z])));
    for (const y of [T, 2 * T]) corners.push(probe(...yawV(lift(x, y, z))));
  }
  const xs = corners.map((p) => p[0]), ys = corners.map((p) => p[1]);
  const mx = 8, mTop = 6, mBot = 12;
  const W = Math.ceil(Math.max(...xs) - Math.min(...xs) + 2 * mx);
  const H = Math.ceil(Math.max(...ys) - Math.min(...ys) + mTop + mBot);
  const P = projector({ cx: mx - Math.min(...xs), cy: mTop - Math.min(...ys), elev: ELEV });
  const ground = Math.round(Math.max(...ys) - Math.min(...ys) + mTop);
  const s = new Scene({ w: W, h: H, ground, name: "wax-tablet" });

  const S = (x, y, z) => P(...yawV([x, y, z]));
  const C = (x, y, z) => S(...lift(x, y, z));
  /** 上片外面（浮雕那一面）：u 往右，v 往里（书的上沿在里头） */
  const E = (u, v) => C(u, 2 * T, -v);
  const map = (pts) => pts.map(([u, v]) => E(u, v));
  const nTop = yawV(liftV([0, 1, 0])), nFront = yawV([0, 0, 1]), nLeftB = yawV([-1, 0, 0]), nLeftC = yawV(liftV([-1, 0, 0]));
  const angleOf = (a, b) => (Math.atan2(b[1] - a[1], b[0] - a[0]) * 180) / Math.PI;
  const uAng = angleOf(E(0, 0), E(10, 0)), vAng = angleOf(E(0, 0), E(0, 10));

  // 投影：跟着书底那块平行四边形走（书右端往里退，水平的椭圆对不上），往右后错开一点；露出来的那一圈刻水平排线
  const foot = [S(-L / 2, 0, D / 2), S(L / 2, 0, D / 2), S(L / 2, 0, -D / 2), S(-L / 2, 0, -D / 2)];
  const fc = foot.reduce((a, p) => [a[0] + p[0] / 4, a[1] + p[1] / 4], [0, 0]);
  const grow = (poly, k, dx, dy) => poly.map(([x, y]) => [fc[0] + (x - fc[0]) * k + dx, fc[1] + (y - fc[1]) * k + dy]);
  s.group({ b: 7, only: "plate" }, () => s.fill(pathOf(grow(foot, 1.03, 6, 4)), [alpha("#4A382A", 0.32), alpha("#000000", 0.6)]));
  const shadowRing = grow(foot, 1.06, 7, 6);
  const sTone = (q) => clamp(0.15 + 0.55 * smoothstep(0, 16, edgeDist(q, shadowRing)));
  s.lines(hatch({ region: shadowRing, angle: 0, gap: 1.5, tone: sTone, w0: 0.12, w1: 0.5, th: 0.18, taper: 4, seed: 36, wobble: 0.15 }), "line3", { only: "plate", v: "d", o: 0.7 });

  // ── 下片：前面、左端、里面（矮框 + 蜡） ──
  const bFront = [S(-L / 2, T, D / 2), S(L / 2, T, D / 2), S(L / 2, 0, D / 2), S(-L / 2, 0, D / 2)];
  const bLeft = [S(-L / 2, T, -D / 2), S(-L / 2, T, D / 2), S(-L / 2, 0, D / 2), S(-L / 2, 0, -D / 2)];
  const bTop = [S(-L / 2, T, -D / 2), S(L / 2, T, -D / 2), S(L / 2, T, D / 2), S(-L / 2, T, D / 2)];
  const sideFace = (poly, n, seed) => {
    s.fill(pathOf(poly), IVORY_SIDE);
    const t0 = faceTone(n);
    const tone = (p) => clamp(t0 * 0.75 + 0.12 + 0.06 * noise2(p[0] * 0.2, p[1] * 0.5, seed));
    s.lines2(hatch2({ region: poly, angle: angleOf(poly[3], poly[2]), gap: 1.1, tone, w0: 0.1, w1: 0.5, th: 0.2, seed, wobble: 0.2 }, { th: 0.62, w1: 0.32 }),
      "line2", "line", { oDay: 0.7, oNight: 0.45 });
  };
  sideFace(bFront, nFront, 3);
  sideFace(bLeft, nLeftB, 5);
  s.fill(pathOf(bTop), IVORY);
  const waxIn = [S(-L / 2 + F, T - WAX, -D / 2 + F), S(L / 2 - F, T - WAX, -D / 2 + F), S(L / 2 - F, T - WAX, D / 2 - F), S(-L / 2 + F, T - WAX, D / 2 - F)];
  s.fill(pathOf(waxIn), WAXC);
  s.clip(pathOf(waxIn), () => {
    // 蜡面：左边缝口进来一点光，有一层柔亮
    s.group({ b: 5 }, () => s.fill(pathOf([S(-L / 2 + F, T - WAX, D / 2 - F - 14), S(-L / 2 + 62, T - WAX, D / 2 - F - 6), S(-L / 2 + 50, T - WAX, D / 2 - F), S(-L / 2 + F, T - WAX, D / 2 - F)]), glow("#FFD9C2", "#C27A5A", 0.4, 0.3)));
    // 前框在蜡面上留的一道窄影
    s.group({ b: 1.2 }, () => s.fill(pathOf([S(-L / 2 + F, T - WAX, D / 2 - F - 2.2), S(L / 2 - F, T - WAX, D / 2 - F - 2.2), S(L / 2 - F, T - WAX, D / 2 - F), S(-L / 2 + F, T - WAX, D / 2 - F)]), [alpha("#2A0E06", 0.45), alpha("#000000", 0.5)]));
  });
  // 框里那道矮边：前框的内沿、左框的内沿（细线）
  s.lines([line([S(-L / 2 + F, T, D / 2 - F), S(L / 2 - F, T, D / 2 - F)], { w: 0.35, taper: 4 }), line([S(-L / 2 + F, T, -D / 2 + F), S(-L / 2 + F, T, D / 2 - F)], { w: 0.3, taper: 4 })], "line2", { o: [0.7, 0.5] });
  // 上片罩着的那一截越往合页越暗；缝口在左、在前
  s.clip(pathOf(bTop), () => {
    s.lgrad(pathOf(bTop), S(-L / 2, T, 0), S(L / 2 - 10, T, 0), [
      [0, [alpha("#1E0C06", 0), alpha("#000000", 0.1)]],
      [0.4, [alpha("#1E0C06", 0.2), alpha("#000000", 0.35)]],
      [1, [alpha("#1E0C06", 0.7), alpha("#000000", 0.8)]],
    ]);
    s.lgrad(pathOf(bTop), S(0, T, D / 2), S(0, T, -D / 2), [
      [0, [alpha("#1E0C06", 0), alpha("#000000", 0)]],
      [1, [alpha("#1E0C06", 0.3), alpha("#000000", 0.4)]],
    ]);
  });

  // ── 上片：前面、左端、外面 ──
  const cFront = [C(-L / 2, 2 * T, D / 2), C(L / 2, 2 * T, D / 2), C(L / 2, T, D / 2), C(-L / 2, T, D / 2)];
  const cLeft = [C(-L / 2, 2 * T, -D / 2), C(-L / 2, 2 * T, D / 2), C(-L / 2, T, D / 2), C(-L / 2, T, -D / 2)];
  const cTop = [E(-L / 2, D / 2), E(L / 2, D / 2), E(L / 2, -D / 2), E(-L / 2, -D / 2)];
  // 上片落在前面那道缝里的影（在下片的前沿上）
  s.group({ b: 3 }, () => s.fill(pathOf([C(-L / 2, T, D / 2), C(L / 2, T, D / 2), S(L / 2, T, D / 2), S(-L / 2 + 40, T, D / 2 + 1)]), [alpha("#2A1408", 0.18), alpha("#000000", 0.3)]));
  sideFace(cFront, nFront, 7);
  sideFace(cLeft, nLeftC, 9);
  s.fill(pathOf(cTop), IVORY);

  // 外面的底子：顺着长边的细排线，亮在左前、往右往里略暗；一层旧象牙的光泽
  const tTop = faceTone(nTop);
  const baseTone = (p) => {
    const q = (p[0] - cTop[0][0]) / (cTop[1][0] - cTop[0][0] || 1);
    return clamp(tTop * 0.55 + 0.1 * smoothstep(0.2, 1, q) + 0.05 * noise2(p[0] * 0.08, p[1] * 0.3, 21));
  };
  s.lines2(hatch2({ region: cTop, angle: uAng, gap: 1.35, tone: baseTone, w0: 0.08, w1: 0.32, th: 0.3, seed: 23, wobble: 0.25 }, { th: 0.55, w1: 0.22 }),
    "line3", "line", { oDay: 0.5, oNight: 0.32 });
  s.clip(pathOf(cTop), () => {
    s.group({ b: 9 }, () => s.fill(pathOf(map([[-70, -10], [-10, 30], [20, 34], [-40, -30]])), glow("#FFF8EA", "#D8C8A8", 0.45, 0.18)));
  });

  // ── 浮雕 ──
  // 平面上的光从左下来（光在左、前，前就是这一面的下沿）：凹进去的地方左边、下边落影，右边、上边受光；凸起的线反过来
  const recessFill = [alpha("#B89A6C", 0.32), alpha("#000000", 0.35)];
  const darkLine = (pts, w = 0.45, o = [0.85, 0.0]) => s.lines([line(map(pts), { w, taper: 1.5 })], "line", { v: "d", o: o[0] });
  const lightLine = (pts, w = 0.5) => {
    s.lines([line(map(pts), { w, taper: 1.5 })], glow("#FFFFFF", "#F4E8CC", 0.75, 0), { v: "d" });
    s.lines([line(map(pts), { w: w * 0.8, taper: 1.5 })], "line", { v: "n", o: 0.8 });
  };
  const nightDark = (pts, w = 0.25) => s.lines([line(map(pts), { w, taper: 1.5 })], "line2", { v: "n", o: 0.35 });

  // 边线：外面一圈细刻的框
  const M = 4;
  const frame = [[-L / 2 + M, -D / 2 + M], [L / 2 - M, -D / 2 + M], [L / 2 - M, D / 2 - M], [-L / 2 + M, D / 2 - M], [-L / 2 + M, -D / 2 + M]];
  darkLine(frame.slice(1, 4), 0.4);
  lightLine([frame[3], frame[0], frame[1]], 0.45);
  nightDark(frame.slice(1, 4));

  // 下沿：三叶草花边，上下各一道线
  const VB0 = -D / 2 + M, VB1 = -29.5, VBC = (VB0 + VB1) / 2;
  darkLine([[-L / 2 + M, VB1], [L / 2 - M, VB1]], 0.4);
  lightLine([[-L / 2 + M, VB1 - 0.9], [L / 2 - M, VB1 - 0.9]], 0.35);
  const NT = 15, TS = (L - 2 * M - 10) / (NT - 1);
  const lobes = (cu, cv, r, k) => {
    // 三个圆（上一、下两）合起来的外缘，分成三段弧
    const cs = [[cu, cv + r * 0.95], [cu - r * 0.85, cv - r * 0.5], [cu + r * 0.85, cv - r * 0.5]];
    const arcs = [];
    for (const [x0, y0] of cs) {
      let cur = [];
      for (let i = 0; i <= 40; i++) {
        const a = (i / 40) * Math.PI * 2;
        const p = [x0 + Math.cos(a) * r, y0 + Math.sin(a) * r];
        const out = cs.every(([x1, y1]) => (x1 === x0 && y1 === y0) || Math.hypot(p[0] - x1, p[1] - y1) > r * 0.98);
        if (out) cur.push(p);
        else if (cur.length) {
          arcs.push(cur);
          cur = [];
        }
      }
      if (cur.length) arcs.push(cur);
    }
    void k;
    return { arcs, cs };
  };
  for (let k = 0; k < NT; k++) {
    const cu = -L / 2 + M + 5 + k * TS;
    const { arcs, cs } = lobes(cu, VBC, 2.4, k);
    // 凹下去的叶心（浅浅一层，不然读成一串珠子）
    for (const [x0, y0] of cs) {
      const ring = [];
      for (let i = 0; i < 14; i++) ring.push([x0 + Math.cos((i / 14) * Math.PI * 2) * 1.3, y0 + Math.sin((i / 14) * Math.PI * 2) * 1.3]);
      s.fill(pathOf(map(ring)), [alpha("#B89A6C", 0.18), alpha("#000000", 0.2)]);
    }
    for (const a of arcs) {
      const left = a.filter((p) => p[0] <= cu);
      const right = a.filter((p) => p[0] > cu);
      if (right.length > 1) darkLine(right, 0.32);
      if (left.length > 1) lightLine(left, 0.3);
      nightDark(a, 0.18);
    }
  }

  // 尖拱连券：五间，细柱，拱头一个三叶，拱肩一个小圆窗
  const U0 = -L / 2 + M + 2, U1 = L / 2 - M - 2, NB = 5, BW = (U1 - U0) / NB;
  const VS = -26, VCAP = 10, VSP = VCAP + 2.5;
  const colU = (k) => U0 + k * BW;
  const arcPts = (cu, cv, r, a0, a1, n = 24) => {
    const out = [];
    for (let i = 0; i <= n; i++) {
      const a = a0 + ((a1 - a0) * i) / n;
      out.push([cu + Math.cos(a) * r, cv + Math.sin(a) * r]);
    }
    return out;
  };
  for (let k = 0; k < NB; k++) {
    const ul = colU(k), ur = colU(k + 1);
    // 窗洞（凹）：内拱 + 两柱之间直到窗台
    const ins = 2.4, span = BW - 2 * ins;
    const il = ul + ins, ir = ur - ins;
    const headL = arcPts(ir, VSP, span, Math.PI, (Math.PI * 2) / 3); // 左弧：圆心在右起拱点
    const headR = arcPts(il, VSP, span, Math.PI / 3, 0); // 右弧：从拱顶往右下
    const opening = [[il, VS + 2.5], ...headL, ...headR.slice(1), [ir, VS + 2.5]];
    s.fill(pathOf(map(opening)), recessFill);
    s.clip(pathOf(map(opening)), () => {
      const rTone = (p) => clamp(0.42 + 0.12 * noise2(p[0] * 0.3, p[1] * 0.3, 40 + k));
      s.lines2(hatch2({ region: map(opening), angle: vAng, gap: 1.0, tone: rTone, w0: 0.1, w1: 0.38, th: 0.25, seed: 41 + k, wobble: 0.15 }, false), "line2", "line2", { oDay: 0.55 });
      // 左边与窗台落影
      s.group({ b: 0.8 }, () => {
        s.fill(pathOf(map([[il, VS + 2.5], [il + 1.6, VS + 4.1], [il + 1.6, VSP + 1], [il, VSP + 1]])), [alpha("#5A3E22", 0.45), alpha("#000000", 0.5)]);
        s.fill(pathOf(map([[il, VS + 2.5], [ir, VS + 2.5], [ir - 1, VS + 4.0], [il + 1.6, VS + 4.0]])), [alpha("#5A3E22", 0.4), alpha("#000000", 0.45)]);
      });
    });
    // 窗洞的边：左、下暗，右、上亮
    darkLine([[il, VSP], [il, VS + 2.5], [ir, VS + 2.5]], 0.38);
    lightLine([[ir, VS + 2.5], [ir, VSP]], 0.36);
    lightLine([...headR].reverse(), 0.34);
    darkLine(headL, 0.36);
    nightDark(opening, 0.2);
    // 外拱（拱券的外沿，凸）：左弧受光、右弧背光
    const outL = arcPts(ur, VSP, BW, Math.PI, (Math.PI * 2) / 3);
    const outR = arcPts(ul, VSP, BW, Math.PI / 3, 0);
    lightLine(outL, 0.42);
    darkLine(outR, 0.42);
    nightDark([...outL, ...outR.slice(1)], 0.2);
    // 拱头的三叶（凹）
    const um = (il + ir) / 2, vt = VSP + span * 0.42;
    const { arcs, cs } = lobes(um, vt, span * 0.15, k);
    for (const [x0, y0] of cs) {
      const ring = [];
      for (let i = 0; i < 16; i++) ring.push([x0 + Math.cos((i / 16) * Math.PI * 2) * span * 0.15, y0 + Math.sin((i / 16) * Math.PI * 2) * span * 0.15]);
      s.fill(pathOf(map(ring)), [alpha("#5A3E22", 0.22), alpha("#000000", 0.3)]);
    }
    for (const a of arcs) {
      const left = a.filter((p) => p[0] <= um);
      const right = a.filter((p) => p[0] > um);
      if (left.length > 1) darkLine(left, 0.3);
      if (right.length > 1) lightLine(right, 0.28);
      nightDark(a, 0.16);
    }
  }
  // 柱：柱身、柱头、柱础（凸）
  for (let k = 0; k <= NB; k++) {
    const u = colU(k);
    darkLine([[u + 1.1, VS + 2.5], [u + 1.1, VCAP]], 0.36);
    lightLine([[u - 1.1, VCAP], [u - 1.1, VS + 2.5]], 0.32);
    darkLine([[u - 2.6, VSP], [u + 2.6, VSP], [u + 1.2, VCAP]], 0.34);
    lightLine([[u - 1.2, VCAP], [u - 2.6, VSP]], 0.3);
    darkLine([[u + 2.4, VS], [u + 2.4, VS + 2.5], [u - 2.4, VS + 2.5]], 0.3);
    lightLine([[u - 2.4, VS + 2.5], [u - 2.4, VS]], 0.28);
    nightDark([[u - 1.1, VS + 2.5], [u - 1.1, VCAP]], 0.16);
    // 拱肩的小圆窗
    if (k > 0 && k < NB) {
      const ring = arcPts(u, VSP + 17, 2.3, 0, Math.PI * 2, 18);
      s.fill(pathOf(map(ring)), recessFill);
      darkLine(arcPts(u, VSP + 17, 2.3, Math.PI * 0.25, Math.PI * 1.25, 10), 0.3);
      lightLine(arcPts(u, VSP + 17, 2.3, Math.PI * 1.25, Math.PI * 2.25, 10), 0.28);
    }
  }
  // 连券底下那道窗台线
  darkLine([[U0 - 1.5, VS], [U1 + 1.5, VS]], 0.38);

  // ── 铁合页：右端背着看的人，只看得见上片外面右沿露出来的两截铁片，各一颗铆钉 ──
  for (const v0 of [-24, 24]) {
    const hw = 3.6;
    const plate = map([[L / 2 - 4.6, v0 - hw], [L / 2, v0 - hw], [L / 2, v0 + hw], [L / 2 - 4.6, v0 + hw]]);
    s.fill(pathOf(plate), IRON);
    s.lines([line([E(L / 2 - 4.6, v0 - hw + 0.4), E(L / 2 - 4.6, v0 + hw - 0.4)], { w: 0.35, taper: 1 })], glow("#E8E0D8", "#B8B0A8", 0.5, 0.5));
    s.dots([...E(L / 2 - 2.3, v0), 0.8], [alpha("#141110", 0.95), alpha("#000000", 0.95)]);
    s.dots([...E(L / 2 - 2.55, v0 + 0.35), 0.3], glow("#FFFFFF", "#DDD6CE", 0.75, 0.6));
  }

  // ── 棱与外轮廓 ──
  const rim = (poly, seed) => s.contour2({ day: contour(poly, { w: 0.45, wDark: 1.05, seed }), night: contour(poly, { w: 0.22, wDark: 0.55, seed, flip: true }) }, "line", "line", { oDay: 0.82, oNight: 0.7 });
  rim(bFront, 51);
  rim(bLeft, 53);
  rim(cFront, 55);
  rim(cLeft, 57);
  rim(cTop, 59);
  // 上片外面左前那道棱受光
  s.lines([line([E(-L / 2, -D / 2 + 0.6), E(L / 2 - 6, -D / 2 + 0.6)], { w: 0.7, taper: 12 })], glow("#FFFFFF", "#F4E8CC", 0.8, 0.5));
  s.lines([line([E(-L / 2 + 0.6, D / 2 - 2), E(-L / 2 + 0.6, -D / 2 + 2)], { w: 0.6, taper: 10 })], glow("#FFFFFF", "#F4E8CC", 0.7, 0.45));
  void rng;
  void norm3;
  return s;
}

export default () => plate(parisTablet(), "wax-tablet");
