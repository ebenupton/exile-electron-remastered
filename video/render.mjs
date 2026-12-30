// render.mjs OUT.mp4 [--disc SSD] [--fields N] [--tail S] [--size 1080|2160] [--crf Q] [--preset P]
// The automatic playthrough rendered to an H.264 mp4 with the emulator's own sound, for YouTube.  The wasm Electron (web/site:
// the same core as the recording's elkx) boots the demo disc with SHIFT+BREAK, the keyboard empty, and plays it.
//   - every emulated field is one frame at 50 fps, from power-on (the disc's loading screens included);
//   - the 640 x 256 active picture, scaled by whole numbers with nearest neighbour (no blending), centred and pillarboxed:
//       --size 1080 (default): x2 across, x4 down = 1280 x 1024 in 1920 x 1080;   --size 2160: x4, x8 = 2560 x 2048 in 3840 x 2160;
//     the offsets are even, so 4:2:0 chroma never straddles two source pixels;
//   - raw RGB frames go to ffmpeg's stdin and 48 kHz mono 16-bit sound to its fd 3: nothing is stored but the mp4;
//   - the sound is kept at exactly 960 samples a field (a sample held or dropped at most where the resampler drifts);
//   - it ends N fields after power-on (--fields), or S seconds (--tail, default 10) after the reader hands over (the end of the
//     recording, or a failed check, which is reported).
// Progress and the reader's state go to stderr every 5,000 fields.
import { spawn } from "child_process"; import fs from "fs";
const L = await import("./lib.mjs");
const a = process.argv.slice(2); const opt = (k, d) => { const i = a.indexOf(k); return i < 0 ? d : a[i + 1]; };
const OUT = a[0]; if (!OUT || OUT.startsWith("--")) { console.error("usage: render.mjs OUT.mp4 [--disc SSD] [--fields N] [--tail S] [--size 1080|2160]"); process.exit(1); }
const DISC = L.pickDisc(opt("--disc")), NF = +opt("--fields", 0), TAIL = +opt("--tail", 10), SIZE = +opt("--size", 1080);
const [SX, SY, FW, FH] = SIZE === 2160 ? [4, 8, 3840, 2160] : [2, 4, 1920, 1080];
const W = L.ACTIVE_W * SX, H = L.ACTIVE_H * SY, PX = (FW - W) / 2, PY = (FH - H) / 2;
const ffmpeg = process.env.FFMPEG || "/opt/homebrew/bin/ffmpeg";
const args = ["-hide_banner", "-loglevel", "error", "-y",
  "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", `${L.ACTIVE_W}x${L.ACTIVE_H}`, "-framerate", "50", "-i", "pipe:0",
  "-f", "s16le", "-ar", "48000", "-ac", "1", "-i", "pipe:3",
  "-vf", `scale=${W}:${H}:flags=neighbor:out_color_matrix=bt709:out_range=tv,format=yuv420p,pad=${FW}:${FH}:${PX}:${PY}:black`,
  "-c:v", "libx264", "-preset", opt("--preset", "medium"), "-tune", "animation", "-crf", opt("--crf", "16"), "-g", "100", "-bf", "2",
  "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
  "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", OUT];
const ff = spawn(ffmpeg, args, { stdio: ["pipe", "inherit", "inherit", "pipe"] });
const vout = ff.stdio[0], aout = ff.stdio[3];
const done = new Promise((res) => ff.on("close", res));
const put = (s, b) => (s.write(b) ? null : new Promise((r) => s.once("drain", r)));

const run = await L.boot(DISC); const e = run.elk; e.takeAudio();
console.error(`render.mjs: ${DISC} -> ${OUT}: ${W}x${H} in ${FW}x${FH}, ${NF ? NF + " fields" : "to the end + " + TAIL + " s"}`);
const t0 = Date.now(); let samples = 0, last = 0, endAt = -1, held = 0, dropped = 0; const frame = Buffer.alloc(L.ACTIVE_W * L.ACTIVE_H * 3);
for (let f = 0; ; f++) {
  if (NF && f >= NF) break;
  if (!NF && endAt >= 0 && f >= endAt) break;
  run.step();
  const p1 = put(vout, Buffer.from(run.rgb(frame)));
  const s = e.takeAudio(), want = Math.round((f + 1) * 960) - samples; let blk = new Int16Array(want);
  if (s.length >= want) { blk.set(s.subarray(0, want)); dropped += s.length - want; } else { blk.set(s); held += want - s.length; blk.fill(s.length ? s[s.length - 1] : last, s.length); }
  if (want) last = blk[want - 1]; samples += want;
  const p2 = put(aout, Buffer.from(blk.buffer));
  if (p1) await p1; if (p2) await p2;
  if (!NF && endAt < 0 && run.loop >= 0 && f % 50 === 0) { const st = run.reader(); if (st && st.mode) { endAt = f + 50 * TAIL; console.error(`render.mjs: the reader handed over at field ${f}, loop ${run.loop}: cause ${st.cause} (${st.cause === 3 ? "the end of the recording" : "NOT the end: check the disc"})`); } }
  if (f % 5000 === 4999) { const st = run.reader(); const s2 = (Date.now() - t0) / 1000; console.error(`  field ${f + 1}, loop ${run.loop}, ${(s2).toFixed(0)} s, ${((f + 1) / s2).toFixed(0)} fields/s; reader mode ${st?.mode}`); }
}
vout.end(); aout.end(); const code = await done;
const s = (Date.now() - t0) / 1000;
console.error(`render.mjs: ${run.field} fields (${(run.field / 50).toFixed(1)} s of video), last loop ${run.loop}, in ${s.toFixed(0)} s (${(run.field / s).toFixed(0)} fields/s); sound: ${held} samples held, ${dropped} dropped; ffmpeg exit ${code}`);
process.exit(code);
