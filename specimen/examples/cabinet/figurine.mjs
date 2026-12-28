// 彩绘陶俑。塔纳格拉那一类的小像，二十来厘米高，前后两片合模压出来的；转过去看背面，背上有一个进窑透气的方孔。
// 看这几笔：外袍裹得紧，一道道褶从左肩散开，斜着拉到右边；下摆一道蓝边，底下露出粉色长衣的直褶；头发在帽子底下挽成一个髻，
// 右手举着扇子，从帽檐旁边露出来；彩绘剥落了几处，露出底下橙色的陶。

import { Scene } from "./lib/scene.mjs";
import { plateShadow } from "./lib/shadow.mjs";
import { B, graft, lay } from "./lib/graft.mjs";
import { plate } from "./lib/plate.mjs";

const { alpha, clamp, contour2, egg, engrave, engrave2, lathe, line, matte, melt, move, night, noise2, relief, rng, rod, slab, smoothOpen, smoothstep, stipple2, turn } = B;
const { sin, cos, abs, hypot, atan2, max, min, PI, pow } = Math;

function athensFigurine() {
  const W = 156, H = 250, s = new Scene({ w: W, h: H, ground: 236, name: "figurine" }), b = new B.Scene({ w: W, h: H });
  const CX = 76, CY = 230;
  plateShadow(s, { cx: 84, y: 234, rx: 54, ry: 7.5, seed: 33 });

  // ── 身子的截面：高 → 左右半宽、前后半厚、往左右偏多少（重心落在一条腿上，胯微微送出去） ──
  const BODY = [[9, 25, 17, 0], [30, 24, 16.4, 0], [56, 24.5, 17, -0.6], [84, 25.6, 18, -1.6], [104, 23.6, 16.4, -1], [122, 21.6, 14.4, 0], [142, 23.4, 14, 0.6], [155, 22.4, 12.4, 0.6], [164, 16, 10, 0.4], [170, 7.4, 7, 0.2], [176, 5.2, 5.4, 0.2]];
  const sect = (y) => {
    let i = 1;
    while (i < BODY.length - 1 && BODY[i][0] < y) i++;
    const p = BODY[i - 1], q = BODY[i], t = smoothstep(0, 1, clamp((y - p[0]) / (q[0] - p[0])));
    return [1, 2, 3].map((k) => p[k] + (q[k] - p[k]) * t);
  };
  const hem = (x) => 50 - 0.34 * x + 2.6 * sin(x * 0.12 + 0.6); // 外袍的下摆：左低右高地斜着
  /** 褶：外袍从右下往左肩拉，越靠肩越密；长衣是直褶 */
  const cloakFold = (x, y) => {
    const dx = x + 25, dy = y - 158, a = atan2(-dy, dx + 5), q = hypot(dx, dy);
    const u = a * 5.4 + 0.12 * noise2(q * 0.03, 2, 5), f = u - Math.floor(u);
    return (pow(sin(PI * pow(f, 0.7)), 1.6)) * smoothstep(4, 26, q) * (0.65 + 0.35 * noise2(a * 3, 1.5, 9));
  };
  const gownFold = (x, z, y) => {
    const a = atan2(x, z) * 4.6 + 0.22 * sin(y * 0.09), f = a - Math.floor(a);
    return pow(sin(PI * f), 0.8);
  };
  const body = (cloak) => (x, y, z) => {
    if (y > 184 || y < 4) return max(y - 180, 8 - y, 1);
    const [a, d, o] = sect(clamp(y, 9, 176)), k = hypot((x - o) / a, z / d), r0 = min(a, d);
    let g = (k - 1) * r0;
    if (g > 8) return g * 0.7;
    if (cloak) {
      g -= 2 + 3.6 * cloakFold(x - o, y) * smoothstep(168, 150, y);
      return max(g, hem(x) - y, y - 171) * 0.55;
    }
    return max(g - 2.4 * gownFold(x - o, z, y) * smoothstep(64, 30, y), 9 - y, y - 74) * 0.55;
  };
  // 右胳膊：袍子底下撑出来的肘，前臂伸出去举着扇
  const sleeve = melt(5, rod([20, 150, 2], [31, 124, 5], 8.6, 8), rod([31, 124, 5], [37, 143, 7], 7.4, 5.2));
  const vent = move(slab(10.5, 13, 16, 0.4), 0.8, 134, 16);
  const cloth = (x, y, z) => max(melt(4, body(true), (X, Y, Z) => sleeve(X, Y, Z) - 0.9 * sin((X * 0.5 + Y) * 0.6) ** 2)(x, y, z), -vent(x, y, z));
  const cavity = (x, y, z) => max(vent(x, y, z), z - 9.5); // 孔里头：黑的，空的
  const hand = melt(1.2, rod([37, 143, 7], [38.4, 151, 7.4], 3.5, 3.2), move(egg(3.6, 4.6, 3.6), 38.6, 153.4, 7.2));
  const neck = rod([0.4, 166, 0], [0.4, 180, -0.6], 5.4, 5);
  const HD = [0.6, 187.4, -1], head = move(egg(9.4, 11, 10), ...HD), bun = move(egg(5.6, 5, 4.8), 0.6, 185, 9.6), hair = melt(1.4, head, bun);
  // 托利亚帽：宽檐，尖顶，略往后仰
  const brim = lathe(smoothOpen([[0.3, 28], [1.5, 26.4], [2.6, 21], [4.6, 13], [7.4, 6.6], [10.4, 3.6], [18, 2], [26, 0.9], [29.4, -0.1], [30, -0.9], [29, -1.5], [20, -1], [8, -1.2], [0.5, -1.2]], 1, 0.6).poly);
  const hat = move(turn(turn(brim, "x", 7), "z", 5), 0.8, 194.6, -1);
  const plinth = move(slab(68, 9.4, 44, 0.8), 1, 4.7, 0);
  // 心形扇：薄薄一片，柄握在手里
  const FC = [40, 178, 6.6], fanTilt = (f) => turn(f, "z", -9);
  const heart = (x, y) => { const X = abs(x) / 12.6, Y = -(y - 1.5) / 12.6; const q = hypot(X, Y * 1.02 - 0.55 * pow(X, 0.62) + 0.08) - 0.86; return q * 11; };
  const fan = move(fanTilt((x, y, z) => max(heart(x, y), abs(z) - 0.9 + 0.02 * x * x * 0.2) * 0.7), ...FC), stick = rod([38.4, 150, 7.4], [40.6, 176, 6.8], 1.05, 0.9);

  const r = relief({ parts: { plinth, gown: body(false), fan, stick, hand, neck, cloth, cavity, hair, hat }, box: [-36, 0, -32, 56, 226, 32], cx: CX, cy: CY, elev: 8, px: 3.4, shadow: 0.42, skin: matte({ ambient: 0.02, amp: 0.98, rim: 0.08, crevice: 0.75 }) });
  const side = (o, a = 0.4) => {
    const q = B.bounds(o[0]);
    b.lgrad(null, [q.x0, 0], [q.x1, 0], [[0, [alpha("#FFFFFF", 0.55), alpha("#FFFFFF", 0.1)]], [0.4, [alpha("#FFFFFF", 0), alpha("#000000", 0)]], [1, [alpha("#6A4A30", a), alpha("#000000", 0.5)]]]);
  };
  const o = { w: 0.42, wDark: 1.15, day: { w1: 0.9, th: 0.25, gamma: 1.15 }, dark: { th: 0.42, w1: 0.55 } }, TERRA = "#CC8A5C";
  // ── 台座 ──
  lay(b, r, "plinth", { ...o, col: [TERRA, night(TERRA, 0.4)], tint: side, cut: (x, y, z) => y - 0.3 * z, step: 1.2, cross: (x) => x, crossTh: 0.6, seed: 1 });
  // ── 长衣（粉）──
  const gw = lay(b, r, "gown", { ...o, col: ["#EBB3B4", night("#EBB3B4", 0.42)], tint: (q) => side(q, 0.32), ink: ["#6A2E34", "#F6D2D4"], cut: (x, y, z) => atan2(x, z) * 25, step: 1.3, day: { w1: 0.95, th: 0.22 }, cross: (x, y) => y, crossTh: 0.7, seed: 2 });
  // ── 扇：柄、扇面淡青、边上一道红 ──
  lay(b, r, "stick", { ...o, col: ["#B88C52", night("#B88C52", 0.45)], cut: (x, y) => y, step: 1.1, w: 0.36, wDark: 0.8, seed: 3 });
  const fo = lay(b, r, "fan", { ...o, col: ["#B9D6CA", night("#B9D6CA", 0.4)], tint: (q) => side(q, 0.2), cut: (x, y) => y + 0.35 * x, step: 1.25, seed: 4 });
  const FP = (x, y) => { const a = (-9 * PI) / 180; return r.P(FC[0] + x * cos(a) - y * sin(a), FC[1] + x * sin(a) + y * cos(a), FC[2] + 0.9); };
  b.lines([-5, -3, -1, 1, 3, 5].map((k) => line([FP(k * 0.25, -9), FP(k * 0.95, 0), FP(k * 1.75, 8 - abs(k) * 0.5)], { w: 0.5, taper: 4 })), ["#456A5C", "#CFE6DC"], { o: 0.7, inside: fo });
  b.lines([line([...fo[0], fo[0][0]], { w: 1.5, taper: 0.2 })], ["#C2442F", "#C2604E"], { o: 0.85, inside: fo });
  // ── 手、颈 ──
  const skin = ["#EFCDB8", night("#EFCDB8", 0.42)];
  lay(b, r, "neck", { ...o, col: skin, tint: side, cut: (x, y) => y, step: 1.1, seed: 5 });
  // ── 外袍（米白）──
  const co = lay(b, r, "cloth", { ...o, col: ["#F4ECDC", night("#F4ECDC", 0.34)], tint: (q) => side(q, 0.34), cut: (x, y, z) => y * 0.94 + x * 0.36 - 0.1 * z, step: 1.36, cross: (x, y, z) => atan2(x, z) * 22 + 0.35 * y, crossTh: 0.7, seed: 6, least: 60 });
  // 下摆的蓝边：跟着褶子起伏
  const band = r.region((p) => { const q = p.y - hem(p.x); return clamp(0.5 + min(q - 1.1, 5 - q)); }, { part: "cloth", least: 2, soft: 0.3 });
  b.clip(co, () => band.forEach((q) => b.fill(q, [alpha("#4F78C2", 0.86), alpha("#6F92D0", 0.75)])));
  // 褶子的沟：从左肩散开，一道道拉到右边去。落在布面上的 z 从外往里探
  const onCloth = (x, y) => { let z = 30; for (; z > -4 && cloth(x, y, z) > 0.12; z -= 0.35); return z > -4 ? [x, y, z + 0.4] : null; };
  const creases = [1.35, 2.1, 2.95, 3.9, 4.8, 5.7, 6.5, 7.2].map((k, i) => {
    const a = k / 5.4, q0 = 10 + 5 * (i % 3), q1 = [40, 62, 78, 96, 108, 112, 104, 92][i];
    return Array.from({ length: 50 }, (_, m) => { const q = q0 + ((q1 - q0) * m) / 49, bow = 2.4 * sin((PI * m) / 49); return onCloth(-30 + q * cos(a) + bow * sin(a), 158 - q * sin(a) + bow * cos(a) * -1); }).filter(Boolean);
  });
  for (const [i, v3] of creases.entries()) for (const v of r.see(v3, 2.4)) {
    if (v.length < 6) continue;
    b.lines([line(v, { w: 1.15 - 0.06 * i, taper: 16, seed: i })], "line", { o: [0.88, 0.6], inside: co });
    b.lines([line(v.map(([x, y]) => [x + 0.5, y - 1.15]), { w: 1.1, taper: 18 })], [alpha("#FFFFFF", 0.85), alpha("#E8DCC0", 0.3)], { inside: co });
  }
  for (const q of band) b.rings2(contour2(q, { w: 0.3, wDark: 0.7, seed: 8 }), "line", "line", { oDay: 0.8, oNight: 0.55 });
  lay(b, r, "hand", { ...o, col: skin, tint: side, cut: (x, y) => y, step: 1.1, seed: 7 });

  // ── 背上的方孔：剜出来的，边不太直，里头是黑的 ──
  const hole = r.outline("cavity")[0] ?? [];
  if (hole.length) {
    b.fill(hole, ["#3B2015", "#120904"]);
    b.clip(hole, () => {
      const q = B.bounds(hole);
      b.fill([[q.x0, q.y0], [q.x1, q.y0], [q.x1, q.y0 + 3.4], [q.x0 + 3, q.y0 + 3.2], [q.x0 + 2.8, q.y1], [q.x0, q.y1]], ["#160A06", "#050201"]);
      b.lgrad(null, [q.x0, 0], [q.x1, 0], [[0.55, [alpha("#A8623C", 0), alpha("#6A3A22", 0)]], [1, [alpha("#B86E46", 0.85), alpha("#6A3A22", 0.7)]]]);
    });
    b.rings2(contour2(hole, { w: 1.3, wDark: 0.7, seed: 9, hole: true }), "line", "line", { oDay: 0.95, oNight: 0.8 });
    // 刀剜出来的陶边
    b.lines([line(hole.filter((p, i) => i % 1 === 0 && p[0] > B.bounds(hole).cx - 2).map(([x, y]) => [x + 0.9, y + 0.6]), { w: 0.9, taper: 6 })], [alpha("#E0A077", 0.9), alpha("#A46A48", 0.7)]);
  }

  // ── 头发、帽子 ──
  const ho = lay(b, r, "hair", { ...o, col: ["#9A5636", night("#9A5636", 0.5)], tint: (q) => side(q, 0.3), ink: ["#3A170C", "#E8B08C"], cut: (x, y, z) => atan2(x - HD[0], z + 3) * 13 + 0.12 * y, step: 1.15, day: { w1: 0.9, th: 0.12, floor: 0.12 }, seed: 10 });
  void ho;
  const RED = ["#C4402D", "#B9503E"], hc = lay(b, r, "hat", { ...o, col: ["#F6EFE0", night("#F6EFE0", 0.36)], tint: (q) => side(q, 0.32), cut: (x, y, z) => y * 1.1 - 0.28 * z + 0.1 * x, step: 1.12, seed: 11 });
  const local = (p) => { // 帽子自己的坐标：离轴多远、多高
    let [x, y, z] = [p.x - 0.8, p.y - 194.6, p.z + 1];
    const a = (5 * PI) / 180, c = (7 * PI) / 180;
    [x, y] = [x * cos(a) + y * sin(a), -x * sin(a) + y * cos(a)];
    [y, z] = [y * cos(c) + z * sin(c), -y * sin(c) + z * cos(c)];
    return [hypot(x, z), y];
  };
  for (const q of r.region((p) => { const [d, y] = local(p); return clamp(0.5 + max(d - 26.6, y - 19.4) * 0.9); }, { part: "hat", least: 1.5, soft: 0.3 })) {
    b.clip(hc, () => b.fill(q, [alpha(RED[0], 0.9), alpha(RED[1], 0.85)]));
    b.rings2(contour2(q, { w: 0.24, wDark: 0.5, seed: 12 }), "line", "line", { oDay: 0.7, oNight: 0.5 });
  }

  // ── 彩绘剥落：几处露出底下的陶 ──
  const rnd = rng(33);
  for (const [x, y, a, d, part] of [[-15, 96, 4.4, 3, "cloth"], [12, 74, 3, 4.6, "cloth"], [-19, 140, 2.4, 3.8, "cloth"], [-10, 26, 3.4, 5.4, "gown"], [15, 15, 5, 2.4, "gown"], [9, 158, 3.2, 1.8, "cloth"]]) {
    const q = r.P(x, y, 0), blob = B.blobPts(q[0], q[1] + 2.4, a, d, { n: 13, rough: 0.42, seed: 1 + ((rnd() * 90) | 0) }), clip = part === "cloth" ? co : gw;
    b.fill(blob, [alpha(TERRA, 0.95), night(TERRA, 0.46)]);
    b.dots2(stipple2({ region: blob, tone: () => 0.55, gap: 0.95, rMin: 0.13, rMax: 0.32, th: 0.1, seed: 5 }), "line", "line", { oDay: 0.6, oNight: 0.35, inside: clip });
    b.rings2(contour2(blob, { w: 0.24, wDark: 0.55, seed: 3 }), "line", "line", { oDay: 0.65, oNight: 0.4 });
  }
  void engrave; void engrave2; void abs;
  return graft(s, b);
}

export default () => plate(athensFigurine(), "figurine");
