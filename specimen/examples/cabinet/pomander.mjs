// 银香丸球。比核桃大一圈，满面刺透的四叶花窗，从中间一道合缝打开，里头填丁香碎。
// 看这几笔：球侧躺，轴朝右前上；每半球两圈花窗，贴赤道一圈大的、近极一圈小的；极上一圈小领、一颗纽、一只环；
// 洞里是深褐的丁香碎，洞的下右内沿受光一道细亮。

import { Scene } from "./lib/scene.mjs";
import { clamp, smoothstep, noise2, rng } from "./lib/geom.mjs";
import { contour, hatch2, line, stipple2 } from "./lib/engrave.mjs";
import { alpha, glow } from "./lib/palette.mjs";
import { plateShadow } from "./lib/shadow.mjs";
import { plate } from "./lib/plate.mjs";

function pathOf(poly) {
  let d = `M${poly[0][0].toFixed(1)} ${poly[0][1].toFixed(1)}`;
  for (let i = 1; i < poly.length; i++) d += `L${poly[i][0].toFixed(1)} ${poly[i][1].toFixed(1)}`;
  return d + "Z";
}
const norm = (v) => {
  const l = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0] / l, v[1] / l, v[2] / l];
};
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const add = (...vs) => vs.reduce((s, v) => [s[0] + v[0], s[1] + v[1], s[2] + v[2]], [0, 0, 0]);
const mul = (v, k) => [v[0] * k, v[1] * k, v[2] * k];
const LIGHT = norm([-0.55, 0.75, 0.62]);

const SILVER = [alpha("#CDC9C2", 1), alpha("#57534D", 1)];
const SILVER_DARK = [alpha("#8E8A84", 1), alpha("#3A3834", 1)];
const HOLE = [alpha("#3A2416", 1), alpha("#160C06", 1)];

function krakowPomander() {
  const s = new Scene({ w: 196, h: 128, ground: 112, name: "pomander" });
  const R = 36;
  const C = [92, s.ground - R];
  // 正交投影：x 往右、y 往上、z 朝看的人
  const P = (v) => [C[0] + v[0], C[1] - v[1]];
  const onS = (u) => P(mul(u, R));
  // 球轴：前极朝右、略上、朝看的人
  const A = norm([0.8, 0.2, 0.56]);
  const E1 = norm(cross(A, [0, 1, 0])); // 赤道上的两根基向量
  const E2 = cross(E1, A);
  const at = (theta, phi) => norm(add(mul(A, Math.cos(theta)), mul(E1, Math.sin(theta) * Math.cos(phi)), mul(E2, Math.sin(theta) * Math.sin(phi))));
  /** 一圈纬线上看得见的那一段：从最背面那一点起算，看得见的部分连成一串，不跨过起点 */
  const visArc = (theta, n, lift = 1, zMin = 0.0) => {
    let phi0 = 0, zLow = 2;
    for (let i = 0; i < 72; i++) {
      const z = at(theta, (i / 72) * Math.PI * 2)[2];
      if (z < zLow) {
        zLow = z;
        phi0 = (i / 72) * Math.PI * 2;
      }
    }
    const runs = [];
    let cur = [];
    for (let i = 0; i <= n; i++) {
      const u = at(theta, phi0 + (i / n) * Math.PI * 2);
      if (u[2] > zMin) cur.push(onS(mul(u, lift)));
      else if (cur.length) {
        runs.push(cur);
        cur = [];
      }
    }
    if (cur.length) runs.push(cur);
    return runs;
  };

  plateShadow(s, { cx: C[0] + 14, y: s.ground - 1, rx: 64, ry: 8, seed: 37 });

  // ── 后极的小环：画在球前面之前，球挡住的那部分自然看不见 ──
  const ring = (pole, dir, rr, th, seed, front) => {
    // 环的中线：在过轴的一个竖平面里；环挂在纽上
    const w = norm(cross(dir, [0, 0, 1]));
    const c0 = add(mul(dir, R + 3 + rr * 0.92), [0, -rr * 0.25, 0]);
    const pts = [];
    for (let i = 0; i <= 48; i++) {
      const t = (i / 48) * Math.PI * 2;
      pts.push(P(add(c0, mul(dir, rr * Math.cos(t)), mul(w, rr * Math.sin(t) * 0.55), [0, 0, rr * Math.sin(t) * 0.4])));
    }
    s.lines([line(pts, { w: th, taper: 0.5, wEnd: th * 0.9 })], SILVER_DARK);
    s.lines([line(pts.slice(4, 22), { w: th * 0.45, taper: 3 })], glow("#FFFFFF", "#E8E4DC", 0.85, 0.6));
    s.lines([line(pts.slice(28, 44), { w: th * 0.32, taper: 3 })], [alpha("#2E2A26", 0.7), alpha("#000000", 0.5)]);
    void pole;
    void seed;
    void front;
    return pts;
  };
  ring(-1, mul(A, -1), 6.5, 2.0, 3, false);

  // ── 球体：银，一层实心底 + 顺着纬线的排线 ──
  const disc = [];
  for (let i = 0; i < 96; i++) {
    const t = (i / 96) * Math.PI * 2;
    disc.push([C[0] + Math.cos(t) * R, C[1] + Math.sin(t) * R]);
  }
  s.fill(pathOf(disc), SILVER);
  // 抛光银：左上一团高光、中间一道暗的反光带、贴边一圈回光
  const shade = (p) => {
    const x = (p[0] - C[0]) / R, y = -(p[1] - C[1]) / R;
    const z = Math.sqrt(Math.max(0, 1 - x * x - y * y));
    const n = [x, y, z];
    const lam = Math.max(0, dot(n, LIGHT));
    const band = Math.exp(-((dot(n, norm([0.3, -0.55, 0.78])) - 0.62) ** 2) / 0.012); // 抛光面映出的一道暗带（右下）
    const rim = smoothstep(0.8, 1, Math.hypot(x, y));
    return clamp(0.5 - 0.5 * lam ** 4 + 0.42 * band - 0.12 * rim + 0.04 * noise2(p[0] * 0.3, p[1] * 0.3, 7));
  };
  // 纬线：绕轴的一圈圈（排线顺着它走）
  const lats = [];
  for (let k = 1; k < 30; k++) for (const run of visArc((k / 30) * Math.PI, 90, 1, 0.02)) if (run.length > 2) lats.push(run);
  const strokeTone = (p) => shade(p);
  const strokeAlongLines = (curves, o) => {
    const out = { day: [], night: [] };
    for (const pts of curves) {
      const ws = pts.map((p) => {
        const t = o.tone(p);
        return t < o.th ? 0 : o.w0 + (o.w1 - o.w0) * ((t - o.th) / (1 - o.th));
      });
      const wsN = pts.map((p) => {
        const t = 1 - o.tone(p);
        return t < o.thN ? 0 : o.w0N + (o.w1N - o.w0N) * ((t - o.thN) / (1 - o.thN));
      });
      const split = (wsArr, bucket) => {
        let cur = [], cw = [];
        wsArr.forEach((w, i) => {
          if (w > 0.03) {
            cur.push(pts[i]);
            cw.push(w);
          } else if (cur.length > 2) {
            bucket.push({ pts: cur, ws: cw });
            cur = [];
            cw = [];
          } else {
            cur = [];
            cw = [];
          }
        });
        if (cur.length > 2) bucket.push({ pts: cur, ws: cw });
      };
      split(ws, out.day);
      split(wsN, out.night);
    }
    return out;
  };
  s.lines2(strokeAlongLines(lats, { tone: strokeTone, th: 0.46, w0: 0.1, w1: 0.55, thN: 0.5, w0N: 0.08, w1N: 0.36 }),
    [alpha("#3A3632", 1), alpha("#3A3632", 1)], [alpha("#ECE8E0", 1), alpha("#ECE8E0", 1)], { oDay: 0.55, oNight: 0.45 });
  // 抛光银的明暗（画在开洞之前：洞把高光切开）
  s.clip(pathOf(disc), () => {
    s.group({ b: 9 }, () => {
      const dk = [];
      for (let i = 0; i < 32; i++) {
        const t = (i / 32) * Math.PI * 2;
        dk.push([C[0] + R * 0.38 + Math.cos(t) * R * 0.42, C[1] + R * 0.42 + Math.sin(t) * R * 0.3]);
      }
      s.fill(pathOf(dk), [alpha("#2E2A26", 0.28), alpha("#000000", 0.35)]);
    });
    s.group({ b: 1.2 }, () => {
      const sp = [];
      for (let i = 0; i < 20; i++) {
        const t = (i / 20) * Math.PI * 2;
        sp.push([C[0] - R * 0.44 + Math.cos(t) * R * 0.07, C[1] - R * 0.47 + Math.sin(t) * R * 0.045]);
      }
      s.fill(pathOf(sp), glow("#FFFFFF", "#FFFFFF", 0.95, 0.7));
    });
    s.group({ b: 7 }, () => {
      const hl = [];
      for (let i = 0; i < 24; i++) {
        const t = (i / 24) * Math.PI * 2;
        hl.push([C[0] - R * 0.36 + Math.cos(t) * R * 0.34, C[1] - R * 0.4 + Math.sin(t) * R * 0.22]);
      }
      s.fill(pathOf(hl), glow("#FFFFFF", "#F4F0E8", 0.7, 0.35));
    });
    // 贴边一圈回光（下右）
    s.group({ b: 2.5 }, () => {
      const rimPts = [];
      for (let i = 0; i <= 30; i++) {
        const t = (-0.15 + (i / 30) * 0.75) * Math.PI;
        rimPts.push([C[0] + Math.cos(t) * (R - 2.2), C[1] + Math.sin(t) * (R - 2.2)]);
      }
      s.lines([line(rimPts, { w: 2.2, taper: 6 })], glow("#FFFFFF", "#CFCAC2", 0.4, 0.25));
    });
  });

  // ── 四叶花窗：每半球两圈 ──
  const r = rng(37);
  const holes = [];
  const quatrefoil = (c, ang, rad) => {
    // 切平面基：沿纬线、沿经线
    const t1 = norm(cross(A, c)), t2 = cross(c, t1);
    // 四片圆叶（叶心离中心 0.5、叶半径 0.4）加中间一块（半径 0.3）：相邻两叶交出朝里的尖
    const circles = [[0, 0, 0.3 * rad]];
    for (let k = 0; k < 4; k++) {
      const a = ang + (k * Math.PI) / 2;
      circles.push([Math.cos(a) * rad * 0.5, Math.sin(a) * rad * 0.5, 0.4 * rad]);
    }
    const pts2 = [];
    for (let i = 0; i < 160; i++) {
      const a = (i / 160) * Math.PI * 2;
      // 并集从中心看是星形的：沿每个方向取最远的那个交点
      let best = 0;
      for (const [lx, ly, lr] of circles) {
        const b = lx * Math.cos(a) + ly * Math.sin(a);
        const cc = lx * lx + ly * ly - lr * lr;
        const disc2 = b * b - cc;
        if (disc2 >= 0) best = Math.max(best, b + Math.sqrt(disc2));
      }
      pts2.push([Math.cos(a) * best, Math.sin(a) * best]);
    }
    const frame = [];
    for (let i = 0; i < 48; i++) {
      const a = (i / 48) * Math.PI * 2;
      frame.push([Math.cos(a) * rad * 1.02, Math.sin(a) * rad * 1.02]);
    }
    const lift = (xy) => xy.map(([x, y]) => norm(add(c, mul(t1, x), mul(t2, y))));
    return { hole: lift(pts2), frame: lift(frame) };
  };
  // 满面镂空：每半球三圈，窗心间距约 0.4 弧度（窗外框半径 0.17 上下，框与框之间留一道银条）
  const rows = [
    { theta: 1.27, n: 13, rad: 0.17, off: 0 }, // 贴赤道（离极 73°）
    { theta: 0.86, n: 10, rad: 0.165, off: 0.5 }, // 中间一圈（离极 49°）
    { theta: 0.44, n: 6, rad: 0.14, off: 0.25 }, // 近极（离极 25°）
  ];
  for (const hemi of [1, -1]) {
    for (const row of rows) {
      for (let k = 0; k < row.n; k++) {
        const th = hemi > 0 ? row.theta : Math.PI - row.theta;
        const ph = ((k + row.off) / row.n) * Math.PI * 2 + (hemi < 0 ? Math.PI / row.n : 0);
        const c = at(th, ph);
        if (c[2] < 0.12) continue;
        const q = quatrefoil(c, 0, row.rad);
        if (q.frame.some((u) => u[2] < 0.02)) continue;
        holes.push({ c, poly: q.hole.map(onS), frame: q.frame.map(onS), face: c[2] });
      }
    }
  }
  // 洞：深褐的腔，丁香碎
  for (const h of holes) s.fill(pathOf(h.poly), HOLE);
  for (const h of holes) {
    s.clip(pathOf(h.poly), () => {
      // 丁香碎：褐的小颗粒，越朝着看的人越看得清
      const dots = [];
      const b = h.poly.reduce((m, p) => [Math.min(m[0], p[0]), Math.min(m[1], p[1]), Math.max(m[2], p[0]), Math.max(m[3], p[1])], [1e9, 1e9, -1e9, -1e9]);
      for (let i = 0; i < 14; i++) {
        const x = b[0] + r() * (b[2] - b[0]), y = b[1] + r() * (b[3] - b[1]);
        dots.push(x, y, 0.25 + r() * 0.4 * h.face);
      }
      s.dots(dots, [alpha("#8A5630", 0.5), alpha("#5A3418", 0.55)]);
      // 洞的上左内沿落影（壁挡住光）
      const ctr = h.poly.reduce((m, p) => [m[0] + p[0] / h.poly.length, m[1] + p[1] / h.poly.length], [0, 0]);
      s.group({ b: 0.8 }, () => s.fill(pathOf(h.poly.map(([x, y]) => [ctr[0] + (x - ctr[0]) * 1.05 - 1.1, ctr[1] + (y - ctr[1]) * 1.05 - 1.1])), [alpha("#000000", 0.35), alpha("#000000", 0.4)]));
      // 洞的下右内沿：银片的切口受光（按方位角连续取一段）
      const lip = h.poly
        .map(([x, y]) => ({ p: [x - 0.35, y - 0.4], a: Math.atan2(y - ctr[1], x - ctr[0]) }))
        .filter((q) => q.a > 0.05 && q.a < 1.6)
        .sort((m, n) => m.a - n.a)
        .map((q) => q.p);
      if (lip.length > 2) s.lines([line(lip, { w: 0.5, taper: 2 })], glow("#FFFFFF", "#DCD6CC", 0.65, 0.5));
    });
  }
  // 洞的边：一道细刻线；外面一圈凸起的小圆框（左上受光、右下背光）
  for (const h of holes) {
    s.polys([contour(h.poly, { w: 0.22, wDark: 0.5, seed: 5 })], [alpha("#2A2622", 1), alpha("#2A2622", 1)], { v: "d", o: 0.7 });
    s.polys([contour(h.poly, { w: 0.14, wDark: 0.4, seed: 5, flip: true })], "line", { v: "n", o: 0.55 });
    s.polys([contour(h.frame, { w: 0.18, wDark: 0.55, seed: 6 })], [alpha("#3A3632", 1), alpha("#3A3632", 1)], { v: "d", o: 0.55 });
    const fc = h.frame.reduce((m, p) => [m[0] + p[0] / h.frame.length, m[1] + p[1] / h.frame.length], [0, 0]);
    const lit = h.frame
      .map((p) => ({ p, a: Math.atan2(p[1] - fc[1], p[0] - fc[0]) }))
      .filter((q) => q.a < -1.6 || q.a > 2.9)
      .sort((m, n) => ((m.a + Math.PI * 2) % (Math.PI * 2)) - ((n.a + Math.PI * 2) % (Math.PI * 2)))
      .map((q) => q.p);
    if (lit.length > 2) s.lines([line(lit, { w: 0.45, taper: 2 })], glow("#FFFFFF", "#F0ECE4", 0.7, 0.55));
  }
  // 花窗之间的小点：每两扇窗之间一粒錾出的珠
  const beads = [];
  for (const hemi of [1, -1]) {
    for (const [th0, n0] of [[1.07, 13], [0.65, 8]]) {
      for (let k = 0; k < n0; k++) {
        const th = hemi > 0 ? th0 : Math.PI - th0;
        const u = at(th, ((k + 0.25) / n0) * Math.PI * 2 + (hemi < 0 ? Math.PI / n0 : 0));
        if (u[2] > 0.15) beads.push(...onS(u), 0.5 * (0.5 + 0.5 * u[2]));
      }
    }
  }
  s.dots(beads, [alpha("#4A4642", 0.8), alpha("#F0ECE4", 0.6)]);

  // ── 赤道合缝：一道凸起的银边，两条细线夹着一排小珠；下沿一节铰链 ──
  const eqPts = (lift) => {
    const out = [];
    for (let i = 0; i <= 140; i++) {
      const u = at(Math.PI / 2, (i / 140) * Math.PI * 2);
      if (u[2] > 0) out.push(onS(mul(u, lift)));
      else if (out.length) out.push(null);
    }
    const runs = [];
    let cur = [];
    for (const p of out) {
      if (p) cur.push(p);
      else if (cur.length) {
        runs.push(cur);
        cur = [];
      }
    }
    if (cur.length) runs.push(cur);
    return runs.sort((a, b) => b.length - a.length)[0];
  };
  const eqA = visArc(Math.PI / 2, 160, 1.0)[0] ?? [];
  const ePlus = visArc(Math.PI / 2 - 0.045, 160, 1.015)[0] ?? [];
  const eMinus = visArc(Math.PI / 2 + 0.045, 160, 1.015)[0] ?? [];
  void eqPts;
  if (ePlus.length > 3) {
    const band = [...ePlus, ...eMinus.slice().reverse()];
    s.fill(pathOf(band), [alpha("#E6E2DA", 1), alpha("#6A665E", 1)]);
    s.lines([line(ePlus, { w: 0.4, taper: 4 })], [alpha("#3A3632", 0.8), alpha("#F0ECE4", 0.55)]);
    s.lines([line(eMinus, { w: 0.45, taper: 4 })], [alpha("#2E2A26", 0.85), alpha("#F0ECE4", 0.4)]);
    const eqBeads = [];
    for (let i = 3; i < eqA.length - 3; i += 4) eqBeads.push(eqA[i][0], eqA[i][1], 0.42);
    s.dots(eqBeads, [alpha("#4A4642", 0.75), alpha("#F4F0E8", 0.55)]);
  }
  // 铰链：赤道最下面那一点（朝下、朝看的人）一节小圆筒
  {
    let best = null;
    for (let i = 0; i < 140; i++) {
      const u = at(Math.PI / 2, (i / 140) * Math.PI * 2);
      if (u[2] > 0.25 && (!best || u[1] < best[1])) best = u;
    }
    if (best) {
      const hc = onS(mul(best, 1.04));
      const kn = [];
      for (let i = 0; i < 20; i++) {
        const t = (i / 20) * Math.PI * 2;
        kn.push([hc[0] + Math.cos(t) * 3.4, hc[1] + Math.sin(t) * 1.9]);
      }
      s.fill(pathOf(kn), [alpha("#BEB9B0", 1), alpha("#4E4A44", 1)]);
      s.lines([line([[hc[0] - 3.2, hc[1] - 0.4], [hc[0] + 3.2, hc[1] - 0.4]], { w: 0.4, taper: 1 })], [alpha("#2E2A26", 0.8), alpha("#F0ECE4", 0.5)]);
      s.dots([hc[0] - 1.2, hc[1] - 0.9, 0.45], glow("#FFFFFF", "#E8E4DC", 0.8, 0.6));
    }
  }

  // ── 前极：一圈小圆领、一颗纽、一只大环 ──
  const collar = [];
  for (let i = 0; i < 40; i++) collar.push(onS(mul(at(0.17, (i / 40) * Math.PI * 2), 1.01)));
  s.fill(pathOf(collar), [alpha("#E2DED6", 1), alpha("#625E58", 1)]);
  s.polys([contour(collar, { w: 0.35, wDark: 0.8, seed: 9 })], [alpha("#2E2A26", 1), alpha("#2E2A26", 1)], { v: "d", o: 0.8 });
  s.polys([contour(collar, { w: 0.2, wDark: 0.5, seed: 9, flip: true })], "line", { v: "n", o: 0.6 });
  const knob = P(mul(A, R + 3.2));
  const kb = [];
  for (let i = 0; i < 24; i++) {
    const t = (i / 24) * Math.PI * 2;
    kb.push([knob[0] + Math.cos(t) * 3.6, knob[1] + Math.sin(t) * 3.2]);
  }
  ring(1, A, 9.5, 2.3, 5, true);
  s.fill(pathOf(kb), [alpha("#CFCAC2", 1), alpha("#57534D", 1)]);
  s.polys([contour(kb, { w: 0.35, wDark: 0.8, seed: 11 })], [alpha("#2E2A26", 1), alpha("#2E2A26", 1)], { v: "d", o: 0.8 });
  s.dots([knob[0] - 1.2, knob[1] - 1.2, 0.9], glow("#FFFFFF", "#ECE8E0", 0.9, 0.6));

  // ── 轮廓 ──
  s.contour2({ day: contour(disc, { w: 0.45, wDark: 1.1, seed: 41 }), night: contour(disc, { w: 0.22, wDark: 0.6, seed: 41, flip: true }) }, "line", "line", { oDay: 0.82, oNight: 0.7 });
  void hatch2;
  void stipple2;
  return s;
}

export default () => plate(krakowPomander(), "pomander");
