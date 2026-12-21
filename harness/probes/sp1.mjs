import { ELK } from "/Users/ebenupton/exile/port4/harness/elk.mjs"; import { esvars } from "./esvars.mjs";
const ROOT = "/Users/ebenupton/exile/port4", ST = `${ROOT}/build/oracle-state.bin`;
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = { ...C.P, ...esvars() }; const h = (n) => n.toString(16);
const a = (n) => { const [b, o] = n.split("+"); return h((P[b] ?? parseInt(b, 16)) + (+o || 0)); };
const [A, X, SL, F] = process.argv.slice(2);
await C.cmd(`span ${a(A)} ${a(X)} ${SL || 6} ${a("es_n")} ${a("es_n")}`); await C.cmd(`fields ${F || 1200}`);
const agg = new Map();
C.send("spanlog"); for (;;) { const l = await C.reply(); if (l.startsWith("@ok")) break; const f = l.split(" "); if (!l.includes(" x ")) continue; agg.set(f[3], (agg.get(f[3]) || 0) + +(/x(\d+)$/.exec(l)[1])); }
console.log(`${A}->${X}:`, [...agg.entries()].sort((p, q) => q[1] - p[1]).slice(0, 8).map(([k, v]) => `${k}x${v}`).join(" "));
C.close(); process.exit(0);
