// storediff.mjs STEP N [START]: trace both builds from START (default handle_current_object) in object
// step STEP for N instructions, decode every store to game state (zero page &00-&DF but the pointer
// bytes, and &0200-&0B78), drop the IRQ's, and report the first store that differs.
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
import { target, keyCode } from "./pbj.mjs";
const STEP = +process.argv[2], N = +(process.argv[3] || 20000), START = process.argv[4] || "handle_current_object";
const P = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/symbols.txt", "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const O = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/exile_disassembly/tmp/mc.syms", "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const tab = (S, f) => Object.entries(S).filter(([n, a]) => f(n, a) && !/^[A-Z_]+$/.test(n) && !/^[LM][0-9A-F]{4}(_C)?$/.test(n) && !n.startsWith("p_")).map(([n, a]) => [a, n]).sort((x, y) => x[0] - y[0]);
const TO = tab(O, () => true), TH = tab(P, (n) => !n.endsWith("_C")), TC = tab(P, (n, a) => n.endsWith("_C") || a < P.COMMON_END);
const find = (t, pc) => { let lo = 0, hi = t.length - 1, r = null; while (lo <= hi) { const m = (lo + hi) >> 1; if (t[m][0] <= pc) { r = t[m][1]; lo = m + 1; } else hi = m - 1; } return r; };
const irqO = [[0x1192, 0x14d2], [0x99ec, 0x9abc], [0x129b, 0x12bb]];
const irqP = [[P.irq_sample_tick, P.leave_interrupt + 6], [P.smp_play, P.push_palette_register_data + 20]].filter(([a, b]) => a < b);
const lowIrqP = (pc) => pc >= P.sound_max_channels && pc < P.game_paused;   // the low area's sound/keys/IRQ run
function emu(t, S, port) {
  const sw = t.swram.map((n) => `-swram ${n}`).join(" ");
  const p = spawn("/bin/sh", ["-c", `/Users/ebenupton/exile/port4/beebjit/beebjit -0 ${t.disc} ${sw} -rom d /Users/ebenupton/exile/bj/DFS-1.2.rom -headless -fast -accurate -mode inturbo -commands r`], { cwd: "/Users/ebenupton/exile/port4/build/bjd" });
  const out = []; let done; const fin = new Promise((r) => done = r);
  readline.createInterface({ input: p.stdout }).on("line", (l) => { const m = /@t (\w+) A=(\w+) X=(\w+) Y=(\w+) S=(\w+) P=\w+ R=(\w+) irq=(\d) I=(\w\w)(\w\w)(\w\w) Z=(\w\w)(\w\w)/.exec(l); if (m) { out.push(m.slice(1).map((v) => parseInt(v, 16))); if (out.length >= N) { p.kill(); done(); } } });
  const boot = fs.readFileSync("/Users/ebenupton/exile/bj/boot2.txt", "utf8").trim().split("\n").filter((l) => !l.startsWith("xgo"));
  const a = (n) => (S[n] ?? S[n + "_C"]).toString(16);
  const steps = []; for (let k = 0; k < STEP; k++) steps.push(`xgo ${a("process_object")}`, `xgo ${a("next_object")}`);
  if (process.env.SAMPLE) {
    const keys = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/stim.keys.json")).keys.slice(0, +process.env.SAMPLE);
    const kl = (k) => `xk ${k.map(keyCode).join(" ")}`.trim(); const run = []; let prev = null, n = 0;
    for (const k of keys) { const l = kl(k); if (l !== prev) { if (n) run.push(prev, `xs ${n}`); prev = l; n = 0; } n++; } if (n) run.push(prev, `xs ${n}`);
    p.stdin.write([...boot, `xpc ${t.scan.toString(16)}`, "xfr 4e00", `xgo ${t.loop.toString(16)}`, `xgo ${t.scan.toString(16)}`, "xq 1", "xs 1", ...run, `xgo ${a(START)}`, `xt ${N.toString(16)}`].join("\n") + "\n");
  } else
  p.stdin.write([...boot, `xgo ${t.loop.toString(16)}`, ...steps, `xgo ${a("process_object")}`, `xgo ${a(START)}`, `xt ${N.toString(16)}`].join("\n") + "\n");
  return fin.then(() => out);
}
const ST = { 0x85: ["zp", "A"], 0x86: ["zp", "X"], 0x84: ["zp", "Y"], 0x95: ["zpx", "A"], 0x94: ["zpx", "Y"], 0x96: ["zpy", "X"], 0x8d: ["abs", "A"], 0x8e: ["abs", "X"], 0x8c: ["abs", "Y"], 0x9d: ["absx", "A"], 0x99: ["absy", "A"], 0x91: ["indy", "A"],
  0xe6: ["zp", "?"], 0xc6: ["zp", "?"], 0x06: ["zp", "?"], 0x46: ["zp", "?"], 0x26: ["zp", "?"], 0x66: ["zp", "?"], 0xf6: ["zpx", "?"], 0xd6: ["zpx", "?"], 0x16: ["zpx", "?"], 0x56: ["zpx", "?"], 0x36: ["zpx", "?"], 0x76: ["zpx", "?"],
  0xee: ["abs", "?"], 0xce: ["abs", "?"], 0x0e: ["abs", "?"], 0x4e: ["abs", "?"], 0x2e: ["abs", "?"], 0x6e: ["abs", "?"], 0xfe: ["absx", "?"], 0xde: ["absx", "?"], 0x1e: ["absx", "?"], 0x5e: ["absx", "?"], 0x3e: ["absx", "?"], 0x7e: ["absx", "?"] };
const IGN = new Set([0x7d, 0x81, 0xa5, 0x9b, 0x9c]);
function stores(tr, isIrq) {
  const out = [];
  for (let ti = 0; ti < tr.length; ti++) { const [pc, a, x, y, s, r, irq, op, o1, o2, z1, z2] = tr[ti];
    const st = ST[op]; if (!st || irq || isIrq(pc, r)) continue;
    let ea; switch (st[0]) { case "zp": ea = o1; break; case "zpx": ea = (o1 + x) & 255; break; case "zpy": ea = (o1 + y) & 255; break; case "abs": ea = o1 | o2 << 8; break;
      case "absx": ea = ((o1 | o2 << 8) + x) & 0xffff; break; case "absy": ea = ((o1 | o2 << 8) + y) & 0xffff; break; case "indy": ea = ((z1 | z2 << 8) + y) & 0xffff; break; }
    if (process.env.WATCH) { const [lo, hi] = process.env.WATCH.split('-').map((v) => parseInt(v, 16)); if (ea >= lo && ea < hi) console.log('WATCH', r, pc.toString(16), ea.toString(16), st[1] === 'A' ? a : st[1] === 'X' ? x : st[1] === 'Y' ? y : -1, 'ti', ti); }
    if (!((ea < 0xe0 && !IGN.has(ea)) || (ea >= 0x200 && ea < 0xb79))) continue;
    out.push({ ti, pc, r, ea, v: st[1] === "A" ? a : st[1] === "X" ? x : st[1] === "Y" ? y : -1 });
  }
  return out;
}
const [A, B] = await Promise.all([emu(target("orig"), O, false), emu(target("port"), P, true)]);
const inR = (pc, rs) => rs.some(([a, b]) => pc >= a && pc < b);
const sa = stores(A, (pc) => inR(pc, irqO) || pc >= 0xc000), sb = stores(B, (pc) => inR(pc, irqP) || lowIrqP(pc) || pc >= 0xc000);
let i = 0; while (i < sa.length && i < sb.length && sa[i].ea === sb[i].ea && (sa[i].v === sb[i].v || sa[i].v < 0)) i++;
console.log(`stores agree for ${i} (of ${sa.length} / ${sb.length})`);
for (let k = Math.max(0, i - 3); k < i + +(process.env.CTX || 4); k++) console.log("  orig", sa[k] && `${find(TO, sa[k].pc)} ${sa[k].ea.toString(16)}=${sa[k].v.toString(16)}`.padEnd(40), "port", sb[k] && `${find(sb[k].r === 7 && sb[k].pc >= 0x8000 ? TC : TH, sb[k].pc)} ${sb[k].ea.toString(16)}=${sb[k].v.toString(16)}`);

if (process.env.DUMP && sa[i] && sb[i]) {
  const show = (tr, ti, T) => { for (let k = Math.max(0, ti - +process.env.DUMP); k <= ti; k++) { const [pc, a, x, y, s, r, irq, op, o1, o2, z1, z2] = tr[k]; if (irq) continue;
    console.log("   ", pc.toString(16).padStart(4), (T(pc, r) || "").padEnd(28), `A=${a.toString(16)} X=${x.toString(16)} Y=${y.toString(16)} P? op=${op.toString(16)} ${o1.toString(16)} ${o2.toString(16)} Z=${z2.toString(16)}${z1.toString(16).padStart(2,"0")}`); } };
  console.log("orig:"); show(A, sa[i].ti, (pc) => find(TO, pc)); console.log("port:"); show(B, sb[i].ti, (pc, r) => find(r === 7 && pc >= 0x8000 ? TC : TH, pc));
}

process.exit(0);
