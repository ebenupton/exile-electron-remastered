// viewcmp.mjs LOOP [LOOP...]: the Electron's picture against the oracle's own screen (the BBC Micro build's plotter)
// at the same loops' process_keys: the view's 56 x 16 cells, byte for byte.  Checks what the state compare cannot:
// that the drawing layer asks the sprite bank for the images the game's plotter would draw (corner, mirrors,
// palette) and that the window is where the game's screen is.  (The view must be on a cell row: y a multiple of 8.)
import { PBJ } from "./pbj.mjs"; import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
const R = `${new URL("../..", import.meta.url).pathname.replace(/\/$/, "")}/build/min`, B = `${R}/e`; const LOOPS = process.argv.slice(2).map(Number).sort((a, b) => a - b);
const symf = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
const P = symf(`${B}/symbols.txt`), O = symf(`${R}/o/symbols.txt`); const h = (n) => n.toString(16); P.PF_X = parseInt(/PF_X = &(\w+)/.exec(fs.readFileSync(`${B}/banks.6502`, "utf8"))[1], 16);
const K = fs.readFileSync(new URL("../../build/data/loopkeys.bin", import.meta.url).pathname); const T = fs.openSync(new URL("../../build/data/otrace.bin", import.meta.url).pathname, "r"); const r0 = Buffer.alloc(0x459); fs.readSync(T, r0, 0, 0x459, 0);
// the oracle
const A = await PBJ.create({ disc: `${R}/o/exile.ssd`, swram: [6, 7], bank: 6, scan: O.scan_keys_read, loop: O.main_loop });
// the Electron
const ep = spawn(new URL("../../emu/build/elkx", import.meta.url).pathname, [new URL("../../emu/build/roms", import.meta.url).pathname], { stdio: ["pipe", "pipe", "inherit"] }); process.on("exit", () => ep.kill("SIGKILL"));
const waiters = [], lines = []; readline.createInterface({ input: ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; const w = waiters.shift(); if (w) w(l); else lines.push(l); });
const cmd = (l) => { ep.stdin.write(l + "\n"); return new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); }; const hex = async (c) => Buffer.from((await cmd(c)).slice(3), "hex");
await cmd("boot 2.5"); await cmd(`rom 6 0 ${B}/PF.bin`); await cmd(`rom 5 0 ${B}/SP.bin`); await cmd(`rom 4 0 ${B}/GAME.rom`);
await cmd(`ram 1d00 ${B}/LOWIMG`); await cmd(`ram ${h(P.ld_start)} ${B}/LOADER.bin`); await cmd(`type CALL&${h(P.ld_go).toUpperCase()}\\n`);
await cmd(`bp ${h(P.process_keys)} 4`); for (;;) { await cmd("run 600"); if ((await hex("snap c0 1"))[0] === ((r0[0xc0] - 1) & 255)) break; }
for (let loop = 0; loop <= LOOPS[LOOPS.length - 1]; loop++) {
  const kp = K.subarray(39 * loop, 39 * loop + 39).toString("hex");
  A.send(["xt 1", `xgo ${h(O.process_keys)}`, `xw ${h(O.keys_pressed)} ${kp}`]); await A.reply();
  await cmd(`rput 4 ${h(P.keys_pressed)} ${kp}`); await cmd("run 3000");
  if (!LOOPS.includes(loop)) continue;
  const zb = await A.mem(0, 0xe0), sb = await A.mem(0x6000, 0x2000), so = (zb[0xb0] | zb[0xb1] << 8) & 0x1fff;
  const pv = await hex(`romm 6 ${h(P.PF_X)} 4`), sv = await hex(`romm 5 ${h(symf(new URL("../../build/sp/symbols.txt", import.meta.url).pathname).w_pa)} 2`), x = pv[0] | pv[1] << 8, y = pv[2] | pv[3] << 8, pa0 = sv[0] | sv[1] << 8; const ring = await hex("snap 3000 5000");
  const tx = zb[0xc8] * 8 + (zb[0xc7] >> 5), ty = zb[0xca] * 32 + (zb[0xc9] >> 3);
  let n = 0, cells = new Set(); const ex = [];
  for (let r = 0; r < 16; r++) for (let c = 0; c < 56; c++) for (let l = 0; l < 8; l++) { const b = sb[(so + r * 512 + c * 8 + l) & 0x1fff], e = ring[((pa0 - 0x3000 + 8 * c + 576 * r + l) % 0x5000 + 0x5000) % 0x5000];
    if (b !== e && ((pa0 - 0x3000 + 8 * c + 576 * r + l) % 0x5000 + 0x5000) % 0x5000 !== 0x7e07 - 0x3000) { n++; cells.add(`${c},${r}`); if (ex.length < 6) ex.push(`${c},${r}.${l}:${b.toString(16)}/${e.toString(16)}`); } }
  console.log(`loop ${loop}: the game's screen at column ${tx} line ${ty} (x_low &${h(zb[0xc7])}), the window at ${x},${y}: ${n} bytes differ in ${cells.size} cells${n ? " (oracle/Electron) " + ex.join(" ") + "; cells " + [...cells].slice(0, 30).join(" ") : ""}`);
}
A.close(); process.exit(0);
