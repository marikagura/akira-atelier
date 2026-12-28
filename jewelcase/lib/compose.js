// 一只 CD 盒怎么合起来。纸由 design.html 画，盒子和光在 plates/case.webp 里。
import { clamp, cutout, ground, layer, lin, load, picture, pixels, put, shadow } from "./light.js";

const PLATE = 10;   // 底片每毫米几个像素
// 每一面：在底片里从哪一行起，多大，纸放在哪几处
const FACES = {
  front: { row: 0, size: [142, 125], slots: [["tray", 1.3, 5.4, 14.8, 114.2], ["edge", 134, 3.4, 6.6, 118.2], ["cover", 16, 2.5, 120, 120]], round: 1.1 },
  back: { row: 1250, size: [142, 125], slots: [["back", 1.4, 3.4, 139.2, 118.2]], round: 1.1 },
  spine: { row: 2500, size: [125, 10.4], slots: [["spine", 5, 0.2, 115, 10]], round: 0.8 },
  side: { row: 2604, size: [142, 10.4], slots: [], round: 0.8 },   // 上下那两条窄边，转起来才看得见
};
// 浅的底、深的底，塑料看着不一样：雾有多重、反光和亮边有多亮
const LOOK = { light: { haze: 0.15, gloss: 3.2, rim: 1 }, dark: { haze: 0.012, gloss: 1.5, rim: 0.22 } };

let plate;
const strength = (c) => (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) ** 0.5;

/** 一面。prints 是读好的图，mode 是放在浅底还是深底上 */
export async function face(name, prints, k, mode = "light") {
  plate ||= load("/skill/plates/case.webp");
  const f = FACES[name], [mw, mh] = f.size, w = Math.round(mw * k), h = Math.round(mh * k), d = pixels(await plate, w, h, [0, f.row, mw * PLATE, mh * PLATE]), l = layer(w, h), look = LOOK[mode];
  const thin = name === "spine" ? [1.25, 0.6] : [1, 1], paper = prints.color || [0.2, 0.2, 0.2];
  for (let i = 0, j = 0; j < d.length; j += 4, i += 3) {
    const m = lin(d[j]), g = lin(d[j + 1]), rim = lin(d[j + 2]) * look.rim;
    for (let c = 0; c < 3; c++) { l.mul[i + c] = m; l.add[i + c] = name === "side" ? look.haze * 1.1 + paper[c] * g * 0.5 + rim : look.haze * thin[0] + g * look.gloss * thin[1] + rim; }
  }
  for (const [n, x, y, sw, sh] of f.slots) {
    const print = prints[n];
    if (!print) continue;
    const X0 = Math.floor(x * k), Y0 = Math.floor(y * k), X1 = Math.min(w, Math.ceil((x + sw) * k)), Y1 = Math.min(h, Math.ceil((y + sh) * k)), pw = Math.round(sw * k), ph = Math.round(sh * k), p = pixels(print, pw, ph);
    // 封面越深，斜的那道反光收得越轻，不然会蒙上一层灰
    let sum = 0;
    for (let q = 0; q < p.length; q += 64) sum += strength([lin(p[q]), lin(p[q + 1]), lin(p[q + 2])]);
    const sheen = 0.45 + 0.8 * clamp((sum / (p.length / 64) - 0.3) / 0.3);
    for (let j = Y0; j < Y1; j++) for (let i = X0; i < X1; i++) {
      const cover = clamp(Math.min(i + 1 - x * k, (x + sw) * k - i, 1)) * clamp(Math.min(j + 1 - y * k, (y + sh) * k - j, 1)), o = (j * w + i) * 3, e = (j * w + i) * 4, q = (clamp(Math.round(j - y * k), 0, ph - 1) * pw + clamp(Math.round(i - x * k), 0, pw - 1)) * 4;
      for (let c = 0; c < 3; c++) { const v = lin(p[q + c]) * lin(d[e]) + lin(d[e + 1]) * sheen + lin(d[e + 2]) * look.rim; l.add[o + c] = l.add[o + c] * (1 - cover) + v * cover; l.mul[o + c] *= 1 - cover; }
    }
  }
  const r = f.round * k;
  for (let j = 0, o = 0; j < h; j++) for (let i = 0; i < w; i++, o += 3) {
    const dx = Math.max(r - i - 0.5, i + 0.5 - (w - r), 0), dy = Math.max(r - j - 0.5, j + 0.5 - (h - r), 0), on = dx && dy ? clamp(r - Math.hypot(dx, dy) + 0.5) : 1;
    if (on < 1) for (let c = 0; c < 3; c++) { l.mul[o + c] = 1 - on * (1 - l.mul[o + c]); l.add[o + c] *= on; }
  }
  return l;
}

/** 出图。prints 是每块纸印好的图；回 { 名字: base64 } */
export async function make({ prints, k = 8, on }) {
  const p = {}, out = {};
  for (const [n, url] of Object.entries(prints)) p[n] = await load(url);
  if (p.spine) p.color = average(p.spine);
  p.tray ||= flat(p.color || [0.1, 0.1, 0.1]);
  p.edge = p.tray;
  const names = ["front", "back", "spine", "side"].filter((n) => n === "side" || p[{ front: "cover", back: "back", spine: "spine" }[n]]);
  for (const n of names) for (const [mode, tone, tail] of [["light", 0.8, ""], ["dark", 0.08, "-dark"]]) out[n + tail] = await cutout(await face(n, p, k, mode), tone);
  const image = on && (await load(on)), dim = image && tone(image) < 0.12 ? "dark" : "light";
  out.sheet = await sheet(p, names, 5, image, dim);
  out.small = await small(p, names, 3, image, dim);
  return out;
}

function average(img) {
  const d = pixels(img, 40, 6), s = [0, 0, 0];
  for (let i = 0; i < d.length; i += 4) for (let c = 0; c < 3; c++) s[c] += lin(d[i + c]) / (d.length / 4);
  return s;
}
const tone = (img) => { const [r, g, b] = average(img); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
function flat(color) {
  const c = new OffscreenCanvas(8, 8), g = c.getContext("2d");
  g.fillStyle = `rgb(${color.map((v) => Math.round(255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055))).join(" ")})`;
  g.fillRect(0, 0, 8, 8);
  return c;
}

/** 摆成一张：正面、背面并排，脊在下面 */
async function sheet(p, names, k, image, mode) {
  const l = {}, pad = 13 * k, gap = 9 * k;
  for (const n of names.filter((n) => n !== "side")) l[n] = await face(n, p, k, mode);
  const top = ["front", "back"].filter((n) => l[n]), W = pad * 2 + top.reduce((s, n) => s + l[n].w, 0) + gap * Math.max(0, top.length - 1), H = pad * 2 + 125 * k + (l.spine ? gap + l.spine.h : 0), g = ground(Math.round(W), Math.round(H), { image });
  let x = pad;
  for (const n of top) { shadow(g, Math.round(x), Math.round(pad), l[n].w, l[n].h, k); put(g, l[n], x, pad); x += l[n].w + gap; }
  if (l.spine) { const X = Math.round(pad + (l.front ? (l.front.w - l.spine.w) / 2 : 0)), Y = Math.round(pad + 125 * k + gap); shadow(g, X, Y, l.spine.w, l.spine.h, k); put(g, l.spine, X, Y); }
  return picture(g);
}

/** 缩到聊天里那么大：收着、正面、背面，浅的底、深的底各看一眼 */
async function small(p, names, k, image, dim) {
  const pad = 40, w = Math.round(142 * k), H = pad * 4 + Math.round(10.4 * k) + Math.round(125 * k) * 2, W = w + pad * 2, two = ground(W * 2, H);
  for (const [i, mode, tone] of [[0, image ? dim : "light", image ? { image } : {}], [1, "dark", { color: [34, 32, 36], to: [18, 17, 20] }]]) {
    const g = ground(W, H, tone);
    let y = pad;
    for (const n of ["spine", "front", "back"]) if (names.includes(n)) { const l = await face(n, p, k, mode); shadow(g, pad, y, l.w, l.h, k); put(g, l, pad, y); y += l.h + pad; }
    for (let r = 0; r < H; r++) two.px.set(g.px.subarray(r * W * 3, (r + 1) * W * 3), (r * W * 2 + i * W) * 3);
  }
  return picture(two);
}
