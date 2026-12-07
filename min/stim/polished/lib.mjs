// lib.mjs (polished): frugal beam search by fork, and replay/writing helpers. Objective: minimise thrust loops, then loops.
// Thrust loop: P, L or SEMICOLON (booster) held; or W/Q held while the ship is not on the floor (in air: jet thrust).
// W/Q on the floor (py unchanged over the loop and |vy| <= 3) is walking or pushing, not thrust; falling is not thrust.
// Live forks are capped: at most 8 at once (B = 4 nodes; evaluation forks are closed at once; old nodes close as their
// children are made). Every fork is closed in a finally block.
import { Game } from "../ctl.mjs"; import fs from "fs";
export const HERE = new URL(".", import.meta.url).pathname.replace(/\/$/, "");
export const RUN = `${HERE}/run.keys.bin`;
export const THR = new Set(["P", "L", "SEMICOLON"]);
export function isThrust(names, pyBefore, s) {
  if (names.some((n) => THR.has(n))) return true;
  const horiz = names.includes("W") || names.includes("Q");
  const grounded = Math.abs(s.py - pyBefore) <= 1 && Math.abs(s.vy) <= 6;
  return horiz && !grounded;
}
export async function loadPolished(loops) {
  const buf = fs.readFileSync(RUN); if (buf.length < 39 * loops) throw new Error("polished run shorter than parent end");
  const g = await Game.create(); await g.replay(buf.subarray(0, 39 * loops));
  if (g.loops !== loops) throw new Error("replay length");
  return g;
}
const MOVES = [[], ["W"], ["Q"], ["P"], ["L"], ["W", "P"], ["Q", "P"], ["W", "L"], ["Q", "L"]];
// stages: [{ goal(s), h(s) }]; a node advances a stage when its goal holds. root: a Game (not closed here).
// Returns best { path, th, loops, end } by (fewest thrust, then fewest loops), or null.
export async function beam(root, stages, { moves = MOVES, B = 4, maxDepth = 300, perLayer = 2, log = () => {} } = {}) {
  const adv = (s, st) => { while (st < stages.length && stages[st].goal(s)) st++; return st; };
  let nodes = [{ g: root, owned: false, path: [], th: 0, stage: adv(root.s, 0), py: root.s.py }];
  let best = null;
  for (let depth = 1; depth <= maxDepth && nodes.length; depth++) {
    const cands = [];
    for (const nd of nodes) for (const m of moves) {
      let s; const f = await nd.g.fork();
      try { await f.step(m); s = f.s; } finally { await f.close(); }
      const th = nd.th + (isThrust(m, nd.py, s) ? 1 : 0);
      const c = { parent: nd, m, th, stage: adv(s, nd.stage), s, path: nd.path.concat([m]) };
      cands.push(c);
      if (c.stage === stages.length && (!best || th < best.th || (th === best.th && depth < best.loops)))
        best = { path: c.path, th, loops: depth, end: s };
    }
    // select: per thrust layer (ascending) keep perLayer distinct best, total at most B
    const live = cands.filter((c) => c.stage < stages.length && (!best || c.th <= best.th));
    live.sort((a, b) => (a.th - b.th) || (b.stage - a.stage) || (stages[a.stage].h(a.s) - stages[b.stage].h(b.s)));
    const keep = []; const seen = new Set();
    for (const c of live) {
      const k = [c.s.px, c.s.py, c.s.vx, c.s.vy, c.stage, c.th].join(",");
      if (seen.has(k) || keep.length >= B) continue;
      const layerN = keep.filter((x) => x.th === c.th).length; if (layerN >= perLayer) continue;
      seen.add(k); keep.push(c);
    }
    // build the new nodes: each old node's chosen children are forked from it, then the old node is closed
    const next = [];
    for (const nd of nodes) {
      for (const c of keep.filter((x) => x.parent === nd)) {
        const f = await nd.g.fork(); try { await f.step(c.m); next.push({ g: f, owned: true, path: c.path, th: c.th, stage: c.stage, py: c.s.py }); }
        catch (e) { await f.close(); throw e; }
      }
      if (nd.owned) await nd.g.close();
    }
    nodes = next;
    log(`depth ${depth} nodes ${nodes.length} best ${best ? best.th + "/" + best.loops : "-"}`);
  }
  for (const nd of nodes) if (nd.owned) await nd.g.close();
  return best;
}
// the polished run: its prefix to parentLoops plus the keys the Game has played since then
export function writeRun(g, parentLoops) {
  const prefix = parentLoops ? fs.readFileSync(RUN).subarray(0, 39 * parentLoops) : Buffer.alloc(0);
  fs.writeFileSync(RUN, Buffer.concat([prefix, g.keyBuf().subarray(39 * parentLoops)]));
}

// Layered search (the objective is lexicographic: thrust count first). Level t holds the states reached with t thrust
// loops; a state is expanded by replaying its path on a fork of the root (so at most 3 forks are live: root, replay, child).
// Zero-thrust moves stay in the level, thrust moves go to the next. Within a level, expansions are best-first by stage
// then h. Stops at the first level where a goal state is reached, after exploring that level; returns the best path.
export async function levelSearch(root, stages, { moves = MOVES, E = 80, maxT = 15, maxLoops = 300, log = () => {} } = {}) {
  const adv = (s, st) => { while (st < stages.length && stages[st].goal(s)) st++; return st; };
  const key = (s, st, th) => [s.px, s.py, s.vx, s.vy, st, th].join(",");
  const frontier = [[]]; const seen = new Set();
  frontier[0].push({ path: [], th: 0, stage: adv(root.s, 0), s: root.s, py: root.s.py });
  seen.add(key(root.s, frontier[0][0].stage, 0));
  let best = null;
  for (let t = 0; t <= maxT; t++) {
    frontier[t] = frontier[t] || []; let expanded = 0;
    const cmp = (a, b) => (b.stage - a.stage) || (stages[a.stage].h(a.s) - stages[b.stage].h(b.s)) || (a.path.length - b.path.length);
    while (frontier[t].length && expanded < E) {
      frontier[t].sort(cmp); const nd = frontier[t].shift(); expanded++;
      if (nd.path.length >= maxLoops) continue;
      const f = await root.fork();
      try {
        for (const m of nd.path) await f.step(m);
        for (const m of moves) {
          const c = await f.fork(); let s;
          try { await c.step(m); s = c.s; } finally { await c.close(); }
          const th = t + (isThrust(m, nd.py, s) ? 1 : 0);
          const cs = adv(s, nd.stage); const path = nd.path.concat([m]);
          if (cs === stages.length) {
            if (!best || th < best.th || (th === best.th && path.length < best.loops)) best = { path, th, loops: path.length, end: s };
            continue;
          }
          const k = key(s, cs, th); if (seen.has(k)) continue; seen.add(k);
          (frontier[th] = frontier[th] || []).push({ path, th, stage: cs, s, py: s.py });
        }
      } finally { await f.close(); }
    }
    log(`level ${t} expanded ${expanded} frontier ${frontier[t] ? frontier[t].length : 0} best ${best ? best.th + "/" + best.loops : "-"}`);
    if (best && best.th <= t) break;
  }
  return best;
}
// step a Game and count its thrust loops in g.th (the segment's running thrust count; g.th starts at 0)
export async function tstep(g, names = []) { const pyb = g.s.py; const s = await g.step(names); g.th = (g.th || 0) + (isThrust(names, pyb, s) ? 1 : 0); return s; }
// step with names until pred(state) (checked before each loop); false after max loops
export async function tuntil(g, names, pred, max = 300) { for (let i = 0; i < max; i++) { if (pred(g.s)) return true; await tstep(g, typeof names === "function" ? names(g.s) : names); } return pred(g.s); }
// seeded PRNG (mulberry32)
export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
