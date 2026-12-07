// probe: boot from the disc (SHIFT+BREAK, the title, the Supervisor, F0: elkrun.mjs BOOTDISC's way), then the
// recording from hit FIRST, against a trace (TRACE) at every loop: the bytes that differ, and the logic checksum
import fs from "fs"; import { nodeSession } from "./node-env.mjs"; import { KeyLog, traceRecord, logicSum } from "../site/elkcore.mjs";
const N = +(process.argv[2] || 200), FIRST = +(process.env.FIRST || 6);
const s = await nodeSession(); const T = fs.openSync(process.env.TRACE, "r"); const REC = 0x459;
const t0 = Date.now(); s.bootDisc();
while (s.elk.fields() < 2000) s.runField();   // (40 s)
console.log(`booted: game bank ${s.gmb}, banks ${[...s.elk.ramView().subarray(0x70, 0x74)].join(" ")}, ${Date.now() - t0} ms`);
s.elk.type(s.elk.str("0"));
const K = fs.readFileSync("/Users/ebenupton/exile/port/build/min/loopkeys.bin");
const log = new KeyLog({ first_hit: FIRST, start: "boot" }, new Uint8Array(K.buffer, K.byteOffset, 39 * N));
let bad = 0, cmp = 0, sumbad = 0; const rec = Buffer.alloc(REC); const cnt = {};
s.onLoop = (L) => { const i = L - FIRST; if (i < 0 || i >= N) return; const t = traceRecord(s.elk, s.S); fs.readSync(T, rec, 0, REC, i * REC); cmp++;
  const d = []; for (let j = 0; j < REC; j++) if (t[j] !== rec[j]) { const nm = j < 0xe0 ? `z${j.toString(16)}` : (0x800 + j - 0xe0).toString(16); d.push(nm); cnt[nm] = (cnt[nm] || 0) + 1; }
  if (d.length) bad++; if (logicSum(t) !== logicSum(rec)) { sumbad++; if (sumbad < 4) console.log(`loop ${i}: logic sum differs: ${d.join(" ")}`); } };
s.play(log); while (s.mode === "play") s.runField();
console.log(`${cmp} loops; ${bad} differ in some byte, ${sumbad} in the logic checksum; bytes: ${JSON.stringify(cnt)}`);
