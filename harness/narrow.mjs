// narrow.mjs [LOOPS]: the NARROW build (the Electron's 7 x 5-square view on the BBC Micro) under
// the stimulus's keys, loop by loop (the original runs the stimulus; its keys_pressed is copied
// into the port at process_keys, as loopsoak does). The game differs from the original's (the
// view is game logic), so nothing is compared with it; every loop checks the invariant the
// Electron's display needs: outside the view the screen is zero. PNG=N: a picture of the whole
// screen every N loops (scratchpad/narrow-LOOP.png).
import { PBJ, target, keyCode } from "./pbj.mjs"; import fs from "fs"; import { renderCells } from "./lib/png.mjs";
const LOOPS = +(process.argv[2] || 1e9), PNG = +(process.env.PNG || 0), OUT = process.env.OUT || "/private/tmp/claude-501/-Users-ebenupton-exile/9733fba1-65c7-48b8-a4c1-4e6a5f1d384c/scratchpad";
const keys = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/stim.keys.json")).keys;
const P = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/port4/build/symbols.txt", "utf8").replace(/(\d+)L\b/g, "$1").replace(/'/g, '"'))[0];
const VW = +(process.env.VW || 7), VH = +(process.env.VH || 5);
const to = target("orig"), tp = target("port"); const A = await PBJ.create(to), B = await PBJ.create(tp);
const kl = (k) => `xk ${k.map(keyCode).join(" ")}`.trim(); const h = (n) => n.toString(16);
if (process.env.XWW) { B.send([`xww ${process.env.XWW}`]); await B.reply(); }
const HG = new Map();
let i = 0; A.send([kl(keys[i++] || [])]); const t0 = Date.now(); let loop = 0, bad = 0;
for (; loop < LOOPS && i < keys.length; loop++) {
  for (;;) { A.send(["xt 1", `xgo2 ${h(to.scan)} ${h(0x01a8)}`]); const r = (await A.reply()).slice(3); if (r === "02") break; A.send([kl(keys[i++] || [])]); }
  B.cur = loop; B.send(["xt 1", `xgo ${h(P.process_keys)}`]);
  const kp = await A.mem(0x1263, 39); B.send([`xw ${h(P.keys_pressed)} ${kp.toString("hex")}`]); await B.reply();
  const scr = await B.mem(0x4000, 0x4000), z = await B.mem(0, 0x100); const so = z[0xb0] | z[0xb1] << 8;
  const inView = new Uint8Array(0x4000); for (let r = 0; r < VH * 4; r++) for (let c = 0; c < VW * 8; c++) for (let l = 0; l < 8; l++) inView[(so + r * 512 + c * 8 + l) & 0x3fff] = 1;
  let n = 0, f = -1; for (let k = 0; k < 0x4000; k++) if (scr[k] && !inView[k]) { n++; if (f < 0) f = k; }
  const pic = (tag) => renderCells(`${OUT}/narrow-${tag}.png`, 32, 64, (r, c) => (so + r * 512 + c * 8) & 0x3fff, (a) => scr[a & 0x3fff]);
  if (n) { const off = (f - so) & 0x3fff; console.log(`loop ${loop} (sample ${i}): ${n} bytes set outside the view, first at &${h(0x4000 + f)} (row ${off >> 9}, column ${(off & 511) >> 3})`); pic(`bad${bad}`); if (++bad >= 3) break; }
  if (PNG && loop % PNG === 0) pic(loop);
  if (process.env.HIST) { const m = await B.mem(0x800, 0x100); const py = (m[0xb4] * 256 + m[0xa3]) - (z[0xca] * 256 + z[0xc9]), px = (m[0x91] * 256 + m[0x80]) - (z[0xc8] * 256 + z[0xc7]);
    const k = `${Math.floor(px / 128) / 2},${Math.floor(py / 64) / 4}`; HG.set(k, (HG.get(k) || 0) + 1); }
  if (loop % 2000 === 0) console.log(`loop ${loop}, sample ${i}, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
console.log(bad ? `FAIL at loop ${loop}` : `PASS: ${loop} loops, the screen zero outside the view throughout`, `${((Date.now() - t0) / 1000).toFixed(0)} s`);
if (process.env.XWW) console.log("stores:\n " + (B.ww || []).slice(-12).join("\n "));
if (process.env.HIST) console.log([...HG].sort((a, b) => b[1] - a[1]).slice(0, 30).map(([k, v]) => `${k}:${v}`).join(" "));
A.close(); B.close(); process.exit(bad ? 1 : 0);
