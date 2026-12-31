// pstep_t.mjs [N]: the particles' step (kp_step, hot/part.6502) against a model of what it is to do, a step at a time:
// in the slot of one unit (ss_7) a particle is put in the table at random about the window and its clip (inside, at
// the edges, outside; dying; fast; of every type; with a kept pixel or none; above and below the waterline), the unit
// is left to run, and the particle's record, its kept pixel, the table's other particles, the pass's place and
// every byte of the screen are compared with the model's.
import { boot, h, Rn, sx } from "./plib.mjs";
const N = +(process.argv[2] || 2000); const C = await boot(), S = C.S; await C.cmd("fields 300"); const BG8 = C.F && C.F.pf_bg8 !== undefined;   // (section 50: the playfield's background colour 8)
const PT = [0x00, 0x03, 0x0c, 0x0f, 0x30, 0x33, 0x3c, 0x3f]; const R8 = () => Rn(256);
let n = 0, bad = 0, nk = 0; const KX = async (i) => S.kx !== undefined ? [(await C.sp(S.kx + i, 1))[0], (await C.sp(S.ky + i, 1))[0]] : [...await C.pa(S.kp_c + 8 * i + 3, 2)];   /* (pa: the keys in the kept record, AUX's) */ const kinds = {}; const say = (m) => { if (bad++ < 8) console.log(m); };
for (let t = 0; t < N; t++) {
  await C.slot(6); await C.slot(7); const w = await C.win(); if (w.hold) { t--; continue; }
  const last = Rn(32), i = Rn(last + 1), parts = {}, cache = {};
  for (let k = 0; k < 32; k++) { const p = C.at(w, Rn(w.cl_w), Rn(w.cl_n)); parts[k] = C.rec(R8(), R8(), p.x, p.y, R8(), R8()); cache[k] = [R8(), 0x30 + Rn(0x50), 0]; }
  { const where = Rn(8), dc = where < 5 ? Rn(w.cl_w) : where === 5 ? [0, w.cl_w - 1, w.cl_w, 255][Rn(4)] : Rn(256), rr = where < 5 ? Rn(w.cl_n) : where === 6 ? [0, w.cl_n - 1, w.cl_n, 255][Rn(4)] : Rn(256), p = C.at(w, dc, rr);
    const slow = Rn(3) > 0; parts[i] = C.rec(slow ? Rn(33) - 16 : R8(), slow ? Rn(33) - 16 : Rn(8) ? R8() : [0x7f, 0x80, 0x7e, 0x82][Rn(4)], p.x, p.y, Rn(6) ? R8() : Rn(3), R8());
    cache[i] = [R8(), 0x30 + Rn(0x50), Rn(3) ? [0, 0x01, 0x02, 0x15, 0x2a, 0x3f, 0x30, 0x0c][Rn(8)] : 0]; }
  const y0w = ((w.wy << 3) + Rn(w.cl_n * 64)) & 0xffff, wl = Rn(3) ? (Rn(2) ? 0xffff : 0) : y0w;
  await C.force({ hold: 0, n: last, idx: 8 * i, left: i + 1, crn: 0, crph: 0, head: 0, tail: 0, wl, parts, cache });
  const s0 = await C.state(), M0 = await C.mem(0x3000, 0x5000), k0 = await KX(last);
  await C.slot(8); const s1 = await C.state(), M1 = await C.mem(0x3000, 0x5000);
  // the model
  const X = 8 * i, p = [...s0.s.subarray(X, X + 8)], c = [...s0.c.subarray(X, X + 3)], M = Buffer.from(M0), e = [];
  M[(c[0] | c[1] << 8) - 0x3000] ^= c[2];
  const x0 = p[2] | p[4] << 8, y0 = p[3] | p[5] << 8, ty = p[7], grav = ty & 0x10, below = y0 >= wl, g = grav ? (below ? 0xfd : 1) : 0;
  let vy = p[1]; { const s = vy + g, r = s & 255; if (!(~(vy ^ g) & (vy ^ r) & 0x80)) vy = r; }
  const tw = grav && below ? (ty & 0xf8) | 6 | ((p[6] ^ p[2]) & 1) : ty, col = ((tw & 7) + ((tw >> 3) & 1)) & 7, ty1 = (tw & 0xf8) | col, ttl = (p[6] - 1) & 255;
  const x1 = (x0 + sx(p[0])) & 0xffff, y1 = (y0 + sx(vy)) & 0xffff, dc = (((x1 >> 5) & 255) - w.cl_x) & 255, rr = (((y1 >> 6) & 255) - w.cl_r) & 255;
  let fate = "drawn", want, wc;
  if (ttl === 0) fate = "died"; else if (dc >= w.cl_w) fate = "left across"; else if (rr >= w.cl_n) fate = "left up or down";
  else { let a = w.cl_pa + 8 * dc + 576 * rr; if (a >= 0x8000) a -= 0x5000; a |= (y1 >> 3) & 7; let m = PT[col] & ((x1 >> 4) & 1 ? 0x55 : 0xaa), life = ttl; const b = M[a - 0x3000];
    const bgd = BG8 ? (b & 0xc0) !== 0xc0 : (b & 0xc0) !== 0;   // (section 50, BG8: every pixel's bit 3 flipped, so background unless both are set)
    if (bgd && !(tw & 0x20)) { fate = "met background"; m = 0; life = 1; } else { M[a - 0x3000] ^= m; if (bgd) fate = "drawn on background (a survivor)"; }
    want = [p[0], vy, x1 & 255, y1 & 255, x1 >> 8, y1 >> 8, life, ty1]; wc = [a & 255, a >> 8, m]; }
  const gone = !want; if (gone) { want = [...s0.s.subarray(8 * last, 8 * last + 8)]; wc = [...s0.c.subarray(8 * last, 8 * last + 3)]; }
  for (let k = 0; k < 32; k++) for (let j = 0; j < 8; j++) { const exp = k === i && !(gone && i === last) ? want[j] : s0.s[8 * k + j]; if (gone && k === last) continue; if (s1.s[8 * k + j] !== exp) e.push(`particle ${k}'s byte ${j}: ${h(s1.s[8 * k + j])}, should be ${h(exp)}`); }
  for (let k = 0; k < 32; k++) for (let j = 0; j < 3; j++) { let exp = k === i ? wc[j] : s0.c[8 * k + j]; if (gone && k === last) { if (j < 2) continue; exp = 0; } if (s1.c[8 * k + j] !== exp) e.push(`particle ${k}'s kept ${["address low", "address high", "pixel"][j]}: ${h(s1.c[8 * k + j])}, should be ${h(exp)}`); }
  const wn = gone ? (last - 1) & 255 : last; if (s1.n !== wn || (s1.n8 !== undefined && s1.n8 !== ((8 * wn) & 255))) e.push(`last particle ${h(s1.n)} (offset ${s1.n8}), should be ${h(wn)}`);
  if ((s1.idx !== undefined && s1.idx !== ((X - 8) & 255)) || s1.left !== i) e.push(`the pass: next ${s1.idx}, ${s1.left} left: should be ${h((X - 8) & 255)}, ${i}`);
  if (!gone) { const kk = await KX(i), k = [kk[0]], ky = [kk[1]], wx = (want[4] & 0x1f) | (want[2] & 0xe0), wy = ((((want[5] << 1) | (want[3] >> 7)) << 3) | (want[4] & 7)) & 255;   // (its keys, section 23)
    if (k[0] !== wx || ky[0] !== wy) e.push(`keys ${h(k[0])} ${h(ky[0])}, should be ${h(wx)} ${h(wy)}`); }
  if (k0 && gone && i !== last) { nk++; const k = await KX(i); if (k[0] !== k0[0] || k[1] !== k0[1]) e.push(`keys ${h(k[0])} ${h(k[1])}, should be the last's ${h(k0[0])} ${h(k0[1])}`); }
  let sd = 0; for (let a = 0; a < 0x5000; a++) if (M[a] !== M1[a]) { if (sd++ < 3) e.push(`screen &${h(a + 0x3000)}: ${h(M1[a])}, should be ${h(M[a])} (was ${h(M0[a])})`); }
  n++; kinds[fate] = (kinds[fate] || 0) + 1;
  if (e.length) say(`step ${t} (particle ${i} of ${last + 1}: ${p.map((v) => h(v)).join(" ")}; kept ${c.map((v) => h(v)).join(" ")}; clip ${w.cl_x},${w.cl_w} ${w.cl_r},${w.cl_n} first cell &${h(w.cl_pa)}; waterline ${h(wl)}; ${fate}): ${e.slice(0, 6).join("; ")}`);
}
console.log(`pstep_t: ${n} steps: ${bad} wrong (keys moved with the last: ${nk}); ${Object.entries(kinds).map(([k, v]) => `${k} ${v}`).join(", ")}`); C.kill(); process.exit(bad ? 1 : 0);
