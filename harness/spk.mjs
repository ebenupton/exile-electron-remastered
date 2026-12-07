// spk.mjs -- step 2's test of the sprite bank's kernel on the emulated Electron (SPR=1 node harness/spk.mjs REPEAT):
// the hand-made records of build/sp/rec.json (sp/mkrec.py) put on the ring REPEAT times over (an even number
// leaves the screen as it was), then the fields until the ring is empty; every slot's length, and the raster.
import { ELK } from "./elk.mjs"; import fs from "fs";
const C = await ELK.create({}); const S = C.S, P = C.P; const SB = (await C.mem(P.d_spb, 1))[0]; const h = (n) => n.toString(16), hx = (a) => a.map((v) => v.toString(16).padStart(2, "0")).join("");
const rec = JSON.parse(fs.readFileSync("build/sp/rec.json")), REP = +(process.argv[2] || 2); const all = []; for (let i = 0; i < REP; i++) all.push(...rec);
if (all.length > 63) throw new Error("more records than the ring holds");
await C.cmd("fields 100"); await C.cmd(`lspan bfe5 bfe8`); await C.cmd("timing");
const put = async (n, f) => C.cmd(`romput ${SB} ${h(S[n])} ${hx(all.map(f))}`);
const before = Buffer.concat([await C.mem(0x3000, 0x2800), await C.mem(0x5800, 0x2800)]);
await put("r_n", (r) => r.n); await put("r_f", (r) => r.f); await put("r_dl", (r) => r.d & 255); await put("r_dh", (r) => r.d >> 8); await put("r_sl", (r) => r.s & 255); await put("r_sh", (r) => r.s >> 8); await put("r_x", (r) => r.x); await put("r_y", (r) => r.y);
await C.cmd(`romput ${SB} ${h(S.q_h)} 00`); await C.cmd(`romput ${SB} ${h(S.q_t)} ${hx([all.length])}`);
let fields = 0; const prog = [];
for (; fields < 40; ) { await C.cmd("fields 1"); fields++; const q = (await C.romm(SB, S.q_h, 2)); prog.push(q[0]); if (q[0] === q[1]) break; }
await C.cmd("fields 20"); const after = Buffer.concat([await C.mem(0x3000, 0x2800), await C.mem(0x5800, 0x2800)]); let diff = 0; for (let i = 0; i < 0x5000; i++) if (before[i] !== after[i]) diff++;
console.log(`${all.length} records (${REP} x ${rec.length}): the ring empty after ${fields} fields (records done at each field's end: ${prog.join(" ")}); screen bytes changed ${diff}`);
C.send("lspanlog"); for (;;) { const l = await C.reply(); if (l.startsWith("@ok")) break; console.log(l.slice(0, 60)); }
console.log((await C.cmd("timing")).slice(0, 300)); C.close(); process.exit(0);
