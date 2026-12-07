// spstate.mjs -- SPR=1 node harness/spstate.mjs FIELDS [EVERY]: the sprite bank's state every EVERY fields (debugging)
import { ELK } from "./elk.mjs";
const C = await ELK.create({}); const S = C.S, P = C.P; const N = +(process.argv[2] || 600), E = +(process.argv[3] || 100);
const SB = (await C.mem(P.d_spb, 1))[0]; await C.cmd("fields 200");
for (let f = 0; f < N; f += E) { await C.cmd(`fields ${E}`);
  const g = async (n, k = 1) => [...(await C.romm(SB, S[n], k))];
  const wx = await g("w_x", 2), wy = await g("w_y", 2), w = [wx[0] | wx[1] << 8, wy[0] | wy[1] << 8];
  const lp = await C.mem(P.d_loops, 2), reg = await C.regs();
  console.log(`field ${f + E}: loops ${lp[0] | lp[1] << 8} pc ${reg.pc.toString(16)} slot ${reg.slot} win ${w} st ${(await g("st", 4))} bz ${(await g("bz", 4))} ph ${(await g("p_ph", 4))} k ${(await g("k_ok", 4))} nlk ${(await g("n_lk", 4))} rr ${await g("q_r")} fr_n ${await g("fr_n")} ft ${await g("ft_r")}/${await g("ft_w")} seq ${await g("fl_seq")} c0: col ${(((await g("c_xl"))[0] | (await g("c_xh"))[0] << 8) - w[0] + 1024 & 2047) - 1024} line ${(((await g("c_yl"))[0] | (await g("c_yh"))[0] << 8) - w[1] + 4096 & 8191) - 4096} cd ${await g("c_da")},${await g("c_db")},${await g("c_dl")},${await g("c_de")} n0: line ${(((await g("n_yl"))[0] | (await g("n_yh"))[0] << 8) - w[1] + 4096 & 8191) - 4096} wb ${await g("n_wb")}`); }
C.close(); process.exit(0);
