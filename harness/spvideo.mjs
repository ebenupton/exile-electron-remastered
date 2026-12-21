// spvideo.mjs -- SPR=1 MODE=0 NSPR=6 node harness/spvideo.mjs OUT.mp4 "0:250,2:150,10:150,0:100": a video of the
// driver on the emulated Electron: one frame a field (50 a second), the window and a little round it; the list is
// keys held (1 left, 2 right, 4 up, 8 down) and for how many fields.
import { ELK } from "./elk.mjs"; import fs from "fs"; import { spawn } from "child_process";
const out = process.argv[2], plan = (process.argv[3] || "0:250,2:150,10:150,0:100").split(",").map((s) => s.split(":"));
const X0 = 103, Y0 = 22, W = 480, H = 144, tmp = "/Users/ebenupton/exile/port4/build/video/frame.ppm";
const C = await ELK.create({}); const P = C.P; await C.cmd("fields 120");
const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", `${W}x${H}`, "-r", "50", "-i", "-", "-vf", "scale=960:576:flags=neighbor", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", out], { stdio: ["pipe", "inherit", "inherit"] });
const buf = Buffer.alloc(W * H * 3); let n = 0;
for (const [mode, count] of plan) {
  fs.writeFileSync(tmp + ".k", Buffer.from([+mode])); await C.cmd(`ram ${P.d_kforce.toString(16)} ${tmp}.k`);   // (the keys held: 1 left, 2 right, 4 up, 8 down)
  for (let f = 0; f < +count; f++) { await C.cmd("fields 1"); await C.cmd(`screen ${tmp}`); const d = fs.readFileSync(tmp), px = d.subarray(d.length - 1024 * 313 * 3);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = ((Y0 + y) * 1024 + X0 + x) * 3, o = (y * W + x) * 3; buf[o] = px[i + 2]; buf[o + 1] = px[i + 1]; buf[o + 2] = px[i]; }   // (the dump's red and blue are swapped)
    if (!ff.stdin.write(Buffer.from(buf))) await new Promise((r) => ff.stdin.once("drain", r)); n++; } }
ff.stdin.end(); await new Promise((r) => ff.on("close", r)); console.log(`${n} frames -> ${out}`); C.close(); process.exit(0);
