// kcreate_t.mjs [N]: the making of particles (kp_open, kp_make: src/kq.6502) against a model of what they are to do: a
// random request each time, and the table empty, part full or full (when a particle at random is displaced).
import { ELK } from "./elk.mjs";
const h = (n) => n.toString(16); const ST = "/Users/ebenupton/exile/port4/build/oracle-state.bin"; const N = +(process.argv[2] || 500);
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = C.P; await C.cmd("fields 400");
const rom = async (a, n) => Buffer.from((await C.cmd(`romm 5 ${h(a)} ${h(n)}`)).slice(3).trim(), "hex");
const PS = 0xbf00, VW = 7, VH = +(process.env.NVH || 4); const R = (n) => Math.random() * n | 0; const hx = (a) => Buffer.from(a).toString("hex");
const T = await C.mem(P.particle_tables, 121); const KC = [0x3f, 0x00, 0x40, 0x7f, 0xc0, 0xff, 0xbf, 0x80];
const rnd = (S) => { let a = S[3] + S[0]; S[0] = a & 255; a = S[0] + S[2] + (a >> 8); S[2] = a & 255; a = S[2] + S[1] + (a >> 8); S[1] = a & 255; a = S[1] + S[3] + (a >> 8); S[3] = a & 255; return S[3]; };
const sat = (a, b, c) => { const s = a + b + c, r = s & 255; return (~(a ^ b) & (a ^ r) & 0x80) ? (0x7f + (s >> 8)) & 255 : r; };
const sx = (v) => v & 0x80 ? v - 256 : v;
let nopen = 0, nmake = 0, bad = 0, resync = 0; const say = (m) => { bad++; if (bad < 8) console.log(m); };
for (let t = 0; t < N; t++) {
  await C.cmd(`bp ${h(P.kp_lean)} 5`); let r = await C.cmd("run 3000"); if (!r.startsWith("@hit")) { console.log("no slot"); break; }
  const sn = (await C.mem(P.kp_sn, 1))[0], S = await C.mem(P.kp_snap + sn, 9), vx0 = S[0] | S[1] << 8, vy0 = S[2] | S[3] << 8;
  const ty = 11 * R(11), n = 1 + R(3), x = (vx0 + R(VW * 256)) & 0xffff, y = (vy0 + R(VH * 256)) & 0xffff;
  const Rq = [ty, n, x & 255, y & 255, x >> 8, y >> 8, R(256), R(256), R(256), R(256), R(256), R(256), R(256), R(64), R(64), 0];
  const kn = [0xff, R(31), 0x1f][R(3)]; const tab = []; for (let k = 0; k < 256; k++) tab.push(R(256));
  for (let k = 0; k < 32; k++) { const px = (vx0 + R((VW + 2) * 256) - 256) & 0xffff, py = (vy0 + R((VH + 2) * 256) - 256) & 0xffff; tab[k * 8 + 2] = px & 255; tab[k * 8 + 3] = py & 255; tab[k * 8 + 4] = px >> 8; tab[k * 8 + 5] = py >> 8; }
  const cache = []; for (let k = 0; k < 32; k++) cache.push(R(256), 0x30 + R(0x50), [0, 1, 2, 4, 8, 0x15, 0x2a, 0x3f][R(8)], 0, 0, 0, 0, 0);
  await C.cmd(`romput 5 ${h(PS)} ${hx(tab)}`); await C.cmd(`romput 5 ${h(P.kp_cache)} ${hx(cache)}`); await C.cmd(`romput 5 ${h(P.pq_q)} ${hx(Rq)}`);
  await C.cmd(`romput 5 ${h(P.kp_n)} ${hx([kn, (kn * 8) & 255])}`); await C.cmd(`romput 5 ${h(P.kp_idx)} ff`); await C.cmd(`romput 5 ${h(P.kp_ph)} 00`); await C.cmd(`romput 5 ${h(P.cr_n)} 00`);
  await C.cmd(`romput 5 ${h(P.pq_head)} 10000000`);   // (head 16, tail 0, no kill)
  await C.cmd(`bp ${h(P.kp_open)} 5`); r = await C.cmd("run 3000"); if (!r.startsWith("@hit")) { console.log("no open"); break; }
  const G = [...await rom(P.cr_rng, 4)];
  await C.cmd(`bp ${h(P.kp_openx)} 5`); r = await C.cmd("run 3000"); if (!r.startsWith("@hit")) { console.log("no open end"); break; }
  // the model: a request opened
  const fl = T[ty + 6], m = fl & 0x80 ? 255 : 0, mx = fl & 0x40 ? Rq[7] : Rq[9], my = fl & 0x40 ? Rq[8] : Rq[10], ovx = Rq[9] & m, ovy = Rq[10] & m; const p = [Rq[2], Rq[3], Rq[4], Rq[5]];
  let s = 0; const ab = (v) => { s = s << 1 | (v >= 0x80 ? 1 : 0); return v >= 0x80 ? (256 - v) & 255 : v; }; let d = ab(my), A = ab(mx);
  if (A >= d) { [A, d] = [d, A]; s = s << 1 | 1; } else s <<= 1;
  let an = 0; for (let k = 0; k < 5; k++) { A = (A << 1) & 255; let b = 0; if (A >= d) { A = (A - d) & 255; b = 1; } an = (an << 1 | b) & 255; }
  let tt = (((an ^ KC[s & 7] ^ 0x80) ^ Rq[6]) & m) ^ Rq[6];
  let vx = ((rnd(G) & T[ty + 2]) + T[ty + 3]) & 255; A = 0;
  for (let k = 0; k < 5; k++) { const b = tt & 1; tt >>= 1; let c = 0; if (b) { const q = A + vx; A = q & 255; c = q >> 8; } A = A >> 1 | c << 7; }
  if (tt & 1) { const yy = vx; vx = (yy - A) & 255; A = yy; } tt >>= 1;
  if (tt & 1) { const yy = (256 - A) & 255; A = vx; vx = yy; } tt >>= 1;
  if (tt & 1) { const yy = (256 - A) & 255; vx = (256 - vx) & 255; A = yy; }
  const vy = A;
  const off = (sh, o, sz, bit) => { const ma = ((fl << sh) & 255 & o & 0x80) ? 255 : 0, w0 = sz & ma, mb = fl & bit ? 255 : 0, a = (((sz >> 1) ^ w0) & mb) ^ w0; return (a + (sz & 1 & mb)) & 255; };
  let q = off(3, Rq[12], Rq[14], 8) + p[1]; p[1] = q & 255; p[3] = (p[3] + (q >> 8)) & 255; q = off(5, Rq[11], Rq[13], 2) + p[0]; p[0] = q & 255; p[2] = (p[2] + (q >> 8)) & 255;
  { const g = await rom(P.cr_n, 11), want = [n, ty, fl, ...p, vx, vy, ovx, ovy]; nopen++; const e = []; ["n", "kind", "flags", "x low", "y low", "x", "y", "speed across", "speed down", "object's across", "object's down"].forEach((nm, k) => { if (g[k] !== want[k]) e.push(`${nm} ${h(g[k])}, should be ${h(want[k])}`); });
    const tl = (await rom(P.pq_tail, 1))[0]; if (tl !== 16) e.push(`tail ${tl}`); if (e.length) say(`open ${t} (kind ${ty}, flags ${h(fl)}, request ${hx(Rq)}): ${e.join("; ")}`); }
  // ... and its particles
  let cn = kn; const Tb = tab.slice(), Ca = cache.slice();
  for (let k = 0; k < n; k++) {
    await C.cmd(`bp ${h(P.kp_make)} 5`); r = await C.cmd("run 3000"); if (!r.startsWith("@hit")) { console.log("no make"); break; }
    const G2 = [...await rom(P.cr_rng, 4)], M0 = await C.mem(0, 0x8000), sn2 = (await C.mem(P.kp_sn, 1))[0], S2 = await C.mem(P.kp_snap + sn2, 9), wx = S2[0] | S2[1] << 8, wy = S2[2] | S2[3] << 8;
    const cn0 = (await rom(P.cr_n, 1))[0];
    await C.cmd(`bp ${h(P.kp_makex)} 5`); r = await C.cmd("run 3000"); if (!r.startsWith("@hit")) { console.log("no make end"); break; }
    if ((await rom(P.cr_n, 1))[0] === cn0) { resync++; r = await C.cmd("run 3000"); }   // (elkx stops a slice late: a stop at the unit's first instruction can be the last one's)
    const M = Buffer.from(M0); let tg; if (cn === 0x1f) { tg = G2[1] & 0xf8; const ox = Tb[tg + 2] | Tb[tg + 4] << 8, oy = Tb[tg + 3] | Tb[tg + 5] << 8; if ((((ox - wx) & 0xffff) >> 8) < VW && (((oy - wy) & 0xffff) >> 8) < VH) M[Ca[tg] | Ca[tg + 1] << 8] ^= Ca[tg + 2]; } else { cn = (cn + 1) & 255; tg = (cn * 8) & 255; }
    const typ = (G2[1] & T[ty + 5]) ^ T[ty + 4], ttl = ((rnd(G2) & T[ty + 0]) + T[ty + 1]) & 255;
    const one = (v, vr, pr, lo, hi) => { const rr = rnd(G2), b0 = rr & 1; let a = (rr >> 1) & T[ty + vr]; if (b0) a ^= 255; const pv = sat(a, v, b0), qq = (G2[1] & T[ty + pr]) + lo; return [pv, qq & 255, (hi + (qq >> 8)) & 255]; };
    let [pvx, xl, xh] = one(vx, 9, 7, p[0], p[2]), [pvy, yl, yh] = one(vy, 10, 8, p[1], p[3]);
    const X = ((xl | xh << 8) + sx(pvx)) & 0xffff, Y = ((yl | yh << 8) + sx(pvy)) & 0xffff; pvy = sat(pvy, ovy, 0); pvx = sat(pvx, ovx, 0);
    const want = [pvx, pvy, X & 255, Y & 255, X >> 8, Y >> 8, ttl, typ]; for (let j = 0; j < 8; j++) Tb[tg + j] = want[j]; Ca[tg] = 0; Ca[tg + 1] = 0x2f; Ca[tg + 2] = 0;
    const g = await rom(PS, 256), gc = await rom(P.kp_cache, 256), kk = await rom(P.kp_n, 2), M1 = await C.mem(0, 0x8000), e = []; nmake++;
    for (let j = 0; j < 256; j++) if (g[j] !== Tb[j]) { e.push(`table+${h(j)} (place ${h(tg)}): ${h(g[j])}, should be ${h(Tb[j])}`); if (e.length > 3) break; }
    for (let j = 0; j < 256; j++) if ((j & 7) < 3 && gc[j] !== Ca[j]) { e.push(`kept+${h(j)}: ${h(gc[j])}, should be ${h(Ca[j])}`); break; }
    if (kk[0] !== cn || kk[1] !== ((cn * 8) & 255)) e.push(`count ${h(kk[0])}/${h(kk[1])}, should be ${h(cn)}`);
    let sd = 0; for (let a = 0x3000; a < 0x8000; a++) if (M[a] !== M1[a]) { if (sd++ < 2) e.push(`screen ${h(a)}: ${h(M1[a])}, should be ${h(M[a])}`); }
    if (e.length) say(`make ${t}.${k} (kind ${ty}, table ${h(kn)}): ${e.join("; ")}`);
  }
}
console.log(`${nopen} requests opened, ${nmake} particles made: ${bad} wrong (${resync} stops resynchronised)`); C.close(); process.exit(bad ? 1 : 0);
