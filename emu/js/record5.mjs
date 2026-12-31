// record5.mjs KEYS OUT [N] [--from L]: replay a key log (39 bytes a loop) from boot (emu.mjs: the game's build on elkx) and
// write OUT: ten bytes a loop: the fields the loop took, the matrix reads made in it (lw_kbd's entries), a hash of the
// core state (4 bytes) and of the whole state (4 bytes), all taken at the loop's end (the next process_keys).
//   core:  the sixteen object slots (every object_stack_* array of the state block from object_stack_type to object_stack_extra's
//          end: the man is one of them), player_object_number, weapon_energy and weapon_energy_h (the jetpack's fuel is
//          weapon 0), pockets_used and the pockets, keys_collected (&14 bytes), zero page &DD (held)
//   whole: the state block (&379 bytes from game_time + 1) and zero page &00-&DF
// Prints the totals and sha1 of OUT. The record of a run and of its playback must be byte-identical (docs/playback-plan.md).
import { Game, P } from "./emu.mjs"; import fs from "fs"; import crypto from "crypto";
const a = process.argv.slice(2); const fi = a.indexOf("--quiet"); if (fi >= 0) a.splice(fi, 1);
const K = fs.readFileSync(a[0]); const N = Math.min(a[2] ? +a[2] : 1e9, Math.floor(K.length / 39));
const h = (n) => n.toString(16); const BASE = P.game_time + 1, BLEN = 0x379;
export async function recordLoops(g, K, N, onLoop = null) {
  await g.cmd(`cnt ${h(P.lw_kbd)} ${h(P.o_y30)}`); const out = Buffer.alloc(10 * N); let reads = 0, aged = 0, fields = 0;
  const sub = (b, sym, len) => b.subarray(sym - BASE, sym - BASE + len);
  for (let i = 0; i < N; i++) {
    const s = await g.stepRec(K.subarray(39 * i, 39 * i + 39));
    const c = (await g.cmd("cntget")).split(" ").slice(1).map(Number); const b = await g.hex(`snapr ${h(BASE)} ${h(BLEN)}`), zp = await g.hex("snap 0 e0"), pl = await g.hex(`snapr ${h(P.player_object_number)} 1`);
    const core = crypto.createHash("sha1"); core.update(sub(b, P.object_stack_type, P.object_stack_extra + 16 - P.object_stack_type)); core.update(pl); core.update(sub(b, P.weapon_energy, 12)); core.update(sub(b, P.pockets_used, 6)); core.update(sub(b, P.keys_collected, 0x14)); core.update(zp.subarray(0xdd, 0xde));
    const whole = crypto.createHash("sha1"); whole.update(b); whole.update(zp);
    out[10 * i] = Math.min(255, s.fields); out[10 * i + 1] = c[0]; core.digest().copy(out, 10 * i + 2, 0, 4); whole.digest().copy(out, 10 * i + 6, 0, 4);
    reads += c[0]; aged += c[1]; fields += s.fields; if (c[0] > 1) throw new Error(`loop ${i}: ${c[0]} matrix reads in one loop`);
    if (onLoop) await onLoop(i, s, c);
  }
  return { out, reads, aged, fields };
}
if (import.meta.url === `file://${process.argv[1]}`) {
  const g = await Game.create(); const t0 = Date.now(); const r = await recordLoops(g, K, N); fs.writeFileSync(a[1], r.out);
  console.log(`${N} loops, ${r.fields} fields, ${r.reads} matrix reads, ${r.aged} loops with no read (o_y30); ${a[1]} sha1 ${crypto.createHash("sha1").update(r.out).digest("hex")}; ${((Date.now() - t0) / 1000).toFixed(0)} s; end ${g.s.px},${g.s.py} e${g.s.energy}`);
  g.kill(); process.exit(0);
}
