// mklog.mjs IN OUT [options]: a key log (README.md, "The key log") from 39-byte records (min/h/elkrun.mjs's loopkeys.bin,
// autoplay's or min/stim's run.keys.bin) or from another key log.
//   --first-hit N   the game's process_keys hit (counted from 0 at each game start) that takes record 0 (default 1: autoplay/
//                   emu.mjs and min/stim/ctl.mjs, whose loop 0 is the first hit with no keys; elkrun.mjs's loopkeys.bin: 6)
//   --start S       boot (SHIFT+BREAK, the title, F0) or ld_go (the harness's start); default boot
//   --banks a,b,c,d the harness start's banks (playfield, sprites, game, AUX); default the site build's
//   --loops N       the first N records only
//   --pin DIR       the build it was made on: the md5s of DIR's GAME.rom PF.bin SP.bin LOWIMG LOADER.bin (default: the site's
//                   build, site/build/build.json's "pin")
//   --source TEXT, --note TEXT
//   --checks K      the logic checksum every K loops (and at the last), by playing the log on the site's emulator (node);
//                   only when the log's build is the site's
import fs from "fs"; import crypto from "crypto";
import { KeyLog, traceRecord, logicSum, hex8 } from "../site/elkcore.mjs";
const SITE = new URL("../site/", import.meta.url).pathname;
const a = process.argv.slice(2); const opt = (n, d) => { const i = a.indexOf(n); return i >= 0 ? a.splice(i, 2)[1] : d; };
const firstHit = +opt("--first-hit", 1), start = opt("--start", "boot"), banks = opt("--banks"), loops = opt("--loops"), pin = opt("--pin");
const source = opt("--source"), note = opt("--note"), checks = +opt("--checks", 0);
const [IN, OUT] = a; if (!IN || !OUT) { console.error("mklog.mjs IN OUT [options]"); process.exit(1); }
if (firstHit < 1) throw new Error("--first-hit must be 1 or more (the page arms each record after the hit before it)");
const src = KeyLog.parse(new Uint8Array(fs.readFileSync(IN)));
let recs = src.rec; if (loops) recs = recs.subarray(0, 39 * Math.min(+loops, src.n));
const site = JSON.parse(fs.readFileSync(`${SITE}build/build.json`, "utf8"));
const md5 = (b) => crypto.createHash("md5").update(b).digest("hex");
const buildPin = pin ? Object.fromEntries(["GAME.rom", "PF.bin", "SP.bin", "LOWIMG", "LOADER.bin"].filter((f) => fs.existsSync(`${pin}/${f}`)).map((f) => [f, md5(fs.readFileSync(`${pin}/${f}`))])) : site.pin;
const header = { first_hit: firstHit, start, build: buildPin, made: new Date().toISOString(), source: source || `${IN}` };
if (banks) header.banks = banks.split(",").map(Number); if (note) header.note = note;
if (checks) {
  const same = Object.entries(buildPin).every(([f, m]) => site.pin[f] === m); if (!same) throw new Error("--checks: the log's build is not the site's");
  const { nodeSession } = await import("../tests/node-env.mjs"); const s = await nodeSession(); const n = recs.length / 39;
  const log = new KeyLog({ first_hit: firstHit, start }, recs); const out = []; const t0 = Date.now();
  s.onLoop = (L) => { const i = L - firstHit; if (i >= 0 && i < n && (i % checks === 0 || i === n - 1)) out.push({ loop: i, logic: hex8(logicSum(traceRecord(s.elk, s.S))) }); };
  s.mode = "play"; if (start === "ld_go") s.startHarness(header.banks || site.harness.banks); else s.autoBoot();
  s.play(log); while (s.mode === "play") s.runField();
  if (s.autoFailed) throw new Error("the automatic boot failed");
  header.checks = out; header.checks_note = "logic: CRC-32 of the loop's trace record (zero page &00-&DF, the state block from game_time+1) with elkcore.mjs's exemptions zeroed, at the loop's process_keys";
  console.log(`mklog: ${out.length} checkpoints in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
fs.writeFileSync(OUT, KeyLog.make(header, recs));
console.log(`mklog: ${recs.length / 39} loops -> ${OUT}`);
