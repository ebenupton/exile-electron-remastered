// probe: an Electron stimulus (39-byte records, loop 0 = the first process_keys: first_hit 1) on the site's build, from START
// (ld_go or boot), against its segments' end states (min/stim/seg/*.end.json: px, py, energy, pockets at the segment's last loop)
import fs from "fs"; import { nodeSession } from "./node-env.mjs"; import { KeyLog, traceRecord } from "../site/elkcore.mjs";
const STIM = "/Users/ebenupton/exile/port/min/stim"; const N = +(process.argv[2] || 2433), START = process.env.START || "ld_go";
const segs = JSON.parse(fs.readFileSync(`${STIM}/segments.json`, "utf8")).segments; const ends = new Map();
for (const s of segs) { const f = `${STIM}/seg/${s.name}.end.json`; if (fs.existsSync(f) && s.end <= N) ends.set(s.end, { name: s.name, ...JSON.parse(fs.readFileSync(f, "utf8")) }); }
const s = await nodeSession(); const K = fs.readFileSync(`${STIM}/run.keys.bin`);
const log = new KeyLog({ first_hit: 1, start: START }, new Uint8Array(K.buffer, K.byteOffset, 39 * N));
const st = () => { const b = s.elk.snapRom(), S = s.S, o = (a) => a - 0x8000, p = b[o(S.player_object_number)];
  return { px: b[o(S.object_stack_x) + p] * 16 + (b[o(S.object_stack_x_low) + p] >> 4), py: b[o(S.object_stack_y) + p] * 32 + (b[o(S.object_stack_y_low) + p] >> 3), energy: b[o(S.object_stack_energy) + p], pockets_used: b[o(S.pockets_used)] }; };
// TRACE: an elkrun.mjs TRACEOUT made with the stimulus less its first TRACEOFS (5) records (KEYS=...): its record j is this run's index j + TRACEOFS
const T = process.env.TRACE ? fs.openSync(process.env.TRACE, "r") : null, OFS = +(process.env.TRACEOFS || 5); let tcmp = 0, tbad = 0; const tr = Buffer.alloc(0x459);
let bad = 0; s.onLoop = (L) => { const i = L - 1; if (T && i >= OFS && fs.readSync(T, tr, 0, 0x459, (i - OFS) * 0x459) === 0x459) { tcmp++; if (Buffer.compare(Buffer.from(traceRecord(s.elk, s.S)), tr)) { if (!tbad++) console.log(`trace: first difference at index ${i}`); } } const e = ends.get(L); if (!e) return; const g = st(); const same = ["px", "py", "energy", "pockets_used"].every((k) => g[k] === e[k]); if (!same) bad++;
  console.log(`${e.name} (loop ${L}): ${same ? "same" : "DIFFERENT"}: here ${JSON.stringify(g)}; recorded px ${e.px} py ${e.py} energy ${e.energy} pockets ${e.pockets_used}`); };
s.mode = "play"; if (START === "ld_go") s.startHarness(s.B.harness.banks); else s.autoBoot(); s.play(log);
while (s.mode === "play") s.runField();
console.log(`${ends.size} segment ends, ${bad} different` + (T ? `; against elkrun.mjs: ${tcmp} loops compared, ${tbad} differ` : ""));
