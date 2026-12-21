// objphase.mjs STEP label1 label2 ...: run both builds to object step STEP, then to each label in turn
// (by name: the original's address from its symbols, the port's from its own), comparing zero page
// (pointer bytes masked) and the tables &0800-&0B78 at each.
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
import { target } from "./pbj.mjs";
const STEP = +process.argv[2], labels = process.argv.slice(3);
const P = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/symbols.txt", "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const O = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/exile_disassembly/tmp/mc.syms", "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const addr = (S, n, port) => S[n] ?? (port ? S[n + "_C"] : undefined);
function emu(t, S, port) {
  const sw = t.swram.map((n) => `-swram ${n}`).join(" ");
  const p = spawn("/bin/sh", ["-c", `/Users/ebenupton/exile/port4/beebjit/beebjit -0 ${t.disc} ${sw} -rom d /Users/ebenupton/exile/bj/DFS-1.2.rom -headless -fast -accurate -mode inturbo -commands r`], { cwd: "/Users/ebenupton/exile/port4/build/bjd" });
  const e = { p, w: [], l: [] };
  readline.createInterface({ input: p.stdout }).on("line", (l) => { const m = /@m ([0-9a-f]*)$/.exec(l); if (!m) return; const b = Buffer.from(m[1], "hex"); const w = e.w.shift(); if (w) w(b); else e.l.push(b); });
  e.send = (ls) => p.stdin.write(ls.join("\n") + "\n"); e.get = () => new Promise((r) => { if (e.l.length) r(e.l.shift()); else e.w.push(r); });
  const boot = fs.readFileSync("/Users/ebenupton/exile/bj/boot2.txt", "utf8").trim().split("\n").filter((l) => !l.startsWith("xgo"));
  const po = addr(S, "process_object", port), no = addr(S, "next_object", port);
  const steps = []; for (let k = 0; k < STEP; k++) steps.push(`xgo ${po.toString(16)}`, `xgo ${no.toString(16)}`);
  e.send([...boot, `xgo ${t.loop.toString(16)}`, ...steps, `xgo ${po.toString(16)}`]); return e;
}
const A = emu(target("orig"), O, false), B = emu(target("port"), P, true);
const IGN = new Set([0x7d, 0x81, 0xa5]);
const cmp = async (what) => { for (const e of [A, B]) e.send(["xm 0 e0", "xm 800 379"]); const [za, ta, zb, tb] = [await A.get(), await A.get(), await B.get(), await B.get()]; ta[0] = ta[1] = ta[2] = tb[0] = tb[1] = tb[2] = 0;
  const d = []; for (let i = 0; i < 0xe0; i++) if (!IGN.has(i) && za[i] !== zb[i]) d.push(`z${i.toString(16)}:${za[i].toString(16)}/${zb[i].toString(16)}`);
  for (let i = 0; i < ta.length; i++) if (ta[i] !== tb[i]) d.push(`${(0x800 + i).toString(16)}:${ta[i].toString(16)}/${tb[i].toString(16)}`);
  console.log(what.padEnd(36), d.length ? d.slice(0, 20).join(" ") : "same"); };
await cmp("process_object");
for (const n of labels) { const a = addr(O, n, false), b = addr(P, n, true); if (a === undefined || b === undefined) { console.log("no label", n); continue; } A.send([`xgo ${a.toString(16)}`]); B.send([`xgo ${b.toString(16)}`]); await cmp(n); }
A.p.kill(); B.p.kill(); process.exit(0);
