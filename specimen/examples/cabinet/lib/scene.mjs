// 一张画的图层表：一层一层往上铺。柜子要一次装下几十件，所以键都短，刻线存成差值；plate.mjs 把它解开，转成 lib/svg.mjs 认得的。
//
// 每层的键：
//   t   类型: f 填色 · s 描边 · lg 线性渐变 · rg 径向渐变 · dots 点 · clip 裁切组 · grp 透明组（可带模糊 b）· hl 刻线
//   d   路径串（只用绝对坐标的 M L C Q Z）
//   c   颜色 [昼, 夜]，#RRGGBB 或 #RRGGBBAA
//   o   不透明度（数或 [昼, 夜]）
//   m   叠加方式（串或 [昼, 夜]）: normal multiply screen overlay softLight plusLighter
//   w   描边宽
//   v   d = 只在昼画 · n = 只在夜画（夜里是白线刻：浅墨只刻在受光的地方，同一处要两套线）
//   hl  n = 每条线几个点，p = 每点 (x, y, 宽)；坐标 ×10、宽 ×100 取整，每条线第一点是绝对值、之后是差值

import { INK } from "./palette.mjs";
import { f1, f2, polyD, rdpIdx } from "./geom.mjs";

function paintOf(p) {
  if (typeof p === "string") {
    const t = INK[p];
    if (!t) throw new Error(`没有这个墨: ${p}`);
    return { c: t };
  }
  if (Array.isArray(p)) return { c: p };
  return p;
}

function ringsD(polys) {
  const out = [];
  for (const p of polys) {
    if (!p || !p.length) continue;
    if (Array.isArray(p[0][0])) for (const r of p) out.push(polyD(r, true));
    else out.push(polyD(p, true));
  }
  return out.join("");
}

export class Scene {
  constructor({ w, h, ground = null, name = "" }) {
    this.w = w;
    this.h = h;
    this.ground = ground ?? h;
    this.name = name;
    this.meta = {};
    this.layers = [];
    this.stack = [this.layers];
  }

  /** 东西本身的外框，不算影子 */
  track(layer, only) {
    if (only === "plate") return;
    if (!this.pts) this.pts = [];
    const grow = (x, y) => {
      this.pts.push(x, y);
      if (!this.box) this.box = [x, y, x, y];
      else {
        if (x < this.box[0]) this.box[0] = x;
        if (y < this.box[1]) this.box[1] = y;
        if (x > this.box[2]) this.box[2] = x;
        if (y > this.box[3]) this.box[3] = y;
      }
    };
    if (layer.t === "hl") {
      let i = 0;
      for (const n of layer.n) {
        let x = 0, y = 0;
        for (let k = 0; k < n; k++, i += 3) {
          if (k === 0) { x = layer.p[i]; y = layer.p[i + 1]; } else { x += layer.p[i]; y += layer.p[i + 1]; }
          grow(x / 10, y / 10);
        }
      }
    } else if (layer.t === "dots") {
      for (let i = 0; i < layer.p.length; i += 3) grow(layer.p[i], layer.p[i + 1]);
    } else if (layer.d && (layer.t === "f" || layer.t === "s")) {
      const nums = layer.d.match(/-?\d*\.?\d+/g) || [];
      for (let i = 0; i + 1 < nums.length; i += 2) grow(+nums[i], +nums[i + 1]);
    }
  }

  push(layer, opts = {}) {
    const p = opts.paint;
    this.track(layer, opts.only || this.onlyCtx);
    if (opts.o !== undefined) layer.o = opts.o;
    if (opts.m !== undefined) layer.m = opts.m;
    else if (p && p.m) layer.m = p.m;
    if (opts.only) layer.only = opts.only;
    if (opts.v) layer.v = opts.v;
    if (opts.z) layer.z = opts.z;
    this.stack[this.stack.length - 1].push(layer);
    return layer;
  }

  fill(d, paint, opts = {}) {
    if (!d) return;
    const p = paintOf(paint);
    return this.push({ t: "f", d, c: p.c }, { ...opts, paint: p });
  }

  stroke(d, paint, w = 1, opts = {}) {
    if (!d) return;
    const p = paintOf(paint);
    const l = { t: "s", d, c: p.c, w: +f2(w) };
    if (opts.cap) l.cap = opts.cap;
    if (opts.join) l.join = opts.join;
    return this.push(l, { ...opts, paint: p });
  }

  /** 轮廓多边形一次填掉（排线、收尖的线、轮廓带子） */
  polys(polys, paint, opts = {}) {
    const d = ringsD(polys);
    if (!d) return;
    return this.fill(d, paint, opts);
  }

  /** 刻线（中线 + 每点线宽）：化简、取整、差值编码 */
  lines(lines, paint, opts = {}) {
    if (!lines || !lines.length) return;
    const p = paintOf(paint);
    const n = [], q = [];
    const eps = opts.eps ?? 0.18, wTol = opts.wTol ?? 0.09;
    for (const ln of lines) {
      if (!ln || ln.pts.length < 2) continue;
      const idx = rdpIdx(ln.pts, eps);
      const keep = [];
      for (let k = 0; k < idx.length; k++) {
        const i = idx[k];
        keep.push(i);
        if (k < idx.length - 1) {
          const j = idx[k + 1];
          let last = i;
          for (let m = i + 1; m < j; m++) {
            const t = (m - last) / (j - last);
            const wl = ln.ws[last] + (ln.ws[j] - ln.ws[last]) * t;
            if (Math.abs(ln.ws[m] - wl) > wTol) {
              keep.push(m);
              last = m;
            }
          }
        }
      }
      let px = 0, py = 0, pw = 0;
      keep.forEach((i, k) => {
        const x = Math.round(ln.pts[i][0] * 10), y = Math.round(ln.pts[i][1] * 10), w = Math.round(ln.ws[i] * 100);
        if (k === 0) q.push(x, y, w);
        else q.push(x - px, y - py, w - pw);
        px = x;
        py = y;
        pw = w;
      });
      n.push(keep.length);
    }
    if (!n.length) return;
    return this.push({ t: "hl", n, p: q, c: p.c }, { ...opts, paint: p });
  }

  /** 昼夜两套刻线：{ day, night } 各画在自己那一面 */
  lines2(pair, dayPaint = "line", nightPaint = "line", opts = {}) {
    if (pair.day && pair.day.length) this.lines(pair.day, dayPaint, { ...opts, v: "d", o: opts.oDay ?? opts.o });
    if (pair.night && pair.night.length) this.lines(pair.night, nightPaint, { ...opts, v: "n", o: opts.oNight ?? opts.o });
  }

  dots2(pair, dayPaint = "line", nightPaint = "line", opts = {}) {
    if (pair.day && pair.day.length) this.dots(pair.day, dayPaint, { ...opts, v: "d", o: opts.oDay ?? opts.o });
    if (pair.night && pair.night.length) this.dots(pair.night, nightPaint, { ...opts, v: "n", o: opts.oNight ?? opts.o });
  }

  /** 轮廓：昼是背光一侧粗的暗线，夜是受光一侧粗的浅线 */
  contour2(rings2, dayPaint = "line", nightPaint = "line", opts = {}) {
    this.polys([rings2.day], dayPaint, { ...opts, v: "d", o: opts.oDay ?? opts.o });
    this.polys([rings2.night], nightPaint, { ...opts, v: "n", o: opts.oNight ?? opts.o });
  }

  dots(arr, paint, opts = {}) {
    if (!arr || !arr.length) return;
    const p = paintOf(paint);
    const q = [];
    for (let i = 0; i < arr.length; i += 3) q.push(+f1(arr[i]), +f1(arr[i + 1]), +f2(arr[i + 2]));
    return this.push({ t: "dots", p: q, c: p.c }, { ...opts, paint: p });
  }

  /** stops: [[offset, paint], ...] */
  lgrad(d, a, b, stops, opts = {}) {
    const s = stops.map(([off, paint]) => [+f2(off), ...paintOf(paint).c]);
    return this.push({ t: "lg", d, p: [+f1(a[0]), +f1(a[1]), +f1(b[0]), +f1(b[1])], s }, opts);
  }

  /** 径向渐变；opts.scale = [sx, sy] 压成椭圆（绕中心），opts.rot 转角（度） */
  rgrad(d, c, r, stops, opts = {}) {
    const s = stops.map(([off, paint]) => [+f2(off), ...paintOf(paint).c]);
    const l = { t: "rg", d: d || null, p: [+f1(c[0]), +f1(c[1]), +f1(r)], s };
    if (opts.scale) l.e = [+f2(opts.scale[0]), +f2(opts.scale[1])];
    if (opts.rot) l.r = +f1(opts.rot);
    return this.push(l, opts);
  }

  clip(d, fn, opts = {}) {
    const l = { t: "clip", d, layers: [] };
    this.push(l, opts);
    this.stack.push(l.layers);
    const prev = this.onlyCtx;
    if (opts.only) this.onlyCtx = opts.only;
    fn();
    this.onlyCtx = prev;
    this.stack.pop();
    return l;
  }

  /** 透明组：整组按 o 合成一次；b > 0 时整组高斯模糊 */
  group(opts, fn) {
    const l = { t: "grp", layers: [] };
    if (opts.b) l.b = +f2(opts.b);
    this.push(l, opts);
    this.stack.push(l.layers);
    const prev = this.onlyCtx;
    if (opts.only) this.onlyCtx = opts.only;
    // 模糊的光晕不算进外框
    if (opts.b) this.onlyCtx = "plate";
    fn();
    this.onlyCtx = prev;
    this.stack.pop();
    return l;
  }

  /** 先占一个位置，等整张画完、外框定了再画：影子要知道画框在哪。fn(win)，win 是看得见的那一块 [x0, y0, x1, y1] */
  later(fn) {
    const l = { t: "later" };
    this.stack[this.stack.length - 1].push(l);
    (this.pending ??= []).push([this.stack[this.stack.length - 1], l, fn]);
  }

  /** 照东西本身的外框（不算影子）缩放、居中，画框框住了画稿的哪一块 */
  window(plate = 0.9, W = 325, H = 300) {
    const [x0, y0, x1, y1] = this.box ?? [0, 0, this.w, this.h];
    const bx = [x0 - this.w * 0.03, y0 - this.h * 0.02, x1 + this.w * 0.03, Math.max(y1, this.ground + this.h * 0.05)];
    const k = Math.min(W / (bx[2] - bx[0]), H / (bx[3] - bx[1])) * plate, cx = (bx[0] + bx[2]) / 2, cy = (bx[1] + bx[3]) / 2;
    return [cx - W / k / 2, cy - H / k / 2, cx + W / k / 2, cy + H / k / 2];
  }

  /** 把占着位置的那几层画出来 */
  settle(plate) {
    for (const [stack, l, fn] of this.pending ?? []) {
      const put = [];
      this.stack.push(put);
      fn(this.window(plate));
      this.stack.pop();
      stack.splice(stack.indexOf(l), 1, ...put);
    }
    this.pending = null;
    return this;
  }
}
