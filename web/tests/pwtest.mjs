// pwtest.mjs URL SHOTDIR: the page in headless Chromium (port/web/tools/pw's Playwright, used read only): the demo boots and plays;
// a click starts the sound (no take-over); the title and the menu show "demo" (armed), the game starts by itself; the speaker's samples reach the audio path; a key hands the game over and the bar says so.
//   (add decline as a third argument: a key in the menu, so no playback)
//   PLAYWRIGHT_BROWSERS_PATH=/Users/ebenupton/exile/port/web/tools/pw/browsers node web/tests/pwtest.mjs http://127.0.0.1:8651/ DIR
import { chromium } from "/Users/ebenupton/exile/port/web/tools/pw/node_modules/playwright/index.mjs";
const [URL, SHOTS, MODE] = process.argv.slice(2);   // MODE decline: a key during the title or the menu (no playback)
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
page.on("console", (m) => console.log("console:", m.text())); page.on("pageerror", (e) => console.log("pageerror:", e.message));
await page.goto(URL);
const st = () => page.evaluate(() => { const x = window.__exile; if (!x) return null; const r = x.reader();
  return { fields: x.elk.fields(), demo: x.demo().state, reader: r && { mode: r.mode, cause: r.cause, pb: r.pb, ob: r.ob }, audio: x.audio(), path: x.audioPath(), energy: Math.round(x.audioEnergy()), samples: x.audioSamples(),
    bar: document.getElementById("status").textContent + " | " + document.getElementById("detail").textContent }; });
await page.waitForTimeout(3000); console.log("3 s", JSON.stringify(await st()));
await page.mouse.click(640, 400);   // (a gesture: the sound starts; a click is no key, so the demo goes on)
for (let t = 0; t < 120; t += 5) { await page.waitForTimeout(5000); const s = await st(); console.log(`${t + 8} s`, JSON.stringify(s));
  if (MODE === "decline" && s.demo === "armed" && s.fields > 1900) { await page.keyboard.press("KeyK"); await page.waitForTimeout(3000); console.log("K pressed in the menu", JSON.stringify(await st()));
    await page.waitForTimeout(20000); console.log("20 s later", JSON.stringify(await st())); await page.screenshot({ path: `${SHOTS}/declined.png` }); await browser.close(); process.exit(0); }
  if (s.demo === "demo" && s.fields > 3200) break; }
await page.screenshot({ path: `${SHOTS}/demo.png` });
const before = await st(); await page.waitForTimeout(5000); const mid = await st();
console.log(`sound while the demo plays: ${mid.samples - before.samples} samples and energy ${mid.energy - before.energy} in 5 s (path ${mid.path}, context ${mid.audio})`);
await page.keyboard.down("KeyW"); await page.waitForTimeout(300); console.log("W down 0.3 s", JSON.stringify(await st()));
await page.waitForTimeout(1200); await page.keyboard.up("KeyW"); console.log("W up", JSON.stringify(await st()));
await page.keyboard.down("KeyP"); await page.waitForTimeout(1500); await page.keyboard.up("KeyP");
await page.waitForTimeout(1000); console.log("after P", JSON.stringify(await st()));
await page.screenshot({ path: `${SHOTS}/control.png` });
await browser.close();
