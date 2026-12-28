// 刻线：照铜版画的笔法排线 —— 一组平行（或顺着形体弯过去）的线，暗处线粗、亮处线细直到断开，线头线尾收尖；
// 再暗的地方叠第二组交叉线；粉、泥、石头的颗粒用点刻。明暗由 tone(点) 给，0 = 最亮（留白），1 = 最暗。

import {
  add, bounds, clamp, clipPolyline, deg, dist, edgeDist, inside, mul, noise1, noise2, norm, outline, perp, rng,
  smoothstep, strokeOutline,
} from "./geom.mjs";

/** 明暗 → 线宽：低于 th 留白；之上从 w0 涨到 w1 */
export function toneWidth(t, { w0 = 0.18, w1 = 1.1, th = 0.12, gamma = 1 } = {}) {
  const x = clamp((t - th) / (1 - th));
  if (x <= 0) return 0;
  return w0 + (w1 - w0) * Math.pow(x, gamma);
}

/**
 * 排线。返回轮廓多边形的数组（一条线一个多边形），给 Scene.polys 一次填掉。
 *  region  区域（一个环或几个环，奇偶规则）
 *  angle   线的走向（度）
 *  gap     线距
 *  tone    (p) => 0..1
 *  warp    (p, k, s) => p，把直线掰弯（k 第几条线，s 沿线的位置）
 *  w0/w1/th/gamma  见 toneWidth
 *  taper   线头线尾收尖的长度
 *  minLen  短于这个的碎线丢掉
 *  wobble  沿线的微小起伏（手刻的抖）
 *  breakAt 噪声断线：>0 时按噪声把亮部的线打断成一截一截
 */
export function hatch(o) {
  const {
    region, angle = 0, gap = 2, tone = () => 0.5, warp = null, w0 = 0.18, w1 = 1.1, th = 0.12, gamma = 1,
    taper = 3, minLen = 2.5, wobble = 0.25, step = 0.7, seed = 7, phase = 0.5, jitter = 0.15, test = null,
    wJit = 0.12,
  } = o;
  const b = bounds(region);
  const c = [b.cx, b.cy];
  const R = Math.hypot(b.w, b.h) / 2 + gap * 2 + (o.extra || 0);
  const a = deg(angle);
  const d = [Math.cos(a), Math.sin(a)];
  const n = perp(d);
  const out = [];
  const isIn = test || ((p) => inside(p, region));
  let k = 0;
  for (let off = -R + gap * phase; off <= R; off += gap, k++) {
    const lineOff = off + gap * jitter * noise1(k * 0.61, seed);
    const pts = [];
    for (let s = -R; s <= R; s += step) {
      let p = add(add(c, mul(n, lineOff)), mul(d, s));
      if (wobble) p = add(p, mul(n, wobble * noise2(s * 0.06, k * 0.9, seed + 3)));
      if (warp) p = warp(p, k, s);
      pts.push(p);
    }
    for (const run of clipPolyline(pts, region, isIn)) {
      const ws = run.map((p) => {
        const w = toneWidth(tone(p), { w0, w1, th, gamma });
        return w > 0 ? w * (1 + wJit * noise2(p[0] * 0.09, p[1] * 0.09, seed + k)) : 0;
      });
      // 宽为 0 的点把一条线切成几截
      let s0 = -1;
      for (let i = 0; i <= run.length; i++) {
        const on = i < run.length && ws[i] > 0.04;
        if (on && s0 < 0) s0 = i;
        if (!on && s0 >= 0) {
          emit(run.slice(s0, i), ws.slice(s0, i));
          s0 = -1;
        }
      }
    }
  }
  function emit(pts, ws) {
    if (pts.length < 2) return;
    let L = 0;
    const acc = [0];
    for (let i = 1; i < pts.length; i++) {
      L += dist(pts[i - 1], pts[i]);
      acc.push(L);
    }
    if (L < minLen) return;
    const tw = ws.map((w, i) => w * smoothstep(0, taper, acc[i]) * smoothstep(0, taper, L - acc[i]) * 0.92 + w * 0.08);
    out.push({ pts, ws: tw });
  }
  return out;
}

/**
 * 昼夜两套排线。昼：暗处线粗（黑线刻在白纸上）；夜：白线刻 —— 亮处线粗、暗处留黑。
 * night 里可以改 th / w0 / w1 / gamma / gap / angle；夜的明暗缺省是 1 − 昼的明暗。
 * night: false = 夜里不刻这一组（交叉线那种只为压暗的）。
 */
export function hatch2(o, night = {}) {
  const day = hatch(o);
  if (night === false) return { day, night: [] };
  const nt = night.tone || ((p) => 1 - o.tone(p));
  return { day, night: hatch({ ...o, th: 0.3, ...night, tone: nt }) };
}

export function strokeAlong2(curves, o, night = {}) {
  const day = strokeAlong(curves, o);
  if (night === false) return { day, night: [] };
  const t = o.tone || (() => 0.6);
  const nt = night.tone || ((p) => 1 - t(p));
  return { day, night: strokeAlong(curves, { ...o, th: 0.3, ...night, tone: nt }) };
}

/** 顺着一组给定的曲线刻（等高线、纹理线）：每条曲线按 tone 定粗细 */
export function strokeAlong(curves, { tone = () => 0.6, w0 = 0.2, w1 = 1, th = 0.05, gamma = 1, taper = 3, minLen = 2, seed = 5, wJit = 0.15 } = {}) {
  const out = [];
  curves.forEach((pts, k) => {
    const ws = pts.map((p) => {
      const w = toneWidth(tone(p), { w0, w1, th, gamma });
      return w > 0 ? w * (1 + wJit * noise2(p[0] * 0.08, p[1] * 0.08, seed + k)) : 0;
    });
    let s0 = -1;
    for (let i = 0; i <= pts.length; i++) {
      const on = i < pts.length && ws[i] > 0.04;
      if (on && s0 < 0) s0 = i;
      if (!on && s0 >= 0) {
        const seg = pts.slice(s0, i), sw = ws.slice(s0, i);
        let L = 0;
        const acc = [0];
        for (let j = 1; j < seg.length; j++) {
          L += dist(seg[j - 1], seg[j]);
          acc.push(L);
        }
        if (L >= minLen && seg.length > 1) {
          const tw = sw.map((w, j) => w * (0.15 + 0.85 * smoothstep(0, taper, acc[j]) * smoothstep(0, taper, L - acc[j])));
          out.push({ pts: seg, ws: tw });
        }
        s0 = -1;
      }
    }
  });
  return out;
}

/** 闭合轮廓线：背光一侧加粗（光从 light 方向来），返回两个反向的环（非零规则填成一圈带子） */
export function contour(poly, { w = 0.9, wDark = 1.6, light = [-0.6, -0.8], seed = 11, jit = 0.18, flip = false } = {}) {
  const n = poly.length;
  const L = norm(flip ? [-light[0], -light[1]] : light);
  // 判断环的走向：面积为正（y 朝下时顺时针）时外法线是 perp 取反
  let area = 0;
  for (let i = 0, j = n - 1; i < n; j = i++) area += poly[j][0] * poly[i][1] - poly[i][0] * poly[j][1];
  const sgn = area > 0 ? -1 : 1;
  const outer = [], inner = [];
  for (let i = 0; i < n; i++) {
    const a = poly[(i - 1 + n) % n], b = poly[(i + 1) % n];
    const t = norm([b[0] - a[0], b[1] - a[1]]);
    const nr = mul(perp(t), sgn); // 外法线
    const facing = clamp(0.5 - 0.5 * (nr[0] * L[0] + nr[1] * L[1])); // 0 = 朝光，1 = 背光
    const ww = (w + (wDark - w) * smoothstep(0.35, 0.95, facing)) * (1 + jit * noise1(i * 0.21, seed));
    outer.push(add(poly[i], mul(nr, ww * 0.5)));
    inner.push(add(poly[i], mul(nr, -ww * 0.5)));
  }
  return [outer, inner.reverse()];
}

/** 开放折线描一笔（两头收尖） */
export function line(pts, { w = 0.8, taper = 3, seed = 3, jit = 0.15, wEnd = 0.1 } = {}) {
  let L = 0;
  const acc = [0];
  for (let i = 1; i < pts.length; i++) {
    L += dist(pts[i - 1], pts[i]);
    acc.push(L);
  }
  const ws = pts.map((p, i) => {
    const e = Math.min(smoothstep(0, taper, acc[i]), smoothstep(0, taper, L - acc[i]));
    return Math.max(wEnd, w * e) * (1 + jit * noise1(i * 0.3, seed));
  });
  return { pts, ws };
}

/** 点刻：抖动网格上按明暗取舍、按明暗定大小，返回 [x, y, r, ...] */
export function stipple({ region, tone = () => 0.5, gap = 2, rMin = 0.18, rMax = 0.6, th = 0.08, gamma = 1, seed = 13, jitter = 0.9, test = null }) {
  const b = bounds(region);
  const r = rng(seed);
  const out = [];
  const isIn = test || ((p) => inside(p, region));
  for (let y = b.y0; y <= b.y1; y += gap) {
    for (let x = b.x0; x <= b.x1; x += gap) {
      const p = [x + (r() - 0.5) * gap * jitter, y + (r() - 0.5) * gap * jitter];
      if (!isIn(p)) continue;
      const t = tone(p);
      const q = clamp((t - th) / (1 - th));
      if (q <= 0 || r() > Math.pow(q, gamma)) continue;
      out.push(p[0], p[1], rMin + (rMax - rMin) * q * (0.7 + 0.3 * r()));
    }
  }
  return out;
}

/** 昼夜两套点刻：昼按暗处密、深色点；夜按亮处密、浅色点 */
export function stipple2(o, night = {}) {
  const day = stipple(o);
  if (night === false) return { day, night: [] };
  const t = o.tone || (() => 0.5);
  const nt = night.tone || ((p) => 1 - t(p));
  return { day, night: stipple({ ...o, th: 0.35, ...night, tone: nt }) };
}

// ── 明暗 ───────────────────────────────────────────────────────────────────

const LIGHT = norm3([-0.55, -0.75, 0.62]);

export function norm3(v) {
  const l = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0] / l, v[1] / l, v[2] / l];
}

/**
 * 鼓起来的一团（泥、蜡、石子）的明暗：离边越远越高，圆弧剖面；法线由高度的梯度来，跟光做点积。
 *  depth  从边到顶的水平距离（越小越扁平、越大越圆）
 *  height 鼓起的高度比例
 *  ambient / amp  把 1 − 亮度 映到 tone
 */
export function domeTone(poly, { depth = 30, height = 1, light = LIGHT, ambient = 0.08, amp = 0.95, rim = 0.12, flat = 0 } = {}) {
  const Lt = norm3(light);
  const h = (p) => {
    const d = Math.min(1, edgeDist(p, poly) / depth);
    const prof = Math.sqrt(1 - (1 - d) * (1 - d));
    return prof * depth * height * (1 - flat) + d * depth * height * flat;
  };
  return (p) => {
    const e = 1.2;
    const gx = (h([p[0] + e, p[1]]) - h([p[0] - e, p[1]])) / (2 * e);
    const gy = (h([p[0], p[1] + e]) - h([p[0], p[1] - e])) / (2 * e);
    const nn = norm3([-gx, -gy, 1]);
    const lam = Math.max(0, nn[0] * Lt[0] + nn[1] * Lt[1] + nn[2] * Lt[2]);
    // 边缘一圈回光（反光）略亮一点，铜版里常见
    const ed = edgeDist(p, poly);
    const back = rim * (1 - smoothstep(0, 3.5, ed));
    return clamp(ambient + amp * (1 - lam) - back);
  };
}

/** 平面（刻面）的明暗：给法线就是一个常数 */
export function facetTone(normal, { light = LIGHT, ambient = 0.06, amp = 1 } = {}) {
  const Lt = norm3(light);
  const nn = norm3(normal);
  const lam = Math.max(0, nn[0] * Lt[0] + nn[1] * Lt[1] + nn[2] * Lt[2]);
  return clamp(ambient + amp * (1 - lam));
}

/** 沿一个方向的线性渐变 */
export function rampTone(a, b, t0, t1) {
  const ab = [b[0] - a[0], b[1] - a[1]];
  const L2 = ab[0] * ab[0] + ab[1] * ab[1] || 1;
  return (p) => {
    const t = clamp(((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / L2);
    return t0 + (t1 - t0) * t;
  };
}

/** 几个 tone 函数叠：add / max / mul */
export const toneAdd = (...fs) => (p) => clamp(fs.reduce((s, f) => s + f(p), 0));
export const toneMax = (...fs) => (p) => Math.max(...fs.map((f) => f(p)));
export const toneMul = (f, k) => (p) => clamp(f(p) * k);
export const toneOff = (f, k) => (p) => clamp(f(p) + k);
/** 圆斑：中心 c 半径 r 内加 k（负数就是提亮） */
export const toneSpot = (c, r, k) => (p) => k * (1 - smoothstep(0, r, Math.hypot(p[0] - c[0], p[1] - c[1])));
/** 噪声扰动 */
export const toneNoise = (f, amt, sc = 0.05, seed = 1) => (p) => clamp(f(p) + amt * noise2(p[0] * sc, p[1] * sc, seed));
