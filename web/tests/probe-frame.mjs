import fs from "fs"; import { nodeSession } from "./node-env.mjs";
const s = await nodeSession(); s.bootDisc(); const out = process.argv[2];
const shots = [60, 300, 900, 1500];
for (let f = 0; f <= 1500; f++) { s.runField(); if (shots.includes(f)) { const v = s.elk.frameView(); let x0 = 9999, x1 = -1, y0 = 9999, y1 = -1;
  for (let y = 0; y < 313; y++) for (let x = 0; x < 1024; x++) { const i = (y * 1024 + x) * 4; if (v[i] | v[i + 1] | v[i + 2]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } }
  console.log(f, "lit bbox", x0, x1, y0, y1);
  const p = Buffer.alloc(1024 * 313 * 3); for (let i = 0; i < 1024 * 313; i++) { p[3 * i] = v[4 * i]; p[3 * i + 1] = v[4 * i + 1]; p[3 * i + 2] = v[4 * i + 2]; }
  fs.writeFileSync(`${out}/f${f}.ppm`, Buffer.concat([Buffer.from("P6\n1024 313\n255\n"), p])); } }
