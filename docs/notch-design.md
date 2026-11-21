# Notch vertical for the world scroller (design, not yet built)

User's definition (2026-11-20): as the elkgame demo. Rather than decoding a thin row across all tiles, each
vertical step fully decodes one CLASS of the incoming tile row's tiles (all four cell rows of each), the class
rotating with the phase so a whole tile row is done as the window moves one tile height.
User's constraints: (1) the class is keyed to WORLD coordinates (map square column), not screen position;
(2) the top and bottom of the vertical (column) edge must operate in full tile heights.

## Geometry
- Tile = 8 cells x 4 cell rows = 32 lines = 16 two-line steps. Window 128 lines = 4 tile rows exactly, so
  the top and bottom edges share one phase. y = window top line; T4 = y >> 5; k = (y & 31) >> 2 (0-7).
- Class of a tile = its square column mod 8 (world-keyed): 8 classes, one class per 4 lines (2 steps), and
  the window (7.1 squares wide) holds one tile of each class, sometimes two.

## Invariant
- Tile rows T4 .. T4+4: every tile in the window's columns whole.
- Below, row T4+5: tiles of class < k whole.   Above, row T4-1: tiles of class >= k whole.
- Step down k -> k+1: decode class k of row T4+5 (k = 7 -> 0: class 7, then T4 += 1).
- Step up k -> k-1: decode class k-1 of row T4-1 (k = 0 -> 7: T4 -= 1, class 7 of the new row T4-1).
- Sub-steps within a class (y & 3 = 2) decode nothing: a tile (~7,000 cycles) has two fields.
- Ring: rows T4-1 .. T4+5 = 28 cell rows of the 35.5 the ring holds.

## Columns (constraint 2)
An entering column must keep the invariant, so its edge is whole tiles: rows T4 .. T4+4 always (20 cell
rows), plus the tile in row T4-1 / T4+5 when that square column's class is on the whole side.
- Visible rows (16-17) still go through elkgame's strip (their ring cells are border until the window shifts).
- Off-window rows are written straight to the ring in the slot (they are gap cells of invisible rows).
- Leaving column: zero the same extent (strip for visible rows; direct for the rest) so borders stay black.
- Units become whole tiles of a pair (4 rows, constant cost ~1,900): no rows-fit logic.

## Cost estimate (not measured)
- Vertical: one tile (es_ptx 240 + 4 x (ring patch 215 + 4 pairs x 398)) ~ 7,500 per 2 fields of 11,256.
  A class with two tiles in the window is ~15,000: needs its two fields plus slack, or a 16-class variant.
- Across: 20-28 rows a pair instead of 17: ~12,700 a pair vs 11,256 for two fields -> ~0.88 col/field
  unless more budget is found (the three idle top slots, 3,010 cycles).

## Where things are
world/wvert.6502 (thin-row units to replace), world/wplan.6502 (row planner to replace), world/wcplan.6502
(column planner: extend to whole tiles and off-window rows), world/wengs.6502 es_u_tile / es_u_commit.

## Revision (user, 2026-11-20): window 56 cells, half-tile units

Decided: window 56 cells (elkgame WIN_W=56 via env, BUILD=build/w56; done and soaked, snapshot world.K) and
the basic unit is the TOP OR BOTTOM HALF of a tile (2 cell rows, 16 lines = 8 steps), so the phase IS the
class and every 2-line step brings one class into play.

- y = window top line (8 my + oy). Half-row H = y >> 4; k = (y & 15) >> 1 (0-7). Class = square column & 7.
- Invariant: half-rows H .. H+8 whole (cell rows 2H .. 2H+17) across the window's columns; below, half-row
  H+9 whole for classes < k; above, half-row H-1 whole for classes >= k.
- Step down: decode class k of half-row H+9, then k += 1 (7 -> 0: H += 1). Step up: k -= 1 (0 -> 7:
  H -= 1), decode class k (new) of half-row H-1 (new H).
- A step may be taken once the previous step's half-tile is done; the half-tile itself is never visible
  when decoded, so there is no waiting at boundaries. One unit ~3,950 cycles (est.) of a 5,628 slot.
- With 56 cells the window spans 7 or 8 square columns: one class may have no tile (a step that decodes
  nothing). The half-tile is clipped to the window's columns (pairs inside [W, W+56); from an odd W the
  half-pairs at the edges go to the dummy page).
- COLUMN EDGE: exactly one of "class < k" / "class >= k" holds, so every column is exactly 20 cell rows:
  [2H, 2H+19] if class < k, else [2H-2, 2H+17]. That is HBUF's 20 rows a column. Visible rows via the
  strip; the 3-4 off-window rows copied straight to the ring at the commit; the leaving column zeroed over
  the same 20 rows. Commits need no longer wait for row alignment, but a vertical step changes k/H and so
  the wanted range: strips are retargeted (calc) as now.
- Keep a per-field zero of the cell below the bottom visible row at the window's left column (es_zs) unless
  the 20-row range provably covers it (it does not when the range is [2H-2, 2H+17] and k >= 4).
- Est. cost across: +3 rows a pair, + off-window copy and zero at each commit (~800 a column): ~13,500 a
  pair vs 11,256 for two fields (~0.83 col/field) until the top slots are used.

State at world.K: thin-row vertical still in place (1.4-1.6 lines/field at 56 cells: odd columns now have
two ragged pairs); across 1.000; soak 20,000 fields 0 wrong, 0 late.
