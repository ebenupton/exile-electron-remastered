// loopsoak.mjs [LOOPS] [--from N]: the timing-independent soak.  The original runs the regression
// stimulus as recorded (keys applied at its key scans); at every entry to process_keys -- once per
// main loop, where the game consumes the keys -- its keys_pressed table is copied into the port at the
// port's process_keys entry, and the game state of the two is compared there: zero page &00-&DF
// (pointer bytes masked) and the tables &0800-&0B78 (game_time masked), and every 25 loops the screen.
// So the port must do exactly what the original does with the same keys, loop for loop, whatever
// the speed difference does to how key scans fall against loops.
import { PBJ, target, keyCode } from "./pbj.mjs"; import fs from "fs"; import crypto from "crypto";
const LOOPS = +(process.argv[2] || 1e9); const TR = process.env.TRACE ? process.env.TRACE.split(",").map(Number) : null; const keys = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/stim.keys.json")).keys;
const P = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/symbols.txt", "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const O = { process_keys: 0x01a8, keys_pressed: 0x1263 }, PK = { process_keys: P.process_keys, keys_pressed: P.keys_pressed };
const to = target("orig"), tp = target("port"); const A = await PBJ.create(to), B = await PBJ.create(tp);
const kl = (k) => `xk ${k.map(keyCode).join(" ")}`.trim(); const h = (n) => n.toString(16);
const IGN = new Set([0x7d, 0x81, 0xa5, 0x9b, 0x9c, 0x23, 0x26, 0x6a, 0x6b]);   // pointers, stack pointer copies, used_in_sound
if (process.env.PROF) { B.send(["xprof"]); await B.reply(); }
let i = 0; A.send([kl(keys[i++] || [])]);      // A stopped at a key scan: those keys are read by it
const t0 = Date.now(); let loop = 0, bad = 0;
for (; loop < LOOPS && i < keys.length; loop++) {
  // the original: on to process_keys, applying the stimulus's keys at each key scan passed
  for (;;) { A.send(["xt 1", `xgo2 ${h(to.scan)} ${h(O.process_keys)}`]); const r = (await A.reply()).slice(3); if (r === "02") break; A.send([kl(keys[i++] || [])]); }
  B.send(["xt 1", `xgo ${h(PK.process_keys)}`]);
  const kp = await A.mem(O.keys_pressed, 39); B.send([`xw ${h(PK.keys_pressed)} ${kp.toString("hex")}`]); await B.reply();
  if (TR && loop === TR[0]) { await traceBoth(TR[1]); break; }
  const za = await A.mem(0, 0xe0), zb = await B.mem(0, 0xe0), ta = await A.mem(0x800, 0x379), tb = await B.mem(0x800, 0x379);
  ta[0] = ta[1] = ta[2] = tb[0] = tb[1] = tb[2] = 0;
  const d = []; for (let k = 0; k < 0xe0; k++) if (!IGN.has(k) && za[k] !== zb[k]) d.push(`z${h(k)}:${h(za[k])}/${h(zb[k])}`);
  for (let k = 0; k < ta.length; k++) if (ta[k] !== tb[k]) d.push(`${h(0x800 + k)}:${h(ta[k])}/${h(tb[k])}`);
  if (loop % 25 === 0) { const sa = await A.mem(0x4000, 0x4000), sb = await B.mem(0x4000, 0x4000); if (!sa.equals(sb)) d.push("screen"); }
  if (d.length) { console.log(`loop ${loop} (sample ${i}): ${d.length} differ: ${d.slice(0, 24).join(" ")}`); if (++bad >= 3) break; }
  if (loop % 2000 === 0) console.log(`loop ${loop}, sample ${i}, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
console.log(bad ? `FAIL at loop ${loop}` : `PASS: ${loop} loops (stimulus samples 0-${i}) identical`, `${((Date.now() - t0) / 1000).toFixed(0)} s`);
if (process.env.PROF) { B.send([`xprof ${process.env.PROF}`]); await B.reply(); }
A.close(); B.close(); process.exit(bad ? 1 : 0);
async function traceBoth(n) {
  const [ta, tb] = await Promise.all([grab(A, n), grab(B, n)]);
  const ST = { 0x85: ["zp", 1], 0x86: ["zp", 2], 0x84: ["zp", 3], 0x95: ["zpx", 1], 0x94: ["zpx", 3], 0x96: ["zpy", 2], 0x8d: ["abs", 1], 0x8e: ["abs", 2], 0x8c: ["abs", 3], 0x9d: ["absx", 1], 0x99: ["absy", 1], 0x91: ["indy", 1] };
  for (const op of [0xe6, 0xc6, 0x06, 0x46, 0x26, 0x66]) ST[op] = ["zp", 0]; for (const op of [0xf6, 0xd6, 0x16, 0x56, 0x36, 0x76]) ST[op] = ["zpx", 0];
  for (const op of [0xee, 0xce, 0x0e, 0x4e, 0x2e, 0x6e]) ST[op] = ["abs", 0]; for (const op of [0xfe, 0xde, 0x1e, 0x5e, 0x3e, 0x7e]) ST[op] = ["absx", 0];
  const stores = (tr) => { const o = []; for (let ti = 0; ti < tr.length; ti++) { const [pc, a, x, y, sp, r, irq, op, o1, o2, z1, z2] = tr[ti]; const st = ST[op]; if (!st || irq) continue;
    let ea = st[0] === "zp" ? o1 : st[0] === "zpx" ? (o1 + x) & 255 : st[0] === "zpy" ? (o1 + y) & 255 : st[0] === "abs" ? o1 | o2 << 8 : st[0] === "absx" ? ((o1 | o2 << 8) + x) & 0xffff : st[0] === "absy" ? ((o1 | o2 << 8) + y) & 0xffff : ((z1 | z2 << 8) + y) & 0xffff;
    if (!((ea < 0xe0 && !IGN.has(ea)) || (ea >= 0x800 && ea < 0xb79))) continue; o.push({ ti, pc, ea, v: [-1, a, x, y][st[1]] }); } return o; };
  const sa = stores(ta), sb = stores(tb); let k = 0; while (k < sa.length && k < sb.length && sa[k].ea === sb[k].ea && sa[k].v === sb[k].v) k++;
  console.log(`stores agree for ${k} (${sa.length}/${sb.length})`);
  const dump = (tr, s) => { if (!s) return; for (let q = Math.max(0, s.ti - 40); q <= s.ti; q++) { const [pc, a, x, y, sp, r, irq, op, o1, o2, z1, z2] = tr[q]; if (!irq) console.log("   ", h(pc).padStart(4), "R" + h(r), `A=${h(a)} X=${h(x)} Y=${h(y)} op=${h(op)} ${h(o1)} ${h(o2)} Z=${h(z2)}${h(z1).padStart(2, "0")}`); } };
  for (let q = Math.max(0, k - 2); q < k + 3; q++) console.log("  orig", sa[q] && `${h(sa[q].pc)} ${h(sa[q].ea)}=${h(sa[q].v)}`, "  port", sb[q] && `${h(sb[q].pc)} ${h(sb[q].ea)}=${h(sb[q].v)}`);
  console.log("orig:"); dump(ta, sa[k]); console.log("port:"); dump(tb, sb[k]);
}

async function grab(e, n) { return new Promise((res) => { const out = []; const rl = e.p.stdout; let part = ""; const f = (buf) => { const ls = (part + buf.toString()).split("\n"); part = ls.pop(); for (const l of ls) { const m = /@t (\w+) A=(\w+) X=(\w+) Y=(\w+) S=(\w+) P=\w+ R=(\w+) irq=(\d) I=(\w\w)(\w\w)(\w\w) Z=(\w\w)(\w\w)/.exec(l); if (m) { out.push(m.slice(1).map((v) => parseInt(v, 16))); if (out.length >= n) { rl.off("data", f); res(out); } } } }; rl.on("data", f); e.send([`xt ${n.toString(16)}`]); }); }
