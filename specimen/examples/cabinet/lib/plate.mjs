// 柜子的图层表 → lib/svg.mjs 认得的那一种，这样 scripts/draw.mjs 直接能出图。

const BLEND = { softLight: "soft-light", plusLighter: "plus-lighter" };
const css = (m) => (Array.isArray(m) ? m.map(css) : BLEND[m] ?? m);
const EVERYWHERE = "M-999 -999H1999V1999H-999Z";     // 渐变没给形状，就是铺满裁切组
const stops = (s) => s.map(([k, day, night]) => [k, [day, night]]);

/** 差值编码的刻线解开：每条线一串点、一串宽 */
function unpack({ n, p }) {
  let i = 0;
  return n.map((count) => {
    const pts = [], ws = [];
    let x = 0, y = 0, w = 0;
    for (let k = 0; k < count; k++, i += 3) {
      x += p[i];
      y += p[i + 1];
      w += p[i + 2];
      pts.push([x / 10, y / 10]);
      ws.push(w / 100);
    }
    return { pts, ws };
  });
}

function turn(l) {
  if (l.only === "jar") return null;                 // 只在瓶子里才画的
  const at = {};
  if (l.v) at.v = l.v;
  if (l.o !== undefined) at.o = l.o;
  if (l.m !== undefined) at.m = css(l.m);
  const inner = () => l.layers.map(turn).filter(Boolean);
  switch (l.t) {
    case "f": return { t: "fill", d: l.d, c: l.c, ...at };
    case "s": return { t: "stroke", d: l.d, c: l.c, w: l.w, ...at };
    case "hl": return { t: "lines", lines: unpack(l), c: l.c, ...at };
    case "dots": return { t: "dots", dots: l.p, c: l.c, ...at };
    case "lg": return { t: "lgrad", d: l.d ?? EVERYWHERE, a: l.p.slice(0, 2), b: l.p.slice(2), stops: stops(l.s), ...at };
    case "rg": return { t: "rgrad", d: l.d, at: l.p.slice(0, 2), r: l.p[2], stops: stops(l.s), scale: l.e ?? [1, 1], rot: l.r ?? 0, ...at };
    case "clip": return { t: "clip", d: l.d, layers: inner(), ...at };
    case "grp": return { t: "group", blur: l.b, layers: inner(), ...at };
  }
  throw new Error(`不认得的图层：${l.t}`);
}

export function plate(s, name) {
  s.settle();
  return { w: s.w, h: s.h, name, layers: s.layers.map(turn).filter(Boolean) };
}
