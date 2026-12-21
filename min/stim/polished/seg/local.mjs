// local.mjs NAME BUDGET_SECONDS: polish one original segment by local edits of its keys (from the polished prefix).
// Accept a candidate only if (thrust, loops) improves and the end state still matches the original segment's end:
// position within 3 px, energy >= original, same held object and pockets, at rest if the original was at rest,
// and the same number of rising edges on the event keys (R, T, S, M, G) as the original segment.
import { Game } from "../../ctl.mjs"; import { isThrust, rng, loadPolished, writeRun, RUN } from "../lib.mjs";
import { GAME } from "../../../h/keys.mjs"; import fs from "fs";
const ORIG = "/Users/ebenupton/exile/port4/min/stim"; const SEGS = JSON.parse(fs.readFileSync(`${ORIG}/segments.json`, "utf8")).segments;
const name = process.argv[2], budget = (+process.argv[3] || 600) * 1000;
const seg = SEGS.find((x) => x.name === name); const end = JSON.parse(fs.readFileSync(`${ORIG}/seg/${name}.end.json`, "utf8"));
const origRun = fs.readFileSync(`${ORIG}/run.keys.bin`);
const toNames = (rec) => { const n = []; for (let k = 0; k < 39; k++) if (rec[k] & 0x80) n.push(GAME[k]); return n; };
const origKeys = []; for (let i = seg.start; i < seg.end; i++) origKeys.push(toNames(origRun.subarray(39 * i, 39 * i + 39)));
const EV = ["R", "T", "S", "M", "G"];
const risingCount = (keys) => { const c = Object.fromEntries(EV.map((e) => [e, 0])); let prev = {}; for (const names of keys) { for (const e of EV) { const d = names.includes(e); if (d && !prev[e]) c[e]++; prev[e] = d; } } return c; };
const evOrig = risingCount(origKeys);
const parentLoops = fs.statSync(RUN).size / 39;
const root = await loadPolished(parentLoops); const rootLoops = root.loops;
const restOrig = Math.abs(end.vx) <= 1 && Math.abs(end.vy) <= 1;
const goal = (s) => Math.abs(s.px - end.px) <= 3 && Math.abs(s.py - end.py) <= 3 && s.energy >= end.energy && s.held === end.held && s.pockets_used === end.pockets_used &&
  (!restOrig || (Math.abs(s.vx) <= 2 && Math.abs(s.vy) <= 2));
// run a candidate on a fork of the root: returns { ok, th, len, keys } (len = loops to the first goal state)
async function evalKeys(keys) {
  const f = await root.fork(); let th = 0; const ev = Object.fromEntries(EV.map((e) => [e, 0])); const prev = {};
  try {
    for (let i = 0; i < keys.length; i++) {
      const names = keys[i]; const pyb = f.s.py; await f.step(names);
      th += isThrust(names, pyb, f.s) ? 1 : 0;
      for (const e of EV) { const d = names.includes(e); if (d && !prev[e]) ev[e]++; prev[e] = d; }
      if (goal(f.s)) {
        const okEv = EV.every((e) => ev[e] === evOrig[e]);
        return { ok: okEv, th, len: i + 1, keys: keys.slice(0, i + 1), end: f.s };
      }
    }
    return { ok: false };
  } finally { await f.close(); }
}
const rng1 = rng(+(process.env.SEED || 1));
function mutate(keys) {
  const L = keys.length; const r = rng1(); const k = keys.slice();
  const len = 1 + Math.floor(rng1() * Math.min(20, L / 2));
  const i = Math.floor(rng1() * Math.max(1, L - len));
  if (r < 0.45) k.splice(i, len);                                  // delete a block of loops
  else if (r < 0.75) { for (let j = i; j < Math.min(L, i + len); j++) k[j] = k[j].filter((x) => !["P", "L", "SEMICOLON"].includes(x)); } // drop thrust keys
  else if (r < 0.9) { for (let j = i; j < Math.min(L, i + len); j++) k[j] = k[j].filter((x) => !["W", "Q"].includes(x)); }  // drop horizontal keys
  else { for (let j = i; j < Math.min(L, i + len); j++) k[j] = []; }  // idle a block
  return k;
}
const score = (c) => c.th * 100000 + c.len;
const t0 = Date.now();
let cur = await evalKeys(origKeys);
console.log(name, "original keys from polished prefix:", cur.ok ? `ok th ${cur.th} len ${cur.len}` : "FAILS the goal");
if (!cur.ok) { console.log("needs repair; not handled here"); root.kill(); process.exit(2); }
let it = 0;
while (Date.now() - t0 < budget) {
  const cands = []; for (let c = 0; c < 3; c++) cands.push(mutate(cur.keys));
  const res = await Promise.all(cands.map((k) => evalKeys(k)));
  for (const r of res) if (r.ok && score(r) < score(cur)) { cur = r; console.log(`  it ${it} th ${r.th} len ${r.len}`); }
  it++;
}
console.log(name, "done", it, "iterations; best th", cur.th, "len", cur.len, "orig th", (await evalKeys(origKeys)).th);
// write the polished run: prefix + the candidate keys
const g = await loadPolished(parentLoops); for (const n of cur.keys) await g.step(n);
writeRun(g, parentLoops);
fs.writeFileSync(`${__dirname_fallback()}/seg/${name}.result.json`, JSON.stringify({ th: cur.th, loops: cur.len, orig_th: null, orig_loops: seg.end - seg.start, end: cur.end, parent_loops: parentLoops }, null, 1));
root.kill(); g.kill(); process.exit(0);
function __dirname_fallback() { return new URL("..", import.meta.url).pathname.replace(/\/$/, ""); }
