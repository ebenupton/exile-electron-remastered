// video.mjs OUT.mp4 [FIELDS] [LOOP0]: a video of the minimal port on the emulated Electron, driven by the recorded
// keys as elkrun.mjs drives it: one frame a field (50 a second), the whole television frame (832 x 288: the
// 640 x 256 display area with its borders), each line doubled.  STILL=file.ppm: the frame at the end as well.
import { keycmds, keysetup } from "./keys.mjs";
import { spawn } from "child_process"; import fs from "fs"; import readline from "readline";
const ROOT = new URL("../..", import.meta.url).pathname.replace(/\/$/, ""), R = `${ROOT}/build/min`, B = process.env.BUILD || `${R}/e`;
const out = process.argv[2], FIELDS = +(process.argv[3] || 15000), LOOP0 = +(process.argv[4] || 0);
const symf = (f) => Object.fromEntries([...fs.readFileSync(f, "utf8").matchAll(/'(\w+)':(\d+)L?/g)].map((m) => [m[1], +m[2]]));
const P = symf(`${B}/symbols.txt`); const h = (n) => n.toString(16); const PFB = 6, SPB = 5, GMB = 4;
const ep = spawn(process.env.ELKX || new URL("../../emu/build/elkx", import.meta.url).pathname, [new URL("../../emu/build/roms", import.meta.url).pathname], { stdio: ["pipe", "pipe", "inherit"] });
process.on("exit", () => { try { ep.kill("SIGKILL"); } catch (e) { } });
const waiters = [], lines = [];
readline.createInterface({ input: ep.stdout }).on("line", (l) => { if (!l.startsWith("@")) return; const w = waiters.shift(); if (w) w(l); else lines.push(l); });
const cmd = (l) => { ep.stdin.write(l + "\n"); return new Promise((r) => { if (lines.length) r(lines.shift()); else waiters.push(r); }); };
const hex = async (c) => Buffer.from((await cmd(c)).slice(3), "hex");
const tmp = `${ROOT}/build/video/vf-${process.pid}`;
await cmd("boot 2.5");
await cmd(`rom ${PFB} 0 ${B}/PF.bin`); await cmd(`rom ${SPB} 0 ${B}/SP.bin`); await cmd(`rom ${GMB} 0 ${B}/GAME.rom`); await cmd(`rom 7 0 ${B}/AUX.bin`);
fs.writeFileSync(tmp, Buffer.from([PFB, SPB, GMB, 7])); await cmd(`ram 1d00 ${B}/LOWIMG`); await cmd(`ram ${h(P.ld_start)} ${B}/LOADER.bin`); await cmd(`ram ${h(P.ld_bank)} ${tmp}`);
await cmd(`type CALL&${h(P.ld_go).toUpperCase()}\\n`);
const T = fs.openSync(new URL("../../build/data/otrace.bin", import.meta.url).pathname, "r"), K = fs.readFileSync(process.env.KEYS || new URL("../../build/data/loopkeys.bin", import.meta.url).pathname), REC = 0x459;
await cmd(`bp ${h(P.process_keys)} ${GMB}`); for (const q of keysetup(P, GMB)) await cmd(q);
if (process.env.KEYS) { const r = await cmd("run 3000"); if (!r.startsWith("@hit")) throw new Error("no first process_keys"); } else   // (a stimulus of min/stim: its loop 0 is the first process_keys, as min/stim/ctl.mjs starts)
{ const r0 = Buffer.alloc(REC); fs.readSync(T, r0, 0, REC, 0); const want = r0[0xc0];
  for (let k = 0; ; k++) { const r = await cmd("run 600"); if (!r.startsWith("@hit") || k > 300) throw new Error("no start"); if ((await hex("snap c0 1"))[0] === ((want - 1) & 255)) break; } }
const W = 832, H = 288, X0 = -96, Y0 = -16;   // (the dump: 1024 x 313, the display area at 0,0)
let ff = null; if (out !== "-") ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", `${W}x${H}`, "-r", "50", "-i", "-", "-vf", "scale=832:576:flags=neighbor,setsar=12/13", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", out], { stdio: ["pipe", "inherit", "inherit"] });
const buf = Buffer.alloc(W * H * 3); let n = 0, loop = 0;
const frame = async () => { await cmd(`screen ${tmp}`); const d = fs.readFileSync(tmp), px = d.subarray(d.length - 1024 * 313 * 3);
  for (let y = 0; y < H; y++) { const sy = (Y0 + y + 313) % 313; for (let x = 0; x < W; x++) { const i = (sy * 1024 + ((X0 + x + 1024) & 1023)) * 3, o = (y * W + x) * 3; buf[o] = px[i + 2]; buf[o + 1] = px[i + 1]; buf[o + 2] = px[i]; } }   // (the dump's red and blue are swapped)
  if (ff && !ff.stdin.write(Buffer.from(buf))) await new Promise((r) => ff.stdin.once("drain", r)); n++; };
const t0 = Date.now();
while (n < FIELDS && loop < K.length / 39) {
  for (const q of keycmds(P, GMB, K.subarray(39 * loop, 39 * loop + 39))) await cmd(q);   // (the loop's recorded keys, by the build's kind: gate/h/keys.mjs)
  for (;;) { const r = await cmd("run 1"); const passed = r.startsWith("@hit") ? +r.slice(5) : 1; if (passed && loop >= LOOP0) await frame(); if (r.startsWith("@hit")) break; if (n >= FIELDS) break; }
  loop++; if (loop % 500 === 0) console.error(`loop ${loop}, ${n} frames, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
if (process.env.STILL) fs.writeFileSync(process.env.STILL, Buffer.concat([Buffer.from(`P6\n${W} ${H}\n255\n`), buf]));
if (ff) { ff.stdin.end(); await new Promise((r) => ff.on("close", r)); } fs.unlinkSync(tmp);
console.log(`${n} frames, ${loop} loops -> ${out}`); process.exit(0);
