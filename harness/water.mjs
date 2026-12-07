// water.mjs (wa): the water split's expected picture (docs/minimal-port-plan.md section 47; pf/water.6502, elkgame WATER=1).
// expect(WL, x, y, sched): from the four ranges' levels (WL: 8 bytes, low bytes then high, as main memory's WL_L/WL_H) and the
// window (x byte column, y line): { cls, n, blip, fpga1 } as pf_water works it out; bg(e, l): the background's (logical colour 0's)
// colour on window line l as the dump's 3-bit value (4 blue, 2 green, 1 red: pftb's col()), 0 black.
export const BLUE = 4, CYAN = 6;
// (section 50, BG8: the background is logical colour 8 and colour 0 is black always: expect(..., bg8) carries it; bgl(E) is the
// background's logical colour; the margins show nothing but black; the surface is cyan only for u >= 2 (u < 2: blue, no time))
// (cy, section 61: a bank with the surface's cyan at every lead-in (pw_tcx in its symbols) gives bg8 = 2: cyan for u < 2 too, on line 0 as well)
export const bg8of = (syms) => syms && syms.pf_bg8 !== undefined && (syms.pw_tcx !== undefined ? 2 : true);
export const bgl = (E) => (E.bg8 ? 8 : 0);
export function expect(WL, x, y, sched = 8, bg8 = false) {
  const lv = (r) => WL[r] | WL[4 + r] << 8, sx = x >> 3, r = sx >= 0xa0 ? 3 : sx >= 0x74 ? 2 : sx >= 0x54 ? 1 : 0;
  const level = lv(r) >= lv(1) ? lv(1) : lv(r);                              // (the game's: range 1, the endgame's, if it is higher)
  const D = level - (8 * y + 1);                                            // (8 levels a line, the borrow; unsigned, as the original: no wrap)
  const cls = D < 0 ? 0 : D < 8 ? 1 : D < 1024 ? 2 : 3, n = cls === 2 ? D >> 3 : cls === 1 ? 0 : -1;
  const t = (16 - (x & 255)) & 7, u = sched ? (t ? t + 1 : 0) : t;          // (the lead-in: the real ULA's schedule, or the FPGA's)
  return { cls, n, level, blip: u < 2, u, bg8 };
}
export function bg(E, l) {
  if (E.cls === 0) return BLUE;
  if (E.cls === 3) return 0;
  if (l < E.n) return 0;
  if (l > E.n) return BLUE;
  if (E.bg8 === 2) return CYAN;                                              // (cy: cyan at every lead-in, on line 0 too)
  if (E.n === 0) return E.blip ? BLUE : CYAN;                                 // (the palette line: no cyan when u < 2)
  if (E.bg8) return E.u < 2 ? BLUE : CYAN;                                   // (BG8: the u < 2 variants' tag turns colour 8 blue, no cyan)
  return E.u === 1 ? BLUE : CYAN;                                             // (u = 1, the FPGA schedule only: no cyan)
}
// a MODE 2 byte's two pixels' logical colours (0-15)
export const logical = (b) => [((b >> 7) & 1) << 3 | ((b >> 5) & 1) << 2 | ((b >> 3) & 1) << 1 | ((b >> 1) & 1), ((b >> 6) & 1) << 3 | ((b >> 4) & 1) << 2 | ((b >> 2) & 1) << 1 | (b & 1)];
// outside(E, X, Y, c): may a lit sample outside the window's box show this?  On window lines (30-157) the background's colour
// (the margins are gap cells: colour 0); and three edges of the changes' timing: the line above the surface's right margin turns
// blue at its end (the tail's &FE08 store, S - 3 us); its own left margin and the next line's change between blue and cyan where the
// variant's &FE09 store lands (S + 17 .. S + 31 us, by the lead-in); and line 158's first pixels show line 157's background until the window's exit blackens the palette
// (VX, at h 8)
export function outside(E, X, Y, c) {
  if (E.bg8) return false;                                                    // (BG8: the margins are colour 0, black always: nothing may show)
  const l = Y - 30;
  if (l >= 0 && l < 128 && c === bg(E, l)) return true;
  if (E.cls === 2 && l === E.n - 1 && c === BLUE && X >= 600) return true;
  if (E.cls === 2 && (l === E.n || l === E.n + 1) && (c === CYAN || c === BLUE) && X < 127) return true;   // (the &FE09 store lands in the left margin: S + 17 .. S + 31 us by the lead-in)
  if (l === 128 && E.cls !== 3 && ((X < 16 && (c === bg(E, 127) || c === CYAN)) || (X < 64 && c === 2))) return true;   // (VX's &FE08 store first, then &FE09's: a cyan line 127 passes through green)
  return false;
}
