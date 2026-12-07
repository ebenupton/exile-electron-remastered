// count thrust loops of a key file's first N loops (original run), printing per-loop thrust flag and py/vy
import { Game } from "../../ctl.mjs"; import { isThrust, THR } from "../lib.mjs"; import fs from "fs";
import { GAME } from "../../../h/keys.mjs";
const N = +process.argv[2], file = process.argv[3];
const buf = fs.readFileSync(file);
const g = await Game.create(); let th = 0, thW = 0; let pyPrev = g.s.py; const out = [];
for (let i = 0; i < N; i++) {
  const rec = buf.subarray(39 * i, 39 * i + 39);
  const names = []; for (let k = 0; k < 39; k++) if (rec[k] & 0x80) names.push(GAME[k]);
  const before = g.s.py; await g.stepRec(rec);
  const t = isThrust(names, before, g.s) ? 1 : 0; th += t;
  if (names.some(n => THR.has(n)) || names.includes("W") || names.includes("Q")) out.push(`${i}:${names.join("+")}${t ? "*" : ""}`);
}
console.log("thrust loops", th, "of", N, "final", g.s.px, g.s.py, g.s.energy);
console.log(out.join(" ").slice(0, 2500));
g.kill(); process.exit(0);
