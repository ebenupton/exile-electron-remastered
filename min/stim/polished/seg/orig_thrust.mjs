// orig_thrust.mjs: thrust loops of each original segment (one replay of the original run), written to polished/orig_thrust.json
import { Game } from "../../ctl.mjs"; import { isThrust } from "../lib.mjs"; import { GAME } from "../../../h/keys.mjs"; import fs from "fs";
const ORIG = "/Users/ebenupton/exile/port4/min/stim"; const SEGS = JSON.parse(fs.readFileSync(`${ORIG}/segments.json`, "utf8")).segments;
const buf = fs.readFileSync(`${ORIG}/run.keys.bin`); const N = buf.length / 39;
const g = await Game.create(); const out = {}; let th = 0;
const bounds = SEGS.map((s) => [s.name, s.start, s.end]);
for (let i = 0; i < N; i++) {
  const rec = buf.subarray(39 * i, 39 * i + 39); const names = []; for (let k = 0; k < 39; k++) if (rec[k] & 0x80) names.push(GAME[k]);
  const pyb = g.s.py; await g.stepRec(rec); const t = isThrust(names, pyb, g.s) ? 1 : 0;
  for (const [n, a, b] of bounds) if (i >= a && i < b) out[n] = (out[n] || 0) + t;
}
fs.writeFileSync(new URL("../orig_thrust.json", import.meta.url).pathname, JSON.stringify(out, null, 1));
console.log(JSON.stringify(out)); g.kill(); process.exit(0);
