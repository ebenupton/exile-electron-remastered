# Evaluations of 2026-12-22 (the user's rulings: fidelity bar, twelve units, job padding, thunks, the plot logic's place)

## 1. The particle fidelity bar in the worst scenes

**What the check measures** (`gate/h/pfid.mjs`, run alone by `gate/pfid.sh`): in two scenes of the recording, how often
a particle is stepped per game loop (the BBC original: 0.94 and 0.98), with other statistics of life, speed and
spread. The particles' pass steps every particle once for a loop; a loop that begins before the pass is done has no
pass of its own.

**Which scenes are the worst for particles.** Not the heavy loops: a loop of many fields has many units and its pass
finishes. The worst is a *light* loop in a *scrolling* field with *many* particles: the long slot steps the window
instead of running its eleven units, five or six units a field remain, and thirteen particles with a new one a loop
need about seventeen. The wind scene (loops 4,800-5,100: the man walks into the surface wind) is that case; the
thrust scene (loops 0-400: the jetpack, six particles) is the ordinary one.

**The rule now.** Ordinary scene (thrust): the bar is unchanged, 0.90 steps a loop. Worst scene (wind): the floor is
0.70 (it was 0.85); every other statistic of both scenes keeps its tolerance. A safety net stays in the game: a new
loop waits only while 20 or more particles of the pass in hand are still to step (`PQ_WT`, E19's wait; it was 10).

| build | thrust steps a loop | wind steps a loop | windows mean random / worst |
|---|---|---|---|
| P19 (before the tick moved to units) | 0.97 | 0.85+ (passed; not recorded) | 3.216 / 5.100 |
| E17 (tick in units) | 0.97 | 0.81 | 3.161 / 4.963 |
| P27 without any wait | 0.97 | 0.80 | 3.140 / 4.959 |
| P27 + E19, `PQ_WT` 10 (the first final build) | 0.98 | 0.89 | 3.149 / 4.958 |
| **E20: `PQ_WT` 20, wind's floor 0.70** | **0.97** | **0.83** | **3.132 / 4.936** |

Speed bought: -0.54% mean random, -0.45% worst windows (own worst 1% +0.34%, 0.1% +1.40%: 16 loops, two fields).
E18's guard (the tick not handed over when the pass is behind) stays removed: it cost 0.4-0.7% for 0.06 of a step.
The check is noisy by about 0.03; the floor leaves room for the speed still to come (each 1% of game speed costs
about 0.01 of a step in that scene), and evaluation 2 (more units) raises it again.

**After this section was written** the loop-start wait was removed altogether (E21: wind 0.81) and the hot set
re-picked (E22: wind 0.77); with the byte grind's layout the check read 0.86: it wanders by more than these changes.

(Sections 2-4 are the measuring helper's, from `docs/audits/field-cycles-1222.md`, which has the full breakdown of a
field's cycles; decisions are at each section's end.)

## 2. Twelve units in the long slot instead of eleven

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

## 3. The padding of other jobs to the particle's size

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

## 4. Cross-bank thunks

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

## 5. Where the plot logic lives (the stipulation relaxed)

Options weighed (section 4's counts): back in the hot bank (saves the game -> spr -> hot double crossing, costs
about 1,3xx bytes of hot images: with the re-picked set, E22, those bytes are worth more than the crossings: a wash
at best, not built); in the game bank (no room for all of it); **split: the commonest ways decided in the game bank
before any crossing** (the byte grind freed the bytes): see E24 in `docs/engine-patches.md` for what was built and
measured. `docs/memory-map.md` lists each exception to the banks' roles with its reason.

