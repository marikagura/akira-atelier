// 几何底子：点、贝塞尔、Catmull-Rom、多边形内外与裁切、变宽笔画的外轮廓、化简。
// 点一律写成 [x, y]，y 朝下，跟 SVG 一致。

export const add = (a, b) => [a[0] + b[0], a[1] + b[1]];
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
export const mul = (a, k) => [a[0] * k, a[1] * k];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1];
export const cross = (a, b) => a[0] * b[1] - a[1] * b[0];
export const len = (a) => Math.hypot(a[0], a[1]);
export const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
export const norm = (a) => {
  const l = Math.hypot(a[0], a[1]) || 1;
  return [a[0] / l, a[1] / l];
};
export const perp = (a) => [-a[1], a[0]];
export const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
export const mix = (a, b, t) => a + (b - a) * t;
export const clamp = (x, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, x));
export const smoothstep = (e0, e1, x) => {
  const t = clamp((x - e0) / (e1 - e0));
  return t * t * (3 - 2 * t);
};
export const deg = (d) => (d * Math.PI) / 180;

export function rot(p, ang, c = [0, 0]) {
  const s = Math.sin(ang), k = Math.cos(ang);
  const x = p[0] - c[0], y = p[1] - c[1];
  return [c[0] + x * k - y * s, c[1] + x * s + y * k];
}

/** mulberry32：同一个种子永远同一串数（重跑生成器画稿不变） */
export function rng(seed) {
  let a = (seed >>> 0) || 1;
  const next = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  next.range = (lo, hi) => lo + (hi - lo) * next();
  next.pick = (arr) => arr[Math.floor(next() * arr.length)];
  next.gauss = () => {
    const u = Math.max(1e-9, next()), v = next();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
  };
  return next;
}

function hash2(ix, iy, seed) {
  let h = (ix * 374761393 + iy * 668265263 + seed * 1442695041) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

/** 平滑值噪声，输出 [-1, 1] */
export function noise2(x, y, seed = 1) {
  const ix = Math.floor(x), iy = Math.floor(y);
  const fx = x - ix, fy = y - iy;
  const u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
  const a = hash2(ix, iy, seed), b = hash2(ix + 1, iy, seed);
  const c = hash2(ix, iy + 1, seed), d = hash2(ix + 1, iy + 1, seed);
  return (mix(mix(a, b, u), mix(c, d, u), v)) * 2 - 1;
}

export function noise1(x, seed = 1) {
  return noise2(x, 0.5, seed);
}

/** 叠几层噪声（fbm） */
export function fbm(x, y, seed = 1, oct = 3) {
  let s = 0, a = 0.5, f = 1, n = 0;
  for (let i = 0; i < oct; i++) {
    s += a * noise2(x * f, y * f, seed + i * 17);
    n += a;
    a *= 0.5;
    f *= 2.03;
  }
  return s / n;
}

// ── 贝塞尔 ───────────────────────────────────────────────────────────────

export function cubicAt(p0, p1, p2, p3, t) {
  const u = 1 - t;
  const a = u * u * u, b = 3 * u * u * t, c = 3 * u * t * t, d = t * t * t;
  return [a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]];
}

export function flattenCubic(p0, p1, p2, p3, step = 1) {
  const est = dist(p0, p1) + dist(p1, p2) + dist(p2, p3);
  const n = Math.max(2, Math.ceil(est / step));
  const out = [];
  for (let i = 0; i <= n; i++) out.push(cubicAt(p0, p1, p2, p3, i / n));
  return out;
}

/** Catmull-Rom 过点曲线 → 三次贝塞尔段 [p0, c1, c2, p3]。tension 1 = 标准，越小越紧 */
export function crSegments(pts, closed = true, tension = 1) {
  const n = pts.length;
  const segs = [];
  const get = (i) => {
    if (closed) return pts[(i + n) % n];
    return pts[Math.max(0, Math.min(n - 1, i))];
  };
  const last = closed ? n : n - 1;
  for (let i = 0; i < last; i++) {
    const p0 = get(i - 1), p1 = get(i), p2 = get(i + 1), p3 = get(i + 2);
    const k = tension / 6;
    const c1 = [p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k];
    const c2 = [p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k];
    segs.push([p1, c1, c2, p2]);
  }
  return segs;
}

export function segsFlatten(segs, step = 1) {
  const out = [];
  segs.forEach((s, i) => {
    const pts = flattenCubic(s[0], s[1], s[2], s[3], step);
    if (i > 0) pts.shift();
    out.push(...pts);
  });
  return out;
}

// ── 数字与路径串 ───────────────────────────────────────────────────────────

export function f1(n) {
  const r = Math.round(n * 10) / 10;
  return (Object.is(r, -0) ? 0 : r).toString();
}
export function f2(n) {
  const r = Math.round(n * 100) / 100;
  return (Object.is(r, -0) ? 0 : r).toString();
}

export function segsD(segs, closed = true) {
  if (!segs.length) return "";
  let d = `M${f1(segs[0][0][0])} ${f1(segs[0][0][1])}`;
  for (const s of segs) d += `C${f1(s[1][0])} ${f1(s[1][1])} ${f1(s[2][0])} ${f1(s[2][1])} ${f1(s[3][0])} ${f1(s[3][1])}`;
  return closed ? d + "Z" : d;
}

export function polyD(points, closed = true) {
  if (!points.length) return "";
  let d = `M${f1(points[0][0])} ${f1(points[0][1])}L`;
  d += points.slice(1).map((p) => `${f1(p[0])} ${f1(p[1])}`).join(" ");
  return closed ? d + "Z" : d;
}

/** 平滑闭合形 → { d, poly }：d 是曲线串，poly 是展平的多边形（算内外、排线用） */
export function smoothShape(pts, tension = 1, step = 0.8) {
  const segs = crSegments(pts, true, tension);
  return { d: segsD(segs, true), poly: segsFlatten(segs, step), segs };
}

export function smoothOpen(pts, tension = 1, step = 0.8) {
  const segs = crSegments(pts, false, tension);
  return { d: segsD(segs, false), poly: segsFlatten(segs, step), segs };
}

// ── 多边形 ────────────────────────────────────────────────────────────────

/** rings: 一个环 [[x,y]...] 或多个环 [[[x,y]...], ...]（奇偶规则，环可以当洞） */
export function asRings(poly) {
  if (!poly.length) return [];
  return Array.isArray(poly[0][0]) ? poly : [poly];
}

export function bounds(poly) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const ring of asRings(poly)) for (const [x, y] of ring) {
    if (x < x0) x0 = x;
    if (y < y0) y0 = y;
    if (x > x1) x1 = x;
    if (y > y1) y1 = y;
  }
  return { x0, y0, x1, y1, w: x1 - x0, h: y1 - y0, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2 };
}

export function inside(pt, poly) {
  let c = false;
  const [x, y] = pt;
  for (const ring of asRings(poly)) {
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [xi, yi] = ring[i], [xj, yj] = ring[j];
      if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
    }
  }
  return c;
}

function segDist(p, a, b) {
  const ab = sub(b, a), ap = sub(p, a);
  const t = clamp(dot(ap, ab) / (dot(ab, ab) || 1));
  return dist(p, add(a, mul(ab, t)));
}

/** 到边的最近距离（不分内外） */
export function edgeDist(pt, poly) {
  let m = Infinity;
  for (const ring of asRings(poly)) {
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const d = segDist(pt, ring[j], ring[i]);
      if (d < m) m = d;
    }
  }
  return m;
}

export function polyArea(ring) {
  let a = 0;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) a += ring[j][0] * ring[i][1] - ring[i][0] * ring[j][1];
  return a / 2;
}

export function centroid(ring) {
  let x = 0, y = 0;
  for (const p of ring) {
    x += p[0];
    y += p[1];
  }
  return [x / ring.length, y / ring.length];
}

export function polylineLength(pts) {
  let l = 0;
  for (let i = 1; i < pts.length; i++) l += dist(pts[i - 1], pts[i]);
  return l;
}

/** 按弧长等距重采样 */
export function resample(pts, step) {
  if (pts.length < 2) return pts.slice();
  const out = [pts[0]];
  let carry = 0;
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i];
    const L = dist(a, b);
    let t = step - carry;
    while (t <= L) {
      out.push(lerp(a, b, t / L));
      t += step;
    }
    carry = L - (t - step);
  }
  const last = pts[pts.length - 1];
  if (dist(out[out.length - 1], last) > step * 0.25) out.push(last);
  return out;
}

/** 折线按区域裁成在里面的几段（端点用二分逼到边上） */
export function clipPolyline(pts, poly, test = null) {
  const isIn = test || ((p) => inside(p, poly));
  const runs = [];
  let cur = null;
  let prevIn = false, prev = null;
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i];
    const pin = isIn(p);
    if (i === 0) {
      if (pin) cur = [p];
    } else if (pin !== prevIn) {
      let a = prev, b = p;
      for (let k = 0; k < 8; k++) {
        const m = lerp(a, b, 0.5);
        if (isIn(m) === prevIn) a = m;
        else b = m;
      }
      const edge = lerp(a, b, 0.5);
      if (pin) cur = [edge, p];
      else {
        cur.push(edge);
        runs.push(cur);
        cur = null;
      }
    } else if (pin) cur.push(p);
    prevIn = pin;
    prev = p;
  }
  if (cur && cur.length > 1) runs.push(cur);
  return runs;
}

/** Ramer–Douglas–Peucker（带宽度的点一起化简：idx 里留下的索引） */
export function rdpIdx(pts, eps) {
  const keep = new Uint8Array(pts.length);
  keep[0] = 1;
  keep[pts.length - 1] = 1;
  const stack = [[0, pts.length - 1]];
  while (stack.length) {
    const [s, e] = stack.pop();
    let md = -1, mi = -1;
    for (let i = s + 1; i < e; i++) {
      const d = segDist(pts[i], pts[s], pts[e]);
      if (d > md) {
        md = d;
        mi = i;
      }
    }
    if (md > eps && mi > 0) {
      keep[mi] = 1;
      stack.push([s, mi], [mi, e]);
    }
  }
  const idx = [];
  for (let i = 0; i < pts.length; i++) if (keep[i]) idx.push(i);
  return idx;
}

/** 变宽笔画的外轮廓：左边一路过去、右边一路回来 */
export function outline(pts, widths) {
  const n = pts.length;
  if (n < 2) return null;
  const L = [], R = [];
  for (let i = 0; i < n; i++) {
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)];
    const t = norm(sub(b, a));
    const nrm = perp(t);
    const h = widths[i] / 2;
    L.push(add(pts[i], mul(nrm, h)));
    R.push(sub(pts[i], mul(nrm, h)));
  }
  return L.concat(R.reverse());
}

/** 变宽笔画 → 轮廓多边形；宽度和走向变化小的点化掉 */
export function strokeOutline(pts, widths, eps = 0.12) {
  if (pts.length < 2) return null;
  const idx = rdpIdx(pts, eps);
  // 走向化掉的点里，宽度偏离直线插值的再补回来（笔画的粗细起伏不能被化平）
  const outP = [], outW = [];
  for (let k = 0; k < idx.length; k++) {
    const i = idx[k];
    outP.push(pts[i]);
    outW.push(widths[i]);
    if (k < idx.length - 1) {
      const j = idx[k + 1];
      for (let m = i + 1; m < j; m++) {
        const t = (m - i) / (j - i);
        const wl = widths[i] + (widths[j] - widths[i]) * t;
        if (Math.abs(widths[m] - wl) > 0.06) {
          outP.push(pts[m]);
          outW.push(widths[m]);
        }
      }
    }
  }
  return outline(outP, outW);
}

export function ellipsePts(cx, cy, rx, ry, n = 48, a0 = 0, a1 = Math.PI * 2, rotA = 0) {
  const out = [];
  const closed = Math.abs(a1 - a0 - Math.PI * 2) < 1e-6;
  const m = closed ? n : n + 1;
  for (let i = 0; i < m; i++) {
    const t = a0 + ((a1 - a0) * i) / n;
    const p = [cx + rx * Math.cos(t), cy + ry * Math.sin(t)];
    out.push(rotA ? rot(p, rotA, [cx, cy]) : p);
  }
  return out;
}

/** 用四段三次贝塞尔写一个椭圆（路径串更短） */
export function ellipseD(cx, cy, rx, ry) {
  const k = 0.5522847498;
  const ox = rx * k, oy = ry * k;
  return `M${f1(cx - rx)} ${f1(cy)}C${f1(cx - rx)} ${f1(cy - oy)} ${f1(cx - ox)} ${f1(cy - ry)} ${f1(cx)} ${f1(cy - ry)}` +
    `C${f1(cx + ox)} ${f1(cy - ry)} ${f1(cx + rx)} ${f1(cy - oy)} ${f1(cx + rx)} ${f1(cy)}` +
    `C${f1(cx + rx)} ${f1(cy + oy)} ${f1(cx + ox)} ${f1(cy + ry)} ${f1(cx)} ${f1(cy + ry)}` +
    `C${f1(cx - ox)} ${f1(cy + ry)} ${f1(cx - rx)} ${f1(cy + oy)} ${f1(cx - rx)} ${f1(cy)}Z`;
}

/** 有机的闭合形：椭圆上加两层噪声的起伏 */
export function blobPts(cx, cy, rx, ry, { n = 28, rough = 0.12, seed = 1, rotA = 0, squash = null } = {}) {
  const out = [];
  for (let i = 0; i < n; i++) {
    const t = (i / n) * Math.PI * 2;
    const k = 1 + rough * (0.7 * noise1(i * 0.55, seed) + 0.3 * noise1(i * 1.7, seed + 9));
    let x = Math.cos(t) * rx * k, y = Math.sin(t) * ry * k;
    if (squash) y = squash(x, y, t);
    const p = rotA ? rot([x, y], rotA) : [x, y];
    out.push([cx + p[0], cy + p[1]]);
  }
  return out;
}

/** 多边形整体变换 */
export function mapPts(pts, fn) {
  return pts.map(fn);
}

export function translatePts(pts, dx, dy) {
  return pts.map((p) => [p[0] + dx, p[1] + dy]);
}

export function scalePts(pts, k, c = [0, 0]) {
  return pts.map((p) => [c[0] + (p[0] - c[0]) * k, c[1] + (p[1] - c[1]) * k]);
}

// ── 路径构造：同时出路径串与展平的点 ──────────────────────────────────────────

export class PB {
  constructor(step = 0.8) {
    this.step = step;
    this.parts = [];
    this.rings = [];
    this.cur = null;
    this.ring = null;
  }
  M(x, y) {
    if (this.ring && this.ring.length > 1) this.rings.push(this.ring);
    this.parts.push(`M${f1(x)} ${f1(y)}`);
    this.cur = [x, y];
    this.start = [x, y];
    this.ring = [[x, y]];
    return this;
  }
  L(x, y) {
    this.parts.push(`L${f1(x)} ${f1(y)}`);
    this.ring.push(...resample([this.cur, [x, y]], this.step).slice(1));
    this.cur = [x, y];
    return this;
  }
  C(x1, y1, x2, y2, x, y) {
    this.parts.push(`C${f1(x1)} ${f1(y1)} ${f1(x2)} ${f1(y2)} ${f1(x)} ${f1(y)}`);
    this.ring.push(...flattenCubic(this.cur, [x1, y1], [x2, y2], [x, y], this.step).slice(1));
    this.cur = [x, y];
    return this;
  }
  Q(x1, y1, x, y) {
    const c1 = [this.cur[0] + (2 / 3) * (x1 - this.cur[0]), this.cur[1] + (2 / 3) * (y1 - this.cur[1])];
    const c2 = [x + (2 / 3) * (x1 - x), y + (2 / 3) * (y1 - y)];
    return this.C(c1[0], c1[1], c2[0], c2[1], x, y);
  }
  /** 四分之一椭圆弧（转角用）：从当前点到 (x, y)，凸向 corner */
  arcTo(cx, cy, x, y) {
    const k = 0.5523;
    const p = this.cur;
    return this.C(p[0] + (cx - p[0]) * k, p[1] + (cy - p[1]) * k, x + (cx - x) * k, y + (cy - y) * k, x, y);
  }
  Z() {
    this.parts.push("Z");
    if (this.ring && this.ring.length > 1) this.rings.push(this.ring);
    this.ring = null;
    this.cur = this.start;
    return this;
  }
  get d() {
    return this.parts.join("");
  }
  /** 展平的环（闭合的每一段一个环；没闭合的那段也算） */
  get poly() {
    const r = this.rings.slice();
    if (this.ring && this.ring.length > 1) r.push(this.ring);
    return r.length === 1 ? r[0] : r;
  }
  /** 开放路径展平成一条折线 */
  get pts() {
    const r = this.rings.slice();
    if (this.ring && this.ring.length > 1) r.push(this.ring);
    return r.flat();
  }
}

/** 敲出来的断面边：两点之间一道往里凹的浅弧（贝壳状断口的那种疤） */
export function scallopTo(pb, x, y, depth = 3, toward = null) {
  const a = pb.cur, b = [x, y];
  const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  let n = perp(norm(sub(b, a)));
  if (toward) {
    const t = sub(toward, m);
    if (dot(t, n) < 0) n = mul(n, -1);
  }
  return pb.Q(m[0] + n[0] * depth * 2, m[1] + n[1] * depth * 2, x, y);
}
