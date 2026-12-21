// hdrdump.mjs N OUT: at each sprite header's end (kq_rowpatch, the kernel bank), the operands the header patched
// from the entry's constants, keyed by the sprite (its base, sheet pointer, step, lines, offset): to compare two builds.
import { ELK } from "./elk.mjs"; import fs from "fs";
const h = (n) => n.toString(16); const ST = "/Users/ebenupton/exile/port4/build/oracle-state.bin"; const N = +(process.argv[2] || 1000);
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = C.P;
const rd = async (nm, off, n) => (await C.cmd(`romm 7 ${h((P[nm] + off) & 0x3fff)} ${h(n)}`)).slice(3).trim();
const F = [["kq1_go", 0, 3], ["kq1_k", 1, 1], ["kq1_m", 1, 1], ["kq2_go", 0, 3], ["kq2_k", 1, 1], ["kq2_m", 1, 1], ["kql_k", 1, 1], ["kql_y0", 1, 1], ["kql_m", 1, 1],
  ["kql_go", 1, 2], ["kqa_m1", 1, 1], ["kqa_m2", 1, 1], ["kqa_step", 0, 1], ["kqo_st1", 0, 1], ["kqo_st2", 0, 1], ["kq_ncols", 0, 1], ["kq_tag", 1, 2], ["kq_cbl", 0, 4], ["kq_cbh", 0, 4]];
await C.cmd("fields 300");
const out = {};
for (let t = 0; t < N; t++) {
  await C.cmd(`bp ${h(P.kq_rowpatch)} 7`); const r = await C.cmd("run 3000"); if (!r.startsWith("@hit")) { console.log("no header:", r); break; }
  const key = [await rd("kq_base", 0, 2), await rd("kq_src", 0, 2), await rd("kq_step", 0, 2), await rd("kq_lines", 0, 1), await rd("kq_d", 0, 1)].join(".");
  const v = []; for (const [nm, o, n] of F) v.push(await rd(nm, o, n));
  out[key] = v.join(" ");
  await C.cmd("run 20");
}
fs.writeFileSync(process.argv[3], JSON.stringify(out)); console.log(Object.keys(out).length, "sprites"); C.close(); process.exit(0);
