// stubtime.mjs: the interrupt stub's time: the raster position at its entry (lw_irq) and at pf_frame's (&8003, the
// playfield's bank), over some fields, in 2 MHz cycles (the emulator's h counts 16 a microsecond: 8 a cycle)
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
const R = `${new URL("../..", import.meta.url).pathname.replace(/\/$/, "")}/build/min`, B = `${R}/e`;
const P = Object.fromEntries([...fs.readFileSync(`${B}/symbols.txt`, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]])); const h = (n) => n.toString(16);
const ep = spawn(new URL("../../emu/build/elkx", import.meta.url).pathname, [new URL("../../emu/build/roms", import.meta.url).pathname], { stdio: ["pipe", "pipe", "inherit"] }); process.on("exit", () => ep.kill("SIGKILL"));
const waiters = [], lines = []; readline.createInterface({ input: ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; const w = waiters.shift(); if (w) w(l); else lines.push(l); });
const cmd = (l) => { ep.stdin.write(l + "\n"); return new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); };
await cmd("boot 2.5"); await cmd(`rom 6 0 ${B}/PF.bin`); await cmd(`rom 5 0 ${B}/SP.bin`); await cmd(`rom 4 0 ${B}/GAME.rom`);
await cmd(`ram 1d00 ${B}/LOWIMG`); await cmd(`ram ${h(P.ld_start)} ${B}/LOADER.bin`); await cmd(`type CALL&${h(P.ld_go).toUpperCase()}\\n`);
await cmd(`lspan ${h(P.lw_irq)} 8003`); await cmd("fields 400"); ep.stdin.write("lspanlog\n");
const out = []; for (;;) { const l = await new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); if (l.startsWith("@ok")) break; out.push(l); }
console.log(out.join("\n")); process.exit(0);
