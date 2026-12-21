// klean_t.mjs: every way through the particles' own slot (kp_lean, src/kq.6502), forced in turn, and its length in cycles
// (elkx's lspan, from elk_slot_a to its RTS): all must be the same.
import { ELK } from "./elk.mjs";
const h = (n) => n.toString(16); const ST = "/Users/ebenupton/exile/port4/build/oracle-state.bin";
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); const P = C.P; await C.cmd("fields 400");
const R = (n) => Math.random() * n | 0; const hx = (a) => Buffer.from(a).toString("hex"); const VW = 7, VH = +(process.env.NVH || 4);
const LS = `${h(P.elk_slot_a)} ${h(P.elk_slot_a + 13)} ${h(P.kp_u1)} ${h(P.kp_u2)} ${h(P.kp_make)} ${h(P.kp_open)} ${h(P.kl_empty)} ${h(P.kl_step)}`;
await C.cmd(`lspan ${LS}`);
const log = async () => { const o = {}; C.send("lspanlog"); for (;;) { const l = await C.reply(); if (l.startsWith("@ok")) break; const m = /path (\w+): (\d+) x(\d+)/.exec(l); if (m) o[`${m[2]} cycles (path ${m[1]})`] = +m[3]; } return o; };
// idx, gone, tick, last particle, particles to make, a request, a view jump, a dying particle
const cases = { "step": [0, 0, 0, 0, 0, 0, 0, 0], "step that begins a pass": [0xff, 0, 1, 0, 0, 0, 0, 0], "step and taking out": [0, 0, 0, 0, 0, 0, 0, 1], "pass begun, step, taking out": [0xff, 0, 1, 0, 0, 0, 0, 1],
  "taking out left over": [0, 1, 0, 0, 0, 0, 0, 0], "a particle made": [0xff, 0, 0, 3, 1, 0, 0, 0], "a particle made, table full": [0xff, 0, 0, 0x1f, 1, 0, 0, 0], "a request opened": [0xff, 0, 0, 0, 0, 1, 0, 0],
  "no particle due": [0xff, 0, 0, 0, 0, 0, 0, 0], "new loop, none": [0xff, 0, 1, 0xff, 0, 0, 0, 0], "view jump": [0, 0, 0, 5, 0, 0, 1, 0] };
const out = {};
for (const [name, [idx, ph, tick, kn, crn, req, kill, dead]] of Object.entries(cases)) for (let t = 0; t < 40; t++) {
  // (elkx applies a put to main RAM at the next breakpoint -- the slot's entry; romput is at once)
  await C.cmd(`put ${h(P.kp_tick)} ${hx([tick])}`);
  await C.cmd(`bp ${h(P.kp_lean)} 5`); let r = await C.cmd("run 3000"); if (!r.startsWith("@hit")) { console.log("no slot"); process.exit(1); }
  const sn = (await C.mem(P.kp_sn, 1))[0], S = await C.mem(P.kp_snap + sn, 9), vx = S[0] | S[1] << 8, vy = S[2] | S[3] << 8;
  const tab = []; for (let k = 0; k < 32; k++) { const x = (vx + R((VW + 2) * 256) - 256) & 0xffff, y = (vy + R((VH + 2) * 256) - 256) & 0xffff; tab.push(R(256), R(256), x & 0xff, y & 0xff, x >> 8, y >> 8, dead ? 1 : 2 + R(250), R(256)); }
  const cache = []; for (let k = 0; k < 32; k++) cache.push(R(256), 0x30 + R(0x50), 0, 0, 0, 0, 0, 0);
  await C.cmd(`romput 5 bf00 ${hx(tab)}`); await C.cmd(`romput 5 ${h(P.kp_cache)} ${hx(cache)}`);
  const x = (vx + R(VW * 256)) & 0xffff, y = (vy + R(VH * 256)) & 0xffff;
  await C.cmd(`romput 5 ${h(P.pq_q)} ${hx([11 * R(11), 1, x & 255, y & 255, x >> 8, y >> 8, R(256), R(256), R(256), R(256), R(256), R(256), R(256), R(64), R(64), 0])}`);
  await C.cmd(`romput 5 ${h(P.cr_n)} ${hx([crn, 11 * R(11), R(256), x & 255, y & 255, x >> 8, y >> 8, R(256), R(256), R(256), R(256)])}`);
  await C.cmd(`romput 5 ${h(P.kp_idx)} ${hx([idx, ph, kn, (kn * 8) & 255])}`); await C.cmd(`romput 5 ${h(P.pq_head)} ${hx([req ? 16 : 0, 0, kill, 0])}`);
  const before = await log(); await C.cmd(`bp ${h(P.elk_slot_a + 13)} 99`); r = await C.cmd("run 3000");
  const after = await log(); for (const k in after) if (after[k] !== (before[k] || 0)) (out[name] ??= {})[k] = ((out[name] ?? {})[k] || 0) + after[k] - (before[k] || 0);
}
const all = new Set(); for (const [n, o] of Object.entries(out)) { console.log(n.padEnd(30), JSON.stringify(o)); for (const k in o) all.add(k.split(" ")[0]); }
console.log(all.size === 1 ? `every way through: ${[...all][0]} cycles` : `NOT the same: ${[...all].join(", ")}`);
C.close(); process.exit(all.size === 1 ? 0 : 1);
