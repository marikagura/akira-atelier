#!/usr/bin/env node
// 壳色表：node scripts/shells.mjs [出到哪.png] [再加几个 #rrggbb …]
import { writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { openBrowser } from "../lib/browser.mjs";

const SKILL = resolve(dirname(fileURLToPath(import.meta.url)), ".."), [out = "out/shells.png", ...own] = process.argv.slice(2);
const b = await openBrowser({ skill: SKILL });
try {
  await b.goto("/skill/lib/compose.html");
  writeFileSync(resolve(out), Buffer.from(await b.run(`atelier.chart(${JSON.stringify(own)})`), "base64"));
  console.log(`→ ${resolve(out)}`);
} finally { await b.close(); }
