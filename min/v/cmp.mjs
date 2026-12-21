// cmp.mjs [LOOPS]: the genuine standard Model B Exile (disc/Exile.ssd's ExileB, run by the disc's own supervisor
// with "May I use your Sideways Ram?" answered N) against the ground source built SRAM=0 (min/v/build.sh ->
// build/stdb), on the same keys a loop (build/min/loopkeys.bin written into keys_pressed at each process_keys
// entry; both machines' interrupt key scan store, ROR keys_pressed,X, is patched to three NOPs so nothing else
// writes the table).  State compared at every process_keys entry: zero page &00-&DF, &0800-&0B78.
// env: TRACE=loop,n (trace n instructions of both from that loop's process_keys and show the first differing store),
//      TOUR=n (every n loops the player is put, in both, where the recorded enhanced game had him at that loop: build/stdb/route.bin, min/v/route.mjs),
//      POKE=loop,label,hexbyte (a byte written at a label in both at that loop), EXTRA=1 (also the strip cache, the scroll state and the screen),
//      SYNC=1 (copy the genuine state into the port at loop 0), B=dir (the port build, default build/stdb), MAXBAD
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
const ROOT = "/Users/ebenupton/exile"; const BD = process.env.B || `${ROOT}/port/build/stdb`;
const LOOPS = +(process.argv[2] || 1e9); const h = (n) => n.toString(16);
const K = fs.readFileSync(`${ROOT}/port/build/min/loopkeys.bin`); const N = Math.min(LOOPS, K.length / 39);
const rd = (f) => JSON.parse(fs.readFileSync(f, "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const G = rd(`${ROOT}/exile_disassembly/tmp/b.syms`), P = rd(`${BD}/symbols.txt`);
const procs = []; const killAll = () => { for (const p of procs) { try { process.kill(-p, "SIGKILL"); } catch (e) { } } }; process.on("exit", killAll);
for (const sig of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(sig, () => { killAll(); process.exit(1); });
class M {
  constructor(disc, swram, bank, loop, sub) {
    const sw = swram.map((n) => `-swram ${n}`).join(" ");
    const cmd = `${ROOT}/port/beebjit/beebjit -0 ${disc} ${sw} -rom d ${ROOT}/bj/DFS-1.2.rom -headless -fast -accurate -mode inturbo -commands r <&0 2>/dev/null & while :; do sleep 100000; done`;
    const dir = `${ROOT}/port/build/stdb/bjd`; fs.mkdirSync(dir, { recursive: true });
    this.p = spawn("/bin/sh", ["-c", cmd], { cwd: dir, stdio: ["pipe", "pipe", "ignore"], detached: true }); procs.push(this.p.pid);
    this.waiters = []; this.lines = []; this.tr = null;
    readline.createInterface({ input: this.p.stdout }).on("line", (l) => {
      if (this.tr) { const m = /@t (\w+) A=(\w+) X=(\w+) Y=(\w+) S=(\w+) P=\w+ R=(\w+) irq=(\d) I=(\w\w)(\w\w)(\w\w) Z=(\w\w)(\w\w)/.exec(l); if (m) { this.tr.push(m.slice(1).map((v) => parseInt(v, 16))); return; } }
      const mm = /@(m [0-9a-f]*|ok \w+|err \w+)$/.exec(l); if (!mm) return; const w = this.waiters.shift(); if (w) w(mm[0]); else this.lines.push(mm[0]); });
    const boot = fs.readFileSync(`${ROOT}/bj/boot2.txt`, "utf8").trim().split("\n").filter((l) => l !== "xgo 130d").map((l) => l === "xgo 19da" ? `xgo ${h(loop)}` : sub ? sub(l) : l);
    this.send([...(bank !== undefined ? [`xbank ${bank}`] : []), ...boot, "xq 1"]); this.nb = bank !== undefined ? 1 : 0;
  }
  async ready() { for (let i = 0; i < this.nb; i++) await this.reply(); await this.mem(0, 1); }
  send(lines) { this.p.stdin.write(lines.join("\n") + "\n"); }
  reply() { return new Promise((r) => { if (this.lines.length) r(this.lines.shift()); else this.waiters.push(r); }); }
  async mem(addr, len) { this.send([`xm ${h(addr)} ${h(len)}`]); return Buffer.from((await this.reply()).slice(3), "hex"); }
  async w(addr, buf) { this.send([`xw ${h(addr)} ${Buffer.from(buf).toString("hex")}`]); await this.reply(); }
  async trace(n) { this.tr = []; this.send([`xt ${h(n)}`]); await this.mem(0, 1); const t = this.tr; this.tr = null; return t; }
}
const A = new M(`${ROOT}/disc/Exile.ssd`, [], undefined, G.main_loop, (l) => l.replace(/^(key(down|up)) 89$/, "$1 78"));
const B = new M(`${BD}/exile.ssd`, [6, 7], 6, P.main_loop);
await Promise.all([A.ready(), B.ready()]);
// the interrupt's key store: ROR keys_pressed,X -> NOP NOP NOP
async function nopscan(m, S, name) { const pat = Buffer.from([0x7e, S.keys_pressed & 255, S.keys_pressed >> 8]); const hits = [];
  for (const [from, len] of [[0x100, 0x5f00], [0x8000, 0x4000]]) { const c = await m.mem(from, len); for (let at = c.indexOf(pat); at >= 0; at = c.indexOf(pat, at + 1)) hits.push(from + at); }
  const use = hits.filter((x) => x < 0x3000 || x >= 0x8000);   // (the port's loader leaves a dead copy of the bank image in main RAM)
  if (!use.length || (name === "genuine" && hits.length !== 1)) throw new Error(`${name}: ROR keys_pressed,X found at ${hits.map(h)}`); for (const x of use) await m.w(x, [0xea, 0xea, 0xea]); return use.map(h).join(","); }
const na = await nopscan(A, G, "genuine"), nb = await nopscan(B, P, "port");
console.log(`key store(s) NOPped at genuine &${na}, port &${nb}`);
async function tables() {   // the tables &0200-&07EC of both, as they stand at the first main_loop
  const [x, y] = await Promise.all([A.mem(0x200, 0x5ed), B.mem(0x200, 0x5ed)]); const nm = (ad) => { let best = ""; let bv = -1; for (const [k, v] of Object.entries(G)) if (v <= ad && v > bv) { bv = v; best = k; } return `${best}+${h(ad - bv)}`; };
  for (let k = 0; k < x.length; k++) if (x[k] !== y[k] && !(k + 0x200 >= G.object_handler_table && k + 0x200 < G.background_sprite_lookup)) console.log(`&${h(0x200 + k)} ${nm(0x200 + k)}: genuine ${h(x[k])} port ${h(y[k])}`); }
if (process.env.TABLES) { await tables(); killAll(); process.exit(0); }
const IGN = new Set((process.env.IGN || "7d,81,a5,9b,9c,23,26,6a,6b").split(",").map((x) => parseInt(x, 16)));   // loopsoak.mjs's
const TOUR = +(process.env.TOUR || 0); const RT = TOUR ? fs.readFileSync(`${ROOT}/port/build/stdb/route.bin`) : null; const POKE = process.env.POKE ? process.env.POKE.split(",") : null; if (POKE) POKE[0] = +POKE[0];
const BIS = process.env.BIS ? process.env.BIS.split(",") : null;   // BIS=loop,label: from that loop, both run label to label; the first visit at which the state differs
const TR = process.env.TRACE ? process.env.TRACE.split(",").map(Number) : null; const MAXBAD = +(process.env.MAXBAD || 3);
const step = (m, S, kb) => { m.send(["xt 1", `xgo ${h(S.process_keys)}`, `xw ${h(S.keys_pressed)} ${kb.toString("hex")}`]); return m.reply(); };
const SOFT = new Set((process.env.SOFT || "").split(","));   // SOFT=z99,...: a loop whose only differences are these is logged and counted, and the run goes on
const t0 = Date.now(); let bad = 0, loop = 0, soft = 0;
for (; loop < N; loop++) {
  const kb = K.subarray(39 * loop, 39 * loop + 39);
  await Promise.all([step(A, G, kb), step(B, P, kb)]);
  if (loop === 0 && process.env.SYNC) { await B.w(0, await A.mem(0, 0xe0)); await B.w(0x7ed, await A.mem(0x7ed, 0xb79 - 0x7ed)); }
  if (TOUR && loop > 0 && loop % TOUR === 0 && 4 * loop + 4 <= RT.length) {   // TOUR: the player moved (in both) to where the recorded enhanced game had him
    const r = RT.subarray(4 * loop, 4 * loop + 4); for (const m of [A, B]) { await m.w(0x880, [r[0]]); await m.w(0x891, [r[1]]); await m.w(0x8a3, [r[2]]); await m.w(0x8b4, [r[3]]);
      await m.w(0x4f, [r[0]]); await m.w(0x53, [r[1]]); await m.w(0x51, [r[2]]); await m.w(0x55, [r[3]]); } }   // (process_keys runs inside the player's update: this_object_* is the live copy)
  if (POKE && loop === POKE[0]) { for (const [m, S] of [[A, G], [B, P]]) { const [lb, off] = POKE[1].split('+'); await m.w(S[lb] + parseInt(off || '0', 16), [parseInt(POKE[2], 16)]); } }   // POKE=loop,label[+hexoffset],hexbyte (in both)
  if (process.env.TABLESAT && loop === +process.env.TABLESAT) { await tables(); break; }
  if (BIS && loop === +BIS[0]) { await bisect(BIS[1]); break; }
  if (TR && loop === TR[0]) { await traceBoth(TR[1]); break; }
  const [za, zb, ta, tb] = await Promise.all([A.mem(0, 0xe0), B.mem(0, 0xe0), A.mem(0x800, 0x379), B.mem(0x800, 0x379)]);
  ta[0] = ta[1] = ta[2] = tb[0] = tb[1] = tb[2] = 0;
  const d = []; for (let k = 0; k < 0xe0; k++) if (!IGN.has(k) && za[k] !== zb[k]) d.push(`z${h(k)}:${h(za[k])}/${h(zb[k])}`);
  for (let k = 0; k < ta.length; k++) if (ta[k] !== tb[k]) d.push(`${h(0x800 + k)}:${h(ta[k])}/${h(tb[k])}`);
  if (process.env.EXTRA) {   // beyond loopsoak's ranges: &07ED-&07FE (the strip cache), the scroll state by label, and every 25 loops the screen
    const [ea, eb, sa, sb] = await Promise.all([A.mem(0x7ed, 0x12), B.mem(0x7ed, 0x12), A.mem(G.plot_sprite_screen_location_offsets_low, 0x20), B.mem(P.plot_sprite_screen_location_offsets_low, 0x20)]);
    if (!ea.equals(eb)) d.push("stripcache"); for (let k = 0; k < 0x20; k++) if (sa[k] !== sb[k]) d.push(`scr+${h(k)}:${h(sa[k])}/${h(sb[k])}`);
    if (loop % 25 === 0) { const [xa, xb] = await Promise.all([A.mem(0x6000, 0x2000), B.mem(0x6000, 0x2000)]); if (!xa.equals(xb)) { let n = 0, f = -1; for (let k = 0; k < 0x2000; k++) if (xa[k] !== xb[k]) { n++; if (f < 0) f = k; } d.push(`screen(${n} bytes, first &${h(0x6000 + f)})`); } }
  }
  if (d.length) { const sf = d.every((x) => SOFT.has(x.split(":")[0])); console.log(`loop ${loop}: ${d.length} differ${sf ? " (soft)" : ""} (genuine/port): ${d.slice(0, 24).join(" ")}`); if (sf) soft++; else if (++bad >= MAXBAD) break; }
  if (loop % 5000 === 0 || loop === N - 1) console.log(`loop ${loop}: player ${ta[0x91]},${ta[0xb4]} energy ${ta[0x126]} deaths ${ta[3]}  ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
console.log(bad ? `FAIL at loop ${loop}` : `PASS: ${loop} loops identical${soft ? ` but for ${soft} loops' soft differences (${[...SOFT]})` : ""}`, `${((Date.now() - t0) / 1000).toFixed(0)} s`);
killAll(); process.exit(bad ? 1 : 0);
async function traceBoth(n) {
  const WATCH = process.env.WATCH ? new Set(process.env.WATCH.split(",").map((x) => parseInt(x, 16))) : null;   // WATCH=hex,...: only the stores to these
  const TIGN = new Set((process.env.TIGN || "ac").split(",").map((x) => parseInt(x, 16)));   // (key_number: the ground process_keys counts in X)
  const [ta, tb] = await Promise.all([A.trace(n), B.trace(n)]);
  if (process.env.TDUMP) { const [lb, cnt] = process.env.TDUMP.split(","); const pr = (tr, S, nm) => { const ad = S[lb] ?? S[lb + "_C"]; const at = tr.findIndex((e) => e[0] === ad); console.log(`${nm} (${lb} = &${h(ad)}, instruction ${at}):`);
      if (at >= 0) for (let q = at; q < Math.min(tr.length, at + (+cnt || 40)); q++) { const [pc, a, x, y, sp, r, irq, op, o1, o2, z1, z2] = tr[q]; console.log("   ", h(pc).padStart(4), `A=${h(a)} X=${h(x)} Y=${h(y)} S=${h(sp)} op=${h(op)} ${h(o1)} ${h(o2)} Z=${h(z2)}${h(z1).padStart(2, "0")}${irq ? " irq" : ""}`); } };
    pr(ta, G, "genuine"); pr(tb, P, "port"); return; }
  const f3 = (e) => `${e.n}`;
  if (process.env.LBL) {   // the labels both have, in the order each visits them (A X Y at each): the first visit that differs
    const gi = new Map(); for (const [k, v] of Object.entries(G)) if (P[k] !== undefined || P[k + "_C"] !== undefined) gi.set(v, k);
    const ph = new Map(), pc_ = new Map(); for (const [k, v] of Object.entries(P)) { if (k.endsWith("_C")) { if (G[k.slice(0, -2)] !== undefined) pc_.set(v, k.slice(0, -2)); } else if (G[k] !== undefined) ph.set(v, k); }
    const skip = new Set((process.env.LSKIP || "").split(","));
    const seq = (tr, f) => { const o = []; let inirq = 0; for (const e of tr) { if (e[6]) { inirq = 1; continue; } if (inirq) { if (e[7] === 0x40) inirq = 0; continue; } const n = f(e); if (n && !skip.has(n) && !(o.length && o[o.length - 1].n === n && o[o.length - 1].stub)) o.push({ n, a: e[1], x: e[2], y: e[3], stub: 0 }); } return o; };
    const qa = seq(ta, (e) => gi.get(e[0]));
    const qb0 = seq(tb, (e) => (e[0] >= 0x84a3 && e[0] < 0xc000 && (e[5] & 15) === 7) ? pc_.get(e[0]) : ph.get(e[0]));
    const qb = qb0.filter((e, i2) => !(i2 + 1 < qb0.length && qb0[i2 + 1].n === e.n));   // (a stub, then its routine)
    if (!process.env.LALL) { const sa2 = new Set(qa.map((e) => e.n)), sb2 = new Set(qb.map((e) => e.n)); for (const q of [qa, qb]) { const keep = q.filter((e) => sa2.has(e.n) && sb2.has(e.n)); q.length = 0; q.push(...keep); } }   // (labels only one ever visits: inlined or removed)
    if (process.env.LDUMP) { fs.writeFileSync(process.env.LDUMP + ".g", qa.map(f3).join("\n") + "\n"); fs.writeFileSync(process.env.LDUMP + ".p", qb.map(f3).join("\n") + "\n"); }
    const rg = process.env.LBL === "2"; let k2 = 0; while (k2 < qa.length && k2 < qb.length && qa[k2].n === qb[k2].n && (!rg || (qa[k2].a === qb[k2].a && qa[k2].x === qb[k2].x && qa[k2].y === qb[k2].y))) k2++;
    console.log(`label visits agree for ${k2} (${qa.length}/${qb.length})`); const f2 = (e) => e ? `${e.n} A=${h(e.a)} X=${h(e.x)} Y=${h(e.y)}` : "-";
    for (let q = Math.max(0, k2 - (+(process.env.CTX || 12))); q < k2 + 6; q++) console.log(`  ${q}: ${f2(qa[q]).padEnd(60)} | ${f2(qb[q])}`);
    return;
  }
  const ST = { 0x85: ["zp", 1], 0x86: ["zp", 2], 0x84: ["zp", 3], 0x95: ["zpx", 1], 0x94: ["zpx", 3], 0x96: ["zpy", 2], 0x8d: ["abs", 1], 0x8e: ["abs", 2], 0x8c: ["abs", 3], 0x9d: ["absx", 1], 0x99: ["absy", 1], 0x91: ["indy", 1] };
  for (const op of [0xe6, 0xc6, 0x06, 0x46, 0x26, 0x66]) ST[op] = ["zp", 0]; for (const op of [0xf6, 0xd6, 0x16, 0x56, 0x36, 0x76]) ST[op] = ["zpx", 0];
  for (const op of [0xee, 0xce, 0x0e, 0x4e, 0x2e, 0x6e]) ST[op] = ["abs", 0]; for (const op of [0xfe, 0xde, 0x1e, 0x5e, 0x3e, 0x7e]) ST[op] = ["absx", 0];
  const stores = (tr) => { const o = []; let inirq = 0; for (let ti = 0; ti < tr.length; ti++) { const [pc, a, x, y, sp, r, irq, op, o1, o2, z1, z2] = tr[ti];
    if (irq) { inirq = 1; continue; } if (inirq) { if (op === 0x40) inirq = 0; continue; } const st = ST[op]; if (!st) continue;
    let ea = st[0] === "zp" ? o1 : st[0] === "zpx" ? (o1 + x) & 255 : st[0] === "zpy" ? (o1 + y) & 255 : st[0] === "abs" ? o1 | o2 << 8 : st[0] === "absx" ? ((o1 | o2 << 8) + x) & 0xffff : st[0] === "absy" ? ((o1 | o2 << 8) + y) & 0xffff : ((z1 | z2 << 8) + y) & 0xffff;
    if (WATCH ? !WATCH.has(ea) : !((ea < 0xe0 && !IGN.has(ea) && !TIGN.has(ea)) || (ea >= 0x800 && ea < 0xb79))) continue; o.push({ ti, pc, ea, v: [-1, a, x, y][st[1]] }); } return o; };
  const sa = stores(ta), sb = stores(tb); let k = 0; while (k < sa.length && k < sb.length && sa[k].ea === sb[k].ea && sa[k].v === sb[k].v) k++;
  console.log(`stores agree for ${k} (${sa.length}/${sb.length})`);
  const dump = (tr, s) => { if (!s) return; for (let q = Math.max(0, s.ti - (+(process.env.CTX || 40))); q <= s.ti; q++) { const [pc, a, x, y, sp, r, irq, op, o1, o2, z1, z2] = tr[q]; console.log("   ", h(pc).padStart(4), "R" + h(r), `A=${h(a)} X=${h(x)} Y=${h(y)} S=${h(sp)} op=${h(op)} ${h(o1)} ${h(o2)} Z=${h(z2)}${h(z1).padStart(2, "0")}${irq ? " irq" : ""}`); } };
  for (let q = Math.max(0, k - 2); q < k + 3; q++) console.log("  genuine", sa[q] && `${h(sa[q].pc)} ${h(sa[q].ea)}=${h(sa[q].v)}`, "  port", sb[q] && `${h(sb[q].pc)} ${h(sb[q].ea)}=${h(sb[q].v)}`);
  console.log("genuine:"); dump(ta, sa[k]); console.log("port:"); dump(tb, sb[k]);
}

async function bisect(label) {
  const go = async (m, S) => { m.send(["xt 1", `xgo2 ${h(S[label])} ${h(S.process_keys)}`]); return (await m.reply()).slice(3); };
  for (let hit = 0; hit < 100000; hit++) {
    const [ra, rb] = await Promise.all([go(A, G), go(B, P)]);
    const [za, zb, ta, tb] = await Promise.all([A.mem(0, 0xe0), B.mem(0, 0xe0), A.mem(0x800, 0x379), B.mem(0x800, 0x379)]); ta[0] = ta[1] = ta[2] = tb[0] = tb[1] = tb[2] = 0;
    const d = []; for (let k = 0; k < 0xe0; k++) if (!IGN.has(k) && za[k] !== zb[k]) d.push(`z${h(k)}:${h(za[k])}/${h(zb[k])}`);
    for (let k = 0; k < ta.length; k++) if (ta[k] !== tb[k]) d.push(`${h(0x800 + k)}:${h(ta[k])}/${h(tb[k])}`);
    if (process.env.BISV) console.log(`visit ${hit}: ${ra}/${rb} current_object ${h(za[0xaa])}/${h(zb[0xaa])} type ${h(za[0x41])} ${d.length}`);
    if (ra !== rb || d.length) { console.log(`${label} visit ${hit} (genuine ${ra === "01" ? label : "process_keys"}, port ${rb === "01" ? label : "process_keys"}; current_object ${h(za[0xaa])}/${h(zb[0xaa])}, type ${h(za[0x41])}/${h(zb[0x41])}): ${d.slice(0, 40).join(" ")}`); return; }
    if (BIS[2] !== undefined && hit === +BIS[2]) { await traceBoth(+BIS[3] || 20000); return; }
    if (ra === "02") { console.log(`no difference up to the next process_keys (${hit} visits)`); return; }
  }
}
