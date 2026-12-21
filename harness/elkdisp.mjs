// elkdisp.mjs [N]: the Electron build against its BBC Micro oracle (NARROW, NOSOUND) from start-up,
// with no keys, compared at every object handler dispatch (dispatch_cold, in main RAM in both):
// zero page (masked as elkloop.mjs) and &0800-&0B78.  Finds the first difference of the game logic.
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
import { ELK } from "./elk.mjs";
const ROOT = "/Users/ebenupton/exile"; const h = (n) => n.toString(16); const N = +(process.argv[2] || 100000);
const PB = JSON.parse(fs.readFileSync(`${ROOT}/port/build/symbols.txt`, "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const ST = `${ROOT}/port/build/oracle-state.bin`;
await new Promise((res, rej) => { const q = spawn("node", [`${ROOT}/port/harness/getstate.mjs`, ST, ST + ".dec"], { stdio: "inherit" }); q.on("exit", (c) => c ? rej(new Error("getstate")) : res()); });
const cmd = `${ROOT}/port/beebjit/beebjit -0 ${ROOT}/port/build/exile-port.ssd -swram 6 -swram 7 -rom d ${ROOT}/bj/DFS-1.2.rom -headless -fast -accurate -mode inturbo -commands r <&0 2>/dev/null & while :; do sleep 100000; done`;
const p = spawn("/bin/sh", ["-c", cmd], { cwd: `${ROOT}/port/build/bjd`, stdio: ["pipe", "pipe", "ignore"], detached: true });
process.on("exit", () => { try { process.kill(-p.pid, "SIGKILL"); } catch (e) { } });
const W = []; const L = []; readline.createInterface({ input: p.stdout }).on("line", (l) => { const m = /@(m [0-9a-f]*|ok \w+)$/.exec(l); if (!m) return; const w = W.shift(); if (w) w(m[0]); else L.push(m[0]); });
const reply = () => new Promise((r) => { if (L.length) r(L.shift()); else W.push(r); });
const send = (ls) => p.stdin.write(ls.join("\n") + "\n");
const bmem = async (a, n) => { send([`xm ${h(a)} ${h(n)}`]); return Buffer.from((await reply()).slice(3), "hex"); };
const boot = fs.readFileSync(`${ROOT}/bj/boot2.txt`, "utf8").trim().split("\n").filter((l) => !l.startsWith("xgo"));
send([...boot, `xgo ${h(PB.intro1)}`]);
const C = await ELK.create({ state: ST, decrypted: ST + ".dec" }); await C.cmd(`bp ${h(C.P.dispatch_cold)} 99`);
const IGN = new Set([0x7d, 0x81, 0xa5, 0x9b, 0x9c, 0x23, 0x26, 0x6a, 0x6b, 0x8f, 0x90, 0x93, 0x94, 0xb0, 0xb1, 0xb3]);
let prev = null;
for (let k = 0; k < N; k++) {
  send(["xt 1", `xgo ${h(PB.dispatch_cold)}`]);
  const r = await C.cmd("run 2000"); if (!r.startsWith("@hit")) { console.log(`dispatch ${k}: the Electron did not get there (${r})`); break; }
  const [zb, tb, zc, tc] = [await bmem(0, 0xe0), await bmem(0x800, 0x379), await C.snap(0, 0xe0), await C.snap(0x800, 0x379)];
  if (C.P.object_stack_type >= 0x8000) (await C.romm(4, C.P.object_stack_type & 0x3fff, 0x126)).copy(tc, 0x60);   // (the object stack in the hot bank: elkhot)
  tb[0] = tb[1] = tb[2] = tc[0] = tc[1] = tc[2] = 0;
  const d = []; for (let q = 0; q < 0xe0; q++) if (!IGN.has(q) && zb[q] !== zc[q]) d.push(`z${h(q)}:${h(zb[q])}/${h(zc[q])}`);
  for (let q = 0; q < tb.length; q++) if (tb[q] !== tc[q]) d.push(`${h(0x800 + q)}:${h(tb[q])}/${h(tc[q])}`);
  if (d.length && process.env.PEEK) { for (const [n, a, ln] of JSON.parse(process.env.PEEK)) { const pa = PB[a] ?? parseInt(a, 16), pc = C.P[a] ?? parseInt(a, 16); console.log(n, (await bmem(pa, ln)).toString("hex"), (await C.snap(pc, ln)).toString("hex")); } }
  if (d.length) { console.log(`dispatch ${k}: ${d.length} differ (BBC/Electron): ${d.slice(0, 40).join(" ")}`); if (prev) console.log(`  (dispatch ${k - 1} agreed; loop counter z6 ${zb[6]})`); break; }
  prev = true; if (k % 500 === 0) console.log(`dispatch ${k} agrees (z6 ${zb[6]})`);
}
C.close(); process.exit(0);
