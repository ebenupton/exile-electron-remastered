// elkrun.mjs [LOOPS]: the minimal port's Electron build (main/build.sh: build/min/e) on the emulated Electron
// (build/min/elkx: gate/h/mkelkx.sh) against the oracle's trace (build/min/otrace.bin: gate/h/oracle.mjs).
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
//        own trace, in the oracle's format), ELKX, BUILD, FORCEPAN ("x,y": the pan held there, the cursor keys not given), PVIS (file: at every process_keys the player (slot 0) against the
//        window as it is and as targeted, a line of numbers a loop: gate/h/pvis.py sums it)
import { keycmds, keysetup } from "../../gate/h/keys.mjs"; import * as WA from "../../gate/h/water.mjs";
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline"; import crypto from "crypto";
const RINGDIG = process.env.RINGDIG ? fs.openSync(process.env.RINGDIG, "w") : null;   // (section 50: a digest of the window's and the gap's bytes at each picture check)
const ROOT = new URL("../..", import.meta.url).pathname.replace(/\/$/, ""), R = `${ROOT}/build/min`, B = process.env.BUILD || `${R}/e`;
const LOOPS = +(process.argv[2] || 1e9), PIC = +(process.env.PIC ?? 5), MAXBAD = +(process.env.MAXBAD || 3), FROM = +(process.env.FROM || 0);
const symf = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
const vsm = (P, b) => P.vs_wait === undefined ? "" : ` ${h(P.vs_wait)}:${P.vs_wait < 0x8000 ? 0 : b}:1` + (P.pqp_wait === undefined ? "" : ` ${h(P.pqp_wait)}:${b}:1`);   // (pqp_wait, the trial held7: a full ring of particle requests waited for)   // (P59: the two-field minimum's wait (game/exile.6502 vs_wait): display ends fall there)
const o4m = () => { const s = symf(process.env.SPSYM || `${ROOT}/build/sp/symbols.txt`); return ["sd_w", "dw_wt", "sd_w0", "sd_w1"].filter((n) => s[n] !== undefined).map((n) => ` ${h(s[n])}:${SPB}:1`).join(""); };   // (o4: the sprite bank's wait for an op to be drawn (hot/po.6502 sd_w) is a timing-neutral stall: a field falls there)
const P = symf(`${B}/symbols.txt`), O = symf(process.env.TRACESYM || `${R}/o/symbols.txt`); const h = (n) => n.toString(16), h2 = (n) => n.toString(16).padStart(2, "0");   // (hot: TRACESYM, the reference trace's own build's symbols, for the pointers' pages (DELTA) when the reference is a port's trace)
let PFB = 6, SPB = 5, GMB = 4, AXB = 7; P.PF_X = parseInt(/PF_X = &(\w+)/.exec(fs.readFileSync(`${B}/banks.6502`, "utf8"))[1], 16);
// (section 50, BG8: the window's background is colour 8 (the byte &C0), colour 0 black always: the playfield's symbols say which (pf_bg8);
// PFSYM, or the tree's build/pf/symbols.txt beside BUILD)
const PFSYMF = process.env.PFSYM || `${B}/../../pf/symbols.txt`, BG8 = fs.existsSync(PFSYMF) && /'pf_bg8'/.test(fs.readFileSync(PFSYMF, "utf8")), BGX = BG8 && (/'pw_tcx'/.test(fs.readFileSync(PFSYMF, "utf8")) ? 2 : true);   // (cy, section 61: BGX 2, the surface cyan at every lead-in: water.mjs)
// ---- the emulator
const procs = new Set(); const killAll = () => { for (const p of procs) { try { p.kill("SIGKILL"); } catch (e) { } } procs.clear(); };
process.on("exit", killAll); for (const sig of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(sig, () => { killAll(); process.exit(1); });
const BOOTDISC = process.env.BOOTDISC;   // (ui, section 51: BOOTDISC=X.ssd: the game from a real boot of the disc (SHIFT+BREAK, the title, the Supervisor, F0) on ELKX with a filing system (ELKDISC); LOADPOS=NAME: the Supervisor's F4 first; TNRNG: the TN sequence's state set before F0)
const ep = spawn(process.env.ELKX || new URL("../../emu/build/elkx", import.meta.url).pathname, [new URL("../../emu/build/roms", import.meta.url).pathname], { stdio: ["pipe", "pipe", "inherit"], env: BOOTDISC ? { ...process.env, ELKDISC: BOOTDISC } : (() => { const e = { ...process.env }; delete e.ELKDISC; return e; })() }); procs.add(ep);
const waiters = [], lines = [];
readline.createInterface({ input: ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; if (l.startsWith("@err")) console.error("elkx:", l); const w = waiters.shift(); if (w) w(l); else lines.push(l); });
const cmd = (l) => { ep.stdin.write(l + "\n"); return new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); };
const hex = async (c) => Buffer.from((await cmd(c)).slice(3), "hex");
const regs = async () => { const f = (await cmd("regs")).split(" "); return { pc: parseInt(f[1], 16), a: f[2], x: f[3], y: f[4], s: f[5], p: f[6], slot: +f[7], fields: +f[8], v: +f[9], hc: +f[10] }; };
// ---- start: what the loader does.  The stand-in for it: zero page from the image, the game bank paged, in
const TMP = process.env.PICTMP || "/tmp"; const tag = process.pid;
const typekeys = async (t, secs) => { await cmd(`type ${t}`); await cmd(`boot ${secs}`); };
if (BOOTDISC) {
  await cmd("shiftbreak"); await cmd("boot 40");   // (the banks found, loaded; the title, 8 s; the Supervisor's options)
  const zb = await hex("mem 70 4"); [PFB, SPB, GMB, AXB] = [...zb]; console.log(`boot: banks ${zb.join(" ")} (playfield, sprites, game, AUX)`);
  if (process.env.LOADPOS) { await typekeys("4", 2); await typekeys(`${process.env.LOADPOS}\\n`, 2); await typekeys("\\n", 12); console.log(`boot: loaded ${process.env.LOADPOS}`); }
  if (process.env.TN) { const [sd, pr] = process.env.TN.split(/\s+/); await cmd(`tn ${sd} ${pr} ${h(P.min_start)} ${GMB} ${h(P.gfx_sync)}:${GMB}:1 ${h(P.p_found)}:${GMB}:0 ${h(P.L1DFA)}:${GMB}:0${vsm(P, GMB)}${o4m()}`);
    if (process.env.TNZ) await cmd(`tnz ${h(P.play_sound_out2)} ${GMB} 9b:0 9c:0`); }
  if (process.env.TNRNG) console.log(`boot: TN sequence set: ${await cmd(`tnrng ${process.env.TNRNG}`)}`);
  await cmd("type 0");
} else {
await cmd("boot 2.5");
  await cmd(`rom ${PFB} 0 ${B}/PF.bin`); await cmd(`rom ${SPB} 0 ${B}/SP.bin`); await cmd(`rom ${GMB} 0 ${B}/GAME.rom`); await cmd(`rom 7 0 ${B}/AUX.bin`);
  { const f = `${TMP}/minbanks-${tag}.bin`; fs.writeFileSync(f, Buffer.from([PFB, SPB, GMB, AXB]));   // (the loader, from where it has no more to ask of the filing system: ld_go)
    await cmd(`ram 1d00 ${B}/LOWIMG`); await cmd(`ram ${h(P.ld_start)} ${B}/LOADER.bin`); await cmd(`ram ${h(P.ld_bank)} ${f}`); fs.unlinkSync(f);
    // TN="SEED P256": the timing-neutral run (gate/h/mkelkx-tn.sh's emulator, ELKX=build/min/tn/elkx): the foreground takes no time and
    // the fields fall at marked fetches (gfx_sync: one always; p_found and L1DFA, each object's turn and its plot: P256 in 256), by SEED
    if (process.env.TN) { const [sd, pr] = process.env.TN.split(/\s+/); await cmd(`tn ${sd} ${pr} ${h(P.min_start)} ${GMB} ${h(P.gfx_sync)}:${GMB}:1 ${h(P.p_found)}:${GMB}:0 ${h(P.L1DFA)}:${GMB}:0${vsm(P, GMB)}${o4m()}`);
      if (process.env.TNZ) await cmd(`tnz ${h(P.play_sound_out2)} ${GMB} 9b:0 9c:0`); }   // (play_sound leaves its caller's return address in zp_various_9b/9c: the game's state then depends on where the code is: section 14)
    await cmd(`type CALL&${h(P.ld_go).toUpperCase()}\\n`); }
}
if (process.env.PCPROF) { await cmd("prof 1"); await cmd("pcprof 1"); }
if (process.env.BRPROF) await cmd("brprof 1");   // (section 20: branches not taken, per (slot, PC), with PCPROF; needs build/min/stage/s20/elkx-br/elkx)
if (process.env.LSPAN) await cmd(`lspan ${process.env.LSPAN}`);
if (process.env.ESPAN) await cmd(`espan ${process.env.ESPAN}`);   // (section 32: elkx espan: the engine's own view of its slots, "S:E ... m MARK ...")
if (process.env.ELKCMDS) for (const c of fs.readFileSync(process.env.ELKCMDS, "utf8").split("\n").filter((l) => l.trim())) { const r = await cmd(c); if (!r.startsWith("@ok")) console.error("ELKCMDS:", c, r); }   // (a file of extra elkx commands, given after the start: e.g. a scratch emulator's logging)
const SPV = symf(process.env.SPSYM || `${ROOT}/build/sp/symbols.txt`);   // (the sprite bank's variables: its symbols must be the image's: w_x, w_y are checked against the playfield's below)
const HITS = [["ticks", P.pq_tick + GMB * 65536], ["requests", P.pqp_n < 0x8000 ? P.pqp_n : P.pqp_n + GMB * 65536], ["opened", SPV.kt_o2], ["made", SPV.kt_make], ["steps", SPV.kp_step], ["died", SPV.st_dead], ["left across", SPV.st_xout], ["left up or down", SPV.st_yout], ["met background", SPV.st_hit], ["passes", SPV.ku_new], ["nothing due", SPV.kt_none]].map(([n, a]) => [n, a < 0x8000 ? a : a < 0x10000 ? a + SPB * 65536 : a]).filter(([, a]) => a !== undefined && !Number.isNaN(a));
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
const T = fs.openSync(process.env.TRACE || new URL("../../build/data/otrace.bin", import.meta.url).pathname, "r"), K = fs.readFileSync(process.env.KEYS || new URL("../../build/data/loopkeys.bin", import.meta.url).pathname), REC = 0x459;
const N = Math.min(LOOPS, Math.floor(fs.fstatSync(T).size / REC) - +(process.env.KEYOFF || 0), K.length / 39 - +(process.env.KEYOFF || 0));
const FOUT = process.env.FIELDSOUT ? fs.openSync(process.env.FIELDSOUT, "w") : null;
const tout = process.env.TRACEOUT ? fs.openSync(process.env.TRACEOUT, "w") : null;
const GTOUT = process.env.GTOUT ? fs.openSync(process.env.GTOUT, "w") : null;   // (fx: game_time's four bytes at each process_keys, beside TRACEOUT)
const FORCEPAN = process.env.FORCEPAN ? process.env.FORCEPAN.split(",").map(Number) : null;   // ("x,y": the pan (scroll_offset_x, _y) held there every loop)
const PVIS = process.env.PVIS ? fs.openSync(process.env.PVIS, "w") : null;   // (loop, player x in pixels, y in lines, width, height, window column, line, target column, line, pan x, y, velocity x, y, lead x, y (L161C), flags, sprite)
// ---- the picture
const W = fs.readFileSync(new URL("../../build/data/world.bin", import.meta.url)), MW = 4096, MH = 8192;
const SPR = JSON.parse(fs.readFileSync(`${R}/sprites.json`));
const phys = (b) => [(((b >> 5) & 1) << 2 | ((b >> 3) & 1) << 1 | ((b >> 1) & 1)), (((b >> 4) & 1) << 2 | ((b >> 2) & 1) << 1 | (b & 1))];
const okpix = (p, e) => p === e || (e === 4 && p === 0);   // (the map's render shows colour 0 as 4 under water)
const image = (s, pal, across, odd) => { const px = SPR.pix[s]; if (!px) return null; const v = SPR.pvv[pal & 15] & 0x3f, c = [0, v & 0x55, (v & 0xaa) >> 1, SPR.ptv[(pal >> 4) & 15] & 0x55]; const Wd = px[0].length, wb = (Wd + odd + 1) >> 1;
  return { wb, h: px.length, rows: px.map((row) => { const r = across ? [...row].reverse() : row, ln = new Array(odd).fill(0).concat(r, [0, 0]); const o = []; for (let k = 0; k < wb; k++) o.push((c[ln[2 * k]] << 1) | c[ln[2 * k + 1]]); return o; }) }; };
const LEAK = 0x7e07 - 0x3000; let leak0 = 0;   // (E86, the leak byte: the engine keeps it zero: black whatever the map says.  The one exception of the picture's check: this address, holding zero, where the window shows it: counted.  Another value there must be the map's; in a gap cell it is nothing special)
// The picture (docs/minimal-port-plan.md section 12): Exile's plotter draws through the sprite bank, each plot clipped to the window as
// it is then.  Whenever the window has been where it is, at its target, for two loops (and PIC loops have passed since the last check),
// at process_keys: the ring's cells in the rows the window touches must be the map with every slot's recorded image put on, clipped to
// the window, once the particles' kept pixels are taken off.  Wrong bytes are COUNTED (the window stepping under a blit, or between a
// plot and its unplot, may leave some: the accepted effects), with examples.  Counted too: bytes that are not zero in the sixteen gap
// cells of each of those rows (they show in the margins); records that do not agree with the game's objects.
let recbadn = 0, picwait = 0, picn = 0, picbad = 0, wrongbytes = 0, gapbytes = 0, gappics = 0, recbad = 0, dispn = 0, dispbad = 0, sprn = 0, sprbytes = 0, shown = 0, partn = 0, partpix = 0, partmax = 0; const kinds = {};
const WATERAT = process.env.WATERAT ? process.env.WATERAT.split(/\s+/).map((v, i) => i === 2 ? v : Number(v)) : null; let watern = 0;   // (cy: DY may be a list "a,b,c", taken in turn, or "sweep": -2 + 29 k mod 134, every line of the window and either side)
const wcov = {};   // (cy, section 61: wcov: the water pictures checked by u, class and which tail is a line-7 one)
const wpos = (E, y) => { if (E.cls !== 1 && E.cls !== 2) return "-"; const idx = (y & 8) | ((y & 7) + 1), ti = (idx - 1 + E.n) & 15; return E.cls === 1 ? ((ti & 7) === 7 ? "B7" : "N") : ((ti & 7) === 0 ? "A7" : (ti & 7) === 7 ? "B7" : "N"); }; const DISP = +(process.env.DISP ?? 20), WATEREVERY = +(process.env.WATEREVERY ?? 3); let WLnow = Buffer.alloc(8), WLprev = Buffer.alloc(8), waterseen = 0, waterchk = 0, waterbad = 0, waterprev = 0;
let IW = null, IH = null; let telen = 0; const TELE = +(process.env.TELE ?? 1);   // (TELE=0: for a sprite bank that does not draw teleporting objects)
const picture = async (loop, x, y) => {
  if (!IW) { IW = await hex(`romm ${GMB} ${h(P.sprite_width_lookup)} 7d`); IH = await hex(`romm ${GMB} ${h(P.sprite_height_lookup)} 7d`); }
  const sv = await hex(`romm ${SPB} ${h(SPV.w_x)} 6`), wx = sv[0] | sv[1] << 8, wy = sv[2] | sv[3] << 8, pa0 = sv[4] | sv[5] << 8;

  const st = {}; for (const n of ["x", "x_low", "y", "y_low", "sprite", "palette", "flags", "timer"]) st[n] = await hex(`snapr ${h(P["object_stack_" + n])} 10`);
  const ring = Buffer.from(await hex("snap 3000 5000")); const errs = []; const raw = Buffer.from(ring);
  if (process.env.RECPIC && (wx !== x || wy !== y)) return;   // (clip, RECPIC: only when no step is in hand)
  if (wx !== x || wy !== y) errs.push(`the sprite bank has the window at ${wx},${wy}, the playfield ${x},${y}`);
  { const pn = (await hex(`romm ${SPV.pa_lo !== undefined ? 7 : SPB} ${h(SPV.kp_n)} 1`))[0], pc = await hex(`romm ${SPV.pa_lo !== undefined ? 7 : SPB} ${h(SPV.kp_c)} 100`);
    if (pn !== 0xff && pn > 31) errs.push(`the sprite bank has ${pn} as its last particle`);
    else { const np = (pn + 1) & 255; partmax = Math.max(partmax, np); partn += np;
      for (let k = 0; k < 32; k++) { const a = pc[8 * k] | pc[8 * k + 1] << 8, m = pc[8 * k + 2]; if (!m) continue;
        if (k >= np) { errs.push(`particle place ${k}, beyond the last (${pn}), keeps a pixel`); continue; }
        if (a < 0x3000 || a >= 0x8000 || (m & 0xc0)) { errs.push(`particle ${k}: kept pixel ${h2(m)} at ${h(a)}`); continue; }
        ring[a - 0x3000] ^= m; partpix++; } } }
  const top = y >> 3, rows = ((y + 127) >> 3) - top + 1; const at = (dc, dr) => ((pa0 - 0x3000 + 8 * dc + 576 * dr) % 0x5000 + 0x5000) % 0x5000;
  // the records, and what the game's objects say (an object on the game's screen at its last plot, not teleporting, has a record; a record is its object's image)
  // every object that its last plot left on the screen (object_stack_flags' bit 0 clear), and is not teleporting, is to be there: its image
  // from the object stack, clipped to the window
  const cover = new Map(); const recs = [];
  const RECPIC = !!process.env.RECPIC; let drawn = null;
  if (RECPIC) { const rn = await hex(`romm ${SPB} ${h(SPV.R_n)} 20`), db = await hex(`romm ${SPB} ${h(SPV.D_b)} 10`); drawn = (i) => rn[2 * i + db[i]] !== 0; }
  for (let i = 0; i < 16; i++) if (RECPIC ? drawn(i) : (st.y[i] && !(st.flags[i] & (TELE ? 0x01 : 0x11)))) recs.push({ i, x: st.x[i], y: st.y[i], xl: st.x_low[i], yl: st.y_low[i], s: st.sprite[i], p: st.palette[i], f: st.flags[i] & 0xc0, tp: st.flags[i] & 0x10, tm: st.timer[i] });
  // A teleporting object (TELE: the sprite bank draws them) is the part of its image that Exile's plot_sprite_resize_if_teleporting leaves, by its timer: across and
  // down, the size (pixels or rows less one, in the top bits) shifted right n times, and the rectangle moved in by half of what is lost; drawn in whole byte columns
  const shrink = (size, tm, mask, xax) => { let q = tm; if (xax) q = ((q >> 2) + q + ((q >> 1) & 1)) & 255; const n = q & 7, s = size >> n; return [((size - s) >> 1) & mask, s & mask]; };
  for (const r of recs) { const f = r.f ^ ((IW[r.s] & 1) << 7) ^ ((IH[r.s] & 1) << 6); const W = (IW[r.s] >> 4) + 1, H = (IH[r.s] >> 3) + 1;
    let dpx = 0, wc = W, dln = 0, hc = H, X16 = r.x << 8 | r.xl, Y16 = r.y << 8 | r.yl;
    if (r.tp) { const [dx, nw] = shrink(IW[r.s] & 0xf0, r.tm, 0xf0, true), [dy, nh] = shrink(IH[r.s] & 0xf8, r.tm, 0xf8, false); dpx = dx >> 4; wc = (nw >> 4) + 1; dln = dy >> 3; hc = (nh >> 3) + 1; X16 = (X16 + dx) & 0xffff; Y16 = (Y16 + dy) & 0xffff; telen++; }
    const px = X16 >> 4, py = Y16 >> 3, j0 = f & 0x80 ? W - dpx - wc : dpx, X0 = px - j0, odd = X0 & 1, c0 = (j0 + odd) >> 1, nc = ((px & 1) + wc + 1) >> 1; const im = image(r.s, r.p, f >> 7 & 1, odd);
    if (!im) { errs.push(`slot ${r.i}: sprite &${h(r.s)} is not in the reference`); continue; } sprn++;
    for (let q = 0; q < hc; q++) { const row = im.rows[f & 0x40 ? dln + hc - 1 - q : dln + q], line = (py + q) & 8191; if (!row) continue;
      for (let c = c0; c < c0 + nc; c++) { const dc = (((((X0 - odd) >> 1) + c - x) % 2048 + 3072) % 2048) - 1024, dr = (((line >> 3) - top + 512) & 1023) - 512; if (dc < 0 || dc >= 56 || dr < 0 || dr >= rows) continue;
        const ra = at(dc, dr) + (line & 7); cover.set(ra, r.i); if (!row[c]) continue; if (!(ring[ra] & 0x80) !== BG8) { ring[ra] ^= row[c]; sprbytes++; } } } }
  if (RINGDIG) { const wb = [], gb = []; for (let dr = 0; dr < rows; dr++) for (let dc = 0; dc < 72; dc++) { const a = at(dc, dr); for (let l = 0; l < 8; l++) (dc < 56 ? wb : gb).push(raw[a + l] ^ (dc < 56 && BG8 ? 0xc0 : 0)); }
    fs.writeSync(RINGDIG, `${loop} ${x} ${y} ${crypto.createHash("sha1").update(Buffer.from(wb)).digest("hex").slice(0, 16)} ${crypto.createHash("sha1").update(Buffer.from(gb)).digest("hex").slice(0, 16)}\n`); }   // (section 50: the window's bytes, BG8's bit 3 flipped back, and the gap's)
  let nb = 0, ng = 0;
  for (let dr = 0; dr < rows; dr++) { for (let dc = 0; dc < 56; dc++) { const a = at(dc, dr); for (let l = 0; l < 8; l++) { const p = phys(ring[a + l]), line = ((8 * (top + dr) + l) % MH + MH) % MH, cx = ((2 * (x + dc)) % MW + MW) % MW;
      if (RECPIC && (dc < 1 || dc > 54 || ((8 * (top + dr) + l - y) & 8191) >= 128)) continue;
      if (!okpix(p[0], W[line * MW + cx]) || !okpix(p[1], W[line * MW + cx + 1])) { if (a + l === LEAK && raw[a + l] === 0 && ring[a + l] === 0) { leak0++; continue; } const k = cover.has(a + l) ? "under an object's image" : "not under any object's image"; kinds[k] = (kinds[k] || 0) + 1;
        if (nb++ < 3) errs.push(`cell ${dc},${dr} line ${l} (&${h(0x3000 + a + l)})${cover.has(a + l) ? ` (under slot ${cover.get(a + l)}'s image)` : ""}: ${h2(ring[a + l])} (on the screen ${h2(raw[a + l])}) want ${W[line * MW + cx]},${W[line * MW + cx + 1]}`); } } }
    for (let dc = 56; dc < 72; dc++) { const a = at(dc, dr); for (let l = 0; l < 8; l++) if (raw[a + l]) { if (ng++ < 2) errs.push(`gap cell ${dc},${dr} line ${l} (&${h(0x3000 + a + l)}): ${h2(raw[a + l])}`); } } }
  if (nb > 3) errs.push(`${nb} bytes wrong in all`); if (ng > 2) errs.push(`${ng} gap bytes not zero in all`);
  wrongbytes += nb; gapbytes += ng; if (ng) gappics++;
  if (errs.length && process.env.DUMPREC && !globalThis.dumped) { globalThis.dumped = 1; const nm = ["R_cl","R_wl","R_wh","R_hc","R_r0","R_n","R_cpl","R_cph","R_h","R_f","R_k","R_ct"]; const R0 = {};
    for (const n of nm) R0[n] = await hex(`romm ${SPB} ${h(SPV[n])} 20`); const db = await hex(`romm ${SPB} ${h(SPV.D_b)} 10`), dc = await hex(`romm ${SPB} ${h(SPV.D_c)} 10`);
    console.log(`DUMP window ${x},${y} w_x ${wx} w_y ${wy}`); for (let e = 0; e < 32; e++) if (R0.R_n[e]) console.log(`  rec ${e} (slot ${e >> 1}${(e & 1) === db[e >> 1] ? " drawn" : " pending"}${dc[e>>1] ? " queued" : ""}): ` + nm.map((n) => `${n} ${R0[n][e]}`).join(" "));
    for (const r of recs) console.log(`  obj ${r.i}: x ${r.x}.${r.xl} y ${r.y}.${r.yl} s ${r.s} p ${r.p} f ${r.f} col ${((r.x << 8 | r.xl) >> 5) & 255} line ${(r.y << 8 | r.yl) >> 3}`); }
  picn++; if (errs.length) { picbad++; if (shown++ < (+process.env.SHOWPIC || 12)) console.log(`loop ${loop}: picture (window ${x},${y}; ${recs.length} objects on it): ${errs.join("; ")}`); }
  // (wa) the water: the window's background (logical colour 0 in the ring) shows each line's colour (black, the surface's cyan, blue
  // below: harness-w/water.mjs) from the water levels in main memory (now, or as the loop before left them: the picture shown may be
  // a field older), line by line by majority (a sprite or particle moved since the picture was shown leaves some pixels otherwise); and
  // outside the window only what the water allows.  On every DISP-th picture, and every WATEREVERY-th one with water on the screen
  const Ws = [WLnow, WLprev].map((wl) => WA.expect(wl, x, y, BGX)); const wet = Ws.some((E) => E.cls !== 3); if (wet) waterseen++;
  if ((DISP && picn % DISP === 0) || (wet && waterseen % WATEREVERY === 0)) { const pf = `${TMP}/minpic-${tag}.ppm`; await cmd(`screen ${pf}`); const d = fs.readFileSync(pf), px = d.subarray(d.length - 1024 * 313 * 3);
    const col = (X, Y) => { const i = (Y * 1024 + X) * 3; return (px[i] ? 4 : 0) | (px[i + 1] ? 2 : 0) | (px[i + 2] ? 1 : 0); };
    const verdict = (E) => { let badl = 0, outs = 0;
      for (let l = 0; l < 128; l++) { let n0 = 0, ok = 0, z0 = 0, zok = 0; const line = y + l, dr = ((line >> 3) - top + 512 & 1023) - 512;
        const hist = {}; for (let q = 0; q < 112; q++) { const b = raw[at(q >> 1, dr) + (line & 7)], L = WA.logical(b)[q & 1], c = col(127 + 4 * q + 1, 30 + l);
          if (L === WA.bgl(E)) { n0++; hist[c] = (hist[c] || 0) + 1; if (c === WA.bg(E, l)) ok++; } else if (BG8 && L === 0) { z0++; if (c === 0) zok++; } }
        if (n0 >= 8 && 2 * ok < n0) { badl++; if (process.env.WDEBUG) console.log(`WDEBUG loop ${loop} line ${l}: background want ${WA.bg(E, l)}, ${ok} of ${n0} (u ${E.u} class ${E.cls} n ${E.n}; seen ${JSON.stringify(hist)})`); }   // (a wrong waterline makes every background pixel of a line wrong)
        if (z0 >= 8 && 2 * zok < z0) badl++; }   // (BG8: colour 0, the tiles' black that the original's water leaves black, is black on every line)
      for (let Y = 0; Y < 313; Y += 2) for (let X = 0; X < 1024; X += 4) if (!(Y >= 30 && Y < 158 && X >= 127 && X < 127 + 448)) { const c = col(X, Y); if (c && !WA.outside(E, X, Y, c)) { outs++; if (process.env.WDEBUG && outs <= 6) console.log(`WDEBUG outside X ${X} Y ${Y} c ${c} (u ${E.u} class ${E.cls})`); } }
      return { badl, outs }; };
    const v = Ws.map(verdict), good = v.findIndex((r) => !r.badl && !r.outs);
    if (wet) { const Ek = Ws[good < 0 ? 0 : good], kk = `u${Ek.u} class ${Ek.cls}${Ek.cls === 1 || Ek.cls === 2 ? " " + wpos(Ek, y) : ""}`; wcov[kk] = wcov[kk] || [0, 0]; wcov[kk][0]++; if (good < 0) wcov[kk][1]++;
      if (process.env.WSHOTS && wcov[kk][0] <= 2 && Ek.n >= 0) fs.copyFileSync(pf, `${process.env.WSHOTS}/w-u${Ek.u}-c${Ek.cls}-${wpos(Ek, y)}-n${Ek.n}-loop${loop}${good < 0 ? "-BAD" : ""}.ppm`); }   // (cy: the first two pictures of each kind kept)
    if (wet) { waterchk++; if (good < 0) { waterbad++; if (shown++ < 12) console.log(`loop ${loop}: water: ${JSON.stringify(v)} (classes ${Ws.map((E) => E.cls + "/" + E.n).join(", ")}; window ${x},${y})`); } else if (good === 1) waterprev++; }
    else if (good < 0) { dispbad++; if (shown++ < 12) console.log(`loop ${loop}: displayed picture: ${v[0].outs} lit samples outside the window, ${v[0].badl} lines' background wrong`); }
    if (DISP && picn % DISP === 0) dispn++; }
  if (false) { const pf = `${TMP}/minpic-${tag}.ppm`; await cmd(`screen ${pf}`); const d = fs.readFileSync(pf), px = d.subarray(d.length - 1024 * 313 * 3); let outside = 0;
    for (let Y = 0; Y < 313; Y += 2) for (let X = 0; X < 1024; X += 4) if (!(Y >= 30 && Y < 158 && X >= 127 && X < 127 + 448) && (px[(Y * 1024 + X) * 3] || px[(Y * 1024 + X) * 3 + 1] || px[(Y * 1024 + X) * 3 + 2])) outside++;
    dispn++; if (outside) { dispbad++; if (shown++ < 12) console.log(`loop ${loop}: displayed picture: ${outside} lit samples outside the window`); } }
};
// ---- the run
if (process.env.POKES && BOOTDISC && process.env.KEYOFF) {   // (pan, an experiment: POKES="a:n,a:n" (hex, game bank >= &8000, else main memory) put back from POKEFROM's save-bank.bin / save-main.bin at the restored game's first main_loop)
  await cmd(`bp ${h(P.main_loop)} ${GMB}`); const rp = await cmd("run 3000"); const sb = fs.readFileSync(`${process.env.POKEFROM}/save-bank.bin`), sm = fs.readFileSync(`${process.env.POKEFROM}/save-main.bin`);
  for (const q of process.env.POKES.split(",").filter(Boolean)) { const [a, n] = q.split(":").map((v) => parseInt(v, 16)); for (let i = 0; i < (n || 1); i++) { const x = a + i;
    if (x >= 0x8000) await cmd(`rput ${GMB} ${h(x)} ${h2(sb[x - 0x8000])}`); else { const f = `${TMP}/poke-${tag}.bin`; fs.writeFileSync(f, Buffer.from([sm[x]])); await cmd(`ram ${h(x)} ${f}`); } } }
  console.log(`pokes: at main_loop (${rp}): ${process.env.POKES}`); }
await cmd(`bp ${h(P.process_keys)} ${GMB}`); for (const q of keysetup(P, GMB)) await cmd(q);
// the oracle's trace starts some loops in (its harness's start): the game runs, keys untouched, to that loop
const POKE = (process.env.POKE || "").split(";").filter(Boolean).map((x) => { const [l, a, v] = x.trim().split(" "), [n, o] = a.split("+"); const b = n[0] === "&" ? parseInt(n.slice(1), 16) : P[n]; if (b === undefined) throw new Error(`POKE: no ${n}`); return [+l, b + +(o || 0), v]; });   // (POKE="LOOP SYMBOL[+N] HEX;...": the game's own bytes set at that loop's process_keys)
const KEYOFF = +(process.env.KEYOFF || 0); let contjust = false;   // (ui: a restored game: its first process_keys is the recording's loop KEYOFF: its keys from there, no run to the trace's first loop)
if (!KEYOFF) { const r0 = Buffer.alloc(REC); fs.readSync(T, r0, 0, REC, 0); const want = r0[0xc0];
  for (let k = 0; ; k++) { const r = await cmd("run 600"); if (!r.startsWith("@hit") || k > 300) { console.log(`the game did not reach the trace's first process_keys (${r}, ${k} loops): ${JSON.stringify(await regs())}`); process.exit(2); }
    if ((await hex("snap c0 1"))[0] === ((want - 1) & 255)) break; } }
else if (!BOOTDISC) { const r = await cmd("run 600"); if (!r.startsWith("@hit")) { console.log(`the restored game did not reach its first process_keys (${r})`); process.exit(2); } }   // (hot: a position started by its images (stage/hot/tools/mkpos.py): the loader runs first, then the watch on screen memory)
// XHITS=sym,sym...: more places counted (the sprite bank's symbols, or game:sym for the game bank's), printed at the end
const XH = (process.env.XHITS || "").split(",").filter(Boolean).map((n) => n.startsWith("game:") ? [n, P[n.slice(5)] + GMB * 65536] : [n, SPV[n] + SPB * 65536]); for (const q of XH) HITS.push(q);
// PLOG=prefix: every image the plotter draws (elkx plog at q_all, hot/plot.6502): prefix.log: sprite, palette, across, hot, byte columns, rows, up-down,
// in every class's rows, first line, class bound, world column, window column, the image's first byte column, alignment, width, rows of the image;
// prefix.loops.json: the count of images at each loop's process_keys (line numbers of the log)
const PLOG = process.env.PLOG; const plcount = [];
if (PLOG) await cmd(`plog ${PLOG}.log ${SPB} ${h(SPV.q_all)} ${["q_ks", "q_kp", "q_ka", "q_hot", "q_n", "q_hc", "q_ud", "q_in", "q_tb", "q_lb", "q_cl", "q_wx", "q_c0", "q_odd", "q_w", "q_h"].map((n) => `${h(SPV[n])}:1`).join(",")}`);
if (!(BOOTDISC && process.env.KEYOFF)) await cmd("wild 2f70 7fff 99");   // (ui: a restored game's first loop is run first: the loader's GO runs in screen memory) if (!process.env.WW) await cmd(`ww ${h(P.lw_tail)} ${h(P.low_end)}${P.lw_rx !== undefined ? ` ${h(P.lw_irq + 6)} ffff` : ""}`);   // (section 27: the stub's first two instructions keep X and Y in its exit's immediates, lw_rx and lw_ry: those two stores are its own; stores by any instruction from the one after them on are counted)
if (HITS.length) await cmd(`hits ${HITS.map(([, a]) => h(a)).join(" ")}`);   // (from the first loop compared; elkx hits: how often each is reached: the particles' units, by kind)   // (elkx lspan: the time from one PC to another, by the marked PCs passed between; printed at the end)
// STORM=n: a test of the particles under load: n requests a loop, of any kind, for up to eight particles each at random places of
// the window, written into the ring as the game's pq_push would (the game is stopped at process_keys: its own requests go on as well)
const STORM = +(process.env.STORM || 0); let stormed = 0; const Rn = (n) => Math.random() * n | 0;
const storm = async () => { for (let k = 0; k < STORM; k++) { const q = await hex("mem 2f70 2"), nh = (q[0] + 16) & 0x7f; if (nh === q[1]) return; const sv = await hex(`romm ${SPB} ${h(SPV.w_x)} 4`);
    const x = (((sv[0] | sv[1] << 8) << 5) + Rn(56 * 32)) & 0xffff, y = (((sv[2] | sv[3] << 8) << 3) + Rn(128 * 8)) & 0xffff, f = `${TMP}/minstorm-${tag}.bin`;
    fs.writeFileSync(f, Buffer.from([11 * Rn(11), 1 + Rn(8), x & 255, y & 255, x >> 8, y >> 8, Rn(256), Rn(256), Rn(256), Rn(256), Rn(256), Rn(256), Rn(256), Rn(32), Rn(32)])); await cmd(`ram ${h(0x2f80 + q[0])} ${f}`);
    fs.writeFileSync(f, Buffer.from([nh])); await cmd(`ram 2f70 ${f}`); fs.unlinkSync(f); stormed++; } };
// ---- (fx) the flash and the shudder (docs/minimal-port-plan.md section 51).  fxcheck: the last field's displayed picture against the
// ring as it is now, under the state that field's own register writes show (elkx io): the palette line's &FE09 (&DB: colour 8's red
// on, the flash) and the window's lead-in (the variant's &FE07 write on line 40: u, so whether the window stood a character right, the
// shudder).  Each window line's background (colour 8 in the ring) must show white above the water in a flash (black otherwise), the
// water's colours at and below it; colour 0 black on every line; nothing lit outside the window's box, moved 8 samples right in a
// shudder.  Returns { flash, q, badl, outs }.
const FXFLASH = process.env.FXFLASH ? process.env.FXFLASH.split(/\s+/).map(Number) : null, FXQUAKE = process.env.FXQUAKE ? process.env.FXQUAKE.split(/\s+/).map(Number) : null;
const FXSHOTS = process.env.FXSHOTS || null; let fxsupp = 0, fxfp = false, fxqp = false, fxseqmoved = 0, fxbadshot = 0, fxmoved = 0, fxn = 0, fxbad = 0, fxflash = 0, fxq = 0, fxseq = 0, fxseqbad = 0, fxshot = 0; const fxlog = [];
const ioparse = (io) => io.slice(3).trim().split(" ").filter(Boolean).map((q) => { const m = /^(\d+)\/(\d+)([WR])([0-9a-f]+)=([0-9a-f]+)$/.exec(q); return m && { v: +m[1], hh: +m[2], w: m[3] === "W", reg: parseInt(m[4], 16), val: parseInt(m[5], 16) }; }).filter(Boolean);
const fxcheck = async (why, moving = false, xshown = null, qkshown = null) => {   // (pan: xshown, the window's column as the field began: the one it showed)
  const pf = `${TMP}/fxpic-${tag}.ppm`; await cmd(`screen ${pf}`); const io = ioparse(await cmd("io"));
  const d = fs.readFileSync(pf), px = d.subarray(d.length - 1024 * 313 * 3); const col = (X, Y) => { const i = (Y * 1024 + X) * 3; return (px[i] ? 4 : 0) | (px[i + 1] ? 2 : 0) | (px[i + 2] ? 1 : 0); };
  if (process.env.FXDEBUG && fxn < 2) console.log('io', JSON.stringify(io.filter((a) => a.v >= 28 && a.v <= 31)));
  const p9 = io.find((a) => a.w && a.v === 29 && (a.reg & 15) === 9), flash = !!p9 && !(p9.val & 4);
  const l40 = io.filter((a) => a.w && a.v === 70 && (a.reg & 15) === 7 && a.hh < 580).map((a) => a.hh);   // (line 40 of the window, line 70: its variant's write, S + 23 + u us of the line before: h 16 u - 8 here; none when u = 0)
  const sv = await hex(`romm ${SPB} ${h(SPV.w_x)} 6`), x = sv[0] | sv[1] << 8, y = sv[2] | sv[3] << 8, pa0 = sv[4] | sv[5] << 8;
  { const pv = await hex(`romm ${PFB} ${h(P.PF_X)} 4`); if ((pv[0] | pv[1] << 8) !== x || (pv[2] | pv[3] << 8) !== y) moving = true; }
  const xs = xshown === null ? x : xshown; if (xs !== x) moving = true;   // (pan: a column step made after this field's window: it showed xs)   // (the sprite bank's view behind the playfield's: a step in hand)
  const WLn = await hex("mem 2f08 8"), ring = Buffer.from(await hex("mem 3000 5000")); let res = null;
  const qk = (await hex("mem 2f12 1"))[0], tgb = await hex(`snap ${h(P.lw_tg)} 4`), tgx = tgb[0] | tgb[1] << 8;
  for (const WL of [fxused, WLn, fxwl, fxwl2, WLnow, WLprev].filter(Boolean)) {   // (the levels now, or as they were before the field: the water may have moved a line meanwhile)
  const uof = (xx) => WA.expect(WL, xx, y, BGX).u; const uobs = l40.length ? Math.round((l40[0] + 8) / 16) : 0;
  // (pan, section 54: the shudder is a real column step: the lead-in is always the window's own (else q = -1: wrong), the frame never
  // moves, and q = 1 when the window stands one column left of the game's target with QK_R2 = &5A)
  // (eq, plan section 63: the shake: q = 1 when the window stands a unit move off the game's target (a column, or two lines), 0 on it)
  const tgy = tgb[2] | tgb[3] << 8, ddx = ((xs - tgx + 3072) % 2048) - 1024, ddy = ((y - tgy + 12288) % 8192) - 4096;
  const q = uobs !== uof(xs) ? -1 : ((Math.abs(ddx) === 1 && ddy === 0) || (ddx === 0 && Math.abs(ddy) === 2)) ? 1 : 0;
  const E = WA.expect(WL, x, y, BGX);
  const bgx = (l) => (flash && (E.cls === 3 || (E.cls === 2 && l < E.n)) ? 7 : WA.bg(E, l));
  const top = y >> 3, at = (dc, dr) => ((pa0 - 0x3000 + 8 * dc + 576 * dr) % 0x5000 + 0x5000) % 0x5000, X0 = 127;
  let badl = 0, outs = 0;
  for (let l = 0; l < 128; l++) { let n0 = 0, ok = 0, z0 = 0, zok = 0; const line = y + l, dr = ((line >> 3) - top + 512 & 1023) - 512;
    for (let k = 0; k < 112; k++) { const b = ring[at(k >> 1, dr) + (line & 7)], L = WA.logical(b)[k & 1], c = col(X0 + 4 * k + 1, 30 + l);
      if (L === WA.bgl(E)) { n0++; if (c === bgx(l)) ok++; } else if (L === 0) { z0++; if (c === 0) zok++; } }
    if (n0 >= 8 && 2 * ok < n0) { badl++; if (process.env.FXWHY) console.log(`FXWHY ${why}: WL ${Buffer.from(WL).toString("hex")} y ${y} x ${x} cls ${E.cls} n ${E.n} u ${E.u} line ${l}: background want ${bgx(l)}, seen ${ok}/${n0}; first seen ${col(X0 + 1, 30 + l)}`); }
    if (z0 >= 8 && 2 * zok < z0) badl++; }
  for (let Y = 0; Y < 313; Y += 2) for (let X = 0; X < 1024; X += 4) if (!(Y >= 30 && Y < 158 && X >= X0 && X < X0 + 448)) { if (col(X, Y)) outs++; }
  const r = { badl, outs, E, uobs, uof, q }; if (!res || badl + outs < res.badl + res.outs) res = r; }
  const { badl, outs, E, uobs, uof, q } = res;
  if (moving) return { flash, q, badl, outs, vis: E.cls === 3 || (E.cls === 2 && (E.u >= 2 || E.bg8 === 2)) };
  fxn++; if (flash) fxflash++; if (q === 1) fxq++; const bad = q < 0 || badl > 0 || outs > 0; if (bad) { fxbad++; if (fxlog.length < +(process.env.FXLOGN || 12)) fxlog.push(`${why}: flash ${flash} q ${q} (u seen ${uobs}, for x ${uof(x)}, x-1 ${uof(x - 1)}) lines wrong ${badl}, lit outside ${outs} (class ${E.cls}/${E.n}; window ${x},${y})`); }
  if (FXSHOTS && bad && fxbadshot < 6) fs.copyFileSync(pf, `${FXSHOTS}/bad-${fxbadshot++}-${why.replace(/\W+/g, "_")}-q${q}-x${x}.ppm`);
  if (FXSHOTS && (flash || q === 1) && fxshot < 6) fs.copyFileSync(pf, `${FXSHOTS}/fx-${fxshot++}-${flash ? "flash" : ""}${q === 1 ? "shudder" : ""}-${why.replace(/\W+/g, "_")}.ppm`);
  return { flash, q, badl, outs, vis: E.cls === 3 || (E.cls === 2 && (E.u >= 2 || E.bg8 === 2)) };
};
let fxwl = null, fxwl2 = null, fxused = null; const PFS = Object.fromEntries([...fs.readFileSync(PFSYMF, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
const fxfld = async () => { fxwl2 = fxwl; fxwl = await hex("mem 2f08 8");
  if (PFS.pw_sl !== undefined) { const l = (await hex(`romm ${PFB} ${h(PFS.pw_sl)} 1`))[0], hh = (await hex(`romm ${PFB} ${h(PFS.pw_sh)} 1`))[0]; fxused = Buffer.from([l, l, l, l, hh, hh, hh, hh]); }   // (pan: the level the coming field shows, as the long slot took it: tile/water.6502 pw_sl/pw_sh, all four ranges)
  await cmd("fields 1"); };
const ramw = async (a, bytes) => { const f = `${TMP}/fxram-${tag}.bin`; fs.writeFileSync(f, Buffer.from(bytes)); await cmd(`ram ${h(a)} ${f}`); };
const wmove = []; let lastpic = -1e9; const lag = { n: 0, still: 0, mx: 0, my: 0, sx: 0, sy: 0, hx: {}, hy: {} };
const lagsum = (pv, tg) => { let dx = ((tg[0] | tg[1] << 8) - (pv[0] | pv[1] << 8) + 3072) % 2048 - 1024, dy = ((tg[2] | tg[3] << 8) - (pv[2] | pv[3] << 8) + 12288) % 8192 - 4096; dx = Math.abs(dx); dy = Math.abs(dy);
  lag.n++; if (!dx && !dy) lag.still++; lag.mx = Math.max(lag.mx, dx); lag.my = Math.max(lag.my, dy); lag.sx += dx; lag.sy += dy; const bx = dx > 16 ? ">16" : dx > 8 ? "9-16" : dx > 4 ? "5-8" : dx > 0 ? "1-4" : "0", by = dy > 64 ? ">64" : dy > 32 ? "33-64" : dy > 16 ? "17-32" : dy > 0 ? "2-16" : "0"; lag.hx[bx] = (lag.hx[bx] || 0) + 1; lag.hy[by] = (lag.hy[by] || 0) + 1; };
// (eq, plan section 63) the shake's protocol (FXQUAKE's DIRECT): with the game's target still, the game's flag as a shuddering loop
// writes it (QK_EQ = &80, lw_nq) at fields 0, 3, 6 and 9 (four loops' fresh offsets), then as a quiet loop (QK_EQ = 0, lw_nq raised) at
// field 12, to field 19.  Each field: the window off the game's target by at most a unit move; no vertical step by the tail (pf_tv 0:
// the target still, so any move is the shake's); every picture right (fxcheck); and from field 12 on back on the target within EQBACK
// (4) fields, and staying.  Counted: sequences, those that shook, fields off, the fields the window took to come back
let eqseq = 0, eqbad = 0, eqshook = 0, eqoff = 0, eqtv = 0, eqback = {}, eqmoves = 0; const eqlog = [];
const gtgt = async () => (await hex(`snap ${h(P.lw_tg)} 4`)).toString("hex") + (await hex(`romm ${PFB} ${h(PFS.pf_ng)} 4`)).toString("hex");   // (the game's target: as gfx_sync last worked it out, and as the playfield was last given it)
const eqproto = async () => {
  if ((await hex(`romm ${GMB} ${h(P.earthquake_triggered)} 1`))[0] & 0x80) { fxqp = false; return false; }   // (not over the game's own earthquake: it writes the flag itself)
  const t0 = (await hex(`snap ${h(P.lw_tg)} 4`)).toString("hex"), w0 = (await hex(`romm ${PFB} ${h(P.PF_X)} 4`)).toString("hex"), g0 = await gtgt(); if (t0 !== w0 || g0 !== t0 + t0) { fxseqmoved++; return false; }
  const tg = Buffer.from(t0, "hex"), tgx = tg[0] | tg[1] << 8, tgy = tg[2] | tg[3] << 8; const pat = []; let still = true, bad = false, back = -1, tv = 0, prev = w0;
  for (let k = 0; k < 20; k++) {
    if (k < 12 && k % 3 === 0) { await ramw(0x2f12, [0x80]); await ramw(P.lw_nq, [0x80]); }
    if (k === 12) { await ramw(0x2f12, [0]); const nq = (await hex(`mem ${h(P.lw_nq)} 1`))[0]; await ramw(P.lw_nq, [(nq + 1) & 255]); }
    const xk = (await hex(`romm ${PFB} ${h(P.PF_X)} 2`)).readUInt16LE(0); await fxfld();
    if (await gtgt() !== g0) { still = false; break; }
    const pv = await hex(`romm ${PFB} ${h(P.PF_X)} 4`), x = pv[0] | pv[1] << 8, y = pv[2] | pv[3] << 8, dx = ((x - tgx + 3072) % 2048) - 1024, dy = ((y - tgy + 12288) % 8192) - 4096;
    const ptv = (await hex(`romm ${PFB} ${h(PFS.pf_tv)} 1`))[0]; if (ptv) tv++;
    const mv = pv.toString("hex") !== prev; if (mv) eqmoves++; prev = pv.toString("hex");
    const unit = (dx === 0 && dy === 0) ? "0" : (Math.abs(dx) === 1 && dy === 0) ? (dx > 0 ? "R" : "L") : (dx === 0 && Math.abs(dy) === 2) ? (dy > 0 ? "D" : "U") : "X"; pat.push(ptv ? unit.toLowerCase() : unit);
    if (unit === "X") { bad = true; if (process.env.EQDBG) { const em = (await hex(`romm ${PFB} ${h(PFS.eq_m)} 1`))[0], pt = await hex(`romm ${PFB} ${h(PFS.pf_tgx)} 4`), ng = await hex(`romm ${PFB} ${h(PFS.pf_ng)} 6`); console.log(`EQDBG loop ${loop} k ${k}: dx ${dx} dy ${dy} eq_m ${em} pf_tg ${pt.toString("hex")} pf_ng ${ng.toString("hex")} lw_tg ${t0}`); } } if (k < 12 && unit !== "0") eqoff++;
    const fb0 = fxbad; await fxcheck(`loop ${loop} shake field ${k}`, mv, xk, null); if (fxbad > fb0) bad = true;   // (a picture wrong: as fxcheck counts it, in a field with the window still)   // (a step in this field's slot: the picture is checked only in still fields, as everywhere: the L job draws a step's new cells after the window)
    if (k >= 12 && unit === "0" && back < 0) back = k - 12; if (k >= 12 && unit !== "0" && back >= 0) bad = true; }
  if (!still) { fxseqmoved++; await ramw(0x2f12, [0]); return true; }
  fxqp = false; eqseq++; if (pat.slice(0, 12).some((u) => u !== "0")) eqshook++; if (tv) { eqtv += tv; bad = true; }
  if (back < 0 || back > +(process.env.EQBACK || 4)) bad = true; eqback[back] = (eqback[back] || 0) + 1;
  if (bad) { eqbad++; if (eqlog.length < 12) eqlog.push(`loop ${loop}: the shake's fields ${pat.join("")} (tail vertical steps ${tv}, back after ${back})`); }
  if (process.env.EQEVERY) { eqnext = loop + +process.env.EQEVERY; } return true; };
let eqnext = -1;
let realbad = 0, rfirst = null; let bad = 0, fields = 0, loop = 0, first = null, same = 0, crashed = false, pfirst = null, pdiff = 0, psq = 0; const t0 = Date.now(); const ignseen = new Map(); const rec = Buffer.alloc(REC); let f0 = null, l0 = 0;
for (; loop < N; loop++) {
  let pf = 0;
  if (PIC) {   // the picture, here at process_keys, when the window has been at its target for two loops
    const pv = await hex(`romm ${PFB} ${h(P.PF_X)} 4`), tg = await hex(`snap ${h(P.lw_tg)} 4`), key = pv.toString("hex");
    if (FXQUAKE && PFS.eq_m !== undefined) { const em = (await hex(`romm ${PFB} ${h(PFS.eq_m)} 1`))[0], mx = [0, 1, -1, 0, 0][em] || 0, my = [0, 0, 0, 2, -2][em] || 0; const tx = ((tg[0] | tg[1] << 8) + mx) & 2047, ty = ((tg[2] | tg[3] << 8) + my) & 8191; tg[0] = tx & 255; tg[1] = tx >> 8; tg[2] = ty & 255; tg[3] = ty >> 8; } wmove.push(key); if (wmove.length > 3) wmove.shift(); lagsum(pv, tg);   // (pan, section 54: the shudder: the window's target is the game's less one)
    if (PVIS) { if (!IW) { IW = await hex(`romm ${GMB} ${h(P.sprite_width_lookup)} 7d`); IH = await hex(`romm ${GMB} ${h(P.sprite_height_lookup)} 7d`); }
      const o = await hex(`snapr ${h(P.object_stack_sprite)} ${h(P.object_stack_vel_y + 1 - P.object_stack_sprite)}`), so = await hex(`snapr ${h(P.scroll_offset_x)} 3`), ld = await hex(`snapr ${h(P.L161C)} 3`);
      const g = (n) => o[P["object_stack_" + n] - P.object_stack_sprite], s = g("sprite"), sb = (v) => v > 127 ? v - 256 : v;
      fs.writeSync(PVIS, `${loop} ${(g("x") << 8 | g("x_low")) >> 4} ${(g("y") << 8 | g("y_low")) >> 3} ${(IW[s] >> 4) + 1} ${(IH[s] >> 3) + 1} ${pv[0] | pv[1] << 8} ${pv[2] | pv[3] << 8} ${tg[0] | tg[1] << 8} ${tg[2] | tg[3] << 8} ${sb(so[0])} ${sb(so[2])} ${sb(g("vel_x"))} ${sb(g("vel_y"))} ${sb(ld[0])} ${sb(ld[2])} ${g("flags")} ${s}\n`); }
    if (process.env.RECPIC ? PIC > 0 : (wmove.length === 3 && wmove[0] === key && wmove[1] === key && tg.toString("hex") === key && loop - lastpic >= PIC)) {
      // (section 25, the deferred drawing: the check waits until the sprite bank has no work in hand: no wanted row dirty or being
      // written, no slot to check after a region change; the loops it waited are counted)
      let busy = false;
      if (SPV.D_c !== undefined) { const dc = await hex(`romm ${SPB} ${h(SPV.D_c)} 10`); busy = dc.some((v) => v !== 0); }   // (s46: a slot queued, not yet drawn)
      if (!busy && SPV.jq_n !== undefined) { const jn = await hex(`romm ${SPB} ${h(SPV.jq_n)} 1`); if (jn[0]) { busy = true; globalThis.jobwait = (globalThis.jobwait || 0) + 1; } }   // (fj, plan section 72: line-loop jobs queued for the next long slot)
      else if (SPV.R_pub !== undefined) { const NA = (SPV.R_hot - SPV.R_v) >> 1, pb = await hex(`romm ${SPB} ${h(SPV.R_pub)} ${h(2 * NA)}`), dn = await hex(`romm ${SPB} ${h(SPV.R_dn)} ${h(2 * NA)}`), el = (await hex(`romm ${SPB} ${h(SPV.ex_last)} 1`))[0];
        busy = false; for (let a = 0; a < NA; a++) if (pb[2 * a] && pb[2 * a] !== dn[2 * a] && pb[2 * a] !== el) busy = true; }   // (s44: an op published and not yet drawn, in area 0 or the ring)
      else if (SPV.dr_wr !== undefined) { const q = await hex(`romm ${SPB} ${h(SPV.dr_wr)} 1`); busy = q[0] !== 0; }
      else if (SPV.rg_ck !== undefined) { const wr = await hex("snap 2b80 100"), rc = await hex(`romm ${SPB} ${h(SPV.rg_ck)} 2`);
        busy = rc[0] !== 0 || rc[1] !== 0; for (let k = 0; k < 16; k++) if ((wr[16 * k] & 1) || wr[16 * k + 15]) busy = true; }
      if (!busy) { const sv = await hex(`romm ${SPB} ${h(SPV.w_x)} 4`); if (sv.toString("hex") !== key) { busy = true; globalThis.stepwait = (globalThis.stepwait || 0) + 1; } }   // (pan: a column step in hand, the sprite bank's view behind the playfield's: the earthquake's steps out and back can leave the window where it was three loops running)
      if (busy) picwait++; else { lastpic = loop; await picture(loop, pv[0] | pv[1] << 8, pv[2] | pv[3] << 8); } } }
  if (process.env.RECCHK && loop >= +(process.env.RECFROM || 0)) {   // (clip, debugging: every loop, the window's interior against the map and every drawn hot record, from the sprite bank's own records)
    const sv = await hex(`romm ${SPB} ${h(SPV.w_x)} 6`), wx = sv[0] | sv[1] << 8, wy = sv[2] | sv[3] << 8, pa0 = sv[4] | sv[5] << 8;
    const nm = ["R_cl","R_wl","R_wh","R_hc","R_r0","R_n","R_cpl","R_cph","R_h","R_f"]; const RR = {}; for (const n of nm) RR[n] = await hex(`romm ${SPB} ${h(SPV[n])} 20`);
    const db = await hex(`romm ${SPB} ${h(SPV.D_b)} 10`), dc = await hex(`romm ${SPB} ${h(SPV.D_c)} 10`), cl = await hex(`romm ${SPB} ${h(SPV.cl_x)} 2`);
    const ring = Buffer.from(await hex("snap 3000 5000")); const top = wy >> 3; const at = (dc_, dr) => ((pa0 - 0x3000 + 8 * dc_ + 576 * dr) % 0x5000 + 0x5000) % 0x5000;
    const img = await hex(`romm ${SPB} 8000 4000`); const own = new Map(); let skip = (await hex(`romm ${SPB} ${h(SPV.jq_n)} 1`))[0] !== 0; { const pv = await hex(`romm ${PFB} ${h(P.PF_X)} 4`); globalThis.stepin = (pv[0] | pv[1] << 8) !== wx || (pv[2] | pv[3] << 8) !== wy; } if (skip) globalThis.recskip = (globalThis.recskip || 0) + 1; const mask = new Set(), rects = []; const dis = SPV.rm_dis === undefined ? 0 : (await hex(`romm ${SPB} ${h(SPV.rm_dis)} 1`))[0]; const pts = [];
    { const pc = await hex(`romm ${SPV.pa_lo !== undefined ? 7 : SPB} ${h(SPV.kp_c)} 100`); for (let k = 0; k < 32; k++) { const pa = pc[8 * k] | pc[8 * k + 1] << 8, m = pc[8 * k + 2]; if (m && pa >= 0x3000 && pa < 0x8000) { ring[pa - 0x3000] ^= m; pts.push(pa - 0x3000); } } }
    for (let k = 0; k < 16; k++) { const e = 2 * k + db[k]; if (!RR.R_n[e]) continue; if (dc[k]) { skip = true; continue; }
      { const c = RR.R_cl[e], l = RR.R_wl[e] | RR.R_wh[e] << 8; rects.push([k, ((c - (wx & 255) + 128) & 255) - 128, ((l - wy + 4096) & 8191) - 4096, RR.R_n[e], RR.R_hc[e]]); }
      if (!(RR.R_f[e] & 0x80)) { for (let j = 0; j < RR.R_n[e]; j++) for (let q = 0; q < RR.R_hc[e]; q++) { const dcol = (RR.R_cl[e] + j - (wx & 255)) & 255, line = ((RR.R_wl[e] | RR.R_wh[e] << 8) + q) & 8191; mask.add(at(dcol, ((line >> 3) - top + 512 & 1023) - 512) + (line & 7)); } continue; }
      const c0 = RR.R_cl[e], l0 = RR.R_wl[e] | RR.R_wh[e] << 8, n = RR.R_n[e], hc = RR.R_hc[e], h_ = RR.R_h[e], cp = (RR.R_cpl[e] | RR.R_cph[e] << 8) - 0x8000, ud = RR.R_f[e] & 0x40, r0 = RR.R_r0[e];
      for (let j = 0; j < n; j++) { const dcol = ((c0 + j - (wx & 255)) & 255); if (dcol < 1 || dcol > 54) continue;
        for (let q = 0; q < hc; q++) { const line = (l0 + q) & 8191, dl = (line - wy) & 8191; if (dl >= 128) continue; const row = ud ? r0 - q : r0 + q; const b = img[cp + j * h_ + row];
          const ra = at(dcol, ((line >> 3) - top + 512 & 1023) - 512) + (line & 7); if (!b) continue; if (!(ring[ra] & 0x80) !== BG8) { ring[ra] ^= b; own.set(ra, k); } } } }
    if (!skip) { let nb = 0; const ex = [];
      for (let dr = 0; dr < 17; dr++) for (let dcol = 1; dcol <= 54; dcol++) { const a = at(dcol, dr); for (let l = 0; l < 8; l++) { const line = 8 * (top + dr) + l, dl = (line - wy) & 8191; if (dl >= 128 || (globalThis.stepin && (dl < 4 || dl >= 124 || dcol < 2 || dcol > 53))) continue;
        if (mask.has(a + l)) continue; if (a + l === LEAK && ring[a + l] === 0) continue; const p = phys(ring[a + l]), cx = ((2 * (wx + dcol)) % MW + MW) % MW, ln = ((line % MH) + MH) % MH;
        if (!okpix(p[0], W[ln * MW + cx]) || !okpix(p[1], W[ln * MW + cx + 1])) { nb++; if (ex.length < 4) ex.push(`col ${dcol} line ${dl} ${own.has(a + l) ? "slot " + own.get(a + l) : "no record"}`); } } }
      if (nb) { recbadn = (globalThis.recbadn || 0) + 1; globalThis.recbadn = recbadn; if (recbadn <= +(process.env.RECSHOW || 10)) console.log(`loop ${loop}: RECCHK window ${wx},${wy} cl ${cl[0]},${cl[1]}: ${nb} bytes wrong: ${ex.join("; ")}`); }
      globalThis.recn = (globalThis.recn || 0) + 1;
      const C = globalThis.rc = globalThis.rc || { pictures: 0, wrong: 0, moved: 0, movedwrong: 0, movedobject: 0, movedsheet: 0, movedparticle: 0, movedwater: 0 }; C.pictures++; if (nb) C.wrong++; const M = rects.find((q) => q[0] === 0);
      if (M && dis) { C.moved++; if (globalThis.stepin) C.movedstep = (C.movedstep || 0) + 1; if (nb) C.movedwrong++; if (rects.some((q) => q[0] && q[1] < M[1] + M[3] && M[1] < q[1] + q[3] && q[2] < M[2] + M[4] && M[2] < q[2] + q[4])) C.movedobject++; const a0 = new Set(); for (let j = 0; j < M[3]; j++) for (let q = 0; q < M[4]; q++) { const line = wy + M[2] + q; a0.add(at(M[1] + j, (line >> 3) - top) + (line & 7)); } if ([...a0].some((a) => mask.has(a))) C.movedsheet++; if (pts.some((a) => a0.has(a))) C.movedparticle++;
        const lv = await hex(`romm ${GMB} ${h(P.water_level_low_by_x_range)} c`); if ([0, 1, 2, 3].some((i) => { const w = (lv[i] | lv[4 + i] << 8) >> 3, d = wy + M[2]; return w < d + M[4]; })) C.movedwater++; } } }
  if (WATERAT && loop >= WATERAT[0] && (loop - WATERAT[0]) % WATERAT[1] === 0) {   // (wa, a test: WATERAT="FROM EVERY DY": every EVERY loops the four ranges' water levels, and the levels they seek, put DY lines below the window's top: water on the screen; the game is no longer the recording's)
    const dys = WATERAT[2] === "sweep" ? null : String(WATERAT[2]).split(",").map(Number), dy = dys ? dys[watern % dys.length] : -2 + (29 * watern) % 134; watern++;
    const pv = await hex(`romm ${PFB} ${h(P.PF_X)} 4`), wy = pv[2] | pv[3] << 8, lv = ((wy + dy) * 8 + 4) & 0xffff;
    await cmd(`rput ${GMB} ${h(P.water_level_low_by_x_range)} ${h2(lv & 255).repeat(4)}${h2(lv >> 8).repeat(4)}${h2(lv >> 8).repeat(4)}`); }
  // (fx, tests.  FXFLASH="FROM EVERY [GAME]": at those loops (or the next with the window still), the protocol: FL_W = 16 written here
  // (the foreground, after this field's stub), then four fields, each picture checked: the flash in the third alone (the next stub takes it,
  // the field after shows it, the stub after that clears it); with GAME, then the game's own flash: its counter (&2A) set to &0B, as a
  // coronium explosion does.  FXQUAKE="FROM [DIRECT]": at DIRECT (or the next loop with the window still) the protocol: QK_R2 = &5A, four
  // fields checked (the shudder from the third), then &5B; at FROM the game's own earthquake: earthquake_triggered = &80, as the maggot
  // machine's destruction does)
  if (FXFLASH && loop >= FXFLASH[0] && (loop - FXFLASH[0]) % FXFLASH[1] === 0) fxfp = true;
  if (FXQUAKE && FXQUAKE[1] && (loop === FXQUAKE[1] || loop === eqnext)) fxqp = true;
  let eqran = false; if (fxqp) eqran = await eqproto();   // (eq: its fields leave the foreground away from process_keys: no flash protocol in the same loop)
  for (const kind of ["flash"]) { if (eqran) continue; if (kind === "flash" ? !fxfp : !fxqp) continue;
    const w0 = (await hex(`romm ${PFB} ${h(P.PF_X)} 4`)).toString("hex"), t0 = (await hex(`snap ${h(P.lw_tg)} 4`)).toString("hex"); if (kind === "flash") await ramw(0x2f11, [16]); else { await ramw(0x2f12, [0x5a]); await ramw(P.lw_nq, [2]); }
    const pat = []; let still = kind === "flash" || w0 === t0, vis = true; const NF = kind === "flash" ? 4 : 7;
    for (let k = 0; k < NF; k++) { if (kind === "shudder" && k === 4) { await ramw(0x2f12, [0x5b]); await ramw(P.lw_nq, [2]); }
      const xk = (await hex(`romm ${PFB} ${h(P.PF_X)} 2`)).readUInt16LE(0), qkk = 0x5a; await fxfld(); const wk = (await hex(`romm ${PFB} ${h(P.PF_X)} 4`)).toString("hex"); if (kind === "flash" ? wk !== w0 : (await hex(`snap ${h(P.lw_tg)} 4`)).toString("hex") !== t0) still = false;
      const r = await fxcheck(`loop ${loop} ${kind} field ${k}`, !still, kind === "shudder" ? xk : null, kind === "shudder" ? qkk : null); if (process.env.FXSHOTALL && FXSHOTS) fs.copyFileSync(`${TMP}/fxpic-${tag}.ppm`, `${FXSHOTS}/seq-${loop}-${kind}-${k}.ppm`); pat.push(kind === "flash" ? (r.flash ? 1 : 0) : r.q); if (k === 2) vis = r.vis; }
    if (!still) { fxseqmoved++; continue; }   // (the window moved: tried again at the next loop)
    if (kind === "flash") { fxfp = false; if (FXFLASH[2]) await ramw(0x2a, [0x0b]); } else fxqp = false;
    fxseq++; const want = kind === "flash" ? (vis ? "0010" : "0000") : (process.env.QWANT || "0011100"); if (kind === "flash" && !vis) fxsupp++; if (pat.join("") !== want && !(kind === "shudder" && !process.env.QWANT && /^0(0|1)11(1|0)00$/.test(pat.join("")) && pat[1] <= pat[2] && pat[4] >= pat[5])) { fxseqbad++; fxlog.unshift(`loop ${loop}: the ${kind}'s fields ${pat.join("")}, not ${want}`); } }   // (pan: the shudder shows one or two fields after QK_R2's write, by whether the write came before or after that field's tail; and goes the same way)
  if (FXQUAKE && loop === FXQUAKE[0]) await cmd(`rput ${GMB} ${h(P.earthquake_triggered)} 80`);
  if (process.env.QSHOT) { const [ql, qn, qd] = process.env.QSHOT.split(/\s+/); if (loop === +ql) { fs.mkdirSync(qd, { recursive: true });   // (eq, the video: QSHOT="LOOP FIELDS DIR": FIELDS fields from LOOP on, each one's picture and the window's place and offset)
    const lg = []; for (let k = 0; k < +qn; k++) { await cmd("fields 1"); await cmd(`screen ${qd}/p-${String(k).padStart(4, "0")}.ppm`); const pv = await hex(`romm ${PFB} ${h(P.PF_X)} 4`), tg = await hex(`romm ${PFB} ${h(PFS.pf_ng)} 4`), em = PFS.eq_m !== undefined ? (await hex(`romm ${PFB} ${h(PFS.eq_m)} 1`))[0] : 0; lg.push(`${k} ${pv.toString("hex")} ${tg.toString("hex")} ${em} ${(await hex("mem 2f12 1"))[0].toString(16)}`); }
    fs.writeFileSync(`${qd}/log.txt`, lg.join("\n") + "\n"); } }
  if ((FXFLASH || FXQUAKE) && DISP && loop % DISP === 0) {   // (a field run here, then the next checked if the window stood still across both: the picture's
    const w0 = (await hex(`romm ${PFB} ${h(P.PF_X)} 4`)).toString("hex"); await fxfld(); const w1 = (await hex(`romm ${PFB} ${h(P.PF_X)} 4`)).toString("hex");   // window is the ring's as it is)
    await fxfld(); const w2 = (await hex(`romm ${PFB} ${h(P.PF_X)} 4`)).toString("hex"); if (w0 === w1 && w1 === w2) await fxcheck(`loop ${loop}`); else fxmoved++; }
  WLprev = WLnow; WLnow = await hex("mem 2f08 8");   // (wa: the water levels as this loop starts: the picture's check, above, ran before it with the last loop's)
  if (process.env.WW && loop === +(process.env.WWFROM || 0)) await cmd(`ww ${process.env.WW}`);   // (debugging: WW="lo hi": the stores into that screen memory from WWFROM on; listed at loop WWAT, where the run ends)
  if (process.env.WW && loop === +process.env.WWAT) { ep.stdin.write("wwlog\n"); for (;;) { const l = await new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); console.log(l); if (l.startsWith("@ok")) break; } break; }
  if (PLOG) { const q = await hex(`romm ${SPB} ${h(SPV.q_puts)} 3`); plcount.push(q[0] | q[1] << 8 | q[2] << 16); }
  { let kr = K.subarray(39 * (loop + KEYOFF), 39 * (loop + KEYOFF) + 39); if (FORCEPAN) { kr = Buffer.from(kr); kr.fill(0, 15, 19); await cmd(`rput ${GMB} ${h(P.scroll_offset_x)} ${h2(FORCEPAN[0] & 255)}`); await cmd(`rput ${GMB} ${h(P.scroll_offset_y)} ${h2(FORCEPAN[1] & 255)}`); }
    for (const q of keycmds(P, GMB, kr)) await cmd(q); }
  for (const [l, a, v] of POKE) if (l === loop) await cmd(a < 0x8000 ? `put ${h(a)} ${v}` : `rput ${GMB} ${h(a)} ${v}`);   // (POKE: bench/h's own, gate/camera.sh)   // (the loop's recorded keys, by the build's kind: gate/h/keys.mjs; FORCEPAN: the pan held, the cursor keys not given)
  if (STORM) await storm();
  if (process.env.PCPROF0 && loop === +(process.env.PCPROF0AT || 3)) await cmd(`pcprof ${process.env.PCPROF0}`);   // (hot: the profile so far, to be taken off the end's: the start's redraw left out)
  const r = await cmd("run 3000");
  if ((BOOTDISC && process.env.KEYOFF && loop === 0) || contjust) { await cmd("wild 2f70 7fff 99"); contjust = false; }
  { const g = await regs(); if (!r.startsWith("@hit") || (g.pc >= 0x2f70 && g.pc < 0x8000)) { console.log(`loop ${loop}: the game did not reach process_keys (${r}): pc ${h(g.pc)} slot ${g.slot}${g.pc >= 0x2f70 && g.pc < 0x8000 ? ": RUNNING IN THE SCREEN'S MEMORY" : ""}`); crashed = true; break; } }
  fields += pf + +r.slice(5); if (FOUT) { const fb = Buffer.alloc(2); fb.writeUInt16LE(Math.min(65535, pf + +r.slice(5))); fs.writeSync(FOUT, fb); }   // (hot: FIELDSOUT, each loop's fields)
  if (loop === 100) { f0 = fields; l0 = loop; }
  const z = await hex("snap 0 e0"), t = await hex(`snapr ${h(P.game_time + 1)} 379`);
  if (tout) { fs.writeSync(tout, z); fs.writeSync(tout, t); }
  if (GTOUT) fs.writeSync(GTOUT, await hex(`snapr ${h(P.game_time)} 4`));   // (fx: the game clock, game_time's four bytes, a loop: gate/h/tracecmp.mjs GTA/GTB)
  if (process.env.SAVEAT && loop === +process.env.SAVEAT) {   // (ui: SAVEAT=L SAVENAME=N: SHIFT+f9's effect at loop L (f9_arm's patch: the next loop's boundary leaves for the Supervisor), then its F5)
    const f = `${TMP}/minf9-${tag}.bin`; fs.writeFileSync(f, Buffer.from([P.f9_save & 255, P.f9_save >> 8])); await cmd(`rom ${GMB} ${h(P.main_loop + 1 - 0x8000)} ${f}`); fs.unlinkSync(f);
    await cmd("bp 0 99"); await cmd(`bp ${h(P.f9_save)} 99`); const r9 = await cmd("run 3000"); { const z9 = await hex("snap 0 e0"), b9 = await hex(`romm ${GMB} ${h(P.background_strip_cache_sprite)} 383`); fs.writeFileSync(`${TMP}/save-state.bin`, Buffer.concat([b9, z9])); if (process.env.SAVEDUMP) { fs.writeFileSync(`${TMP}/save-bank.bin`, await hex(`romm ${GMB} 8000 4000`)); fs.writeFileSync(`${TMP}/save-main.bin`, await hex("snap 0 8000")); } }   // (the game's state at the save: the block and zero page, for tests/posmatch.py)
    const rng = process.env.TN ? await cmd("tnrng") : ""; if (process.env.TN) await cmd("tnoff");   // (the Supervisor and the filing system in real time)
    console.log(`save: f9_save reached (${r9}); TN sequence there: ${rng}`); await cmd("bp 0 99");
    await cmd("boot 12"); await cmd(`screen ${TMP}/save-menu.ppm`); await typekeys("5", 2); await typekeys(`${process.env.SAVENAME || "POS"}\\n`, 2); await cmd(`screen ${TMP}/save-drive.ppm`); await typekeys("\\n", 8);
    await cmd(`screen ${TMP}/save-done.ppm`); console.log(`save: ${process.env.SAVENAME || "POS"} saved; the trace's last record is loop ${loop}`);
    if (!process.env.CONTINUE) { await cmd("quit"); if (tout) fs.closeSync(tout); process.exit(0); }
    // (CONTINUE=1: the Supervisor's F0 straight after the save: the game goes on from the saved position, the TN sequence as it was at the save)
    await cmd("wild 0 0 99"); if (process.env.TN) { const [sd, pr] = process.env.TN.split(/\s+/); await cmd(`tn ${sd} ${pr} ${h(P.min_start)} ${GMB} ${h(P.gfx_sync)}:${GMB}:1 ${h(P.p_found)}:${GMB}:0 ${h(P.L1DFA)}:${GMB}:0${vsm(P, GMB)}${o4m()}`); await cmd(`tnrng ${rng.split(" ")[1]}`); }
    await cmd(`bp ${h(P.process_keys)} ${GMB}`); await cmd("type 0"); contjust = true; continue; }
  fs.readSync(T, rec, 0, REC, (loop + KEYOFF) * REC); const d = [];
  if (loop >= FROM) {
    for (let k = 0; k < 0xe0; k++) if (rec[k] !== z[k]) { if (IGN.has(k)) { ignseen.set(k, (ignseen.get(k) || 0) + 1); continue; } if (DELTA.has(k) && ((z[k] - rec[k]) & 255) === (DELTA.get(k)[0] & 255)) { ignseen.set(k, (ignseen.get(k) || 0) + 1); continue; } d.push(`z${h2(k)}:${h2(rec[k])}/${h2(z[k])}`); }
    for (let k = 3; k < 0x379; k++) if (rec[0xe0 + k] !== t[k]) d.push(`${h(0x800 + k)}:${h2(rec[0xe0 + k])}/${h2(t[k])}`);
  }
  // (the game is no longer the oracle's: what it reads back of a plot is worked out against the real window.  Reported: the first loop
  // that differs and what differs there; the first at which the player is somewhere else; how many loops differ at all, and in the player's place)
  { const ox = (n) => rec[0xe0 + P["object_stack_" + n] - (P.game_time + 1)], ex = (n) => t[P["object_stack_" + n] - (P.game_time + 1)];
    const pd = ox("x") !== ex("x") || ox("y") !== ex("y") || ox("x_low") !== ex("x_low") || ox("y_low") !== ex("y_low");
    if (pd) { pdiff++; if (pfirst === null) { pfirst = loop; console.log(`loop ${loop}: the player's place first differs: the oracle's ${ox("x")}.${h2(ox("x_low"))},${ox("y")}.${h2(ox("y_low"))}, here ${ex("x")}.${h2(ex("x_low"))},${ex("y")}.${h2(ex("y_low"))}`); } }
    if (pd && (ox("x") !== ex("x") || ox("y") !== ex("y"))) psq++; }
  // (the plot's by-products in zero page, which this build no longer leaves as the original does (no line loop set-up: the palette's pixel
  // values in &01 &02 &10 &11 &20 &22, &00, the line loop's counts and scratch): differences in these alone are counted apart)
  { const real = d.filter((q) => !/^z(00|01|02|10|11|20|22|69|6c|6e|99|9c|9d|a0|a1|4b):/.test(q)); if (real.length) { realbad++; if (rfirst === null) { rfirst = loop; console.log(`loop ${loop}: the first difference that is not one of the plot's by-products: ${real.slice(0, 40).join(" ")}`); } } }
  if (d.length) { if (first === null) first = loop; if (bad++ < MAXBAD) console.log(`loop ${loop}: ${d.length} differ (oracle/Electron): ${d.slice(0, 40).join(" ")}`); } else if (first === null) same++;
  if (loop % 2000 === 0 && loop) console.error(`loop ${loop}: ${bad} differing, ${(fields / (loop + 1)).toFixed(2)} fields a loop, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
if (process.env.RECCHK) console.log(`RECCHK: ${globalThis.recn || 0} loops checked, ${globalThis.recbadn || 0} with wrong bytes`);
if (globalThis.rc) console.log('RECCNT ' + JSON.stringify(globalThis.rc));
if (process.env.PCPROF) await cmd(`pcprof ${process.env.PCPROF}`);
if (process.env.BRPROF) await cmd(`brprof ${process.env.BRPROF}`);
const cn = Buffer.concat([await hex(`romm ${GMB} ${h(P.gf_loops)} 4`), await hex(`romm ${SPB} ${h(SPV.q_puts)} 3`)]); const tim = await cmd("timing");
console.log(`elkrun: ${loop} loops${crashed ? " AND THE GAME STOPPED" : ""}; against the oracle's trace: ${first === null ? "identical throughout" : `identical for the first ${same} loops; ${bad} loops differ, ${realbad} of them in more than the plot's by-products (the first at loop ${rfirst}); the player's place first differs at loop ${pfirst} and differs in ${pdiff} loops (its square in ${psq})`}; ${fields} fields: ${(fields / Math.max(loop, 1)).toFixed(2)} a loop, ${(50 * loop / Math.max(fields, 1)).toFixed(1)} loops a second` + (f0 !== null ? ` (after loop 100: ${((fields - f0) / (loop - 1 - l0)).toFixed(2)} fields a loop)` : ""));
{ const w = await cmd("wwlog"); const ls = []; let l = w; while (!l.startsWith("@ok")) { ls.push(l); l = await new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); } console.log(`  stores into low's code (&${h(P.lw_tail)}-&${h(P.low_end)}) and the cold area's code from the banks: ${l.slice(4)}${ls.length ? ": " + ls.slice(0, process.env.WW ? 400 : 4).join("; ") : ""}`); }
console.log(`  jumps ${cn[2] | cn[3] << 8}; images plotted or unplotted ${cn[4] | cn[5] << 8 | cn[6] << 16}; picture: ${picn} checked against the map${picwait ? ` (${picwait} times put off a loop: the deferred drawing busy)` : ""}, ${picbad} with something wrong: ${wrongbytes} wrong bytes in the window (${Object.entries(kinds).map(([k, n]) => `${n} ${k}`).join(", ") || "none"}), &7E07 zero, black as it is to be, in ${leak0}, ${gapbytes} gap bytes not zero (in ${gappics} pictures), (${sprn} images, ${telen} of them teleporting objects', ${sprbytes} bytes of them taken off; ${partn} particles alive at the checks, ${partmax} at most, ${partpix} pixels of theirs taken off); displayed: ${dispn} checked for light outside the window, ${dispbad} wrong; water (wa${BG8 ? "; BG8: the background colour 8" : ""}): ${waterseen} pictures with it on the screen, ${waterchk} checked (displayed: lines' background, the margins), ${waterbad} wrong (${waterprev} matched the loop before's levels)`);
if (Object.keys(wcov).length) console.log(`  water by u, class (1 the surface on window line 0, 2 on lines 1-127) and which tail is a line-7 one: ${Object.entries(wcov).sort().map(([k, [n, b]]) => `${k}: ${n} checked, ${b} wrong`).join("; ")}`);
if (FXQUAKE) { console.log(`  eq (the shake's protocol): ${eqseq} sequences, ${eqbad} wrong; ${eqshook} shook; ${eqoff} fields off the target while shuddering; ${eqmoves} window moves; tail vertical steps ${eqtv}; back on the target after (fields: count) ${JSON.stringify(eqback)}`); for (const l of eqlog) console.log(`    ${l}`); }
if (FXFLASH || FXQUAKE) console.log(`  fx (FXFLASH ${FXFLASH}, FXQUAKE ${FXQUAKE}): ${fxn} displayed pictures checked under their own field's state (${fxmoved} more not: the window moving), ${fxbad} wrong; ${fxflash} of them in a flash, ${fxq} in a shudder; ${fxseq} protocol sequences, ${fxseqbad} wrong (${fxseqmoved} tried again: the window moved; ${fxsupp} flash sequences where the water leaves no flash to show)${fxlog.length ? "\n    " + fxlog.join("\n    ") : ""}`);
if (lag.n) console.log(`  the window against its target at process_keys (${lag.n} loops): there in ${lag.still} (${(100 * lag.still / lag.n).toFixed(1)}%); behind by ${(lag.sx / lag.n).toFixed(2)} columns and ${(lag.sy / lag.n).toFixed(2)} lines on average, ${lag.mx} and ${lag.my} at most; columns ${JSON.stringify(lag.hx)}; lines ${JSON.stringify(lag.hy)}`);
if (process.env.SHOWZ || true) console.log(`  excepted bytes that differed (loops): ${[...ignseen.entries()].sort((a, b) => a[0] - b[0]).map(([k, n]) => `&${h2(k)} ${n}`).join(", ") || "none"}`);
if (process.env.LSPAN) { ep.stdin.write("lspanlog\n"); for (;;) { const l = await new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); if (l.startsWith("@ok")) break; console.log(`  lspan ${l.slice(3)}`); } }
if (process.env.ESPAN) { ep.stdin.write("espanlog\n"); for (;;) { const l = await new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); if (l.startsWith("@ok")) break; console.log(`  espan ${l.slice(3)}`); } }
if (process.env.ELKEND) for (const c of fs.readFileSync(process.env.ELKEND, "utf8").split("\n").filter((l) => l.trim())) console.log(`  ELKEND ${c}: ${await cmd(c)}`);   // (wf, section 57: a file of one-line elkx commands answered at the end, e.g. "irqpos 0": where display end's interrupt was entered)
if (HITS.length && SPV.kp_n !== undefined) { const dr = await hex("mem 2f78 2"), r = (await cmd("hitlog")).slice(2).trim().split(" ").map((q) => +q.split(":")[1]), H = Object.fromEntries(HITS.map(([n], i) => [n, r[i]]));
  const passes = H["passes"]; if (XH.length) console.log(`  counted (XHITS): ${XH.map(([n]) => `${n} ${H[n]}`).join(", ")}`);
  console.log(`  particles (elkx hits): requests ${H["requests"]}${STORM ? ` and ${stormed} of the test's (STORM)` : ""}, dropped (ring full) ${dr[0] | dr[1] << 8}; opened ${H["opened"]}; made ${H["made"]}; steps ${H["steps"]} (died ${H["died"]}, left across ${H["left across"]}, left up or down ${H["left up or down"]}, met background ${H["met background"]}); units with nothing due ${H["nothing due"]}`);
  const ticks = H["ticks"]; console.log(`  particles: ${ticks} loops' ticks, ${passes} passes begun: ${ticks - passes} loops had no pass of their own (the pass before was not finished: ${(100 * (ticks - passes) / Math.max(ticks, 1)).toFixed(1)}%)`); }
// (2026-12-25, gate/memaudit.py) MEMDUMP=FILE: main memory and the four banks as the run leaves them: 32K, then the playfield's, the sprites', the game's, AUX: 16K each
if (process.env.MEMDUMP) { const o = []; for (let a = 0; a < 0x8000; a += 0x1000) o.push(await hex(`mem ${h(a)} 1000`)); for (const b of [PFB, SPB, GMB, typeof AXB === "undefined" ? 7 : AXB]) for (let a = 0x8000; a < 0xc000; a += 0x1000) o.push(await hex(`romm ${b} ${h(a)} 1000`)); fs.writeFileSync(process.env.MEMDUMP, Buffer.concat(o)); }
// (E93, 2026-12-25) page 3's code at the run's end against the image: nothing may have written over it but its own variables (main/page3.6502: &330-&33D, lk_a, the last two bytes)
let p3bad = null; if (fs.existsSync(`${B}/P3.bin`)) { const im = fs.readFileSync(`${B}/P3.bin`), me = await hex(`mem 300 ${h(im.length)}`); p3bad = []; for (let k = 0; k < im.length - 2; k++) if (me[k] !== im[k] && !(k >= 0x30 && k < 0x3e)) p3bad.push(h(0x300 + k)); console.log(`  page 3's code: ${p3bad.length} bytes unlike the image${p3bad.length ? ": " + p3bad.slice(0, 12).join(" ") : ""}`); }
const lockr = await cmd("lockr"), leak = await cmd("leak");
if (process.env.TN) console.log(`  timing-neutral run (TN=${process.env.TN}): ${(await cmd("tnlog")).slice(4)}`);
console.log(`  raster: ${tim.slice(2).trim()}`);
console.log(`  lock (elkx lockr: marker read's least and greatest h on line 0, fields, fields off line 0 ...): ${lockr.slice(3).trim()}; leak byte (elkx leak): ${leak.slice(3).trim()}; ${((Date.now() - t0) / 1000).toFixed(0)} s`);
if (PLOG) { await cmd('plogend'); fs.writeFileSync(`${PLOG}.loops.json`, JSON.stringify(plcount)); }
killAll(); process.exit(crashed ? 1 : 0);
