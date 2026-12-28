// 罗帛像生梅。枝子是铜丝缠褐色细绢，花瓣是白罗剪的、烫出弧度，花蕊是黄丝线打的小结，花心点一点胭脂。
// 看这几笔：三朵，一朵仰着开足、一朵斜过去、一朵扣着看得见瓣背；罗半透，瓣叠处更白，后面的边和底下的蕊隐约透过来；
// 每瓣按它自己剪下来的经纬刻一层极细的罗纹；枝上褐绢一圈圈斜着缠。

import { Scene } from "./lib/scene.mjs";
import { clamp, smoothstep, rng, crSegments, segsFlatten, outline, inside, rdpIdx } from "./lib/geom.mjs";
import { contour } from "./lib/engrave.mjs";
import { alpha, glow } from "./lib/palette.mjs";
import { hull } from "./lib/solids.mjs";
import { plate } from "./lib/plate.mjs";

function pathOf(poly) {
  let d = `M${poly[0][0].toFixed(1)} ${poly[0][1].toFixed(1)}`;
  for (let i = 1; i < poly.length; i++) d += `L${poly[i][0].toFixed(1)} ${poly[i][1].toFixed(1)}`;
  return d + "Z";
}
const n3 = (v) => {
  const l = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0] / l, v[1] / l, v[2] / l];
};
const dot3 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const add3 = (...vs) => vs.reduce((s, v) => [s[0] + v[0], s[1] + v[1], s[2] + v[2]], [0, 0, 0]);
const sub3 = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mul3 = (v, k) => [v[0] * k, v[1] * k, v[2] * k];
const cross3 = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const DEG = Math.PI / 180;
const LIGHT = n3([-0.55, 0.75, 0.62]);

// 褐绢、铜丝、白罗、黄丝线、胭脂
const SILK = [alpha("#7A5638", 1), alpha("#4A3424", 1)];
const SILK_D = [alpha("#3E2A1B", 0.75), alpha("#1C130C", 0.7)];
const SILK_L = glow("#F0D6B2", "#C09A72", 0.6, 0.5);
const COPPER = [alpha("#B5733C", 1), alpha("#7A4A26", 1)];
const GAUZE = [alpha("#FDFCF8", 0.82), alpha("#E2DCD0", 0.7)];
const GAUZE_SH = { c: [alpha("#A6A2B6", 1), alpha("#120E0A", 1)], m: ["multiply", "normal"] };
const GAUZE_EDGE = [alpha("#8A8596", 0.85), alpha("#F6F2EA", 0.7)];
const WEAVE = [alpha("#8E8AA0", 0.17), alpha("#FFFFFF", 0.11)];
const THREAD = [alpha("#C3952A", 1), alpha("#E6C35A", 1)];
const KNOT = [alpha("#E8BE40", 1), alpha("#F4D676", 1)];
const KNOT_D = [alpha("#8A6614", 1), alpha("#5E4410", 1)];
const ROUGE = [alpha("#D2465F", 1), alpha("#E0607A", 1)];

/** 三维 Catmull-Rom：过点曲线，每段 n 份；tension 小，折处更硬（铜丝是弯出来的，有棱角） */
function cr3(ctrl, n = 14, tension = 0.5) {
  const out = [];
  const get = (i) => ctrl[Math.max(0, Math.min(ctrl.length - 1, i))];
  for (let i = 0; i < ctrl.length - 1; i++) {
    const p0 = get(i - 1), p1 = get(i), p2 = get(i + 1), p3 = get(i + 2);
    const m1 = mul3(sub3(p2, p0), tension), m2 = mul3(sub3(p3, p1), tension);
    for (let k = i ? 1 : 0; k <= n; k++) {
      const t = k / n, t2 = t * t, t3 = t2 * t;
      out.push(add3(mul3(p1, 2 * t3 - 3 * t2 + 1), mul3(m1, t3 - 2 * t2 + t), mul3(p2, -2 * t3 + 3 * t2), mul3(m2, t3 - t2)));
    }
  }
  return out;
}

/** 平面上一个椭圆（由两根屏上的基向量张成）的半轴与转角 */
function ellipseOf(a, b) {
  const aa = a[0] * a[0] + a[1] * a[1], bb = b[0] * b[0] + b[1] * b[1], ab = a[0] * b[0] + a[1] * b[1];
  const t0 = 0.5 * Math.atan2(2 * ab, aa - bb);
  const at = (t) => [a[0] * Math.cos(t) + b[0] * Math.sin(t), a[1] * Math.cos(t) + b[1] * Math.sin(t)];
  const u = at(t0), v = at(t0 + Math.PI / 2);
  return { rx: Math.hypot(u[0], u[1]), ry: Math.hypot(v[0], v[1]), rot: Math.atan2(u[1], u[0]) / DEG };
}

function xiangguoPlum() {
  const s = new Scene({ w: 200, h: 190, ground: 172, name: "silk-plum" });
  // 正交投影：俯角 56°，毫米 → 画面单位 ×K；x 往右、y 往上（桌面 y = 0）、z 朝看的人
  const E = 56 * DEG, se = Math.sin(E), ce = Math.cos(E);
  const K = 1.3, O = [96, 88];
  const VIEW = [0, se, ce];
  const P = (v) => [O[0] + v[0] * K, O[1] + (-v[1] * ce + v[2] * se) * K];
  const D = (v) => dot3(v, VIEW);
  /** 桌面上的影：顺着光落到 y = 0 */
  const SH = (v) => P([v[0] - (LIGHT[0] / LIGHT[1]) * v[1], 0, v[2] - (LIGHT[2] / LIGHT[1]) * v[1]]);
  const LS = (() => {
    const q = [LIGHT[0], -(LIGHT[1] * ce - LIGHT[2] * se)];
    const l = Math.hypot(q[0], q[1]);
    return [q[0] / l, q[1] / l];
  })(); // 光在画面里来的方向

  // ── 枝：主枝、三根小枝；插头那一截露铜丝 ──
  // 主枝从左下（离看的人近）斜向右上，铜丝弯出三个折
  const MAIN = [[-52, 1.0, 46], [-36, 1.1, 31], [-24, 1.1, 24.5], [-7, 1.1, 7], [8, 1.1, 0.5], [21, 1.1, -17], [35, 1.1, -27], [47, 1.0, -43]];
  const PIN = [[-63, 0.55, 56], [-57, 0.55, 50.4], [-52, 0.8, 46.1]];
  const A = { c: [-10, 7, -12], a: n3([-0.08, 1, 0.12]), R: 14.5, psi: 14, seed: 11 };
  const B = { c: [52, 9, -16], a: n3([0.55, 0.75, 0.36]), R: 13, psi: 40, seed: 23 };
  // 第三朵扣着放：看得见五瓣的背和背后缠绢的小结，蕊在底下、隔着罗透出一点黄
  const C = { c: [-4.5, 5.2, 31], a: n3([0.12, -1, -0.15]), R: 13.5, psi: 8, seed: 37 };
  const baseOf = (f) => sub3(f.c, mul3(f.a, 3.2));
  const TWIGS = [
    [[8, 1.1, 0.5], [-1, 2.2, -4], baseOf(A)],
    [[35, 1.1, -27], [42, 3, -22], baseOf(B)],
    [[-24, 1.1, 24.5], [-14, 5.5, 28.5], baseOf(C)],
  ];
  const BUD = { c: [49.8, 4.6, -47.4], a: n3([0.6, 0.2, -0.78]), ra: 5.6, rb: 4.5 };

  const wires = [
    { pts: cr3(MAIN, 16, 0.42), r: 1.1 },
    ...TWIGS.map((t, i) => ({ pts: cr3(t, 14, 0.45), r: 0.8, over: i === 2 })),
  ];

  // ── 投影（只在图版）：枝的影实一点；罗透光，花的影淡、散 ──
  const flowers = [A, B, C];
  const shade = [alpha("#4A3A2E", 1), alpha("#000000", 1)];
  s.group({ b: 1.2, only: "plate", o: [0.26, 0.5] }, () => {
    for (const w of [...wires, { pts: cr3(PIN, 8, 0.5), r: 0.5 }]) {
      const c2 = w.pts.map(SH);
      const poly = outline(c2, c2.map(() => 2 * w.r * K + 0.6));
      if (poly) s.fill(pathOf(poly), shade);
    }
  });
  s.group({ b: 2.4, only: "plate", o: [0.13, 0.36] }, () => {
    for (const f of flowers) {
      const pts = [];
      for (let i = 0; i < 40; i++) {
        const t = (i / 40) * Math.PI * 2;
        const e1 = n3(cross3(f.a, Math.abs(f.a[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0])), e2 = cross3(f.a, e1);
        pts.push(SH(add3(f.c, mul3(e1, Math.cos(t) * f.R * 0.92), mul3(e2, Math.sin(t) * f.R * 0.92), mul3(f.a, 0.3 * f.R))));
      }
      s.fill(pathOf(hull(pts)), shade);
    }
    const bp = [];
    for (let i = 0; i < 24; i++) {
      const t = (i / 24) * Math.PI * 2;
      bp.push(SH(add3(BUD.c, [Math.cos(t) * BUD.ra, 0, Math.sin(t) * BUD.rb])));
    }
    s.fill(pathOf(hull(bp)), shade);
  });

  // ── 铜丝缠绢：一根管子，受光一侧一道亮、背光一侧一道暗，绢条一圈圈斜着缠 ──
  const tube = (pts3, r, { wrap = true, paint = SILK, seed = 1 } = {}) => {
    const c2 = pts3.map(P);
    const w = 2 * r * K;
    const poly = outline(c2, c2.map(() => w));
    if (!poly) return;
    s.fill(pathOf(poly), paint);
    const side = c2.map((p, i) => {
      const a = c2[Math.max(0, i - 1)], b = c2[Math.min(c2.length - 1, i + 1)];
      let nx = -(b[1] - a[1]), ny = b[0] - a[0];
      const l = Math.hypot(nx, ny) || 1;
      nx /= l;
      ny /= l;
      if (nx * LS[0] + ny * LS[1] < 0) (nx = -nx), (ny = -ny);
      return [nx, ny];
    });
    const off = (k) => c2.map((p, i) => [p[0] + side[i][0] * w * k, p[1] + side[i][1] * w * k]);
    s.lines([{ pts: off(-0.28), ws: c2.map(() => w * 0.42) }], SILK_D);
    if (wrap) {
      // 绢条的边：每 1.5 毫米一道，从亮的一侧斜着绕到暗的一侧
      const acc = [0];
      for (let i = 1; i < pts3.length; i++) acc.push(acc[i - 1] + Math.hypot(...sub3(pts3[i], pts3[i - 1])));
      const L = acc[acc.length - 1], marks = [];
      for (let d = 0.8; d < L - 0.4; d += 1.5) {
        let i = 1;
        while (i < acc.length - 1 && acc[i] < d) i++;
        const u = (d - acc[i - 1]) / (acc[i] - acc[i - 1] || 1);
        const p = [c2[i - 1][0] + (c2[i][0] - c2[i - 1][0]) * u, c2[i - 1][1] + (c2[i][1] - c2[i - 1][1]) * u];
        const t = [c2[i][0] - c2[i - 1][0], c2[i][1] - c2[i - 1][1]], tl = Math.hypot(t[0], t[1]) || 1;
        const tx = t[0] / tl, ty = t[1] / tl, sd = side[i];
        const h = w * 0.5;
        marks.push({ pts: [[p[0] + sd[0] * h * 0.92 - tx * h * 0.55, p[1] + sd[1] * h * 0.92 - ty * h * 0.55], [p[0] - sd[0] * h * 0.92 + tx * h * 0.55, p[1] - sd[1] * h * 0.92 + ty * h * 0.55]], ws: [0.16, 0.34] });
      }
      s.lines(marks, [alpha("#2E1F14", 0.6), alpha("#D9C2A0", 0.32)]);
    }
    s.lines([{ pts: off(0.24), ws: c2.map((_, i) => w * 0.22 * smoothstep(0, 4, i) * smoothstep(0, 4, c2.length - 1 - i)) }], SILK_L);
    s.contour2({ day: contour(poly, { w: 0.22, wDark: 0.55, seed }), night: contour(poly, { w: 0.16, wDark: 0.4, seed, flip: true }) }, "line", "line", { oDay: 0.8, oNight: 0.55 });
  };
  // 插头：没缠绢的一截铜丝，绢在这里收了个头
  tube(cr3(PIN, 8, 0.5), 0.5, { wrap: false, paint: COPPER, seed: 3 });
  for (const [i, w] of wires.entries()) if (!w.over) tube(w.pts, w.r, { seed: 5 + i });
  {
    const e = P(MAIN[0]), n = P(add3(MAIN[0], mul3(n3(sub3(MAIN[1], MAIN[0])), 1.6)));
    const d = [n[0] - e[0], n[1] - e[1]], l = Math.hypot(d[0], d[1]);
    const nx = -d[1] / l, ny = d[0] / l, h = 1.25 * K;
    s.polys([[[e[0] + nx * h, e[1] + ny * h], [e[0] - nx * h, e[1] - ny * h], [e[0] - nx * h + d[0], e[1] - ny * h + d[1]], [e[0] + nx * h + d[0], e[1] + ny * h + d[1]]]], SILK);
    s.lines([{ pts: [[e[0] + nx * h, e[1] + ny * h], [e[0] - nx * h, e[1] - ny * h]], ws: [0.4, 0.4] }], "line", { o: [0.7, 0.5] });
  }

  // ── 苞：梢头一个合着的罗苞，三道瓣缝收到尖上，尖上一点胭脂 ──
  {
    const a = BUD.a;
    const e1 = n3(cross3(a, [0, 1, 0])), e2 = cross3(a, e1);
    const pt = (t, ph) => add3(BUD.c, mul3(a, Math.cos(t) * BUD.ra), mul3(e1, Math.sin(t) * Math.cos(ph) * BUD.rb), mul3(e2, Math.sin(t) * Math.sin(ph) * BUD.rb));
    const all = [];
    for (let i = 0; i <= 16; i++) for (let j = 0; j < 24; j++) all.push(P(pt((i / 16) * Math.PI, (j / 24) * Math.PI * 2)));
    const sil = hull(all);
    s.fill(pathOf(sil), GAUZE);
    const lc = P(add3(BUD.c, mul3(n3(add3(mul3(LIGHT, 1), mul3(VIEW, 1))), BUD.rb * 0.6)));
    s.clip(pathOf(sil), () => {
      s.rgrad(null, lc, BUD.ra * K * 1.9, [[0, [alpha("#FFFFFF", 0), alpha("#FFFFFF", 0)]], [0.55, [alpha("#A6A2B6", 0.25), alpha("#120E0A", 0.3)]], [1, [alpha("#8E8AA0", 0.55), alpha("#120E0A", 0.6)]]], { m: ["multiply", "normal"] });
      const tip = P(add3(BUD.c, mul3(a, BUD.ra * 0.92)));
      s.rgrad(null, tip, BUD.ra * K * 0.75, [[0, [alpha("#D2465F", 0.45), alpha("#E0607A", 0.45)]], [1, [alpha("#D2465F", 0), alpha("#E0607A", 0)]]]);
    });
    const seams = [];
    for (const ph of [0.35, 2.45, 4.55]) {
      const run = [];
      for (let i = 2; i <= 16; i++) {
        const p3 = pt((i / 16) * Math.PI * 0.98, ph + 0.25 * Math.sin(i * 0.3));
        if (dot3(n3(sub3(p3, BUD.c)), VIEW) > 0.05) run.push(P(p3));
      }
      if (run.length > 1) seams.push({ pts: run, ws: run.map((_, i) => 0.18 + 0.12 * Math.sin((i / (run.length - 1)) * Math.PI)) });
    }
    s.lines(seams, GAUZE_EDGE, { o: [0.75, 0.6] });
    s.lines([{ pts: [...sil, sil[0]], ws: [...sil, sil[0]].map(() => 0.3) }], GAUZE_EDGE);
  }

  // ── 花 ──
  /** 一瓣在自己平面里的形（p 顺瓣往外、q 横过瓣）：圆瓣，底下收成一截窄爪；剪刀剪的边，略不匀 */
  const petalShape = (R, rnd) => {
    const p0 = 0.6 * R, rp = 0.4 * R, ph = rnd() * 6;
    const ctrl = [];
    for (let i = 0; i <= 12; i++) {
      const t = (-150 + (300 * i) / 12) * DEG;
      const rr = rp * (1 + 0.03 * Math.sin(3 * t + ph) + 0.015 * Math.sin(7 * t + ph * 2));
      ctrl.push([p0 + rr * Math.cos(t), rr * Math.sin(t)]);
    }
    ctrl.push([0.17 * R, -0.1 * R], [0.07 * R, -0.035 * R], [0.07 * R, 0.035 * R], [0.17 * R, 0.1 * R]);
    return segsFlatten(crSegments(ctrl, true, 0.8), 0.4).slice(0, -1);
  };
  const ellD = (c, a, e1, e2, r, n = 32) => {
    const pts = [];
    for (let i = 0; i < n; i++) {
      const t = (i / n) * Math.PI * 2;
      pts.push(P(add3(c, mul3(e1, Math.cos(t) * r), mul3(e2, Math.sin(t) * r))));
    }
    return pts;
  };
  const drawFlower = (f) => {
    const rnd = rng(f.seed);
    const a = f.a;
    const e1 = n3(cross3(a, Math.abs(a[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0])), e2 = cross3(a, e1);
    const facing = dot3(a, VIEW);
    const items = [];
    // 瓣背后缠绢的小结（看得见背面的时候才露出来）
    {
      const k = sub3(f.c, mul3(a, 0.12 * f.R));
      const kp = ellD(k, a, e1, e2, 0.16 * f.R, 18);
      items.push({ z: D(sub3(f.c, mul3(a, 0.3 * f.R))), draw: () => {
        s.fill(pathOf(kp), SILK);
        s.polys([contour(kp, { w: 0.2, wDark: 0.45, seed: f.seed })], "line", { o: [0.7, 0.5] });
      } });
    }
    for (let k = 0; k < 5; k++) {
      const R = f.R * (1 + (rnd() - 0.5) * 0.12);
      const pa = (f.psi + k * 72 + (rnd() - 0.5) * 6) * DEG;
      const cup = 0.42 * (1 + (rnd() - 0.5) * 0.25);
      const d = add3(mul3(e1, Math.cos(pa)), mul3(e2, Math.sin(pa))), l = add3(mul3(e1, -Math.sin(pa)), mul3(e2, Math.cos(pa)));
      // 烙铁烫出来的弧：顺瓣往外翘、横过瓣也兜一点；瓣尖最外一圈往回压一点
      const lift = (p, q) => R * (cup * (p / R) ** 2 + 0.3 * (q / R) ** 2) - 0.05 * R * smoothstep(0.8 * R, R, p);
      const map = (p, q) => add3(f.c, mul3(d, p), mul3(l, q), mul3(a, lift(p, q)));
      const shape = petalShape(R, rnd);
      const s2raw = shape.map(([p, q]) => P(map(p, q)));
      const s2 = rdpIdx([...s2raw, s2raw[0]], 0.05).map((i) => [...s2raw, s2raw[0]][i]).slice(0, -1);
      // 烫出来的弧让一瓣上亮暗不匀：在瓣上取一圈点，找最亮、最暗的两处，渐变从暗处拉到亮处
      // （罗透光，看得见哪一面都按朝看的人那面算）
      const litAt = (p, q) => {
        const h = 0.01 * R;
        let n = n3(cross3(sub3(map(p + h, q), map(p - h, q)), sub3(map(p, q + h), map(p, q - h))));
        if (dot3(n, VIEW) < 0) n = mul3(n, -1);
        return clamp(0.5 + 0.6 * dot3(n, LIGHT));
      };
      let hi = null, lo = null;
      for (const [p, q] of [[0.3, 0], [0.55, -0.28], [0.55, 0.28], [0.6, 0], [0.82, -0.18], [0.82, 0.18], [0.95, 0]]) {
        const v = litAt(p * R, q * R);
        if (!hi || v > hi.v) hi = { v, p: P(map(p * R, q * R)) };
        if (!lo || v < lo.v) lo = { v, p: P(map(p * R, q * R)) };
      }
      const zc = D(map(0.55 * R, 0));
      // 罗纹：这一瓣剪下来时的经纬，跟瓣成个斜角
      const g = (35 + rnd() * 30) * DEG, gc = Math.cos(g), gs = Math.sin(g);
      const weave = [];
      for (const dir of [0, 1]) {
        for (let u = -R; u <= R; u += 1.0) {
          let run = [];
          for (let v = -R; v <= R; v += 0.8) {
            const gx = dir ? v : u, gy = dir ? u : v;
            const p = gx * gc - gy * gs + 0.55 * R, q = gx * gs + gy * gc;
            if (inside([p, q], shape)) run.push(P(map(p, q)));
            else {
              if (run.length > 1) weave.push(run);
              run = [];
            }
          }
          if (run.length > 1) weave.push(run);
        }
      }
      const crease = [];
      for (let i = 0; i <= 10; i++) crease.push(P(map(0.14 * R + 0.6 * R * (i / 10), 0.02 * R * Math.sin(i * 0.7))));
      items.push({ z: zc, draw: () => {
        const dd = pathOf(s2);
        s.fill(dd, GAUZE);
        const kd = (v) => [alpha("#A29EB4", 0.62 * (1 - v)), alpha("#120E0A", 0.8 * (1 - v))];
        s.lgrad(dd, lo.p, hi.p, [[0, kd(lo.v)], [1, kd(hi.v)]], { m: ["multiply", "normal"] });
        s.lines(weave.map((r) => ({ pts: r, ws: r.map(() => 0.16) })), WEAVE);
        s.lines([{ pts: crease, ws: crease.map((_, i) => 0.12 + 0.12 * Math.sin((i / 10) * Math.PI)) }], GAUZE_EDGE, { o: [0.3, 0.25] });
        s.lines([{ pts: [...s2, s2[0]], ws: [...s2, s2[0]].map(() => 0.26) }], GAUZE_EDGE);
      } });
    }
    // 花心一点胭脂（算在花面朝看的人那一侧，罗瓣不压它）；先垫一层兜着的那一窝的暗
    {
      const c3 = add3(f.c, mul3(a, 0.02 * f.R));
      const ell = ellipseOf(sub3(P(add3(c3, e1)), P(c3)).slice(0, 2), sub3(P(add3(c3, e2)), P(c3)).slice(0, 2));
      const cp = P(c3);
      items.push({ z: D(add3(f.c, mul3(a, 0.5 * f.R))), draw: () => {
        s.rgrad(null, cp, 0.55 * f.R * Math.max(ell.rx, 0.01), [[0, [alpha("#A29EB4", 0.4), alpha("#120E0A", 0.45)]], [0.6, [alpha("#A29EB4", 0.14), alpha("#120E0A", 0.16)]], [1, [alpha("#A29EB4", 0), alpha("#120E0A", 0)]]],
          { scale: [1, clamp(ell.ry / Math.max(ell.rx, 0.01), 0.15, 1)], rot: ell.rot, m: ["multiply", "normal"] });
      } });
      items.push({ z: D(add3(f.c, mul3(a, 0.6 * f.R))), draw: () => {
        s.rgrad(null, cp, 0.3 * f.R * Math.max(ell.rx, 0.01), [[0, [alpha("#D2465F", 0.62), alpha("#E0607A", 0.58)]], [0.55, [alpha("#D2465F", 0.25), alpha("#E0607A", 0.22)]], [1, [alpha("#D2465F", 0), alpha("#E0607A", 0)]]],
          { scale: [1, clamp(ell.ry / Math.max(ell.rx, 0.01), 0.15, 1)], rot: ell.rot });
      } });
    }
    // 蕊：一簇黄丝线从花心往外斜出去，线头打个小结
    for (let j = 0; j < 18; j++) {
      const ph = rnd() * Math.PI * 2, be = (24 + rnd() * 34) * DEG, L = f.R * (0.34 + rnd() * 0.16);
      const dir = add3(mul3(a, Math.cos(be)), mul3(add3(mul3(e1, Math.cos(ph)), mul3(e2, Math.sin(ph))), Math.sin(be)));
      const out = add3(mul3(e1, Math.cos(ph)), mul3(e2, Math.sin(ph)));
      const b0 = add3(f.c, mul3(out, f.R * 0.05 * rnd()), mul3(a, 0.03 * f.R));
      const pts3 = [0, 0.35, 0.7, 1].map((t) => add3(b0, mul3(dir, L * t), mul3(out, L * 0.12 * t * t)));
      const pts = pts3.map(P), tipP = pts[pts.length - 1];
      items.push({ z: D(add3(pts3[2], mul3(a, 0.4 * f.R))), draw: () => {
        s.lines([{ pts, ws: [0.3, 0.26, 0.24, 0.22] }], THREAD);
        s.dots([tipP[0], tipP[1], 0.72], KNOT_D);
        s.dots([tipP[0] - 0.12, tipP[1] - 0.14, 0.5], KNOT);
      } });
    }
    items.sort((p, q) => p.z - q.z);
    for (const it of items) it.draw();
  };
  for (const f of [...flowers].sort((p, q) => D(p.c) - D(q.c))) drawFlower(f);
  for (const [i, w] of wires.entries()) if (w.over) tube(w.pts, w.r, { seed: 5 + i });
  return s;
}

export default () => plate(xiangguoPlum(), "silk-plum");
