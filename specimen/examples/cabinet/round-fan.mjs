// 绢面团扇。双层素绢绷在细竹圈上，斑竹做柄，柄尾缠一截紫丝绦；正面一枝金铃菊，一朵开足、一朵半开，叶脚一个小「九」。
// 看这几笔：扇面是一个圆，素绢透一点光，织纹极淡；花是一团圆圆的金黄，叶子墨青、点出来的；柄有节、有褐斑，底下垂一小截穗。

import { Scene } from "./lib/scene.mjs";
import { clamp, smoothstep, noise2, noise1, rng, blobPts, crSegments, segsFlatten, inside } from "./lib/geom.mjs";
import { contour, hatch2, line } from "./lib/engrave.mjs";
import { alpha, glow, wash } from "./lib/palette.mjs";
import { plateShadow } from "./lib/shadow.mjs";
import { plate } from "./lib/plate.mjs";

function pathOf(poly) {
  let d = `M${poly[0][0].toFixed(1)} ${poly[0][1].toFixed(1)}`;
  for (let i = 1; i < poly.length; i++) d += `L${poly[i][0].toFixed(1)} ${poly[i][1].toFixed(1)}`;
  return d + "Z";
}
const smooth = (pts, closed = false, t = 0.8) => {
  const out = segsFlatten(crSegments(pts, closed, t), 0.7);
  return closed ? out.slice(0, -1) : out;
};

function linanFan() {
  const s = new Scene({ w: 200, h: 262, ground: 248, name: "round-fan" });
  // 整柄扇绕 (100, 150) 转一点，斜着立
  const ROT = (-12 * Math.PI) / 180, PC = [100, 150];
  const R = (p) => {
    const dx = p[0] - PC[0], dy = p[1] - PC[1];
    return [PC[0] + dx * Math.cos(ROT) - dy * Math.sin(ROT), PC[1] + dx * Math.sin(ROT) + dy * Math.cos(ROT)];
  };
  const Rs = (pts) => pts.map(R);
  const FC = [100, 82], FR = 60, FRY = 62;
  const circ = (rx, ry, n = 90) => Array.from({ length: n }, (_, i) => {
    const t = (i / n) * Math.PI * 2;
    return [FC[0] + Math.cos(t) * rx, FC[1] + Math.sin(t) * ry];
  });
  plateShadow(s, { cx: 118, y: 246, rx: 70, ry: 9, seed: 19 });

  // ── 柄：斑竹，有节、褐斑；柄尾缠紫丝绦，垂一截穗 ──
  const hTop = 142, hBot = 236, hw = 3.4;
  const handle = Rs([[100 - hw, hTop], [100 + hw, hTop], [100 + hw * 0.92, hBot], [100 - hw * 0.92, hBot]]);
  s.fill(pathOf(handle), wash("#D2B47A", "#5A4A2E", 0.92, 0.96));
  const hTone = (p) => {
    const q = R([p[0], p[1]]); void q;
    return 0.3;
  };
  void hTone;
  s.lines2(hatch2({ region: handle, angle: 78, gap: 0.7, tone: (p) => clamp(0.25 + 0.5 * smoothstep(-1, 1, (p[0] - (100 + (p[1] - 150) * Math.tan(-ROT))) / hw)), w0: 0.08, w1: 0.4, th: 0.25, seed: 3 }, { th: 0.55, w1: 0.26 }),
    "line", "line", { oDay: 0.6, oNight: 0.4 });
  // 褐斑（湘妃竹）
  const r = rng(7);
  for (let i = 0; i < 9; i++) {
    const y = hTop + 8 + r() * (hBot - hTop - 30);
    const c = R([100 + (r() - 0.5) * hw * 1.2, y]);
    s.fill(pathOf(blobPts(c[0], c[1], 1.1 + r() * 0.9, 1.6 + r() * 1.2, { n: 10, rough: 0.35, seed: 20 + i, rotA: ROT })), wash("#7A4A26", "#3A2414", 0.75, 0.8));
  }
  // 竹节：两道
  for (const y of [170, 204]) s.lines([line(Rs([[100 - hw - 0.3, y], [100 + hw + 0.3, y]]), { w: 0.8, taper: 0.5 }), line(Rs([[100 - hw, y + 1.4], [100 + hw, y + 1.4]]), { w: 0.4, taper: 0.5 })], "line", { o: [0.7, 0.55] });
  s.polys([contour(handle, { w: 0.35, wDark: 0.8, seed: 5 })], "line", { v: "d", o: 0.8 });
  // 紫丝绦：柄尾缠几圈，下面垂一截穗
  for (let k = 0; k < 6; k++) {
    const y = 214 + k * 2.6;
    s.lines([line(Rs([[100 - hw - 0.6, y + 0.8], [100 + hw + 0.6, y - 0.6]]), { w: 1.8, taper: 0.4, wEnd: 1.8 })], wash("#7A3E8C", "#4A2A5A", 0.92, 0.9));
    s.lines([line(Rs([[100 - hw, y + 0.2], [100 + hw * 0.2, y - 0.4]]), { w: 0.5, taper: 0.5 })], glow("#F2D8FF", "#C8A0E0", 0.55, 0.35));
  }
  const tassel = [];
  for (let k = -3; k <= 3; k++) {
    const pts = smooth([[100 + k * 0.5, 232], [101 + k * 1.1, 240], [102.5 + k * 1.5, 248]]);
    tassel.push(line(Rs(pts), { w: 0.6, taper: 4 }));
  }
  s.lines(tassel, wash("#7A3E8C", "#5A3A6A", 0.85, 0.85));
  s.fill(pathOf(Rs(blobPts(100, 233, 2.4, 1.8, { n: 10, rough: 0.1, seed: 9 }))), wash("#6A2E7C", "#4A2A5A", 0.95, 0.9));

  // ── 扇面：双层素绢，米白，透一点光 ──
  const face = Rs(circ(FR, FRY));
  s.fill(pathOf(face.map(([x, y]) => [x + 2.2, y + 3])), [alpha("#3A2A20", 0.12), alpha("#000000", 0.3)], { only: "plate" });
  s.fill(pathOf(face), wash("#F4EEDF", "#4E4A40", 0.92, 0.95));
  s.clip(pathOf(face), () => {
    // 透光：左上亮一片，右下一点暖的暗
    s.group({ b: 10 }, () => s.fill(pathOf(Rs(blobPts(84, 62, 34, 30, { n: 18, rough: 0.2, seed: 11 }))), glow("#FFFFFF", "#E8E0D0", 0.5, 0.18)));
    s.group({ b: 12 }, () => s.fill(pathOf(Rs(blobPts(122, 108, 34, 26, { n: 18, rough: 0.2, seed: 13 }))), wash("#D8C8A8", "#2E2A22", 0.25, 0.3)));
    // 绢的织纹：经纬两向极淡的细线
    const weave = [];
    for (let k = -14; k <= 14; k++) {
      weave.push(line(Rs([[FC[0] - 70, FC[1] + k * 4.4], [FC[0] + 70, FC[1] + k * 4.4]]), { w: 0.18, taper: 0.5 }));
      weave.push(line(Rs([[FC[0] + k * 4.4, FC[1] - 70], [FC[0] + k * 4.4, FC[1] + 70]]), { w: 0.18, taper: 0.5 }));
    }
    s.lines(weave, [alpha("#B8A888", 0.28), alpha("#9A9284", 0.16)]);
  });

  // ── 画：折枝的金铃菊 —— 枝从扇面左下的边外伸进来，弯着往右上；整幅画裁在扇面里 ──
  s.clip(pathOf(face), () => {
    const stem = smooth([[36, 138], [54, 124], [74, 108], [92, 92], [104, 80], [112, 72]]);
    const twig = smooth([[74, 108], [70, 92], [68, 76], [67, 64]]);
    const twig2 = smooth([[92, 92], [104, 98], [116, 100]]);
    s.lines([line(Rs(stem), { w: 1.6, taper: 6, wEnd: 0.7 }), line(Rs(twig), { w: 1.0, taper: 6, wEnd: 0.4 }), line(Rs(twig2), { w: 0.8, taper: 5, wEnd: 0.3 })], wash("#3E4E36", "#8A9A78", 0.85, 0.7));
    // 叶子：墨青，菊叶深缺刻；叶面墨点，叶脉一道浅
    const leaf = (cx, cy, ang, len, wid, sd) => {
      const half = (t, side) => {
        const lobe = 1 + 0.42 * Math.sin(t * Math.PI * 3.2 + (side > 0 ? 0 : 1.1)) * (t > 0.12 && t < 0.92 ? 1 : 0);
        return wid * Math.sin(Math.PI * Math.pow(t, 0.85)) * lobe * (side > 0 ? 1 : 0.9);
      };
      const pts = [];
      for (let i = 0; i <= 30; i++) {
        const t = i / 30, w = half(t, 1);
        pts.push([cx + Math.cos(ang) * len * t - Math.sin(ang) * w, cy + Math.sin(ang) * len * t + Math.cos(ang) * w]);
      }
      for (let i = 30; i >= 0; i--) {
        const t = i / 30, w = -half(t, -1);
        pts.push([cx + Math.cos(ang) * len * t - Math.sin(ang) * w, cy + Math.sin(ang) * len * t + Math.cos(ang) * w]);
      }
      const poly = Rs(pts);
      s.fill(pathOf(poly), wash("#3E5A4E", "#7E9A88", 0.72, 0.55));
      const rr = rng(sd);
      const dots = [];
      for (let i = 0; i < 40; i++) {
        const t = 0.08 + rr() * 0.84, o = (rr() - 0.5) * wid * 1.3 * Math.sin(Math.PI * t);
        const p = R([cx + Math.cos(ang) * len * t - Math.sin(ang) * o, cy + Math.sin(ang) * len * t + Math.cos(ang) * o]);
        if (inside(p, poly)) dots.push(p[0], p[1], 0.35 + rr() * 0.55);
      }
      s.dots(dots, [alpha("#1E2E26", 0.7), alpha("#C8D8C0", 0.45)]);
      const vein = [];
      for (let i = 0; i <= 8; i++) vein.push(R([cx + Math.cos(ang) * len * (i / 8) * 0.88, cy + Math.sin(ang) * len * (i / 8) * 0.88]));
      s.lines([line(vein, { w: 0.4, taper: 3 })], [alpha("#A8BCA8", 0.7), alpha("#D8E4D0", 0.5)]);
      s.polys([contour(poly, { w: 0.2, wDark: 0.45, seed: sd })], [alpha("#1E2E26", 1), alpha("#D8E4D0", 1)], { o: [0.6, 0.45] });
    };
    leaf(54, 124, Math.PI * 1.12, 24, 7.5, 21);
    leaf(60, 120, Math.PI * 1.78, 22, 7, 22);
    leaf(80, 102, Math.PI * 0.06, 21, 6.8, 23);
    leaf(72, 98, Math.PI * 1.22, 18, 6, 24);
    leaf(96, 88, Math.PI * 1.68, 17, 5.6, 25);
    leaf(69, 82, Math.PI * 1.05, 14, 4.8, 26);
    leaf(108, 98, Math.PI * 0.3, 13, 4.6, 27);
    // 花：开足的一朵（金铃，圆圆一团），半开的一朵还裹着苞
    const flower = (cx, cy, rad, open, sd) => {
      const c = R([cx, cy]);
      s.group({ b: 1.2 }, () => s.fill(pathOf(blobPts(c[0], c[1], rad * 1.05, rad, { n: 28, rough: 0.06, seed: sd })), wash("#E8B030", "#C89A40", 0.75, 0.7)));
      s.fill(pathOf(blobPts(c[0], c[1], rad, rad * 0.95, { n: 28, rough: 0.07, seed: sd })), wash("#F2C23E", "#D8A848", 0.88, 0.8));
      const rr = rng(sd + 3);
      const fl = [];
      const n = Math.round(rad * rad * (open ? 1.5 : 1.0));
      for (let i = 0; i < n; i++) {
        const a = rr() * Math.PI * 2, d = Math.sqrt(rr()) * rad * 0.95;
        fl.push([c[0] + Math.cos(a) * d, c[1] + Math.sin(a) * d, 0.6 + 0.35 * rr()]);
      }
      s.dots(fl.flatMap(([x, y, q]) => [x + 0.28, y + 0.32, q]), [alpha("#A8701A", 0.55), alpha("#6A4A14", 0.5)]);
      s.dots(fl.flatMap(([x, y, q]) => [x - 0.15, y - 0.2, q * 0.6]), glow("#FFE89A", "#FFE29A", 0.55, 0.4));
      s.lines([line(Array.from({ length: 16 }, (_, i) => { const t = -0.3 + (i / 15) * 2.0; return [c[0] + Math.cos(t) * rad * 0.9, c[1] + Math.sin(t) * rad * 0.88]; }), { w: 1.6, taper: 4 })], [alpha("#9A6418", 0.42), alpha("#5A3C10", 0.4)]);
      if (!open) {
        const bract = [];
        for (let k = 0; k < 6; k++) {
          const a = Math.PI * 0.5 + (k - 2.5) * 0.42;
          bract.push(line([[c[0] + Math.cos(a) * rad * 0.15, c[1] + Math.sin(a) * rad * 0.15 + rad * 0.55], [c[0] + Math.cos(a) * rad * 1.08, c[1] + Math.sin(a) * rad * 1.05]], { w: 1.9, taper: 2, wEnd: 0.4 }));
        }
        s.lines(bract, wash("#4E6A50", "#8AA478", 0.85, 0.7));
      }
      s.polys([contour(blobPts(c[0], c[1], rad, rad * 0.95, { n: 28, rough: 0.07, seed: sd }), { w: 0.3, wDark: 0.6, seed: sd })], [alpha("#8A5A12", 1), alpha("#E8C878", 1)], { o: [0.6, 0.5] });
    };
    flower(114, 68, 15, true, 31);
    flower(67, 58, 8.6, false, 33);
    // 叶脚一个小「九」
    const jc = R([84, 121]);
    const S9 = (x, y) => [jc[0] + x * 4.4, jc[1] + y * 4.4];
    s.lines([
      line([S9(-0.1, -0.9), S9(-0.2, -0.2), S9(-0.55, 0.65)], { w: 0.6, taper: 1.2 }),
      line([S9(-0.75, -0.3), S9(0.35, -0.42), S9(0.42, 0.1), S9(0.32, 0.6), S9(0.62, 0.55), S9(0.8, 0.32)], { w: 0.55, taper: 1.2 }),
    ], [alpha("#2A2220", 0.85), alpha("#D8CEC0", 0.6)]);
  });

  // ── 细竹圈 ──
  const hoopO = Rs(circ(FR + 1.2, FRY + 1.2));
  const hoopMid = Rs(circ(FR, FRY, 120));
  s.lines([line([...hoopMid, hoopMid[0], hoopMid[1]], { w: 2.5, taper: 0.01, wEnd: 2.5 })], wash("#B8935A", "#5A4628", 0.92, 0.95));
  s.lines([line(Rs(circ(FR + 0.2, FRY + 0.2, 60).slice(30, 52)), { w: 0.6, taper: 6 })], glow("#FFF2D0", "#E8D2A0", 0.7, 0.45));
  s.contour2({ day: contour(hoopO, { w: 0.35, wDark: 0.9, seed: 41 }), night: contour(hoopO, { w: 0.2, wDark: 0.5, seed: 41, flip: true }) }, "line", "line", { oDay: 0.8, oNight: 0.7 });
  // 扇面跟柄接头：一小截竹夹
  const clamp0 = Rs([[96, 138], [104, 138], [103.5, 147], [96.5, 147]]);
  s.fill(pathOf(clamp0), wash("#A88452", "#5A4628", 0.92, 0.95));
  s.polys([contour(clamp0, { w: 0.3, wDark: 0.7, seed: 43 })], "line", { v: "d", o: 0.75 });
  void noise1;
  void noise2;
  return s;
}

export default () => plate(linanFan(), "round-fan");
