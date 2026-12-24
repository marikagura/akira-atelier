#!/usr/bin/env node
// 出图：node scripts/draw.mjs <画稿.mjs ...> [--out out] [--size 760] [--sheet 合成一张.png]
// 每件出昼、夜两张：<名字>-day.svg / .png、<名字>-night.svg / .png（png 宽 1600，能直接发给人），
// 和一张自己看的 <名字>-look.png：左昼右夜，底下缩到 110、64 像素各看一眼。
// svg 不要任何依赖；png 借机器上现成的 Chrome / Chromium / Edge（也可以用 CHROME_PATH 指给它），找不到就只出 svg 和网页。

import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { INK } from "../lib/palette.mjs";
import { toSVG } from "../lib/svg.mjs";

const browser = [
  process.env.CHROME_PATH,
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/Applications/Chromium.app/Contents/MacOS/Chromium",
  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
  "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser", "/snap/bin/chromium",
  "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
].find((p) => p && existsSync(p));

/** 把一页网页截成 png；没有浏览器就回 false */
export function shoot(html, png, w, h) {
  if (!browser) return false;
  const dir = mkdtempSync(join(tmpdir(), "burin-"));
  try {
    execFileSync(browser, ["--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", `--user-data-dir=${dir}`, `--window-size=${w},${h}`, `--screenshot=${resolve(png)}`, pathToFileURL(resolve(html)).href], { stdio: "ignore", timeout: 60000 });
  } catch {
    return false;
  } finally {
    rmSync(dir, { recursive: true, force: true, maxRetries: 3 });
  }
  return existsSync(png);
}

if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) await main();

async function main() {
  const args = process.argv.slice(2), opt = { out: "out", size: 760 }, files = [];
  for (let i = 0; i < args.length; i++) args[i].startsWith("--") ? (opt[args[i].slice(2)] = args[++i]) : files.push(args[i]);
  if (!files.length) {
    console.error("用法：node scripts/draw.mjs <画稿.mjs ...> [--out 目录] [--size 像素] [--sheet 合成一张.png]");
    process.exit(1);
  }

  mkdirSync(opt.out, { recursive: true });
  const made = [];
  for (const f of files) {
    const t0 = Date.now(), mod = await import(pathToFileURL(resolve(f)).href), s = mod.default(), name = s.name || basename(f, ".mjs");
    const svg = Object.fromEntries(["day", "night"].map((k) => [k, toSVG(s, k)]));
    for (const k of ["day", "night"]) writeFileSync(join(opt.out, `${name}-${k}.svg`), svg[k]);
    const W = +opt.size, H = Math.round((W * s.h) / s.w), cell = (k, w) => `<div style="background:${INK.paper[k === "day" ? 0 : 1]};flex:none;width:${w}px">${toSVG(s, k, { width: w, ids: `${k}${w}_` })}</div>`;
    const small = Math.round((110 * s.h) / s.w) + 24;
    const page = join(opt.out, `${name}.html`), png = join(opt.out, `${name}-look.png`);
    writeFileSync(page, `<!doctype html><meta charset="utf-8"><title>${name}</title><body style="margin:0;background:#888"><div style="display:flex">${cell("day", W)}${cell("night", W)}</div><div style="display:flex;gap:12px;padding:12px">${cell("day", 110)}${cell("night", 110)}${cell("day", 64)}${cell("night", 64)}</div></body>`);
    const ok = shoot(page, png, W * 2, H + small);
  if (ok)
    for (const k of ["day", "night"]) {
      const one = join(opt.out, `.${name}-${k}.html`), w = 1600, h = Math.round((w * s.h) / s.w);
      writeFileSync(one, `<!doctype html><meta charset="utf-8"><body style="margin:0">${toSVG(s, k, { width: w }).replace("<svg ", '<svg display="block" ')}</body>`);
      shoot(one, join(opt.out, `${name}-${k}.png`), w, h);
      rmSync(one);
    }
    made.push({ name, s });
    console.log(`${name}  ${s.w}×${s.h}  昼 ${Math.round(svg.day.length / 1024)} KB  夜 ${Math.round(svg.night.length / 1024)} KB  ${Date.now() - t0} ms  → ${ok ? png : page + "（没找到浏览器，自己开网页看）"}`);
  }

  // 几件排在一起看：是不是同一只手画的，一眼就知道
  if (opt.sheet) {
    const n = made.length, cols = Math.min(n, 3), w = 460, h = 360, page = join(opt.out, "sheet.html");
    const cells = made.map(({ name, s }) => `<div style="width:${w}px;height:${h}px;display:flex;align-items:center;justify-content:center">${toSVG(s, "day", { width: Math.round(Math.min(w, (h * s.w) / s.h)), ids: `${name}_` })}</div>`).join("");
    writeFileSync(page, `<!doctype html><meta charset="utf-8"><body style="margin:0;background:${INK.paper[0]};width:${w * cols}px;display:flex;flex-wrap:wrap">${cells}</body>`);
    console.log(shoot(page, opt.sheet, w * cols, h * Math.ceil(n / cols)) ? `→ ${opt.sheet}` : `→ ${page}`);
  }
}
