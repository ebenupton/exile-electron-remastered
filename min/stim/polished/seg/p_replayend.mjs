// replay the original segment keys from the polished prefix, print the state every 60 loops and at the end
import { loadPolished, RUN } from "../lib.mjs"; import { GAME } from "../../../h/keys.mjs"; import fs from "fs";
const [name, s0, s1] = [process.argv[2], +process.argv[3], +process.argv[4]];
const orig = fs.readFileSync("/Users/ebenupton/exile/port4/min/stim/run.keys.bin");
const parent = fs.statSync(RUN).size / 39; const g = await loadPolished(parent);
const st = (s) => `px ${s.px} py ${s.py} v ${s.vx},${s.vy} en ${s.energy} held ${s.held} pk ${s.pockets_used} fl ${s.flags}`;
console.log("start", st(g.s));
for (let i = s0; i < s1; i++) { const rec = orig.subarray(39 * i, 39 * i + 39); const n = []; for (let k = 0; k < 39; k++) if (rec[k] & 0x80) n.push(GAME[k]); await g.step(n); if ((i - s0) % 60 === 59) console.log(i - s0 + 1, st(g.s)); }
console.log("end", st(g.s));
g.kill(); process.exit(0);
