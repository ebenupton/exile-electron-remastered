// elkrun.mjs [LOOPS]: the minimal port's Electron build (min/build.sh: build/min/e) on the emulated Electron
// (build/min/elkx: min/h/mkelkx.sh) against the oracle's trace (build/min/otrace.bin: min/h/oracle.mjs).
// The three banks, low and cold are loaded, zero page is given its first state and the game entered, as the
// disc's loader does.  At every entry to process_keys the loop's keys (build/min/loopkeys.bin) are written to
// keys_pressed, and zero page &00-&DF and the state block (the oracle's &0800-&0B78, here in the bank from
// game_time + 1) are compared with the trace.  Every PIC loops (default 50; 0: never), at the top of the next main
// loop, the picture: the screen ring's
// window cells, with the particles' pixels taken off (the sprite bank's own record of what it has drawn: kp_c) and
// each image the game has drawn taken off (exclusive-or, where the byte's top bit is clear), against the map; and, when three fields have passed since the picture was complete, the displayed picture
// against the ring.
// The particles' service is counted (elkx hits: how often each kind of unit ran, the game's requests and loops).
//   env: STORM (n requests a loop made by the harness: the particles under load), LSPAN (elkx lspan's arguments: slot lengths),
//        PIC, MAXBAD (differing loops shown before stopping: 3), FROM (first loop compared), PCPROF (file: elkx's
//        per-address profile of the run), SHOWZ (list the ignored bytes that differed), TRACEOUT (file: this run's
//        own trace, in the oracle's format), ELKX, BUILD
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
const ROOT = "/Users/ebenupton/exile/port4", R = `${ROOT}/build/min`, B = process.env.BUILD || `${R}/e`;
const LOOPS = +(process.argv[2] || 1e9), PIC = +(process.env.PIC ?? 50), MAXBAD = +(process.env.MAXBAD || 3), FROM = +(process.env.FROM || 0);
const symf = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
const P = symf(`${B}/symbols.txt`), O = symf(`${R}/o/symbols.txt`); const h = (n) => n.toString(16), h2 = (n) => n.toString(16).padStart(2, "0");
const PFB = 6, SPB = 5, GMB = 4; P.PF_X = parseInt(/PF_X = &(\w+)/.exec(fs.readFileSync(`${B}/banks.6502`, "utf8"))[1], 16);
// ---- the emulator
const procs = new Set(); const killAll = () => { for (const p of procs) { try { p.kill("SIGKILL"); } catch (e) { } } procs.clear(); };
process.on("exit", killAll); for (const sig of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(sig, () => { killAll(); process.exit(1); });
const ep = spawn(process.env.ELKX || `${R}/elkx`, ["/Users/ebenupton/elkgame/roms"], { stdio: ["pipe", "pipe", "inherit"] }); procs.add(ep);
const waiters = [], lines = [];
readline.createInterface({ input: ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; if (l.startsWith("@err")) console.error("elkx:", l); const w = waiters.shift(); if (w) w(l); else lines.push(l); });
const cmd = (l) => { ep.stdin.write(l + "\n"); return new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); };
const hex = async (c) => Buffer.from((await cmd(c)).slice(3), "hex");
const regs = async () => { const f = (await cmd("regs")).split(" "); return { pc: parseInt(f[1], 16), a: f[2], x: f[3], y: f[4], s: f[5], p: f[6], slot: +f[7], fields: +f[8], v: +f[9], hc: +f[10] }; };
// ---- start: what the loader does.  The stand-in for it: zero page from the image, the game bank paged, in
const TMP = process.env.PICTMP || "/tmp"; const tag = process.pid;
await cmd("boot 2.5");
await cmd(`rom ${PFB} 0 ${B}/PF.bin`); await cmd(`rom ${SPB} 0 ${B}/SP.bin`); await cmd(`rom ${GMB} 0 ${B}/GAME.rom`);
{ const f = `${TMP}/minbanks-${tag}.bin`; fs.writeFileSync(f, Buffer.from([PFB, SPB, GMB]));   // (the loader, from where it has no more to ask of the filing system: ld_go)
  await cmd(`ram 1d00 ${B}/LOWIMG`); await cmd(`ram ${h(P.ld_start)} ${B}/LOADER.bin`); await cmd(`ram ${h(P.ld_bank)} ${f}`); fs.unlinkSync(f);
  await cmd(`type CALL&${h(P.ld_go).toUpperCase()}\\n`); }
if (process.env.PCPROF) { await cmd("prof 1"); await cmd("pcprof 1"); }
if (process.env.LSPAN) await cmd(`lspan ${process.env.LSPAN}`);
const SPV = symf(process.env.SPSYM || `${ROOT}/build/sp/symbols.txt`);   // (the sprite bank's variables: its symbols must be the image's: w_x, w_y are checked against the playfield's below)
const HITS = [["ticks", P.pq_tick + GMB * 65536], ["requests", P.pqp_n], ["opened", SPV.kt_o2], ["made", SPV.kt_make], ["steps", SPV.kp_step], ["died", SPV.st_dead], ["left across", SPV.st_xout], ["left up or down", SPV.st_yout], ["met background", SPV.st_hit], ["passes", SPV.ku_new], ["nothing due", SPV.kt_none], ["held", SPV.ku_held]].map(([n, a]) => [n, a < 0x8000 ? a : a < 0x10000 ? a + SPB * 65536 : a]).filter(([, a]) => a !== undefined && !Number.isNaN(a));
// ---- the comparison's exceptions (zero page).  Each: who writes it, and why it may differ
const IGN = new Map([
  [0x26, "copy_of_stack_pointer: a stack pointer (the oracle's calls go through bank stubs); only ever put back in S"],
  [0x6a, "copy_of_stack_pointer_6a: the plotter's stack pointer, likewise"],
  [0x6b, "bytes_per_line_on_screen: the plotter's index into its line on the stack, made from the stack pointer; read only by the line loop (not here)"],
  [0x67, "something_plot_var: the plotter's line loop's (screen wrap); written before read there; no line loop here"],
  [0x68, "some_other_plot_var: likewise"],
  [0x8f, "screen_address: a screen memory pointer of the plotter and the clears; written before read; nothing here writes the screen"],
  [0x90, "screen_address + 1: likewise"],
  [0x9b, "zp_various_9b: scratch; play_sound leaves its caller's return address there (addresses differ); written before read by every user"],
  [0x9c, "zp_various_9c: scratch; likewise (the return address's high byte)"],
  // plot_object's skip of unchanged objects (min/exile.6502, MIN: p_es_*): plot_sprite's own variables, which it writes before
  // it reads in every plot and nothing else reads (min/grind/analyse.py --memlive: none is live after plot_object's JSR plot_sprite)
  ...[0x4c, 0x4d, 0x4e, 0x57, 0x5e, 0x58, 0x59, 0x5a, 0x5b, 0x5c, 0x5d, 0x5f, 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x66].map((a) => [a, "plot_sprite's variable: written before read in every plot; a skipped plot leaves the last plot's"]),
]);
// pointers' high bytes: equal, or the oracle's page moved by where the table is here
const DELTA = new Map([
  [0x7d, [(P.wall_base_y_lookup >> 8) - (O.wall_base_y_lookup >> 8), "wall_y_start_lookup_pointer's page (wall_base_y_lookup's); shares the byte with support_delta_y_low"]],
  [0x81, [(P.wall_base_y_lookup >> 8) - (O.wall_base_y_lookup >> 8), "wall_y_start_lookup_pointer_4's page; shares the byte with support_overlap_y_low"]],
  [0xa5, [(P.map_data >> 8) - (O.map_data >> 8), "map_address's page (map_data's)"]],
]);
const T = fs.openSync(process.env.TRACE || `${R}/otrace.bin`, "r"), K = fs.readFileSync(process.env.KEYS || `${R}/loopkeys.bin`), REC = 0x459;
const N = Math.min(LOOPS, Math.floor(fs.fstatSync(T).size / REC), K.length / 39);
const tout = process.env.TRACEOUT ? fs.openSync(process.env.TRACEOUT, "w") : null;
// ---- the picture
const W = fs.readFileSync("/Users/ebenupton/exile/map/world.bin"), MW = 4096, MH = 8192;
const SPR = JSON.parse(fs.readFileSync(`${R}/sprites.json`));
const phys = (b) => [(((b >> 5) & 1) << 2 | ((b >> 3) & 1) << 1 | ((b >> 1) & 1)), (((b >> 4) & 1) << 2 | ((b >> 2) & 1) << 1 | (b & 1))];
const okpix = (p, e) => p === e || (e === 4 && p === 0);   // (the map's render shows colour 0 as 4 under water)
const image = (s, pal, across, odd) => { const px = SPR.pix[s]; if (!px) return null; const v = SPR.pvv[pal & 15] & 0x3f, c = [0, v & 0x55, (v & 0xaa) >> 1, SPR.ptv[(pal >> 4) & 15] & 0x55]; const Wd = px[0].length, wb = (Wd + odd + 1) >> 1;
  return { wb, h: px.length, rows: px.map((row) => { const r = across ? [...row].reverse() : row, ln = new Array(odd).fill(0).concat(r, [0, 0]); const o = []; for (let k = 0; k < wb; k++) o.push((c[ln[2 * k]] << 1) | c[ln[2 * k + 1]]); return o; }) }; };
const LEAK = 0x7e07 - 0x3000;   // (the leak byte, elkgame: the playfield keeps it zero, sp_draw never writes it: black whatever the map says)
let picn = 0, picbad = 0, dispn = 0, dispbad = 0, sprn = 0, sprbytes = 0, shown = 0, partn = 0, partpix = 0, partmax = 0;
const picture = async (loop) => {
  const pv = await hex(`romm ${PFB} ${h(P.PF_X)} 4`), sv = await hex(`romm ${SPB} ${h(SPV.w_x)} 12`), x = pv[0] | pv[1] << 8, y = pv[2] | pv[3] << 8;
  const wx = sv[0] | sv[1] << 8, wy = sv[2] | sv[3] << 8, pa0 = sv[4] | sv[5] << 8;
  const gv = await hex(`snapr ${h(P.gr_v)} 100`), gw = await hex(`snapr ${h(P.gf_w)} 4`), fl = (await hex(`snap ${h(P.lw_fld)} 1`))[0], ef = (await hex(`snapr ${h(P.gf_ef)} 1`))[0];
  const ring = Buffer.from(await hex("snap 3000 5000")); const errs = []; const raw = Buffer.from(ring);
  if (wx !== x || wy !== y) errs.push(`the sprite bank has the window at ${wx},${wy}, the playfield ${x},${y}`);
  if ((gw[0] | gw[1] << 8) !== x || (gw[2] | gw[3] << 8) !== y) errs.push(`the game has the window at ${gw[0] | gw[1] << 8},${gw[2] | gw[3] << 8}, the playfield ${x},${y}`);
  // the particles' pixels, taken off: the sprite bank's own record of what it has drawn (kp_n: the last particle; kp_c: each one's
  // kept address and bits, 0: none), before anything is compared
  if (SPV.kp_n === undefined) { const qh = await hex(`romm ${SPB} ${h(SPV.q_h)} 2`); if (qh[0] !== qh[1]) errs.push(`the sprite bank's ring is not empty (${qh[0]}, ${qh[1]})`); }   // (a sprite bank from before the particles: SPSYM)
  else { const pn = (await hex(`romm ${SPB} ${h(SPV.kp_n)} 1`))[0], pc = await hex(`romm ${SPB} ${h(SPV.kp_c)} 100`), ph = (await hex(`romm ${SPB} ${h(SPV.p_hold)} 1`))[0];
    if (ph) errs.push(`the sprite bank's hold is ${ph} outside sp_draw`);
    if (pn !== 0xff && pn > 31) errs.push(`the sprite bank has ${pn} as its last particle`);
    else { const np = (pn + 1) & 255; partmax = Math.max(partmax, np); partn += np;
      for (let k = 0; k < 32; k++) { const a = pc[8 * k] | pc[8 * k + 1] << 8, m = pc[8 * k + 2]; if (!m) continue;
        if (k >= np) { errs.push(`particle place ${k}, beyond the last (${pn}), keeps a pixel`); continue; }
        if (a < 0x3000 || a >= 0x8000 || (m & 0xc0)) { errs.push(`particle ${k}: kept pixel ${h2(m)} at ${h(a)}`); continue; }
        ring[a - 0x3000] ^= m; partpix++; } } }
  const top = y >> 3, rows = ((y + 127) >> 3) - top + 1; const at = (dc, dr) => ((pa0 - 0x3000 + 8 * dc + 576 * dr) % 0x5000 + 0x5000) % 0x5000;
  for (let i = 0; i < 16; i++) { if (!gv[i]) continue; const g = (k) => gv[32 * k + i], s = g(1), pal = g(2), m = g(3), px = g(4) | g(5) << 8, py = g(6) | g(7) << 8; const im = image(s, pal, m & 1, px & 1);
    if (!im) { errs.push(`slot ${i}: sprite &${h(s)} is not in the reference`); continue; } sprn++;
    for (let r = 0; r < im.h; r++) { const row = im.rows[m & 2 ? im.h - 1 - r : r], line = (py + r) & 8191;
      for (let c = 0; c < im.wb; c++) { if (!row[c]) continue; const dc = (((px >> 1) + c - x + 1024) & 2047) - 1024, dr = (((line >> 3) - top + 512) & 1023) - 512; if (dc < 0 || dc >= 56 || dr < 0 || dr >= rows) continue;
        const ra = at(dc, dr) + (line & 7); if (!(ring[ra] & 0x80)) { ring[ra] ^= row[c]; sprbytes++; } } } }
  let nb = 0;
  for (let dr = 0; dr < rows; dr++) for (let dc = 0; dc < 56; dc++) { const a = at(dc, dr); for (let l = 0; l < 8; l++) {  const p = phys(ring[a + l]), line = ((8 * (top + dr) + l) % MH + MH) % MH, cx = ((2 * (x + dc)) % MW + MW) % MW;
    if (!okpix(p[0], W[line * MW + cx]) || !okpix(p[1], W[line * MW + cx + 1])) { if (nb++ < 3) errs.push(`cell ${dc},${dr} line ${l}: ${h2(ring[a + l])} (on the screen ${h2(raw[a + l])}) want ${W[line * MW + cx]},${W[line * MW + cx + 1]}`); } } }
  if (nb > 3) errs.push(`${nb} bytes wrong in all`);
  picn++; if (errs.length) { picbad++; if (shown++ < 8) console.log(`loop ${loop}: picture (window ${x},${y}; ${[...gv.subarray(0, 16)].filter(Boolean).length} images): ${errs.join("; ")}`); }
  // the displayed picture against the ring as it is now, when whole fields have been shown since it was complete
  const rg = await regs();
  if (((fl - ef) & 255) >= 3 || (((fl - ef) & 255) === 2 && rg.v >= 160 && rg.v < 250)) {   // (the last whole field's window was shown after the picture was complete)
    const pf = `${TMP}/minpic-${tag}.ppm`; await cmd(`screen ${pf}`); const d = fs.readFileSync(pf), px = d.subarray(d.length - 1024 * 313 * 3); let pb = 0, outside = 0;
    const col = (X, Y) => { const i = (Y * 1024 + X) * 3; return (px[i] ? 4 : 0) | (px[i + 1] ? 2 : 0) | (px[i + 2] ? 1 : 0); };   // (the dump's red and blue are swapped)
    const sw = (c) => ((c & 1) << 2) | (c & 2) | ((c >> 2) & 1);
    for (let l = 0; l < 128; l++) for (let q = 0; q < 112; q++) { const line = y + l, a = at(q >> 1, (line >> 3) - top) + (line & 7), want = phys(raw[a])[q & 1]; if (col(127 + 4 * q + 1, 30 + l) !== sw(want) && col(127 + 4 * q + 1, 30 + l) !== want) pb++; }
    for (let Y = 0; Y < 313; Y += 2) for (let X = 0; X < 1024; X += 4) if (!(Y >= 30 && Y < 158 && X >= 127 && X < 127 + 448) && (px[(Y * 1024 + X) * 3] || px[(Y * 1024 + X) * 3 + 1] || px[(Y * 1024 + X) * 3 + 2])) outside++;
    dispn++; if (pb || outside) { dispbad++; if (shown++ < 8) console.log(`loop ${loop}: displayed picture: ${pb} window pixels differ from the ring, ${outside} lit samples outside the window`); } }
};
// ---- the run
await cmd(`bp ${h(P.process_keys)} ${GMB}`);
// the oracle's trace starts some loops in (its harness's start): the game runs, keys untouched, to that loop
{ const r0 = Buffer.alloc(REC); fs.readSync(T, r0, 0, REC, 0); const want = r0[0xc0];
  for (let k = 0; ; k++) { const r = await cmd("run 600"); if (!r.startsWith("@hit") || k > 300) { console.log(`the game did not reach the trace's first process_keys (${r}, ${k} loops): ${JSON.stringify(await regs())}`); process.exit(2); }
    if ((await hex("snap c0 1"))[0] === ((want - 1) & 255)) break; } }
if (HITS.length) await cmd(`hits ${HITS.map(([, a]) => h(a)).join(" ")}`);   // (from the first loop compared; elkx hits: how often each is reached: the particles' units, by kind)   // (elkx lspan: the time from one PC to another, by the marked PCs passed between; printed at the end)
// STORM=n: a test of the particles under load: n requests a loop, of any kind, for up to eight particles each at random places of
// the window, written into the ring as the game's pq_push would (the game is stopped at process_keys: its own requests go on as well)
const STORM = +(process.env.STORM || 0); let stormed = 0; const Rn = (n) => Math.random() * n | 0;
const storm = async () => { for (let k = 0; k < STORM; k++) { const q = await hex("mem 2f70 2"), nh = (q[0] + 16) & 0x7f; if (nh === q[1]) return; const sv = await hex(`romm ${SPB} ${h(SPV.w_x)} 4`);
    const x = (((sv[0] | sv[1] << 8) << 5) + Rn(56 * 32)) & 0xffff, y = (((sv[2] | sv[3] << 8) << 3) + Rn(128 * 8)) & 0xffff, f = `${TMP}/minstorm-${tag}.bin`;
    fs.writeFileSync(f, Buffer.from([11 * Rn(11), 1 + Rn(8), x & 255, y & 255, x >> 8, y >> 8, Rn(256), Rn(256), Rn(256), Rn(256), Rn(256), Rn(256), Rn(256), Rn(32), Rn(32)])); await cmd(`ram ${h(0x2f80 + q[0])} ${f}`);
    fs.writeFileSync(f, Buffer.from([nh])); await cmd(`ram 2f70 ${f}`); fs.unlinkSync(f); stormed++; } };
let bad = 0, fields = 0, loop = 0, first = null, same = 0; const t0 = Date.now(); const ignseen = new Map(); const rec = Buffer.alloc(REC); let f0 = null, l0 = 0;
for (; loop < N; loop++) {
  let pf = 0;
  if (PIC && loop % PIC === 0) {   // the picture, at the top of the next main loop (gfx_sync's entry): nothing has been drawn since the last one's end
    await cmd(`bp ${h(P.gs_chk || P.gfx_sync)} ${GMB}`); const q = await cmd("run 3000"); if (q.startsWith("@hit")) { pf = +q.slice(5); await picture(loop); } await cmd(`bp ${h(P.process_keys)} ${GMB}`); }
  await cmd(`rput ${GMB} ${h(P.keys_pressed)} ${K.subarray(39 * loop, 39 * loop + 39).toString("hex")}`);
  if (STORM) await storm();
  const r = await cmd("run 3000");
  if (!r.startsWith("@hit")) { const g = await regs(); console.log(`loop ${loop}: the game did not reach process_keys (${r}): pc ${h(g.pc)} slot ${g.slot}`); bad++; if (first === null) first = loop; break; }
  fields += pf + +r.slice(5); if (loop === 100) { f0 = fields; l0 = loop; }
  const z = await hex("snap 0 e0"), t = await hex(`snapr ${h(P.game_time + 1)} 379`);
  if (tout) { fs.writeSync(tout, z); fs.writeSync(tout, t); }
  fs.readSync(T, rec, 0, REC, loop * REC); const d = [];
  if (loop >= FROM) {
    for (let k = 0; k < 0xe0; k++) if (rec[k] !== z[k]) { if (IGN.has(k)) { ignseen.set(k, (ignseen.get(k) || 0) + 1); continue; } if (DELTA.has(k) && ((z[k] - rec[k]) & 255) === (DELTA.get(k)[0] & 255)) { ignseen.set(k, (ignseen.get(k) || 0) + 1); continue; } d.push(`z${h2(k)}:${h2(rec[k])}/${h2(z[k])}`); }
    for (let k = 3; k < 0x379; k++) if (rec[0xe0 + k] !== t[k]) d.push(`${h(0x800 + k)}:${h2(rec[0xe0 + k])}/${h2(t[k])}`);
  }
  if (d.length) { if (first === null) first = loop; if (bad++ < MAXBAD) console.log(`loop ${loop}: ${d.length} differ (oracle/Electron): ${d.slice(0, 24).join(" ")}`); if (bad >= MAXBAD) { loop++; break; } } else if (first === null) same++;
  if (loop % 2000 === 0 && loop) console.error(`loop ${loop}: ${bad} differing, ${(fields / (loop + 1)).toFixed(2)} fields a loop, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
if (process.env.PCPROF) await cmd(`pcprof ${process.env.PCPROF}`);
const cn = await hex(`romm ${GMB} ${h(P.gf_loops)} 8`); const tim = await cmd("timing");
console.log(`elkrun: ${loop} loops; ${first === null ? `all identical to the oracle's trace` : `identical for the first ${same}; first difference at loop ${first}`}; ${fields} fields: ${(fields / Math.max(loop, 1)).toFixed(2)} a loop, ${(50 * loop / Math.max(fields, 1)).toFixed(1)} loops a second` + (f0 !== null ? ` (after loop 100: ${((fields - f0) / (loop - 1 - l0)).toFixed(2)} fields a loop)` : ""));
console.log(`  jumps ${cn[2] | cn[3] << 8}; images drawn or taken off ${cn[4] | cn[5] << 8 | cn[6] << 16}; picture: ${picn} checked against the map, ${picbad} wrong (${sprn} images, ${sprbytes} bytes of them taken off; ${partn} particles alive at the checks, ${partmax} at most, ${partpix} pixels of theirs taken off); displayed: ${dispn} checked against the ring, ${dispbad} wrong`);
if (process.env.SHOWZ || true) console.log(`  excepted bytes that differed (loops): ${[...ignseen.entries()].sort((a, b) => a[0] - b[0]).map(([k, n]) => `&${h2(k)} ${n}`).join(", ") || "none"}`);
if (process.env.LSPAN) { ep.stdin.write("lspanlog\n"); for (;;) { const l = await new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); if (l.startsWith("@ok")) break; console.log(`  lspan ${l.slice(3)}`); } }
if (HITS.length && SPV.kp_n !== undefined) { const dr = await hex("mem 2f78 2"), r = (await cmd("hitlog")).slice(2).trim().split(" ").map((q) => +q.split(":")[1]), H = Object.fromEntries(HITS.map(([n], i) => [n, r[i]]));
  const held = H["held"], passes = H["passes"];
  console.log(`  particles (elkx hits): requests ${H["requests"]}${STORM ? ` and ${stormed} of the test's (STORM)` : ""}, dropped (ring full) ${dr[0] | dr[1] << 8}; opened ${H["opened"]}; made ${H["made"]}; steps ${H["steps"]} (died ${H["died"]}, left across ${H["left across"]}, left up or down ${H["left up or down"]}, met background ${H["met background"]}); units with nothing due ${H["nothing due"]}`);
  const ticks = H["ticks"]; console.log(`  particles: ${ticks} loops' ticks, ${passes} passes begun: ${ticks - passes} loops had no pass of their own (the pass before was not finished: ${(100 * (ticks - passes) / Math.max(ticks, 1)).toFixed(1)}%); units lost to sp_draw's hold ${held} of ${5 * fields} (${(100 * held / Math.max(5 * fields, 1)).toFixed(1)}%)`); }
const lockr = await cmd("lockr"), leak = await cmd("leak");
console.log(`  raster: ${tim.slice(2).trim()}`);
console.log(`  lock (elkx lockr: marker read's least and greatest h on line 0, fields, fields off line 0 ...): ${lockr.slice(3).trim()}; leak byte (elkx leak): ${leak.slice(3).trim()}; ${((Date.now() - t0) / 1000).toFixed(0)} s`);
killAll(); process.exit(bad || picbad || dispbad ? 1 : 0);
