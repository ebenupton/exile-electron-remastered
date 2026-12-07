// probe: the harness start, the oracle's recording (build/min/loopkeys.bin) from the trace's first loop, against otrace.bin
import fs from "fs"; import { nodeSession } from "./node-env.mjs"; import { KeyLog, traceRecord } from "../site/elkcore.mjs";
const N = +(process.argv[2] || 200);
const s = await nodeSession(); const T = fs.openSync(process.env.TRACE || "/Users/ebenupton/exile/port/build/min/otrace.bin", "r"); const REC = 0x459;
const r0 = Buffer.alloc(REC); fs.readSync(T, r0, 0, REC, 0); const want = r0[0xc0];
const t0 = Date.now(); s.startHarness(s.B.harness.banks);
// to the trace's first loop, keys untouched (elkrun: the hit at which zp &C0 is want - 1)
let k = -1; while (k < 0) { s.runField(); if (s.loop >= 0 && s.elk.snapRam()[0xc0] === ((want - 1) & 255) && s.lastLoopSeen !== s.loop) k = s.loop; s.lastLoopSeen = s.loop; if (s.elk.fields() > 20000) throw new Error("no game"); }
console.log(`first trace loop follows hit ${k} (fields ${s.elk.fields()}, ${Date.now() - t0} ms)`);
const K = fs.readFileSync("/Users/ebenupton/exile/port/build/min/loopkeys.bin");
const log = new KeyLog({ first_hit: k + 1, start: "ld_go" }, new Uint8Array(K.buffer, K.byteOffset, 39 * N));
let bad = 0, cmp = 0; const rec = Buffer.alloc(REC);
s.onLoop = (L) => { const i = L - (k + 1); if (i < 0 || i >= N) return; const t = traceRecord(s.elk, s.S); fs.readSync(T, rec, 0, REC, i * REC); cmp++;
  const d = []; for (let j = 0; j < REC; j++) if (process.env.TRACE || j >= 0xe3 || j < 0xe0) if (t[j] !== rec[j]) d.push(j < 0xe0 ? `z${j.toString(16)}` : (0x800 + j - 0xe0).toString(16)); if (d.length) { bad++; if (bad < 5) console.log(`loop ${i}: ${d.length} differ: ${d.slice(0, 12).join(" ")}`); } };
s.play(log); const t1 = Date.now();
while (s.mode === "play") s.runField();
console.log(`${cmp} loops compared, ${bad} differ; ${s.elk.fields()} fields; ${((Date.now() - t1) / 1000).toFixed(1)} s`);
