// lib.mjs: shared helpers for the segment scripts. run.keys.bin is the whole route so far (39 bytes a loop);
// a segment starts from the loop count of its parent's end (loadTo), and commit() appends its keys to run.keys.bin,
// writes seg/NAME.keys.bin and seg/NAME.end.json, and records the segment and marks in segments.json and run.marks.json.
import { Game } from "../ctl.mjs"; import fs from "fs";
export const HERE = new URL("..", import.meta.url).pathname.replace(/\/$/, "");
const RUN = `${HERE}/run.keys.bin`;
export const hx = (n) => (n & 255).toString(16);
// the view offsets (scroll_offset_x, scroll_offset_y: whole squares, 0 = the ship at the view's centre); a segment ends with these at 0 unless a pan is recorded
export async function pans(g) { return { x: (await g.hex("snapr 8e51 1"))[0] << 24 >> 24, y: (await g.hex("snapr 8e53 1"))[0] << 24 >> 24 }; }
export async function loadTo(loops) {
  const buf = fs.readFileSync(RUN); if (buf.length < 39 * loops) throw new Error("run.keys.bin shorter than the parent end");
  const g = await Game.create(); await g.replay(buf.subarray(0, 39 * loops));
  if (g.loops !== loops) throw new Error("replay length");
  return g;
}
// world pixels of an object slot (x*16+xl/16, y*32+yl/8, as the player's px, py)
export const opx = (o) => [o.x * 16 + (o.xl >> 4), o.y * 32 + (o.yl >> 3)];
export const objs = (s, type) => s.slots.filter((o) => o.type === type && (o.x || o.y || o.xl || o.yl));
export function near(s, px, py, r = 40, type = null) {
  return s.slots.filter((o) => o.type && (type === null || o.type === type)).map((o) => ({ o, d: Math.hypot(opx(o)[0] - px, opx(o)[1] - py) })).filter((e) => e.d <= r).sort((a, b) => a.d - b.d);
}
export const show = (s) => `px ${s.px} py ${s.py} v ${s.vx},${s.vy} en ${s.energy} fl ${s.flags} held ${s.heldType} pk ${s.pockets_used}`;
// write a segment: keys = the controller's keys from parentLoops; run.keys.bin = prefix + keys
export function commit(name, g, parentLoops, { parent, route, goal, sensitivity, intent, hand_tuned = [], marks = [], start = parentLoops, regenerated = "", extra = {} }) {
  const keys = g.keyBuf().subarray(39 * parentLoops); const prefix = fs.readFileSync(RUN).subarray(0, 39 * parentLoops);
  fs.writeFileSync(`${HERE}/seg/${name}.keys.bin`, keys);
  const end = { parent_loops: parentLoops, loops: g.loops, px: g.s.px, py: g.s.py, energy: g.s.energy, held: g.s.held, heldType: g.s.heldType, pockets_used: g.s.pockets_used, vx: g.s.vx, vy: g.s.vy, ...extra };
  fs.writeFileSync(`${HERE}/seg/${name}.end.json`, JSON.stringify(end, null, 1));
  fs.writeFileSync(RUN, Buffer.concat([prefix, keys]));
  const segs = JSON.parse(fs.readFileSync(`${HERE}/segments.json`, "utf8"));
  segs.segments = segs.segments.filter((x) => x.name !== name);
  segs.segments.push({ name, script: `seg/${name}.mjs`, parent, start, end: g.loops, keys: `seg/${name}.keys.bin`, intent, route, goal, sensitivity, regenerated, hand_tuned_constants: hand_tuned, ...extra });
  segs.hand_tuned_constants = (segs.hand_tuned_constants || []).filter((h) => !h.startsWith(name + ":")).concat(hand_tuned.map((h) => `${name}: ${h}`));
  fs.writeFileSync(`${HERE}/segments.json`, JSON.stringify(segs, null, 1));
  const mk = JSON.parse(fs.readFileSync(`${HERE}/run.marks.json`, "utf8")); mk.loops = g.loops;
  mk.marks = mk.marks.filter((m) => m.loop <= parentLoops).concat(marks.map(([loop, name2]) => ({ loop, name: name2 })));
  fs.writeFileSync(`${HERE}/run.marks.json`, JSON.stringify(mk, null, 1));
  return end;
}

// bounded search by fork: each candidate is a key-name sequence (array of name lists) run from g's state in its own
// fork (copies of the machine, run concurrently); done(s) ends a candidate early; score(s, loopsUsed) lower is better
// (Infinity: failed). Returns the index of the best candidate and its score (the caller then plays it on g itself).
export async function searchFork(g, cands, { done, score, maxLoops = 300 }) {
  const res = await Promise.all(cands.map(async (seq) => {
    const f = await g.fork(); let used = 0, hit = false;
    try { for (let n = 0; n < Math.min(seq.length, maxLoops); n++) { await f.step(seq[n]); used++; if (done(f.s)) { hit = true; break; } } }
    finally { await f.close(); }
    return { sc: hit ? score(f.s, used) : Infinity };
  }));
  let best = -1; res.forEach((r, i) => { if (r.sc < Infinity && (best < 0 || r.sc < res[best].sc)) best = i; });
  return { best, score: best >= 0 ? res[best].sc : Infinity, res };
}
// a seeded PRNG (mulberry32), for candidate key sequences that are reproducible from the seed
export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
// debugging aid: the keys so far (from loop 0) to the scratchpad, so a failed segment can be inspected from its last point
export const SCRATCH = "/private/tmp/claude-501/-Users-ebenupton-exile/dc74e6d0-fe3f-4ad0-a4fc-a18ef6575404/scratchpad";
export function checkpoint(g, name) { fs.writeFileSync(`${SCRATCH}/${name}.keys.bin`, g.keyBuf()); }
// greedy search by fork toward a point: each stage tries K seeded random key runs of L loops (from the moves in
// `moves`), keeps the one whose end is nearest the point (distance + speed + energy lost), and plays it on g.
export async function greedy(g, tx, ty, { K = 16, L = 20, stages = 40, tol = 5, moves = [["P"], ["P", "W"], ["P", "Q"], ["L"], ["L", "W"], ["L", "Q"], ["W"], ["Q"], []], seed = 1 } = {}) {
  const R0 = rng(seed); const cost = (s) => Math.hypot(s.px - tx, s.py - ty) + 0.3 * (Math.abs(s.vx) + Math.abs(s.vy)) + 0.5 * (255 - s.energy);
  for (let st = 0; st < stages; st++) {
    if (Math.hypot(g.s.px - tx, g.s.py - ty) <= tol) return true;
    const cands = []; for (let c = 0; c < K; c++) { const seq = []; for (let n = 0; n < L; n++) seq.push(moves[Math.floor(R0() * moves.length)]); cands.push(seq); }
    const res = await Promise.all(cands.map(async (seq) => { const f = await g.fork(); try { for (const k of seq) await f.step(k); return cost(f.s); } finally { await f.close(); } }));
    let b = 0; res.forEach((c, i) => { if (c < res[b]) b = i; });
    for (const k of cands[b]) await g.step(k);
  }
  return Math.hypot(g.s.px - tx, g.s.py - ty) <= tol;
}

// the end loop of a committed segment (from segments.json): a script's parent is its predecessor's end
export function segEnd(name) { const d = JSON.parse(fs.readFileSync(`${HERE}/segments.json`, "utf8")); const s = d.segments.find((x) => x.name === name); if (!s) throw new Error("no segment " + name); return s.end; }
// run fn over items with at most n in flight (the emulator forks: at most 8 live at once)
export async function pool(items, fn, n = 8) {
  const out = new Array(items.length); let next = 0;
  await Promise.all(Array.from({ length: Math.min(n, items.length) }, async () => { while (next < items.length) { const i = next++; out[i] = await fn(items[i], i); } }));
  return out;
}
// energy-first greedy by fork (at most 8 forks live): each stage tries K seeded key runs of L loops from g's state; the
// run whose end is cheapest (distance to the point, speed, and 4 x energy lost) is played on g. done(s) ends early.
export async function greedyE(g, tx, ty, { K = 8, L = 12, stages = 40, tol = 5, moves = [["P"], ["P", "W"], ["P", "Q"], ["L"], ["L", "W"], ["L", "Q"], ["W"], ["Q"], []], seed = 1, done = null, extra = null } = {}) {
  const R0 = rng(seed); const cost = (s) => Math.hypot(s.px - tx, s.py - ty) + 0.3 * (Math.abs(s.vx) + Math.abs(s.vy)) + 4 * (255 - s.energy) + (extra ? extra(s) : 0);
  for (let st = 0; st < stages; st++) {
    if (done ? done(g.s) : Math.hypot(g.s.px - tx, g.s.py - ty) <= tol) return true;
    const cands = []; for (let c = 0; c < K; c++) { const seq = []; for (let n = 0; n < L; n++) seq.push(moves[Math.floor(R0() * moves.length)]); cands.push(seq); }
    const res = await pool(cands, async (seq) => { const f = await g.fork(); try { for (const k of seq) await f.step(k); return cost(f.s); } finally { await f.close(); } });
    let b = 0; res.forEach((c, i) => { if (c < res[b]) b = i; });
    for (const k of cands[b]) await g.step(k);
  }
  return done ? done(g.s) : Math.hypot(g.s.px - tx, g.s.py - ty) <= tol;
}
// carry: flyTo's rule with a one-loop key lag (session 9): steers on the velocity predicted from the last loop's keys;
// returns true at (x, y) within tol and nearly still. `held(s)` names the object carried (its slot) and returns false when
// it is lost or spilled (its timer != 0, or its type is not `full`). `tr` collects one trace line a loop.
export async function carryTo(g, x, y, { tol = 3, vmax = 7, max = 400, still = 6, full = 0x4d, tr = null } = {}) {
  const hist = []; const cl = (v) => Math.max(-vmax, Math.min(vmax, v));
  const okf = (s) => { const o = s.held >= 0 ? s.slots[s.held] : null; return !!o && o.type === full && !o.timer; };
  for (let n = 0; n < max; n++) { const s = g.s; const dx = x - s.px, dy = y - s.py;
    if (Math.abs(dx) <= tol && Math.abs(dy) <= tol && Math.abs(s.vx) <= 1 + still && Math.abs(s.vy) <= 1 + still) return true;
    const wx = cl(0.5 * dx), wy = cl(0.5 * dy); const k = [];
    const px = s.vx + 2 * hist.reduce((a, h) => a + (h.includes("W") ? 1 : 0) - (h.includes("Q") ? 1 : 0), 0);
    const py = s.vy + 2 * hist.reduce((a, h) => a + (h.includes("L") ? 1 : 0) - (h.includes("P") ? 1 : 0), 0);
    if (px < wx - 1) k.push("W"); else if (px > wx + 1) k.push("Q"); if (py > wy + 1) k.push("P"); else if (py < wy - 1) k.push("L");
    hist.push(k); if (hist.length > 1) hist.shift(); await g.step(k);
    if (tr) { const o = g.s.held >= 0 ? g.s.slots[g.s.held] : null; tr.push(`${g.loops} ${k.join("+").padEnd(4)} ship ${g.s.px},${g.s.py} v${g.s.vx},${g.s.vy} fl${g.s.flags.toString(16)} ` + (o ? `held t${o.type.toString(16)} @${opx(o)} v${o.vx},${o.vy} tm${o.timer}` : "none")); }
    if (!okf(g.s)) return false; }
  return false;
}
// MPC by fork (the enhanced route's mpc, session 9): each step tries each constant key move for `horizon` loops in its own
// fork, costs the end by distance (|dx| + |dy|/2), energy lost x4, and 500 if the held object is lost or spilled (timer != 0);
// the cheapest move is played for `commit` loops. Returns true when within tol of (tx,ty).
export const MPC_MOVES = [[], ["W"], ["Q"], ["P"], ["L"], ["P", "W"], ["P", "Q"], ["L", "W"], ["L", "Q"]];
export async function mpcTo(g, tx, ty, { horizon = 10, commit: nc = 2, moves = MPC_MOVES, max = 120, tol = 3, full = 0x4d, log = null } = {}) {
  for (let it = 0; it < max; it++) {
    if (Math.abs(g.s.px - tx) <= tol && Math.abs(g.s.py - ty) <= tol / 2 + 0.5 && g.s.held >= 0) return true;
    const e0 = g.s.energy, h0 = g.s.held;
    const res = await pool(moves, async (mv) => { const f = await g.fork(); try { let minE = 255;
      for (let i = 0; i < horizon; i++) { await f.step(mv); minE = Math.min(minE, f.s.energy); }
      const o = f.s.held >= 0 ? f.s.slots[f.s.held] : null; const lost = h0 >= 0 && (f.s.held !== h0 || !o || o.type !== full || o.timer);
      return Math.abs(f.s.px - tx) + Math.abs(f.s.py - ty) / 2 + mv.length * 0.05 + Math.max(0, e0 - minE) * 4 + (lost ? 500 : 0); } finally { await f.close(); } }, 8);
    let b = 0; res.forEach((c, i) => { if (c < res[b]) b = i; });
    if (log) log(`mpc ${g.loops} best ${JSON.stringify(moves[b])} cost ${res[b].toFixed(1)} at ${g.s.px},${g.s.py}`);
    for (let i = 0; i < nc; i++) await g.step(moves[b]);
    if (g.s.held < 0 && h0 >= 0) return false;
  }
  return false;
}
