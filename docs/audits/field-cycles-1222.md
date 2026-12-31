# Where a field's cycles go, the waits, the particles' capacity (an-field, 2026-12-22)

Measured on tree `fin4` (P27 + E19, `PQ_WT` 10) with a fresh per-(slot, PC) profile (`bench/prof-af-fin4`, kept sparse in
`an-field/win/`) and a logger run of the 108 windows (`bench/af-u-fin4`: every unit's kind, the pass, the waits, the tail's ops).
Variants were built in the private copy `build/stage/gt-af` and measured with `bench/wm.sh` against `af0` (the untouched copy:
3.149 / 4.958, as expected). Figures are 2 MHz cycles; "rand / worst" are the random and the worst windows.

## Bottom line

| build (in the copy) | windows mean rand / worst | against the baseline 3.426 / 5.387 | wind steps a loop | ops half drawn (the man's) | publish waits a loop |
|---|---|---|---|---|---|
| `af0` = fin4, `PQ_WT` 10 | 3.149 / 4.958 | -8.08% / -7.96% | 0.89 | 1.26% (0.21%) | 0.021 |
| `af20` = the live tree now, `PQ_WT` 20 | 3.132 / 4.936 | -8.58% / -8.37% | 0.83 | 1.30% (0.22%) | 0.021 |
| **`afB`** = `af20` + the man's op waits one tail only (`man-margin.patch`) | **3.123 / 4.928** | **-8.84% / -8.52%** | 0.85 | 1.25% (0.13%) | 0.008 |
| `afB255` = `afB` with the loop-start wait off (`PQ_WT` 255) | 3.114 / 4.913 | -9.11% / -8.80% | 0.79 | 1.25% (0.14%) | 0.009 |
| the 10% target | 3.083 / 4.848 | | bar 0.70 | limit 1.38% | |

- **Built and tested: `man-margin.patch`** (two constants in `hot/dx.6502`: `XB_PWN` 6 -> 1, `XB_PMR` 10 -> 66): -0.29% / -0.16%
  on top of the live tree, publish waits down from 0.021 to 0.008 a loop, the man's half-drawn ops down from 0.22% to 0.13%.
- **The loop-start wait still costs 0.3%** at `PQ_WT` 20 (3.123 -> 3.114, 4.928 -> 4.913) and buys 0.06 of wind steps, with the
  bar now at 0.70 and the wind scene at 0.79 without it.
- **The gap after both is about 380 cycles a loop on random windows and 800 on the worst.** Nothing I measured in the engine
  closes it: the idle units are in the wrong fields, the padding inside units is fixed time, and all bank crossings together are
  260 / 420 cycles a loop.
- **The brief's "883 cycles a loop" for publish waits is elapsed time.** The foreground's own loss is the spin in `sd_w`: 167 / 38
  cycles a loop. The larger wait was E19's: `pq_wait` spun 383 / 489 cycles a loop at `PQ_WT` 10.

## 1. Where a field's cycles go (fin4)

Windows with a loop over 60 fields (a jump's redraw) are left out, as `bench/o4an.py` does: 34 random windows (4,998 loops, 3.078
fields a loop) and 57 worst (7,988 loops, 4.947). A field is 40,033 cycles.

| context | rand, a loop | worst, a loop | rand, a field | worst, a field |
|---|---|---|---|---|
| **tile bank's frame (fixed)**: engine 15,289; water split and line tails 2,765; step jobs in the long slot 1,233 / 833; gates 89 | 59,632 | 93,782 | 19,375 | 18,956 |
| **units and slots (fixed)** | 25,575 | 42,687 | 8,309 | 8,628 |
| **foreground** | 28,566 | 46,610 | 9,281 | 9,421 |
| - game logic, game bank | 24,954 | 40,545 | 8,108 | 8,195 |
| - game's cold code in main memory (1 MHz) | 758 | 1,062 | 246 | 215 |
| - plot logic and `vw_make` (spr) | 1,401 | 2,565 | 455 | 518 |
| - record building (`dw_*`, `dp_new`, `q_*`) | 784 | 1,404 | 255 | 284 |
| - `q_locate`, colour tables | 241 | 485 | 78 | 98 |
| - map lookup 184 / 197; spr UI-area code 145 / 203; thunk bytes 53 / 86; `sp_act`, `sp_dr` 47 / 62 | 429 | 548 | 139 | 111 |
| **foreground waits (spin)** | 549 | 527 | 179 | 107 |
| - `pq_wait` (E19, `PQ_WT` 10) | 383 | 489 | 124 | 99 |
| - `sd_w` (publish waits and loop-start drains) | 167 | 38 | 54 | 8 |
| **tail (drawing, variable time)** | 6,619 | 11,372 | 2,151 | 2,298 |
| - executor: scan, costing, per-op (`xe_run`, `xr_*`) | 936 | 1,493 | 304 | 302 |
| - image clip and set-up (`xe_img`, `xi_*`, L job) | 962 | 1,677 | 312 | 339 |
| - cell-row set-up (`qu_cell`, `qd_cell`, `qu_nx`, `qh_nc`) | 962 | 1,183 | 312 | 239 |
| - hot line loops | 1,612 | 1,816 | 524 | 367 |
| - sheet loop (`a_*`) 828 / 2,911; span staging and thunk 144 / 277 | 972 | 3,188 | 315 | 644 |
| - rows queued as jobs (`qg_*`) | 307 | 417 | 100 | 84 |
| - sound tick run in the tail (game bank) | 382 | 796 | 124 | 161 |
| - tick hand-over and glue (`sq_end`, `sq_del`) | 321 | 550 | 104 | 111 |
| - tail entry (`sp_exec`, the charge) | 152 | 230 | 50 | 46 |
| **stub: interrupt entry and exit, `lw_*`** | 924 | 1,485 | 300 | 300 |
| `sp_field` (window step bookkeeping, hot and spr) | 722 | 841 | 234 | 170 |
| playfield tail (tile bank, variable time) | 502 | 573 | 163 | 116 |
| MOS and low thunks | 127 | 184 | 41 | 37 |

Variable time is 12,349 cycles a field: foreground 9,281, waits 179, tail 2,151, stub 300, `sp_field` 234, playfield tail 163,
MOS 41. Game logic by routine (rand / worst a loop): `process_object` 1,671 / 2,443; `p_sk_s` 1,239 / 1,814;
`do_object_wall_collisions` 907 / 1,317; `plot_object` 896 / 1,313; `no_anti_gravity` 724 / 1,111; `dws_body` 259 / 942;
`not_exploding` 601 / 935; `get_wall_start_7c_7f` 417 / 782; `p_wl_got` 534 / 755; `p_gw_ox` 398 / 668.

### The units: what each one ran (logger census, units a field)

| | rand | worst |
|---|---|---|
| stepping fields | 20.4% | 13.9% |
| non-stepping field, long slot (11 units): job / sound item / particle step / make / open / new pass / **nothing** | 3.46 / 2.18 / 1.41 / 0.30 / 0.48 / 0.22 / **2.94** | 2.47 / 3.17 / 1.31 / 0.47 / 0.56 / 0.14 / **2.87** |
| non-stepping field, slots 6-8 (5.7 units): job / step / make / open / new / **nothing** | 0.72 / 1.14 / 0.20 / 0.25 / 0.06 / **3.27** | 0.49 / 1.24 / 0.41 / 0.33 / 0.03 / **3.29** |
| stepping field, all its units (6.1 / 5.8, of which 1.35 / 1.00 in the stepped long slot): job / step / make / open / new / **nothing** | 0.71 / 2.30 / 0.26 / 0.49 / 0.37 / **1.97** | 0.45 / 2.45 / 0.31 / 0.49 / 0.35 / **1.79** |

Idle burn, cycles a field:

| | rand | worst |
|---|---|---|
| whole idle units, non-stepping field | 3,144 | 3,116 |
| whole idle units, stepping field | 995 | 905 |
| whole idle units, all fields | 2,705 (5.35 units) | 2,809 (5.55 units) |
| pads inside particle units (new pass 378, dead 140, out 74, open2 56) | 173 | 139 |
| pads inside jobs (rows the cell row lacks, `KJ_P` 33) | 211 | 185 |
| pads inside sound items (a channel at rest 346 + 80, a ticking one 80, the divider 50) | 275 | 496 |
| slot 7's end pads (194 / 64 / 222), `KP_LQ` + `KP_LP` 66, stepped-slot burn (243 / 208 a stepping field) | 267 | 260 |
| **all idle burn** | **about 3,630** | **about 3,890** |

The project's starting figure (3,764 / 4,095) was whole idle units only: that is 2,705 / 2,809 now.

### What variable-time work could still move into idle units

The idle units are plentiful on average but not where the work is. A job must run before the next window is shown, so a tail can
only use the 16 columns before that window (`JQ_G`); the man's op alone is 32 column-rows. Rows a loop (rand / worst):

| cell rows of hot images | rand | worst |
|---|---|---|
| all | 6.69 | 8.42 |
| queued | 3.17 | 3.88 |
| too short (under `JQ_M` + 1 or `JQ_S` + 1 lines) | 2.36 | 3.24 |
| long enough, no room left | 1.06 | 1.12 |
| refused by `JQ_R` | 0.10 | 0.18 |

Hot bytes drawn a loop: 76 / 88 in jobs, 61 / 67 in the tail.

| candidate | measured or estimated win, rand / worst | verdict |
|---|---|---|
| Looser queue rules (`JQ_S`, `JQ_R`, `JQ_M`): five variants built | 3.132-3.140 / 4.935-4.944 against 3.132 / 4.936: none | exhausted; no change |
| Sheet rows as jobs | -0.09% (SJ-REPORT), nearly all spare bytes | not worth it |
| The in-tail tick (42% / 30% of fields keep it: 382 / 796 a loop) by reserving units for it | a tick's 5 columns are worth about 1,050 cycles of row drawing against about 400 of tick: negative | no |
| Items only for sounding channels (0.45 / 0.86 items a field are a channel at rest) so that more ticks are handed over | about 0.1% (the project's own count) | small; needs a re-timed item |
| Record building, plot logic | the game reads their results in the same loop | cannot move |
| Executor scan, image and row set-up (2,860 / 4,353) as "whole-image jobs" | bounded by the same 16 columns; an-tail file 12 | not proposed |
| `kp_forget` and the clip out of `sp_field` (722 / 841 a loop in all) | 100-300 estimated (perf-inventory) | open, unmeasured here |

## 2. Publish waits

`bench/o4an.py` on fin4: 0.021 a loop, 883 cycles a loop. Split by window kind (logger run, long-loop windows left out):

| | rand | worst |
|---|---|---|
| publish waits a loop | 0.043 | 0.011 |
| elapsed, cycles a loop (each) | 1,736 (40,064) | 506 (47,066) |
| **foreground spin in `sd_w`, cycles a loop** | **167** | **38** |
| the slot waited for: the man / another object | 150 / 67 | 68 / 18 |
| display ends inside the wait: one / two | 207 / 10 | 70 / 16 |
| ops outstanding at the wait: one / more | 203 / 14 | 69 / 17 |
| the waited op's cost (64-cycle units): under 100 / 100-164 / 165 or more | 18 / 141 / 58 | 4 / 74 / 8 |
| tails since the slot's earlier publish: 0 / 1 / 2 / 3 / 4 or more | 24 / 73 / 67 / 32 / 21 | 1 / 3 / 9 / 17 / 56 |
| tails that stopped at an op for time in between (`xr_w`) | 388, of them 362 at the waited slot | 345, 284 at the waited slot |
| time left / the op's cost at those stops (units) | 81 / 105 | 91 / 119 |
| loop-start drains that waited | 4 | 4 |

What they are: two in three are the man's op, alone in the queue, costing 100-164 units (6,400-10,500 cycles). With its margin
(`XB_PM` 28, `XB_PMC` 66) it fits no ordinary tail (168 units less the tick's charge), so `pm_dc` passes it over tail after tail:
`XB_PWN` let it wait 6 tails before the margin eased by 10, and a loop is 3 to 5 fields, so the next publish of the man came
first and the foreground waited. Every wait ends at the next tail (the waited op is drawn whatever its time); 26 of 303 ran over a
second display end. 25 were a slot published twice inside one field, which no ordering can avoid.

The win available is the spin, not the elapsed time: the rest of the field is the frame and the tail doing work that is due
anyway. So the ceiling for this whole question is 167 / 38 cycles a loop (0.43% / 0.06%).

### Tried here (all on `af20`: 3.132 / 4.936, waits 0.021, half drawn 1.30%, the man's 0.22%)

| `XB_PWN` / `XB_PMR` / `XB_PWX` / `XB_PM` / `XB_PMC` | rand / worst | publish waits a loop | half drawn (the man's) |
|---|---|---|---|
| 6 / 10 / 25 / 28 / 66 (as it is) | 3.132 / 4.936 | 0.021 | 1.30% (0.22%) |
| 2 / 10 / 3 / 28 / 66 | 3.127 / 4.933 | 0.011 | 1.30% (0.36%) |
| 1 / 10 / 2 / 28 / 66 (drawn whatever at the second tail) | 3.125 / 4.931 | 0.008 | 1.41% (0.66%): over the limit |
| 2 / 20 / 4 / 28 / 66 | 3.127 / 4.931 | 0.011 | 1.30% (0.20%) |
| 6 / 10 / 25 / 20 / 50 (smaller margins) | 3.127 / 4.931 | 0.014 | 1.29% (0.14%) |
| 1 / 30 / 25 / 28 / 66 | 3.124 / 4.930 | 0.010 | 1.26% (0.14%) |
| 1 / 45 / 25 / 28 / 66 | 3.124 / 4.930 | 0.009 | 1.27% (0.15%) |
| 1 / 30 / 25 / 20 / 50 | 3.123 / 4.930 | 0.009 | 1.27% (0.15%) |
| **1 / 66 / 25 / 28 / 66 (built: `afB`)** | **3.123 / 4.928** | **0.008** | **1.25% (0.13%)** |

The margin is a safety allowance against the cost model; after one tail's wait the op is taken at its modelled cost if that fits
the time left. The man is torn less, not more, because the forced draw during a wait was what tore him.

Already tried by the project and dropped: waited-op-first ring rotation (+0.02%), `XB_SAFE` 165 (worse), `XB_BIG` 150 -> 165
(kept, E14). Not proposed: drawing in the wait from the foreground (a foreground screen write); splitting the man's op into
jobs (he already fills the 16 columns). What is left after `afB` is 0.008 a loop, about 60 / 15 cycles of spin.

## 3. Particle capacity in scrolling fields

| `PQ_WT` (copy, otherwise the live tree) | rand / worst | wind steps a loop | thrust |
|---|---|---|---|
| 10 (`af0`) | 3.149 / 4.958 | 0.89 (REPORT.md) | 0.98 |
| 20 (`af20`) | 3.132 / 4.936 | 0.83 | 0.97 |
| 255 (`af255`: no wait) | 3.122 / 4.919 | 0.80 | 0.97 |
| 20 with `man-margin.patch` (`afB`) | 3.123 / 4.928 | 0.85 | 0.97 |
| 255 with `man-margin.patch` (`afB255`) | 3.114 / 4.913 | 0.79 | 0.97 |

The check's noise is about 0.03, so 0.79 to 0.85 are one population. On fin4 the wait was entered in 32% / 48% of loops (the pass
began with 10 or more), really waited in 4.3% / 4.7% of loops, and then for long: its 256 looks are about 20,000 foreground
cycles, over a field and a half (longest seen 114,000 / 154,000 cycles elapsed). It spun 383 / 489 cycles a loop.

**Recommendation: `PQ_WT` 255 (or take `pq_wait` out).** At the relaxed bar the wait is not needed (0.79-0.80 against 0.70), and
it costs 0.3%. Taking the code out also saves 24 cycles a loop in `pq_tick` and frees about 12 game-bank bytes and 31 of main
memory. If a safety net is wanted, bound its length instead of its threshold: `pw_c` 256 looks -> 32 (about 2,500 cycles).
Not built: this is the user's ruling to make.

Capacity found, by the brief's five ideas (units a loop from the profile: new pass 0.93 / 0.97, open1 and open2 1.06 / 2.07
each, make 1.40 / 3.97, step 6.70 / 10.32, dead 0.63 / 1.05, out across or down 0.37 / 1.17):

| idea | finding | units won |
|---|---|---|
| (i) the pass started without a unit | The step has 2 cycles spare and the idle chain plus `ku_new` is about 70, so "new + first step" does not fit 506. Folding it into `kp_open2` (56 spare) starts the pass before the request's particles are made, which costs them a loop. What fits: a balanced check in slot 7's end pad (64 / 194 / 222 cycles in its three ways), in the spr bank, once a field; the unit's own `ku_new` stays as the fallback | up to 0.9 a loop of 15-18 in a scrolling scene (about +0.05 of wind steps); about 60 spr bytes, 20 hot; new timed code |
| (ii) the stepping long slot | It already runs 1.35 / 1.00 units; what it then burns is 243 / 208 cycles a stepping field, under half a unit | none without a half-length way |
| (iii) a dead particle's removal with a step | The dead way has 140 spare; a step is about 470 | none |
| (iv) a request's three units | `kp_open1` has 0 spare, `kp_open2` 56, `kp_make` 2 | none |
| (v) a guard on `kp_left` for the sound items | Items run only in non-stepping long slots, where 2.9 units a field are idle; the wind scene's shortage is in stepping fields | none |

With the bar at 0.70 none of these is needed, so none was built.

## A. Twelve units in the long slot

Numbers: a unit in the long slot repeats every **532** cycles (measured between successive units: 506 from `kj_first`'s JSR and 26
of the loop: `LDX SQ_N`, `BNE`, `DEC sl_n`, `BNE`). The slot is 6,821: 11 x 532 = 5,852; `ENG_BUILD` (the strip build, about 399,
which is what gives slot 7 its second unit in these fields) and the engine's dispatch about 780; `snd_w1` about 85; pads `KP_LQ` 50
+ `KP_LP` 16 = 66. A twelfth unit needs 532; the pads give 66.

| option | cycles found | what stops it |
|---|---|---|
| The loop unrolled and the items' test made once (items first, then units) | about 16-20 a unit: 190-240 | about 35 hot bytes of 38 + 51; still 230-280 short |
| The unit itself shorter (506 -> about 484) | 22 a unit | the step has 2 spare, `kp_open1` 0, `kp_make` 2: only by keeping the spr bank paged across particle units (9 + 12 cycles of paging a unit), which makes a job's unit a different length unless `KJ_P` 33 absorbs it exactly: zero margin, every way re-timed |
| `ENG_BUILD` moved back to slot 7 | 399 | slot 7 loses its second unit: nothing gained |

Decision: **not built.** It is a rewrite of the long slot's dispatch with no margin, and what it buys is one unit in fields that
already have 5.3 idle ones on average. It does not help the man's op (a row needs 4 columns: 17 is no better than 16) and does
not help the wind scene (stepping fields). The raster margins were not touched or measured.

## B. Padding of other jobs to the particle's size

| rider | units a field, rand / worst | real work of its 506 | padding, cycles a field |
|---|---|---|---|
| line-loop job (`kj_go`) | 3.48 / 2.62 | 7.14 / 6.82 lines of 8; pad 61 / 71 a job (`KJ_P` 33 + 32 a missing line) = 88% / 86% used | 211 / 185 |
| sound item, ticking channel | 0.70 / 1.17 | 426 (`SK_PC` 80) | 56 / 94 |
| sound item, channel at rest | 0.45 / 0.86 | 80 (`SK_PI` 346 + 80) | 192 / 366 |
| sound item, divider | 0.58 / 0.70 | 456 (`SK_PD` 50) | 29 / 35 |
| particle: new pass / dead / out / open2 | 0.30 / 0.21 / 0.12 / 0.34 (rand) | 128 / 366 / 432-504 / 450 | 173 / 139 |
| **all padding inside non-idle units** | | | **about 660 / 820** |

Options: two jobs in a unit (a job is 445 of 506: no); a job of wider rows (a column is the unit: an 8-line column is 473); a
unit length to suit both (they already agree to 12%); a sound item doing two channels (two ticking ones are 852: no; a channel at
rest then the next is 80 + 426 = 506 exactly, zero margin).

Decision: **nothing built.** This padding is fixed time, and fixed time is not short: 5.3 / 5.5 whole units a field are idle.
Removing padding wins variable time only by letting more ticks be handed over, which the project counted at about 0.1%.

## C. Cross-bank thunks

Executions from the profile (a loop, rand / worst) and the crossing's own cycles (paging writes, `TH_CUR`, JSR/RTS, 1 MHz stretch):

| crossing | a loop | cycles each | cycles a loop |
|---|---|---|---|
| `TH_SPDRAW` game -> spr -> game (every plot) | 3.06 / 5.41 | about 49 | 150 / 265 |
| `TH_ACT` spr -> hot (a plot that ends in an act) | 2.19 / 4.14 | about 19 | 42 / 79 |
| `rd_map` (main memory, pages spr and back) | 0.45 / 0.47 | about 60 | 27 / 28 |
| `vw_go` / `vw_rd` by `TH_SPDRAW` | 0.31 / 0.32 | about 49 | 15 / 16 |
| `mx_sync` into the hot bank (`sp_dr`) | 0.31 / 0.28 | about 45 | 14 / 12 |
| `th_span` hot -> spr -> hot (a sheet span, in the tail) | 0.38 / 1.19 | about 26 | 10 / 31 |
| `th_ct` | 0.13 / 0.14 | about 35 | 5 / 5 |
| **foreground and tail crossings, all** | | | **about 260 / 440** |
| `pq_wait`'s looks (counted in section 3) | 4.7 / 6.0 | about 80 | 383 / 489 |
| the stub (a field: tile bank, back; `sp_exec` in 63% / 59% of fields; `sq_end` / `sq_del`) | 3.08 / 4.95 | 300 in all, paging a small part | 924 / 1,485 |
| units: `kj_first` 12.5 a field, `pa_in` 9.3, `sq_in` 1.7 | | | fixed time |

The per-crossing cycles are counted from the code, not measured one by one.

| option | saves, rand / worst | cost | decision |
|---|---|---|---|
| Plot logic back in the hot bank (no `TH_ACT`, one crossing) | about 42 / 79, plus the paging in `spr_po`: the project measured +0.21% when it left (E2 + P02), about 80 | 660 bytes of code = five hot images, about 70 cycles at the project's 10.5 cycles per 100 bytes | a wash: no |
| Plot logic in the game bank | 190 / 340 | about 1,300 bytes; 21 free | no room |
| Fast accept (E5/E10) in the game bank, the rest in spr | about 75 / 125 (1.77 / 3.00 of 2.19 / 4.14 plots take it, but it still ends in the hot bank) | about 200 game-bank bytes | no room; worth it if bytes appear |
| Leaner thunk bytes, direct paging at call sites | 3-6 a call: 10-30 | game-bank bytes at each site | no |
| A bank kept paged across all the plots of a loop | none: the plots are interleaved with game logic | | no |

Decision: **nothing built.** All variable-time crossings together are 0.7% of a loop and the only large part needs game-bank
bytes that are not there.

## Ranked proposals

| # | proposal | rand / worst, cycles a loop (fields) | place | bytes | risk | test |
|---|---|---|---|---|---|---|
| 1 | Loop-start wait off: `PQ_WT` 255, or `pq_wait` removed | 110 / 185 (3.123 -> 3.114, 4.928 -> 4.913) measured at 20; spin was 383 / 489 at 10 | `common/ipc.6502`; `game/gfx.6502 pq_tick`, `main/gfxc.6502 pq_wait` | frees about 12 game, 31 main | wind 0.79-0.80 against the 0.70 bar; no other gate touched | `gate/pfid.sh`, `bench/wm.sh` (done in the copy) |
| 2 | **The man's op waits one tail (built)** | 110 / 100 (3.132 -> 3.123, 4.936 -> 4.928) | `hot/dx.6502` `XB_PWN`, `XB_PMR` | 0 | low: half drawn 1.25%, the man's 0.13% | below |
| 3 | Fast accept in the game bank | about 75 / 125, estimated | `spr/pl.6502 ps_fast` -> game | about 200 game | medium; needs bytes | `spr/fatest.py`, posab |
| 4 | Tick items only for sounding channels | about 40 / 60 (0.1%), the project's count | `spr/sndk.6502`, `sq_del` | spr | medium: re-timed items | `tkcal.mjs`, `gate/snd.sh` |
| 5 | Pass check in slot 7's pad | 0 cycles; about +0.05 wind steps | `hot/part.6502 ss_7*`, `spr/pa.6502` | 60 spr, 20 hot | medium: new timed code | `pcal`, `pslot_t`, `pstep_t`, `gate/pfid.sh` |
| - | 12 units; job padding; plot logic to hot; queue rules; sheet jobs | none or a wash | | | | |

## What was built, and its test lines

`an-field/man-margin.patch` (`diff -u sp/dx.6502.orig0 hot/dx.6502`), built in `build/stage/gt-af` on the live tree's state
(`PQ_WT` 20; `copy-setup.patch` is the copy's set-up: that threshold and the relaxed bar in `gate/h/pfid.mjs`). The copy is left
in this state, built.

- `bench/wm.sh afB af0`: `rand (-0.84%) 3.123 | worst (-0.61%) 4.928 | 1% (+0.06%) 10.981 | 0.1% (+0.00%) 13.438 | torn (1.25%), never 0`
  (the same line for `af20`: 3.132 / 4.936 / 11.012 / 13.625, 1.30%).
- `bench/o4an.py af0 af20 afB`: ops half drawn 470 (1.25%), the man's 15 (0.13%); publish waits 143 (0.008 a loop, 318 cycles a
  loop); positions never shown 0.
- `gate/pfid.sh`: thrust 0.97, wind 0.85, `pfid: PASS`.
- `gate/whole.sh 3000`: `GATE PASS 3000 loops; 3.00 fields a loop; bank free 21 bytes`; pictures 0 wrong.
- `gate/edge.sh afB 301 330`: 30 seeds, 0 not clean (30 of the usual 60).
- `hot/lwtest.py` 2,415 return addresses, 0 wrong; `hot/tcheck.py` 0 wrong; `spr/patcheck.py` 0 wrong. No timed code changed.
- Not run: posab (no game code changed), `gate/all.sh`, the whole-recording gate, edge seeds 331-360, B2 / B4 / B1.

## What I could not determine

- Why E19 measured +0.3% at `PQ_WT` 10 while its spin is 383 / 489 cycles a loop (about 1.0% / 0.8%): `af0` -> `af255` is 0.87% /
  0.79%, which agrees with the spin, so the E19 table's "none" row (3.140 / 4.959) and today's `af255` (3.122 / 4.919) differ by
  more than the wait. I did not find the cause.
- The split of the long slot's 780 cycles outside the units between `ENG_BUILD` and the engine's dispatch: not measured.
- The per-crossing thunk costs are counted from the code; the stub's paging share of its 300 cycles a field is not separated.
- The emulator's logger takes about 16 loggers at most: the first run with 19 silently lost some, so `mkulog.py` uses 15.
- `kp_forget` out of `sp_field`, and the stub's 300 cycles a field, were not analysed further.

## Files

`REPORT.md`, `man-margin.patch`, `copy-setup.patch`; tables `ctx.txt`, `units.txt`, `waits.txt`, `profan.txt`; variants
`var-*.txt`, `o4an-afB.txt`, `whole-afB.txt`, `edge-afB.txt`, `tools-afB.txt`; scripts `af-prof.sh`, `sparse.py`, `lib.py`,
`ctx.py`, `byaddr.py`, `mkulog.py`, `urun.sh`, `ulib.py`, `units.py`, `waits.py`, `var.sh`, `jq.sh`, `pw.sh`, `pw2.sh`, `fin.sh`.
Outside an-field: `build/stage/bench/prof-af-fin4` (33 MB), `build/stage/bench/af-u-fin4`, and the copy `build/stage/gt-af`.
