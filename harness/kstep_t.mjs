// kstep_t.mjs [N]: the particles' step (kp_u1, src/kq.6502) against a model of what it is to do, one step at a time: each
// field a particle is put in the table's first place, at random about the view: the particle's record, its kept pixel, the screen bytes it touches, and where the kernel goes next.
import { ELK } from "./elk.mjs";
const h = (n) => n.toString(16); const ST = "/Users/ebenupton/exile/port4/build/oracle-state.bin"; const N = +(process.argv[2] || 2000);
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = C.P;
const rom = async (a, n) => Buffer.from((await C.cmd(`romm 5 ${h(a)} ${h(n)}`)).slice(3).trim(), "hex");
const PS = 0xbf00, VW = 7, VH = +(process.env.NVH || 4), PAGES = 0x50; const R = (n) => Math.random() * n | 0; const hx = (a) => Buffer.from(a).toString("hex");
const pt = await rom(P.pixel_table_C ?? P.pixel_table, 8);
let n = 0, bad = 0, drawn = 0, gone = 0; const kinds = {};
await C.cmd("fields 400");   // (the game's first loops: until it has told the kernels where the view is)
for (let t = 0; t < N; t++) {
  await C.cmd(`bp ${h(P.kp_lean)} 5`); let r = await C.cmd("run 3000"); if (!r.startsWith("@hit")) { console.log("no slot:", r); break; }
  { const sn = (await C.mem(P.kp_sn, 1))[0], S = await C.mem(P.kp_snap + sn, 9), vx = S[0] | S[1] << 8, vy = S[2] | S[3] << 8, w = S[6] | S[7] << 8;
    const x = (vx + R((VW + 2) * 256) - 256) & 0xffff, y = R(4) ? (vy + R((VH + 2) * 256) - 256) & 0xffff : (w + R(512) - 256) & 0xffff;
    const rec = [R(256), R(8) ? R(256) : [0x7f, 0x80, 0x7e, 0x82][R(4)], x & 0xff, y & 0xff, x >> 8, y >> 8, R(6) ? R(256) : R(3), R(256)];
    await C.cmd(`romput 5 ${h(PS)} ${hx(rec)}`); await C.cmd(`romput 5 ${h(P.kp_cache)} ${hx([R(256), 0x30 + R(0x50), R(4) ? [0, 1, 2, 4, 8, 0x15, 0x2a, 0x3f][R(8)] : 0])}`);
    await C.cmd(`romput 5 ${h(P.kp_idx)} 00`); await C.cmd(`romput 5 ${h(P.kp_ph)} 00`); await C.cmd(`romput 5 ${h(P.kp_n)} 0000`);
    await C.cmd(`romput 5 ${h(P.cr_n)} 00`); await C.cmd(`romput 5 ${h(P.pq_head)} 000000`); }
  await C.cmd(`bp ${h(P.kp_u1)} 5`); r = await C.cmd("run 3000"); if (!r.startsWith("@hit")) { console.log("no step:", r); break; }
  const idx = (await rom(P.kp_idx, 1))[0], ps = await rom(PS + idx, 8), ca = await rom(P.kp_cache + idx, 3);
  const sn = (await C.mem(P.kp_sn, 1))[0], S = await C.mem(P.kp_snap + sn, 9), M0 = await C.mem(0, 0x8000);
  await C.cmd(`bp ${h(P.kp_u1x)} 5`); r = await C.cmd("run 3000"); if (!r.startsWith("@hit")) { console.log("no end:", r); break; }
  const ps1 = await rom(PS + idx, 8), ca1 = await rom(P.kp_cache + idx, 3), M1 = await C.mem(0, 0x8000), idx1 = (await rom(P.kp_idx, 1))[0], ph1 = (await rom(P.kp_ph, 1))[0];
  // the model
  const x0 = ps[2] | ps[4] << 8, y0 = ps[3] | ps[5] << 8, vx0 = S[0] | S[1] << 8, vy0 = S[2] | S[3] << 8, w = S[6] | S[7] << 8;
  const inview = (x, y) => (((x - vx0) & 0xffff) >> 8) < VW && (((y - vy0) & 0xffff) >> 8) < VH;
  const M = Buffer.from(M0); const oa = ca[0] | ca[1] << 8; if (inview(x0, y0)) M[oa] ^= ca[2];
  const ty = ps[7], below = y0 >= w ? 1 : 0, gi = ((ty & 0x10) >> 3) | below, g = [0, 0, 1, 0xfd][gi];
  let vy = ps[1]; const s = vy + g, ovf = (~(vy ^ g) & (vy ^ s) & 0x80) !== 0; if (!ovf) vy = s & 0xff;
  let col = ty & 7; if (gi === 3) col = 6 | ((ps[6] ^ ps[2]) & 1); col = (col + ((ty & 8) >> 3)) & 7; const ty1 = (ty & 0x78) | col;
  const ttl = (ps[6] - 1) & 0xff, alive = ttl >= 1;
  const sx = (v) => v & 0x80 ? v - 256 : v; const x1 = (x0 + sx(ps[0])) & 0xffff, y1 = (y0 + sx(vy)) & 0xffff;
  const dx = (x1 - vx0) & 0xffff, dy = (y1 - vy0) & 0xffff, ok = (dx >> 8) < VW && (dy >> 8) < VH && alive;
  const lo = (dx & 0xe0) + S[8], t16 = ((((dx >> 8) & 7) + (lo >> 8)) << 8 | (lo & 0xff)) >> 2, l = (dy & 0xff) >> 3, row = (l >> 3) | (((dy >> 8) & 3) << 2);
  let ad = ((S[4] | S[5] << 8) + row * 576 + t16) & 0xffff; let hi = ad >> 8; if (hi >= 0x80) hi -= PAGES; ad = hi << 8 | (ad & 0xff) | (l & 7);
  const mask = [0xaa, 0x55][(dx >> 4) & 1] & pt[col];
  let hit = false; if (ok) { const b = M[ad]; hit = (b & 0xc0) !== 0 && !(ty & 0x20); if (!hit) M[ad] = b ^ mask; }
  const rm = !ok || hit, want = [ps[0], vy, x1 & 0xff, y1 & 0xff, x1 >> 8, y1 >> 8, ttl, ty1];
  const e = []; for (let k = 0; k < 8; k++) if (ps1[k] !== want[k]) e.push(`record+${k}: ${h(ps1[k])}, should be ${h(want[k])}`);
  if (ok) { if ((ca1[0] | ca1[1] << 8) !== ad) e.push(`kept address ${h(ca1[0] | ca1[1] << 8)}, should be ${h(ad)}`); if (ca1[2] !== mask) e.push(`kept pixel ${h(ca1[2])}, should be ${h(mask)}`); }
  else { if (ca1[2] !== 0) e.push(`kept pixel ${h(ca1[2])} of a particle not drawn`); if (ca1[1] < 0x30 || ca1[1] >= 0x80) e.push(`kept page ${h(ca1[1])}`); }
  if (ph1 !== (rm ? 1 : 0)) e.push(`gone ${ph1}, should be ${rm ? 1 : 0}`);
  const wi = rm ? idx : idx === 0 ? 0xff : idx - 8; if (idx1 !== wi) e.push(`next ${h(idx1)}, should be ${h(wi)}`);
  let sd = 0; for (let a = 0x3000; a < 0x8000; a++) if (M[a] !== M1[a]) { sd++; if (sd < 3) e.push(`screen ${h(a)}: ${h(M1[a])}, should be ${h(M[a])}`); }
  n++; if (ok && !hit) drawn++; if (rm) gone++; kinds[`${gi}${ty & 0x28 ? "+" : ""}`] = (kinds[`${gi}${ty & 0x28 ? "+" : ""}`] || 0) + 1;
  if (e.length && bad < 3) console.log(`   snap ${S.toString("hex")} sn ${sn} rec ${ps.toString("hex")} dx ${h(dx)} dy ${h(dy)} t16 ${h(t16)} row ${row}`);
  if (e.length) { bad++; if (bad < 6) console.log(`step ${t} (particle ${idx / 8}, type ${h(ty)}): ${e.join("; ")}`); }
}
console.log(`${n} steps: ${bad} wrong; ${drawn} drawn, ${gone} gone; by gravity/water case: ${JSON.stringify(kinds)}`); C.close(); process.exit(bad ? 1 : 0);
