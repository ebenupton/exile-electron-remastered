import { ELK } from "/Users/ebenupton/exile/port4/harness/elk.mjs"; import { esvars } from "./esvars.mjs"; import fs from "fs";
const ROOT = "/Users/ebenupton/exile/port4", ST = `${ROOT}/build/oracle-state.bin`;
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = { ...C.P, ...esvars() }; const h = (n) => n.toString(16);
const eng = Object.fromEntries(fs.readFileSync(`${ROOT}/build/engine.6502`, "utf8").split("\n").map((l) => /^(\w+) = &(\w+)/.exec(l)).filter(Boolean).map((m) => [m[1], parseInt(m[2], 16)]));
const dbg = eng.ENG_HBUF + 511;
await C.cmd(`span ${h(P.elk_slot)} ${h(P.elk_slot_end)} 6 ${h(dbg)} ${h(dbg)}`); await C.cmd(`fields ${process.argv[2] || 3000}`);
const N = ["choose", "calc", "pick", "tile", "fill", "commit", "miss", "slownext"]; const agg = new Map();
C.send("spanlog"); for (;;) { const l = await C.reply(); if (l.startsWith("@ok")) break; const f = l.split(" "); if (!l.includes(" x ")) continue; const b = parseInt(f[1].slice(0, 2), 16); const sig = N.filter((_, i) => b & (1 << i)).join("+"); if (!agg.has(sig)) agg.set(sig, new Map()); const m = agg.get(sig); const c = Math.round(+f[3] / 4) * 4; m.set(c, (m.get(c) || 0) + +(/x(\d+)$/.exec(l)[1])); }
for (const [sig, m] of [...agg.entries()].sort()) console.log(sig.padEnd(44), [...m.entries()].sort((p, q) => p[0] - q[0]).map(([c, v]) => `${c}x${v}`).join(" ").slice(0, 150));
C.close(); process.exit(0);
