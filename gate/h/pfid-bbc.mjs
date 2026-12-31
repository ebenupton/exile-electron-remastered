// pfid-bbc.mjs [OUT]: the particle fidelity check's reference (gate/h/pfid-ref.json) from the BBC original (the enhanced build on beebjit,
// harness/bj.mjs, the stimulus stimulus/run.keys.json): its particle table each key sample in two scenes -- the jetpack's thrust at the
// start (samples 0-400: the player lifts off and flies about the ships) and the surface wind east of the ships (430-730: the stimulus
// does not go west of them on the surface; the wind is the same rule mirrored) -- and their statistics (gate/h/pfidlib.mjs).
import fs from "fs"; import { stats } from "./pfidlib.mjs";
const ROOT = (process.env.EXILE_BBC || (() => { throw new Error("EXILE_BBC: the directory of the beebjit harness (see check/README.md)"); })());   // not portable: beebjit, outside this repository
const { BJ } = await import(`${ROOT}/harness/bj.mjs`);
const OUT = process.argv[2] || new URL("pfid-ref.json", import.meta.url).pathname;
const keys = JSON.parse(fs.readFileSync(`${ROOT}/stimulus/run.keys.json`)).keys;
const scene = async (FROM, N) => { const b = await BJ.create(), R = [];
  for (let i = 0; i < FROM; i += 4000) { b.runList(keys.slice(i, Math.min(FROM, i + 4000))); const id = await b.save(); await b.load(id); b.free(id); }
  for (let s = FROM; s < FROM + N; s++) { const m = await b.mem(0x860, 0x80), p = await b.mem(0x2905, 0x100), z = await b.mem(0x1e8b, 1), n = (z[0] + 1) & 255;
    R.push({ s, n, pl: [m[0x31], m[0x20], m[0x54], m[0x43], m[0x10], 0], p: [...p.subarray(0, 8 * n)] }); b.runList([keys[s]]); }
  b.close(); return R; };
const start = await scene(0, 400), wind = await scene(430, 300);
const ref = { source: "BBC enhanced on beebjit, stimulus/run.keys.json: thrust samples 0-400, surface wind (east) 430-730", thrust: stats(start, 1, 0x86, 0xfe), wind: stats(wind, 1, 0x96, 0xbe, [24, 48]) };
fs.writeFileSync(OUT, JSON.stringify(ref, null, 1) + "\n"); console.log(JSON.stringify(ref)); process.exit(0);
