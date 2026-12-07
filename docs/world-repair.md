# The world scroller repaired (2026-12-04)

`port/world`, the standalone Exile world scroller, failed its own check after elkgame's commits of 21–22 November:
`WORLD=1 KMASK=15 PICEVERY=5 node harness/worldtb.mjs 20000` gave 1,134 of 19,910 fields wrong, 1,805 of 3,982
pictures wrong, and no field at the standard timing (`pal 28/472 exit 156/1016` where it should read
`pal 29/712 exit 158/8`).  This note records what changed in the engine's contract, what was changed in the world's
sources and its checker, and the soak results.  **No engine change was needed**: elkgame is as it was (its one
uncommitted file, `src/raster.s`, is the min port's), and the min port's images are byte for byte the same
(`build/min/stage/w1/min-images-before.md5`, checked after).

Emulated Electron only (elkx); nothing committed.

## The reference: the old build, rebuilt

The engine the world was written against was never committed: it was elkgame's working tree on top of `30fcc10`.
It survives as `stash@{0}` (and its untracked files, `34288fa`).  Built from that stash, the world's original sources
(`build/min/stage/w1/world-before/`) give a `world.ssd` byte for byte the same as the 21 November copy in
`world/world.ssd` (f3f610e1...).  That old build, run under today's emulator and harness, gives every post-boot field
standard and 0 ring errors, **but 18 of 582 pictures wrong**, for the checker's reason in section 2 below.  So the
"0 wrong pictures" of 21 November was not quite what today's tools say even of that build.

## What changed in the engine's contract, and what the world does now

### 1. The lock is one read (elkgame `97f6743`, `326ac93`)

The two-read lock (stall to S of line 0, then a second read that stalls to S of line 1) became one read in line 0:
the counted code starts at S of line 0, a line sooner, and the engine's own top delay `CAL_TA` grew by 128 cycles
(1,042 to 1,170) so that every write from line 9 on stays where it was.  The world replaces that delay with its own
slot (`hta_j` -> `w_hta`), which still had the old length less `W_TOPFIX` = 22 cycles: so the palette line came 150
cycles early.

`W_TOPFIX` itself was a symptom.  Under the two-read lock the world's second read fell after S of line 1 and returned
at once: the frame was placed by the interrupt's entry, not locked, and 22 cycles off the slot put the palette back.
With one read issued inside line 0's fetches the lock really locks, so the slot must be the engine's length.

**Now**: the slot is `CAL_TA` (1,170) + 6 cycles (`W_TOPFIX` = -6, measured: the first-slot write lands on the 1 MHz
cycle the engine expects only at this length; -5, -7 and -8 each miss by one cycle).

### 2. The one read leaves about 80 cycles of margin, and the world's slot was not one length

A single read must be issued inside line 0's fetches (h 0-648, 81 cycles); a read before them returns at once and the
whole frame is early.  The world's slot below the window (`w_slot`: the scheduler `ex_sched` and the burn `w_burn`) is
meant to be one length, but measured (`build/min/stage/w1/tools/slotpaths.sh`, elkx `lspan` from `w_slot` to its end,
by the units that ran) it was 5,903 to 5,969 cycles: 66 cycles of spread, on top of the interrupt's entry (16 cycles).
The two-read lock had absorbed it; one read did not, and fields whose slot ran short locked early (`lock -1/-1 pal 29/8`
and the like: about 40 fields in 6,000).  The causes, all in the column units (`world/wengs.6502`; the row units were
exact):

| unit | what | before | now |
|---|---|---|---|
| calc | each pair's test: unchanged / changed and under way / changed | 48 / 51 / 54 cycles | 54 every way (`ESPAD 43` -> `49`; the under-way path `JMP es_s3b + 4`) |
| calc | the window's way from `elk_ox`: zero / left / right | 7 / 15 / 17 | 17 / 18 / 17 |
| tile | declared `ES_TILE0` against the measured | 2 cycles high | `ES_TILE0` 790 -> 789 (+-1) |
| scan | declared `ES_SCAN` against the measured | 0-4 high | `ES_SCAN` 642 -> 640 (+-2) |

The slot is now 5,939-5,969 (the rest is the commit's rare carries and wraps, +8 to +22 cycles about one commit in
16, left as they are), and `W_BUD` 2,814 -> 2,816 microseconds places the marker read at h 168-552 of line 0 (the lock
read 48 on: h 216-600), inside the fetches with about 25 cycles each side.

### 3. The window is 56 wide at character 16 (elkgame `623f8ce`)

`WIN_C` went from 15 to 16: the window starts 8 frame pixels further right.  Only the checker cared: its picture
check read the window at frame x 119; it is 127 now (as `harness/pftb.mjs`).

### 4. The leak byte (elkgame `623f8ce`, `6f327b7`)

On a real ULA each window line's last mode write shows RAM[&7E07] in its video slot, so elkgame keeps &7E07 zero:
its `build` zeroes it every field (in every build but the playfield bank's), and the strip must never store a
non-zero byte there during the window.  With `HOSTBUF` the strip's bytes are the host's, and "the host keeps the
buffer's byte bound for &7E07 zero".  The world did not: where the ring's &7E07 was a window byte it showed black (the
engine's zero: the ring check's one wrong byte, seed 12345 from field 11,649), and in a field that committed a column
whose cell at &7E00 was in the window the strip stored the tile's byte there during the window (12-24 stores in a
20,000-field run, by elkx's `leak` count: a bar on real hardware).

**Now** (`world/world.6502` `w_hta`): the engine's first top slot runs, in main RAM, a guard of one length (413
cycles, no branches; its 256-byte table page-aligned in the second resident area so that its indexed load is one
length every field): if this field commits a column and the column's cell at &7E00 is one of the window's rows, the
byte the strip would store there is zeroed, and the interrupt's tail puts it back after the window (`wh_rs`), so the
strip's page keeps the map.  The byte is line 7 of that row in the strip's page (commit's `es_m3` operand) at
`ENG_HROW + 8 row + 7`, the rows counted from the window's second line's row (`ENG_HROW`'s): one row less when the
first line is the last of its row (`ENG_K0` = 0; the window may commit off a row boundary, when it shows 17 rows).  The
rest of the slot is the bank's pad (`wbank.6502` `w_htpad`, `W_HTPAD` = 749 cycles).  The checker now expects &7E07
zero in the ring and black in the picture, as elkgame's own soak does.

What is left: in a field that does not commit, the engine's idle strip stores each line's buffer byte into one gap
column and zeroes it 3 microseconds later (the entering and the leaving store aim at the same cell); when that cell is
&7E00 the byte at &7E07 is non-zero for those 3 microseconds.  elkx counts these (`leak`: 24 stores in seed 12345's
20,000 fields) and finds no mode write made while one stood (`shown 0`): on its model of the ULA they are never seen.
The playfield bank, for comparison, lets &7E07 hold the map's byte all the time.

## The checker (`world/worldtb.mjs`, a copy of `harness/worldtb.mjs`)

`harness/worldtb.mjs` is left as it was; the maintained check is `world/worldtb.mjs`:
- the window's picture at frame x 127 (`WX0`), and lit samples outside it counted from there;
- a map pixel of colour 4 may show 4 or 0 (the map's render shows colour 0 as 4 under water: the ring check and
  `harness/pftb.mjs` already allowed it; the picture check demanded 0, which is why the old build failed it);
- &7E07: zero in the ring, black on the screen;
- the exit status is non-zero for a wrong picture too; `lockr` and `leak` are reported at the end;
- diagnostics: `PICDUMP=n` (a wrong picture's pixels, with the ring's logical colours), `LEAKDBG=f` (the guard's state
  from field f), `LEAKWW=1` (the strip's stores to &7E07).

## Results

`world/build.sh && WORLD=1 KMASK=15 PICEVERY=5 PICTMP=dir SEED=s node world/worldtb.mjs 20000` (the build:
`build/world/WORLD` 3ddf5747..., `world.ssd` d8430c25...):

| seed | fields checked | ring wrong | pictures compared | pictures wrong | post-boot fields standard | lock marker read (h, line 0) | &7E07: shown / stores |
|---|---|---|---|---|---|---|---|
| 12345 | 19,909 | 0 | 3,981 | 0 | 19,700 of 19,700 | 168-584 | 0 / 14 (transient, above) |
| 4321 | 19,909 | 0 | 3,981 | 0 | 19,700 of 19,700 | 168-520 | 0 / 0 |
| 999 | 19,909 | 0 | 3,981 | 0 | 19,700 of 19,700 | 168-552 | 0 / 0 |
| 7 | 19,909 | 0 | 3,981 | 0 | 19,700 of 19,700 | 168-520 | 0 / 0 |

Every post-boot field reads `pal 29/712 exit 158/8`, and every lock marker is on line 0 (the timing, lock and leak
counts are taken from field 300 on: `TIMEFROM`).  Speeds as before (the units' declared costs moved by 1-2 cycles):
0.21-0.27 commits and 0.20-0.24 vertical steps a field on these random walks.

Two intermediate findings, kept for the record: a guard that took the window's rows from its first line's row, not its
second's, zeroed the wrong row's byte when the window committed with its first line the last of a row (seed 12345,
fields 16,280 and 16,960: one black byte in the window's entering column, 1 picture wrong each); and before the guard,
seed 12345 showed the engine's zero at &7E07 in the window from field 11,649 on (2,483 fields with that one byte wrong).
