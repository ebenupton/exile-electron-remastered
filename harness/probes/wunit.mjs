// wunit.mjs -- the world scroller's units: es_jsr -> es_ret spans by unit and vt_ln (WORLD=1; env KMASK, FIELDS)
import { ELK } from "/Users/ebenupton/exile/port4/harness/elk.mjs"; import fs from "fs";
const C = await ELK.create({}); const P = C.P; const h = (n) => n.toString(16);
await C.cmd("run 100"); const EB = (await C.mem(P.w_bank, 1))[0];
const E = Object.fromEntries(fs.readFileSync("/Users/ebenupton/exile/port4/build/world/engine.6502", "utf8").split("\n").map((l) => /^(\w+) = &(\w+)/.exec(l)).filter(Boolean).map((m) => [m[1], parseInt(m[2], 16)]));
const vt_ln = E.ENG_HBUF + 168 + 87;
const inv = Object.fromEntries(Object.entries(P).map(([k, v]) => [v, k]));
const N = +(process.argv[2] || 1500), KMASK = +(process.env.KMASK || 15);
await C.cmd(`span ${h(P.es_jsr)} ${h(P.es_out)} ${EB} ${h(vt_ln)} ${h(P.es_jsr + 1)}`); await C.cmd(`span2 ${h(P.es_ret)} ${EB} ${h(vt_ln)} ${h(P.es_jsr + 1)}`);
let seed = 777; const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) >> 8;
for (let f = 0; f < N; f += 40) { const kf = process.env.KFIX ? +process.env.KFIX : ([1, 2, 4, 8, 5, 6, 9, 10, 4, 8, 4, 8][rnd() % 12] & KMASK); await C.cmd(`bp ${h(P.w_slot)} 99`); await C.cmd(`put ${h(P.w_kforce)} 0${kf.toString(16)}`); await C.cmd("run 5"); await C.cmd("bp ffff 99"); await C.cmd("fields 40"); }
const agg = new Map();
C.send("spanlog"); for (;;) { const l = await C.reply(); if (l.startsWith("@ok")) break; const f = l.split(" "); const tg = f[1]; const tgt = parseInt(tg.slice(2, 4) + tg.slice(0, 2), 16); const k = `${inv[tgt] || tg}${l.includes(" x ") ? " (to out)" : ""} n${+f[2] & 255} cyc ${f[3]}`; agg.set(k, (agg.get(k) || 0) + +(/x(\d+)$/.exec(l)[1])); }
const by = new Map(); for (const [k, v] of agg) { const [n, c] = k.split(" cyc "); if (!by.has(n)) by.set(n, []); by.get(n).push([+c, v]); }
for (const [n, a] of [...by.entries()].sort()) console.log(n + ":", a.sort((p, q) => p[0] - q[0]).map(([c, v]) => `${c}x${v}`).join(" ").slice(0, 300));
C.close(); process.exit(0);
