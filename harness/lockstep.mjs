// lockstep.mjs [N] [from]: step the original and the port through the stimulus one sample at a time
// and report the first samples whose game tables (&0800-&0B78, game_time masked) differ, with the bytes.
import { PBJ, target } from "./pbj.mjs"; import fs from "fs";
const N = +(process.argv[2] || 60), from = +(process.argv[3] || 0);
const keys = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/stim.keys.json")).keys;
const a = await PBJ.create(target("orig")), b = await PBJ.create(target("port"));
let skipA = 0, skipB = 0, shown = 0;
if (from) { a.runList(keys.slice(0, from)); b.runList(keys.slice(0, from)); }
for (let i = from; i < from + N; i++) {
  if (!skipA) a.runList([keys[i]]); if (!skipB) b.runList([keys[i]]);
  const ha = await a.hashes(keys[i + 1] || []), hb = await b.hashes(keys[i + 1] || []);
  const za = await a.mem(0, 0xe0), zb = await b.mem(0, 0xe0); const IGN = new Set([0x7d, 0x81, 0xa5, 0x9b, 0x9c]);
  const dz = []; for (let k = 0; k < 0xe0; k++) if (!IGN.has(k) && za[k] !== zb[k]) dz.push(`z${k.toString(16)}:${za[k].toString(16)}/${zb[k].toString(16)}`);
  if (dz.length && ha.hash === hb.hash) { console.log(`sample ${i + 1}: zero page differs: ${dz.join(" ")}`); if (++shown >= 6) break; }
  skipA = ha.consumed ? 1 : 0; skipB = hb.consumed ? 1 : 0;
  if (ha.hash !== hb.hash) { const d = []; for (let k = 0; k < ha.tables.length; k++) if (ha.tables[k] !== hb.tables[k]) d.push(`${(0x800 + k).toString(16)}:${ha.tables[k].toString(16)}/${hb.tables[k].toString(16)}`);
    console.log(`sample ${i + 1}: ${d.length} bytes differ (orig/port): ${d.slice(0, 24).join(" ")}  pos ${ha.pos} / ${hb.pos}  consumed ${ha.consumed}/${hb.consumed}`); if (++shown >= 6) break; }
}
a.close(); b.close();
