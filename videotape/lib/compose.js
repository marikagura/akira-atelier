// 一卷带子怎么合起来。纸由 design.html 画，壳和光在 plates/ 里。
import { clamp, cutout, ground, layer, lin, load, picture, pixels, put, shadow } from "./light.js";

export const SHELLS = ["clear", "ice", "mist", "rose", "amber", "sea", "amethyst", "wine"];
const SIZE = { sleeve: [107, 190.5], "sleeve-spine": [28, 190.5], label: [79, 44], "spine-label": [146, 19], card: [187, 80.5], tape: [187, 103], "tape-spine": [187, 25] };
const PLATE = 10;                                           // 底片每毫米几个像素
const ROW = { fullMul: 0, fullAdd: 1030, bareMul: 2060, bareAdd: 3090, sideMul: 4120, sideAdd: 4370 };   // 一张壳的底片里，几层从上往下排
const LABEL = [53.94, 27.68, 79.12, 44.14], SIDE = [20.44, 2.94, 146.12, 19.12];   // 两张标签贴在哪（毫米）
const HUB = 13, FULL = 37.5, LEFT = [46.5, 49.5], RIGHT = [140.5, 49.5];
const PAPER = { sleeve: [0, 0], "sleeve-spine": [1080, 0], card: [1370, 0] };   // 纸上的光：上面受光，下面反光
const LIT = 1.25;                                           // 受光那一层存的时候除过它

const art = {};
const plate = (name) => (art[name] ||= load(`/skill/plates/${name}.webp`));

/** 壳色：八种现成的名字，或者一个 #rrggbb，从透明那一张染出来 */
async function shell(name) {
  if (SHELLS.includes(name)) return { img: await plate(name), tint: null };
  const m = /^#([0-9a-f]{6})$/i.exec(name || "");
  if (!m) throw new Error(`壳色写成 ${SHELLS.join("、")}，或者 #rrggbb；现在是「${name}」`);
  const t = [0, 2, 4].map((i) => lin(parseInt(m[1].slice(i, i + 2), 16))), top = Math.max(...t, 0.05);
  return { img: await plate("clear"), tint: t.map((v) => clamp(v / top, 0.02)) };
}

/** 带卷的半径：看到哪，按带子的面积分给两边 */
const radius = (share) => Math.sqrt(HUB ** 2 + clamp(share) * (FULL ** 2 - HUB ** 2));

function paint(l, print, [x, y, w, h], k, lit, gloss) {
  // 印的那张纸贴进槽里：纸 × 受光 + 反光，盖住底下的。光从槽边往里 0.4 毫米取，边上不带进壳的颜色
  const X0 = Math.floor(x * k), Y0 = Math.floor(y * k), X1 = Math.min(l.w, Math.ceil((x + w) * k)), Y1 = Math.min(l.h, Math.ceil((y + h) * k)), pw = Math.round(w * k), ph = Math.round(h * k), d = pixels(print, pw, ph);
  const col = (i) => clamp(i, Math.ceil((x + 0.4) * k), Math.floor((x + w - 0.4) * k) - 1), row = (j) => clamp(j, Math.ceil((y + 0.4) * k), Math.floor((y + h - 0.4) * k) - 1);
  for (let j = Y0; j < Y1; j++) for (let i = X0; i < X1; i++) {
    const cover = clamp(Math.min(i + 1 - x * k, (x + w) * k - i, 1)) * clamp(Math.min(j + 1 - y * k, (y + h) * k - j, 1)), p = (j * l.w + i) * 3, o = (row(j) * l.w + col(i)) * 3, q = (clamp(Math.round(j - y * k), 0, ph - 1) * pw + clamp(Math.round(i - x * k), 0, pw - 1)) * 4;
    for (let c = 0; c < 3; c++) { const v = lin(d[q + c]) * lit(o + c) + gloss(o + c); l.add[p + c] = l.add[p + c] * (1 - cover) + v * cover; l.mul[p + c] *= 1 - cover; }
  }
}

/** 从底片里取两层，缩放到 w × h。自己配的颜色在这里染：光穿过壳一次，底子淡淡带一点色；轮盘、带卷是进去又出来，浓一些；白得发亮的反光不染，标签那一块不染 */
function layers({ img, tint }, w, h, mulRow, addRow, mmH, slot) {
  const a = pixels(img, w, h, [0, mulRow, 1870, mmH * PLATE]), b = pixels(img, w, h, [0, addRow, 1870, mmH * PLATE]), l = layer(w, h), k = w / 187, once = tint?.map((t) => t ** 0.45);
  const [x0, y0, x1, y1] = [slot[0] * k, slot[1] * k, (slot[0] + slot[2]) * k, (slot[1] + slot[3]) * k];
  for (let y = 0, i = 0, j = 0; y < h; y++) for (let x = 0; x < w; x++, i += 3, j += 4) {
    const dye = tint && !(x + 1 > x0 && x < x1 && y + 1 > y0 && y < y1), shine = dye && clamp((lin(Math.min(b[j], b[j + 1], b[j + 2])) - 0.82) / 0.1);
    for (let c = 0; c < 3; c++) {
      const m = lin(a[j + c]), g = lin(b[j + c]);
      l.mul[i + c] = dye ? m * once[c] : m;
      l.add[i + c] = dye ? g * (tint[c] + (1 - tint[c]) * shine) : g;
    }
  }
  return l;
}

/** 没画标签就贴一张空白的 */
function blank() {
  const c = new OffscreenCanvas(8, 8), g = c.getContext("2d");
  g.fillStyle = "#f3efe6";
  g.fillRect(0, 0, 8, 8);
  return c;
}

/** 带子的面 */
export async function face({ shell: name, seen = 0.5, label = blank() }, k) {
  const s = await shell(name), w = Math.round(187 * k), h = Math.round(103 * k), full = layers(s, w, h, ROW.fullMul, ROW.fullAdd, 103, LABEL), l = layers(s, w, h, ROW.bareMul, ROW.bareAdd, 103, LABEL);
  const inLabel = (x, y) => x > LABEL[0] - 0.2 && x < LABEL[0] + LABEL[2] + 0.2 && y > LABEL[1] - 0.2 && y < LABEL[1] + LABEL[3] + 0.2;
  const reels = [[LEFT, radius(1 - seen), -1], [RIGHT, radius(seen), 1]];
  // 两段走在外头的带子：从带卷上沿到角上那根柱子
  const legs = reels.map(([, r, side]) => { const a = [93.5 + side * (47 + r * 0.25), 49.5 - r * 0.97], b = [93.5 + side * 80.4, 5]; return { a, d: [b[0] - a[0], b[1] - a[1]], n: (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 }; });
  for (let j = 0, p = 0; j < h; j++) for (let i = 0; i < w; i++, p += 3) {
    const x = (i + 0.5) / k, y = (j + 0.5) / k;
    if (inLabel(x, y)) continue;
    let free = true;
    for (const [at, r] of reels) {
      const dx = x - at[0], dy = y - at[1], d2 = dx * dx + dy * dy;
      if (d2 > 1500) continue;
      const d = Math.sqrt(d2), on = clamp((r - d) * k + 0.5), dark = d >= r && d < FULL + 1 ? 1 - Math.exp(-(d - r) / 1.1) * 0.34 : 1;
      if (d < r + 0.3) free = false;
      for (let c = 0; c < 3; c++) { l.mul[p + c] = l.mul[p + c] * dark * (1 - on) + full.mul[p + c] * on; l.add[p + c] = l.add[p + c] * (1 - on) + full.add[p + c] * on; }
    }
    if (free && y < 50) for (const { a, d, n } of legs) {
      const t = clamp(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / n), far = Math.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1]), on = clamp((0.12 - far) * k + 0.5);
      if (on) for (let c = 0; c < 3; c++) { l.mul[p + c] *= 1 - 0.72 * on; l.add[p + c] *= 1 - 0.5 * on; }
    }
  }
  const m = l.mul.slice(), a = l.add.slice();
  paint(l, label, LABEL, k, (q) => m[q] * LIT, (q) => a[q]);
  return l;
}

/** 带子的脊：收着的时候看见的那一面 */
export async function side({ shell: name, label = blank() }, k) {
  const l = layers(await shell(name), Math.round(187 * k), Math.round(25 * k), ROW.sideMul, ROW.sideAdd, 25, SIDE);
  const m = l.mul.slice(), a = l.add.slice();
  paint(l, label, SIDE, k, (q) => m[q] * LIT, (q) => a[q]);
  return l;
}

/** 纸套、脊、索引卡：整块都是纸，边上有一点光 */
export async function paper(name, print, k) {
  const [mw, mh] = SIZE[name], w = Math.round(mw * k), h = Math.round(mh * k), img = await plate("paper"), [px, py] = PAPER[name], l = layer(w, h);
  const a = pixels(img, w, h, [px, py, mw * PLATE, mh * PLATE]), b = pixels(img, w, h, [px, py + 1915, mw * PLATE, mh * PLATE]);
  paint(l, print, [0, 0, mw, mh], k, (q) => lin(a[((q / 3) | 0) * 4 + (q % 3)]) * LIT, (q) => lin(b[((q / 3) | 0) * 4 + (q % 3)]));
  return l;
}

/** 出图。prints 是每块纸印好的图；回 { 名字: base64 } */
export async function make({ prints, shell: name, seen, k = 8, on }) {
  const p = {}, out = {};
  for (const [n, url] of Object.entries(prints)) p[n] = await load(url);
  const parts = (z) => ({ sleeve: p.sleeve && paper("sleeve", p.sleeve, z), "sleeve-spine": p["sleeve-spine"] && paper("sleeve-spine", p["sleeve-spine"], z), tape: face({ shell: name, seen, label: p.label }, z), "tape-spine": side({ shell: name, label: p["spine-label"] }, z), card: p.card && paper("card", p.card, z) });
  const all = async (o) => Object.fromEntries((await Promise.all(Object.entries(o).filter(([, v]) => v).map(async ([n, v]) => [n, await v]))));
  for (const [n, l] of Object.entries(await all(parts(k)))) {
    out[n] = await cutout(l, 0.8);
    if (n.startsWith("tape")) out[`${n}-dark`] = await cutout(l, 0.08);
  }
  const image = on && (await load(on));
  out.sheet = await sheet(await all(parts(5)), 5, image);
  out.small = await small(await all(parts(3)), 3, image);
  return out;
}

/** 摆成一张：左边纸套和脊，右边带子、脊、索引卡 */
async function sheet(l, k, image) {
  const gap = 9 * k, pad = 13 * k, left = ["sleeve", "sleeve-spine"].filter((n) => l[n]), right = ["tape", "tape-spine", "card"].filter((n) => l[n]);
  const lw = left.reduce((s, n) => s + l[n].w, 0) + gap * Math.max(0, left.length - 1), lh = Math.max(0, ...left.map((n) => l[n].h)), rw = Math.max(...right.map((n) => l[n].w)), rh = right.reduce((s, n) => s + l[n].h, 0) + gap * (right.length - 1);
  const W = pad * 2 + lw + (left.length ? gap * 1.6 : 0) + rw, H = pad * 2 + Math.max(lh, rh), g = ground(Math.round(W), Math.round(H), { image });
  const drop = (n, x, y) => { shadow(g, Math.round(x), Math.round(y), l[n].w, l[n].h, k); put(g, l[n], x, y); };
  let x = pad, y = (H - rh) / 2;
  for (const n of left) { drop(n, x, (H - lh) / 2); x += l[n].w + gap; }
  for (const n of right) { drop(n, W - pad - rw, y); y += l[n].h + gap; }
  return picture(g);
}

/** 缩到聊天里那么大：收着、打开，浅的底、深的底各看一眼 */
async function small(l, k, image) {
  const pad = 40, W = l.tape.w + pad * 2, H = pad * 3 + l["tape-spine"].h + l.tape.h, two = ground(W * 2, H);
  for (const [i, tone] of [[0, image ? { image } : {}], [1, { color: [34, 32, 36], to: [18, 17, 20] }]]) {
    const g = ground(W, H, tone);
    shadow(g, pad, pad, l["tape-spine"].w, l["tape-spine"].h, k); put(g, l["tape-spine"], pad, pad);
    shadow(g, pad, pad * 2 + l["tape-spine"].h, l.tape.w, l.tape.h, k); put(g, l.tape, pad, pad * 2 + l["tape-spine"].h);
    for (let y = 0; y < H; y++) two.px.set(g.px.subarray(y * W * 3, (y + 1) * W * 3), (y * W * 2 + i * W) * 3);
  }
  return picture(two);
}

/** 壳色表：每种壳一卷，标签空着，下面写名字；越往后带子走得越多 */
export async function chart(own = []) {
  const names = [...SHELLS, ...own], k = 2.4, cols = 4, w = Math.round(187 * k), h = Math.round(103 * k), gap = 30, cw = w + gap, ch = h + 66, W = cols * cw + gap, H = Math.ceil(names.length / cols) * ch + gap, g = ground(W, H);
  for (const [i, n] of names.entries()) { const x = gap + (i % cols) * cw, y = gap + Math.floor(i / cols) * ch; shadow(g, x, y, w, h, k); put(g, await face({ shell: n, seen: i / Math.max(1, names.length - 1) }, k), x, y); }
  const img = new Image(); img.src = `data:image/png;base64,${await picture(g)}`; await img.decode();
  const o = new OffscreenCanvas(W, H), d = o.getContext("2d"); d.drawImage(img, 0, 0); d.fillStyle = "#4a423b"; d.font = "500 19px 'Avenir Next', 'Segoe UI', 'Noto Sans', sans-serif"; d.textAlign = "center";
  for (const [i, n] of names.entries()) d.fillText(n, gap + (i % cols) * cw + w / 2, gap + Math.floor(i / cols) * ch + h + 34);
  const bytes = new Uint8Array(await (await o.convertToBlob({ type: "image/png" })).arrayBuffer()); let s = ""; for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768)); return btoa(s);
}
