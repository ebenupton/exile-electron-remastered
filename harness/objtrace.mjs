// objtrace.mjs STEP [N]: run both builds to the start of object step STEP (as objstep.mjs), trace N
// instructions each, map PCs to routine names (the port's _C suffix, stubs and glue dropped), and
// print where the two sequences of routines first differ.
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
import { target } from "./pbj.mjs";
const STEP = +process.argv[2], N = +(process.argv[3] || 3000), START = process.argv[4] || "process_object";
const symsP = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/symbols.txt", "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const symsO = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/exile_disassembly/tmp/mc.syms", "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const ORIG = { next_object: 0x1e43, process_object: 0x1a3b, start: symsO[START] }, PORT = { next_object: symsP.next_object, process_object: symsP.process_object, start: symsP[START] ?? symsP[START + "_C"] };
const tab = (syms, filt) => Object.entries(syms).filter(([n, a]) => filt(n, a) && !/^[A-Z_]+$/.test(n) && !/^[LM][0-9A-F]{4}(_C)?$/.test(n) && !n.startsWith("p_")).map(([n, a]) => [a, n]).sort((x, y) => x[0] - y[0]);
symsO.irq_sample_tick = 0x129b; symsO.L12A3x = 0x12a3;
const TO = tab(symsO, () => true), TH = tab(symsP, (n) => !n.endsWith("_C")), TC = tab(symsP, (n, a) => n.endsWith("_C") || a < symsP.COMMON_END);
const find = (t, pc) => { let lo = 0, hi = t.length - 1, r = null; while (lo <= hi) { const m = (lo + hi) >> 1; if (t[m][0] <= pc) { r = t[m][1]; lo = m + 1; } else hi = m - 1; } return r; };
function emu(t, trace) {
  const sw = t.swram.map((n) => `-swram ${n}`).join(" ");
  const p = spawn("/bin/sh", ["-c", `/Users/ebenupton/exile/port4/beebjit/beebjit -0 ${t.disc} ${sw} -rom d /Users/ebenupton/exile/bj/DFS-1.2.rom -headless -fast -accurate -mode inturbo -commands r`], { cwd: "/Users/ebenupton/exile/port4/build/bjd" });
  const out = []; let done; const fin = new Promise((r) => done = r);
  readline.createInterface({ input: p.stdout }).on("line", (l) => { const m = /@t (\w+) A=(\w+) X=(\w+) Y=(\w+) S=\w+ P=(\w+) R=(\w+)/.exec(l); if (m) { out.push([parseInt(m[1], 16), m[6], m[2], m[3], m[4], m[5]]); if (out.length >= N) { p.kill(); done(); } } });
  const boot = fs.readFileSync("/Users/ebenupton/exile/bj/boot2.txt", "utf8").trim().split("\n").filter((l) => !l.startsWith("xgo"));
  const steps = []; for (let k = 0; k < STEP; k++) steps.push(`xgo ${trace.process_object.toString(16)}`, `xgo ${trace.next_object.toString(16)}`);
  p.stdin.write([...boot, `xgo ${t.loop.toString(16)}`, ...steps, `xgo ${trace.process_object.toString(16)}`, `xgo ${trace.start.toString(16)}`, `xt ${N.toString(16)}`].join("\n") + "\n");
  return fin.then(() => out);
}
const [A, B] = await Promise.all([emu(target("orig"), ORIG), emu(target("port"), PORT)]);
const glue = new Set(["toH", "toC", "dispatch_cold", "back_to_H", "dc_lo", "dc_hi"]);
const IRQ = new Set(["OS", "irq_routine", "irq_sample_tick", "increment_game_time", "increment_game_time_X", "process_sound", "push_sound_to_chip", "leave_interrupt", "push_palette_register_data", "L12A3x", "smp_next_byte", "smp_prepare_byte", "smp_do_low_nybble", "smp_low_nybble", "smp_silence", "smp_playback_done"]);
const na = A.map(([pc]) => pc >= 0xc000 ? "OS" : find(TO, pc)), nb = B.map(([pc, r]) => pc >= 0xc000 ? "OS" : (r === "07" && pc >= 0x8000 ? find(TC, pc) : find(TH, pc))).map((n) => n && n.replace(/_C$/, ""));
const fa = [], fb = [], ra = [], rb = []; na.forEach((n, i) => { if (!IRQ.has(n) && fa[fa.length - 1] !== n) { fa.push(n); ra.push(A[i]); } });
for (let i = 0; i < nb.length; i++) { const n = nb[i]; if (glue.has(n) || IRQ.has(n) || (n && n.startsWith("xh_")) || (B[i][0] >= 0x2200 && B[i][0] < 0x2700)) continue; if (fb[fb.length - 1] !== n) { fb.push(n); rb.push(B[i]); } }
let i = 0; while (i < fa.length && i < fb.length && fa[i] === fb[i]) i++;
let j = 0; while (j < i && ra[j][2] === rb[j][2] && ra[j][3] === rb[j][3] && ra[j][4] === rb[j][4]) j++;
if (j < i) { console.log("registers first differ at step", j, fa[j]); for (let k = Math.max(0, j - 6); k <= Math.min(i - 1, j + 3); k++) console.log("  ", fa[k], "orig A,X,Y", ra[k].slice(2, 5).join(","), " port", rb[k].slice(2, 5).join(","), " pc", ra[k][0].toString(16), rb[k][0].toString(16)); }
console.log("routines agree for", i, "steps; then:\n orig:", fa.slice(Math.max(0, i - 4), i + 10).join(" > "), "\n port:", fb.slice(Math.max(0, i - 4), i + 10).join(" > "));
process.exit(0);
