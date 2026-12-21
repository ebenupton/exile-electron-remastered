// preplay.mjs <orig|port> [keys.json] [--ref] [--upto N]: replay the regression stimulus and
// compare each 25-sample checkpoint with the reference (build/ref.json, written from the
// original with --ref): the game tables with game_time masked, the screen and the position.
import { PBJ, target } from "./pbj.mjs"; import fs from "fs";
const which = process.argv[2] || "port"; const file = process.argv.find((a) => a.endsWith(".json")) || "/Users/ebenupton/exile/port4/build/stim.keys.json";
const writeRef = process.argv.includes("--ref"); const ui = process.argv.indexOf("--upto"); const stim = JSON.parse(fs.readFileSync(file));
const keys = ui > 0 ? stim.keys.slice(0, +process.argv[ui + 1]) : stim.keys;
const refFile = "/Users/ebenupton/exile/port4/build/ref.json"; const t0 = Date.now(); const g = await PBJ.create(target(which)); const out = [];
const ref = writeRef ? null : JSON.parse(fs.readFileSync(refFile)).checkpoints; let skip = 0, bad = 0;
for (let i = 0; i < keys.length; i += 25) { g.runList(keys.slice(i + skip, i + 25)); const n = Math.min(i + 25, keys.length);
  const { consumed, tables, ...c } = await g.hashes(keys[n] || []); out.push({ sample: n, ...c }); skip = consumed ? 1 : 0;
  if (ref) { const r = ref[out.length - 1]; if (!r) break;
    if (r.hash !== c.hash || r.screen !== c.screen) { if (bad < 5) { console.log(`sample ${n}: ${r.hash !== c.hash ? "tables" : ""} ${r.screen !== c.screen ? "screen" : ""} differ; pos ${c.pos} (expected ${r.pos})`);
      if (bad === 0) fs.writeFileSync("/Users/ebenupton/exile/port4/build/first_bad_tables.bin", tables); } bad++; } } }
if (writeRef) { fs.writeFileSync(refFile, JSON.stringify({ description: "the original's checkpoints: every 25 samples, at the main loop's top; MD5 of &0800-&0B78 with game_time (&0800-&0802) zeroed; MD5 of &4000-&7FFF", checkpoints: out })); console.log("wrote", out.length, "checkpoints"); }
else console.log(bad ? `FAIL: ${bad}/${out.length} checkpoints differ` : `PASS: ${out.length} checkpoints match`);
console.log(which, "final", out[out.length - 1].pos.join(","), "samples", keys.length, "seconds", ((Date.now() - t0) / 1000).toFixed(1)); g.close();
