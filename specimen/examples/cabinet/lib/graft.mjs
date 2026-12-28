// 用 ../../../lib 那套笔触画一件，再放进柜子的图层表。
// 画稿里：const b = new B.Scene({ w, h }) 照那边的写法画，最后 graft(s, b)。

import * as B from "../../../lib/index.mjs";
import { inside, polyD } from "./geom.mjs";

export { B };

const area = (r) => r.reduce((a, p, i) => a + (r[(i + r.length - 1) % r.length][0] * p[1] - p[0] * r[(i + r.length - 1) % r.length][1]), 0);

/** 点环 → 路径串；几个环套着的，里面的反着走，当洞 */
function path(d) {
  if (d == null || typeof d === "string") return d;
  const rings = B.asRings(d);
  return rings.map((r, i) => {
    const hole = rings.filter((q, j) => j !== i && inside(r[0], q)).length % 2 === 1;
    return polyD(area(r) > 0 !== hole ? r : r.slice().reverse(), true);
  }).join("");
}

export function graft(s, b, { only, eps = 0.13 } = {}) {
  const put = (l) => {
    const o = {}, p = l.c ? { c: l.c } : null;
    if (only) o.only = only;
    if (l.v) o.v = l.v;
    if (l.o !== undefined) o.o = l.o;
    if (l.m !== undefined) o.m = l.m;
    const each = () => l.layers.forEach(put);
    if (l.t === "fill") s.fill(path(l.d), p, o);
    else if (l.t === "ring") s.polys([l.rings], p, o);
    else if (l.t === "stroke") s.stroke(path(l.d), p, l.w, { ...o, cap: "round", join: "round" });
    else if (l.t === "lines") s.lines(l.lines, p, { ...o, eps, wTol: 0.1 });
    else if (l.t === "dots") s.dots(l.dots, p, o);
    else if (l.t === "lgrad") s.lgrad(path(l.d), l.a, l.b, l.stops, o);
    else if (l.t === "rgrad") s.rgrad(path(l.d) ?? null, l.at, l.r, l.stops, { ...o, scale: l.scale, rot: l.rot });
    else if (l.t === "clip") s.clip(path(l.d), each, o);
    else if (l.t === "group") s.group({ ...o, b: l.blur }, each);
    else throw new Error(`转不了的图层：${l.t}`);
  };
  b.layers.forEach(put);
  return s;
}

/**
 * 一件东西（或其中一部分）的常规铺法：平涂 → 淡彩 → 顺形刻线 → 暗处再交叉一遍 → 反光 → 轮廓。
 *  col   [昼, 夜]；tint(环) 在平涂上头加淡彩；cut(x, y, z) 每 step 一刀；cross 暗处交叉的那一刀
 *  ink   刻线的颜色 [昼, 夜]；day、dark 传给 engrave2；shine 反光的颜色；edge 轮廓粗细
 */
export function lay(b, r, part, { col, tint, cut, step = 1.4, where, cross, crossStep = 1.6, crossTh = 0.62, crossO = 0.7, ink = "line", day = {}, dark = {}, oDay = 0.86, oNight = 0.55, shine, shineLeast = 2, w = 0.45, wDark = 1.25, seed = 3, least = 12 } = {}) {
  // 腿缝里那种针眼大的洞不要
  const o = r.outline(part).filter((q) => q.reduce((d, p, i) => d + Math.hypot(p[0] - q[(i || q.length) - 1][0], p[1] - q[(i || q.length) - 1][1]), 0) > least);
  if (!o.length) return o;
  b.fill(o, col);
  if (tint) b.clip(o, () => tint(o));
  if (cut) b.lines2(B.engrave2(r.cut(cut, step, { part, where }), { w0: 0.13, w1: 0.95, th: 0.2, gamma: 1.1, taper: 3, ...day }, { th: 0.36, w1: 0.6, ...dark }), ink, ink, { oDay, oNight, inside: o });
  if (cross) b.lines(B.engrave(r.cut(cross, crossStep, { part, where: (x, y, z, t) => t > crossTh && (!where || where(x, y, z, t)) }), { w0: 0.08, w1: 0.62, th: crossTh, taper: 2.4 }), ink, { v: "d", o: crossO, inside: o });
  if (shine) for (const q of r.region((p) => p.win, { part, least: shineLeast })) b.fill(q, shine);
  b.rings2(B.contour2(o, { w, wDark, seed }), "line", "line", { oDay: 0.92, oNight: 0.8 });
  return o;
}
