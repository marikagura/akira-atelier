// 借机器上现成的 Chrome 画图：开一个只听本机的小服务，一页一页打开，等画好再截。
// 用 CHROME_PATH 可以指定浏览器。Node 22 起，没有别的依赖。

import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, statSync } from "node:fs";
import { createServer } from "node:http";
import { homedir, tmpdir } from "node:os";
import { extname, join, resolve, sep } from "node:path";

const PLACES = [
  process.env.CHROME_PATH,
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  join(homedir(), "Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
  "/Applications/Chromium.app/Contents/MacOS/Chromium",
  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
  "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser", "/snap/bin/chromium", "/usr/bin/microsoft-edge",
  "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
];
const TYPES = { ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".avif": "image/avif", ".gif": "image/gif", ".ttf": "font/ttf", ".otf": "font/otf", ".woff2": "font/woff2" };
const nap = (ms) => new Promise((r) => setTimeout(r, ms));

/** roots: { 名字: 目录 }，网页里用 /名字/… 取到那个目录底下的文件 */
export async function openBrowser(roots) {
  const chrome = PLACES.find((p) => p && existsSync(p));
  if (!chrome) throw new Error("没找到 Chrome、Chromium 或 Edge。装一个，或者用 CHROME_PATH 指给它。");
  if (typeof WebSocket === "undefined") throw new Error(`要 Node 22 以上，现在是 ${process.version}。`);

  const base = Object.fromEntries(Object.entries(roots).map(([k, v]) => [k, resolve(v)]));
  const server = createServer((req, res) => {
    const [, root, ...rest] = decodeURIComponent(new URL(req.url, "http://x").pathname).split("/");
    const file = base[root] && resolve(base[root], rest.join("/"));
    if (!file || !(file + sep).startsWith(base[root] + sep) || !existsSync(file) || !statSync(file).isFile()) return res.writeHead(404).end();
    res.writeHead(200, { "content-type": TYPES[extname(file).toLowerCase()] || "application/octet-stream", "cache-control": "no-store" }).end(readFileSync(file));
  });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  const origin = `http://127.0.0.1:${server.address().port}`;

  const profile = mkdtempSync(join(tmpdir(), "atelier-"));
  const child = spawn(chrome, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "--hide-scrollbars", "--force-color-profile=srgb", "--font-render-hinting=none", "--disable-gpu", "about:blank"], { stdio: "ignore" });
  const close = async (ws) => { try { ws?.close(); } catch {} child.kill(); server.close(); server.closeAllConnections?.(); await nap(200); rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); };

  let port = 0, target;
  for (let i = 0; i < 250 && !target; i++) {
    try { port ||= +readFileSync(join(profile, "DevToolsActivePort"), "utf8").split("\n")[0]; target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page"); } catch {}
    if (!target) await nap(60);
  }
  if (!target) { await close(); throw new Error("浏览器没起来。"); }
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r, { once: true }));
  let id = 0;
  const waiting = new Map();
  ws.addEventListener("message", (e) => { const m = JSON.parse(e.data); waiting.get(m.id)?.(m); waiting.delete(m.id); });
  const send = (method, params = {}) => new Promise((r) => { waiting.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
  const run = async (expression) => {
    const { result } = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
    if (result?.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
    return result?.result?.value;
  };
  await send("Page.enable");
  let early;
  const lay = (css) => { const s = document.createElement("style"); s.textContent = css; const put = () => document.documentElement && (document.documentElement.prepend(s), true); if (!put()) new MutationObserver((_, o) => put() && o.disconnect()).observe(document, { childList: true }); };

  return {
    run,
    /** 打开一页，scale 是一个 CSS 像素画成几个点，css 在页面自己的脚本之前垫进去；等图、字体和页面的 window.ready 都好了才回来 */
    async goto(path, { width = 1600, height = 1200, scale = 1, css } = {}) {
      if (early) await send("Page.removeScriptToEvaluateOnNewDocument", { identifier: early });
      early = css && (await send("Page.addScriptToEvaluateOnNewDocument", { source: `(${lay})(${JSON.stringify(css)})` })).result?.identifier;
      await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: scale, mobile: false });
      await send("Emulation.setDefaultBackgroundColorOverride", { color: { r: 0, g: 0, b: 0, a: 0 } });
      await send("Page.navigate", { url: origin + path });
      for (let i = 0; i < 400; i++) { await nap(25); if (await run("document.readyState==='complete' && location.href!=='about:blank'").catch(() => false)) break; }
      await run("(async()=>{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode().catch(()=>{})));await window.ready;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));return 1})()");
    },
    /** 截一块（CSS 像素），回 PNG 的 Buffer；没有底的地方是透明的 */
    async shot({ x, y, width, height }) {
      const { result, error } = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, clip: { x, y, width, height, scale: 1 } });
      if (!result) throw new Error(error?.message || "没截下来");
      return Buffer.from(result.data, "base64");
    },
    close: () => close(ws),
  };
}
