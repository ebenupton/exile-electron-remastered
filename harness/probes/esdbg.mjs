import { ELK } from "/Users/ebenupton/exile/port4/harness/elk.mjs"; import { esvars } from "./esvars.mjs";
const ROOT = "/Users/ebenupton/exile/port4", ST = `${ROOT}/build/oracle-state.bin`;
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = { ...C.P, ...esvars() }; const h = (n) => n.toString(16);
await C.cmd(`bp ${h(P.elk_slot)} 99`); for (let i = 0; i < +process.argv[2]; i++) await C.cmd("run 5");
const rd = async (n, k = 1) => [...(await C.romm(6, P[n] & 0x3fff, k))];
for (let f = 0; f < +(process.argv[3] || 6); f++) { await C.cmd("run 5"); const o = await C.mem(P.elk_ox, 2); const m = await C.mem(P.elk_mx, 4);
  const w = await rd("es_w", 2), e = await rd("es_e", 2), r1 = await rd("es_r1", 2);
  console.log(`state ${await rd("ej_state")} job ${await rd("ej_job")} p ${await rd("ej_p")} dir ${await rd("es_dir")} ox ${o[0] << 24 >> 24} mx ${m[0] | m[1] << 8} W ${w[0] | w[1] << 8} E ${e[0] | e[1] << 8} r1 ${r1[0] | r1[1] << 8} sx ${await rd("ps_sx", 4)} n ${await rd("ps_n", 4)} rb ${await rd("ps_rbl", 4)} n_rows ${await rd("es_n")} tile ${await rd("es_tile")} ks ${await rd("es_ks")} kx ${(await rd("es_kx", 4)).map(h)} costs ${(await rd("es_cl", 7)).map((x, i) => x)} `); }
C.close(); process.exit(0);
