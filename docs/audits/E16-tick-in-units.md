# TK: the sound tick in the long slot's idle units

Private copy `gt-tk`. Patch: `TK.patch` (`diff -ruN` of every changed file against its `.orig0`; three new files against
`/dev/null`). The build in `build/` is the patched tree (`./build.sh`); its snapshot is `build/stage/bench/tree-tk1`, the
untouched copy's is `tree-tk0`.

## Result

| | mean, random | mean, worst windows | own worst 1% | own worst 0.1% | torn | never |
|---|---|---|---|---|---|---|
| tk0 (untouched) | 3.251 | 5.154 | 11.634 | 14.250 | 1.30% | 0 |
| **tk1 (the change)** | **3.198 (-1.64%)** | **5.019 (-2.61%)** | **11.093 (-4.64%)** | **13.500 (-5.26%)** | **1.25%** | **0** |
| tk1a (only the tables moved to main memory, the old tick everywhere) | 3.267 (+0.48%) | 5.190 (+0.70%) | 11.783 (+1.28%) | 14.438 (+1.32%) | 1.43% | 0 |
| tk2 (tk1 + a unit kept at the tail's start when silent: tried, dropped) | 3.203 (-1.49%) | 5.025 (-2.50%) | 11.224 (-3.52%) | 13.500 (-5.26%) | 1.24% | 0 |

`bench/wm.sh` lines:
```
tk0:  vs tk0: rand (+0.00%) 3.251 | worst (+0.00%) 5.154 | 1% (+0.00%) 11.634 | 0.1% (+0.00%) 14.250 | torn (1.30%), the never 0
tk1:  vs tk0: rand (-1.64%) 3.198 | worst (-2.61%) 5.019 | 1% (-4.64%) 11.093 | 0.1% (-5.26%) 13.500 | torn (1.25%), the never 0
```
(The "vs base" half of each `wm.sh` run fails in this copy: there is no `w-base` set here. Not a result.)

## The design as built

It differs from the brief in two places, both forced by room; the rest is as asked.

1. **The items are in the spr bank (AUX), not the game bank**, and **the channels' tables are in main memory**.
   The game bank had 66 usable bytes; the items are 693 bytes of code and data. AUX's UI part has free runs that nothing
   writes (the earlier study used the same ones), so the items sit there, and the unit pages AUX exactly as a particles'
   unit does: one more thunk beside `pa_in` (`sq_in`, 8 bytes, the same bytes in both banks) and the existing `TH_PO` back.
   AUX cannot read the game bank, so the six channel tables, the distances and `volume` (53 bytes) moved to the head of
   the cold area, with the envelope table (already in main memory, but across a page boundary: a fixed-time read needs it
   within a page). They are at fixed addresses now, the same in every build variant:
   `sound_data_big_lookup_table` &0518-&05E7, the tables &05E8-&061B, `volume` &061C.
   This has a price, measured alone (tk1a): the old tick, where it still runs, reads its tables at 1 MHz: **+0.48%**. The
   -1.64% is net of it.
2. **The tick is the tail's last act** (`sq_end`, main memory, in `snd_rx`'s place at &04F8), as the brief says.

### The items (spr/sndk.6502)
- Items 5, 4, 3, 2 = channel 3, 2, 1, 0: `st_go`'s body: both envelope halves, the fall of 2, the level, the noise
  channel's threshold and bonus. A channel at rest is padded to the same length. Each leaves its level in `sk_lv`.
- Item 1 = the choice among the four levels (`st_cmp`'s rule), then `st_div` and `snd_out`: the pseudo-random byte,
  `snd_act` (E8), the divider, `snd_s1`, `snd_s2`, `snd_wx`. The pitch map's two loops are gone: the band is three
  compares added up, and the shift is one of four equal-length ways chosen by a branch whose offset is written from a table.
  The noise's rate is worked out without a loop too.
- While `snd_act` is 0 only item 1 is owed. It then leaves `snd_act` alone: a `play_sound` between the hand-over and
  the slot would otherwise be cleared unseen.
- The items do not touch `snd_bv`, `snd_bx`, `snd_used`, `snd_n` or `snd_q`: those stay the old tick's.
- Every way through an item is padded to one length. The pads are measured on the emulator, not counted, because the
  tables are on the 1 MHz clock (`gate/h/tkcal.mjs`).

### The hand-over
- `SQ_N` (&2F03, main memory): the items owed to the next long slot: 0, 5 or 1.
- **Tail** (`hot/dx.6502 xr_xk` -> `sq_end`): X = `jq_g` as the tail's jobs left it. If it is 5 or more (`SQ_ROOM`), the
  tick is handed over (`sq_del`: `SQ_N` set, the game clock stepped there); else the tick runs in the tail as before.
  `jq_g` is 4 at most when the coming long slot steps, so one test covers both conditions. The next tail's time (`xb`)
  is stored after the tick.
- **Tail-less field with nothing dirty** (`lw_ntx`): always hands over (the whole room is free, no step is coming).
- **Tail-less field with a slot dirty**: no tick in the stub any more; `SP_EXEC2` is `SP_EXEC`, and the tail's end decides.
- **Frame-only field**: unchanged, the stub's `snd_run`.
- **Long slot** (`hot/part.6502 sl_0`): each unit first asks `SQ_N`; an item's unit goes `sl_it` -> `sq_in` -> AUX.
  Items, then jobs, then particles. All items are done before `snd_w1` at the slot's end.
- **Safety net**: if `SQ_N` is still not 0 at a hand-over (a long slot that ran no units: a start's first fields, whose
  slots are unlinked), the tick runs in the tail or stub instead and the owed items run when the slot links. One tick a
  field either way. In the six playthrough windows counted this never happened (`sd_no` 0).
- **Charge** (goal 3): unchanged code at the tail's start. `snd_n` is what the last tail-run tick took; after a handed-over
  tick it stays at `SND_C0`, its base.

### One tick a field
Counted on five playthrough windows (150 loops each): ticks run by the old code + ticks handed over = fields, exactly:
213+183=396, 82+415=497, 91+447=538, 209+424=633, 205+367=572.

## Items' lengths and calibration

A unit of the long slot from `sl_0` to `sl_r` is **523 cycles** whatever it is (522 for a slot's first: its first
main-memory read falls on the clock). Before the pads, the longest channel way was 443 and the divider's 473.

| pad | value | | pad | value |
|---|---|---|---|---|
| `SK_PG` (head) | 10 | | `SK_PI` (channel at rest) | 346 |
| `SK_AI` / `SK_AF` | 30 / 86 | | `SK_BI` / `SK_BF` | 30 / 110 |
| `SK_AA` | 92 | | `SK_BA` | 92 |
| `SK_AN` / `SK_AS` / `SK_AR` | 10 / 32 / 14 | | `SK_BN` / `SK_BS` / `SK_BR` | 10 / 32 / 14 |
| `SK_CU` (fell under 2) | 160 | | `SK_DT` / `SK_DS` / `SK_DN` (tone / silence / noise) | 82 / 114 / 0 |
| `SK_PC` (channel item's end) | 80 | | `SK_PD` (divider item's end) | 50 |

`hot/costs.6502`: `KP_LP` 102 -> 16 (the eleven tests of `SQ_N` take 86 cycles of the long slot's end pad). Nothing else
changed there. `KP_TB` &BCA3 -> &BC95 (`hot/place.py`; block order "keys job").

## Tests (all on the tk1 binaries)

| test | result line |
|---|---|
| `gate/snd.sh tk1 tk0` | `writes: A 939, B 939` / `register and value sequences identical` (times 0 to 47 us later) |
| `node gate/h/tkcal.mjs 300` (new) | `tkcal: 300 fields; units 522 x300, 523 x3000; the long slot not 6821: 0; state not as the model after 0` |
| `python3 gate/h/tkpage.py` (new) | `tkpage: 343 instructions, 51 branches, 53 indexed accesses: 0 wrong` |
| `hot/tcheck.py` / `spr/patcheck.py` | `tcheck: 256 instructions from &BC95 to &BEDD, 23 branches, 26 indexed accesses: 0 wrong` / `patcheck: 708 instructions ... 0 wrong` |
| `UNIT=506 node gate/h/pcal.mjs 6` | `every way through a unit: 506 cycles`; `the long slot 6821 x1500 (to be 6821; KP_LP = 16)`; slots 6, 7, 8: 1171, 1273, 1235 |
| `SHEET=0 node gate/h/jcal.mjs` (tool changed, below) | `units not 515: 0; slots not of their length: 0; screen bytes 1025 checked, 0 not as the model; queue wrong after 0 trials` |
| `node gate/h/pslot_t.mjs` | `pslot_t: 1040 slots timed: 0 not of their length` |
| `node gate/h/pstep_t.mjs 2000` | `pstep_t: 2000 steps: 0 wrong` |
| `node gate/h/pmake_t.mjs` | `pmake_t: 600 first halves, 600 second halves, 600 particles made: 0 wrong` |
| `python3 hot/lwtest.py` | `lwtest: 2415 return addresses (6 in a read-modify-write window, sent back), 0 wrong` |
| `python3 hot/kftest.py 20000 8000 .../s22/sp-before` | `kftest: 0 differences` |
| `ELKX=.../elkx-kb node gate/h/kbtest.mjs` | `kbtest: 80 tests ... 0 wrong: PASS` |
| `gate/whole.sh 3000` | `GATE PASS 3000 loops; 3.10 fields a loop; bank free 131 bytes (ends &BF5D)`; pictures 0 wrong; `pfid: PASS` |
| `bench/vbuild.sh tk1`, `gate/posab.sh tk1 tk0` | `posab tk1 tk0: 112 positions, 34382 loops; 0 not identical (or of another length)` |
| `gate/edge.sh tk 301 312 4` | `edge 301-312: 12 seeds, 0 not clean` |
| `gate/quick.sh tk1` | `eqstick rt: EQSTICK PASS` / `eqstick tn: EQSTICK PASS` (pictures 0 wrong); `fxt A`, `B`, `C`: 6000 loops, 0 with something wrong; `uiflow def`, `45`, `p3`, `sd`: 28 ok, 0 FAIL, PASS |

`tkcal` writes the tables, the volume and the driver's zero page at random before a field's interrupt, owes the items,
and compares everything the tick writes against a model of `snd_tick_g` written from `game/sndg.6502`; it also times
every unit and the slot. It found one real bug while I built it (three pads spoiling Y in the divider's item): fixed.

## Bytes

| where | before | after |
|---|---|---|
| game bank | 78 free | **131 free** (+53: the tables and `volume` left) |
| main memory, cold area | 768 free | **680 free** (-88: the 53 bytes moved in, `sq_del` 35) |
| page 4 | `snd_rx` 27 bytes | `sq_end` 32 bytes (to `COLD_ORG` exactly) |
| hot bank | 42 free before the timed code | 38 free; 3 spare after the timed code |
| spr bank (AUX) | UI-area gaps unused | 693 bytes in four pieces: &B152-&B1F8 (8 left), &B25A-&B3D8 (40 left), &B9CD-&B9F6 (10 left), &BF70-&BFD8 (3 left); thunk &BF67-&BF6E |
| tile bank | 839 + 21 free | unchanged |
| loader | 732 | 735 |

## Things that changed outside the engine, and why

- **`game/exile.6502`** (a game patch, to be given a number): the sound data moved in the source to the first cold block.
  No instruction changed. The game bank image is the same from stage tk1a on.
- **`gate/snd/fxcap.py`**: its pokes of the tables use `ramw` for an address under &8000 (they were `romw 4`). For
  tree-tk0 it does what it did.
- **`gate/h/jcal.mjs`**: (a) its span starts at `sl_1`, the long slot's own `JSR kj_first` (so 515, not 506): a unit that
  is an item never passes `kj_first`, and a span begun in slot 8 used to end here; (b) it queues at most 16 - `SQ_N`
  columns, which is the contract the tail keeps. Without (b) it reported 2 screen bytes and 1 queue wrong: the test
  overfilling units the tail had given to the tick, not a fault of the build.
- **`main/mkgame.py`**: lays the four pieces into `AUX.bin` too (the harnesses load that, not the disc's AUX).
- **`hot/tcheck.py`, `main/mkbanks.py`**: the thunk area is 58 bytes, not 50.

## Unfinished or doubtful

- **Not run**: `gate/all.sh`'s long parts: the whole 115,570-loop timing-neutral recording, edge seeds 313-360, the save
  proofs, the playfield's own tools (`tile/sim.py`, `pftb`: the tile bank is byte-identical to tk0's).
- **The tail still runs most ticks of tails that draw.** Counted: of the ticks decided at a tail's end, 40% to 75% stayed
  in the tail, because the jobs had taken the units (or the slot steps). Nearly all of those are silent ticks, which are
  cheap. Keeping a unit back for them at the tail's start (tk2) measured no better than tk1, so it is not in the patch:
  a job column is worth about what a silent tick costs.
- **Not built: fewer units when few channels sound.** With sound on, five units go to the tick even if one channel is
  active; an idle channel's item is a wasted unit. A plan (the divider's item leaving the active channels' mask and
  count for the next tick) would let tails with sound hand over two or three units. I estimate 0.1% to 0.4% in windows
  with sound and none elsewhere; it needs `snd_act` to carry a third state and about 90 more AUX bytes. Not attempted.
- **Step fields keep the tick.** `ss_mv` sometimes has room for units, but not reliably for all five, and a tick split
  across fields is the earlier study's heavier design.
- **The 1 MHz tables cost the remaining tail ticks about what tk1a shows, scaled down.** If the game bank ever has
  ~700 bytes, the items and tables could go back there and that cost would go.
- **`SND_C0` / `SND_CC` were left alone.** They were measured when the tick was 1 MHz code and are now generous; a
  handed-over tick still charges the next tail 8 units. Retuning them is a separate experiment.
- **`docs/`** (engine-api, memory-map, engine-patches) are not updated.
- `wm.sh` was run once per tree; I did not measure its run-to-run spread, so the tk1/tk2 difference (0.15%) should be
  read as "no gain", not as a loss.
