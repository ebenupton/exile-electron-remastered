import { ELK } from "/Users/ebenupton/exile/port4/harness/elk.mjs"; import { esvars } from "./esvars.mjs";
const ROOT = "/Users/ebenupton/exile/port4", ST = `${ROOT}/build/oracle-state.bin`;
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = { ...C.P, ...esvars() }; const h = (n) => n.toString(16);
const inv = Object.fromEntries(Object.entries(P).map(([k, v]) => [v, k]));
// unit bodies: es_jsr -> es_ret; tag: the unit (es_jsr + 1), d: es_n (rows) and the next byte
await C.cmd(`span ${h(P.es_jsr)} ${h(P.es_out)} 6 ${h(P.es_n)} ${h(P.es_jsr + 1)}`); await C.cmd(`span2 ${h(P.es_ret)} 6 ${h(P.es_n)} ${h(P.es_jsr + 1)}`);
await C.cmd(`fields ${process.argv[2] || 1500}`);
const agg = new Map();
C.send("spanlog"); for (;;) { const l = await C.reply(); if (l.startsWith("@ok")) break; const f = l.split(" "); const tg = f[1]; const tgt = parseInt(tg.slice(2, 4) + tg.slice(0, 2), 16); const k = `${inv[tgt] || tg}${l.includes(" x ") ? " (to out)" : ""} cyc ${f[3]}`; agg.set(k, (agg.get(k) || 0) + +(/x(\d+)$/.exec(l)[1])); }
const by = new Map(); for (const [k, v] of agg) { const [n, c] = k.split(" cyc "); if (!by.has(n)) by.set(n, []); by.get(n).push([+c, v]); }
for (const [n, a] of [...by.entries()].sort()) console.log(n + ":", a.sort((p, q) => p[0] - q[0]).map(([c, v]) => `${c}x${v}`).join(" ").slice(0, 420));
C.close(); process.exit(0);
