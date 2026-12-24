#!/usr/bin/env node
// README 里的两张图。
// assets/strokes.png 笔触谱：同一颗石子，一笔一笔加上去，每一格对着 references/strokes.md 里同一个号。
// assets/examples.png 十件例子排在一起。

import { rmSync, writeFileSync } from "node:fs";
import { INK, alpha, night } from "../lib/palette.mjs";
import { clamp, noise2, rng, smoothOpen, smoothShape } from "../lib/geom.mjs";
import { castShadow, contour2, domeTone, engrave, engrave2, hatch, hatch2, line, ribs, stipple2, toneNoise, veins } from "../lib/strokes.mjs";
import { bump, egg, glaze, matte, metal, relief } from "../lib/relief.mjs";
import { place, projector, solid } from "../lib/solids.mjs";
import { Scene } from "../lib/scene.mjs";
import { toSVG } from "../lib/svg.mjs";
import { shoot } from "./draw.mjs";

const W = 150, H = 116;
const lump = bump(egg(50, 34, 44), (x, y, z) => 2.6 * noise2(x * 0.035 + 3, y * 0.05 + z * 0.03, 3));
const see = (skin) => relief({ parts: lump, box: [-54, -38, -48, 54, 38, 48], cx: 75, cy: 56, elev: 22, skin });
const plain = see(matte()), waxed = see(glaze({ size: 0.94 })), brass = see(metal());
const outline = plain.outline()[0], tone = domeTone(outline, { depth: 32, ambient: 0.05, amp: 0.98 });
const rows = (r, step = 1.6) => r.cut((x, y, z) => y + 0.08 * z, step);
const cross = (r) => r.cut((x, y, z) => Math.atan2(x, z) * 44, 1.75, { where: (x, y, z, t) => t > 0.6 });
const GREEN = "#8FA88C";

const cells = [
  (s) => s.rings2(contour2(outline)),
  (s) => (s.lines2(hatch2({ region: outline, angle: -8, gap: 1.6, tone, w1: 1.05, th: 0.22 })), s.rings2(contour2(outline))),
  (s) => (s.lines2(engrave2(rows(plain), { w1: 1.05, th: 0.22 }), "line", "line", { inside: plain.outline() }), s.rings2(contour2(plain.outline()))),
  (s) => (s.lines2(engrave2(rows(plain), { w1: 1.05, th: 0.22 }), "line", "line", { inside: plain.outline() }), s.lines(engrave(cross(plain), { w0: 0.08, w1: 0.66, th: 0.6 }), "line", { inside: plain.outline(), o: 0.8 }), s.rings2(contour2(plain.outline()))),
  (s) => (s.dots2(stipple2({ region: outline, tone, gap: 1.25, rMin: 0.16, rMax: 0.5, th: 0.1 })), s.rings2(contour2(outline))),
  (s) => {
    const o = plain.outline();
    s.fill(o, [GREEN, night(GREEN)]);
    s.clip(o, () => {
      s.rgrad(null, [52, 38], 46, [[0, [alpha("#D8E2CC", 0.9), alpha("#D8E2CC", 0.3)]], [1, [alpha("#D8E2CC", 0), alpha("#D8E2CC", 0)]]], { scale: [1.1, 0.7] });
      s.rgrad(null, [108, 86], 62, [[0, [alpha("#3E5A4C", 0.72), alpha("#0C1410", 0.7)]], [1, [alpha("#3E5A4C", 0), alpha("#0C1410", 0)]]], { scale: [1.1, 0.7] });
    });
    s.rings2(contour2(o));
  },
  (s) => {
    const o = waxed.outline();
    s.fill(o, [GREEN, night(GREEN)]);
    s.lines2(engrave2(rows(waxed), { w1: 0.95, th: 0.24, gamma: 1.2 }), "line", "line", { oDay: 0.84, inside: o });
    for (const q of waxed.region((p) => p.win)) s.fill(q, ["#FBFCF2", alpha("#F2F4DC", 0.7)]);
    s.rings2(contour2(o));
  },
  (s) => castShadow(s, { cx: 73, y: 62, rx: 52, ry: 13 }),
  (s) => full(s),
  (s) => {
    // 同一个形，换成一块糙石头：哑光，点刻压过排线
    const o = plain.outline(), c = "#A79C8C", t = toneNoise(plain.toneAt, 0.22, 0.11, 6);
    castShadow(s, { cx: 74, y: 89, rx: 54, ry: 9 });
    s.fill(o, [c, night(c)]);
    s.lines2(engrave2(rows(plain, 1.9), { w1: 0.72, th: 0.42 }), "line", "line", { oDay: 0.7, inside: o });
    s.dots2(stipple2({ region: o[0], tone: t, gap: 1.35, rMin: 0.16, rMax: 0.52, th: 0.14 }), "line", "line", { oDay: 0.85 });
    s.rings2(contour2(o, { jit: 0.4 }));
  },
  (s) => {
    const o = brass.outline(), c = "#CDA64B";
    castShadow(s, { cx: 74, y: 89, rx: 54, ry: 9 });
    s.fill(o, [c, night(c)]);
    s.lines2(engrave2(rows(brass, 1.5), { w1: 1.02, th: 0.2, gamma: 1.2 }), "line", "line", { oDay: 0.86, inside: o });
    s.lines(engrave(cross(brass), { w0: 0.08, w1: 0.62, th: 0.62 }), "line", { inside: o, o: 0.75 });
    for (const q of brass.region((p) => p.win)) s.fill(q, ["#FFF7DE", alpha("#FFEBB8", 0.72)]);
    s.rings2(contour2(o));
  },
  (s) => {
    // 刻面：一个面一个方向
    const P = projector({ cx: 75, cy: 78, elev: 26 }), r = rng(5), up = place({ ry: 24, rz: -8 });
    const ring = (n, q, y, o) => Array.from({ length: n }, (_, i) => up([Math.cos(((i + o) / n) * Math.PI * 2) * q[0] * (0.94 + 0.12 * r()), y, Math.sin(((i + o) / n) * Math.PI * 2) * q[1] * (0.94 + 0.12 * r())]));
    const v = [...ring(7, [40, 30], 0, 0), ...ring(7, [49, 36], 24, 0.1), ...ring(7, [27, 20], 46, 0.2)];
    const f = [Array.from({ length: 7 }, (_, i) => 14 + i), ...[0, 7].flatMap((k) => Array.from({ length: 7 }, (_, i) => [k + i, k + ((i + 1) % 7), k + 7 + ((i + 1) % 7), k + 7 + i]))];
    castShadow(s, { cx: 74, y: 89, rx: 54, ry: 9 });
    for (const q of solid(v, f, P)) {
      s.fill(q.poly, [`#${["9FB0BC", "8698A6", "6C7F8E", "586A78"][Math.min(3, Math.floor(q.tone * 4))]}`, "#2A333A"]);
      s.lines2(hatch2({ region: q.poly, angle: q.i * 47, gap: 1.5, tone: (p) => clamp(q.tone + 0.1 * noise2(p[0] * 0.08, p[1] * 0.08, q.i)), w1: 0.95, th: 0.2, taper: 2, seed: q.i }), "line", "line", { oDay: 0.8 });
      if (q.tone > 0.7) s.lines(hatch({ region: q.poly, angle: q.i * 47 + 74, gap: 1.8, tone: () => q.tone, w1: 0.6, th: 0.5, seed: q.i }), "line", { o: 0.7 });
      s.rings2(contour2(q.poly, { w: 0.35, wDark: 0.8 }));
      s.lines([line([q.poly[0], q.poly[1]], { w: 0.6, taper: 2 })], [alpha("#FFFFFF", q.tone < 0.6 ? 0.9 : 0), alpha("#FFFFFF", 0.4)]);
    }
  },
  (s) => {
    // 放射的脉
    const ring = [[75, 100]], rim = (a) => 74 + 3 * noise2(a * 0.09, 1, 4) - 20 * Math.exp(-(((a + 87) / 5) ** 2));
    for (let a = -154; a <= -26; a += 3) ring.push([75 + rim(a) * Math.cos((a * Math.PI) / 180), 100 + rim(a) * Math.sin((a * Math.PI) / 180)]);
    const e = smoothShape(ring, 0.5, 0.6).poly;
    s.lines2(engrave2(veins({ from: [75, 101], a0: -154, a1: -26, reach: 82, start: 7, gap: 1.6, region: e }), { tone: (p) => clamp(0.3 + (p[0] - 75) / 150 + 0.4 * Math.max(0, 1 - Math.hypot(p[0] - 75, p[1] - 100) / 30)), w1: 0.8, th: 0.16, floor: 0.14, taper: 4 }));
    s.rings2(contour2(e));
  },
  (s) => {
    // 主脉两边的侧脉
    const spine = smoothOpen([[14, 82], [48, 66], [92, 50], [137, 26]], 1, 1).poly, n = spine.length, up = [], down = [];
    spine.forEach((p, i) => {
      const t = i / (n - 1), a = spine[Math.max(0, i - 1)], b = spine[Math.min(n - 1, i + 1)], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, w = 27 * Math.sin(Math.PI * Math.min(1, t * 1.02) ** 0.72);
      up.push([p[0] + (w * (b[1] - a[1])) / L, p[1] - (w * (b[0] - a[0])) / L]);
      down.push([p[0] - (w * (b[1] - a[1])) / L, p[1] + (w * (b[0] - a[0])) / L]);
    });
    const e = [...up, ...down.reverse()];
    s.lines2(engrave2(ribs({ spine, region: e, gap: 2, angle: 48, curl: 14 }), { tone: (p) => clamp(0.34 + 0.4 * noise2(p[0] * 0.05, p[1] * 0.09, 2) + (p[1] - 60) / 90), w1: 0.86, th: 0.18, floor: 0.13, taper: 4 }));
    s.lines([line(spine, { w: 1.5, taper: 30 })]);
    s.rings2(contour2(e));
  },
  (s) => {
    // 一笔：收尖的线；刻痕，一道暗贴一道亮
    s.fill([[14, 62], [136, 62], [136, 100], [14, 100]], ["#CBB48A", "#4A3E2A"]);
    for (const [y, w, t] of [[18, 0.4, 10], [28, 0.9, 20], [39, 1.6, 34], [50, 2.4, 60]]) s.lines([line(Array.from({ length: 50 }, (_, i) => [14 + i * 2.5, y + 3 * Math.sin(i * 0.13 + y)]), { w, taper: t })]);
    for (const y of [72, 81, 90]) {
      const v = Array.from({ length: 50 }, (_, i) => [20 + i * 2.25, y + 1.2 * Math.sin(i * 0.2 + y)]);
      s.lines([line(v, { w: 1.1, taper: 16 })]);
      s.lines([line(v.map(([x, q]) => [x - 0.2, q + 1.1]), { w: 0.8, taper: 22 })], [alpha("#FFFBEA", 0.95), alpha("#FFF0C8", 0.8)]);
    }
  },
  (s) => {
    // 布：经线纬线两组，都不断
    const fold = (u, v) => [16 + u * 112 + 5 * Math.sin(v * 3.2 + 0.4), 22 + v * 74 + 7 * Math.sin(u * 5.4 + v * 1.1)], lit = (u, v) => clamp(0.46 + 0.42 * Math.sin(u * 10.8 + v * 1.4 + 0.6));
    const T = Array.from({ length: 80 }, (_, i) => i / 79), edge = [...T.map((t) => fold(t, 0)), ...T.map((t) => fold(1, t)), ...T.map((t) => fold(1 - t, 1)), ...T.map((t) => fold(0, 1 - t))];
    s.fill(edge, ["#6F82B0", "#26345A"]);
    const run = (n, f) => Array.from({ length: n }, (_, k) => ({ pts: T.map((t) => fold(...f(k / (n - 1), t))), t: T.map((t) => lit(...f(k / (n - 1), t))) }));
    s.lines(engrave(run(66, (a, t) => [a, t]), { w0: 0.16, w1: 1, th: 0.1, floor: 0.16 }), "line", { inside: edge, o: 0.76 });
    s.lines(engrave(run(44, (a, t) => [t, a]), { w0: 0.13, w1: 0.74, th: 0.1, floor: 0.13 }), "line", { inside: edge, o: 0.66 });
    s.rings2(contour2(edge, { w: 0.35, wDark: 1 }));
  },
];

function full(s) {
  const o = waxed.outline();
  castShadow(s, { cx: 74, y: 89, rx: 54, ry: 9 });
  s.fill(o, [GREEN, night(GREEN, 0.4)]);
  s.clip(o, () => {
    s.rgrad(null, [52, 38], 46, [[0, [alpha("#D8E2CC", 0.8), alpha("#D8E2CC", 0.16)]], [1, [alpha("#D8E2CC", 0), alpha("#D8E2CC", 0)]]], { scale: [1.1, 0.7] });
    s.rgrad(null, [108, 86], 62, [[0, [alpha("#3E5A4C", 0.6), alpha("#0C1410", 0.6)]], [1, [alpha("#3E5A4C", 0), alpha("#0C1410", 0)]]], { scale: [1.1, 0.7] });
  });
  s.lines2(engrave2(rows(waxed), { w1: 1, th: 0.24, gamma: 1.2 }), "line", "line", { oDay: 0.84, oNight: 0.62, inside: o });
  s.lines(engrave(cross(waxed), { w0: 0.08, w1: 0.62, th: 0.62 }), "line", { v: "d", o: 0.7, inside: o });
  s.dots2(stipple2({ region: o[0], tone: toneNoise(waxed.toneAt, 0.2, 0.1, 4), gap: 2.4, rMin: 0.14, rMax: 0.4, th: 0.3 }), "line", "line", { oDay: 0.6, oNight: 0.35 });
  for (const q of waxed.region((p) => p.win)) s.fill(q, ["#FBFCF2", alpha("#F2F4DC", 0.7)]);
  s.rings2(contour2(o));
}

const px = 400, html = cells.map((draw, i) => {
  const s = new Scene({ w: W, h: H });
  draw(s);
  return `<div style="position:relative;width:${px}px;height:${Math.round((px * H) / W)}px"><b style="position:absolute;z-index:1;left:16px;top:10px;font:italic 24px Georgia,serif;color:#8A5A44">${i + 1}</b>${toSVG(s, "day", { width: px, ids: `c${i}_` })}</div>`;
}).join("");
const page = (name, w, h, cols, body) => {
  const f = `assets/${name}.html`;
  writeFileSync(f, `<!doctype html><meta charset="utf-8"><title>${name}</title><body style="margin:0;background:${INK.paper[0]};width:${w * cols}px;display:grid;grid-template-columns:repeat(${cols},${w}px)">${body}</body>`);
  const ok = shoot(f, `assets/${name}.png`, w * cols, h);
  if (ok) rmSync(f);
  console.log(ok ? `→ assets/${name}.png` : `→ ${f}（没找到浏览器）`);
};
page("strokes", px, Math.round((px * H) / W) * 4, 4, html);

const cw = 380, ch = 370, all = ["persimmon", "shell", "amethyst", "ginkgo", "rabbit", "handbell", "matchbox", "teacup", "candy-jar", "pebble"];
const made = Object.fromEntries(await Promise.all(all.map(async (n) => [n, (await import(`../examples/${n}.mjs`)).default()])));
page("examples", cw, ch * 2, 5, all.map((n, i) => {
  const q = made[n], w = Math.round(Math.min(cw * 0.94, (ch * 0.94 * q.w) / q.h));
  return `<div style="width:${cw}px;height:${ch}px;display:flex;align-items:center;justify-content:center">${toSVG(q, "day", { width: w, ids: `e${i}_` })}</div>`;
}).join(""));
