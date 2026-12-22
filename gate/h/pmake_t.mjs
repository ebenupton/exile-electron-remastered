// pmake_t.mjs [N]: the making of particles (kp_open1, kp_open2, kp_make: hot/part.6502) against a model of what they
// are to do (the original's sums, on the particles' own random numbers), each in the slot of one unit (ss_7) from a
// state made at random: a request's first half (where, the motion, the angle, the speed); its second (the speeds
// along the angle, the object's size, the request done with); one particle of an open request (the table empty,
// part full, or full, when a particle at random is displaced and its pixel taken off).
import { boot, h, Rn, sx, rnd, sat, KTAB as T, PQ } from "./plib.mjs";
const N = +(process.argv[2] || 600); const C = await boot(), S = C.S; await C.cmd("fields 300");
const R8 = () => Rn(256), KC = [0x3f, 0x00, 0x40, 0x7f, 0xc0, 0xff, 0xbf, 0x80]; let bad = 0, n1 = 0, n2 = 0, n3 = 0; const say = (m) => { if (bad++ < 10) console.log(m); };
const cr = async () => { const g = async (nm, k = 1) => [...await (C.pa || C.sp)(S["cr_" + nm], k)]; return { n: (await g("n"))[0], ph: (await g("ph"))[0], ty: (await g("ty"))[0], fl: (await g("fl"))[0], p: await g("p", 4), vx: (await g("vx"))[0], vy: (await g("vy"))[0], ovx: (await g("ovx"))[0], ovy: (await g("ovy"))[0], t: (await g("t"))[0], rng: await g("rng", 4) }; };
const cmp = (e, what, got, want) => { if (got !== want) e.push(`${what} ${h(got)}, should be ${h(want)}`); };
const at = async () => { for (;;) { await C.slot(6); await C.slot(7); const w = await C.win(); if (!w.hold) return w; } };
for (let t = 0; t < N; t++) {
  // ---- a request's first half
  { const w = await at(), p = C.at(w, Rn(w.cl_w), Rn(w.cl_n)), ty = 11 * Rn(11), tail = 16 * Rn(8), G = [R8(), R8(), R8(), R8()];
    const q = [ty, 1 + Rn(32), p.x & 255, p.y & 255, p.x >> 8, p.y >> 8, R8(), Rn(4) ? R8() : [0, 0x80, 0x7f, 1][Rn(4)], Rn(4) ? R8() : [0, 0x80, 0x7f, 1][Rn(4)], Rn(4) ? R8() : [0, 0x80, 0x7f, 0xff][Rn(4)], Rn(4) ? R8() : [0, 0x80, 0x7f, 0xff][Rn(4)], R8(), R8(), Rn(64), Rn(64), Rn(2) ? T[ty + 6] : R8()];
    await C.force({ hold: 0, left: 0, crn: 0, crph: 0, head: (tail + 16) & 0x7f, tail, q, rng: G }); await C.slot(8); const g = await cr(), e = [];
    const fl = q[15], m = fl & 0x80 ? 255 : 0,   // (pt: the flags from the request)
      mx = fl & 0x40 ? q[7] : q[9], my = fl & 0x40 ? q[8] : q[10];
    let s = 0; const ab = (v) => { s = s << 1 | (v >= 0x80 ? 1 : 0); return v >= 0x80 ? (256 - v) & 255 : v; }; let d = ab(my), A = ab(mx);
    if (A >= d) { [A, d] = [d, A]; s = s << 1 | 1; } else s <<= 1;
    let an = 0; for (let k = 0; k < 5; k++) { A = (A << 1) & 255; let b = 0; if (A >= d) { A = (A - d) & 255; b = 1; } an = (an << 1 | b) & 255; }
    const tt = (((an ^ KC[s & 7] ^ 0x80) ^ q[6]) & m) ^ q[6], vx = ((rnd(G) & T[ty + 2]) + T[ty + 3]) & 255;
    cmp(e, "kind", g.ty, ty); cmp(e, "flags", g.fl, fl); [2, 3, 4, 5].forEach((j, k) => cmp(e, `place ${k}`, g.p[k], q[j])); cmp(e, "object's across", g.ovx, q[9]); cmp(e, "object's down", g.ovy, q[10]);   // (pt: masked by the making)
    cmp(e, "angle", g.t, tt); cmp(e, "speed", g.vx, vx); cmp(e, "half opened", g.ph, 1); cmp(e, "to make", g.n, 0); G.forEach((v, k) => cmp(e, `random ${k}`, g.rng[k], v)); cmp(e, "tail", (await C.mem(PQ.TAIL, 1))[0], tail);
    n1++; if (e.length) say(`first half ${t} (request ${q.map((v) => h(v)).join(" ")}, flags ${h(fl)}): ${e.join("; ")}`); }
  // ---- its second half
  { const w = await at(), p = C.at(w, Rn(w.cl_w), Rn(w.cl_n)), ty = 11 * Rn(11), tail = 16 * Rn(8), fl = T[ty + 6], vx0 = R8(), tt0 = R8(), P0 = [p.x & 255, p.y & 255, p.x >> 8, p.y >> 8];
    const q = [ty, Rn(33), 0, 0, 0, 0, R8(), R8(), R8(), R8(), R8(), R8(), R8(), Rn(64), Rn(64), 0];
    await C.force({ hold: 0, left: 0, crn: 0, crph: 1, head: (tail + 16) & 0x7f, tail, q, cr: { ty, fl, p: P0, vx: vx0, t: tt0, ovx: R8(), ovy: R8() } }); await C.slot(8); const g = await cr(), e = [];
    let vx = vx0, tt = tt0, A = 0; for (let k = 0; k < 5; k++) { const b = tt & 1; tt >>= 1; let c = 0; if (b) { const z = A + vx; A = z & 255; c = z >> 8; } A = A >> 1 | c << 7; }
    if (tt & 1) { const yy = vx; vx = (yy - A) & 255; A = yy; } tt >>= 1; if (tt & 1) { const yy = (256 - A) & 255; A = vx; vx = yy; } tt >>= 1; if (tt & 1) { const yy = (256 - A) & 255; vx = (256 - vx) & 255; A = yy; }
    const off = (sh, o, sz, bit) => { const ma = ((fl << sh) & 255 & o & 0x80) ? 255 : 0, w0 = sz & ma, mb = fl & bit ? 255 : 0, a = (((sz >> 1) ^ w0) & mb) ^ w0; return (a + (sz & 1 & mb)) & 255; };
    const P1 = [...P0]; let z = off(3, q[12], q[14], 8) + P1[1]; P1[1] = z & 255; P1[3] = (P1[3] + (z >> 8)) & 255; z = off(5, q[11], q[13], 2) + P1[0]; P1[0] = z & 255; P1[2] = (P1[2] + (z >> 8)) & 255;
    cmp(e, "speed across", g.vx, vx); cmp(e, "speed down", g.vy, A); P1.forEach((v, k) => cmp(e, `place ${k}`, g.p[k], v)); cmp(e, "to make", g.n, q[1]); cmp(e, "half opened", g.ph, 0); cmp(e, "tail", (await C.mem(PQ.TAIL, 1))[0], (tail + 16) & 0x7f);
    n2++; if (e.length) say(`second half ${t} (kind ${ty}, flags ${h(fl)}, speed ${h(vx0)}, angle ${h(tt0)}, object ${q.slice(11, 15).map((v) => h(v)).join(" ")}): ${e.join("; ")}`);
    await C.slot(6); await C.force({ crn: 0, head: 0, tail: 0 }); }
  // ---- a particle of it
  { const w = await at(), p = C.at(w, Rn(w.cl_w), Rn(w.cl_n)), ty = 11 * Rn(11), last = [-1, Rn(31), 31][Rn(3)], G = [R8(), R8(), R8(), R8()], crn = 1 + Rn(4), parts = {}, cache = {};
    for (let k = 0; k < 32; k++) { parts[k] = [R8(), R8(), R8(), R8(), R8(), R8(), R8(), R8()]; cache[k] = [R8(), 0x30 + Rn(0x50), k <= last ? [0, 0x01, 0x02, 0x15, 0x2a, 0x3f][Rn(6)] : 0]; }
    const c0 = { ty, p: [p.x & 255, p.y & 255, p.x >> 8, p.y >> 8], vx: R8(), vy: R8(), ovx: Rn(3) ? 0 : R8(), ovy: Rn(3) ? 0 : R8() };
    await C.force({ hold: 0, left: 0, crn, crph: 0, head: 0, tail: 0, n: last, parts, cache, cr: c0, rng: G });
    const s0 = await C.state(), M0 = await C.mem(0x3000, 0x5000); await C.slot(8); const s1 = await C.state(), M1 = await C.mem(0x3000, 0x5000), e = [], M = Buffer.from(M0);
    let cn = last, tg; if (cn === 31) { tg = G[1] & 0xf8; M[(s0.c[tg] | s0.c[tg + 1] << 8) - 0x3000] ^= s0.c[tg + 2]; } else { cn = cn + 1; tg = 8 * cn; M[(s0.c[tg] | s0.c[tg + 1] << 8) - 0x3000] ^= s0.c[tg + 2]; }
    const typ = (G[1] & T[ty + 5]) ^ T[ty + 4], ttl = ((rnd(G) & T[ty + 0]) + T[ty + 1] + 1) & 255;   // (pt: one more: SEC)
    const one = (v, vr, pr, lo, hi) => { const rr = rnd(G), b0 = rr & 1; let a = (rr >> 1) & T[ty + vr]; if (b0) a ^= 255; const pv = sat(a, v, b0), qq = (G[1] & T[ty + pr]) + lo; return [pv, qq & 255, (hi + (qq >> 8)) & 255]; };
    let [pvx, xl, xh] = one(c0.vx, 9, 7, c0.p[0], c0.p[2]), [pvy, yl, yh] = one(c0.vy, 10, 8, c0.p[1], c0.p[3]);
    const X = (xl | xh << 8) & 0xffff, Y = (yl | yh << 8) & 0xffff, m0 = T[ty + 6] & 1 ? 255 : 0, gv = T[ty + 4] & 0x10 ? 1 : 0;   // (pt: no step on; the object's velocity by the flags' bit 0; less gravity's once)
    pvy = sat(((c0.ovy & m0) - gv) & 255, pvy, 0); pvx = sat(c0.ovx & m0, pvx, 0);
    const want = [pvx, pvy, X & 255, Y & 255, X >> 8, Y >> 8, ttl, typ];
    for (let k = 0; k < 256; k++) { const exp = k >= tg && k < tg + 8 ? want[k - tg] : s0.s[k]; if (s1.s[k] !== exp) { e.push(`table + ${h(k)} (the new particle is at ${h(tg)}): ${h(s1.s[k])}, should be ${h(exp)}`); if (e.length > 4) break; } }
    for (let k = 0; k < 32; k++) for (let j = 0; j < 3; j++) { const exp = 8 * k === tg && j === 2 ? 0 : s0.c[8 * k + j]; if (s1.c[8 * k + j] !== exp) e.push(`particle ${k}'s kept byte ${j}: ${h(s1.c[8 * k + j])}, should be ${h(exp)}`); }
    cmp(e, "last particle", s1.n, cn); if (s1.n8 !== undefined) cmp(e, "its offset", s1.n8, 8 * cn); cmp(e, "to make", s1.crn, crn - 1); G.forEach((v, k) => cmp(e, `random ${k}`, s1.rng[k], v));
    let sd = 0; for (let a = 0; a < 0x5000; a++) if (M[a] !== M1[a]) { if (sd++ < 2) e.push(`screen &${h(a + 0x3000)}: ${h(M1[a])}, should be ${h(M[a])}`); }
    n3++; if (e.length) say(`making ${t} (kind ${ty}, last particle ${last}): ${e.slice(0, 6).join("; ")}`);
    await C.slot(6); await C.force({ crn: 0 }); }
}
console.log(`pmake_t: ${n1} first halves, ${n2} second halves, ${n3} particles made: ${bad} wrong`); C.kill(); process.exit(bad ? 1 : 0);
