#!/usr/bin/env node
// 从一张图上量颜色、裁一块、抠字。
//   node scripts/cut.mjs 图.jpg [--box …]                          报尺寸、四边的颜色、主要的几种颜色
//   node scripts/cut.mjs 图.jpg --box 82,92,1972,2614 --width 1290 --out art.jpg     裁 x,y,宽,高，缩到多宽
//   node scripts/cut.mjs 图.jpg --box 272,2464,1608,244 --lift light --out title.png     深底浅字抠成透明；浅底深字用 dark
//                                 底上的纹路跟着出来了，加 --cut 0.5（0 到 0.8，越大越干净，平常 0.32）
import { writeFileSync } from "node:fs";
import { basename, dirname, extname, resolve } from "node:path";
import { parseArgs } from "node:util";
import { openBrowser } from "../lib/browser.mjs";

const { values: opt, positionals: [file] } = parseArgs({ allowPositionals: true, options: { box: { type: "string" }, width: { type: "string" }, out: { type: "string" }, lift: { type: "string" }, cut: { type: "string", default: "0.32" }, quality: { type: "string", default: "0.88" } } });
if (!file || (opt.lift && !["light", "dark"].includes(opt.lift))) { console.error("用法：node scripts/cut.mjs <图> [--box x,y,宽,高] [--width 像素] [--lift light|dark [--cut 0.32]] [--out 出到哪]"); process.exit(1); }

const b = await openBrowser({ img: dirname(resolve(file)), skill: resolve(import.meta.dirname, "..") });
try {
  await b.goto("/skill/lib/compose.html");
  const url = `/img/${encodeURIComponent(basename(file))}`;
  if (!opt.out) { const r = await b.run(`(${survey})(${JSON.stringify({ url, box: opt.box?.split(",").map(Number) })})`); const side = (e) => `上 ${e[0]}   下 ${e[1]}   左 ${e[2]}   右 ${e[3]}`; console.log(`${r.w} × ${r.h}\n最外一圈   ${side(r.outer)}\n往里一点   ${side(r.inner)}${r.outer.some((c, i) => far(c, r.inner[i]) > 60) ? "\n两圈差得多，外头多半是扫描的白边或者印的框，裁的时候往里收" : ""}\n主要的颜色 ${r.main.join("  ")}\n最亮 ${r.light}   最暗 ${r.dark}`); }
  else {
    const type = opt.lift || extname(opt.out).toLowerCase() === ".png" ? "image/png" : "image/jpeg";
    const r = await b.run(`(${cut})(${JSON.stringify({ url, box: opt.box?.split(",").map(Number), width: opt.width && +opt.width, lift: opt.lift, low: +opt.cut, type, quality: +opt.quality })})`);
    writeFileSync(resolve(opt.out), Buffer.from(r.data, "base64"));
    console.log(`→ ${resolve(opt.out)}  ${r.w} × ${r.h}${r.up > 1.1 ? `   注意：放大了 ${r.up.toFixed(1)} 倍，会发虚` : ""}`);
  }
} finally { await b.close(); }

function far(a, b) { const n = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), p = n(a), q = n(b); return Math.hypot(...p.map((v, i) => v - q[i])); }

async function survey({ url, box }) {
  const img = new Image(); img.src = url; await img.decode();
  const [ox, oy, w, h] = box || [0, 0, img.naturalWidth, img.naturalHeight], hex = (c) => "#" + c.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
  const grab = (x, y, sw, sh, n = 48) => { const c = new OffscreenCanvas(n, n), g = c.getContext("2d"); g.drawImage(img, ox + x, oy + y, sw, sh, 0, 0, n, n); return g.getImageData(0, 0, n, n).data; };
  const middle = (d) => [0, 1, 2].map((c) => { const v = []; for (let i = c; i < d.length; i += 4) v.push(d[i]); return v.sort((a, b) => a - b)[v.length >> 1]; });
  const ring = (m, s) => [[m, m, 1 - 2 * m, s], [m, 1 - m - s, 1 - 2 * m, s], [m, m, s, 1 - 2 * m], [1 - m - s, m, s, 1 - 2 * m]].map(([x, y, sw, sh]) => hex(middle(grab(x * w, y * h, sw * w, sh * h))));
  const bins = new Map(), d = grab(0, 0, w, h, 160);
  for (let i = 0; i < d.length; i += 4) { const k = (d[i] >> 5) * 64 + (d[i + 1] >> 5) * 8 + (d[i + 2] >> 5), b = bins.get(k) || [0, 0, 0, 0]; b[0]++; for (let c = 0; c < 3; c++) b[c + 1] += d[i + c]; bins.set(k, b); }
  const main = []; for (const [n, ...c] of [...bins.values()].sort((a, b) => b[0] - a[0])) { const q = c.map((v) => v / n); if (main.every((o) => Math.hypot(...o.map((v, i) => v - q[i])) > 56)) main.push(q); if (main.length === 6) break; }
  const all = [...bins.values()].filter(([n]) => n > 25).map(([n, ...c]) => c.map((v) => v / n)).sort((a, b) => a[0] + a[1] + a[2] - b[0] - b[1] - b[2]);
  return { w, h, outer: ring(0.001, 0.004), inner: ring(0.03, 0.015), main: main.map(hex), light: hex(all.at(-1)), dark: hex(all[0]) };
}

async function cut({ url, box, width, lift, low, type, quality }) {
  const img = new Image(); img.src = url; await img.decode();
  const [x, y, sw, sh] = box || [0, 0, img.naturalWidth, img.naturalHeight], w = Math.round(width || sw), h = Math.round((sh * w) / sw), c = new OffscreenCanvas(w, h), g = c.getContext("2d");
  g.imageSmoothingQuality = "high"; g.drawImage(img, x, y, sw, sh, 0, 0, w, h);
  if (lift) {
    // 底和字各是多亮：四边的中位数当底，离它最远的那一头当字
    const d = g.getImageData(0, 0, w, h), p = d.data, lum = (i) => (lift === "light" ? Math.min(p[i], p[i + 1], p[i + 2]) : Math.max(p[i], p[i + 1], p[i + 2])), rim = [], all = [];
    for (let i = 0; i < p.length; i += 4) { const X = (i / 4) % w, Y = Math.floor(i / 4 / w); (X < 3 || Y < 3 || X > w - 4 || Y > h - 4) && rim.push(lum(i)); all.push(lum(i)); }
    rim.sort((a, b) => a - b); all.sort((a, b) => a - b);
    const ground = rim[rim.length >> 1], ink = lift === "light" ? all[Math.floor(all.length * 0.985)] : all[Math.floor(all.length * 0.015)], lo = ground + (ink - ground) * low, hi = ground + (ink - ground) * Math.min(0.96, low + 0.48), s = [0, 0, 0, 0];
    for (let i = 0; i < p.length; i += 4) { const a = Math.max(0, Math.min(1, (lum(i) - lo) / (hi - lo))); if (a > 0.98) { s[3]++; for (let q = 0; q < 3; q++) s[q] += p[i + q]; } p[i + 3] = a * 255; }
    for (let i = 0; i < p.length; i += 4) for (let q = 0; q < 3; q++) p[i + q] = s[q] / Math.max(1, s[3]);
    g.putImageData(d, 0, 0);
  }
  const bytes = new Uint8Array(await (await c.convertToBlob({ type, quality })).arrayBuffer()); let s = ""; for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768));
  return { w, h, up: w / sw, data: btoa(s) };
}
