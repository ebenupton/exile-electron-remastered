// tbpass.mjs -- the scroll scheduler's passes on a TESTBED build: each pass (es_pass to the next es_pass) against
// what it was charged (er_c), by the unit it ran (es_jsr's operand)
import { ELK } from "./elk.mjs";
const ROOT = "/Users/ebenupton/exile/port4", ST = `${ROOT}/build/oracle-state.bin`;
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = C.P; const h = (n) => n.toString(16);
const er_c = P.er_c ?? 0xA7B2;
await C.cmd(`span ${h(P.es_pass)} ${h(P.es_out)} 6 ${h(er_c)} ${h(P.es_jsr + 1)}`);
await C.cmd(`span2 ${h(P.es_pass)} 6 ${h(er_c)} ${h(P.es_jsr + 1)}`);
await C.cmd(`fields ${+(process.argv[2] || 2000)}`);
C.send("spanlog"); const rows = []; for (;;) { const l = await C.reply(); if (l.startsWith("@ok")) break; rows.push(l); }
const names = Object.fromEntries(["es_u_start", "es_u_sq", "es_u_band", "es_u_seg", "es_u_commit"].map((n) => [P[n], n]));
const m = new Map();
for (const l of rows) { const f = l.split(" "); if (f[0] !== "@s" || /T/.test(f[3])) continue; const u = parseInt(f[1].slice(2, 4) + f[1].slice(0, 2), 16), chg = +f[2], meas = parseInt(f[3]), x = / x x\d+$/.test(l) ? "out" : "pass", n = +(/x(\d+)$/.exec(l)?.[1] || 1);
  const k = `${names[u] || h(u)} ${x} charged ${chg} measured ${meas} resid ${meas - chg}`; m.set(k, (m.get(k) || 0) + n); }
for (const [k, v] of [...m.entries()].sort()) console.log(k, "x" + v);
C.close(); process.exit(0);
