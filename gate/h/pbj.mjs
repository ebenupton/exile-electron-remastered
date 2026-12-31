// pbj.mjs -- drive the port's copy of the patched beebjit (port/beebjit: xpc/xfr settable)
// running either the original enhanced Exile or the banked port, for the regression
// stimulus.  Same command protocol as ../../harness/bj.mjs (replies start "@").
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline"; import crypto from "crypto";
const ROOT = (process.env.EXILE_BBC || (() => { throw new Error("EXILE_BBC: the directory of the beebjit harness (see check/README.md)"); })());   // not portable: beebjit, outside this repository
const CODE = { SPACE: 32, COMMA: 44, PERIOD: 46, AT: 64, CTRL: 132, TAB: 130, SHIFT: 133, LEFT: 148, RIGHT: 149, UP: 146, DOWN: 147 };
for (let i = 0; i < 10; i++) CODE["F" + i] = 136 + i;
export const keyCode = (k) => CODE[k] ?? k.charCodeAt(0);
const kline = (keys) => `xk ${keys.map(keyCode).join(" ")}`.trim();
const groups = new Set(); const killAll = () => { for (const p of groups) { try { process.kill(-p, "SIGKILL"); } catch (e) { } } groups.clear(); };
process.on("exit", killAll); for (const sig of ["SIGINT", "SIGTERM", "SIGHUP"]) process.on(sig, () => { killAll(); process.exit(1); });
// targets: the original disc (keys at &130D, loop at &19DA) and the port (from its symbols)
export function target(name) {
  if (name === "orig") return { disc: `${ROOT}/disc/Exile.ssd`, swram: [7], scan: 0x130d, loop: 0x19da };
  const s = fs.readFileSync(`${ROOT}/port/build/symbols.txt`, "utf8"); const g = (n) => +new RegExp(`'${n}':(\\d+)`).exec(s)[1];
  // (a SYNCKEYS build's interrupt never reaches its full scan: start at the synchronous one)
  const sync = new RegExp("'scan_keys_read':").test(s) && process.env.SYNCSCAN;
  return { disc: `${ROOT}/port/build/exile-port.ssd`, swram: [6, 7], bank: 6, scan: sync ? g("scan_keys_read") : g("irq_routine") + 0x130d - 0x12bb, loop: g("main_loop") };
}
export class PBJ {
  static async create(t) { const b = new PBJ(); b.t = t;
    const sw = t.swram.map((n) => `-swram ${n}`).join(" ");
    const cmd = `${ROOT}/port/beebjit/beebjit -0 ${t.disc} ${sw} -rom d ${ROOT}/bj/DFS-1.2.rom -headless -fast -accurate -mode inturbo -commands r <&0 2>/dev/null & while :; do sleep 100000; done`;
    fs.mkdirSync(`${ROOT}/port/build/bjd`, { recursive: true });
    b.p = spawn("/bin/sh", ["-c", cmd], { cwd: `${ROOT}/port/build/bjd`, stdio: ["pipe", "pipe", "ignore"], detached: true });
    groups.add(b.p.pid); b.waiters = []; b.lines = [];
    b.raw = []; readline.createInterface({ input: b.p.stdout }).on("line", (l) => { b.raw.push(l.slice(0, 160)); if (b.raw.length > 6) b.raw.shift(); if (l.includes("@w ")) { (b.ww = b.ww || []).push(`L${b.cur ?? ""} ${l.replace(/.*@w /, "")}`); return; } const mm = /@(m [0-9a-f]*|ok \w+|err \w+)$/.exec(l); if (!mm) return; const w = b.waiters.shift(); if (w) w(mm[0]); else b.lines.push(mm[0]); });
    const boot = fs.readFileSync(`${ROOT}/bj/boot2.txt`, "utf8").trim().split("\n").map((l) => l === "xgo 19da" ? `xgo ${t.loop.toString(16)}` : l === "xgo 130d" ? `xgo ${t.scan.toString(16)}` : l);
    b.send([...(t.bank !== undefined ? [`xbank ${t.bank}`] : []), `xpc ${t.scan.toString(16)}`, "xfr 4e00", ...boot, "xq 1", "xs 1", "xe"]);
    if (t.bank !== undefined) await b.reply();
    await b.reply(); await b.reply(); await b.reply(); return b; }   // xpc, xfr, xe: now at sample 0
  send(lines) { this.p.stdin.write(lines.join("\n") + "\n"); }
  reply() { return new Promise((r) => { if (this.lines.length) r(this.lines.shift()); else this.waiters.push(r); }); }
  async mem(addr, len) { this.send([`xm ${addr.toString(16)} ${len.toString(16)}`]); return Buffer.from((await this.reply()).slice(3), "hex"); }
  runList(list) { const out = []; let prev = null, n = 0; for (const k of list) { const l = kline(k); if (l !== prev) { if (n) out.push(prev, `xs ${n}`); prev = l; n = 0; } n++; } if (n) out.push(prev, `xs ${n}`); if (out.length) this.send(out); }
  // at the next top of the main loop: position, the game tables (&0800-&0B78, game_time's three
  // bytes there masked: it counts fields, and the port's fields per loop differ) and the screen
  async hashes(nextKeys = []) { this.send([kline(nextKeys), `xgo ${this.t.loop.toString(16)}`, "xc"]); const consumed = parseInt((await this.reply()).slice(3), 16) > 0;
    const a = await this.mem(0x800, 0x379), s = await this.mem(0x4000, 0x4000); a[0] = a[1] = a[2] = 0;
    const m = await this.mem(0x800, 0x100); const pos = [m[0x91] * 16 + (m[0x80] >> 4), m[0xb4] * 32 + (m[0xa3] >> 3)];
    return { pos, hash: crypto.createHash("md5").update(a).digest("hex"), screen: crypto.createHash("md5").update(s).digest("hex"), consumed, tables: a }; }
  close() { try { process.kill(-this.p.pid, "SIGKILL"); } catch (e) { } groups.delete(this.p.pid); }
}
