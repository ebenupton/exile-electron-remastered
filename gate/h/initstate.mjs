// initstate.mjs: the game's first state, from the oracle (ORACLE=1 main/build.sh): its memory at the first entry to
// main_loop, before any of the game has run: zero page &00-&DF and the block the loader and the intro leave decrypted
// (background_strip_cache_sprite to sprite_and: &07F6-&0B78) -> build/min/init.bin (0xE0 + 0x383 bytes).
// main/mkgame.py puts the block into the Electron's bank image; the loader (and the test harness) set zero page.
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
const ROOT = (process.env.EXILE_BBC || (() => { throw new Error("EXILE_BBC: the directory of the beebjit harness (see check/README.md)"); })()), R = `${ROOT}/port/build/min`;
const s = fs.readFileSync(`${R}/o/symbols.txt`, "utf8"); const g = (n) => +new RegExp(`'${n}':(\\d+)`).exec(s)[1]; const h = (n) => n.toString(16);
const cmd = `${ROOT}/port/beebjit/beebjit -0 ${R}/o/exile.ssd -swram 6 -swram 7 -rom d ${ROOT}/bj/DFS-1.2.rom -headless -fast -accurate -mode inturbo -commands r <&0 2>/dev/null & while :; do sleep 100000; done`;
fs.mkdirSync(`${ROOT}/port/build/bjd`, { recursive: true });
const p = spawn("/bin/sh", ["-c", cmd], { cwd: `${ROOT}/port/build/bjd`, stdio: ["pipe", "pipe", "ignore"], detached: true });
const kill = () => { try { process.kill(-p.pid, "SIGKILL"); } catch (e) { } }; process.on("exit", kill);
const waiters = [], lines = [];
readline.createInterface({ input: p.stdout }).on("line", (l) => { const mm = /@(m [0-9a-f]*|ok \w+|err \w+)$/.exec(l); if (!mm) return; const w = waiters.shift(); if (w) w(mm[0]); else lines.push(mm[0]); });
const reply = () => new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); });
const boot = fs.readFileSync(`${ROOT}/bj/boot2.txt`, "utf8").trim().split("\n").filter((l) => l !== "xgo 130d").map((l) => l === "xgo 19da" ? `xgo ${h(g("main_loop"))}` : l);
p.stdin.write(["xbank 6", ...boot, "xq 1", "xm 0 e0"].join("\n") + "\n");
await reply(); const z = Buffer.from((await reply()).slice(3), "hex");
const a = g("background_strip_cache_sprite"), n = g("sprite_and") + 1 - a;
p.stdin.write(`xm ${h(a)} ${h(n)}\n`); const t = Buffer.from((await reply()).slice(3), "hex");
if (z.length !== 0xe0 || t.length !== n || a !== 0x7f6 || n !== 0x383) throw new Error(`initstate: got ${z.length}, ${t.length} bytes from &${h(a)}`);
fs.writeFileSync(`${R}/init.bin`, Buffer.concat([z, t]));
console.log(`init.bin: zero page and &${h(a)}-&${h(a + n - 1)}; player at ${t[0x891 - a]},${t[0x8b4 - a]}; screen ${z[0xc8]},${z[0xca]}`);
kill(); process.exit(0);
