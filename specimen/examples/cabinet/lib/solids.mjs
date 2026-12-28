// 有厚度的东西（砖、灰泥板、木板、玉片、石块、铺路石）：顶面一块多边形往下挤出厚度，从前上方看（俯角 elev），
// 绕竖轴转 yaw。给出顶面与看得见的侧面（每一面带法线，按光算明暗）。
// 世界坐标：x 往右、y 往上、z 朝向看的人；屏幕 y 朝下。

import { clamp } from "./geom.mjs";
import { norm3 } from "./engrave.mjs";

const LIGHT = norm3([-0.55, 0.75, 0.62]);

export function projector({ cx, cy, elev = 32, scale = 1 }) {
  const e = (elev * Math.PI) / 180;
  const se = Math.sin(e), ce = Math.cos(e);
  const P = (x, y, z) => [cx + x * scale, cy + (-y * ce + z * se) * scale];
  P.view = [0, se, ce];
  return P;
}

/** 世界法线的明暗（0 亮 1 暗） */
export function faceTone(n, { ambient = 0.08, amp = 0.92, light = LIGHT } = {}) {
  const lam = Math.max(0, n[0] * light[0] + n[1] * light[1] + n[2] * light[2]);
  return clamp(ambient + amp * (1 - lam));
}

/**
 * 挤出：outline 是顶面在 (x, z) 平面上的多边形（逆时针，从上往下看），厚度 h，绕 y 轴转 yaw 度。
 * 返回 { top, sides: [{ poly, n, tone, edge }], silhouette }（都是屏幕点）。顶面高度可以随点变（topY(x, z)）。
 */
export function extrude(outline, { h = 10, yaw = 0, P, topY = null, bottomY = 0 }) {
  const a = (yaw * Math.PI) / 180, ca = Math.cos(a), sa = Math.sin(a);
  const rotP = ([x, z]) => [x * ca - z * sa, x * sa + z * ca];
  const pts = outline.map(rotP);
  // 统一成从上往下看逆时针（面积为正 → 顺时针 in x-z with z toward viewer...）：算出走向，用来定外法线方向
  let area = 0;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) area += pts[j][0] * pts[i][1] - pts[i][0] * pts[j][1];
  const sgn = area > 0 ? 1 : -1;
  const ty = (x, z) => (topY ? topY(x, z) : h);
  const top = pts.map(([x, z]) => P(x, ty(x, z), z));
  const sides = [];
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i], q = pts[(i + 1) % pts.length];
    const dx = q[0] - p[0], dz = q[1] - p[1];
    const L = Math.hypot(dx, dz) || 1;
    // 外法线（水平）
    const n = [(-dz / L) * -sgn, 0, (dx / L) * -sgn];
    const vis = n[0] * P.view[0] + n[1] * P.view[1] + n[2] * P.view[2];
    if (vis <= 0.001) continue;
    const poly = [P(p[0], ty(p[0], p[1]), p[1]), P(q[0], ty(q[0], q[1]), q[1]), P(q[0], bottomY, q[1]), P(p[0], bottomY, p[1])];
    sides.push({ poly, n, tone: faceTone(n), edge: [i, (i + 1) % pts.length], vis });
  }
  const bottom = pts.map(([x, z]) => P(x, bottomY, z));
  return { top, sides, bottom, pts, P, ty };
}

/** 一组点的凸包（屏幕上的外轮廓用） */
export function hull(points) {
  const p = points.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower = [];
  for (const q of p) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], q) <= 0) lower.pop();
    lower.push(q);
  }
  const upper = [];
  for (let i = p.length - 1; i >= 0; i--) {
    const q = p[i];
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], q) <= 0) upper.pop();
    upper.push(q);
  }
  upper.pop();
  lower.pop();
  return lower.concat(upper);
}

/** 矩形的顶面轮廓（带一点点圆角与不规则，铺路石、砖那种） */
export function rectOutline(w, d, { round = 1.5, jitter = 0, seed = 1, n = 6 } = {}) {
  const out = [];
  const corners = [[-w / 2, -d / 2], [w / 2, -d / 2], [w / 2, d / 2], [-w / 2, d / 2]];
  let r = seed * 9301 + 49297;
  const rnd = () => ((r = (r * 9301 + 49297) % 233280) / 233280 - 0.5) * 2;
  for (let c = 0; c < 4; c++) {
    const a = corners[c], b = corners[(c + 1) % 4];
    for (let k = 0; k < n; k++) {
      const t = k / n;
      let x = a[0] + (b[0] - a[0]) * t, z = a[1] + (b[1] - a[1]) * t;
      if (k > 0 && jitter) {
        x += rnd() * jitter;
        z += rnd() * jitter;
      }
      out.push([x, z]);
    }
  }
  void round;
  return out;
}

/**
 * 挤出的侧面合成一条带子（轮廓是曲线、分成很多小段时用）：看得见的那几段连成一串，
 * 返回 { band: 屏幕多边形, tone: (p) => 明暗（按最近一段的法线） }。
 */
export function sideBand(ex) {
  const n = ex.pts.length;
  const vis = new Array(n).fill(false);
  const tones = new Array(n).fill(0.5);
  for (const f of ex.sides) {
    vis[f.edge[0]] = true;
    tones[f.edge[0]] = f.tone;
  }
  // 可见的边按「看得见程度」平滑一下（轮廓上的小抖动会让个别前面的边朝后），再取最长的一串连续可见边
  const score = new Array(n).fill(0);
  for (const f of ex.sides) score[f.edge[0]] = f.vis;
  const smooth = score.map((_, i) => (score[(i - 2 + n) % n] + score[(i - 1 + n) % n] + score[i] + score[(i + 1) % n] + score[(i + 2) % n]) / 5);
  const ok = smooth.map((v) => v > 0.02);
  let best = [], cur = [];
  for (let k = 0; k < 2 * n; k++) {
    const i = k % n;
    if (ok[i]) {
      cur.push(i);
      if (cur.length > best.length) best = cur.slice(0, n);
    } else cur = [];
  }
  const chain = best;
  if (!chain.length) return null;
  for (const i of chain) if (!vis[i]) tones[i] = tones[chain[0]];
  const idx = [...chain, (chain[chain.length - 1] + 1) % n];
  const P = ex.P;
  const topPts = idx.map((i) => P(ex.pts[i][0], ex.ty(ex.pts[i][0], ex.pts[i][1]), ex.pts[i][1]));
  const botPts = idx.map((i) => P(ex.pts[i][0], 0, ex.pts[i][1]));
  const band = [...topPts, ...botPts.reverse()];
  const mids = chain.map((i, k) => [(topPts[k][0] + topPts[k + 1][0]) / 2, tones[i]]);
  const tone = (p) => {
    let best = mids[0];
    for (const m of mids) if (Math.abs(m[0] - p[0]) < Math.abs(best[0] - p[0])) best = m;
    return best[1];
  };
  return { band, tone, topEdge: topPts };
}
