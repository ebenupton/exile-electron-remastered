# TK2: the sound path's remaining variable time

Private copy `gt-e17c`. Patch: `TK2.patch` (`diff -ruN` of each changed file against its `.orig0`; six files, no new ones).
The build in `build/` is the kept set; its snapshot is `build/stage/bench/tree-tk4`, the reference `tree-tk0`.

## Result

Three small changes are kept: together **-0.42% mean random, -0.39% worst windows**. Goal B (partial hand-over) was
not built: a count shows it has about 0.1% to win. One change was built and dropped.

`bench/wm.sh` lines (each against the step before, then the kept set against the reference):
```
tk0 (reference)                       vs tk0: rand (+0.00%) 3.161 | worst (+0.00%) 4.963 | 1% (+0.00%) 11.019 | 0.1% (+0.00%) 13.312 | torn (1.30%), the never 0
tk1 = C1 (sq_del in the game bank)    vs tk0: rand (-0.12%) 3.157 | worst (-0.21%) 4.953 | 1% (+0.00%) 11.019 | 0.1% (+1.41%) 13.500 | torn (1.28%), the never 0
tk2 = tk1 + C2 (no second write)      vs tk1: rand (-0.21%) 3.150 | worst (-0.15%) 4.945 | 1% (+0.06%) 11.025 | 0.1% (-0.46%) 13.438 | torn (1.27%), the never 0
tk3 = tk2 + C3 (stub's quick way)     vs tk2: rand (-0.05%) 3.149 | worst (-0.03%) 4.944 | 1% (-0.28%) 10.994 | 0.1% (+0.00%) 13.438 | torn (1.25%), the never 0   DROPPED
tk4 = tk2 + A (silent tick's way)     vs tk2: rand (-0.09%) 3.147 | worst (-0.03%) 4.944 | 1% (-0.23%) 11.000 | 0.1% (+0.00%) 13.438 | torn (1.30%), the never 0
tk4 (KEPT: C1 + C2 + A)               vs tk0: rand (-0.42%) 3.147 | worst (-0.39%) 4.944 | 1% (-0.17%) 11.000 | 0.1% (+0.94%) 13.438 | torn (1.30%), the never 0
tk5 = tk4 without C1                  vs tk0: rand (-0.26%) 3.152 | worst (-0.19%) 4.954 | 1% (+0.11%) 11.031 | 0.1% (+0.47%) 13.375 | torn (1.26%), the never 0
```
Own worst 0.1% is 16 loops: +0.94% is two fields among them. It arrived with C1 and I cannot tell it from chance.

## What is kept

**C2. A second divider of 0 means "no second write" (-0.21%).** Only a noise needs the field's second write, and a
noise's second divider is never 0 (its low bits are always set). A tone's tick used to store its divider in `snd_s2`
too, only so that the stub's compare would find it already written. Now a tone leaves `snd_s2` 0, and the stub asks
`LDA snd_s2 : BEQ` first: a tail-less field's test is 6 cycles for 14, and a field with a tail skips the call to
`snd_w2` altogether (6 cycles for 26). Changed: the tone's way in `game/sndg.6502` and in the divider's item
(`spr/sndk.6502`, `SK_DT` 82 -> 86), `lw_ntx` (`main/lowsd.6502`), `lw_dr` (`main/low2.6502`), `tkcal`'s model.
`low2` had 3 bytes free and this needs 4: `lw_nt`'s `STA LW_XD` moved to be `lw_ntx`'s first instruction.
One difference in principle: while `snd_susp` holds the driver off the hardware, the old code could make a tone's
second write after the suspension ended; now `snd_w1`'s owed write alone does it. Nothing in the port sets `snd_susp`.

**C1. `sq_del` in the game bank (-0.12%; -0.16% measured the other way round, tk4 against tk5).** Both its callers
have the game bank paged, so the hand-over's decision and the clock run as 2 MHz code. The code is unchanged.
**It costs 39 game-bank bytes** (96 -> 57 free; 45 in the `VWM=1` build) and gives 39 back to the cold area. If the
bytes matter more than 0.16%, moving the routine back is the whole revert (tk5's line above).

**A. The in-tail tick's silent way (-0.09%).** The pseudo-random step and the zeroing of `snd_s2` moved from `st_div`
to the tick's head, so a tick with `snd_act` 0 branches straight to `snd_out`: no `snd_bx`, no `snd_n` test. 22 cycles
less for every silent tick run in a tail; 2 bytes net. The counts below show why this is the way that matters.

## What was built and dropped

**C3. The stub's hand-over as one straight run in the game bank** (`sq_dst`: the silent, nothing-owed case with no
subroutine call, out by `lw_iq` from the bank). About 60 cycles less in every silent tail-less field by my count; it
measured -0.05% and took 42 more game-bank bytes (15 left). Not kept.

## What was not built, and the evidence

**B. Partial hand-over (one item a sounding channel).** I designed it (a mask in `snd_act`, set by `play_sound`,
cleared by the item or the tick when a channel comes to rest; the room needed 1 + its bits; a step flag, because room 4
is then ambiguous) and then counted what it could win, with an instrumented build on eight windows (3,403 fields):

| window | fields | ticks run in a tail | of them sounding | sounding with room 0-1 | room 2-3 | room 4 |
|---|---|---|---|---|---|---|
| 288 | 389 | 212 | 5 | 2 | 0 | 3 |
| 11614 | 293 | 210 | 1 | 0 | 0 | 1 |
| 24404 | 358 | 342 | 1 | 0 | 0 | 1 |
| 38086 | 529 | 90 | 89 | 39 | 28 | 22 |
| 55085 | 439 | 384 | 54 | 9 | 0 | 42 |
| 65549 | 432 | 37 | 31 | 2 | 11 | 18 |
| 87228 | 563 | 176 | 19 | 5 | 2 | 10 |

B can only help a sounding tick whose tail left 2 to 4 columns and whose slot does not step. Room 2-3 is 41 fields of
3,403; room 4 is mostly a stepping slot (window 55085: 397 of 439 fields have a playfield tail). That is 1% to 2% of
fields at about 500 cycles each: **about 0.1%**, for a change to the game source, the old tick, the items, two
harnesses and every pad. Not worth it. The split tick (some items to the units, the rest in the tail) has the same
ceiling and needs the two halves to share the choice.

**Why the gains are small now.** A profile of the 108 windows on tk2 gives the whole of the sound path's variable time
as about 620 cycles a loop (random windows), 1.6% of a loop: `lw_ntx` 122, `sq_end` 133, `sq_del` 69, `sx_c` 57, the
in-tail tick's silent floor (`st_div`, `snd_out`) 104, its channels 139. Nearly every tick still run in a tail is a
silent one in a tail whose jobs took the units (window 24404: 342 of 358 fields), and a silent tick costs about what
its hand-over costs. That is also why handing a silent tick over with one column free gained nothing.

**Not tried:** the field's second write from a slot (slot 8 has no pad: `KP_S8` is 0); a silent tick's item in slot 6
of a stepping field (`KP_S6` is 4, and the test of `SQ_N` needs 8); `sq_end`'s body in the game bank (the same kind of
saving as C3, which did not show).

## Tests (on the kept set, tk4)

| test | result line |
|---|---|
| `gate/snd.sh tk4 tk0` | `writes: A 939, B 939` / `register and value sequences identical` |
| `node gate/h/tkcal.mjs 300` | `tkcal: 300 fields; units 522 x300, 523 x3000; the long slot not 6821: 0; state not as the model after 0` |
| `python3 gate/h/tkpage.py` | `tkpage: 339 instructions, 51 branches, 53 indexed accesses: 0 wrong` |
| `hot/tcheck.py` / `spr/patcheck.py` | `tcheck: 256 instructions from &BC98 to &BEE0, 23 branches, 26 indexed accesses: 0 wrong` / `patcheck: 708 instructions ... 0 wrong` |
| `UNIT=506 node gate/h/pcal.mjs 6` | `every way through a unit: 506 cycles`; `the long slot 6821 x1500`; slots 6, 7, 8: 1171, 1273, 1235; no pad in `hot/costs.6502` changed |
| `SHEET=0 node gate/h/jcal.mjs` | `units not 515: 0; slots not of their length: 0; screen bytes 1072 checked, 0 not as the model; queue wrong after 0 trials` |
| `node gate/h/pslot_t.mjs` | `pslot_t: 1040 slots timed: 0 not of their length` |
| `node gate/h/pstep_t.mjs 2000` | `pstep_t: 2000 steps: 0 wrong` |
| `node gate/h/pmake_t.mjs` | `pmake_t: 600 first halves, 600 second halves, 600 particles made: 0 wrong` |
| `python3 hot/lwtest.py` | `lwtest: 2415 return addresses (6 in a read-modify-write window, sent back), 0 wrong` |
| `python3 hot/kftest.py 20000 8000 .../s22/sp-before` | `kftest: 0 differences` |
| `ELKX=.../elkx-kb node gate/h/kbtest.mjs` | `kbtest: 80 tests ... 0 wrong: PASS` |
| `gate/whole.sh 3000` | `GATE PASS 3000 loops; 3.04 fields a loop; bank free 57 bytes (ends &BFA7)` |
| `bench/vbuild.sh tk4`, `gate/posab.sh tk4 tk0` | `posab tk4 tk0: 112 positions, 34382 loops; 0 not identical (or of another length)` |
| `gate/edge.sh tk 301 312 4` | `edge 301-312: 12 seeds, 0 not clean` |
| `gate/quick.sh tk4` | eqstick rt and tn `EQSTICK PASS`, pictures 0 wrong; fxt A, B, C: 6000 loops, 0 with something wrong; uiflow def, 45, p3, sd: 28 ok, 0 FAIL, PASS |
| torn / never | 1.30% / 0 |

The sound gate was also identical for tk1, tk2 and tk3 as each was built.

## Bytes

| where | tk0 | tk4 |
|---|---|---|
| game bank | 96 free | **57 free** (C1 39; A 2; C2 -2) |
| main memory, cold area | 584 free | 623 free |
| stub below `LOW2_ORG` (`lw_ntx`) | | +5 bytes (plenty of room) |
| stub `low2` (to `MEMO_ORG`) | 3 free | 2 free |
| spr bank (AUX), the items | pieces' free 40, 8, 3, 10 | 40, 8, 8, 10 |
| hot bank, tile bank, loader | | unchanged (the same bytes) |

## Unfinished or doubtful

- `wm.sh` is one run a tree and I have no measure of how far a neutral change moves it. C3 (-0.05%) and A (-0.09%)
  are both near whatever that is; A is kept because it costs 2 bytes and removes work, not because 0.09% is proven.
- C1's place in the kept set is a trade of 39 game-bank bytes for 0.16%, yours to reverse.
- Not run: the whole 115,570-loop recording, edge seeds 313-360, the save proofs.
- `docs/` not updated.
