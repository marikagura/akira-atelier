#!/usr/bin/env node
// 出一只 CD 盒：node scripts/make.mjs <design.html ...> [--out out] [--ppm 8] [--on 壁纸.jpg]
//
// 一个 design.html 是一套设计，里头几块 <section>，单位写毫米。
//   cover 封面 120×120   spine 脊 115×10，横着读   back 背面 139.2×118.2
//   tray  正面最左边透出来的那一条 14.8×114.2，不写就用脊的颜色          缺哪块就不出哪块
// 出在 <out>/<名字>/：
//   sheet.png 全套摆在一起   small.png 缩到聊天里那么大，浅底、深底各看一眼
//   front / back / spine / side .png 单件，透明底；带 -dark 的放在深色底上用
//   open.html 点一下从脊转成正面，再点翻到背面，再点收回去
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { openBrowser } from "../lib/browser.mjs";

const SKILL = resolve(dirname(fileURLToPath(import.meta.url)), ".."), MM = 96 / 25.4, PRINT = 12;   // 纸先按每毫米 12 点印
const { values: opt, positionals: files } = parseArgs({ allowPositionals: true, options: { out: { type: "string", default: "out" }, ppm: { type: "string", default: "8" }, on: { type: "string" } } });
if (!files.length) { console.error("用法：node scripts/make.mjs <design.html ...> [--out 目录] [--ppm 每毫米几个像素] [--on 壁纸.jpg]"); process.exit(1); }

for (const file of files) {
  const design = resolve(file), dir = dirname(design), name = basename(design) === "design.html" ? basename(dir) : basename(design, ".html"), out = join(resolve(opt.out), name), t0 = Date.now();
  mkdirSync(join(out, "prints"), { recursive: true });
  const b = await openBrowser({ design: dir, skill: SKILL, out, ...(opt.on && { on: dirname(resolve(opt.on)) }) });
  try {
    await b.goto(`/design/${encodeURIComponent(basename(design))}`, { scale: PRINT / MM, css: readFileSync(join(SKILL, "lib/page.css"), "utf8") });
    const page = await b.run(`(${inspect})()`);
    const parts = await b.run(`(${measure})()`);
    if (!parts.length) throw new Error(`${file} 里没有认得的 <section>，照 examples/ 里的写。`);
    const prints = {};
    for (const s of parts) { writeFileSync(join(out, "prints", `${s.name}.png`), await b.shot(s.rect)); prints[s.name] = `/out/prints/${s.name}.png`; }
    for (const w of [...page.warnings, ...parts.flatMap((s) => s.warnings)]) console.log(`  注意：${w}`);

    await b.goto("/skill/lib/compose.html");
    const job = { prints, k: +opt.ppm, on: opt.on && `/on/${encodeURIComponent(basename(opt.on))}` };
    const made = await b.run(`atelier.make(${JSON.stringify(job)})`);
    for (const [n, data] of Object.entries(made)) writeFileSync(join(out, `${n}.png`), Buffer.from(data, "base64"));
    writeFileSync(join(out, "open.html"), readFileSync(join(SKILL, "lib/open.html"), "utf8").replaceAll("{{title}}", page.title || name));
    console.log(`${name}  ${parts.map((s) => s.name).join("、")}  ${((Date.now() - t0) / 1000).toFixed(1)} 秒  → ${join(out, "sheet.png")}`);
  } finally { await b.close(); }
}

/** 在设计那一页里跑：查图和字 */
function inspect() {
  const warnings = [], g = document.createElement("canvas").getContext("2d"), wide = (f) => { g.font = f; return g.measureText("mmmmmwwwiil永の1234").width; };
  for (const i of document.images) {
    const src = i.getAttribute("src"), dots = Math.min(i.naturalWidth / i.offsetWidth, i.naturalHeight / i.offsetHeight) * (96 / 25.4);
    if (!i.naturalWidth) warnings.push(`图没读到：${src}`);
    else if (dots < 7) warnings.push(`图不够大，会发虚：${src} 每毫米只有 ${dots.toFixed(1)} 个点，12 个最好`);
  }
  const seen = new Set();
  for (const e of document.querySelectorAll("section *")) {
    if (![...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim())) continue;
    const first = getComputedStyle(e).fontFamily.split(",")[0].trim().replace(/^["']|["']$/g, "");
    if (seen.has(first) || /^(serif|sans-serif|monospace|cursive|system-ui|ui-.*|-apple-system)$/i.test(first)) continue;
    seen.add(first);
    if (["monospace", "serif"].every((b) => wide(`72px "${first}", ${b}`) === wide(`72px ${b}`))) warnings.push(`这台机器上没有「${first}」，字退成了后面那一种`);
  }
  return { title: document.title, warnings };
}

/** 每块纸在哪，字有没有伸出去 */
function measure() {
  const names = ["cover", "spine", "back", "tray"], out = [];
  for (const name of names) {
    const s = document.querySelector(`section.${name}`);
    if (!s) continue;
    const r = s.getBoundingClientRect(), warnings = [];
    for (const e of s.querySelectorAll("*")) {
      if (e.closest("[data-bleed]") || ![...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim())) continue;
      const range = document.createRange(); range.selectNodeContents(e);
      const q = range.getBoundingClientRect(), over = Math.max(r.left - q.left, q.right - r.right, r.top - q.top, q.bottom - r.bottom);
      if (over > 1.5) warnings.push(`${name} 上「${e.textContent.trim().slice(0, 16)}」伸出去 ${(over / (96 / 25.4)).toFixed(1)} 毫米`);
    }
    out.push({ name, warnings, rect: { x: r.left + scrollX, y: r.top + scrollY, width: r.width, height: r.height } });
  }
  return out;
}
