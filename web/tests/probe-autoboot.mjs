// probe: the automatic boot (SPACE at the title, 0 at the options), then the recording, against an elkrun trace
import fs from "fs"; import { nodeSession } from "./node-env.mjs"; import { KeyLog, traceRecord } from "../site/elkcore.mjs";
const N = +(process.argv[2] || 500);
const s = await nodeSession(); const T = fs.openSync(process.env.TRACE, "r"); const REC = 0x459; const t0 = Date.now();
const K = fs.readFileSync("/Users/ebenupton/exile/port/build/min/loopkeys.bin");
const log = new KeyLog({ first_hit: 6, start: "boot" }, new Uint8Array(K.buffer, K.byteOffset, 39 * N));
let bad = 0, cmp = 0; const rec = Buffer.alloc(REC);
s.onLoop = (L) => { const i = L - 6; if (i < 0 || i >= N) return; const t = traceRecord(s.elk, s.S); fs.readSync(T, rec, 0, REC, i * REC); cmp++; if (Buffer.compare(Buffer.from(t), rec)) bad++; };
s.autoBoot(); s.play(log); let f = 0;
while (s.mode === "play") { s.runField(); if (++f % 200 === 0 && s.auto) console.log(f, s.auto.phase); }
console.log(`game started at field ${s.firstGameField ?? "?"}; ${cmp} loops, ${bad} differ; ${s.elk.fields()} fields, ${Date.now() - t0} ms; autoFailed ${!!s.autoFailed}`);
