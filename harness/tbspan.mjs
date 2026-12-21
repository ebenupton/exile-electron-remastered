// tbspan.mjs -- the span probe on a TESTBED build (no oracle): node harness/tbspan.mjs top exit [fields] [d] [t]
// (labels or hex; elkx's span: cycles from top to exit, with 2 bytes at d at the top and t at the exit)
import { ELK } from "./elk.mjs"; import fs from "fs";
const ROOT = "/Users/ebenupton/exile/port4", ST = `${ROOT}/build/oracle-state.bin`;
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = C.P; const h = (n) => n.toString(16);
const [t0, x0, F, d0, g0] = process.argv.slice(2); const a = (n) => h(P[n] ?? parseInt(n, 16));
await C.cmd(`span ${a(t0)} ${a(x0)} 6 ${a(d0 || "ej_n")} ${a(g0 || "ej_n")}`);
await C.cmd(`fields ${+(F || 2000)}`);
C.send("spanlog"); const rows = []; for (;;) { const l = await C.reply(); if (l.startsWith("@ok")) break; rows.push(l); }
const m = new Map(); for (const l of rows) { const f = l.split(" "); const k = f[3]; const n = +(/x(\d+)$/.exec(l)?.[1] || 1); m.set(k, (m.get(k) || 0) + n); }
const tot = [...m.values()].reduce((p, q) => p + q, 0); let sum = 0; for (const [k, v] of m) sum += parseInt(k) * v;
console.log(`${t0}->${x0}: ${tot} spans, mean ${(sum / tot).toFixed(0)} cycles; ` + [...m.entries()].sort((p, q) => q[1] - p[1]).slice(0, 12).map(([k, v]) => `${k}x${v}`).join(" "));
C.close(); process.exit(0);
