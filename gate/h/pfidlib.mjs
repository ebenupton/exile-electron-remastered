// pfidlib.mjs -- the particle fidelity check's analysis (gate/h/pfid.mjs, gate/h/pfid-bbc.mjs; docs/minimal-port-plan.md section 66).
// A dump is a list of samples, one a game loop: { s, n, pl: [x, x low, y, y low, sprite, flags] (the player), p: [32 x 8 bytes:
// vx vy x-low y-low x y life type] } -- the BBC's particle table (&2905, enhanced) or the sprite bank's (kp_s): the same layout.
// track() follows each particle from sample to sample: one at s+1 is one at s moved d steps (d = 0..maxd: the port's pass may be part
// done when it is sampled; the BBC's is always 1), its life down by d and its place by about d x its velocity.  Each followed
// particle: its first and last sample, its life when first and last seen, its first place against the player's (pixels across,
// 16 a square; lines down, 32 a square), its first velocity.
export const sx = (v) => (v > 127 ? v - 256 : v);
const wrap = (d) => ((d + 32768) % 65536 + 65536) % 65536 - 32768;
const parts = (r) => { const out = []; for (let k = 0; k < r.n; k++) { const q = r.p.slice(8 * k, 8 * k + 8); out.push({ vx: sx(q[0]), vy: sx(q[1]), X: q[4] * 256 + q[2], Y: q[5] * 256 + q[3], life: q[6], ty: q[7] }); } return out; };
export function track(R, maxd) {
  let live = []; const done = [];
  for (const r of R) {
    const cur = parts(r), used = new Set(), nl = [];
    for (const t of live) { const a = t.last; let best = null;
      cur.forEach((b, j) => { if (used.has(j)) return; const d = a.life - b.life; if (d < 0 || d > maxd) return; if (((a.ty ^ b.ty) & 0xf0) && d === 0) return;
        const ex = Math.abs(wrap(b.X - a.X - d * b.vx)), ey = Math.abs(wrap(b.Y - a.Y - d * b.vy)); if (ex <= 3 * d + 1 && ey <= 4 * d + 1) { const sc = ex + ey + 2 * d; if (!best || sc < best[0]) best = [sc, j]; } });
      if (best) { used.add(best[1]); t.last = cur[best[1]]; t.s1 = r.s; nl.push(t); } else done.push(t); }
    cur.forEach((b, j) => { if (used.has(j)) return; const pl = r.pl, PX = pl[0] * 256 + pl[1], PY = pl[2] * 256 + pl[3];
      nl.push({ s0: r.s, s1: r.s, first: b, last: b, dx: wrap(b.X - PX) / 16, dy: wrap(b.Y - PY) / 8, spr: pl[4], ty: b.ty }); });
    live = nl;
  }
  return done.filter((t) => t.s0 > R[0].s);   // (those alive at the start or the end of the dump are left out: their lives are cut by it)
}
const mean = (v) => v.reduce((a, b) => a + b, 0) / (v.length || 1), sd = (v) => { const m = mean(v); return Math.sqrt(mean(v.map((x) => (x - m) ** 2))); };
const qt = (v, p) => { const s = [...v].sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.floor(p * s.length))]; }, med = (v) => qt(v, 0.5), iqr = (v) => qt(v, 0.75) - qt(v, 0.25);
// the statistics the check compares, for a kind (type & mask = value) and, for spawns, a neighbourhood of the player
export function stats(R, maxd, val, mask, near) {
  let T = track(R, maxd).filter((t) => (t.ty & mask) === val); if (near) T = T.filter((t) => Math.abs(t.dx) < near[0] && Math.abs(t.dy) < near[1]);
  const L = T.map((t) => t.s1 - t.s0 + 1), F = T.map((t) => t.first.life), O = T.filter((t) => t.spr >= 2);
  const steps = T.reduce((a, t) => a + t.first.life - t.last.life, 0), loops = T.reduce((a, t) => a + t.s1 - t.s0, 0);
  return { n: T.length, seen: mean(L), life0: mean(F), life0sd: sd(F), natural: T.filter((t) => t.last.life <= 1).length / (T.length || 1), steps: loops ? steps / loops : 0,
    alive: mean(R.map((r) => r.n)), dxmed: med(T.map((t) => t.dx)), dxiqr: iqr(T.map((t) => t.dx)), dymed: med(T.map((t) => t.dy)), dyiqr: iqr(T.map((t) => t.dy)),
    dyVmed: O.length ? med(O.map((t) => t.dy)) : null, absvx: med(T.map((t) => Math.abs(t.first.vx))), vxsd: sd(T.map((t) => t.first.vx)), vysd: sd(T.map((t) => t.first.vy)) };
}
