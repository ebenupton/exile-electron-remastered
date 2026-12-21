// tbdump.mjs -- TESTBED=1 TB_DUMP=1 builds: every map square's descriptor (sprite, palette, flips, x low,
// y low, as plot_background_square receives them from the game's own map code) -> build/squares.bin
// (256 x 256 squares, 5 bytes each, row-major by square y then x).
import { ELK } from "./elk.mjs"; import fs from "fs";
const ROOT = "/Users/ebenupton/exile/port4", ST = `${ROOT}/build/oracle-state.bin`;
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = C.P; const h = (n) => n.toString(16);
await C.cmd(`bp ${h(P.tb_dumped)} 99`);
const out = Buffer.alloc(256 * 256 * 5);
for (let by = 0; by < 32; by++) for (let bx = 0; bx < 32; bx++) {
  const r = await C.cmd("run 200"); if (!r.startsWith("@hit")) { console.log("no batch", by, bx, r); process.exit(3); }
  const t = await Promise.all(["sqd_spr", "sqd_pal", "sqd_flp", "sqd_xl", "sqd_yl"].map((n) => C.mem(P[n], 64)));
  for (let i = 0; i < 64; i++) { const sy = by * 8 + (i >> 3), sx = bx * 8 + (i & 7); for (let k = 0; k < 5; k++) out[(sy * 256 + sx) * 5 + k] = t[k][i]; }
}
fs.writeFileSync(`${ROOT}/build/squares.bin`, out); console.log("build/squares.bin written"); C.close(); process.exit(0);
