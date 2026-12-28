// 纸上那一小片影子：一团化开的淡色，上头几十道横线。两边要在画框里自己淡出去，伸出去了就收窄。

import { clamp } from "./geom.mjs";
import { hatch } from "./engrave.mjs";
import { alpha } from "./palette.mjs";

export function plateShadow(s, { cx, y, rx, ry = null, seed = 5, dir = 1, z = null }) {
  const RY = ry ?? rx * 0.16;
  s.later(([x0, , x1]) => {
    // 两边都要在画框里自己淡出去：伸出去了就收窄，再把中心往里挪一点
    const c = cx + dir * rx * 0.12, a = Math.max(c - rx, x0 + 2), b = Math.min(c + rx, x1 - 2);
    if (b - a < 2 * rx - 0.01) {
      rx = (b - a) / 2;
      cx = (a + b) / 2 - dir * rx * 0.12;
    }
    const o = { only: "plate" };
    if (z) o.z = z;
    s.rgrad(null, [cx + dir * rx * 0.12, y], rx, [[0, [alpha("#4A382A", 0.26), alpha("#000000", 0.55)]], [0.7, [alpha("#4A382A", 0.08), alpha("#000000", 0.18)]], [1, [alpha("#4A382A", 0), alpha("#000000", 0)]]],
      { ...o, scale: [1, RY / rx] });
    const ring = [];
    for (let i = 0; i < 40; i++) {
      const t = (i / 40) * Math.PI * 2;
      ring.push([cx + dir * rx * 0.1 + Math.cos(t) * rx * 0.86, y + Math.sin(t) * RY * 0.8]);
    }
    const tone = (q) => {
      const dx = (q[0] - cx - dir * rx * 0.1) / (rx * 0.86), dy = (q[1] - y) / (RY * 0.8);
      return clamp(0.85 - Math.hypot(dx, dy) * 0.75);
    };
    s.lines(hatch({ region: ring, angle: 0, gap: 1.5, tone, w0: 0.12, w1: 0.5, th: 0.18, taper: 4, seed, wobble: 0.15 }), "line3", { ...o, v: "d", o: 0.75 });
  });
}
