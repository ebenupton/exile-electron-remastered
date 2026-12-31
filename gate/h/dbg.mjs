// dbg.mjs FIELDS: (debugging) start as elkrun does, run to the first process_keys, then FIELDS more; show where the foreground is
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
const ROOT = new URL("../..", import.meta.url).pathname.replace(/\/$/, ""), R = `${ROOT}/build/min`, B = `${R}/e`;
const symf = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
const P = symf(`${B}/symbols.txt`); const h = (n) => n.toString(16); const names = Object.entries(P).filter(([n, a]) => a >= 0x400).sort((a, b) => a[1] - b[1]);
const near = (a) => { let best = null; for (const [n, v] of names) { if (v > a) break; best = [n, v]; } return best ? `${best[0]}+${a - best[1]}` : h(a); };
const ep = spawn(new URL("../../emu/build/elkx", import.meta.url).pathname, [new URL("../../emu/build/roms", import.meta.url).pathname], { stdio: ["pipe", "pipe", "inherit"] }); process.on("exit", () => ep.kill("SIGKILL"));
const waiters = [], lines = []; let multi = [];
readline.createInterface({ input: ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; if (l.startsWith("@tr") || l.startsWith("@w ")) { multi.push(l); return; } const w = waiters.shift(); if (w) w(l); else lines.push(l); });
const cmd = (l) => { ep.stdin.write(l + "\n"); return new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); };
await cmd("boot 2.5"); await cmd(`rom 6 0 ${B}/PF.bin`); await cmd(`rom 5 0 ${B}/SP.bin`); await cmd(`rom 4 0 ${B}/GAME.rom`); await cmd(`ram 1d00 ${B}/LOWIMG`); await cmd(`ram ${h(P.ld_start)} ${B}/LOADER.bin`); await cmd(`type CALL&${h(P.ld_go).toUpperCase()}\\n`);
await cmd(`bp ${h(P[process.env.BP || "process_keys"])} 4`); console.log(await cmd("run 600"));
for (let k = 1; k < +(process.env.HITS || 1); k++) console.log(await cmd("run 3000"));
await cmd("bp ffff 99"); if (process.env.WILD) { const [a, b, sl] = process.env.WILD.split(":"); await cmd(`wild ${a} ${b} ${sl}`); console.log(await cmd(`run ${process.argv[2] || 50}`)); } else await cmd(`fields ${process.argv[2] || 50}`);
multi = []; await cmd(`trace ${process.env.TR || 4000}`); const seen = new Map(); let last = "";
for (const l of multi) { const m = /@tr (\w+) (\d+)/.exec(l); const pc = parseInt(m[1], 16), sl = +m[2]; const k = pc < 0x8000 ? near(pc) : sl === 4 ? near(pc) : `[${sl}]${h(pc)}`; const kk = k.replace(/\+\d+$/, ""); if (kk !== last) { seen.set(kk, (seen.get(kk) || 0) + 1); last = kk; } }
console.log([...seen.entries()].map(([k, n]) => `${k} x${n}`).join("  "));
if (process.env.RAW) console.log(multi.slice(-(+process.env.RAW)).map((l) => { const m = /@tr (\w+) (\d+)(.*)/.exec(l); const pc = parseInt(m[1], 16); return `${m[1]} ${m[2]} ${pc < 0x8000 || +m[2] === 4 ? near(pc) : ""}${m[3]}`; }).join("\n"));
console.log(await cmd("regs")); process.exit(0);
