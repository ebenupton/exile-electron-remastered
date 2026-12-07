// elkcore.mjs: the Electron (elkweb.wasm) and the Exile session on it, for the page (index.html) and for the tests
// (node).  No DOM here.
//
//   Elk        the module's C API (src/elkweb.cpp) with typed helpers.
//   KeyLog     the key log format (README.md, "The key log"): parse, make, the records.
//   Session    a run of the port: the start (boot from the disc, or the harness's ld_go start), the game loop's
//              breakpoint at process_keys (loops counted from each game start), playback of a key log at that
//              breakpoint as min/h/elkrun.mjs and autoplay/emu.mjs do (min/h/keys.mjs's keycmds), takeover, and
//              the state's checksum at each loop.

export const CYCLES_PER_FIELD = 40000;   // (2 MHz; the ULA's field is 312.5 lines of 64 us)

// ---- the Electron's keys (CLK's codes: column * 16 + bit; min/h/keys.mjs EK)
export const EK = { SPACE: 0x08, COPY: 0x02, RIGHT: 0x01, DELETE: 0x18, RETURN: 0x14, DOWN: 0x12, LEFT: 0x11, COLON: 0x24, UP: 0x22, MINUS: 0x21,
  SLASH: 0x38, SEMICOLON: 0x34, P: 0x32, 0: 0x31, FULLSTOP: 0x48, L: 0x44, O: 0x42, 9: 0x41, COMMA: 0x58, K: 0x54, I: 0x52, 8: 0x51, M: 0x68, J: 0x64,
  U: 0x62, 7: 0x61, N: 0x78, H: 0x74, Y: 0x72, 6: 0x71, B: 0x88, G: 0x84, T: 0x82, 5: 0x81, V: 0x98, F: 0x94, R: 0x92, 4: 0x91, C: 0xa8, D: 0xa4,
  E: 0xa2, 3: 0xa1, X: 0xb8, S: 0xb4, W: 0xb2, 2: 0xb1, Z: 0xc8, A: 0xc4, Q: 0xc2, 1: 0xc1, SHIFT: 0xd8, CONTROL: 0xd4, FUNC: 0xd2, ESCAPE: 0xd1,
  BREAK: 0xfe0a };
// the game's 39 keys, in keys_to_check's order (min/h/keys.mjs GAME): a record's byte k is key k's history
export const GAME = ["COPY", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "9", "G", "SPACE", "I", "LEFT", "RIGHT", "UP", "DOWN", "K", "O",
  "SEMICOLON", "CONTROL", "FUNC", "Y", "U", "T", "R", "FULLSTOP", "M", "COMMA", "S", "V", "Q", "W", "P", "P", "L", "SHIFT"];

// ---- CRC-32
const CRCT = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
export function crc32(bytes, crc = 0) { crc = ~crc >>> 0; for (let i = 0; i < bytes.length; i++) crc = CRCT[(crc ^ bytes[i]) & 255] ^ (crc >>> 8); return ~crc >>> 0; }
export const hex8 = (n) => (n >>> 0).toString(16).padStart(8, "0");

// ---- the module
export class Elk {
  constructor(mod) {
    this.m = mod; const c = (n) => mod["_" + n];
    for (const n of ["elk_create", "elk_audio_rate", "elk_audio_take", "elk_shiftbreak", "elk_run", "elk_fields", "elk_frame", "elk_key", "elk_clear_keys",
      "elk_ram", "elk_rom", "elk_snap_ram", "elk_snap_rom", "elk_paged", "elk_pc", "elk_bp", "elk_hits", "elk_inject", "elk_pending", "elk_pokeat",
      "elk_pokeat_enable", "elk_pokeat_clear", "elk_mark", "elk_mark_count", "elk_load_ram", "elk_load_rom", "elk_type", "elk_destroy"]) this[n.slice(4)] = c(n);
    this.scratch = mod._malloc(4096); this.abuf = mod._malloc(2 * 16384);
  }
  heap() { return this.m.HEAPU8; }
  str(s) { const n = new TextEncoder().encode(s + "\0"); this.heap().set(n, this.scratch); return this.scratch; }
  writeFile(path, bytes) { const d = path.slice(0, path.lastIndexOf("/")); if (d) try { this.m.FS.mkdir(d); } catch (e) { } this.m.FS.writeFile(path, bytes); }
  readFile(path) { return this.m.FS.readFile(path); }
  mtime(path) { try { return +this.m.FS.stat(path).mtime; } catch (e) { return 0; } }
  makeMachine(kind, fsSlot = 7, ramSlots = "0123456") { const r = this.create(kind, fsSlot, this.str(ramSlots)); if (r) throw new Error(`elk_create failed (${r}): ROMs or disc missing`); }
  ramView() { return this.heap().subarray(this.ram(), this.ram() + 0x8000); }
  romView(slot) { const p = this.rom(slot); return this.heap().subarray(p, p + 0x4000); }
  snapRam() { const p = this.snap_ram(); return this.heap().subarray(p, p + 0x8000); }
  snapRom() { const p = this.snap_rom(); return this.heap().subarray(p, p + 0x4000); }
  frameView() { const p = this.frame(); return new Uint8ClampedArray(this.heap().buffer, p, 1024 * 313 * 4); }
  setInject(triples) { const a = new Int32Array(this.m.HEAPU8.buffer, this.scratch, triples.length); a.set(triples); this.inject(this.scratch, triples.length / 3); }
  addPokeAt(pc, slot, triples) { const a = new Int32Array(this.m.HEAPU8.buffer, this.scratch, triples.length); a.set(triples); this.pokeat(pc, slot, this.scratch, triples.length / 3); }
  takeAudio() { const n = this.audio_take(this.abuf, 16384); return new Int16Array(this.m.HEAPU8.buffer, this.abuf, n).slice(); }
  // (run(cycles, stops): whole 32-cycle slices until the budget is spent, the field ends (stops & 1) or the breakpoint is hit (stops & 2))
}

export async function loadElk(factory, opts = {}) { const mod = await factory(opts); return new Elk(mod); }

// ---- the key log (README.md): "EXKLOG1\n", a 32-bit little-endian length, that many bytes of JSON header, then
// header.loops records of header.record_bytes (39) bytes.  A file of whole 39-byte records and nothing else is taken
// as a bare log (autoplay's run.keys.bin, min/stim's): first_hit 1, start "boot", no build recorded.
export const MAGIC = "EXKLOG1\n";
export class KeyLog {
  constructor(header, records) { this.h = header; this.rec = records; this.n = Math.floor(records.length / 39); }
  static parse(buf) {
    const b = buf instanceof Uint8Array ? buf : new Uint8Array(buf);
    const m = new TextDecoder().decode(b.subarray(0, 8));
    if (m === MAGIC) {
      const len = b[8] | b[9] << 8 | b[10] << 16 | b[11] << 24; const h = JSON.parse(new TextDecoder().decode(b.subarray(12, 12 + len)));
      if (h.format !== "exile-keylog") throw new Error("not an exile-keylog header");
      if ((h.record_bytes || 39) !== 39) throw new Error(`records of ${h.record_bytes} bytes: only 39 are known`);
      const recs = b.slice(12 + len, 12 + len + 39 * h.loops);
      if (recs.length !== 39 * h.loops) throw new Error(`the header says ${h.loops} loops; the file holds ${Math.floor(recs.length / 39)}`);
      return new KeyLog(h, recs);
    }
    if (b.length % 39 === 0 && b.length) return new KeyLog({ format: "exile-keylog", version: 1, record_bytes: 39, loops: b.length / 39, first_hit: 1, start: "boot", bare: true, source: "a bare log (39-byte records, no header)" }, b.slice());
    throw new Error("neither an EXKLOG1 file nor whole 39-byte records");
  }
  static make(header, records) {
    const h = { format: "exile-keylog", version: 1, record_bytes: 39, ...header, loops: Math.floor(records.length / 39) };
    const j = new TextEncoder().encode(JSON.stringify(h, null, 1)); const out = new Uint8Array(12 + j.length + 39 * h.loops);
    out.set(new TextEncoder().encode(MAGIC)); out[8] = j.length & 255; out[9] = j.length >> 8 & 255; out[10] = j.length >> 16 & 255; out[11] = j.length >>> 24;
    out.set(j, 12); out.set(records.subarray(0, 39 * h.loops), 12 + j.length); return out;
  }
  record(i) { return this.rec.subarray(39 * i, 39 * i + 39); }
  get firstHit() { return this.h.first_hit ?? 1; }
}

// the names of the keys down in a record
export const recNames = (rec) => { const o = []; for (let k = 0; k < 39; k++) if (rec[k] & 0x80 && !o.includes(GAME[k])) o.push(GAME[k]); return o; };

// ---- what the harness writes at process_keys for a record (min/h/keys.mjs keycmds, the build "by column" with the slot's
// summary: KB_SO, KB_PK, KB_PKH): [slot or -1, address, value] triples
const kbpack = (c) => ((c[4] & 4) << 5) | ((c[3] & 2) ? 0x60 : 0) | ((c[11] & 2) << 3) | ((c[12] & 2) << 2) | (c[11] & 4) | ((c[3] & 4) >> 1) | ((c[4] & 2) >> 1);
const kbsum = (c) => ((((c[13] & 6) | c[0] | c[1] | c[2] | c[5] | c[6] | c[7] | c[8] | c[9] | c[10]) << 4) & 0xf0) | ((c[3] | c[4] | c[11] | c[12]) & 9);
export function injection(S, gmb, rec) {
  const buf = new Uint8Array(14), prev = new Uint8Array(14);
  for (let k = 0; k < 39; k++) { const e = EK[GAME[k]], c = e >> 4, m = e & 15; if (rec[k] & 0x80) buf[c] |= m; if (rec[k] & 0x40) prev[c] |= m; }
  const t = [];
  for (let i = 0; i < 14; i++) t.push(-1, S.KB_BUF + i, buf[i]);
  for (let i = 0; i < 14; i++) t.push(-1, S.KB_PREV + i, prev[i]);
  t.push(-1, S.KB_REQ, 0, gmb, S.kb_fire, rec[13]);
  if (S.KB_SO !== undefined && S.pk_dn8 !== undefined) t.push(-1, S.KB_SO, kbsum(buf), -1, S.KB_PK, kbpack(buf), -1, S.KB_PKH, kbpack(buf) & kbpack(prev));
  return t;
}

// ---- the state's checksums at a loop (from the snapshot taken at process_keys)
// trace: zero page &00-&DF and the state block (game_time + 1, &379 bytes): min/h/elkrun.mjs's TRACEOUT record, whole.
// logic: the same less what a different start or real time may change and the game does not keep: zero page's
// bank numbers (&70-&73) and min/h/elkrun.mjs's exemptions (IGN), section 14's (&0F &10 &A4 &A5 &93 &94 &B0-&B3,
// &31 bit 7), and game_time (the block's first three bytes).
const ZEXEMPT = new Set([0x26, 0x6a, 0x6b, 0x67, 0x68, 0x8f, 0x90, 0x9b, 0x9c, 0x4c, 0x4d, 0x4e, 0x57, 0x5e, 0x58, 0x59, 0x5a, 0x5b, 0x5c, 0x5d, 0x5f,
  0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x66, 0x0f, 0x10, 0xa4, 0xa5, 0x93, 0x94, 0xb0, 0xb1, 0xb2, 0xb3, 0x70, 0x71, 0x72, 0x73]);
export function traceRecord(elk, S) {
  const z = elk.snapRam().subarray(0, 0xe0), o = S.game_time + 1 - 0x8000, b = elk.snapRom().subarray(o, o + 0x379);
  const r = new Uint8Array(0xe0 + 0x379); r.set(z); r.set(b, 0xe0); return r;
}
export function logicSum(rec) {
  const r = rec.slice(); for (const a of ZEXEMPT) r[a] = 0; r[0x31] &= 0x7f; r[0xe0] = r[0xe1] = r[0xe2] = 0; return crc32(r);
}

// ---- the session
export class Session {
  // elk: an Elk; S: the build's symbols (build.json's symbols); files: { os, basic, dfs, disc, images: {name: bytes} }
  constructor(elk, build, files) {
    this.elk = elk; this.B = build; this.S = build.symbols; this.files = files;
    this.log = null; this.mode = "idle"; this.gmb = -1; this.loop = -1; this.games = 0; this.lastStart = 0; this.onLoop = null;
    this.logSum = null; this.divergedAt = -1; this.stopAt = -1;
  }
  // the machine: kind "disc" (the port's: ElkSD128 layout by default) or "harness" (elkx without a disc)
  machine(kind) {
    const e = this.elk;
    e.writeFile("/roms/os.rom", this.files.os); e.writeFile("/roms/basic.rom", this.files.basic); e.writeFile("/roms/dfs.rom", this.files.dfs);
    if (kind === "disc") e.writeFile("/disc.ssd", this.files.disc);
    const cfg = this.B.machine || {}; e.makeMachine(kind === "disc" ? 1 : 0, cfg.fs_slot ?? 7, cfg.ram_slots ?? "0123456");
    this.kind = kind; this.gmb = -1; this.loop = -1; this.games = 0; this.lastStart = 0; this.marks = null; this.diskTime = e.mtime("/disc.ssd");
  }
  // the boot as a player would: SHIFT+BREAK, the title skipped with SPACE, the Supervisor's F0 (its key, 0); stepAuto()
  // after every field (runField does).  The ULA's mode as the OS keeps it (&0282) tells the stages apart: &A8 the title
  // (MODE 5), &90 the options (MODE 2)
  autoBoot(menuWait = 100) { this.bootDisc(); this.auto = { phase: "load", n: 0, total: 0, menuWait }; }
  stepAuto() {
    const a = this.auto; if (!a) return; const ula = this.elk.ramView()[0x282]; a.n++; a.total++;
    if (a.total > 8000 + (a.menuWait || 0)) { this.auto = null; this.autoFailed = true; return; }
    if (a.phase === "load" && this.gmb >= 0 && ula === 0xa8) { a.phase = "title"; a.n = 0; }
    else if (a.phase === "title" && ula === 0x90) { a.phase = "menu"; a.n = 0; }   // the title runs its own course (a key or 8 s)
    else if (a.phase === "menu" && ula !== 0x90) a.n = 0;
    else if (a.phase === "menu" && a.n === (a.menuWait || 100)) { this.elk.type(this.elk.str("0")); a.phase = "go"; a.n = 0; }
    else if (a.phase === "go" && this.games > 0) this.auto = null;
  }
  cancelAuto() { this.auto = null; }
  // SHIFT+BREAK from power on (elkx shiftbreak)
  bootDisc() { this.machine("disc"); this.elk.shiftbreak(); }
  // the harness's start (min/h/elkrun.mjs without BOOTDISC; autoplay/emu.mjs): 2.5 s, the banks loaded, LOWIMG, the
  // loader, its bank numbers, CALL &ld_go
  startHarness(banks) {
    this.machine("harness"); const e = this.elk, S = this.S, I = this.files.images;
    for (let k = 0; k < 156250; k++) e.run(32, 0);   // (elkx "boot 2.5": 5,000,000 cycles in 32-cycle slices)
    const names = ["PF.bin", "SP.bin", "GAME.rom", "AUX.bin"];
    banks.forEach((b, i) => { if (I[names[i]]) e.romView(b).set(I[names[i]].subarray(0, 0x4000)); });
    e.ramView().set(I.LOWIMG, 0x1d00); e.ramView().set(I["LOADER.bin"], S.ld_start); e.ramView().set(Uint8Array.from(banks), S.ld_bank);
    e.type(e.str(`CALL&${S.ld_go.toString(16).toUpperCase()}\n`));
    this.setGameBank(banks[2]);
  }
  // the game bank: where the breakpoint, the game's start and pk_exit's patch live
  setGameBank(g) {
    const e = this.elk, S = this.S; this.gmb = g; e.bp(S.process_keys, g);
    e.pokeat_clear(); const t = []; for (let i = 0; i < 14; i++) t.push(-1, S.KB_BUF + i, 0); e.addPokeAt(S.pk_exit, g, t);   // (min/h/keys.mjs keysetup)
    e.pokeat_enable(this.mode === "play" ? 1 : 0);
    this.markStart = e.mark(S.min_start, g);
  }
  // the disc's loader puts the game image in a bank of its choosing: found by its bytes
  findGameBank() {
    if (this.gmb >= 0) return this.gmb; const G = this.files.images["GAME.rom"]; if (!G) return -1;
    for (let s = 0; s < 16; s++) { const r = this.elk.romView(s); let ok = true; for (const o of [0x100, 0x1000, 0x2000, 0x3000, 0x3f00]) { for (let i = 0; i < 16; i++) if (r[o + i] !== G[o + i]) { ok = false; break; } if (!ok) break; }
      if (ok) { this.setGameBank(s); return s; } }
    return -1;
  }
  // playback: the log's record i goes in at the game's process_keys hit (first_hit + i), hits counted from the game's start
  play(log) { this.log = log; this.mode = "play"; this.divergedAt = -1; this.elk.pokeat_enable(1); this.armNext(); }
  armNext() {
    if (this.mode !== "play" || this.gmb < 0) { this.elk.setInject([]); return; }
    const i = this.loop + 1 - this.log.firstHit;
    if (i >= 0 && i < this.log.n) this.elk.setInject(injection(this.S, this.gmb, this.log.record(i)));
    else { this.elk.setInject([]); if (i >= this.log.n) this.finish("end"); }
  }
  // takeover: playback stops at once; the keyboard from here on
  takeover(why = "key") { if (this.mode !== "play") return false; this.mode = "live"; this.tookAt = this.loop; this.elk.setInject([]); this.elk.pokeat_enable(0); this.why = why; return true; }
  finish(why) { this.mode = "live"; this.elk.pokeat_enable(0); this.why = why; this.ended = true; }
  // resume: allowed while every loop since the takeover saw the log's own input (inSync)
  canResume() { return this.log && this.mode === "live" && !this.ended && this.divergedAt < 0 && this.loop + 1 - this.log.firstHit < this.log.n; }
  resume() { if (!this.canResume()) return false; this.mode = "play"; this.elk.pokeat_enable(1); this.armNext(); return true; }
  // after elk_run reported a hit
  onHit() {
    const e = this.elk;
    const st = e.mark_count(this.markStart); if (st !== this.lastStart) { this.lastStart = st; this.loop = -1; this.games++; }
    this.loop++;
    if (this.mode === "live" && this.log && this.divergedAt < 0) {   // the input the game saw at this hit, against the log's
      const i = this.loop - this.log.firstHit; let same = i >= 0 && i < this.log.n;
      if (same) { const t = injection(this.S, this.gmb, this.log.record(i)), r = e.snapRam(), b = e.snapRom();
        for (let k = 0; k < t.length; k += 3) { const v = t[k] < 0 ? r[t[k + 1] & 0x7fff] : b[t[k + 1] & 0x3fff]; if (v !== t[k + 2]) { same = false; break; } } }
      if (same) { const r = e.snapRam(); for (let k = 0; k < 14; k++) if (r[this.S.KB_BUF + k]) { same = false; break; } }   // (a key held past pk_exit: the harness clears KB_BUF there)
      if (!same) this.divergedAt = this.loop;
    }
    if (this.onLoop) this.onLoop(this.loop);
    if (this.mode === "play") this.armNext();
  }
  // a field's worth of running (or up to cycles), the hits handled; returns the hits seen
  runField(budget = CYCLES_PER_FIELD * 2) {
    const e = this.elk; let n = 0; const F = e.fields();
    if (this.gmb < 0) this.findGameBank();
    for (let guard = 0; guard < 100; guard++) {
      const r = e.run(budget, 3);
      if (r & 2) { this.onHit(); n++; }
      if (e.fields() !== F || r & 4) break;
    }
    if (this.auto) this.stepAuto();
    return n;
  }
  diskChanged() { const t = this.elk.mtime("/disc.ssd"); if (t && t !== this.diskTime) { this.diskTime = t; return true; } return false; }
}
