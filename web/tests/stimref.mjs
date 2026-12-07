// stimref.mjs N OUT: the reference for the playback test: min/stim/ctl.mjs (the harness that made run.keys.bin, native elkx)
// replays the first N records; OUT gets the trace record (zero page &00-&DF, the state block from game_time+1) at its process_keys
import fs from "fs"; import { Game, P } from "/Users/ebenupton/exile/port/min/stim/ctl.mjs";
const N = +process.argv[2], OUT = process.argv[3]; const K = fs.readFileSync("/Users/ebenupton/exile/port/min/stim/run.keys.bin");
const g = await Game.create(); for (let i = 0; i < N; i++) await g.stepRec(K.subarray(39 * i, 39 * i + 39));
const z = Buffer.from((await g.cmd("snap 0 e0")).slice(3), "hex"), t = Buffer.from((await g.cmd(`snapr ${(P.game_time + 1).toString(16)} 379`)).slice(3), "hex");
fs.writeFileSync(OUT, Buffer.concat([z, t])); console.log(`stimref: ${N} records, px state ${JSON.stringify({ px: g.s.px, py: g.s.py })} -> ${OUT}`); g.kill(); process.exit(0);
