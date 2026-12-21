// hotlog.mjs [SAMPLES]: replay the recorded game (stimulus/run.keys.json) on the enhanced BBC build under beebjit and log,
// at every main loop, each live object's sprite, palette and mirrors from the object stack: how many loops each
// (sprite, palette, mirrors) is on screen, and in how many of those it has to be redrawn (it moved or changed
// since the loop before).  Writes build/sprite-hot.json.  (Run from ~/exile/harness's node_modules: see below.)
import { Game } from "/Users/ebenupton/exile/harness/bjplay.mjs"; import fs from "fs";
const stim = JSON.parse(fs.readFileSync("/Users/ebenupton/exile/stimulus/run.keys.json")); const N = Math.min(+(process.argv[2] || 1e9), stim.keys.length);
const g = await Game.create(); const t0 = Date.now();
const on = new Map(), redraw = new Map(), types = new Map(); const prev = new Array(16).fill(null); let loops = 0, onTot = 0, reTot = 0; const perLoop = [];
for (let i = 0; i < N; i++) {
  await g.step(stim.keys[i], false); const m = g.m; loops++; let n = 0, r = 0;
  for (let s = 0; s < 16; s++) {
    if (!(m[0x8b4 + s] || m[0x891 + s])) { prev[s] = null; continue; }
    const fl = m[0x8c6 + s]; if (fl & 1) { prev[s] = null; continue; }            // (bit 0: the plot found it off the screen)
    const k = `${m[0x870 + s]},${m[0x8d6 + s]},${(fl >> 6) | ((m[0x880 + s] >> 4) & 1) << 2}`; /* mirrors: bit 1 across, bit 0 up-down; bit 2: its left edge on an odd pixel */ const sig = `${k},${m[0x880 + s]},${m[0x891 + s]},${m[0x8a3 + s]},${m[0x8b4 + s]}`;
    on.set(k, (on.get(k) || 0) + 1); n++; const tk = `${m[0x870 + s]},${m[0x8d6 + s]}`; if (!types.has(tk)) types.set(tk, new Set()); types.get(tk).add(m[0x860 + s]);
    if (prev[s] !== sig) { redraw.set(k, (redraw.get(k) || 0) + 1); r++; } prev[s] = sig;
  }
  onTot += n; reTot += r; if (i % 64 === 0) perLoop.push([n, r]);
  if ((i + 1) % 2000 === 0) { const id = await g.b.save(); await g.b.load(id); g.b.free(id); await g.sync(); if ((i + 1) % 20000 === 0) console.error(i + 1, ((Date.now() - t0) / 1000).toFixed(0) + " s"); }
}
fs.writeFileSync("/Users/ebenupton/exile/port4/build/sprite-hot.json", JSON.stringify({ loops, onTot, reTot, combos: [...on].map(([k, v]) => [...k.split(",").map(Number), v, redraw.get(k) || 0, [...types.get(k.split(",").slice(0, 2).join(","))]]), perLoop }));
console.log(`${loops} loops; objects on screen ${(onTot / loops).toFixed(2)} a loop, redrawn ${(reTot / loops).toFixed(2)} a loop; ${on.size} (sprite, palette, mirrors); pos ${g.pos()} energy ${g.energy()}; ${((Date.now() - t0) / 1000).toFixed(0)} s`);
g.close(); process.exit(0);
