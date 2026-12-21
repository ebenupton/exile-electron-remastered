// ctl.mjs: the stimulus's controller library for the minimal Electron build (build/min/e on build/min/elkx).
// Game: boot as elkrun does; loop 0 is the game's first process_keys (no keys before it); step(names) runs one
// game loop with those keys down (names: GAME's names, min/h/keys.mjs; "P" and "9" are two keys each: both set);
// every loop's 39-byte record is kept in log (bit 7 down, bit 6 down at the loop before: keysrec's format).
// state(): the player (player_object_number's slot), and the 16 object slots (type, x.xl, y.yl, velocity, flags, energy).
import { keycmds, keysetup, GAME } from "../h/keys.mjs";
import { spawn } from "child_process"; import fs from "fs"; import net from "net"; import readline from "readline";
const ROOT = "/Users/ebenupton/exile/port4", R = `${ROOT}/build/min`, B = process.env.BUILD || `${R}/e`;
const symf = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
export const P = symf(`${B}/symbols.txt`); const h = (n) => n.toString(16);
const PFB = 6, SPB = 5, GMB = 4; const BASE = P.game_time + 1, BLEN = 0x379;
const SCR = "/private/tmp/claude-501/-Users-ebenupton-exile/dc74e6d0-fe3f-4ad0-a4fc-a18ef6575404/scratchpad";
export class Game {
  static async create() { const g = new Game(); await g.boot(); return g; }
  async boot() {
    this.procs = new Set(); this.waiters = []; this.lines = [];
    this.ep = spawn(process.env.ELKX || `${R}/stim/elkx`, ["/Users/ebenupton/elkgame/roms"], { stdio: ["pipe", "pipe", "inherit"] }); this.procs.add(this.ep);
    readline.createInterface({ input: this.ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; const w = this.waiters.shift(); if (w) w(l); else this.lines.push(l); });
    process.on("exit", () => this.kill());
    await this.cmd("boot 2.5");
    await this.cmd(`rom ${PFB} 0 ${B}/PF.bin`); await this.cmd(`rom ${SPB} 0 ${B}/SP.bin`); await this.cmd(`rom ${GMB} 0 ${B}/GAME.rom`);
    const f = `${SCR}/minbanks-${process.pid}.bin`; fs.writeFileSync(f, Buffer.from([PFB, SPB, GMB, 7]));
    await this.cmd(`ram 1d00 ${B}/LOWIMG`); await this.cmd(`ram ${h(P.ld_start)} ${B}/LOADER.bin`); await this.cmd(`ram ${h(P.ld_bank)} ${f}`); fs.unlinkSync(f);
    await this.cmd(`type CALL&${h(P.ld_go).toUpperCase()}\\n`);
    await this.cmd(`bp ${h(P.process_keys)} ${GMB}`); for (const q of keysetup(P, GMB)) await this.cmd(q);
    const r = await this.cmd("run 3000"); if (!r.startsWith("@hit")) throw new Error("no first process_keys: " + r);
    this.log = []; this.prev = Buffer.alloc(39); this.loops = 0; this.s = await this.state();
  }
  cmd(l) { this.ep.stdin.write(l + "\n"); return new Promise((r) => { if (this.lines.length) r(this.lines.shift()); else this.waiters.push(r); }); }
  // fork: the emulator forks (its whole machine is copied); returns a controller for the child with the same API.
  // The child reads commands from `${base}.in` and writes replies to `${base}.out` (two FIFOs). close() ends it.
  async fork() {
    const base = `${SCR}/fork-${process.pid}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    const r = await this.cmd(`fork ${base}`); const pid = +r.split(" ")[1];
    if (!pid) throw new Error("fork failed: " + r);
    const c = Object.create(Game.prototype);
    Object.assign(c, { prev: Buffer.from(this.prev), log: this.log.slice(), loops: this.loops, s: this.s, pid, base, procs: new Set(), waiters: [], lines: [] });
    // FIFOs opened synchronously (Node's side first: the child opens .in for reading, then .out for writing), then
    // used as non-blocking sockets (libuv's epoll), so that many children do not exhaust the thread pool.
    c.fin = fs.openSync(`${base}.in`, "w"); c.fout = fs.openSync(`${base}.out`, "r");
    const sin = new net.Socket({ fd: c.fin, readable: false, writable: true }); sin.on("error", () => {});
    const sout = new net.Socket({ fd: c.fout, readable: true, writable: false }); sout.on("error", () => {});
    readline.createInterface({ input: sout }).on("line", (l) => { if (!l.startsWith("@")) return; const w = c.waiters.shift(); if (w) w(l); else c.lines.push(l); });
    c.cmd = (l) => { sin.write(l + "\n"); return new Promise((res) => { if (c.lines.length) res(c.lines.shift()); else c.waiters.push(res); }); };
    c.close = () => new Promise((res) => { sin.end("exit\n", () => { sout.destroy(); for (const f of [`${base}.in`, `${base}.out`]) try { fs.unlinkSync(f); } catch (e) { } res(); }); });
    return c;
  }
  async hex(c) { return Buffer.from((await this.cmd(c)).slice(3), "hex"); }
  kill() { for (const p of this.procs) { try { p.kill("SIGKILL"); } catch (e) { } } this.procs.clear(); }
  // one game loop with these keys (names) down; returns the state after it
  async step(names = []) {
    for (const nm of names) if (!GAME.includes(nm)) throw new Error(`step: unknown key name ${JSON.stringify(nm)} (keys: ${GAME.join(" ")})`);
    const want = new Set(names); const rec = Buffer.alloc(39);
    for (let k = 0; k < 39; k++) { const d = want.has(GAME[k]) ? 1 : 0; rec[k] = (d << 7) | ((this.prev[k] >> 7) << 6); }
    return this.stepRec(rec);
  }
  // one game loop with a 39-byte record (keysrec's format), as it is
  async stepRec(rec) {
    for (let k = 0; k < 39; k++) this.prev[k] = rec[k];
    for (const q of keycmds(P, GMB, rec)) await this.cmd(q);
    const r = await this.cmd("run 3000"); if (!r.startsWith("@hit")) throw new Error(`loop ${this.loops}: no process_keys (${r})`);
    this.log.push(Buffer.from(rec)); this.loops++; this.s = await this.state(); return this.s;
  }
  async steps(names, n) { let s; for (let i = 0; i < n; i++) s = await this.step(names); return s; }
  // step with names until pred(state) holds (checked after each loop); false if max loops pass first
  async until(names, pred, max = 500) { for (let i = 0; i < max; i++) { if (pred(this.s)) return true; await this.step(typeof names === "function" ? names(this.s) : names); } return pred(this.s); }
  // the keys this run has been given, as a buffer (39 bytes a loop)
  keyBuf() { return Buffer.concat(this.log); }
  // replay a key file's records (39 bytes a loop) from the current state
  async replay(buf) { for (let i = 0; i + 39 <= buf.length; i += 39) await this.stepRec(buf.subarray(i, i + 39)); return this.s; }
  // the state: the player, and the object slots
  async state() {
    const b = await this.hex(`snapr ${h(BASE)} ${h(BLEN)}`); const at = (sym, len = 1) => b.subarray(sym - BASE, sym - BASE + len);
    const arr = (sym) => at(sym, 16);
    const X = arr(P.object_stack_x), XL = arr(P.object_stack_x_low), Y = arr(P.object_stack_y), YL = arr(P.object_stack_y_low);
    const T = arr(P.object_stack_type), VX = arr(P.object_stack_vel_x), VY = arr(P.object_stack_vel_y), F = arr(P.object_stack_flags), E = arr(P.object_stack_energy), TM = arr(P.object_stack_timer);
    const pl = (await this.hex(`snapr ${h(P.player_object_number)} 1`))[0]; const zp = await this.hex("snap dd 1"); const hd = zp[0]; const sg = (v) => (v << 24) >> 24;
    const slots = []; for (let i = 0; i < 16; i++) slots.push({ i, type: T[i], x: X[i], xl: XL[i], y: Y[i], yl: YL[i], vx: sg(VX[i]), vy: sg(VY[i]), flags: F[i], energy: E[i], timer: TM[i] });
    const p = slots[pl];
    return { loops: this.loops, player: pl, px: p.x * 16 + (p.xl >> 4), py: p.y * 32 + (p.yl >> 3), x: p.x, xl: p.xl, y: p.y, yl: p.yl, vx: p.vx, vy: p.vy,
      energy: p.energy, flags: p.flags, held: hd & 0x80 ? -1 : hd, heldType: hd & 0x80 ? -1 : T[hd & 15], pockets_used: at(P.pockets_used)[0], current_weapon: at(P.current_weapon)[0], slots };
  }
}

// flyTo(tx, ty): reactive control toward a point (px, py units: x*16+xl/16, y*32+yl/8). Each loop: the horizontal
// velocity is steered toward a target that shrinks with the distance (W east, Q west); the vertical toward a target
// (P thrusts up, L thrusts down, gravity pulls down). Returns true once within tol px and nearly still.
export async function flyTo(g, tx, ty, { tol = 3, max = 600, kx = 0.8, ky = 0.8, vmax = 20, vtol = 2, still = 0 } = {}) {
  for (let n = 0; n < max; n++) {
    const s = g.s; const dx = tx - s.px, dy = ty - s.py;
    if (Math.abs(dx) <= tol && Math.abs(dy) <= tol && Math.abs(s.vx) <= 1 + still && Math.abs(s.vy) <= 1 + still) return true;
    const cl = (v) => Math.max(-vmax, Math.min(vmax, v));
    const wx = cl(kx * dx), wy = cl(ky * dy); const names = [];
    if (s.vx < wx - vtol) names.push("W"); else if (s.vx > wx + vtol) names.push("Q");
    if (s.vy > wy + vtol) names.push("P"); else if (s.vy < wy - vtol) names.push("L");
    await g.step(names);
  }
  return false;
}
export const KEYS = GAME;
