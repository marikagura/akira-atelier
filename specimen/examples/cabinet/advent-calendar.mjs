// 木头降临历。二十四扇小门，门缝从画上切过去，每扇一粒小铜钮、一个号码，三扇开着。
// 看这几笔：盒子立着，正面略转向左，看得见右侧和顶上的木纹；画是一棵挂满天使的云杉，后面一道大栅栏，树下有人、有羊、有骆驼；
// 开着的门里是空格子，看得见木头的底和侧。

import { Scene } from "./lib/scene.mjs";
import { clamp, noise1, noise2, polyD, rng, smoothShape, smoothstep } from "./lib/geom.mjs";
import { contour, hatch2, line } from "./lib/engrave.mjs";
import { alpha, glow, wash } from "./lib/palette.mjs";
import { plateShadow } from "./lib/shadow.mjs";
import { plate } from "./lib/plate.mjs";

const DEG = Math.PI / 180;
const U = 3.42; // 一公分几个单位
const PSI = 22 * DEG, EL = 16 * DEG;
const cP = Math.cos(PSI), sP = Math.sin(PSI), sE = Math.sin(EL), cE = Math.cos(EL);
const AW = 51, AH = 47, AD = 7.5, FR = 1.7; // 宽、高、厚、边框（公分）
const INK = ["#2B2119", "#E8DCC0"];

function newyorkAdvent() {
  const X0 = 16, Y0 = AH * U * cE + 24;
  /** 正面坐标：a 往右、z 往上、d 往里（公分）→ 画面 */
  const F = (a, z, d = 0) => [X0 + U * (a * cP + d * sP), Y0 + U * (a * sP * sE - z * cE - d * cP * sE)];
  const quad = (a0, z0, a1, z1, d = 0) => [F(a0, z0, d), F(a1, z0, d), F(a1, z1, d), F(a0, z1, d)];
  const D = (p) => polyD(p, true);
  const low = F(AW, 0)[1];
  const s = new Scene({ w: Math.ceil(F(AW, 0, AD)[0] + 18), h: Math.ceil(low + 22), ground: Math.round(low - 1), name: "advent-calendar" });
  const R = rng(51);
  const pen = (d, w = 0.32, a = 0.8, n = 0.5) => s.stroke(d, [alpha(INK[0], a), alpha(INK[1], n)], w, { cap: "round", join: "round" });
  /** 正面上的平滑小形：点是公分，at 平移，填色加一道细边 */
  const blob = (pts, col, { at = [0, 0], q = 1, f = 1, edge = 0.28, ea = 0.72, tension = 0.9 } = {}) => {
    const sh = smoothShape(pts.map(([x, y]) => F(at[0] + f * x * q, at[1] + y * q)), tension, 0.5);
    s.fill(sh.d, col);
    if (edge) pen(sh.d, edge, ea, 0.42);
    return sh.poly;
  };
  const stroke = (pts, w, col) => s.lines([line(pts.map(([x, y]) => F(x, y)), { w, taper: 1.2, wEnd: w * 0.4 })], col);

  plateShadow(s, { cx: (F(0, 0)[0] + F(AW, 0, AD)[0]) / 2 + 3, y: low - 4, rx: 92, ry: 13, seed: 51 });

  // ── 木盒子：右侧、顶、正面的边框 ──
  const wood = (poly, col, dir, n, seed) => {
    s.fill(D(poly), col);
    s.clip(D(poly), () => {
      const g = [];
      for (let k = 0; k < n; k++) {
        const t = (k + 0.5) / n, pts = [];
        for (let i = 0; i <= 26; i++) {
          const u = i / 26, v = clamp(t + 0.022 * Math.sin(u * 7 + k * 1.3) + 0.03 * noise1(u * 4 + k, seed), 0, 1);
          pts.push(dir(u, v));
        }
        g.push(line(pts, { w: 0.22 + 0.16 * (k % 3), taper: 8, seed: seed + k }));
      }
      s.lines(g, [alpha("#8A6034", 0.6), alpha("#C8A070", 0.32)]);
    });
  };
  const side = [F(AW, 0), F(AW, 0, AD), F(AW, AH, AD), F(AW, AH)];
  const top = [F(0, AH), F(AW, AH), F(AW, AH, AD), F(0, AH, AD)];
  const front = quad(0, 0, AW, AH);
  wood(side, wash("#B98C56", "#3E2C18", 0.95, 0.97), (u, v) => F(AW, u * AH, v * AD), 7, 3);
  s.lines2(hatch2({ region: side, angle: 82, gap: 1.25, tone: (p) => 0.62 + 0.12 * noise2(p[0] * 0.1, p[1] * 0.05, 4), w0: 0.12, w1: 0.62, th: 0.15, seed: 12, taper: 3 }, false), "line", "line", { oDay: 0.6 });
  wood(top, wash("#E6CB9A", "#5C4628", 0.95, 0.97), (u, v) => F(u * AW, AH, v * AD), 5, 5);
  wood(front, wash("#DDBD88", "#4E3A20", 0.95, 0.97), (u, v) => F(u * AW, v * AH), 34, 7);

  // ── 正面的画 ──
  const pic = quad(FR, FR, AW - FR, AH - FR);
  const TX = 25.5;
  s.fill(D(pic), ["#EBDFC8", "#2A2620"]);
  s.clip(D(pic), () => {
    // 石头厅：两边往里压暗；身后的大栅栏，竖杆、两道横带、顶上的卷花
    s.lines2(hatch2({ region: pic, angle: 6, gap: 1.5, tone: (p) => clamp(0.06 + 0.46 * Math.pow(Math.abs((p[0] - F(TX, 20)[0]) / 82), 2)), w0: 0.08, w1: 0.5, th: 0.16, seed: 21 }, { th: 0.62, w1: 0.3 }), [alpha("#8C7658", 1), alpha("#8C7658", 1)], [alpha("#B9A078", 1), alpha("#B9A078", 1)], { oDay: 0.7, oNight: 0.3 });
    const bars = [], gilt = [], beads = [];
    for (let a = 2.7; a < AW - 2; a += 1.42) {
      bars.push(line([F(a, 5), F(a, 36.4)], { w: 0.62, taper: 1, wEnd: 0.5 }));
      for (const z of [13.2, 29.4]) beads.push(...F(a, z), 0.78);
    }
    // 横带里一串小圆环，上下各一道铁条
    for (const z of [20.2, 22.4, 36.4, 38.4]) bars.push(line([F(1, z), F(50, z)], { w: 0.8, taper: 1, wEnd: 0.6 }));
    for (const zc of [21.3, 37.4])
      for (let a = 2.6; a < AW - 1.5; a += 1.9) {
        const c = [];
        for (let i = 0; i <= 14; i++) c.push(F(a + 0.72 * Math.cos((i / 14) * Math.PI * 2), zc + 0.72 * Math.sin((i / 14) * Math.PI * 2)));
        bars.push(line(c, { w: 0.42, taper: 0.4, wEnd: 0.3 }));
      }
    // 顶上：一根尖一对卷花，左右对着，连成一排
    const scroll = (a, f) => {
      const c = [];
      for (let i = 0; i <= 34; i++) {
        const t = i / 34, r = 1.28 * (1 - t * 0.84), g = -Math.PI / 2 + t * 9.2;
        c.push(F(a + f * (1.34 + r * Math.cos(g)), 39.75 + r * Math.sin(g)));
      }
      return line(c, { w: 0.6, taper: 2, wEnd: 0.25 });
    };
    for (let a = 3.1; a < AW - 1; a += 5.62) {
      bars.push(scroll(a, 1), scroll(a, -1), line([F(a, 38.4), F(a, 42.9)], { w: 0.72, taper: 1, wEnd: 0.5 }));
      gilt.push(...F(a, 43.5), 1.0, ...F(a, 41.4), 0.62);
    }
    s.lines(bars, [alpha("#3B342C", 0.78), alpha("#A08E6A", 0.5)]);
    s.dots(beads, ["#3B342C", "#8C7B5A"]);
    s.dots(gilt, ["#C39A44", "#D8B25E"]);
    // 树干，插在一只木桶里
    const trunk = quad(24.5, 5, 26.5, 10.4);
    s.fill(D(trunk), ["#7A5636", "#3A2716"]);
    s.lines([25, 25.5, 26].map((a) => line([F(a, 5), F(a, 10)], { w: 0.4, taper: 1 })), [alpha(INK[0], 0.7), alpha(INK[0], 0.7)]);

    // 树：一层层压下来的云杉，蓝灰；针叶一撮撮刻，左边受光
    const TOP = 42.4, BOT = 9.2, half = (t) => 0.7 + 14.6 * Math.pow(t, 0.92);
    const L = [], RR = [];
    for (let k = 0; k <= 10; k++) {
      const t = k / 10, z = TOP - (TOP - BOT) * t, h = half(t);
      if (k) {
        L.push([TX - h * 1.05, z - 0.75 + 0.5 * R()], [TX - h * 0.84, z + 0.35]);
        RR.push([TX + h * 1.05, z - 0.75 + 0.5 * R()], [TX + h * 0.84, z + 0.35]);
      }
    }
    const tree = [[TX, TOP + 0.8], ...RR, [TX + 3, BOT - 0.4], [TX - 3, BOT - 0.4], ...L.reverse()];
    const treeS = tree.map(([a, z]) => F(a, z));
    s.fill(D(treeS), ["#6E8A84", "#2C403E"]);
    s.clip(D(treeS), () => s.lgrad(D(treeS), F(TX - 14, 20), F(TX + 15, 18), [[0, [alpha("#A9BDB2", 0.55), alpha("#5E7A72", 0.4)]], [0.45, [alpha("#6E8A84", 0), alpha("#2C403E", 0)]], [1, [alpha("#2F4A4C", 0.62), alpha("#0E1A1A", 0.6)]]]));
    const nd = [], nl = [], nn = [];
    for (let i = 0; i < 1500; i++) {
      const t = Math.pow(R(), 0.62), z = TOP - (TOP - BOT) * t, h = half(t), u = 2 * R() - 1;
      const a = TX + h * u * 1.02, len = 1.0 + 1.3 * t * R(), ang = (-90 + u * 58 + (R() - 0.5) * 26) * DEG;
      const row = ((t * 10) % 1), dark = clamp(0.28 + 0.36 * (u + 1) * 0.5 + 0.42 * row);
      const p = [F(a, z), F(a + Math.cos(ang) * len * 0.5, z + Math.sin(ang) * len * 0.5 - 0.05), F(a + Math.cos(ang) * len, z + Math.sin(ang) * len + 0.12)];
      if (R() < dark) nd.push(line(p, { w: 0.3 + 0.5 * dark * R(), taper: 1.4, seed: i }));
      else if (R() < 0.55) nl.push(line(p, { w: 0.4, taper: 1.4, seed: i }));
      if (R() < (1 - dark) * 0.7) nn.push(line(p, { w: 0.34, taper: 1.4, seed: i }));
    }
    s.lines(nd, [alpha("#1F2F2E", 0.88), alpha("#0C1514", 0.7)]);
    s.lines(nl, [alpha("#D3DFD3", 0.62), alpha("#8FA89C", 0.3)]);
    s.lines(nn, [alpha("#C6D8CC", 0), alpha("#C6D8CC", 0.42)], { v: "n" });

    // 天使
    const ROBES = [
      ["#D06A72", "#E2B347", "#EDB79A"], ["#6D86AE", "#E8D3A2", "#D98A84"], ["#E2B347", "#C9606C", "#EFC6B0"], ["#EBDCC0", "#7C93B8", "#E0A08E"], ["#B65A66", "#EAD4A0", "#8CA2BE"],
    ];
    const dim = (hex, k) => "#" + [1, 3, 5].map((i) => Math.round(parseInt(hex.slice(i, i + 2), 16) * k).toString(16).padStart(2, "0")).join("");
    const two = (hex, k = 0.52) => [hex, dim(hex, k)];
    const angel = (a, z, q, f, k) => {
      const [bod, skirt, sash] = ROBES[k % ROBES.length], o = { at: [a, z], q, f };
      for (const g of [1, -1]) {
        const h = g > 0 ? 1 : 0.78;
        const w = [[0.18, 0.42], [0.55, 1.02 * h], [1.15, 1.5 * h], [1.95, 1.72 * h], [1.62, 1.18 * h], [1.42, 0.86 * h], [1.08, 0.62 * h], [0.62, 0.3], [0.28, 0.16]].map(([x, y]) => [g * x, y]);
        blob(w, two("#B7905C", 0.6), { ...o, tension: 0.7 });
        for (const [x0, y0, x1, y1] of [[0.5, 0.62, 1.68, 1.42], [0.5, 0.5, 1.4, 1.02], [0.45, 0.4, 1.08, 0.7]])
          s.lines([line([F(a + f * g * x0 * q, z + y0 * h * q), F(a + f * g * x1 * q, z + y1 * h * q)], { w: 0.24, taper: 1 })], [alpha("#5A3E20", 0.75), alpha("#E9CF9A", 0.5)]);
      }
      blob([[-0.3, 0.3], [-1.0, 0.12], [-1.42, -0.5], [-1.3, -1.35], [-1.52, -1.95], [-1.0, -1.7], [-0.92, -0.95], [-0.5, -0.3]], two(sash), o);
      blob([[0.3, 0.32], [0.95, 0.3], [1.5, -0.12], [1.42, -0.66], [1.0, -0.4], [0.5, -0.2]], two(sash), o);
      blob([[-0.34, -0.02], [-0.62, -0.8], [-0.95, -1.62], [-0.5, -1.86], [-0.08, -1.64], [0.4, -2.02], [0.84, -1.72], [0.66, -0.9], [0.36, -0.02]], two(skirt), o);
      for (const [x0, y0, x1, y1] of [[-0.12, -0.3, -0.5, -1.62], [0.08, -0.35, 0.02, -1.5], [0.24, -0.35, 0.5, -1.7]])
        s.lines([line([F(a + f * x0 * q, z + y0 * q), F(a + f * ((x0 + x1) / 2 + 0.08) * q, z + ((y0 + y1) / 2) * q), F(a + f * x1 * q, z + y1 * q)], { w: 0.3, taper: 1.6 })], [alpha(INK[0], 0.62), alpha(INK[1], 0.4)]);
      blob([[-0.33, 0.56], [0.33, 0.56], [0.42, 0.05], [0.62, -0.62], [0.12, -0.3], [-0.42, -0.16]], two(bod), o);
      for (const g of [-1, 1]) s.lines([line([F(a + f * g * 0.32 * q, z + 0.45 * q), F(a + f * g * 0.62 * q, z + 0.05 * q), F(a + f * g * 0.34 * q, z - 0.3 * q)], { w: 0.62 * q, taper: 0.4, wEnd: 0.4 })], two("#EBC3A6", 0.62));
      const h = F(a + f * 0.04 * q, z + 0.88 * q);
      s.dots([h[0] + 0.12 * q, h[1] - 0.22 * q, 1.12 * q], two("#7A5230", 0.7));
      s.dots([h[0], h[1], 0.92 * q], two("#F0CDB2", 0.68));
      s.dots([h[0] + 0.25 * f * q, h[1] - 0.72 * q, 0.62 * q], two("#7A5230", 0.7));
    };
    const spots = [[25.4, 36.4, 0.92], [21.6, 31.0, 1.0], [29.4, 30.2, 1.0], [18.6, 25.0, 1.08], [25.8, 24.6, 1.1], [32.8, 24.2, 1.06], [15.6, 18.4, 1.14], [22.4, 18.2, 1.16], [29.2, 17.8, 1.16], [36.2, 18.0, 1.12], [19.0, 12.8, 1.1], [33.0, 12.6, 1.12]];
    // 枝上的小灯
    const lamps = [];
    for (let i = 0; i < 64; i++) {
      const t = Math.pow(R(), 0.6), a = TX + half(t) * (2 * R() - 1) * 0.94, z = TOP - (TOP - BOT) * t;
      lamps.push(...F(a, z), 0.42 + 0.25 * R());
    }
    s.dots(lamps.map((v, i) => (i % 3 === 2 ? v * 2.8 : v)), glow("#FFF0C0", "#FFCF7A", 0.4, 0.3));
    s.dots(lamps, ["#FFF6DC", "#FFE9B4"]);
    spots.forEach(([a, z, q], i) => angel(a, z, q, i % 2 ? -1 : 1, i));
    // 树尖一颗星
    {
      const c = F(TX, 43.6), st = [];
      for (let i = 0; i < 16; i++) {
        const g = (i / 16) * Math.PI * 2 - Math.PI / 2, r = i % 2 ? 1.1 : i % 4 ? 2.7 : 4.3;
        st.push([c[0] + r * Math.cos(g), c[1] + r * Math.sin(g)]);
      }
      s.rgrad(null, c, 11, [[0, [alpha("#FFE9A8", 0.75), alpha("#FFD98A", 0.6)]], [1, [alpha("#FFE9A8", 0), alpha("#FFD98A", 0)]]]);
      s.fill(D(st), ["#E3B548", "#F2D27E"]);
      pen(D(st), 0.3, 0.8, 0.3);
    }

    // ── 树下那群人 ──
    const hillZ = (a) => 6.2 + 1.5 * Math.sin(a * 0.19 + 0.5) + 0.8 * Math.sin(a * 0.52);
    const hill = [];
    for (let a = 0; a <= AW; a += 1.5) hill.push(F(a, hillZ(a)));
    hill.push(F(AW, 0), F(0, 0));
    s.fill(D(hill), ["#CDB083", "#463723"]);
    s.lines2(hatch2({ region: hill, angle: 8, gap: 1.35, tone: (p) => clamp(0.32 + 0.3 * noise2(p[0] * 0.06, p[1] * 0.12, 6) + 0.2 * smoothstep(0, 40, p[0] - 110)), w0: 0.1, w1: 0.6, th: 0.14, seed: 24, warp: (p) => [p[0], p[1] + 1.6 * Math.sin(p[0] * 0.06)] }, { th: 0.66, w1: 0.3 }), "line", "line", { oDay: 0.62, oNight: 0.3 });
    // 残柱与台基
    const col = (a, z, h, w) => {
      const p = [[a - w, z], [a - w * 0.9, z + h * 0.6], [a - w * 0.92, z + h], [a - w * 0.3, z + h + 0.6], [a + w * 0.2, z + h - 0.1], [a + w * 0.9, z + h + 0.35], [a + w, z]].map(([x, y]) => F(x, y));
      s.fill(D(p), ["#E9E2D2", "#6A6252"]);
      for (let i = 1; i < 5; i++) s.lines([line([F(a - w + (2 * w * i) / 5, z + 0.1), F(a - w + (2 * w * i) / 5, z + h - 0.1)], { w: 0.24 + i * 0.07, taper: 1 })], [alpha(INK[0], 0.6), alpha(INK[0], 0.7)]);
      pen(D(p), 0.36, 0.85, 0.5);
      const b = quad(a - w * 1.4, z - 0.7, a + w * 1.4, z + 0.05);
      s.fill(D(b), ["#DCD2BC", "#5A5242"]);
      pen(D(b), 0.32, 0.8, 0.45);
    };
    col(5.4, 7.0, 7.6, 1.15);
    col(9.0, 6.6, 4.0, 1.1);
    const person = (a, z, h, robe, cloak, { f = 1, hat = null, staff = false, bow = 0 } = {}) => {
      const q = h / 3.4, o = { at: [a, z], q, f, edge: 0.3 };
      if (staff) stroke([[a + f * 0.95 * q, z], [a + f * 0.9 * q, z + 3.5 * q]], 0.42, ["#6B4A2A", "#B08A58"]);
      blob([[-0.62, 0], [-0.52, 1.2], [-0.42 + bow, 2.35], [0.36 + bow, 2.35], [0.56, 1.2], [0.72, 0]], two(robe), { ...o, tension: 0.6 });
      blob([[-0.72, 0.1], [-0.66, 1.4], [-0.45 + bow, 2.42], [0.1 + bow, 2.3], [-0.1, 1.2], [-0.2, 0.1]], two(cloak), { ...o, tension: 0.6 });
      s.lines([line([F(a + f * 0.2 * q, z + 1.9 * q), F(a + f * 0.26 * q, z + 0.2 * q)], { w: 0.3, taper: 1 })], [alpha(INK[0], 0.6), alpha(INK[1], 0.35)]);
      const hd = F(a + f * (bow * 1.5) * q, z + 2.82 * q);
      s.dots([hd[0], hd[1], 1.32 * q], two("#6B4A30", 0.7));
      s.dots([hd[0] + f * 0.22 * q, hd[1] + 0.12 * q, 1.08 * q], two("#EFC8A8", 0.66));
      if (hat) blob([[-0.46, 0], [-0.3, 0.5], [0, 0.66], [0.3, 0.5], [0.46, 0]], two(hat), { at: [a + f * bow * 1.5 * q, z + 3.02 * q], q, f, edge: 0.26 });
    };
    const sheep = (a, z, f) => {
      for (const x of [-0.5, -0.2, 0.3, 0.55]) stroke([[a + x * 0.9, z], [a + x * 0.9, z + 0.6]], 0.36, ["#4A3B2C", "#C8B48E"]);
      blob([[-0.85, 0.55], [-0.7, 1.15], [-0.1, 1.35], [0.6, 1.2], [0.85, 0.75], [0.4, 0.42], [-0.4, 0.4]], ["#F3ECDC", "#A79C84"], { at: [a, z], f, edge: 0.28 });
      blob([[0.7, 1.35], [1.05, 1.45], [1.3, 1.15], [1.0, 0.9], [0.72, 1.0]], ["#D9C9AC", "#7E735C"], { at: [a, z], f, edge: 0.26 });
    };
    const camel = (a, z, f, robe, cloak, hat) => {
      for (const x of [-1.25, -0.85, 0.75, 1.1]) stroke([[a + f * x, z], [a + f * x * 0.96, z + 1.9]], 0.75, ["#9A7142", "#6E5230"]);
      blob([[-1.5, 1.7], [-1.4, 2.7], [-0.7, 3.1], [-0.1, 3.9], [0.5, 3.15], [1.2, 2.95], [1.7, 3.6], [1.9, 4.5], [2.6, 4.65], [2.75, 4.25], [2.25, 4.05], [2.1, 3.1], [1.55, 1.95], [0.2, 1.55]], ["#B98A54", "#5E4526"], { at: [a, z], f, edge: 0.34, tension: 0.7 });
      blob([[-0.8, 2.0], [-0.85, 3.1], [-0.1, 4.0], [0.6, 3.15], [0.7, 2.1], [0, 1.9]], two(cloak), { at: [a, z], f, edge: 0.3 });
      person(a - f * 0.1, z + 3.5, 2.9, robe, cloak, { f, hat });
    };
    camel(41.6, 5.2, -1, "#C9606C", "#4E6796", "#E0B04A");
    camel(46.4, 4.4, -1, "#5E7E6C", "#C08A3E", "#EFE6D2");
    person(37.2, 5.4, 3.7, "#8A5E8C", "#D9A440", { f: -1, hat: "#E0B04A", bow: 0.12 });
    // 圣家：马槽里一点光
    s.rgrad(null, F(25.3, 5.6), 20, [[0, [alpha("#FFE7A6", 0.7), alpha("#FFD27A", 0.6)]], [1, [alpha("#FFE7A6", 0), alpha("#FFD27A", 0)]]]);
    person(22.4, 4.6, 3.7, "#C06A72", "#4F6FA6", { f: 1, bow: 0.14 });
    person(28.4, 4.6, 4.0, "#8C7450", "#C99A48", { f: -1, staff: true, bow: 0.06 });
    blob([[-1.3, 0], [-1.1, 0.9], [1.1, 0.9], [1.3, 0], [0.6, 0.3], [-0.6, 0.3]], ["#A77A46", "#57401F"], { at: [25.4, 4.5], tension: 0.3 });
    blob([[-0.8, 0.8], [-0.5, 1.3], [0.5, 1.35], [0.9, 0.95], [0, 0.72]], ["#FBF3DF", "#D9CBA6"], { at: [25.4, 4.5], edge: 0.26 });
    person(12.8, 4.9, 3.8, "#7E8E68", "#9A6A44", { f: 1, hat: "#8A6A42", staff: true });
    person(16.6, 4.4, 3.4, "#C98A5C", "#EFE2C6", { f: 1, bow: 0.1 });
    for (const [a, z, f] of [[14.8, 2.9, 1], [18.6, 3.3, 1], [10.4, 3.2, 1], [32.2, 3.0, -1], [34.8, 3.7, -1]]) sheep(a, z, f);
    // 小喷泉
    blob([[-1.5, 0], [-1.7, 0.9], [1.7, 0.9], [1.5, 0]], ["#D9D2C2", "#5E584A"], { at: [5.6, 3.1], tension: 0.3 });
    blob([[-0.2, 0.9], [-0.18, 1.9], [-0.8, 2.2], [0.8, 2.2], [0.18, 1.9], [0.2, 0.9]], ["#D9D2C2", "#5E584A"], { at: [5.6, 3.1], tension: 0.3 });
    s.lines([-1, -0.5, 0.5, 1].map((x) => line([F(5.6 + x * 0.3, 5.5), F(5.6 + x * 0.8, 5.7), F(5.6 + x * 1.15, 4.2)], { w: 0.35, taper: 1.4 })), [alpha("#5E86A6", 0.9), alpha("#A8C8DC", 0.7)]);
  });
  // 画与木框之间一道金线、一道暗缝
  pen(D(pic), 0.6, 0.85, 0.6);
  s.stroke(D(quad(FR - 0.55, FR - 0.55, AW - FR + 0.55, AH - FR + 0.55)), ["#B98A38", "#CFA552"], 0.55);

  // ── 二十四扇门 ──
  const SEG = {
    0: [[0.5, 1, 0.12, 0.8, 0.12, 0.2, 0.5, 0, 0.88, 0.2, 0.88, 0.8, 0.5, 1]], 1: [[0.25, 0.8, 0.55, 1, 0.55, 0]], 2: [[0.14, 0.78, 0.5, 1, 0.86, 0.76, 0.14, 0, 0.9, 0]],
    3: [[0.16, 0.9, 0.55, 1, 0.84, 0.76, 0.46, 0.55, 0.88, 0.28, 0.5, 0, 0.12, 0.12]], 4: [[0.7, 0, 0.7, 1, 0.1, 0.32, 0.94, 0.32]], 5: [[0.84, 1, 0.24, 1, 0.2, 0.56, 0.6, 0.62, 0.88, 0.32, 0.55, 0, 0.12, 0.1]],
    6: [[0.8, 0.94, 0.4, 0.8, 0.14, 0.32, 0.5, 0, 0.86, 0.28, 0.5, 0.56, 0.16, 0.3]], 7: [[0.12, 1, 0.88, 1, 0.38, 0]], 8: [[0.5, 0.55, 0.18, 0.78, 0.5, 1, 0.82, 0.78, 0.5, 0.55, 0.12, 0.26, 0.5, 0, 0.88, 0.26, 0.5, 0.55]], 9: [[0.84, 0.68, 0.5, 0.44, 0.14, 0.72, 0.5, 1, 0.86, 0.68, 0.6, 0.2, 0.22, 0.06]],
  };
  const number = (n, a, z, h) => {
    const t = String(n), w = h * 0.62, out = [];
    [...t].forEach((c, i) => {
      for (const q of SEG[c]) {
        const p = [];
        for (let k = 0; k < q.length; k += 2) p.push(F(a + (i - t.length / 2) * w + q[k] * w * 0.86, z + q[k + 1] * h));
        out.push(line(p, { w: 0.62, taper: 0.8, wEnd: 0.4 }));
      }
    });
    return out;
  };
  const DW = 5.3, DH = 5.5;
  // 号码打散，像真的降临历
  const NUM = [9, 17, 3, 22, 12, 6, 14, 1, 20, 8, 24, 16, 5, 19, 11, 2, 15, 23, 18, 7, 21, 13, 4, 10];
  const open = new Set([6, 17, 19]);
  const doors = [];
  for (let r = 0; r < 4; r++) for (let c = 0; c < 6; c++) doors.push([6.0 + c * 7.8, 40.0 - r * 10.35 + (c % 2 ? -1.1 : 1.1) * (r === 3 ? 0.4 : 1)]);
  const cuts = [], lit = [], knobs = [], nums = [], discs = [];
  doors.forEach(([a, z], i) => {
    const a0 = a - DW / 2, a1 = a + DW / 2, z0 = z - DH / 2, z1 = z + DH / 2;
    if (open.has(i)) return;
    const q = quad(a0, z0, a1, z1);
    for (let k = 0; k < 4; k++) cuts.push(line([q[k], q[(k + 1) % 4]], { w: k === 0 || k === 1 ? 0.95 : 0.6, taper: 0.4, wEnd: 0.5, seed: i * 4 + k }));
    lit.push(line([F(a0 + 0.22, z0 + 0.3), F(a0 + 0.22, z1 - 0.22), F(a1 - 0.3, z1 - 0.22)], { w: 0.42, taper: 1 }));
    knobs.push(...F(a1 - 0.62, z), 1.05);
    discs.push(...F(a0 + 1.3, z1 - 1.25), 3.0);
    nums.push(...number(NUM[i], a0 + 1.3, z1 - 1.86, 1.2));
  });
  s.lines(cuts, [alpha("#241A12", 0.92), alpha("#0B0805", 0.95)]);
  s.lines(lit, glow("#FFFFFF", "#F2E2BC", 0.6, 0.34));
  s.dots(discs, [alpha("#F7EEDB", 0.94), alpha("#3A3226", 0.94)]);
  s.lines(nums, ["#7A2E2A", "#E9CF9A"]);
  s.dots(knobs, ["#7A5A20", "#3E2C10"]);
  s.dots(knobs.map((v, i) => (i % 3 === 2 ? v * 0.68 : i % 3 === 0 ? v - 0.18 : v - 0.2)), ["#E2BC62", "#D8B25E"]);
  // 开着的三扇：里面是空格子
  for (const i of open) {
    const [a, z] = doors[i], a0 = a - DW / 2, a1 = a + DW / 2, z0 = z - DH / 2, z1 = z + DH / 2, dp = 5.4;
    const hole = quad(a0, z0, a1, z1), d = D(hole);
    s.fill(d, ["#8E6638", "#2A1D0E"]);
    s.clip(d, () => {
      const back = quad(a0, z0, a1, z1, dp), floor = [F(a0, z0), F(a1, z0), F(a1, z0, dp), F(a0, z0, dp)], wall = [F(a0, z0), F(a0, z1), F(a0, z1, dp), F(a0, z0, dp)];
      s.fill(D(back), ["#A67C48", "#33240F"]);
      s.lines2(hatch2({ region: back, angle: 8, gap: 1.1, tone: (p) => clamp(0.86 - 0.5 * ((p[1] - back[2][1]) / 18)), w0: 0.16, w1: 0.75, th: 0.12, seed: 70 + i, taper: 1 }, false), "line", "line", { oDay: 0.72 });
      s.fill(D(wall), ["#6E4C28", "#1C1308"]);
      s.lines2(hatch2({ region: wall, angle: 88, gap: 0.95, tone: () => 0.75, w0: 0.16, w1: 0.6, th: 0.1, seed: 80 + i, taper: 1 }, false), "line", "line", { oDay: 0.7 });
      s.fill(D(floor), ["#D7B27A", "#5C4222"]);
      pen(D(floor), 0.3, 0.6, 0.3);
      pen(D(wall), 0.3, 0.6, 0.3);
    });
    pen(d, 0.85, 0.92, 0.55);
    // 门扇：左边是合页，往外翻过去，看见里面那一面，素木头
    const th = 118 * DEG, G = (t, zz) => {
      const p = F(a0 + Math.cos(th) * t, zz, -Math.sin(th) * t);
      return p;
    };
    const leaf = [G(0, z0), G(DW, z0), G(DW, z1), G(0, z1)];
    const sh = leaf.map(([x, y]) => [x + 1.6, y + 2.2]);
    s.fill(D(sh), [alpha("#3A2A1E", 0.2), alpha("#000000", 0.34)], { m: ["multiply", "normal"] });
    wood(leaf, ["#E8CFA0", "#66502E"], (u, v) => G(v * DW, z0 + u * DH), 7, 90 + i);
    pen(D(leaf), 0.7, 0.92, 0.6);
    const ed = [G(DW, z0), G(DW, z1)];
    s.lines([line([[ed[0][0] - 0.5, ed[0][1] + 0.1], [ed[1][0] - 0.5, ed[1][1] + 0.1]], { w: 0.9, taper: 0.6 })], ["#A67C48", "#8A6A3E"]);
  }

  // ── 盒子的边 ──
  const box = [F(0, 0), F(AW, 0), F(AW, 0, AD), F(AW, AH, AD), F(0, AH, AD), F(0, AH)];
  s.lines2({ day: [line([F(0, AH), F(AW, AH), F(AW, 0)], { w: 0.8, taper: 2, wEnd: 0.5 }), line([F(AW, AH), F(AW, AH, AD)], { w: 0.7, taper: 1, wEnd: 0.5 })], night: [line([F(0, AH), F(AW, AH), F(AW, 0)], { w: 0.5, taper: 2 })] }, "line", "line", { oDay: 0.85, oNight: 0.7 });
  s.lines([line([F(0.3, AH - 0.25), F(AW - 0.4, AH - 0.25)], { w: 0.7, taper: 14 })], glow("#FFFFFF", "#F5E3B8", 0.7, 0.4));
  s.contour2({ day: contour(box, { w: 0.6, wDark: 1.4, seed: 56 }), night: contour(box, { w: 0.3, wDark: 0.9, seed: 56, flip: true }) }, "line", "line", { oDay: 0.9, oNight: 0.85 });
  return s;
}

export default () => plate(newyorkAdvent(), "advent-calendar");
