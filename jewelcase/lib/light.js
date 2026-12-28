// 合成用的几样小工具，在网页里跑。颜色一律按线性光算。
//
// 一层 layer = { w, h, mul, add }：放到任何底子上，都是 底子 × mul + add。
// 透明的塑料 mul 有颜色、add 是它自己的光；不透明的纸 mul 是零，add 就是纸。

const LIN = Float32Array.from({ length: 256 }, (_, i) => { const c = i / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
export const lin = (byte) => LIN[byte];
export const enc = (v) => (v <= 0 ? 0 : v >= 1 ? 255 : 255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055));
export const clamp = (v, a = 0, b = 1) => (v < a ? a : v > b ? b : v);

export async function load(url) {
  const img = new Image();
  img.src = url;
  await img.decode();
  return img;
}

/** 一张图（或它的一截 [x, y, w, h]）缩放到 w × h，回像素 */
export function pixels(img, w, h, crop) {
  const c = new OffscreenCanvas(w, h), g = c.getContext("2d", { willReadFrequently: true });
  g.imageSmoothingQuality = "high";
  g.drawImage(img, ...(crop || [0, 0, img.naturalWidth || img.width, img.naturalHeight || img.height]), 0, 0, w, h);
  return g.getImageData(0, 0, w, h).data;
}

export const layer = (w, h) => ({ w, h, mul: new Float32Array(w * h * 3).fill(1), add: new Float32Array(w * h * 3) });

/** 一块底：纯色，或者一张图铺满 */
export function ground(w, h, { color = [201, 193, 183], to = [176, 167, 157], image } = {}) {
  const px = new Float32Array(w * h * 3);
  if (image) {
    const iw = image.naturalWidth, ih = image.naturalHeight, k = Math.max(w / iw, h / ih), cw = w / k, ch = h / k, d = pixels(image, w, h, [(iw - cw) / 2, (ih - ch) / 2, cw, ch]);
    for (let i = 0, j = 0; j < d.length; j += 4, i += 3) for (let c = 0; c < 3; c++) px[i + c] = LIN[d[j + c]];
    return { w, h, px };
  }
  for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i += 3) { const t = clamp(0.62 * (y / h) + 0.38 * (x / w)); for (let c = 0; c < 3; c++) px[i + c] = LIN[Math.round(color[c] + (to[c] - color[c]) * t)]; }
  return { w, h, px };
}

/** 盒子底下的影子：挨着的一道窄的，往右下一片软的。单位毫米，k 是每毫米几个像素 */
export function shadow(g, x, y, w, h, k, strength = 1) {
  const soft = (v, a, b, s) => { const f = (t) => 1 / (1 + Math.exp((-1.702 * t) / s)); return f(v - a) - f(v - b); };
  const one = (dx, dy, s, amount) => {
    const x0 = x + dx * k, y0 = y + dy * k, sg = s * k, pad = Math.ceil(sg * 5);
    const xs = Float32Array.from({ length: g.w }, (_, i) => soft(i + 0.5, x0, x0 + w, sg)), Y0 = Math.max(0, Math.floor(y0 - pad)), Y1 = Math.min(g.h, Math.ceil(y0 + h + pad)), X0 = Math.max(0, Math.floor(x0 - pad)), X1 = Math.min(g.w, Math.ceil(x0 + w + pad));
    for (let j = Y0; j < Y1; j++) { const v = soft(j + 0.5, y0, y0 + h, sg) * amount * strength; for (let i = X0; i < X1; i++) { const m = 1 - v * xs[i], p = (j * g.w + i) * 3; g.px[p] *= m; g.px[p + 1] *= m; g.px[p + 2] *= m; } }
  };
  one(0.9, 1.7, 2.3, 0.26);
  one(0.2, 0.4, 0.45, 0.26);
}

/** 把一层放到底上，左上角在 (x, y) */
export function put(g, l, x, y) {
  x = Math.round(x); y = Math.round(y);
  for (let j = Math.max(0, -y); j < Math.min(l.h, g.h - y); j++) for (let i = Math.max(0, -x); i < Math.min(l.w, g.w - x); i++) { const p = ((y + j) * g.w + x + i) * 3, q = (j * l.w + i) * 3; for (let c = 0; c < 3; c++) g.px[p + c] = g.px[p + c] * l.mul[q + c] + l.add[q + c]; }
}

async function png(w, h, fill) {
  const c = new OffscreenCanvas(w, h), g = c.getContext("2d"), d = g.createImageData(w, h);
  fill(d.data);
  g.putImageData(d, 0, 0);
  const bytes = new Uint8Array(await (await c.convertToBlob({ type: "image/png" })).arrayBuffer());
  let s = "";
  for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768));
  return btoa(s);
}

/** 底子连同上面的东西，存成一张不透明的 PNG（base64） */
export const picture = (g) => png(g.w, g.h, (d) => { let n = 7; for (let i = 0, j = 0; j < d.length; j += 4, i += 3) { n = (n * 1103515245 + 12345) & 0x7fffffff; const t = n / 0x7fffffff; for (let c = 0; c < 3; c++) d[j + c] = enc(g.px[i + c]) + t; d[j + 3] = 255; } });

/** 一层存成带透明的 PNG。壳是有颜色的，一个透明度装不下三个颜色，所以认准一种底子的深浅来配：放在 on 那么亮的底上，跟真的合出来一样 */
export const cutout = (l, on = 0.8) => png(l.w, l.h, (d) => {
  const b = lin(Math.round(on * 255)), out = [0, 0, 0];
  for (let i = 0, j = 0; j < d.length; j += 4, i += 3) {
    let a = 1 - ((l.mul[i] + l.mul[i + 1] + l.mul[i + 2]) / 3) ** 0.6;
    for (let c = 0; c < 3; c++) { out[c] = enc(b * l.mul[i + c] + l.add[i + c]) / 255; a = Math.max(a, 1 - out[c] / Math.max(on, 1e-3), on < 1 ? (out[c] - on) / (1 - on) : 0); }
    a = clamp(a);
    for (let c = 0; c < 3; c++) d[j + c] = a > 0.002 ? 255 * clamp((out[c] - on * (1 - a)) / a) + 0.5 : 0;
    d[j + 3] = 255 * a + 0.5;
  }
});
