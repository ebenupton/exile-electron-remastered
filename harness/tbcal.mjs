// tbcal.mjs -- the scroll scheduler's segment costs on a TESTBED build: measured (span es_seg2 -> next es_seg2 or
// es_ret) against predicted (es_dbg, the segment's own cost), by path code (es_pc) and the span's end
import { ELK } from "./elk.mjs";
const ROOT = "/Users/ebenupton/exile/port4", ST = `${ROOT}/build/oracle-state.bin`;
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = C.P; const h = (n) => n.toString(16);
await C.cmd(`span ${h(P[process.env.TOP || "es_seg2"])} ${h(P[process.env.EXIT || "es_ret"])} 6 ${h(P.es_dbg)} ${h(P.es_dq)}`);
await C.cmd(`span2 ${h(P[process.env.TOP || "es_seg2"])} 6 ${h(P.es_dbg)} ${h(P.es_dq)}`);
await C.cmd(`fields ${+(process.argv[2] || 2000)}`);
C.send("spanlog"); const rows = []; for (;;) { const l = await C.reply(); if (l.startsWith("@ok")) break; rows.push(l); }
const m = new Map();
for (const l of rows) { const f = l.split(" "); if (f[0] !== "@s") continue; const b = [0, 2, 4, 6].map((i) => parseInt(f[1].slice(i, i + 2), 16)), pred = +f[2], meas = parseInt(f[3]), x = / x x\d+$/.test(l) ? "ret" : "cont", n = +(/x(\d+)$/.exec(l)?.[1] || 1);
  if (/T/.test(f[3])) continue;
  const k = `ty ${b[0] & 3} f ${(b[0] >> 2) & 1} d ${(b[0] >> 3) & 1} z ${(b[0] >> 4) & 1} ${x} nA ${b[1]} nB ${b[2]} nb ${b[3]} pred ${pred} meas ${meas} resid ${meas - pred}`; m.set(k, (m.get(k) || 0) + n); }
for (const [k, v] of [...m.entries()].sort()) console.log(k, "x" + v);
C.close(); process.exit(0);
