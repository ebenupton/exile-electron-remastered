// elkloop.mjs [LOOPS]: the Electron build (elkx) against its oracle, the BBC Micro build with the
// same view and no sound (DEFERRED=0 NARROW=1 NOSOUND=1 ./build.sh: build/exile-port.ssd), loop by
// loop.  The original runs the regression stimulus as recorded; at every entry to process_keys its
// keys_pressed is given to both ports at theirs (as loopsoak.mjs does), and the two ports' game
// state is compared there: zero page &00-&DF (pointers and the screen geometry's bytes masked) and
// &0800-&0B78 (game_time masked); every SCR loops (default 25) the view's pixels, each port's in
// its own screen layout (the BBC Micro's 512-byte rows in 16K at &4000, elkgame's 576-byte rows in
// 20K at &3000).  TIMING=1: the Electron's raster positions at the end.
process.env.SYNCSCAN = "1";
import { PBJ, target, keyCode } from "./pbj.mjs"; import { ELK, HBANK } from "./elk.mjs"; import fs from "fs"; import { spawn, execSync } from "child_process";
const LOOPS = +(process.argv[2] || 1e9), SCR = +(process.env.SCR || 25);
const keys = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/stim.keys.json")).keys;
const PB = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/symbols.txt", "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const VW = 7, VH = +(process.env.NVH || 4);
const to = target("orig"), tp = target("port");
// the supervisor's state, as the oracle's boot leaves it (it depends on the disc's timing)
const ST = "/Users/ebenupton/exile/port4/build/oracle-state.bin";
await new Promise((res, rej) => { const q = spawn("node", ["/Users/ebenupton/exile/port4/harness/getstate.mjs", ST, ST + ".dec"], { stdio: "inherit" }); q.on("exit", (c) => c ? rej(new Error("getstate")) : res()); });
const [A, B, C] = await Promise.all([PBJ.create(to), PBJ.create(tp), ELK.create({ state: ST, decrypted: ST + ".dec" })]); const PC = C.P;
// the Electron's game state at &0800-&0B78: the object stack may live in the hot bank (the elkhot area: src/exile.6502)
const etab = async () => { const t = await C.snap(0x800, 0x379); if (PC.object_stack_type >= 0x8000) { const o = Buffer.from((await C.cmd(`romm 4 ${(PC.object_stack_type & 0x3fff).toString(16)} 126`)).slice(3).trim(), "hex"); o.copy(t, 0x60); } return t; };
const kl = (k) => `xk ${k.map(keyCode).join(" ")}`.trim(); const h = (n) => n.toString(16);
const IGN = new Set([0x7d, 0x81, 0xa5, 0x9b, 0x9c, 0x23, 0x26, 0x6a, 0x6b, 0x8f, 0x90, 0x93, 0x94, 0xb0, 0xb1, 0xb3, 0x67, 0x68,
  // the plotter's own variables (clipped sizes, screen positions, sheet offsets, flips, the pass flags): written before they are
  // read in every plot; the Electron's plot_object skips the plots that would draw nothing (it keeps &4B, which the game reads)
  0x4c, 0x4d, 0x4e, 0x57, 0x58, 0x59, 0x5a, 0x5b, 0x5c, 0x5d, 0x5e, 0x5f, 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x66, 0x6e]);   // (&67, &68: the plotter's &8000 straddle, by address)
await C.cmd(`bp ${h(PC.process_keys)} ${HBANK}`);
if (process.env.IRQLATE) await C.cmd(`irqpos ${process.env.IRQLATE}`);
if (process.env.LSPAN) await C.cmd(`lspan ${h(PC.elk_slot_a)} ${h(PC.elk_slot_a + 13)} ${h(PC.kp_u1)} ${h(PC.kp_u2)} ${h(PC.kp_make)} ${h(PC.kp_open)} ${h(PC.kl_empty)} ${h(PC.kl_step)}`);   // LSPAN=1: the particles' own slot, by the way through it
if (process.env.SPAN) await C.cmd(`span ${h(PC.kq_top)} ${h(PC.kp_exit)} 7 ${h(PC.kq_c)} ${h(PC.kq_tag)}`); if (process.env.SPAN) await C.cmd(`span2 ${h(PC.kp_ploop)} 5 ${h(PC.kp_c)} ${h(PC.kp_tag)}`);   // SPAN=1: the kernel queue's units, declared against measured
if (process.env.SPANX) { const [t0, x0, sl, d0, g0] = process.env.SPANX.split(':'); const a = (n) => h(PC[n] ?? parseInt(n, 16)); await C.cmd(`span ${a(t0)} ${a(x0)} ${sl} ${a(d0)} ${a(g0)}`); await C.cmd(`span2 1 ${sl} ${a(d0)} ${a(g0)}`); }   // SPANX=top:exit:slot:d:t (labels): the span probe on any routine
if (process.env.WW) await C.cmd(`ww ${process.env.WW} ${process.env.WWPC || "0 ffff"} 0`);
if (process.env.PLOG) { const R = [["kq_base", 0, 2], ["kq_src", 0, 2], ["kq_step", 0, 2], ["kq_lines", 0, 1], ["kq_d", 0, 1], ["kq1_go", 0, 3], ["kq1_k", 1, 1], ["kq1_m", 1, 1], ["kq2_go", 0, 3], ["kq2_k", 1, 1], ["kq2_m", 1, 1], ["kql_k", 1, 1], ["kql_y0", 1, 1], ["kql_m", 1, 1], ["kql_go", 1, 2], ["kqa_m1", 1, 1], ["kqa_m2", 1, 1], ["kqa_step", 0, 1], ["kqo_st1", 0, 1], ["kqo_st2", 0, 1], ["kq_ncols", 0, 1], ["kq_tag", 1, 2], ["kq_cbl", 0, 4], ["kq_cbh", 0, 4]];
  await C.cmd(`plog ${process.env.PLOG} 7 ${h(PC.kq_rowpatch)} ${R.map(([n, o, l]) => `${h((PC[n] + o) & 0x3fff)}:${l}`).join(",")}`); }   // (each sprite header's patched operands, keyed by the sprite: harness/hdrcmp.py)
if (process.env.PROF) {   // where the Electron's time goes: buckets by the innermost marked routine
  const ENG = Object.fromEntries(fs.readFileSync("/Users/ebenupton/exile/port4/build/engine.6502", "utf8").split("\n").map((l) => /^(\w+) = &(\w+)/.exec(l)).filter(Boolean).map((m) => [m[1], parseInt(m[2], 16)]));
  const marks = [["irq", 0xdae7, 99], ["engine", ENG.ENG_FRAME, 6], ["redraw", PC.redraw_screen, 4], ["determine", PC.determine_background, 4],
    ["clear", PC.elk_clear_column_C ?? PC.elk_clear_column_K, PC.elk_clear_column_C ? 5 : 7], ["clear", PC.elk_clear_rows_C ?? PC.elk_clear_rows_K, PC.elk_clear_rows_C ? 5 : 7], ["strip", PC.plot_background_strip_from_cache, 4], ["particles", PC.particle_evolution, 4], ["sprite", PC.plot_sprite, 4]];
  marks.push(["scroll", PC.scroll_screen, 4]); if (PC.particles_add_C) marks.push(["padd", PC.particles_add_C, 5]); if (PC.pc_add_C) marks.push(["padd", PC.pc_add_C, 5]);
  for (const [n, a, sl] of marks) if (a !== undefined) await C.cmd(`pmark ${n} ${h(a)} ${sl}`);   // (a routine no longer in the build: no mark)
  // the same on the BBC Micro: the original (its own addresses) and the oracle
  const O = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/exile_disassembly/tmp/mc.syms", "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
  for (const [E, S] of [[A, O], [B, PB]]) {
    const m = [["irq", S.irq_routine], ["redraw", S.redraw_screen], ["determine", S.determine_background], ["strip", S.plot_background_strip_from_cache],
      ["particles", S.particle_evolution], ["sprite", S.plot_sprite], ["scroll", S.scroll_screen]];
    for (const [n, a] of m) { E.send([`xpm ${n} ${h(a)} 99`]); await E.reply(); }
  }
}
const decodeP = (r) => Buffer.from(r.slice(3), "hex").toString().trim().split(" ");   // log the interrupted PCs of late display end interrupts
// the oracle starts at a key scan inside its first loop, after its first process_keys: the Electron
// runs to the same place (SKIP: the process_keys calls to pass first)
// (the loop counter, zero page &06, says how many: the Electron's is 1 at its first process_keys)
let aligned = false;
// a watchdog: if nothing moves for two minutes, say what was awaited and stop
let stage = "start", last = Date.now(), lastLoop = -1;
setInterval(() => { if (loop !== lastLoop) { lastLoop = loop; last = Date.now(); } else if (Date.now() - last > +(process.env.STALL || 120) * 1000) { console.log(`STALLED at loop ${loop} (sample ${i}), waiting on: ${stage}`); console.log("original's last lines:", A.raw); console.log("oracle's last lines:", B.raw, "queued replies", B.lines.length, "waiters", B.waiters.length, "original: queued", A.lines.length, "waiters", A.waiters.length);
  for (const [n, E] of [["original", A], ["oracle", B]]) { try { const kids = execSync(`pgrep -P ${E.p.pid}`).toString().trim().split("\n"); for (const k of kids) { const cmd = execSync(`ps -o command= -p ${k}`).toString(); if (!cmd.includes("beebjit")) continue; console.log(n, "pid", k, "writable", E.p.stdin.writable, "buffered", E.p.stdin.writableLength); console.log(execSync(`sample ${k} 1 2>/dev/null | grep -A14 "Call graph" | head -18`).toString()); } } catch (e) { console.log(n, "sample failed", String(e).slice(0, 100)); } }
  last = Infinity; if (process.env.PCPROF) { C.cmd(`pcprof ${process.env.PCPROF}`).then(() => { console.log(`pcprof written at loop ${loop}`); process.exit(3); }); setTimeout(() => process.exit(3), 60000); return; }
  process.exit(3); } }, 5000);
let i = 0; A.send([kl(keys[i++] || [])]); const t0 = Date.now(); var loop = 0; let bad = 0, fields = 0;
const view = (scr, base, ring, stride, so) => { const v = Buffer.alloc(VH * 4 * VW * 8 * 8); let o = 0;
  for (let r = 0; r < VH * 4; r++) for (let c = 0; c < VW * 8; c++) for (let l = 0; l < 8; l++) v[o++] = scr[(so + r * stride + c * 8 + l) % ring]; return v; };
for (; loop < LOOPS && i < keys.length; loop++) {
  stage = "the original (xgo2)";
  for (;;) { A.send(["xt 1", `xgo2 ${h(to.scan)} ${h(0x01a8)}`]); const r = (await A.reply()).slice(3); if (r === "02") break; A.send([kl(keys[i++] || [])]); }
  stage = "the original's keys";
  const DBG = process.env.DBGFROM && loop >= +process.env.DBGFROM ? (m) => console.log(`  [${loop}] ${m}`) : () => {};
  DBG("original at process_keys");
  const kp = await A.mem(0x1263, 39);
  if (!aligned && process.env.PROF) { /* start profiling once aligned (below) */ }
  if (!aligned) { B.send(["xt 1", `xgo ${h(PB.process_keys)}`]); let z6 = (await B.mem(6, 1))[0]; const z0 = z6; while (z6 < 40) { B.send(["xt 1", `xgo ${h(PB.process_keys)}`]); z6 = (await B.mem(6, 1))[0]; } for (let k = 1; k < z6; k++) await C.cmd("run 3000"); aligned = true; console.log(`aligned: the oracle first stops at loop ${z0}; the stimulus starts at loop ${z6}`);   // (a fixed start: the first stop moves with the oracle's build) if (process.env.PCPROF) await C.cmd("pcprof 1");
if (process.env.PROF) { if (process.env.PCPROF) await C.cmd("pcprof 1"); await C.cmd("prof 1"); for (const E of [A, B]) { E.send(["xpp 1"]); await E.reply(); } } B.send([`xw ${h(PB.keys_pressed)} ${kp.toString("hex")}`]); }
  else {
    if (process.env.CAPT && (globalThis.CAPTSET ??= new Set(fs.readFileSync(process.env.CAPT.split(':')[1], 'utf8').trim().split(/\s+/).map(Number))).has(loop)) {   // CAPT=file:a:b: each strip square's zero page at plot_background_square, and the screen bytes the strip changed
      B.send(["xt 1", `xgo ${h(PB.plot_background_strip_from_cache)}`]); const s0 = await B.mem(0x4000, 0x4000); const z0 = await B.mem(0, 0xe0);
      const sq = []; let s1; B.send(["xbank"]); await B.reply();
      for (;;) { B.send(["xt 1", `xgo2 ${h(PB.plot_background_square_C)} ${h(PB.scroll_screen)}`]); const rr = (await B.reply()).slice(3).trim();
        if (rr === "02") { s1 = await B.mem(0x4000, 0x4000); break; }
        sq.push((await B.mem(0, 0xe0)).toString("hex"));
        if (!globalThis.bankDumped) { globalThis.bankDumped = 1; const parts = []; for (let q2 = 0; q2 < 0xc000; q2 += 0x1000) parts.push(await B.mem(q2, 0x1000)); fs.writeFileSync(process.env.CAPT.split(':')[0] + '.mem', Buffer.concat(parts)); }
        if (sq.length > 40) { console.log('capt: runaway'); break; } }
      B.send([`xbank ${tp.bank}`]); await B.reply();
      const ch = []; for (let k = 0; k < 0x4000; k++) if (s0[k] !== s1[k]) ch.push([0x4000 + k, s0[k], s1[k]]);
      fs.appendFileSync(process.env.CAPT.split(':')[0], JSON.stringify({ loop, z0: z0.toString("hex"), sq, ch }) + "\n");
    }
    if (process.env.STRIPDIFF && loop >= +process.env.STRIPDIFF.split(':')[0] && loop < +process.env.STRIPDIFF.split(':')[1]) {   // STRIPDIFF=a:b: the oracle's screen bytes the strip changes, by view column
      B.send(["xt 1", `xgo ${h(PB[process.env.STRIPA || 'plot_background_strip_from_cache'])}`]); const s0 = await B.mem(0x4000, 0x4000); const z0 = await B.mem(0, 0xe0);
      B.send(["xt 1", `xgo ${h(PB[process.env.STRIPB || 'scroll_screen'])}`]); const s1 = await B.mem(0x4000, 0x4000);
      const so = z0[0xb0] | z0[0xb1] << 8; const cols = new Map(), rows = new Map(); let n = 0, nz = 0;
      for (let k = 0; k < 0x4000; k++) if (s0[k] !== s1[k]) { n++; if (s0[k]) nz++; const off = ((k + 0x4000 - (so & 0x3fff)) & 0x3fff); const row = off >> 9, col = (off & 511) >> 3; const key = `${col}`; cols.set(key, (cols.get(key) || 0) + 1); rows.set(row, (rows.get(row) || 0) + 1); }
      if (n) console.log(`strip ${loop}: rows ${[...rows.entries()].sort((x, y) => x[0] - y[0]).map(([c, m]) => c + ':' + m).join(' ')} | ${n} bytes changed (${nz} were non-zero) so=${so.toString(16)} cols ${[...cols.entries()].sort((x, y) => x[0] - y[0]).map(([c, m]) => c + ':' + m).join(' ')}`);
    }
    B.send(["xt 1", `xgo ${h(PB.process_keys)}`, `xw ${h(PB.keys_pressed)} ${kp.toString("hex")}`]);
  }
  stage = "the Electron (run to process_keys)";
  await C.cmd(`put ${h(PC.keys_pressed)} ${kp.toString("hex")}`); const r = await C.cmd("run 3000");
  stage = "the oracle (xgo process_keys)";
  DBG("electron " + r);
  if (!r.startsWith("@hit")) { console.log(`loop ${loop}: the Electron did not reach process_keys (${r})`); bad++; break; }
  fields += +r.slice(5); await B.reply(); DBG("oracle at process_keys");
  stage = "memory reads";
  stage = "oracle zp"; const zb = await B.mem(0, 0xe0); stage = "oracle tables"; const tb = await B.mem(0x800, 0x379);
  stage = "electron zp"; const zc = await C.snap(0, 0xe0); stage = "electron tables"; const tc = await etab(); stage = "compare";
  tb[0] = tb[1] = tb[2] = tc[0] = tc[1] = tc[2] = 0;
  const d = []; for (let k = 0; k < 0xe0; k++) if (!IGN.has(k) && zb[k] !== zc[k]) d.push(`z${h(k)}:${h(zb[k])}/${h(zc[k])}`);
  for (let k = 0; k < tb.length; k++) if (tb[k] !== tc[k]) d.push(`${h(0x800 + k)}:${h(tb[k])}/${h(tc[k])}`);
  if ((SCR < 1e6 && loop % SCR === 0) || d.length) {
    stage = "the oracle's screen"; const sb = await B.mem(0x4000, 0x4000);
    stage = "the Electron's screen"; const sc = await C.snap(0x3000, 0x5000); stage = "after the screens";
    const vb = view(sb, 0x4000, 0x4000, 512, zb[0xb0] | zb[0xb1] << 8), vc = view(sc, 0x3000, 0x5000, 576, zc[0xb0] | zc[0xb1] << 8);
    if (!vb.equals(vc) && process.env.VDUMP) { for (let r = 10; r < VH * 4; r++) { let l = `   row ${r}: `; for (let c = 0; c < 4; c++) l += vb.subarray((r * VW * 8 + c) * 8, (r * VW * 8 + c) * 8 + 8).toString("hex") + "/" + vc.subarray((r * VW * 8 + c) * 8, (r * VW * 8 + c) * 8 + 8).toString("hex") + " "; console.log(l); } console.log(`   offsets: oracle ${(zb[0xb0] | zb[0xb1] << 8).toString(16)} Electron ${(zc[0xb0] | zc[0xb1] << 8).toString(16)}; zp 4c-5f ${zc.subarray(0x4b, 0x60).toString("hex")}`); }
    if (!vb.equals(vc)) { let n = 0, f = -1; for (let k = 0; k < vb.length; k++) if (vb[k] !== vc[k]) { n++; if (f < 0) f = k; } d.push(`view (${n} bytes; first row ${Math.floor(f / (VW * 64))} column ${Math.floor((f % (VW * 64)) / 8)}; oracle ${vb.subarray(f, f + 8).toString("hex")} Electron ${vc.subarray(f, f + 8).toString("hex")} at &${(0x3000 + ((zc[0xb0] | zc[0xb1] << 8) + Math.floor(f / (VW * 64)) * 576 + (f % (VW * 64))) % 0x5000).toString(16)})`); }
  }
  if (process.env.PIXQ) {   // PIXQ=1: the view's pixels on the loops the window has caught up (elk_ox, elk_oy 0, no scroll job, no new view pending): counted, the first few shown
    const [ox, oy] = await C.snap(PC.elk_ox, 2); const nw = (await C.snap(PC.elk_new, 1))[0]; const st = Buffer.from((await C.cmd(`romm 6 ${h(PC.ej_state & 0x3fff)} 1`)).slice(3).trim(), "hex")[0];
    globalThis.PQ ??= { n: 0, bad: 0, shown: 0 };
    if (ox === 0 && oy === 0 && st === 0 && nw === 0) { PQ.n++;
      const sb = await B.mem(0x4000, 0x4000), sc = await C.snap(0x3000, 0x5000);
      const vb = view(sb, 0x4000, 0x4000, 512, zb[0xb0] | zb[0xb1] << 8), vc = view(sc, 0x3000, 0x5000, 576, zc[0xb0] | zc[0xb1] << 8);
      if (!vb.equals(vc)) { PQ.bad++; if (PQ.shown++ < +(process.env.PIXQ_SHOW || 5)) { let n = 0, f = -1; const cols = new Set(); for (let k = 0; k < vb.length; k++) if (vb[k] !== vc[k]) { n++; if (f < 0) f = k; cols.add(Math.floor((k % (VW * 64)) / 8)); }
        console.log(`pixq loop ${loop}: ${n} bytes differ; first row ${Math.floor(f / (VW * 64))} column ${Math.floor((f % (VW * 64)) / 8)}; columns ${[...cols].sort((x, y) => x - y).join(",")}; oracle ${vb.subarray(f, f + 8).toString("hex")} Electron ${vc.subarray(f, f + 8).toString("hex")}`); } } }
  }
  if (process.env.LOOPDIFF && loop >= +process.env.LOOPDIFF.split(':')[0] && loop < +process.env.LOOPDIFF.split(':')[1]) {   // LOOPDIFF=a:b: the oracle's screen bytes each loop changes, by view row
    const sb = await B.mem(0x4000, 0x4000); const so = zb[0xb0] | zb[0xb1] << 8;
    if (globalThis.prevScr) { const rows = new Map(); let n = 0; for (let k = 0; k < 0x4000; k++) if (sb[k] !== globalThis.prevScr[k]) { n++; const off = ((k + 0x4000 - (so & 0x3fff)) & 0x3fff); const row = off >> 9; rows.set(row, (rows.get(row) || 0) + 1); }
      console.log(`loopdiff ${loop}: so=${so.toString(16)} ${n} bytes; rows ${[...rows.entries()].sort((x, y) => x[0] - y[0]).map(([c, m]) => c + ':' + m).join(' ')}`); }
    globalThis.prevScr = sb;
  }
  if (process.env.OXLOG) { const [ox, oy] = await C.snap(PC.elk_ox, 2); fs.appendFileSync(process.env.OXLOG, `${loop} ${fields} ${(ox << 24) >> 24} ${(oy << 24) >> 24}\n`); }   // OXLOG=file: the window's lag (elk_ox, elk_oy) each loop
  if (process.env.EZLOG) fs.appendFileSync(process.env.EZLOG, `${loop} ${zc.toString('hex')}\n`);   // EZLOG=file: the Electron's zero page each loop
  if (process.env.ZLOG) fs.appendFileSync(process.env.ZLOG, `${loop} ${fields} ${[0xb0,0xb1,0xc7,0xc8,0xc9,0xca,0xd1].map(k => zb[k]).join(' ')}\n`);   // ZLOG=file: per loop, the fields so far and the scroll's zero page
  if (d.length) { console.log(`loop ${loop} (sample ${i}): ${d.length} differ: ${d.slice(0, 24).join(" ")}`); if (++bad >= 3) break; }
  if (process.env.FINE && loop === +process.env.FINE) {   // step both by object dispatches, comparing
    await C.cmd(`bp ${h(PC.dispatch_cold)} 99`);
    for (let q = 0; q < 400; q++) {
      B.send(["xt 1", `xgo ${h(PB.dispatch_cold)}`]); const rr = await C.cmd("run 100"); if (!rr.startsWith("@hit")) { console.log("fine: no dispatch", rr); break; }
      const [zb2, zc2, tb2, tc2] = await Promise.all([B.mem(0, 0xe0), C.snap(0, 0xe0), B.mem(0x800, 0x379), etab()]);
      tb2[0] = tb2[1] = tb2[2] = tc2[0] = tc2[1] = tc2[2] = 0;
      const d2 = []; for (let k = 0; k < 0xe0; k++) if (!IGN.has(k) && zb2[k] !== zc2[k]) d2.push(`z${h(k)}:${h(zb2[k])}/${h(zc2[k])}`);
      for (let k = 0; k < tb2.length; k++) if (tb2[k] !== tc2[k]) d2.push(`${h(0x800 + k)}:${h(tb2[k])}/${h(tc2[k])}`);
      if (d2.length) { console.log(`fine: dispatch ${q} after loop ${loop}: ${d2.join(" ")}  (type ${h(zb2[0x40] ?? 0)})`); break; }
    }
    break;
  }
  if (loop % 1000 === 0) console.log(`loop ${loop}, sample ${i}, Electron fields ${fields} (${(fields / Math.max(1, loop)).toFixed(1)} a loop), ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
if (process.env.PIXQ) console.log(`pixq: ${globalThis.PQ?.n ?? 0} caught-up loops, ${globalThis.PQ?.bad ?? 0} with the view's pixels differing`);
{ const cr = (await import("crypto")).createHash("md5"); cr.update(await B.mem(0, 0xe0)); cr.update(await B.mem(0x800, 0x379)); console.log(`oracle state at the end: ${cr.digest("hex")}`); }   // (to tell whether a change moved the game itself)
if (process.env.LSPAN) { C.send("lspanlog"); for (;;) { const l = await C.reply(); console.log(l); if (l.startsWith("@ok")) break; } }
if (process.env.KPSTAT) { const r = Buffer.from((await C.cmd(`romm 5 ${h(PC.kp_st)} 7`)).slice(3).trim(), "hex"); const L = r[0] | r[1] << 8, late = r[2] | r[3] << 8, sum = r[4] | r[5] << 8 | r[6] << 16; console.log(`particles: ${L} loops, ${late} with the last pass not begun (${(100 * late / Math.max(1, L)).toFixed(1)}%), ${(sum / Math.max(1, L)).toFixed(2)} alive a loop`); }   // (a KPSTAT=1 build)
if (process.env.SHOT) { await C.cmd("fields 3"); await C.cmd(`screen ${process.env.SHOT}`); }   // SHOT=file.ppm: the Electron's picture at the end
console.log(bad ? `FAIL at loop ${loop}` : `PASS: ${loop} loops (stimulus samples 0-${i}) identical`, `Electron: ${fields} fields, ${(fields / Math.max(1, loop)).toFixed(1)} a loop; ${((Date.now() - t0) / 1000).toFixed(0)} s`);
if (process.env.PLOG) await C.cmd("plogend");
if (process.env.WW) { C.send("wwlog"); for (;;) { const l = await C.reply(); console.log(l); if (l.startsWith("@ok")) break; } }   // WW="lo hi": the last 64 stores into [lo, hi) (hex)
if (process.env.SPAN) { C.send("spanlog"); for (;;) { const l = await C.reply(); console.log(l); if (l.startsWith("@ok")) break; } console.log("kq_stat", (await C.cmd(`romm 7 ${h(PC.kq_stat)} c`))); }
if (process.env.KPDBG) console.log("kp: n", await C.cmd(`romm 5 ${h(PC.number_of_particles_C)} 2`), "idx/busy", await C.cmd(`romm 5 ${h(PC.kp_idx)} 2`), "sn/tick", (await C.mem(PC.kp_sn, 1)).toString("hex"), (await C.mem(PC.kp_tick, 1)).toString("hex"), "snap", (await C.mem(PC.kp_snap, 32)).toString("hex"));
if (process.env.KDBG) console.log("keys", (await C.mem(PC.keys_pressed, 39)).toString("hex"), "kbuf", (await C.mem(PC.elk_kbuf, 14)).toString("hex"), "oracle keys", (await B.mem(PB.keys_pressed, 39)).toString("hex"));
if (process.env.SPANX) { C.send("spanlog"); for (;;) { const l = await C.reply(); console.log(l); if (l.startsWith("@ok")) break; } }
if (process.env.MEMD) for (const q of process.env.MEMD.split(",")) { const [nm, ln] = q.split(":"); console.log("mem", nm, (await C.snap(PC[nm] ?? parseInt(nm, 16), +ln)).toString("hex")); }   // (main RAM at the end: label:len)
if (process.env.ROMM) for (const q of process.env.ROMM.split(",")) { const [sl, nm, ln] = q.split(":"); console.log("romm", nm, await C.cmd(`romm ${sl} ${h((PC[nm] ?? parseInt(nm, 16)) & 0x3fff)} ${ln}`)); }   // (sideways RAM at the end: slot:label:len)
if (process.env.DLOG && PC.elk_dlog) console.log("dlog", (await C.mem(PC.elk_dlog, 12)).toString("hex"));
if (process.env.TIMING) console.log(await C.cmd("timing"));
if (process.env.IRQLATE) console.log(await C.cmd("irqpos 0"));
if (process.env.PCPROF) await C.cmd(`pcprof ${process.env.PCPROF}`);   // per (slot, PC): time and executions (needs PROF)
if (process.env.PROF) {
  console.log("Electron:", await C.cmd("prof 0"), `(cycles/entries, over ${fields} fields)`);
  for (const [n, E] of [["original", A], ["oracle", B]]) { E.send(["xpp 0"]); console.log(`${n}:`, decodeP(await E.reply()).join(" ")); }
}
A.close(); B.close(); C.close(); process.exit(bad ? 1 : 0);
