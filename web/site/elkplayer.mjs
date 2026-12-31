// elkplayer.mjs: the Electron (elkweb.wasm, Clock Signal's core) running an Exile disc, for the page (main.js) and for the
// node tools (web/tools, video/).  No DOM here.
//
//   Elk           the module's C API (web/src/elkweb.cpp) with typed helpers.
//   bootDisc()    the machine the demo disc wants (Plus 3 1770 DFS in slot 7, sideways RAM in slots 0-6) booted with SHIFT+BREAK.
//   readerState() the automatic playthrough's reader (demo/reader.6502): mode and cause, from the playback banks' state bytes.

export const CYCLES_PER_FIELD = 40000;   // (2 MHz; a field is 312.5 lines of 64 us)
export const LW_KBD = 0x040c;            // fin40's lw_kbd (symbols.txt 'lw_kbd':1036): the reader's trampoline LDA #bank : STA &FE05 : JMP
export const PROCESS_KEYS = 0x8784;      // fin40's process_keys, in the game bank
export const HK_GO = 0x0a00, HK_ARM = 0x0a01;   // the demo disc's hook page: &A5 once the timer fired; 1 while armed
export const FRAME_W = 1024, FRAME_H = 313, ACTIVE_W = 640, ACTIVE_H = 256;

// the Electron's keys (CLK's codes: column * 16 + bit)
export const EK = { SPACE: 0x08, COPY: 0x02, RIGHT: 0x01, DELETE: 0x18, RETURN: 0x14, DOWN: 0x12, LEFT: 0x11, COLON: 0x24, UP: 0x22, MINUS: 0x21,
  SLASH: 0x38, SEMICOLON: 0x34, P: 0x32, 0: 0x31, FULLSTOP: 0x48, L: 0x44, O: 0x42, 9: 0x41, COMMA: 0x58, K: 0x54, I: 0x52, 8: 0x51, M: 0x68, J: 0x64,
  U: 0x62, 7: 0x61, N: 0x78, H: 0x74, Y: 0x72, 6: 0x71, B: 0x88, G: 0x84, T: 0x82, 5: 0x81, V: 0x98, F: 0x94, R: 0x92, 4: 0x91, C: 0xa8, D: 0xa4,
  E: 0xa2, 3: 0xa1, X: 0xb8, S: 0xb4, W: 0xb2, 2: 0xb1, Z: 0xc8, A: 0xc4, Q: 0xc2, 1: 0xc1, SHIFT: 0xd8, CONTROL: 0xd4, FUNC: 0xd2, ESCAPE: 0xd1,
  BREAK: 0xfe0a };

export class Elk {
  constructor(mod) {
    this.m = mod; const c = (n) => mod["_" + n];
    for (const n of ["elk_create", "elk_audio_rate", "elk_audio_take", "elk_shiftbreak", "elk_run", "elk_fields", "elk_frame", "elk_key", "elk_clear_keys",
      "elk_ram", "elk_rom", "elk_snap_ram", "elk_snap_rom", "elk_paged", "elk_pc", "elk_bp", "elk_hits", "elk_destroy"]) this[n.slice(4)] = c(n);
    this.scratch = mod._malloc(4096); this.abuf = mod._malloc(2 * 65536);
  }
  heap() { return this.m.HEAPU8; }
  str(s) { const n = new TextEncoder().encode(s + "\0"); this.heap().set(n, this.scratch); return this.scratch; }
  writeFile(path, bytes) { const d = path.slice(0, path.lastIndexOf("/")); if (d) try { this.m.FS.mkdir(d); } catch (e) { } this.m.FS.writeFile(path, bytes); }
  ramView() { return this.heap().subarray(this.ram(), this.ram() + 0x8000); }
  romView(slot) { const p = this.rom(slot); return this.heap().subarray(p, p + 0x4000); }
  frameView() { const p = this.frame(); return new Uint8Array(this.heap().buffer, p, FRAME_W * FRAME_H * 4); }
  // mono 16-bit samples made since the last take, at the rate set by audio_rate (48000 from elk_create)
  takeAudio() { const n = this.audio_take(this.abuf, 65536); return new Int16Array(this.heap().buffer, this.abuf, n).slice(); }

  // files: { os, basic, dfs, disc } as bytes.  The demo disc's machine (the ElkSD128's layout; the boot finds banks 4 5 6 0 1 2)
  bootDisc(files, fsSlot = 7, ramSlots = "0123456") { this.powerOn(files, fsSlot, ramSlots); this.shiftbreak(); }
  // power on without SHIFT: the "Acorn Electron" banner and BASIC's prompt (then shiftBreak() as a user would)
  powerOn(files, fsSlot = 7, ramSlots = "0123456") {
    this.writeFile("/roms/os.rom", files.os); this.writeFile("/roms/basic.rom", files.basic); this.writeFile("/roms/dfs.rom", files.dfs);
    this.writeFile("/disc.ssd", files.disc);
    const r = this.create(1, fsSlot, this.str(ramSlots)); if (r) throw new Error(`elk_create failed (${r})`);
    this.pb = -1; this.seenArm = false; this.seenGo = false;   // (the reader's first bank, and whether the demo was seen armed: latched by readerState(), which must be called while the demo runs)
  }
  // SHIFT+BREAK as a user does it: SHIFT down, BREAK down then up, SHIFT up a moment later (call press(), then step fields)
  key2(name, down) { this.key(EK[name], down ? 1 : 0); }
  // one field's worth (to the end of the field in progress); returns true if the breakpoint was hit on the way
  runField() { const F = this.fields(); let hit = false;
    for (let g = 0; g < 8; g++) { const r = this.run(CYCLES_PER_FIELD * 2, 3); if (r & 2) hit = true; if (this.fields() !== F) break; }
    return hit; }
  // the demo's state, for the indicator.  The hook page in main memory: HK_ARM (&0A01) is 1 while the demo is armed (the title and
  // the menu: the OS interval timer will put "0" into the keyboard buffer), HK_GO (&0A00) is &A5 once it has fired and the game
  // starts with playback; a key before that disarms it (no playback).  In the game, the reader's mode byte.
  //   returns { state: "loading" | "armed" | "declined" | "demo" | "control", cause?, reader? }
  demoState() {
    const r = this.ramView(), arm = !this.seenGo && r[HK_ARM] === 1;
    if (arm) this.seenArm = true;
    if (r[HK_GO] === 0xa5 || this.pb >= 0) this.seenGo = true;   // (latched: the game may use the page later)
    const go = this.seenGo;
    if (go) { const st = this.readerState(); if (!st) return { state: "armed" }; return st.mode ? { state: "control", cause: st.cause, reader: st } : { state: "demo", reader: st }; }
    if (arm) return { state: "armed" };
    return { state: this.seenArm ? "declined" : "loading" };
  }
  // the reader's state (demo/reader.6502: bytes &8000-&800B of each playback bank).  The first playback bank is the one the
  // trampoline at lw_kbd pages (LDA #pb : STA &FE05); it is remembered, since the take-over puts the scan's own bytes back there.
  readerState() {
    const r = this.ramView();
    // (latched once: after the take-over the scan's own bytes are back, and they too start LDA #8 : STA &FE05, the keyboard's page)
    if (this.pb < 0 && r[LW_KBD] === 0xa9 && r[LW_KBD + 2] === 0x8d && r[LW_KBD + 3] === 0x05 && r[LW_KBD + 4] === 0xfe) { const b = r[LW_KBD + 1]; if (b < 16 && b !== 8) this.pb = b; }
    if (this.pb < 0) return null;
    const b1 = this.romView(this.pb), ob = b1[0] & 15, b2 = this.romView(ob);
    const s1 = { mode: b1[4], cause: b1[9], check: b1[10] }, s2 = { mode: b2[4], cause: b2[9], check: b2[10] };
    const s = s2.mode > s1.mode ? s2 : s1;
    return { pb: this.pb, ob, mode: s.mode, cause: s.cause, check: s.check, b1: s1, b2: s2 };
  }
}

export async function loadElk(factory, opts = {}) { const mod = await factory(opts); return new Elk(mod); }
export const CAUSES = { 1: "a key was pressed", 2: "a divergence check failed", 3: "the recording ended" };
