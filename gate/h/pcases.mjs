// pcases.mjs -- the particles' state for each way through a unit (hot/part.6502's kp_unit), made at random about the
// window as the sprite bank has it (w: plib's C.win()): for pcal.mjs and pslot_t.mjs.  gen(name, C, w, L) -> the
// state to force (plib's C.force), L the game's loop count now.  A name "a+b" is a slot of two units: way a, then b.
import { Rn, KTAB } from "./plib.mjs";
const R8 = () => Rn(256), ty11 = () => 11 * Rn(11);
const req = (C, w) => { const p = C.at(w, Rn(w.cl_w), Rn(w.cl_n)); return [ty11(), 1 + Rn(3), p.x & 255, p.y & 255, p.x >> 8, p.y >> 8, R8(), R8(), R8(), R8(), R8(), R8(), R8(), Rn(64), Rn(64), R8()]; };   // (pt: the sixteenth byte, the kind's flags as the game has them)
const crv = (C, w) => { const p = C.at(w, Rn(w.cl_w), Rn(w.cl_n)); return { ty: ty11(), fl: R8(), p: [p.x & 255, p.y & 255, p.x >> 8, p.y >> 8], vx: R8(), vy: R8(), ovx: R8(), ovy: R8(), t: R8() }; };
const anyaddr = () => [R8(), 0x30 + Rn(0x50), 0];
// a particle that will be in the clip after its move (slow, in a cell that is not at the clip's edge); or one that leaves, or dies
const part = (C, w, fate) => { const vx = Rn(17) - 8, vy = Rn(15) - 7; let dc = 1 + Rn(w.cl_w - 2), rr = 1 + Rn(w.cl_n - 2), ttl = 2 + Rn(254);
  if (fate === "dead") ttl = 1; if (fate === "xout") dc = Rn(2) ? w.cl_w + 1 + Rn(60) : 255 - Rn(60); if (fate === "yout") rr = Rn(2) ? w.cl_n + 1 + Rn(60) : 255 - Rn(60);
  if (fate === "dead" && Rn(2)) { dc = Rn(256); rr = Rn(256); }
  const p = C.at(w, dc, rr); return C.rec(fate === "fast" ? R8() : vx, fate === "fast" ? R8() : vy, p.x, p.y, ttl, R8()); };
const table = (C, w, n) => { const parts = {}, cache = {}; for (let k = 0; k < 32; k++) { parts[k] = part(C, w, "main"); cache[k] = k <= n ? anyaddr() : [R8(), 0x30 + Rn(0x50), 0]; } return { parts, cache }; };
const STEP = { step: "main", dead: "dead", xout: "xout", yout: "yout" };
export const WAYS = ["none", "new", "new0", "step", "dead", "xout", "yout", "o1", "o2", "o2p", "make", "makefull"];
export const PAIRS = ["none+none", "new+step", "new0+none", "step+step", "step+dead", "step+xout", "step+yout", "dead+step", "xout+step", "yout+step", "dead+dead", "step+none", "step+new", "step+make", "step+o1", "step+o2",
  "dead+make", "yout+o1", "xout+none", "o1+o2", "o2+make", "o2+none", "make+make", "make+o1", "make+none", "makefull+makefull", "make+new", "make+step", "o1+o2b"];
export function gen(name, C, w, L) {
  const [a, b] = name.split("+"); const n = a === "makefull" ? 31 : a === "new0" ? -1 : (a === "make" ? Rn(31) - 1 + (b === "make" ? 0 : 0) : 1 + Rn(31));
  const st = { hold: 0, n, left: 0, idx: 0, seen: L, loop: L, crn: 0, crph: 0, head: 0, tail: 0, rng: [R8(), R8(), R8(), R8() | 1], wl: Rn(4) ? 0xffff : (w.wy << 3) + Rn(1024), ...table(C, w, n), cr: crv(C, w), q: req(C, w) };
  const pending = (way) => {   // what the unit after the pass's last step is to find
    if (way === "new") st.seen = (L - 1 - Rn(3)) & 255; else if (way === "o1") { st.head = 16; } else if (way === "o2" || way === "o2b") { st.head = 16; st.crph = 1; }
    else if (way === "make" || way === "makefull") { st.crn = 1 + Rn(3); if (way === "makefull") { st.n = 31; } } };
  if (a === "held") st.hold = 1;
  else if (a in STEP) { const i = b in STEP ? 1 : 0; if (st.n < i) st.n = i; st.idx = 8 * i; st.left = i + 1;   // (the particle stepped is kp_left - 1: so in every build since section 23)
    st.parts[i] = part(C, w, STEP[a]);
    if (b in STEP) st.parts[i - 1] = part(C, w, STEP[b]); else if (b) pending(b); }
  else if (a === "new" || a === "new0") { st.seen = (L - 1 - Rn(3)) & 255; if (b === "step") st.parts[st.n] = part(C, w, "main"); }
  else if (a === "o1") { st.head = 16; } else if (a === "o2p") { st.head = 16; st.crph = 1; st.seen = (L - 2 - Rn(200)) & 255; }   // (E67: a pass begun with it)
  else if (a === "o2") { st.head = 16; st.crph = 1; if (b === "make") st.q[1] = 1 + Rn(3); if (b === "none") st.q[1] = 0; }
  else if (a === "make" || a === "makefull") { st.crn = b === "make" || b === "makefull" ? 2 + Rn(2) : 1; if (b === "o1") st.head = 16; if (b === "new") st.seen = (L - 1) & 255; if (b === "step") { st.left = 0; } }
  if (a === "make" && b === "step") { st.left = 1; st.idx = 0; st.crn = 0; st.parts[0] = part(C, w, "main"); st.name2 = "step+make"; st.crn = 1; }   // (a step comes before a making: the same two units, the other way round)
  return st;
}
