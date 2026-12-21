// pfspan.mjs -- PF=1 (the demo) or SPR=1 (the two banks' driver; MODE as sptb) node harness/pfspan.mjs FIELDS KEYS:
// the playfield's slot on the emulated Electron: 2 MHz cycles from pf_slot to the engine's setup_frame, by the
// paths taken (bits: 1 no move, 2 column step, 4 vertical step, 8 a blank cell of a column, 10 a blank tile,
// 20 a blank cell of a vertical step), with KEYS held (0-15; x: the host's own): every path must be the same
// length (a vertical step's four, 2 apart); then elkx's lockr and the distinct raster timings.
import { ELK, SPR } from "./elk.mjs";
const C = await ELK.create({}); const P = C.P; await C.cmd("fields 80");
const h = (n) => n.toString(16);
if (process.argv[3] !== "x") await C.cmd(`put ${h(P.d_kforce)} ${(+process.argv[3]).toString(16).padStart(2, "0")}`); await C.cmd(`bp ${h(P.pf_fr_end)} 99`); await C.cmd("run 5"); await C.cmd("bp ffff 99"); await C.cmd("fields 5"); await C.cmd("lockr"); await C.cmd("timing");
await C.cmd(`lspan ${h(P.pf_slot)} ${h(P.ENG_SETUP_FRAME)} ${h(P.pf_jidle)} ${h(P.pf_jcol)} ${h(P.vj_do)} ${h(P.cj_blank)} ${h(P.cj_sb)} ${h(P.vj_blank)}`); await C.cmd(`fields ${+(process.argv[2] || 300)}`);
let o = ""; C.send("lspanlog"); for (;;) { const l = await C.reply(); if (l.startsWith("@ok")) break; o += l.slice(3) + "; "; }
console.log(`${SPR ? "driver" : "demo"} keys ${process.argv[3]}: ${o} ${await C.cmd("lockr")} ${(await C.cmd("timing")).replace(/\[lock \d+\/\d+ /g, "[").replace(/\]x\d+/g, "]").split(" ").filter((v, i, a) => a.indexOf(v) === i).join(" ")}`); C.close(); process.exit(0);
