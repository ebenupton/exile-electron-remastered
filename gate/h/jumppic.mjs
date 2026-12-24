// jumppic.mjs OUT [JUMPS]: (jump) the pictures of the first three fields shown after a jump (PF=1: the playfield's demo made to call pf_init at random squares: jumplock.mjs),
// one md5 a field, to compare two builds' (diff of the two OUTs).  env: SEED, ROOT (elk.mjs's)
import { ELK } from "./elk.mjs"; import fs from "fs"; import crypto from "crypto";
const OUT = process.argv[2], N = +(process.argv[3] || 60); let seed = +(process.env.SEED || 1); const rnd = (n) => ((seed = (seed * 1103515245 + 12345) & 0x7fffffff) >> 8) % n;
const C = await ELK.create({}); const P = C.P, h = (n) => n.toString(16), h2 = (n) => n.toString(16).padStart(2, "0"); await C.cmd("fields 60"); const EB = (await C.mem(P.d_bank, 1))[0];
const loop = (await C.mem(P.d_loop, 3)).toString("hex"), GO = P.d_go, pp = `${OUT}.ppm`, out = []; let lit = 0;
await C.cmd(`bp ${h(P.pf_fr_end)} ${EB}`); await C.cmd("run 5"); await C.cmd("run 5");
for (let k = 0; k < N; k++) {
  const d1 = 1 + rnd(32), d2 = 1 + rnd(255), X = rnd(256), Y = 65 + rnd(160), lv = (Y * 32 + rnd(200) - 40) & 8191, wl = Buffer.from([...Array(4).fill((lv * 8) & 255), ...Array(4).fill((lv >> 5) & 255)]).toString("hex");
  await C.cmd(`put a00 a0${h2(d1)}a2${h2(d2)}cad0fd88d0fa78a9008d${h2((P.d_pos + 1) & 255)}${h2((P.d_pos + 1) >> 8)}4c${h2(GO & 255)}${h2(GO >> 8)}`); await C.cmd(`put ${h(P.d_x0 + 1)} ${h2(X)}`); await C.cmd(`put ${h(P.d_y0 + 1)} ${h2(Y)}`); await C.cmd(`put ${h(P.d_wl)} ${wl}`);
  await C.cmd(`put ${h(P.d_loop)} 4c000a`); await C.cmd("run 5"); await C.cmd(`put ${h(P.d_loop)} ${loop}`); await C.cmd(`bp ${h(P.pf_init)} ${EB}`); await C.cmd("run 30"); await C.cmd(`bp ${h(P.pi_p)} ${EB}`); await C.cmd("run 60"); await C.cmd(`bp ${h(P.pf_fr_end)} ${EB}`); const m = [];
  for (let f = 0; f < 3; f++) { await C.cmd(f ? "run 5" : "fields 1"); await C.cmd(`screen ${pp}`); const d = fs.readFileSync(pp), px = d.subarray(d.length - 1024 * 313 * 3); let w = Buffer.alloc(0); for (let y = 0; y < 256; y++) w = Buffer.concat([w, px.subarray(y * 3072, y * 3072 + 3072)]); if (!f && w.some((v) => v)) lit++; m.push(crypto.createHash("md5").update(w).digest("hex").slice(0, 12)); if (k === +(process.env.KEEP ?? -1)) fs.copyFileSync(pp, `${OUT}-${f}.ppm`); }
  out.push(`${X} ${Y} ${m.join(" ")}`);
}
fs.writeFileSync(OUT, out.join("\n") + "\n"); console.log(`jumppic: ${N} jumps, ${lit} with something lit in the first field; the first field's picture the same as the third's in ${out.filter((l) => l.split(" ")[2] === l.split(" ")[4]).length}`); C.close(); process.exit(0);
