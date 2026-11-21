# The Electron grind (2026-11-19/20)

Goal (the user's): 3 fields a game loop, from 4.2 at the start; architecture (inlining, tables,
placement for fewer bank switches, less main RAM incl. zero page and stack, SMC for (zp),Y, work
into the fixed-time slots) alternating with an overlapping-window Sonnet grind.

## Where it is

| | first 3,000 loops | whole stimulus (32,166 loops) |
|---|---|---|
| start | 12,616 fields, 4.21/loop | 160,031 fields, 4.98/loop |
| after round 10 | 10,028 fields, 3.34/loop | 120,932 fields, 3.76/loop |
| after round 12 + plotter in the kernel bank | 9,881 fields, 3.29/loop | 118,895 fields, 3.70/loop |
| after round 13 + display race fix | 9,807 fields, 3.27/loop | 117,809 fields, 3.66/loop (state identical; pixels identical every 25 loops over the whole game) |

Every step is gated: game state identical to the BBC Micro oracle every loop (zp &00-&DF and
&0800-&0B78), the oracle's end-state md5 unchanged (26cb9d69... at 3,000 loops), the timing lock
unchanged (pal 29/712, exit 158/8), and since round 9 the view's pixels (`PIX=1`).

The game's own time is ~42k cycles a loop of ~135k: the engine and its fixed slots take ~27k a
field whatever the game does, the game gets ~12.75k a field. 3.0 fields needs ~38k.

## Tools added

- `harness/gate.sh N LOG` -- builds oracle and Electron, elkloop N loops with stall retries, md5,
  timing; `PIX=1` adds the pixel compare (KQFL=1 NOPART=1 build, view every 25 loops).
- `tools/grind/` -- the beebgame grind ported: `mkbuild_exile.sh`, `analyse.py` (liveness and
  value ranges over the whole program), `windows.py` (overlapping windows weighted by the pcprof
  profile), `elkprof.py`, `BRIEF.md` (the reviewer brief, with the rules learned the hard way),
  `ratio.py` (the bytes-for-cycles exchange rate, R = 0.1 cycles/loop per byte).
- `tools/streams.py` areas: `kern` (kernel bank, behind stubs; cold<->kern calls via xck_/xkc_),
  `lowhot` (rarely run hot-side code in free main RAM, no stubs), `hot0` (hot-only tables in the
  hot bank's &8000 page, which is zero in the plotting banks: `harness/elk.mjs`), `elkhot`
  (game state that lives in the hot bank on the Electron and in main RAM in the oracle: the object
  stack), `lowcold` (unused so far); the busiest far-call stubs in the common area with the bank
  switch inline through a dead register (`tools/stubregs.py`, `src/stubs-common.txt`).
- `tools/retag.py` (fresh block map each time), `tools/longbranch.py` (the oracle has no inlfix),
  `tools/farhandlers.py`, elkx `plog` (sideways-RAM bytes at a PC, to compare builds).

## The main architectural changes

- Far calls: common-area stubs with inline switches; zero_velocities (7 bytes, 4.4 calls a loop)
  back in hot; a cold-only cluster of hot code moved to cold.
- Space: rare hot code and data and the rarest object handlers (whole-game profile: ~5 cycles a
  loop between them) in main RAM; the keyboard scanner and the scroll's clears in the kernel bank;
  hot-only tables in the hot bank's first page.
- The object stack (294 bytes of gated state) in the hot bank: every push/pop/scan at sideways-RAM
  speed. The disassembly reaches it through other labels with Y offsets ("actually &08xx"): those
  operands are rewritten relative to object_stack_type. The harness reads it from the bank.
- The sprite plotter, the background strip plotter and the fused line builder in the kernel bank
  (76 blocks; `build/fused-k.6502` is `src/fused.6502` with its `_C` labels renamed `_K`; the sprite
  sheet is at the same address in both banks, so kern code names it directly): cold went from 316 bytes
  free to 4,400; the rarest hot routines (whole-game profile, under once in 50 loops) then moved to
  cold, freeing 365 bytes of hot.
- kq_try's sprite constants moved into the slot header (kq_consts, branch-free, fixed time).
- Eleven grind rounds so far: ~550 accepted proposals, ~450 applied after the gate's filtering.

## A display bug found on the way

elkgame's idle strip zeros a "gap" cell in every row (column `ENG_MX + WIN_W + 7`) throughout
the window. The interrupt set `ENG_MX` from the game's ring position and took the game's new
position (`elk_new`) only after the window. So for one field after a scroll the gap was the old
view's. After a jump of nine columns or more that cell is inside the new view, and the engine
zeroed a cell the game had just drawn, which nothing redrew. Whether the draw came before or after
the store depended on slot timing. That is how it surfaced: kern-area byte shifts (even 12 bytes of
padding) failed the pixel check at loop 1950. Fix in `src/elk.6502`: the engine is given the
pending position (balanced, 13 cycles).

## Lessons (also in BRIEF.md / memory)

- The state gate misses drawing: a set_screen_start_address change kept the state and moved the
  view (bisected with the pixel compare, reverted).
- The plotter uses the stack pointer's value: changing the stack depth above it (inlining
  plot_object, PHA/PLA SMCs near determine_background) changes the game.
- Moving hot code to cold can change the game: the far-call stub's stack depth matters under the
  plotter's stack-pointer protocol (find_wall_underneath_y changed the oracle's md5).
- The harness PUTs keys_pressed each loop: key-scan shortcuts that rely on decay break the gate.
- Always end with the 3,000-loop gate (a 1,000-loop gate missed a failure at 1,926) and, after
  structural moves, the whole-stimulus soak.

## What is left

- Slots: ~26k cycles a loop of slot work against 24.7k of capacity at 3.0 fields; particles will
  slow first (they take what is left).
- Background strips as overwrite units in the slots (needs fixed-time overwrite line kernels, the
  span probe's calibration and the pixel compare).
