// render.mjs OUT.mp4 [--disc SSD] [--fields N] [--tail S] [--size 1080|2160] [--frame game|full] [--prompt S] [--from F] [--crf Q] [--preset P]
// The automatic playthrough rendered to an H.264 mp4 with the emulator's own sound, for YouTube.  The wasm Electron (web/site:
// the same core as the recording's elkx) boots the demo disc with SHIFT+BREAK, the keyboard empty, and plays it.
//   - every emulated field is one frame at 50 fps, one continuous run from power-on: the "Acorn Electron" banner and BASIC's
//     prompt for --prompt S seconds (default 3), then SHIFT+BREAK as a user does it (SHIFT down, BREAK pressed and released, SHIFT
//     up 0.6 s later), the disc's boot, the title, the menu, the game;
//   - --frame full (default): the Electron's whole active display, the 640 x 256 picture a monitor shows (black border and all),
//     scaled x2 across and x4 down with nearest neighbour (no blending) = 1280 x 1024, one scale from power-on to the end, centred
//     in 1920 x 1080 (--size 2160: x4, x8 = 2560 x 2048 in 3840 x 2160).  The capture outside that picture is checked every 5th
//     field and any lit pixel there is reported (it would be cut off);
//     --frame game: the old crop, the game's window (448 x 128 at (128, 30)) x4, x8 from the game's first loop;
//     node composes a 960 x 270 canvas and ffmpeg scales it x2, x4; every offset is even, so 4:2:0 chroma never straddles two
//     source pixels;
//   - the sound is high-passed at 10 Hz (the speaker's output sits at a DC offset of about 0.23 of full scale);
//   - raw RGB frames go to ffmpeg's stdin and 48 kHz mono 16-bit sound to its fd 3: nothing is stored but the mp4;
//   - the sound is kept at exactly 960 samples a field through a small queue (held only if it runs dry, trimmed past 4,096);
//   - it ends N fields after power-on (--fields), or S seconds (--tail, default 6) after the reader hands over (the end of the
//     recording, or a failed check, which is reported).
// Progress and the reader's state go to stderr every 5,000 fields.
import { spawn } from "child_process"; import fs from "fs";
const L = await import("./lib.mjs");
const a = process.argv.slice(2); const opt = (k, d) => { const i = a.indexOf(k); return i < 0 ? d : a[i + 1]; };
const OUT = a[0]; if (!OUT || OUT.startsWith("--")) { console.error("usage: render.mjs OUT.mp4 [--disc SSD] [--fields N] [--tail S] [--size 1080|2160]"); process.exit(1); }
const DISC = L.pickDisc(opt("--disc")), NF = +opt("--fields", 0), TAIL = +opt("--tail", 6), SIZE = +opt("--size", 1080);
const [FW, FH] = SIZE === 2160 ? [3840, 2160] : [1920, 1080], CW = 960, CH = 270, GAME = opt("--frame", "full") === "game";
const WX = 128, WY = 30, WW = 448, WH = 128;   // (the game's window in the active picture)
const canvas = Buffer.alloc(CW * CH * 3);
// the canvas: before the game (or --frame full) the picture 1:1 at (160, 7); in the game the window doubled at (32, 7)
function compose(rgb, inGame) {
  canvas.fill(0); const AW = L.ACTIVE_W;
  if (!inGame) { for (let y = 0; y < L.ACTIVE_H; y++) rgb.copy(canvas, ((7 + y) * CW + 160) * 3, y * AW * 3, (y + 1) * AW * 3); return 0; }
  for (let y = 0; y < WH; y++) { const o = ((7 + 2 * y) * CW + 32) * 3; let s = ((WY + y) * AW + WX) * 3;
    for (let x = 0; x < WW; x++, s += 3) { const d = o + 6 * x; canvas[d] = canvas[d + 3] = rgb[s]; canvas[d + 1] = canvas[d + 4] = rgb[s + 1]; canvas[d + 2] = canvas[d + 5] = rgb[s + 2]; }
    canvas.copy(canvas, o + CW * 3, o, o + WW * 6); }
  let out = 0;   // (anything lit outside the window?)
  for (let y = 0; y < L.ACTIVE_H && !out; y++) { const inRows = y >= WY && y < WY + WH; for (let x = 0; x < AW; x++) { if (inRows && x === WX) x = WX + WW; if (x >= AW) break; const p = (y * AW + x) * 3; if (rgb[p] | rgb[p + 1] | rgb[p + 2]) { out = 1; break; } } }
  return out;
}
const ffmpeg = process.env.FFMPEG || "/opt/homebrew/bin/ffmpeg";
const args = ["-hide_banner", "-loglevel", "error", "-y",
  "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", `${CW}x${CH}`, "-framerate", "50", "-i", "pipe:0",
  "-f", "s16le", "-ar", "48000", "-ac", "1", "-i", "pipe:3",
  "-vf", `scale=${FW}:${FH}:flags=neighbor:out_color_matrix=bt709:out_range=tv,format=yuv420p`,
  "-c:v", "libx264", "-preset", opt("--preset", "medium"), "-tune", "animation", "-crf", opt("--crf", "16"), "-g", "100", "-bf", "2",
  "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
  "-af", "highpass=f=10", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", OUT];
const ff = spawn(ffmpeg, args, { stdio: ["pipe", "inherit", "inherit", "pipe"] });
const vout = ff.stdio[0], aout = ff.stdio[3];
const done = new Promise((res) => ff.on("close", res));
const put = (s, b) => (s.write(b) ? null : new Promise((r) => s.once("drain", r)));

const PROMPT = +opt("--prompt", 3), FROM = +opt("--from", 0);   // (--from F: encode from field F, for samples)
   // (seconds at BASIC's prompt before SHIFT+BREAK; 0: SHIFT held from power-on, as elkx's shiftbreak)
const run = await L.boot(DISC, PROMPT > 0); const e = run.elk; e.takeAudio(); if (PROMPT > 0) run.shiftBreakAt(Math.round(PROMPT * 50));
console.error(`render.mjs: ${DISC} -> ${OUT}: ${FW}x${FH}, frame ${GAME ? "game (window x4/x8 from loop 0)" : "full: 640 x 256 x2/x4 = 1280 x 1024, centred"}, ${NF ? NF + " fields" : "to the end + " + TAIL + " s"}`);
const t0 = Date.now(); const q = []; let qo = 0, ql = 0; let samples = 0, last = 0, endAt = -1, held = 0, dropped = 0, outside = 0; const outF = []; let beyond = 0; const beyondF = []; const frame = Buffer.alloc(L.ACTIVE_W * L.ACTIVE_H * 3);
for (let f = 0; ; f++) {
  if (NF && f >= NF) break;
  if (!NF && endAt >= 0 && f >= endAt) break;
  run.step();
  if (f < FROM) { e.takeAudio(); continue; }   // (--from: run without encoding)
  if (f % 5 === 0 && beyond < 10) { const v = e.frameView(); let lit = 0;   // (anything outside the 640 x 256 picture in the 1024 x 313 capture?)
    for (let y = 0; y < L.FRAME_H && !lit; y++) for (let x = y < L.ACTIVE_H ? L.ACTIVE_W : 0; x < L.FRAME_W; x++) { const p = 4 * (y * L.FRAME_W + x); if (v[p] | v[p + 1] | v[p + 2]) { lit = 1; break; } }
    if (lit) { beyond++; beyondF.push(f); } }
  { const o = compose(run.rgb(frame), GAME && run.loop >= 0); if (o && outside < 10) outF.push(f); outside += o; } const p1 = put(vout, Buffer.from(canvas));
  // (the speaker hands over its samples in blocks of 512: they queue here, 960 go out a field; a sample is held only when the
  // queue runs dry, and the queue is trimmed only past 4,096, so the sound stays within ~85 ms of the picture, ~10 ms in practice)
  const s = e.takeAudio(); q.push(s); ql += s.length;
  const blk = new Int16Array(960); let o = 0;
  while (o < 960 && q.length) { const b = q[0], k = Math.min(960 - o, b.length - qo); blk.set(b.subarray(qo, qo + k), o); o += k; qo += k; ql -= k; if (qo >= b.length) { q.shift(); qo = 0; } }
  if (o < 960) { held += 960 - o; blk.fill(o ? blk[o - 1] : last, o); }
  while (ql > 4096) { const b = q[0], k = Math.min(ql - 4096, b.length - qo); qo += k; ql -= k; dropped += k; if (qo >= b.length) { q.shift(); qo = 0; } }
  last = blk[959]; samples += 960;
  const p2 = put(aout, Buffer.from(blk.buffer));
  if (p1) await p1; if (p2) await p2;
  if (!NF && endAt < 0 && run.loop >= 0 && f % 50 === 0) { const st = run.reader(); if (st && st.mode) { endAt = f + 50 * TAIL; console.error(`render.mjs: the reader handed over at field ${f}, loop ${run.loop}: cause ${st.cause} (${st.cause === 3 ? "the end of the recording" : "NOT the end: check the disc"})`); } }
  if (f % 5000 === 4999) { const st = run.reader(); const s2 = (Date.now() - t0) / 1000; console.error(`  field ${f + 1}, loop ${run.loop}, ${(s2).toFixed(0)} s, ${((f + 1) / s2).toFixed(0)} fields/s; reader mode ${st?.mode}`); }
}
vout.end(); aout.end(); const code = await done;
const s = (Date.now() - t0) / 1000;
console.error(`render.mjs: ${run.field} fields (${(run.field / 50).toFixed(1)} s of video), last loop ${run.loop}, in ${s.toFixed(0)} s (${(run.field / s).toFixed(0)} fields/s); sound: ${held} samples held, ${dropped} dropped; ${beyond ? `LIT OUTSIDE THE 640 x 256 PICTURE in sampled fields ${beyondF.join(" ")}; ` : "nothing lit outside the 640 x 256 picture (every 5th field checked); "}${GAME ? outside + ` game fields with pixels outside the window${outside ? " (the first: fields " + outF.join(" ") + ")" : ""}; ` : ""} ffmpeg exit ${code}`);
process.exit(code);
