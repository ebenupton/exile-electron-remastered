// emu.mjs: the elkx backend for the playthrough's tools (the playthrough's autoplay/emu.mjs, moved into the repository).
// Boots as port/min/stim/ctl.mjs does: loop 0 is the game's first process_keys (no keys before it). step(names) runs
// one game loop with those keys down; every loop's 39-byte record is kept in log (bit 7 down, bit 6 down at the loop
// before). fork() copies the whole machine (elkx's `fork`), returning a Game with the same API.
// state() adds to ctl.mjs's fields: fuel (jetpack energy, weapon 0: weapon_energy_h*256 + weapon_energy), air
// (object_stack_extra & 15 of the player: loops since the feet last touched a floor, saturating at 15; the game's
// own P kick-off works below 5), ground (air < 5), contact (flags bit 1: a collision this loop), left (flags bit 7:
// facing left; player_facing, zp &DF, agrees in bit 7), sup (object_stack_supporting: an OBJECT under it), fields
// (fields the last loop took), aim, crawl, dazes, pans.
// The images and symbols are the game's build, build/min/e (./build.sh: GAME.rom, PF.bin, SP.bin, AUX.bin, LOWIMG, LOADER.bin,
// symbols.txt; EXILE_BUILD: another directory); the keys go in through the matrix (keys.mjs, here); the emulator is
// emu/build/elkx with emu/build/roms (ELKX, ELKROMS: others).  The recording was made so on autoplay/pin7, whose images
// are this build's.
import { spawn } from "child_process"; import fs from "fs"; import net from "net"; import os from "os"; import readline from "readline";
const REPO = new URL("../..", import.meta.url).pathname.replace(/\/$/, "");
export const PINNAME = "build";   // (was the pin's name, APIN)
const B = process.env.EXILE_BUILD || `${REPO}/build/min/e`, EMU = `${REPO}/emu/build`;
const { keycmds, keysetup, GAME } = await import("./keys.mjs");
const AUX = fs.existsSync(`${B}/AUX.bin`), AXB = 7;   // (pin2: the AUX bank in slot 7, and the loader's bank list has it as a fourth byte)
const symf = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
export const P = symf(`${B}/symbols.txt`); const h = (n) => n.toString(16);
const PFB = 6, SPB = 5, GMB = 4; const BASE = P.game_time + 1, BLEN = 0x379;
export const SCR = process.env.SCR || os.tmpdir();   // (scratch files: the bank list, the fork FIFOs)
export const KEYS = GAME;
// zero-page addresses (exile-config.6502 of the build)
const ZP = { crawl: 0x31, aim: 0x32, aimv: 0x33, daze: 0xba, nothrust: 0xbb, loopc: 0xc0, held: 0xdd, angle: 0xde, facing: 0xdf };

// kill every elkx of this process on a crash too (an orphaned elkx keeps the caller's pipes open)
const ALL = new Set(); let hooked = false;
const hook = () => { if (hooked) return; hooked = true; for (const ev of ["uncaughtException", "unhandledRejection"]) process.on(ev, (e) => { console.error(e); for (const g of ALL) g.kill(); process.exit(1); }); };
hook();
export class Game {
  static async create() { const g = new Game(); await g.boot(); return g; }
  async boot() {
    this.procs = new Set(); this.waiters = []; this.lines = [];
    this.ep = spawn(process.env.ELKX || `${EMU}/elkx`, [process.env.ELKROMS || `${EMU}/roms`], { stdio: ["pipe", "pipe", "inherit"] }); this.procs.add(this.ep);
    readline.createInterface({ input: this.ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; const w = this.waiters.shift(); if (w) w(l); else this.lines.push(l); });
    process.on("exit", () => this.kill()); ALL.add(this);
    await this.cmd("boot 2.5");
    await this.cmd(`rom ${PFB} 0 ${B}/PF.bin`); await this.cmd(`rom ${SPB} 0 ${B}/SP.bin`); await this.cmd(`rom ${GMB} 0 ${B}/GAME.rom`); if (AUX) await this.cmd(`rom ${AXB} 0 ${B}/AUX.bin`);
    const f = `${SCR}/minbanks-${process.pid}.bin`; fs.writeFileSync(f, Buffer.from(AUX ? [PFB, SPB, GMB, AXB] : [PFB, SPB, GMB]));
    await this.cmd(`ram 1d00 ${B}/LOWIMG`); await this.cmd(`ram ${h(P.ld_start)} ${B}/LOADER.bin`); await this.cmd(`ram ${h(P.ld_bank)} ${f}`); fs.unlinkSync(f);
    await this.cmd(`type CALL&${h(P.ld_go).toUpperCase()}\\n`);
    await this.cmd(`bp ${h(P.process_keys)} ${GMB}`); for (const q of keysetup(P, GMB)) await this.cmd(q);
    const r = await this.cmd("run 3000"); if (!r.startsWith("@hit")) throw new Error("no first process_keys: " + r);
    this.sw = await this.hex(`romm ${GMB} ${h(P.sprite_width_lookup)} 7d`); this.sh = await this.hex(`romm ${GMB} ${h(P.sprite_height_lookup)} 7d`);
    this.log = []; this.prev = Buffer.alloc(39); this.loops = 0; this.fields = 0; this.lastFields = 0; this.s = await this.state();
  }
  cmd(l) { this.ep.stdin.write(l + "\n"); return new Promise((r) => { if (this.lines.length) r(this.lines.shift()); else this.waiters.push(r); }); }
  async fork() {
    const base = `${SCR}/fork-${process.pid}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    const r = await this.cmd(`fork ${base}`); const pid = +r.split(" ")[1];
    if (!pid) throw new Error("fork failed: " + r);
    const c = Object.create(Game.prototype);
    Object.assign(c, { sw: this.sw, sh: this.sh, prev: Buffer.from(this.prev), log: this.log.slice(), loops: this.loops, fields: this.fields, lastFields: this.lastFields, s: this.s, pid, base, procs: new Set(), waiters: [], lines: [] });
    c.fin = fs.openSync(`${base}.in`, "w"); c.fout = fs.openSync(`${base}.out`, "r");
    const sin = new net.Socket({ fd: c.fin, readable: false, writable: true }); sin.on("error", () => {});
    const sout = new net.Socket({ fd: c.fout, readable: true, writable: false }); sout.on("error", () => {});
    readline.createInterface({ input: sout }).on("line", (l) => { if (!l.startsWith("@")) return; const w = c.waiters.shift(); if (w) w(l); else c.lines.push(l); });
    c.cmd = (l) => { sin.write(l + "\n"); return new Promise((res) => { if (c.lines.length) res(c.lines.shift()); else c.waiters.push(res); }); };
    c.close = () => new Promise((res) => { sin.end("exit\n", () => { sout.destroy(); for (const f of [`${base}.in`, `${base}.out`]) try { fs.unlinkSync(f); } catch (e) { } res(); }); });
    c.kill = () => c.close();
    return c;
  }
  async close() { this.kill(); }
  async hex(c) { return Buffer.from((await this.cmd(c)).slice(3), "hex"); }
  kill() { for (const p of this.procs || []) { try { p.kill("SIGKILL"); } catch (e) { } } this.procs?.clear(); }
  static rec(names, prev) {
    for (const nm of names) if (!GAME.includes(nm)) throw new Error(`unknown key name ${JSON.stringify(nm)} (keys: ${GAME.join(" ")})`);
    const want = new Set(names); const rec = Buffer.alloc(39);
    for (let k = 0; k < 39; k++) { const d = want.has(GAME[k]) ? 1 : 0; rec[k] = (d << 7) | ((prev[k] >> 7) << 6); }
    return rec;
  }
  async step(names = []) { return this.stepRec(Game.rec(names, this.prev)); }
  // onField: optional async callback after each field (for screen capture); the loop is run a field at a time then
  async stepRec(rec, onField = null) {
    for (let k = 0; k < 39; k++) this.prev[k] = rec[k];
    for (const q of keycmds(P, GMB, rec)) await this.cmd(q);
    let nf;
    if (!onField) { const r = await this.cmd("run 3000"); if (!r.startsWith("@hit")) throw new Error(`loop ${this.loops}: no process_keys (${r})`); nf = +r.split(" ")[1]; }
    else { nf = 0; for (let k = 0; ; k++) { const r = await this.cmd("run 1"); const passed = r.startsWith("@hit") ? +r.split(" ")[1] : 1; nf += passed; if (passed) await onField(this); if (r.startsWith("@hit")) break; if (k > 3000) throw new Error("no process_keys"); } }
    this.lastFields = nf; this.fields += nf;
    this.log.push(Buffer.from(rec)); this.loops++; this.s = await this.state(); return this.s;
  }
  async steps(names, n) { let s; for (let i = 0; i < n; i++) s = await this.step(names); return s; }
  keyBuf() { return Buffer.concat(this.log); }
  async replay(buf, cb = null) { for (let i = 0; i + 39 <= buf.length; i += 39) { await this.stepRec(buf.subarray(i, i + 39)); if (cb) await cb(this.s); } return this.s; }
  async screen(file) { return this.cmd(`screen ${file}`); }
  async state() {
    const b = await this.hex(`snapr ${h(BASE)} ${h(BLEN)}`); const at = (sym, len = 1) => b.subarray(sym - BASE, sym - BASE + len);
    const arr = (sym) => at(sym, 16);
    const X = arr(P.object_stack_x), XL = arr(P.object_stack_x_low), Y = arr(P.object_stack_y), YL = arr(P.object_stack_y_low);
    const T = arr(P.object_stack_type), VX = arr(P.object_stack_vel_x), VY = arr(P.object_stack_vel_y), F = arr(P.object_stack_flags), E = arr(P.object_stack_energy), TM = arr(P.object_stack_timer), SU = arr(P.object_stack_supporting), EX = arr(P.object_stack_extra), SPR = arr(P.object_stack_sprite);
    const pl = (await this.hex(`snapr ${h(P.player_object_number)} 1`))[0]; const zp = await this.hex("snap 0 100"); const hd = zp[ZP.held]; const sg = (v) => (v << 24) >> 24;
    const pans = await this.hex(`snapr ${h(P.scroll_offset_x)} 3`); const kc = await this.hex(`snapr ${h(P.keys_collected)} 14`);   // keys_collected: 0-5 keys, +9 the pistol, +&10/+&11 whistles one/two (&ff when collected; pin3 p12: 20 bytes read, was 10)
    const slots = []; for (let i = 0; i < 16; i++) slots.push({ i, type: T[i], x: X[i], xl: XL[i], y: Y[i], yl: YL[i], vx: sg(VX[i]), vy: sg(VY[i]), flags: F[i], energy: E[i], timer: TM[i], sup: SU[i], extra: EX[i], sprite: SPR[i] });
    const p = slots[pl]; const PX = p.x * 256 + p.xl, PY = p.y * 256 + p.yl, W = this.sw[p.sprite] || 0, Hh = this.sh[p.sprite] || 0;
    const we = at(P.weapon_energy, 6), weh = at(P.weapon_energy_h, 6);
    return { loops: this.loops, fields: this.lastFields, tf: this.fields, player: pl, px: p.x * 16 + (p.xl >> 4), py: p.y * 32 + (p.yl >> 3), X: PX, Y: PY, sprite: p.sprite, w: W, hgt: Hh, cx: (PX + (W >> 1)) / 16, cy: (PY + (Hh >> 1)) / 8, x: p.x, xl: p.xl, y: p.y, yl: p.yl, vx: p.vx, vy: p.vy,
      energy: p.energy, flags: p.flags, sup: p.sup, extra: p.extra, air: p.extra & 15, ground: (p.extra & 15) < 5, contact: !!(p.flags & 2), facing: zp[ZP.facing], left: !!(p.flags & 0x80), angle: zp[ZP.angle],
      fuel: weh[0] * 256 + we[0], wenergy: [...Array(6)].map((_, i) => weh[i] * 256 + we[i]),
      aim: zp[ZP.aim], aimv: zp[ZP.aimv], fangle: zp[0x34], water: !(zp[0x1f] & 0x80), crawl: zp[ZP.crawl], daze: zp[ZP.daze], nothrust: zp[ZP.nothrust], loopc: zp[ZP.loopc], panx: sg(pans[0]), pany: sg(pans[2]),
      held: hd & 0x80 ? -1 : hd, heldType: hd & 0x80 ? -1 : T[hd & 15], pockets_used: at(P.pockets_used)[0], current_weapon: at(P.current_weapon)[0], keys: [...kc], pistol: kc[9] === 0xff ? 1 : 0, slots };
  }
}
// a compact per-loop trace row (for metrics.mjs)
export const traceRow = (s, keys) => ({ l: s.loops, f: s.fields, px: s.px, py: s.py, cx: +s.cx.toFixed(2), cy: +s.cy.toFixed(2), lc: s.loopc, vx: s.vx, vy: s.vy, fu: s.fuel, a: s.air, c: s.contact ? 1 : 0, fa: s.left ? 1 : 0, e: s.energy, ht: s.heldType, pk: s.pockets_used, pan: [s.panx, s.pany], k: keys });
// key names down in a 39-byte record
export const recNames = (rec) => { const o = []; for (let k = 0; k < 39; k++) if (rec[k] & 0x80 && !o.includes(GAME[k])) o.push(GAME[k]); return o; };
