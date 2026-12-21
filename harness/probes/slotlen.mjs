import { ELK } from "/Users/ebenupton/exile/port4/harness/elk.mjs"; import { esvars } from "./esvars.mjs";
const ROOT = "/Users/ebenupton/exile/port4", ST = `${ROOT}/build/oracle-state.bin`;
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = { ...C.P, ...esvars() }; const h = (n) => n.toString(16);
const inv = Object.fromEntries(Object.entries(P).map(([k, v]) => [v, k]));
await C.cmd(`span ${h(P.elk_slot)} ${h(P.elk_slot_end)} 6 ${h(P.es_jsr + 1)} ${h(P.es_jsr + 1)}`); await C.cmd(`fields ${process.argv[2] || 2000}`);
const agg = new Map();
C.send("spanlog"); for (;;) { const l = await C.reply(); if (l.startsWith("@ok")) break; const f = l.split(" "); if (!l.includes(" x ")) continue; const tg = f[1]; const tgt = parseInt(tg.slice(2, 4) + tg.slice(0, 2), 16); const k = `${(inv[tgt] || tg).padEnd(12)} ${Math.round(+f[3] / 4) * 4}`; agg.set(k, (agg.get(k) || 0) + +(/x(\d+)$/.exec(l)[1])); }
for (const [k, v] of [...agg.entries()].sort((p, q) => q[1] - p[1]).slice(0, +(process.argv[3] || 14))) console.log(String(v).padStart(5), k);
C.close(); process.exit(0);
