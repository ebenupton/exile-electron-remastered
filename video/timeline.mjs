// timeline.mjs N [--disc SSD] [--prompt S] [--stills DIR]: the opening of the video, as render.mjs makes it (the same boot: power on,
// S seconds of BASIC's prompt, a user's SHIFT+BREAK), field by field for N fields: every change of the screen mode the OS keeps (&0282:
// the ULA's control byte), of the demo's state (the hook page: armed, fired) and the game's first loop, with the video's time (field
// F of the run is frame F-1: time (F-1)/50 s).  --stills DIR: a PNG (640 x 256 at 2x4) 1 s into each stretch that lasts that long.
import fs from "fs";
const L = await import("./lib.mjs");
const a = process.argv.slice(2); const opt = (k, d) => { const i = a.indexOf(k); return i < 0 ? d : a[i + 1]; };
const N = +a[0], PROMPT = +opt("--prompt", 3), DIR = opt("--stills", null);
const run = await L.boot(L.pickDisc(opt("--disc")), PROMPT > 0); if (PROMPT > 0) run.shiftBreakAt(Math.round(PROMPT * 50));
const e = run.elk; const ts = (f) => { const s = (f - 1) / 50; return `${String(Math.floor(s / 60)).padStart(2, "0")}:${(s % 60).toFixed(2).padStart(5, "0")}`; };
let last = null, start = 1; const segs = [];
const state = () => { const r = e.ramView(); const d = e.demoState(); return `ula &${r[0x282].toString(16)} ${d.state}${run.loop >= 0 ? " game" : ""}`; };
for (let i = 0; i < N; i++) {
  run.step(); const s = state();
  if (s !== last) { if (last) segs.push([start, run.field - 1, last]); last = s; start = run.field; }
  if (DIR && run.field === start + 50) { fs.mkdirSync(DIR, { recursive: true }); const f = `${DIR}/t${String(run.field).padStart(5, "0")}.png`; fs.writeFileSync(f, L.png(L.scaleRGB(run.rgb(), 640, 256, 2, 4), 1280, 1024)); }
}
segs.push([start, run.field, last]);
for (const [f0, f1, s] of segs) console.log(`${ts(f0)} - ${ts(f1)}  fields ${f0}-${f1} (${((f1 - f0 + 1) / 50).toFixed(2)} s)  ${s}`);
process.exit(0);
