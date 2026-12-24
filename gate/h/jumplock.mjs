// jumplock.mjs [JUMPS]: the raster lock after a jump (PF=1): the playfield's demo made to call pf_init again and again, at random squares and random places
// in the field; for each: the count that decides the field's parity (pj_sync), and the lock of the fields after it (elkx lockr: the marker's place on line 0).
// env: SEED, F (fields watched after each: 6)
import { ELK } from "./elk.mjs";
const N = +(process.argv[2] || 200), F = +(process.env.F || 6); let seed = +(process.env.SEED || 1); const rnd = (n) => ((seed = (seed * 1103515245 + 12345) & 0x7fffffff) >> 8) % n;
const C = await ELK.create({}); const P = C.P, h = (n) => n.toString(16), h2 = (n) => n.toString(16).padStart(2, "0"); await C.cmd("fields 60"); const EB = (await C.mem(P.d_bank, 1))[0];
const loop = (await C.mem(P.d_loop, 3)).toString("hex"), GO = P.d_go; const tm = {}; const cnt = {}, pos = {}, first = {}; let off = 0, lo = 1e9, hi = -1; const mark = P.pj_c3 !== undefined, len = {};
await C.cmd(`bp ${h(P.pf_fr_end)} ${EB}`); await C.cmd("run 5"); await C.cmd("run 5");
for (let k = 0; k < N; k++) {
  await C.cmd(`put a00 a0${h2(1 + rnd(32))}a2${h2(1 + rnd(255))}cad0fd88d0fa78a9008d${h2((P.d_pos + 1) & 255)}${h2((P.d_pos + 1) >> 8)}4c${h2(GO & 255)}${h2(GO >> 8)}`); await C.cmd(`put ${h(P.d_x0 + 1)} ${h2(rnd(256))}`); await C.cmd(`put ${h(P.d_y0 + 1)} ${h2(rnd(2) ? 70 + rnd(130) : rnd(256))}`);
  await C.cmd(`put ${h(P.d_loop)} 4c000a`); await C.cmd("run 5"); let x = -1;   // (the patch goes in at the end of this field's frame)
  await C.cmd(`put ${h(P.d_loop)} ${loop}`); await C.cmd(`bp ${h(P.pf_init)} ${EB}`); let r = await C.cmd("run 30"); const g0 = await C.regs();
  if (mark) { await C.cmd(`bp ${h(P.pj_c3)} ${EB}`); r = await C.cmd("run 60"); x = parseInt((await C.regs()).x, 16); }
  await C.cmd("lockr"); await C.cmd("timing"); await C.cmd(`bp ${h(P.pf_fr_end)} ${EB}`); r = await C.cmd("run 60"); if (!r.startsWith("@hit")) { console.log("lost", k, r); break; }
  { const TT = await C.cmd("timing"); const t = TT.match(/lock (?!-1)[^\]]*/g); const y = t ? t.join('|') : TT; tm[y] = (tm[y] || 0) + 1; } const g1 = await C.regs(); const n = g1.fields - g0.fields; len[n] = (len[n] || 0) + 1; let q = null;
  for (let f = 0; f < F; f++) { const l = (await C.cmd("lockr")).split(" ").map(Number); const key = f ? pos : first; if (!f) { const z = `${l[3]} on, ${l[4]} off`; first[z] = (first[z] || 0) + 1; if (l[3] !== 1) off++;; { const y = `h ${l[1]}-${l[2]}`; first[y] = (first[y] || 0) + 1; } await C.cmd("run 5"); continue; } if (l[3]) { key[l[1]] = (key[l[1]] || 0) + 1; lo = Math.min(lo, l[1]); hi = Math.max(hi, l[2]); } if (l[4]) { off += l[4]; q = l; } await C.cmd("run 5"); }
  const fp = (await C.romm(EB, P.ENG_FPAR, 1))[0]; const ck = `${x}${q ? " BAD" : ""}`; cnt[ck] = (cnt[ck] || 0) + 1;
}
console.log(`jumplock: ${N} jumps: lock h ${lo}-${hi}, fields with the lock off line 0: ${off}; the parity counts:`, JSON.stringify(cnt)); console.log("first field's h:", JSON.stringify(first)); console.log("first timing:", JSON.stringify(tm)); console.log("later:", JSON.stringify(pos)); console.log("fields from pf_init to the first frame's end:", JSON.stringify(len));
C.close(); process.exit(off ? 1 : 0);
