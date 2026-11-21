// elk.mjs -- drive elkx (port/elkemu: an Electron on Clock Signal's core) running the Electron
// build of Exile (build/elk-*).  ELK.create() boots the OS, loads the banks (hot, cold with the
// common area, the engine), stashes the low image at &4000 and CALLs the boot stub, which copies
// it down and starts (src/elk.6502 elk_start).
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
const ROOT = "/Users/ebenupton/exile/port";
export const WORLD = !!process.env.WORLD; export const PF = !!process.env.PF;   // (PF: the playfield bank's demo, port/pf)
const symf = (f) => JSON.parse(fs.readFileSync(f, "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
export const elkSyms = () => PF ? { ...symf(`${ROOT}/build/pf/symbols.txt`), ...symf(`${ROOT}/build/pf/demo-symbols.txt`), ...Object.fromEntries(fs.readFileSync(`${ROOT}/build/pf/engine.6502`, "utf8").split("\n").map((l) => /^(\w+) = &(\w+)/.exec(l)).filter(Boolean).map((m) => [m[1], parseInt(m[2], 16)])) } : JSON.parse(fs.readFileSync(WORLD ? `${ROOT}/build/world/symbols.txt` : `${ROOT}/build/elk-symbols.txt`, "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const procs = new Set(); const killAll = () => { for (const p of procs) { try { p.kill("SIGKILL"); } catch (e) { } } procs.clear(); };
process.on("exit", killAll); for (const sig of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(sig, () => { killAll(); process.exit(1); });
export const HBANK = 4, CBANK = 5, EBANK = 6;
export class ELK {
  static async create(opts = {}) {
    const e = new ELK(); e.P = elkSyms();
    e.p = spawn(`${ROOT}/elkemu/elkx`, ["/Users/ebenupton/elkgame/roms"], { stdio: ["pipe", "pipe", "inherit"] }); procs.add(e.p);
    e.waiters = []; e.lines = [];
    readline.createInterface({ input: e.p.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; if (l.startsWith("@err")) console.error("elkx:", l); const w = e.waiters.shift(); if (w) w(l); else e.lines.push(l); });
    if (PF) { await e.cmd("boot 2.5"); let img = `${ROOT}/build/pf/PFDEMO`;
      if (process.env.PFX0 || process.env.PFY0) { const d = Buffer.from(fs.readFileSync(img)); if (process.env.PFX0) d[e.P.d_x0 + 1 - 0x1d00] = +process.env.PFX0; if (process.env.PFY0) d[e.P.d_y0 + 1 - 0x1d00] = +process.env.PFY0; img = `${process.env.PICTMP || "/tmp"}/pfdemo-start.bin`; fs.writeFileSync(img, d); }   // (the demo's first square)
      await e.cmd(`ram 1d00 ${img}`); await e.cmd("type CALL&1D00\\n"); return e; }
    if (WORLD) { await e.cmd("boot 2.5"); await e.cmd(`ram 1d00 ${ROOT}/build/world/WORLD`); await e.cmd("type CALL&1D00\\n"); return e; }   // (the world scroller: one program, its own loader)
    const B = `${ROOT}/build`, tmp = `${B}/elk-cold.bin`;
    const hot = fs.readFileSync(`${B}/elk-EXH.bin`), cold = fs.readFileSync(`${B}/elk-EXC.bin`), ce = e.P.COMMON_END - 0x8000;
    const pre = Buffer.from(hot.subarray(0, ce)); pre.fill(0, 0, 0x100);   // (the common area; &8000-&80FF zero in the banks the plotter pages: hot's own is its hot0 area)
    fs.writeFileSync(tmp, Buffer.concat([pre, cold]));
    await e.cmd("boot 2.5");
    await e.cmd(`rom ${HBANK} 0 ${B}/elk-EXH.bin`); await e.cmd(`rom ${CBANK} 0 ${tmp}`); await e.cmd(`rom ${EBANK} 0 ${B}/elk-ENG.bin`); if (fs.existsSync(`${B}/elk-ENGX.bin`)) await e.cmd(`rom ${EBANK} ${((e.P.es_kt ?? 0xA800) - 0x8000).toString(16)} ${B}/elk-ENGX.bin`);   /* (the engine bank's extension at &A800: src/engr.6502) */ if (fs.existsSync(`${B}/elk-EXK.bin`)) { const tk = tmp + ".k"; fs.writeFileSync(tk, Buffer.concat([pre, fs.readFileSync(`${B}/elk-EXK.bin`)])); await e.cmd(`rom 7 0 ${tk}`); }   // the kernel bank
    await e.cmd(`ram 3000 ${B}/elk-EXL.bin`); await e.cmd(`ram 5f00 ${B}/elk-BOOT.bin`);
    if (opts.state) await e.cmd(`ram ${(0x3000 + e.P.elk_state - e.P.LOW_START).toString(16)} ${opts.state}`);   // the oracle's supervisor state
    if (process.env.ELKWW) await e.cmd(`ww ${process.env.ELKWW} 0 ffff 0`);   // (a store watch from the very start)
    await e.cmd("type CALL&5F00\\n");
    if (opts.decrypted) {   // the oracle's decrypted state, given at the end of intro1's decryption
      const d = fs.readFileSync(opts.decrypted).toString("hex");
      await e.cmd(`bp ${e.P.teleport_fallback_wrong.toString(16)} 99`); await e.cmd(`put 7f8 ${d}`);
      const r = await e.cmd("run 1000"); if (!r.startsWith("@hit")) throw new Error("elk: no intro1 " + r);
      await e.cmd("bp ffff 99");
    }
    return e;
  }
  send(l) { this.p.stdin.write(l + "\n"); }
  reply() { return new Promise((r) => { if (this.lines.length) r(this.lines.shift()); else this.waiters.push(r); }); }
  async cmd(l) { this.send(l); return this.reply(); }
  async mem(a, n) { return Buffer.from((await this.cmd(`mem ${a.toString(16)} ${n.toString(16)}`)).slice(3), "hex"); }
  async snap(a, n) { return Buffer.from((await this.cmd(`snap ${a.toString(16)} ${n.toString(16)}`)).slice(3), "hex"); }
  async romm(s, a, n) { return Buffer.from((await this.cmd(`romm ${s} ${a.toString(16)} ${n.toString(16)}`)).slice(3), "hex"); }
  async regs() { const f = (await this.cmd("regs")).split(" "); return { pc: parseInt(f[1], 16), a: f[2], x: f[3], y: f[4], s: f[5], p: f[6], slot: +f[7], fields: +f[8], v: +f[9], hc: +f[10] }; }
  close() { try { this.p.kill("SIGKILL"); } catch (e) { } procs.delete(this.p); }
}
