// spspan.mjs -- SPR=1 node harness/spspan.mjs FIELDS [A B]: the lengths (2 MHz cycles) of the sprite bank's
// slots on the emulated Electron (from the inter-bank area's JSR to its return), or of any span A to B (hex)
import { ELK } from "./elk.mjs";
const C = await ELK.create({}); await C.cmd("fields 80");
const a = process.argv[3] || "bfe3", b = process.argv[4] || "bfe6";   // (pf/ipc.6502: the playfield's call of the sprite bank's gate; path 1: sp_field, which is not timed)
await C.cmd(`lspan ${a} ${b} ${process.argv.length > 5 ? process.argv.slice(5).join(" ") : C.S.sp_field.toString(16)}`); await C.cmd(`fields ${+(process.argv[2] || 300)}`);
C.send("lspanlog"); for (;;) { const l = await C.reply(); if (l.startsWith("@ok")) break; console.log(l); }
console.log(await C.cmd("timing")); C.close(); process.exit(0);
