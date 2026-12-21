import { Game } from "/Users/ebenupton/exile/port4/min/stim/ctl.mjs"; import fs from "fs";
const H = "/Users/ebenupton/exile/port4/min/stim"; const d = JSON.parse(fs.readFileSync(`${H}/segments.json`, "utf8")); const buf = fs.readFileSync(`${H}/run.keys.bin`);
const g = await Game.create(); let bad = 0, pos = 0;
for (const s of d.segments) { await g.replay(buf.subarray(39 * pos, 39 * s.end)); pos = s.end; const e = JSON.parse(fs.readFileSync(`${H}/seg/${s.name}.end.json`, "utf8"));
  const ok = g.loops === e.loops && ["px", "py", "energy", "held", "heldType", "pockets_used", "vx", "vy"].every((k) => e[k] === undefined || e[k] === g.s[k]);
  if (!ok) { bad++; console.log("MISMATCH", s.name, JSON.stringify(e), g.loops, g.s.px, g.s.py, g.s.energy, g.s.heldType); } }
const o = g.s.held >= 0 ? g.s.slots[g.s.held] : null;
console.log(`segments ${d.segments.length} (${d.segments[0].name}..${d.segments.at(-1).name}), loops ${g.loops} of ${buf.length / 39}, mismatches ${bad}; end px ${g.s.px} py ${g.s.py} energy ${g.s.energy} heldType ${g.s.heldType.toString(16)} flask timer ${o?.timer}`);
g.kill(); process.exit(0);
