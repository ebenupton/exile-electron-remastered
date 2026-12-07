import { chromium } from "../tools/pw/node_modules/playwright/index.mjs";
const URL = process.env.URL || "http://127.0.0.1:8642/";
const b = await chromium.launch({ headless: true }); const p = await b.newPage({ viewport: { width: 1280, height: 900 } });
p.on("console", (m) => console.log("console:", m.text())); p.on("pageerror", (e) => console.log("pageerror:", e.message));
await p.goto(URL); await p.waitForFunction(() => window.__exile, null, { timeout: 30000 });
await p.click("#b-boot"); await p.waitForTimeout(8000);
console.log(await p.evaluate(() => JSON.stringify(window.__exile.stats)));
await p.screenshot({ path: new URL("./shots/smoke.png", import.meta.url).pathname }); await b.close();
