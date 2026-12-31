// cut.mjs: stills (PNG) and short GIFs of the automatic playthrough, for the readme.  The wasm Electron boots the demo disc and
// runs without making pictures to the loop asked for (loop 0 = the game's first process_keys, as the recording counts), then
// captures.  Loops run at about 2.5 fields each, about 500 fields/s here: loop 100,000 is about 8 minutes in.
//   cut.mjs still LOOP OUT.png [opts]               one field: the first complete field after loop LOOP starts
//   cut.mjs gif LOOP SECONDS OUT.gif [opts]         SECONDS of fields from loop LOOP (--every K: every Kth field, default 2)
//   cut.mjs sheet L0 L1 STEP OUT.png [opts]         a contact sheet: one small picture every STEP loops, labelled by loop (for choosing)
// opts: --disc SSD; --crop full (default: the 640 x 256 active picture, the whole screen) | game (the game's window, 448 x 128 at
//       (128, 30)); --scale AxB (whole numbers, nearest neighbour; default 2x4 for stills and GIFs, 1x2 for the sheet)
// GIF frames go to video/gif.py (PIL) through a pipe; nothing but the output is written.
import fs from "fs"; import path from "path"; import { spawn } from "child_process"; import { fileURLToPath } from "url";
const L = await import("./lib.mjs");
const HERE = path.dirname(fileURLToPath(import.meta.url));
const a = process.argv.slice(2); const opt = (k, d) => { const i = a.indexOf(k); return i < 0 ? d : a[i + 1]; };
const pos = a.filter((x, i) => !x.startsWith("--") && !(i > 0 && a[i - 1].startsWith("--")));
const cmd = pos[0];
const CROP = opt("--crop", "full") === "game" ? [128, 30, 448, 128] : [0, 0, L.ACTIVE_W, L.ACTIVE_H];
const [SX, SY] = opt("--scale", cmd === "sheet" ? "1x2" : "2x4").split("x").map(Number);
const run = await L.boot(L.pickDisc(opt("--disc")));
const full = Buffer.alloc(L.ACTIVE_W * L.ACTIVE_H * 3);
function grab() {
  run.rgb(full); const [x0, y0, w, h] = CROP, c = Buffer.alloc(w * h * 3);
  for (let y = 0; y < h; y++) full.copy(c, y * w * 3, ((y0 + y) * L.ACTIVE_W + x0) * 3, ((y0 + y) * L.ACTIVE_W + x0 + w) * 3);
  return { rgb: L.scaleRGB(c, w, h, SX, SY), w: w * SX, h: h * SY };
}
const t0 = Date.now(); const ff = (L0) => { run.toLoop(L0); run.step(); console.error(`at loop ${run.loop} (field ${run.field}) in ${((Date.now() - t0) / 1000).toFixed(0)} s`); };
if (cmd === "still") {
  ff(+pos[1]); const g = grab(); fs.writeFileSync(pos[2], L.png(g.rgb, g.w, g.h)); console.error(`${pos[2]}: ${g.w}x${g.h}, loop ${run.loop}`);
} else if (cmd === "gif") {
  const every = +opt("--every", 2), n = Math.round(+pos[2] * 50 / every); ff(+pos[1]); const L0 = run.loop;
  const g0 = grab(); const py = spawn("python3", ["-I", path.join(HERE, "gif.py"), String(g0.w), String(g0.h), String(n), String(2 * every), pos[3]], { stdio: ["pipe", "inherit", "inherit"] });
  const put = (b) => (py.stdin.write(b) ? null : new Promise((r) => py.stdin.once("drain", r)));
  let p = put(g0.rgb); if (p) await p;
  for (let i = 1; i < n; i++) { for (let k = 0; k < every; k++) run.step(); p = put(grab().rgb); if (p) await p; }
  py.stdin.end(); const code = await new Promise((r) => py.on("exit", r));
  console.error(`${pos[3]}: ${n} frames, loops ${L0}-${run.loop}, ${2 * every} cs a frame; gif.py exit ${code}`);
} else if (cmd === "sheet") {
  const L0 = +pos[1], L1 = +pos[2], ST = +pos[3]; const shots = [];
  for (let l = L0; l <= L1; l += ST) { run.toLoop(l); run.step(); const g = grab(); shots.push({ l: run.loop, ...g }); }
  console.error(`${shots.length} pictures in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  const py = spawn("python3", ["-I", path.join(HERE, "gif.py"), "--sheet", String(shots[0].w), String(shots[0].h), String(shots.length), shots.map((s) => s.l).join(","), pos[4]], { stdio: ["pipe", "inherit", "inherit"] });
  for (const s of shots) py.stdin.write(s.rgb); py.stdin.end(); await new Promise((r) => py.on("exit", r));
} else { console.error("usage: cut.mjs still LOOP OUT.png | gif LOOP SECONDS OUT.gif | sheet L0 L1 STEP OUT.png  [--crop game|full] [--scale AxB] [--every K] [--disc SSD]"); process.exit(1); }
process.exit(0);
