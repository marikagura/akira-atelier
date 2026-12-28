#!/usr/bin/env node
// 出一卷带子：node scripts/make.mjs <design.html ...> [--out out] [--ppm 8] [--on 壁纸.jpg]
//
// 一个 design.html 是一套设计：<body data-shell="amber" data-seen="0.4">，里头几块 <section>，单位写毫米。
//   sleeve 纸套正面 107×190.5   sleeve-spine 纸套的脊 28×190.5   label 带子面标签 79×44
//   spine-label 带子脊标签 146×19   card 索引卡 187×80.5            缺哪块就不出哪块
// 出在 <out>/<名字>/：
//   sheet.png 全套摆在一起   small.png 缩到聊天里那么大，浅底、深底各看一眼
//   sleeve / sleeve-spine / tape / tape-spine / card .png 单件，透明底；带子另有 -dark，放在深色底上用
//   open.html 点一下从脊滚开，再点一下收回去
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
    const job = { prints, shell: page.shell, seen: page.seen, k: +opt.ppm, on: opt.on && `/on/${encodeURIComponent(basename(opt.on))}` };
    const made = await b.run(`atelier.make(${JSON.stringify(job)})`);
    for (const [n, data] of Object.entries(made)) writeFileSync(join(out, `${n}.png`), Buffer.from(data, "base64"));
    writeFileSync(join(out, "open.html"), readFileSync(join(SKILL, "lib/open.html"), "utf8").replaceAll("{{title}}", page.title || name));
    console.log(`${name}  壳 ${page.shell}  看到 ${Math.round(page.seen * 100)}%  ${((Date.now() - t0) / 1000).toFixed(1)} 秒  → ${join(out, "sheet.png")}`);
  } finally { await b.close(); }
}

/** 在设计那一页里跑：查图和字 */
function inspect() {
  const warnings = [], body = document.body.dataset, g = document.createElement("canvas").getContext("2d"), wide = (f) => { g.font = f; return g.measureText("mmmmmwwwiil永の1234").width; };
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
  return { title: document.title, shell: body.shell || "clear", seen: Math.min(1, Math.max(0, Number(body.seen ?? 0.5))), warnings };
}

/** 每块纸在哪，字有没有伸出去 */
function measure() {
  const names = ["sleeve", "sleeve-spine", "label", "spine-label", "card"], out = [];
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
