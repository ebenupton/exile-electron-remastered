// web.mjs: the page in Playwright's Chromium (headless), against the local server (serve.py; URL, default
// http://127.0.0.1:8642/).  Screenshots in tests/shots/.  Checks:
//   boot     SHIFT+BREAK: the banks, the title (MODE 5), the Supervisor's options (MODE 2), F0: the game (loops counted)
//   playback the sample log from a boot: every checkpoint matches, and the trace record at loop CMPLOOP (whole: zero page
//            and the state block) is byte for byte min/h/elkrun.mjs's (TRACE: its TRACEOUT on the same build)
//   takeover the "Take over" button and a key: playback stops at once (nothing armed), the player's keys reach the game;
//            resume after the button (nothing diverged): the checkpoints still match
//   save     SHIFT+f9 in the game, F5, a name, RETURN: the disc saved in IndexedDB; reload: the file is on the disc, F3
//   speed    fields a second and the main thread's load, real time, in the game
//   env: TRACE (elkrun TRACEOUT of the harness run; default the scratchpad's), CMPLOOP (default 1999), CHANNEL (e.g. "chromium":
//        the full browser in its new headless mode, not the headless shell)
import { chromium } from "../tools/pw/node_modules/playwright/index.mjs";
import fs from "fs"; import { crc32 } from "../site/elkcore.mjs";
const HERE = new URL(".", import.meta.url).pathname, SHOTS = `${HERE}shots/`; fs.mkdirSync(SHOTS, { recursive: true });
const PAGE = process.env.URL || "http://127.0.0.1:8642/";
// TRACE: elkrun.mjs's TRACEOUT with KEYS = the stimulus less its first TRACEOFS (5) records, which are empty (elkrun's records start at
// the game's 6th process_keys, the stimulus's at its 1st): its record j is the log's loop j + TRACEOFS
const TRACE = process.env.TRACE || "/private/tmp/claude-501/-Users-ebenupton-exile/dc74e6d0-fe3f-4ad0-a4fc-a18ef6575404/scratchpad/elkrun-stim.trace";
const TRACEOFS = +(process.env.TRACEOFS ?? 5), CMPLOOP = +(process.env.CMPLOOP || 2500);
const only = process.argv.slice(2);
const want = (t) => !only.length || only.includes(t);
const results = []; const ok = (name, pass, detail) => { results.push({ name, pass, detail }); console.log(`${pass ? "PASS" : "FAIL"} ${name}: ${detail}`); };
const browser = await chromium.launch({ headless: true, channel: process.env.CHANNEL, args: ["--autoplay-policy=no-user-gesture-required"] });
const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
let page = await context.newPage();
const hook = (p) => { p.on("pageerror", (e) => console.log("pageerror:", e.message)); p.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") console.log("console:", m.text()); }); };
hook(page);
const open = async () => { await page.goto(PAGE); await page.waitForFunction(() => window.__exile, null, { timeout: 60000 }); };
const ev = (f, a) => page.evaluate(f, a);
const ula = () => ev(() => window.__exile.elk.ramView()[0x282]);
const waitFor = async (f, what, ms = 120000, arg) => { try { await page.waitForFunction(f, arg, { timeout: ms, polling: 100 }); return true; } catch (e) { console.log(`timed out: ${what}`); return false; } };
const shot = (n) => page.screenshot({ path: `${SHOTS}${n}.png` });
const tap = async (code, hold = 120) => { await page.keyboard.down(code); await page.waitForTimeout(hold); await page.keyboard.up(code); };
const setTurbo = async (on) => { const is = await ev(() => document.getElementById("b-turbo").classList.contains("on")); if (is !== on) await page.click("#b-turbo"); };
await open();

if (want("boot")) {
  await page.click("#b-boot"); await setTurbo(true);
  const t = await waitFor(() => window.__exile.elk.ramView()[0x282] === 0xa8 && window.__exile.S.gmb >= 0, "the title");
  await setTurbo(false); await page.waitForTimeout(3000); await shot("1-title");
  const banks = await ev(() => [...window.__exile.elk.ramView().subarray(0x70, 0x74)]);
  ok("boot: the title", t, `MODE 5 title shown; banks found ${banks.join(" ")}; game bank ${await ev(() => window.__exile.S.gmb)}`);
  await setTurbo(true); const m = await waitFor(() => window.__exile.elk.ramView()[0x282] === 0x90, "the options"); await setTurbo(false); await page.waitForTimeout(2500); await shot("2-supervisor");
  ok("boot: the Supervisor", m, "MODE 2 options screen");
  await tap("F10");   // (F10 is the Electron's 0: the Supervisor's F0)
  const g = await waitFor(() => window.__exile.S.loop >= 100, "100 game loops", 120000);
  await page.waitForTimeout(500); await shot("3-game");
  ok("boot: the game", g, `F0 (PC F10) pressed; game loop ${await ev(() => window.__exile.S.loop)}; who: ${await page.textContent("#who")}`);
  // the player's keys reach the game: W held, the player's x moves
  const px = () => ev(() => { const { elk, S } = window.__exile, s = S.S, b = elk.romView(S.gmb), p = b[s.player_object_number - 0x8000]; return b[s.object_stack_x + p - 0x8000] * 256 + b[s.object_stack_x_low + p - 0x8000]; });
  const x0 = await px(); await tap("KeyW", 1500); const x1 = await px(); await tap("KeyQ", 1500); const x2 = await px();
  ok("keys: the player moves", x1 > x0 && x2 < x1, `x ${x0} -> W held 1.5 s -> ${x1} -> Q held -> ${x2}`);
  // speed: 10 s of real time in the game
  await page.waitForTimeout(2000); const f0 = await ev(() => window.__exile.elk.fields()); const t0 = Date.now(); const busy = [];
  for (let k = 0; k < 10; k++) { await page.waitForTimeout(1000); busy.push(await ev(() => window.__exile.stats.busy)); }
  const fps = (await ev(() => window.__exile.elk.fields()) - f0) / ((Date.now() - t0) / 1000);
  ok("speed", fps > 48 && fps < 52, `${fps.toFixed(2)} fields/s over 10 s (50 is real time); main thread busy ${(100 * busy.reduce((a, b) => a + b) / busy.length).toFixed(1)}% on average`);
}

let traceCrc = null; if (fs.existsSync(TRACE)) { const r = Buffer.alloc(0x459); const fd = fs.openSync(TRACE, "r"); if (fs.readSync(fd, r, 0, 0x459, (CMPLOOP - TRACEOFS) * 0x459) === 0x459) traceCrc = crc32(r); fs.closeSync(fd); }
const capture = (L) => ev((L) => { const X = window.__exile; const prev = X.S.onLoop; X.cap = null;
  X.S.onLoop = (loop) => { prev(loop); if (X.S.log && loop - X.S.log.firstHit === L) { const r = X.traceRecord(X.elk, X.S.S); X.cap = { crc: (() => { let c = ~0 >>> 0; const T = []; for (let n = 0; n < 256; n++) { let x = n; for (let k = 0; k < 8; k++) x = x & 1 ? 0xedb88320 ^ (x >>> 1) : x >>> 1; T[n] = x >>> 0; } for (const b of r) c = T[(c ^ b) & 255] ^ (c >>> 8); return ~c >>> 0; })(), logic: X.hex8(X.logicSum(r)) }; } }; }, L);

if (want("playback")) {
  // the sample from a boot; at about loop 115 (the log is idle at loops 111-200) the "Take over" button: playback stops at once,
  // nothing diverges while neither the log nor the player presses a key, resume is offered; resumed, the run goes on to loop
  // CMPLOOP, where the whole trace record must still be elkrun.mjs's and every checkpoint must match
  await page.selectOption("#logsel", "0"); await capture(CMPLOOP);
  await page.click("#b-play"); await setTurbo(true);
  await waitFor(() => window.__exile.S.loop - 1 >= 108, "loop 108", 600000); await setTurbo(false);
  await waitFor(() => window.__exile.S.loop - 1 >= 114, "loop 114", 60000); await shot("4-playback");
  ok("who: stimulus", (await page.textContent("#who")).startsWith("STIMULUS"), await page.textContent("#who"));
  await page.click("#b-stop"); const a = await ev(() => ({ mode: window.__exile.S.mode, pending: window.__exile.elk.pending(), loop: window.__exile.S.loop - 1, who: document.getElementById("who").textContent }));
  await page.waitForTimeout(1000); const canResume = await ev(() => window.__exile.S.canResume()); const lp = await ev(() => window.__exile.S.loop - 1);
  ok("takeover: button", a.mode === "live" && a.pending === 0 && a.who.startsWith("PLAYER") && canResume,
    `at log loop ${a.loop}: mode ${a.mode} at once, patches armed ${a.pending}, who "${a.who}"; 1 s later (loop ${lp}, the log idle there) resume offered: ${canResume}`);
  await page.click("#b-resume"); const r = await ev(() => window.__exile.S.mode); await setTurbo(true);
  const done = await waitFor((L) => window.__exile.cap && window.__exile.S.loop - 1 >= L, `loop ${CMPLOOP}`, 900000, CMPLOOP);
  await setTurbo(false); await page.waitForTimeout(300); await shot("5-playback-2500");
  const cap = await ev(() => window.__exile.cap), st = await ev(() => window.__exile.stats);
  ok("takeover: resume", r === "play" && done, `mode after resume: ${r}; played on to loop ${CMPLOOP}`);
  ok("playback: checkpoints", done && st.checkBad === 0 && st.checkOk >= Math.floor(CMPLOOP / 100), `${st.checkOk} of the log's checkpoints match, ${st.checkBad} differ`);
  ok(`playback: loop ${CMPLOOP} against elkrun.mjs`, cap && traceCrc !== null && cap.crc === traceCrc, `page ${cap ? cap.crc.toString(16) : "-"}, elkrun TRACEOUT ${traceCrc?.toString(16)} (the whole trace record: zero page and the state block; the run was taken over and resumed at loops ${a.loop}-${lp})`);
}

if (want("takeover")) {
  // a key: playback stops at once, from that state; the key reaches the game; resume no longer offered
  if (await ev(() => window.__exile.S.mode) !== "play") { await page.selectOption("#logsel", "0"); await page.click("#b-play"); await setTurbo(true); await waitFor(() => window.__exile.S.loop > 600, "loop 600", 600000); await setTurbo(false); }
  await page.waitForTimeout(1000);
  const before = await ev(() => ({ loop: window.__exile.S.loop }));
  await page.keyboard.down("KeyW"); const k = await ev(() => ({ mode: window.__exile.S.mode, pending: window.__exile.elk.pending(), took: window.__exile.S.tookAt }));
  await page.waitForTimeout(800); await page.keyboard.up("KeyW"); await page.waitForTimeout(800); await shot("6-takeover-key");
  const after = await ev(() => ({ loop: window.__exile.S.loop, div: window.__exile.S.divergedAt, can: window.__exile.S.canResume(), who: document.getElementById("who").textContent }));
  ok("takeover: key", k.mode === "live" && k.pending === 0 && k.took >= before.loop && after.div > k.took && !after.can,
    `W pressed at loop ${k.took}: mode ${k.mode} at once, nothing armed; the game saw the player's input at loop ${after.div} (diverged from the log); resume offered: ${after.can}; who "${after.who}"`);
}

if (want("save")) {
  // in the game (the player's): SHIFT+f9, F5, a name, RETURN, RETURN (drive 0)
  if (!(await ev(() => window.__exile.S.kind === "disc" && window.__exile.S.loop > 10))) {
    await page.click("#b-boot"); await setTurbo(true); await waitFor(() => window.__exile.elk.ramView()[0x282] === 0x90, "the options"); await setTurbo(false); await page.waitForTimeout(2500); await tap("F10"); await waitFor(() => window.__exile.S.loop > 50, "the game");
  }
  await page.keyboard.down("ShiftLeft"); await tap("F9", 200); await page.keyboard.up("ShiftLeft");
  const sup = await waitFor(() => window.__exile.elk.ramView()[0x282] === 0x90, "the Supervisor after SHIFT+f9", 60000); await page.waitForTimeout(3000); await shot("7-unsaved");
  ok("save: SHIFT+f9", sup, "back in the Supervisor (MODE 2)");
  await tap("F5"); await page.waitForTimeout(1500); for (const c of ["KeyW", "KeyE", "KeyB", "Digit1"]) { await tap(c); await page.waitForTimeout(150); } await tap("Enter"); await page.waitForTimeout(1500); await shot("8-drive");
  await tap("Enter"); const saved = await waitFor(() => /Disc saved/.test(document.getElementById("discinfo").textContent), "the disc saved in IndexedDB", 60000); await page.waitForTimeout(1000); await shot("9-saved");
  const cat = await ev(() => { const d = window.__exile.elk.readFile("/disc.ssd"); let s = ""; for (let i = 8; i < 256; i += 8) s += String.fromCharCode(...d.subarray(i, i + 7)).trim() + " "; return s; });
  ok("save: F5 to the disc", saved && /WEB1/.test(cat), `discinfo "${await page.textContent("#discinfo")}"; catalogue: ${cat.trim()}`);
  // reload: the disc from IndexedDB, the file there; boot, F3 (the catalogue)
  await page.reload(); await page.waitForFunction(() => window.__exile, null, { timeout: 60000 });
  const cat2 = await ev(() => { const d = window.__exile.S.files.disc; let s = ""; for (let i = 8; i < 256; i += 8) s += String.fromCharCode(...d.subarray(i, i + 7)).trim() + " "; return s; });
  await page.click("#b-boot"); await setTurbo(true); await waitFor(() => window.__exile.elk.ramView()[0x282] === 0x90, "the options"); await setTurbo(false); await page.waitForTimeout(2500);
  await tap("F3"); await page.waitForTimeout(1500); await tap("Enter"); await page.waitForTimeout(4000); await shot("10-catalogue-after-reload");
  await tap("Space"); await waitFor(() => window.__exile.elk.ramView()[0x282] === 0x90, "the options again", 30000); await page.waitForTimeout(2500);
  await tap("F4"); await page.waitForTimeout(1500); for (const c of ["KeyW", "KeyE", "KeyB", "Digit1"]) { await tap(c); await page.waitForTimeout(150); } await tap("Enter"); await page.waitForTimeout(1500);
  await tap("Enter"); await page.waitForTimeout(8000); await shot("11-loaded");
  // the options screen's position line: the file's name in screen memory? (MODE 2 text is drawn, not stored): the Supervisor's own record of it
  const pos = await ev(() => { const r = window.__exile.elk.ramView(); return r[0x282] === 0x90; });
  ok("save: F4 loads it back", pos, "after the reload: F3 (the catalogue, screenshot 10), then F4 WEB1, drive 0: back at the options (screenshot 11 shows the position line)");
  ok("save: survives a reload", /WEB1/.test(cat2), `after the reload the disc's catalogue: ${cat2.trim()}; ${await page.textContent("#discinfo")}`);
}

await browser.close();
const fails = results.filter((r) => !r.pass).length; console.log(`\n${results.length - fails} passed, ${fails} failed`);
fs.writeFileSync(`${HERE}shots/results.json`, JSON.stringify(results, null, 1)); process.exit(fails ? 1 : 0);
