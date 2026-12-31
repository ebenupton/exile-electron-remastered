# Engine changes made in port4

The engine is the tile, spr and hot banks, main memory's stubs and the loader. It is not a patch series on an original;
this list is what port4 changed against the previous build (`port` @ `5968c52`), one entry a commit. Game-source
patches are in `patches.md`. Figures are fields a loop on the 108 playthrough windows (mean random / mean worst
windows / own worst 1% / own worst 0.1%) against the commit before.

## E1 The map's bytes are the spr bank's alone (with game patch P01)
`main/mkbanks.py` gives the game the address of the map lookup's `map_data` in the spr bank (`AUX_MAPD`, from
`build/pf/aux-symbols.txt`) and checks that its 1,024 bytes are the game source's `map_data_bytes`. The game's one
read (`rd_map`, cold) pages the spr bank for it. Main memory: 985 bytes free (3 before).
3.426 / 5.387 / 11.957 / 14.562 -> 3.429 / 5.392 / 11.975 / 14.500 (+0.10% mean: 0.48 reads a loop).

## E2 The plot logic leaves the hot bank for the spr bank
The hot bank held, beside the blitter, Exile's own `plot_sprite` cut to what the game's logic reads (`sp_po`,
`e_view`, the dry plot `sp_eb`, `plot_sprite`, `consider_whether_object_has_changed`: 660 bytes of code, their views
and scratch). It is now `spr/pl.6502`, in the spr bank after the particles (entry `SPR_PO`), with its own copies of
the game's two size tables (`build/sp/swl.6502`, written by `hot/mksp.py prep`).
- `TH_SPDRAW` (the game's thunk) pages the spr bank and calls `SPR_PO`; the loader writes the spr bank's number into
  every bank's copy, the spr bank's included (`main/loader.6502 ld_th`); `main/mkbanks.py` copies the foreground thunks
  and `TH_ACT` into the spr bank's image.
- The plot ends with one of two acts on the slot, in the hot bank: `TH_ACT` (12 bytes, the same in both banks) pages
  the hot bank and jumps to its entry `&8003`, `sp_act`: X = 0 show (`dw_show`), 1 ensure (`dw_ensure`), &80 or more a
  loop's start (`sp_dr`, which `gfx_sync` reaches the same way). The act's RTS returns into `TH_SPDRAW`'s own bytes,
  which are the same in every bank, and so to the game.
- What the hot bank reads of the logic's work is in zero page (bytes no trace comparison reads): `SH_FLIP` &5B (the
  new image's way round), `SH_TW`, `SH_TH`, `SH_TA`, `SH_TB` &5C-&5F (a teleporting object's shrunk rectangle).
  `ev_g` &60: the view count the logic's views were made at (`po_init`, in main memory, makes them stale).
- The hot bank's 660 freed bytes hold five more hot images (`HOTBYTES` 8,584 -> 9,250: 92 -> 97 images, 89.4% ->
  90.1% of the playthrough's plotted bytes). A sprite whose rectangle is longer than a page is no longer a candidate
  (it stopped the build).
- Tools: `hot/ebtest.py` runs the dry plot from the spr bank's image; the edge test's emulator has `PLSLOT` (the plot
  logic's bank) and is rebuilt by `gate/edgetest/mkelkx-et.sh`; `./build.sh` builds everything in order; the game
  build takes the banks from `build/` (the stored images of earlier builds are gone from the tree).

## P02 (game patch) with E2: the loop's start pages the hot bank itself
`mx_sync` no longer goes through `TH_SPDRAW` (now the spr bank's). E2 + P02 together: 3.429 / 5.392 / 11.975 / 14.500 ->
3.436 / 5.405 / 12.000 / 14.750 (+0.21% mean). Timing-neutral whole recording identical to the reference and the oracle
variant at all 115,570 loops (free cycles 3,202,868,285: +0.10%); the 112 positions 0 not identical.

## E3 Tail-less fields: the sound tick from the stub, no hot-bank entry when nothing is dirty (an-tail 01)
74% of fields have no playfield tail, and half of all tails find nothing to draw, yet every field went stub ->
hot bank -> pushes -> `snd_rx` -> charge -> `xe_run` -> `lw_ep` for the sound tick alone (408 cycles). Now `lw_nt`
goes to `lw_ntx` (`main/lowsd.6502`): the tick's second divider write in line, then the tick with I set (the
interrupts-off span of such a field is the stub's and the tick's alone: under 2,800 cycles after the window), and
- no slot dirty (`W_w`, the tail's own flag, moved to main memory &2F01 so the stub can read it): `snd_n` and `xb` left
  as `sp_exec` would leave them, out by `lw_iq`: 200 cycles;
- a slot dirty: the hot bank by `SP_EXEC2` (&80F3), which does not run the tick again.
Measured on top of P08: 3.405 / 5.356 / 11.888 / 14.500 -> 3.377 / 5.310 / 11.888 / 14.438 (-0.82% mean random,
-0.86% worst windows); ops half drawn 1.34%; `lwtest` 0 wrong; 3,000-loop gate PASS.

## E4 The span's variables at 2 MHz again; `ct_used` in the bank (an-tail 03, 07)
Since the sheet went to the spr bank the executor's span variables (`x_a`, `x_cnt`, `x_r`, `x_ud`, `x_cp`, `x_nc`) were
in main memory so that the sheet loop could read them: 117 accesses a loop from the hot path, each stretched to 1 MHz.
They are the hot bank's again; a sheet span stages them (`xs_stg`: eight bytes to `xz_*` at &0118-&011F, which the
spr bank's loop reads) before its thunk. `ct_used` (a colour table's 32-record scan, 0.12 times a loop) is in the
bank's gap before the loops' page, compared against an immediate; its main-memory place (`SPLOW2`) is one byte now.
3.377 / 5.310 / 11.888 / 14.438 -> 3.358 / 5.290 / 11.907 / 14.562 (-0.56% mean random, -0.38% worst windows; own
worst 0.1% +0.87%: one loop's worth); ops half drawn 1.43% (to be brought back under 1.38%).

Gates on E4 (set t23): timing-neutral whole recording identical at all 115,570 loops to the reference and the oracle
variant, free cycles 3,072,837,651 (-3.96% against the baseline's 3,199,657,853); the 112 positions 0 not identical; the banks'
tools all clean (lwtest, tcheck, ebtest, kftest, pslot 1,040 / 0, pstep, pmake, kbtest, jcal, sim x4, sqcheck, memcheck, pftb x8 0
wrong); edge sweep 301-360 clean; eqstick rt/tn PASS; fxt A/B/C 0 wrong; uiflow PASS on the four models.

## E5 The plot logic's fast accept (C1)
`plot_sprite` (`spr/pl.6502`) first asks whether all four calculations are wanted (skip flags 0), neither image is
teleporting, the view did not move at the last refocus (`ev_mv`, kept by `e_view`: the old view is then the new one)
and both the old and the new place are clear inside the view by whole squares (x - view x in 1..5, y - view y in 1..2).
Then every calculation would end "on the view, nothing cut" whatever the low bytes and sizes are, so the loop of four
is skipped: the two images' sizes and the new one's way round are stored and the plot goes on at
`consider_whether_object_has_changed`. `spr/fatest.py`: 30,000 random plots on two bare machines (one forced to the
loop): the game's zero page (with &4B-&4E), the act and `SH_FLIP` the same, 0 wrong; 3,301 took the fast accept.
3.358 / 5.290 / 11.907 / 14.562 -> 3.333 / 5.258 / 11.882 / 14.375 (-0.75% mean random, -0.59% worst windows);
3,000-loop gate PASS; ops half drawn 1.45%.

## E6 vw_make's long way, first part, to the spr bank: 276 game-bank bytes
`vw_make` (the screen's two views for the logic, `game/gfx.6502`) runs its long way in a third of the loops. The part
that reads the published window and works both views out (270 bytes with `vm_cl` and its scratch) is `spr/vw.6502` in
the spr bank, entered by the plot's thunk with X = &80 or &81 (`spr_po` sends X >= &80 there; the loop's start no longer
comes that way since P02). It leaves `vm_n`, `vm_m` and `vm_b` in main memory (&2F3C-&2F44); the game bank's part
stores the views (the spawning view is the game bank's own bytes) and counts the changes, as before. `vm_ml`, `vm_s`
and `vm_ec` are read at their main-memory places (`VM_ML`, asserted by `main/snd.6502`).
Game bank 23 -> 299 bytes free; spr 268 free. 3.333 / 5.258 / 11.882 / 14.375 -> 3.336 / 5.262 / 11.882 / 14.438
(+0.09% mean: a thunk in a third of the loops); the 112 positions 0 not identical; 3,000-loop gate PASS.
Sound: E3's tick from the stub checked with the forty effects alone (`gate/snd.sh`): 942 writes, every register and
value the same in the same order as the baseline's, each within 6 us of its time.

## E7 The sound tick's channel step in line, twice (an-logic 01)
Each ticked channel called `snd_proc` twice, the second time between four INX and four DEX. Both bodies are in line in
`st_go` (the pitch half with every table at + 4), out of the loop's line; an idle channel falls through to the next.
The same instructions on the same bytes in the same order: the forty effects' write sequences are the baseline's
(`gate/snd.sh`: 942 writes, identical). +60 game-bank bytes (209 free).
3.326 / 5.247 / 11.870 / 14.625 -> 3.311 / 5.209 / 11.708 / 14.312 (-0.46% mean random, -0.72% worst windows, -1.36%
own worst 1%, -2.14% own worst 0.1%); ops half drawn 1.37%; the 112 positions 0 not identical; 3,000-loop gate PASS.

## E8 The tick's channel scan skipped while every channel is at rest (an-tail 06; game patch P10)
`snd_act` (zero page &F9): `play_sound` sets it before and after it writes a channel (P10), the loader sets it (a start
or a restore may bring channels in mid-sound), and a tick whose scan ticked no channel clears it; while it is 0 the
tick does not scan the four channels (its result is known: none audible). The forty effects' write sequences are the
baseline's (`gate/snd.sh`, with the flag set as `play_sound` would: `gate/snd/fxcap.py`).
3.311 / 5.209 / 11.708 / 14.312 -> 3.302 / 5.207 / 11.652 / 14.188 (-0.25% mean random, -0.03% worst windows, -0.48%
own worst 1%, -0.87% own worst 0.1%); the 112 positions 0 not identical; 3,000-loop gate PASS.

## E9 vw_make's long way, the game's part, to the cold area: 145 more game-bank bytes
The rest of the long way (the views stored, their motions, the counts: `main/vwe.6502`) runs in a third of the loops and
is in main memory now, for the room P11 needs. Game bank 338 bytes free, cold area 815.
3.302 / 5.207 / 11.652 / 14.188 -> 3.308 / 5.212 / 11.658 / 14.125 (+0.15% mean); the 112 positions 0 not identical.

## E10 The fast accept for a view that moved too (C2)
E5 took the fast accept only when the view had not moved at the last refocus. Each image is now tested against its
own view (the old image against the old view): its square's place in the view from 1 to the view's whole squares less
two (`pl_lim`, made by `e_view` from the views' sizes). `spr/fatest.py` (views worked out by `e_view` itself from random
motions): 40,000 plots, 0 wrong. 3.272 / 5.177 / 11.689 / 14.188 -> 3.263 / 5.164 / 11.634 / 14.250 (-0.26% mean
random, -0.25% worst windows); the 112 positions 0 not identical; ops half drawn 1.37%.

## E11 Two start-up routines of the game bank's glue to the cold area
`p_es_forget` and `pq_init` run only at a start, a jump or a redraw: `main/gfxc.6502`, in main memory. 47 game-bank
bytes (the `VWM=1` and `SUBSQ=1` builds need 12 more than the product build). No measurable change.
Tried with it and dropped: a "settled silence" fast path at the tick's head (clock and pseudo-random byte only when
every channel is at rest and the last tick left nothing to write): -0.07% and the effects' write sequences differed
(946 writes against 942): not kept.

## E12 A queued cell row written straight into the queue; the other objects' short rows queued too (an-tail 05, 10)
`qu_nx` (a hot image's cell row after the first) wrote the line loop's eleven operand bytes and `qg_u` read six back
into the job's entry: it now decides first and writes the entry directly; the operands are loaded only for a row the
tail draws. And where only rows of six lines or more were queued (the man's own long rows fill the units' sixteen
columns), the other objects' ops, which come after his or in tails without him, queue rows of three lines or more
while four columns of room would be left (`jq_m0`, set by `xr_g0`: `JQ_M` for the man, `JQ_S` for the others; `JQ_R`).
The hot set gives 150 bytes for it (`HOTBYTES` 9,250 -> 9,100: 95 images, 89.9% of the playthrough's bytes).
3.263 / 5.164 / 11.634 / 14.250 -> 3.254 / 5.153 / 11.671 / 14.312 (-0.29% mean random, -0.24% worst windows; measured
against the E11 build); the 112 positions 0 not identical; `jcal` 0 wrong (units 506, slots, 1,156 screen bytes, the
queue); 3,000-loop gate PASS (3.12 fields a loop: 3.28 at the baseline); ops half drawn 1.41%.

## E13 The particles' clip staged by registers, its first cell worked out once (an-tail 08)
`sp_clp` (sp_field's, at each window step) stored seven bytes in main memory for the spr bank's `pa_clpa`, which read
eight back and did the sum again: the clip's column and row now go in X and Y (the thunk keeps them) and the first
cell is worked out once, in the hot bank. The particles' timed blocks re-placed (`spr/paplace.py`): `patcheck` 0 wrong,
`pslot_t` 1,040 / 0, `pstep_t` 0, `pmake_t` 0, `kftest` 0 differences.
3.254 / 5.153 / 11.671 / 14.312 -> 3.251 / 5.149 / 11.634 / 14.250 (-0.08% mean); the 112 positions 0 not identical.

Whole measurement at E11 (set fin1): windows -4.73% / -4.12% / -2.44% / -3.00%; B2 (112 underground positions) 4.098 ->
3.920 (-4.33%), own worst 1% -2.25%, 0.1% -1.72%; B4 (30 endgame positions) 6.248 -> 6.073 (-2.80%), -2.35%, -1.56%.

## E14 A bigger op waits for a tail that holds it (`XB_BIG` 150 -> 165)
An op whose cost was 150 units (of 64 cycles) or more "fits no tail" and was drawn at once, shown half done. Tails
have up to 168 (189 without a playfield tail), so ops of 150 to 164 now wait for one that holds them.
Ops half drawn 1.41% -> 1.30%; fields a loop unchanged (3.251 / 5.154 / 11.634 / 14.250).

Tried and dropped after E14: the slot the foreground waits for brought to the ring's head (so that the ops before it
are not drawn whatever their time to reach it): +0.02% mean, ops half drawn 1.33% against 1.30%, the loop-start
drain waited 54 times against 30. Not kept. (A publish wait costs about 43,000 cycles, a whole field, and there are
0.040 a loop: about 1.3% of all fields. No design here shortens one.)

## E15 The hot bank's copy of the man's block's state for the game (with game patch P18)
`mx_go` (the man's hot block turned over to his other palette) stores its state in main memory too (`MX_ST`, &2F05),
so that the game's `mx_sync` can tell whether the block needs turning without entering the hot bank; with `LW_WW`
(no slot dirty) the loop's start then skips the hot bank altogether. 3.236 / 5.127 -> 3.235 / 5.124 (-0.02%, -0.06%).

Whole-recording gate on E14 (`gate/whole.sh`): GATE PASS at 115,570 loops (the oracle's binaries and trace, the keyboard
test, the VWM=1 build identical to the reference throughout, 1,983 + 2,003 pictures 0 wrong, particle fidelity PASS).
Save and restore proofs at 3,000, 20,000, 60,000, 100,000 on E11: PROOF PASS. B1 (whole recording, VWM=1, real
time) at E14: mean 2.789 -> 2.678 (-3.99%), own worst 1% -1.81%, 0.1% -3.15%, most 11 -> 10.

## E16 The sound tick in the long slot's idle units (an-tail 04; with game patch P20)
The tick ran in the tail or the stub, in the variable time the game lives on (about 1,190 cycles a loop and 150 of
trampolines). It is now five fixed-time items (one a channel, one for the divider and the noise; only the last while
every channel is at rest), each run in one of the long slot's 506-cycle units, which were idle: `spr/sndk.6502`, in
the spr bank's free runs of the UI area (693 bytes), entered by the thunk `TH_SQ` as a particles' unit is. The tick
is the tail's last act (`SQ_END`): it is handed to the units (`SQ_N`, &2F03) when the jobs the tail queued left five
of the slot's columns (`jq_g`; never when the slot steps), else it runs there as before; a tail-less field with
nothing dirty always hands it over. Items run before jobs and particles and end before `snd_w1`. The channels'
tables, the envelope table and `volume` moved to fixed places in main memory (P20) so that the spr bank reads them.
Built and gated in a private copy by a helper (its report: `docs/history/audits/E16-tick-in-units.md`), then merged on P19.
Merging showed `MX_ST` (E15) and `SQ_N` at the same address: 33 of 112 positions differed until `MX_ST` moved to &2F05.

| | before (P19) | after |
|---|---|---|
| windows, mean random / worst | 3.216 / 5.100 | 3.163 / 4.963 (-1.64% / -2.68%) |
| own worst 1% / 0.1% | 11.503 / 14.062 | 11.050 / 13.562 (-3.94% / -3.56%) |
| ops half drawn | 1.31% | 1.26% |

Gates: sound gate 939 writes, register and value sequences identical; posab 0 of 112; tcheck, patcheck, tkpage,
tkcal (300 fields: every unit one length, the long slot 6,821, state as the old tick's model), jcal, pslot_t,
pstep_t, pmake_t, lwtest: 0 wrong. `jcal` measures from the slot's own `JSR kj_first` now; `pcal` wants `UNIT=506`.
Not built: handing over fewer units when one or two channels sound; the tail's charge for a handed-over tick.

Full gates at P19 (`gate/all.sh fin2`): TN identical at every loop for the whole recording (free cycles
2,960,706,905: -7.47% against the baseline's 3,199,657,853), posab 0, tools clean, edge 301-360 0 not clean, eqstick,
forced effects, uiflow on four models PASS, proofs PASS at 3,000 / 20,000 / 60,000 / 100,000; `gate/whole.sh`:
GATE PASS at 115,570 loops.

## E17 A handed-over tick charges the next tail only its hand-over
The tail's time is charged for the tick (`snd_n`: 8 units, and 11 a channel). A tick handed to the units (E16) costs the
tail about 100 cycles, so `sq_del` leaves `snd_n` at `SQ_CH` (2). 3.163 / 4.963 -> 3.161 / 4.963 (-0.08% / 0), own
worst 1% -0.28%, 0.1% -1.84%; ops half drawn 1.26% -> 1.30%.

Tried after it, not kept (`docs/history/experiments/silent-tick-one-column.diff`): a tick with every channel at rest handed over
when one column of the units' room is free (the stepping slot flagged apart): 3.164 / 4.971, worse than without.

## E18 The tick's second write only for a noise; the silent in-tail tick's short way; the particles' pass protected
From the helper's second round (`docs/history/audits/E18-tick-round-two.md`; its C2 and A; its C1, `sq_del` in the game bank,
-0.16% for 39 game-bank bytes, not taken: the logic patches want the bytes):
- a second divider of 0 means "no second write" (only a noise needs one): a tail-less field's test is 6 cycles, a
  field with a tail skips the `snd_w2` call;
- the in-tail tick with every channel at rest goes straight to `snd_out` (the pseudo-random step moved to its head).
Together -0.26% in the helper's copy.

**A fault of E16 found by the whole-recording gate on E17** (`gate/whole.sh`: GATE FAIL, particle fidelity: the wind
scene's particles stepped 0.81 times a loop, the bar is 0.85; everything else in that gate passed): the tick's items
took units the particles' pass needed. `sq_del` now reads the spr bank's `kp_left` (the particles of the pass still
to step) and does not hand the tick over when the pass's rest and the items would not fit the slot's eleven units
(`SQ_P5` 7 for five items, `SQ_P1` 11 for one). Wind 0.87, thrust 0.97: pfid PASS (`gate/pfid.sh` runs it alone).
The price: with the round-two changes in, 3.161 / 4.963 -> 3.174 / 4.998 (+0.42% / +0.70%); own worst 1% 11.130,
0.1% 13.625; ops half drawn 1.27%. (Other tests of the guard: by the number alive, 8: 0.86, 6: 0.89 but the whole
gain of E16 lost.) The measurements of E16 and E17 above were of a build that failed this gate.

## P21-P27 (game patches): logic round three
Seven diffs from the third analysis (`docs/history/audits/P21-P27-logic-round-three.md`), each state-identical on the 112
positions: 3.174 -> 3.140 together (-1.07%); see `docs/patches.md` for each. They made the game fast enough to fail
the particle fidelity check again (wind 0.80 steps a loop) even with E18's guard at its strictest (0.82): the cause is
not the tick but the game's speed: the particles' pass steps every particle once for a loop, a loop that comes before
the pass is done has no pass of its own, and in a scrolling scene (the long slot steps: five or six units a field)
thirteen particles need over two fields.

## E19 A new loop waits for a particle pass that is far behind (replaces E18's guard)
`pq_tick` (the loop counted for the particles) first looks at the pass in hand: while `PQ_WT` (10) or more of its
particles are still to step (the spr bank's `kp_left`) the loop waits (`pq_wait`, main memory: it pages the spr bank;
at most 256 looks, under a field). It looks only when the pass began with that many (`PQ_PS`, &2F06, which the spr
bank's new-pass unit writes: `KP_NEW` 384 -> 378). E18's guard in `sq_del` is removed (with the wait it changed
nothing: 3.164 with, 3.165 without).

| `PQ_WT` | wind steps a loop (bar 0.85) | windows mean random / worst |
|---|---|---|
| none (P27) | 0.80 FAIL | 3.140 / 4.959 |
| 3 | 0.95 | 3.187 / 4.991 (first form, interrupts held off) |
| 9, with E18's guard | 0.93 | 3.164 / 4.986 |
| 12 | 0.87 | 3.144 / 4.953 |
| **10** | **0.89** | **3.149 / 4.958** |

**A fault of the first form, found by pstep_t (4 of 2,000 wrong) and pmake_t (16 wrong):** it paged the spr bank
with interrupts held off, and a display end held off for some tens of cycles upsets the units. Both `pq_wait` and
(while it existed) the guard page the foreground's way now (`cur_bank` first): pstep_t, pmake_t, tkcal, pslot_t,
lwtest 0 wrong. Rule for this engine: never SEI in the foreground or the tail around more than a few cycles.
Against the baseline: 3.149 / 4.958 / 10.975 / 13.438 = -8.08% / -7.96% / -8.21% / -7.73%; ops half drawn 1.26%.

## E20 The particle fidelity bar relaxed in the worst scene; E19's wait a safety net (user's ruling, 2026-12-22)
`docs/history/evals-1222.md` section 1: the wind scene's floor 0.85 -> 0.70 in `gate/h/pfid.mjs` (the thrust scene's 0.90
unchanged), `PQ_WT` 10 -> 20. Wind 0.83, thrust 0.97. 3.149 / 4.958 -> 3.132 / 4.936 (-0.54% / -0.45%).

## E21 The man's op waits one tail, not six; the loop-start wait removed
From the field-cycle analysis (`docs/history/audits/field-cycles-1222.md`): two in three publish waits were the man's op,
alone in the queue, passed over by one to four tails because with its margin it fits no ordinary tail, until his next
publish forced it (and the forced draw was what tore him). `XB_PWN` 6 -> 1, `XB_PMR` 10 -> 66 (`hot/dx.6502`): publish
waits 0.021 -> 0.008 a loop, the man half drawn 0.22% -> 0.13% of his ops. And E19's `pq_wait` is removed altogether
(with `PQ_PS`, `KP_NEW` back to 384): at the relaxed bar it bought 0.02-0.06 of a wind step for 0.3%.
3.132 / 4.936 -> 3.111 / 4.910 (-0.67% / -0.52%), own worst 1% 10.969, 0.1% 13.250; ops half drawn 1.28%; pfid thrust
0.98, wind 0.81. Unit timing tests 0 wrong. Against the baseline: -9.18% / -8.86% / -8.26% / -9.01%.

## E22 The hot sprite set re-picked on the final code, weighted to the heaviest frames (`docs/history/repick.md`)
The whole playthrough run in 99 real-time pieces with op loggers; a measured cost per draw (hot 571 + 16.9 a byte,
sheet 959 + 58.9 a byte, all variable time); benefit per placed byte with the mean loop five votes and the heavy
ends (the pieces' worst 1%, the worst windows, the windows' own worst 1%) one each. Data tightened: identical
rectangles stored once (248 bytes), rectangles placed in the two spare runs (174), the pick made against the placed
size (`HOTCAP` 9,228). 95 -> 121 hot images, 47 in, 21 out (the man's rare palettes among them: his block stays).
Only `hot/mksp.py` and `hot/hotuse.json` change; the hot bank has 2 bytes free.
3.111 / 4.910 -> 3.099 / 4.857 (-0.38% / -1.09%), own worst 1% 10.969 -> 10.714 (-2.32%), 0.1% 13.250 -> 13.000
(-1.89%); ops half drawn 1.28% -> 1.05%. tcheck, ebtest, pslot_t, jcal 0 wrong; pfid thrust 0.97, wind 0.77.
The helper's caution holds: part of the heavy-end gain is the pick having seen those scenes (about 1% expected on
unseen stretches). Against the baseline: -9.53% / -9.85% / -10.39% / -10.73%.

## P28-P34 (game patches): the game bank's byte grind
21 -> 844 bytes free in the game bank; main memory's cold area 407 -> 75 free (`docs/history/audits/P28-P34-byte-grind.md`,
with a keep / shrink / drop verdict on each of the 64 carried patches). Dead data and code removed; rare runs (at
most 0.03 executions a loop in every profile: the whole recording, the windows, B2, B4) outlined to the cold area;
one 255-byte table moved. posab 0 of 112; windows 3.099 / 4.857 -> 3.099 / 4.859 (0 / +0.04%); pfid thrust 0.96, wind
0.86. Known price: `handle_chatter_active` never runs in any profile, so it is cold: if a player wakes Chatter his
handler runs at 1 MHz.

## E23 `sq_del` in the game bank (the tick round two's C1, now that the bank has bytes)
The tick's hand-over routine runs at 2 MHz (39 game-bank bytes; both callers have the bank paged).
3.099 / 4.859 -> 3.095 / 4.848 (-0.16% / -0.21%), own worst 1% 10.665; sound sequences identical; tkcal 0 wrong.
Against the baseline: -9.67% / -10.00% / -10.81% / -10.30%.

## E24 `vw_make`'s long way, the game's part, in the bank again (placement re-pick)
`main/vwe.6502` (E9 had moved it to the cold area for bytes) runs in a third of the loops and pages nothing: 151
game-bank bytes. 3.077 / 4.815 -> 3.073 / 4.811 (-0.14% / -0.09%); posab 0 of 112.

## The plot logic's fast accept and dry plot in the game bank: built, not merged
`docs/history/experiments/fast-accept-game-bank/` (the helper's patch and report): state-identical, gates passed in its copy, but
55 cycles a loop (0.14%, timing-neutral) for 355 game-bank bytes; the same bytes gave 0.3-0.5% as P37-P41 and E24.
So the plot logic stays in the spr bank (`docs/history/evals-1222.md` sections 4 and 5).

## E25 The water squeezed: 620 tile-bank bytes freed at the same cycle counts (the user's question about the map lookup)
`docs/history/audits/water-and-map-lookup.md` (the byte budget). The water's two page tables (`pw_cls`, `pw_dh`) became
balanced code in `pf_water`, `pw_g` (144 bytes) became `w + pw_gh[w mod 16]`, the tables were reordered to need no
pads; the water's second page was found never reached by the step tables. The tile bank's free rows go 33 -> 887
(the playfield ends at &B98C). Same cycles on every way (`tile/weq.py`: 48,192 cases old against new: 294 / 93 / 161,
0 different in what the screen or the particles see); the game's image is byte-identical; windows unchanged to the
digit (3.068 / 4.803 / 10.627 / 13.125).

**The map lookup still does not fit in the tile bank**: it needs 2,662 bytes (961 code and variables, 676 tables,
1,024 map) and the bank now has 917 with the map thunk's 30: short by 1,745. Even with the water deleted outright it
would be 302 short. The nearest variant (the code in tile, its tables shared with the game's copy in main memory, the
map's bytes left in spr) is about 100 short and needs new shared state between the game's search and the interrupt:
not built. The crossing it would save is 18 cycles a loop (0.014%): the playfield calls the lookup 0.6 times a loop.
So the lookup stays in spr; the tile bank's 887 free bytes are available for something else.

## E26 (worst-ten 9, 11) The palette's number by table; `pf_try` only where a vertical step can need it
`tile/pf.6502`, both at unchanged code length: `ppl_2`'s search of the 34 palettes (11 cycles a turn, up to 650 a
square) is a 256-byte inverse table `pf_ki` (`tile/mkpf.py`); `pt_v1` tries the grid only from line 14 going down or
16 going up (it tried at lines 12-19 either way: three tries in four could not fail). The ten worst loops: 102 -> 100
fields (W07 10 -> 9; W04's playfield tail -1,660 cycles); windows 3.068 / 4.803 -> 3.065 / 4.800 (-0.11% / -0.06%),
own worst 1% -0.53%, 0.1% -1.43%. The game's state at each of the ten loops' start unchanged.

## E27 The display-end stub's work after the window in the tile bank (from the whole-recording study)
`docs/history/audits/b1-ordinary-loops.md`. What the stub does after the window each field (clear-down, the tail-less way,
the hand-over to the hot bank) ran in main memory at 1 MHz; it is now `main/lwaft.6502`, laid into a page of the tile
bank (`PF_AFT`, &BA00) by `main/mkgame.py`, with a short exit for a field with nothing to draw. A saving in every
field. Windows 3.065 / 4.800 -> 3.048 / 4.775 (-0.53% / -0.52%), own worst 1% -0.41%, 0.1% -1.45%; ops half drawn
1.01%; the ten worst loops unchanged in fields (100) and cycles; posab 0 of 112; sound sequences identical; lwtest,
pslot_t, tkcal 0 wrong. The helper measured B1 -8.81% -> -9.34% with it. (E26's table `pf_ki` moved to the page
below the tails to make room.) The study's other findings: no loop is held to whole fields (no step function: gains
are linear); B1 lags the windows because its measuring build (VWM=1) runs `vw_make`'s long way every loop, about 920
cycles, some 200 of them new since the baseline; a patch that skips that work in the measuring build only would read
B1 -11.05%: NOT applied (it does not make the product faster).

## E28 (worst-ten 7, 16) The scroll job's scan; the hot image list in order of use
From the hot-bank implementer (`build/stage/gt-wh/RESULT.txt`). `hot/dx.6502`: `xl_rt` in line, a miss in the
one-strip case goes straight to the next record (82 -> 43 cycles a missed record); a record whose rows meet a strip
is listed only if it has a byte column of that strip's class (checked against the definition for all classes,
columns and widths: 0 wrong), so nothing is walked column by column to draw nothing. `hot/mksp.py`: a sprite's hot
images most-plotted first, so `q_locate` finds the common palette at once. 49 hot-bank bytes (the bank has 1 + 3
free). Dropped: `snd_nr` into the game bank (the ten loops read two fields worse; 14 bytes).
On the live tree: the ten worst loops 100 -> 97 fields (cycles -2.03%, tail -1.44%, exact logic -0.17%); windows
3.048 / 4.775 -> 3.043 / 4.765 (-0.18% / -0.20%), own worst 1% -0.65%, 0.1% +0.49% (one field among 16 loops); ops
half drawn 0.99%. tcheck, lwtest, pslot_t, jcal 0 wrong. Against the baseline: -11.18% / -11.55% / -12.52% / -12.02%.

## E29 (worst-ten 8) The dry plot's fast accept, one axis at a time
`spr/pl.6502` ps_xf, ps_yf: an object clear of the view's edge along one axis only takes the plotter's two passes of the other axis
(161 spr bytes; `spr/fatest.py` covers both ways). 3.047 / 4.762 -> 3.039 / 4.741 (-0.25% / -0.44%), own worst 1% 10.342 -> 10.236
(-1.02%), 0.1% -1.48%; ten loops' logic -0.77%.

## E30 (worst-ten 23) The earthquake's rectangle made again only when its squares change
`tile/pf.6502` pq_chk (146 tile bytes): an earthquake's tail re-made the wanted rectangle (448 cycles) every field, nearly always the
same. PF_AFT moves to &BA80 (the stub's part is 126 bytes: half a page reserved, not a page).

## E31 (worst-ten 22) rd_gen's row test once a row
`main/redraw.6502`: a row of the spawning view that was in it before, with the same columns, is passed over whole (39 main bytes).

## E32 `vw_make`'s long way whole in the game bank
`main/vwe.6502` takes back its first part (E6 had put it in the spr bank for the game bank's bytes): no crossing, and no test for it at
every plot's entry in `spr/pl.6502`. About 250 game-bank bytes, paid for by P42-P44 and P50; the spr bank's room goes to E33.

## E33 (worst-ten 5) The sheet loop rewritten
`spr/ax.6502`, new `spr/ax2.6502`: the stored column kept in the loop's own operand, the two-read column a body of its own, upright
spans by a Y-only loop, the span's direction patched once a span; an interrupted store's restart worked out again by the column's body.
W09's sheet spans 17,406 -> 14,855 cycles (helper's figure). P50, E32 and E33 together on P49: windows 3.038 / 4.739 -> 3.029 / 4.721
(-0.28% / -0.39%), own worst 1% 10.236 -> 10.193, the ten loops' tail -2.25%; ops half drawn 1.02% -> 0.82%.

## E34 (worst-ten 18) Small ones in the hot bank and the sheet span's set-up
`hot/dx.6502` (a reload; a retest), `hot/plot.6502` q_wh's column by EOR / AND / EOR, the span's set-up without double loads. Hot bank 1 -> 8
free. 3.029 / 4.721 -> 3.026 / 4.715 (-0.11% / -0.11%), own worst 1% -0.12%; ten loops 96 -> 94 fields, tail -3.08%.

## E35 The game's copy of the man's palette block's state initialised; lateness measured one way, and a gate
`sp_init` publishes `mx_in` in `MX_ST` (&2F05), which only a turn of the block wrote: until the first one it held whatever memory did.
With bit 7 wrong `mx_sync` entered the hot bank at every loop's start: 11,500 of 17,150 loops from P42-P44 on (their bytes moved what the
loader leaves there), 4,850 before: the +0.2% those patches read. The other way round the man's hot block is never turned.
`bench/o4an.py` took a loop's boundary at its drain's end only for a build that drains every loop (the baseline), at `gfx_sync`
for the others (P18 on): port4 read "max 2 loops late" (4-11 of 37,500 updates: fin5, fin7, e28 and every kept set). By one yardstick
(the drain's end where there is one, else `gfx_sync`) the baseline and every kept port4 set read 0 updates over one loop late; from
`gfx_sync` alone the baseline has 25 and port4 6-10. So the rule was not broken: the figure was wrong. `gate/late.sh` (windows, B2, B4)
is now a gate, in `gate/all.sh`, and `bench/wm.sh` prints it.

## E36 (worst-ten 18) eq_add in one piece
`tile/pf.6502`: it was five pieces joined by JMPs in the bank's odd bytes (32 tile bytes).

## E37 (worst-ten 14) pq_push tests before it stores
`game/part.6502`: an off-screen particle request is refused from zero page alone (30 game-bank bytes). E36, P51, E37 on E34: windows 3.026 /
4.715 -> 3.024 / 4.708, own worst 1% +0.2%, 0.1% -0.5%; ten loops' logic -0.26%. (The sheet's cost model, gt-ws PATCH-06, measured with them:
own worst 1% +0.31%, 0.1% +0.50%: dropped.)

## E38 (worst-ten 10) The fire key out of the keyboard's summary byte
`hot/part.6502` `kp_kbd` (fixed time, two units fewer: `KP_S7K` 64 -> 62, `KP_TB` &BC97): the fire key's column bit is shifted out of `KB_SO`, so
`process_keys` (P54) keeps its few-keys way while fire is held. `gate/h/keys.mjs` makes the same summary for the benches, and `bench/h/elkrun.mjs`
now takes its keys from there (it read the baseline's: every bench would have shown nothing). With P54: 3.006 / 4.675 -> 3.006 / 4.673, own
worst 1% 10.068 -> 10.031 (-0.37%); ten loops' logic -0.17%. tcheck, pcal, tkcal, jcal, pslot_t, pstep_t, pmake_t, kbtest 0 wrong. `gate/unit.sh` runs
them all. (`hot/ebtest.py` read a label E32 had removed.)

## E39 (the climb, with P55) The man's palette turn out of the hot bank
`hot/pot.6502` (`mx_turn`, main memory), `hot/po.6502` `mx_go`, `hot/mksp.py` `HOTCAP` 9,228 -> 9,332: the turn runs twice in 101,301 loops, and its loop and
64-byte table held 100 bytes of the bank: the table is arithmetic now, the loop is in main memory, and the bytes are images' (121 -> 125).
`docs/history/byte-budget.md` has the ranking and the figures (with P55: -0.08% / -0.17%, 0.1% -1.01%). `hot/mxtest.py` 0 wrong.

## E40 (round four's climb, with P58) The glue's paged halves in the game bank
`main/sndl.6502` `sq_end` (every tail's end) and `main/lowsd.6502` `lw_nxi` (a field with nothing to draw) page the game's bank and then ran on in main memory:
what follows the paging is `game/sndg.6502` `sq_gend` and `nx_g` now, at 2 MHz (56 game-bank bytes at about 1 cycle a byte, five times the bank's margin). The
bytes are P58's swap (the fireball's, plasma ball's and collectable's handlers out, the bird's and the doors' in: 6 cycles a loop by the model); `lw_pp` moved into the room left.
3.001 / 4.661 -> 2.999 / 4.658 (-0.07% / -0.08%), own worst 1% -0.31%, 0.1% +0.51% (one field among 16 loops); posab 0 of 112; sound sequences identical.

## E41 (round five) The split exchange: NOT kept
Branch `e41-split`: an op no tail holds drawn in horizontal parts, a display waited for between them.  Flicker fields down 74%, but own worst 1% +3.89%, a man's
op two loops late on B2, and a shear in place of the gap.

## E42 (round five) The buffers: a sheet image made hot when it is published
Nearly every half-drawn op was a sheet image's: 59 cycles a byte in the tail, and no jobs.  `hot/bf.6502`: four buffers of 133 bytes among the hot images.
When the game publishes a sheet image of 40 to 133 bytes (`hot/mksp.py` `bfok`: bit 6 of its `sp_sh`), `bf_get` looks for it in the buffers (sprite, palette, way round,
alignment) and, if it is not there, fills one a column at a time: `spr/ax2.6502` `ax_bf` colours the column into `BF_ST` (stack page, &0130), through the colour
tables' own thunk (`TH_CT`, Y = 2).  From then on it is a hot image to everything: line jobs, cost model, clipping.  A buffer is taken only when no record shows it
(`R_k` = &80 + its number) and no queued job reads its page; with none free the image comes from the sheet as before.  A fill is 2,900 to 7,400 cycles, once; before,
the image was drawn from the sheet twice, on and off, at up to 8,800 each time.
Room: `sp_x`, `sp_ptv`, `sp_pvv` (48 bytes nothing read) and 15 small hot images (125 -> 110; HOTCAP 9332 -> 8990).
Flicker fields: windows 389 -> 164, B2 838 -> 449, B4 21 -> 1; torn ops 306 -> 78, 627 -> 230, 21 -> 1.  Windows 2.999 / 4.658 -> 2.997 / 4.641, own worst 1% 9.901 -> 9.888,
0.1% 12.250 -> 12.375; ten loops 93 -> 91; lateness max 1.  `hot/bftest.py`: 1,140 fills, 0 wrong.
**The indexed image it replaces** (one copy, 18 combinations, coloured as drawn; mirrored = columns reversed, exact): an &17 pair is 8.7K cycles upright, 9.4K up-down,
because an indexed row cannot be a line job; that fits a stepped tail (9.9K) by 5-12% and not one that made a map square (7.9K).  A buffered pair is 5.8K median, 8.5K p99.
**What remains: the boulder (&39)**: 61 of the 71 torn ops on the windows.  Hot, its pair is 10.9K (both alignments even, 16 job columns) to 12.3K cycles against 12.0K at the
very most, usually far less, for 544 bytes; one pass over the union of old and new is about 11K and needs the same 544 bytes.  Neither fits: not built.

## E43 (round six, the space) One pool, which also holds the boulder
The user: "Do the space then we'll worry about the time". E42's four buffers of 133 bytes, a page each, are one pool of 544 bytes from a page's start (`hot/mksp.py` `BF_POOL`). Each
of its two pages holds two medium images (133 and 123 bytes; only &17 at the odd alignment needs more than 123), or one image of 16 by 32 pixels: the even alignment (256 bytes) in the
first page, the odd one (288) in the second and the 32 bytes after it. The four sprites of that size are all marked; the recording draws only the boulder, &39.
**The page rule**: only a byte column must not cross a page. `kj_go` reads at most eight rows of a column indexed, and carries from column to column; the tail's loops, the clipping (`xi_sl`, `xc_nx`), `qm_1` and
`qn_q` carry, or are not raster-timed; `lw_iq` looks only at the code's address. What did take an image for a page was E42's own: the fill's step (now carries), `build()`, and the jobs' test, which for the odd large
image also refuses the page after the pool's.
**Who wins**: first come, first served, and nothing in use is ever taken. No contest to speak of: in no loop of the sets did a boulder's op meet a medium sheet image's (the explosions near it are the coloured &10 and
&34); simulated on fin10's log, 2 of its 61 and 2 of its 169 publishes found no room, and medium images lost 5 of about 4,300. A page the boulder has left is free to the medium ones at once.
**The fill**: 14K to 15.4K cycles, once for an alignment, as wanted: both together would be 29K in one loop, for one that is often not needed for dozens of loops. Two in one scene (loops 0 and 3), three in another (0, 43, 59); no loop with a
fill is longer than fin11's by more than one field. The scenes themselves are faster, the sheet's two draws gone: 3.313 -> 2.269 fields a loop (53205 on the windows), 4.473 -> 4.329 (75317), 2.781 -> 2.333
(53000 on B2), 3.121 -> 3.077 (52718).
**The cost**: a large image's is written at publish (`BF_LC` 94 units; the sheet's was 241). A pair is then 188: no tail has more than 187, so it is drawn at once, as before; one alone is now held for a tail that fits it.
**Bytes**: hot images 110 -> 117, 242 bytes out (&69, &16 in &33, &53) and 287 in: two pages packed waste less than four. Coverage 85.5% of plotted bytes.
Flicker fields fin11 -> now: windows 164 -> 71, B2 449 -> 202, B4 1 -> 1. Torn ops 78 -> 71, 230 -> 199, 1 -> 1: the boulder still misses (54 of 62; 144 of 175), but for one display each time and not two or three.
Windows 2.997 / 4.641 -> 2.997 / 4.633; lateness max 1; ten loops 91 -> 91. **Own worst 1% 9.888 -> 9.950 (+0.63%)**; over four timing-jittered twins of each build (`bench/jitan.py`) +0.52% +/- 0.13%. In cycles
(`bench/cyc1.py`) it is -0.12% +/- 0.05%: `fields.bin` counts display ends, so a loop of 9.3 fields counts 9 or 10 by the phase it starts in, and the phase has moved. The first form tested
for a large image at every costing and was +1.02%.
`hot/bftest.py`: 1,268 fills, the shared pages and the jobs' pages, 0 wrong. The time a pair still lacks: `docs/history/audits/boulder-time.md`.

## P59 (round seven) The two-field minimum, restored: a behaviour of the original's, not an optimisation
The original waits once a loop for two vsyncs (`scroll_screen`, `.L1F60`: `LDA palette_register_updating : CMP #2 : BCC`), then zeroes the count, so a loop that took longer passes straight through. Carried patch
030 deleted the wait with the video code, in the baseline as here, and the light scenes ran faster than the original ever could. `vs_wait` (main memory, 16 bytes) is called where `scroll_screen` was, under its once-a-loop
guard, right after the viewpoint object is published: his own op and the queue are drawn while the game waits. It waits on `LW_VS` (&2F06), which the display-end stub counts in every field (`main/lwaft.6502`, 3 bytes;
`PF_AFT` begins 3 lower) as the vsync interrupt counted. Interrupts are on: the tail, the units and the sound go on. The timing-neutral harness treats it as a wait in which display ends fall (`vsm` in both `elkrun.mjs`).
State identical at the 112 positions. Lateness: the man a loop late in 2.10% of his updates, 5.24% before (the queue drains in the wait). Keys to picture in loops under 2.2 fields: 64 -> 65 ms (`bench/latency.py`).
`bench/capbase.py` puts the same code into a copy of the baseline's image; `bench/capped.py` prints the speed tables both ways.

## E44 (round seven) The budget after the man's op: two forms, neither kept
The cause given in round six was wrong. The logger reads `xb` after the op it logs has been charged, so the boulder's zeros were its own charge. Behind the man the budget is still too small, for two other reasons: he is
charged his margin (28 or 66 units) as if he had spent it, and the model does not know that rows left to the units cost next to nothing. An op behind him begins with 17 units in the budget (median) and 134 by the clock.
Form 1 (no margin charged, a unit back for each job column, for every op): flicker fields on the windows 71 -> 97, the man's torn ops 4 -> 11, ten loops +2 fields. Form 2 (the man charged 16 over the model, no refund):
71 -> 76, the man 4 -> 6, ten loops +1, speed the same. `bench/budget.py` has the budget against the clock.

## E46 (round seven, the user's rule) A big op heads its own tail
"You can just draw the man first on one field of a loop, and the boulder first on another field". Ops that could fit a tail already waited for one, and then came first in it unless the man had been published again. The exception
was an op costed above any tail, drawn at once wherever it came up. It now waits for a tail with `XB_HD` (180) units, unless the game waits for it (`dw_wf`), which bounds it at one loop and keeps two big ops from starving each
other or the rest. By cost, not by sprite. Alone, on fin12: flicker fields 71 -> 67 and 202 -> 187, speed the same, lateness max 1; the boulder drawn 1.81 -> 2.31 fields after it is published (mean).

## E47 (round seven, the user's: movable work in some other field) The sound tick's stale charge gone
The tick has been the tail's last act, or the long slot's units', since E16, but `sp_exec` still took its cost from the budget before the drawing: 41 units or more in a tenth of all tails, when the clock shows 1.2 units gone. The
charge is gone; the 1.2 are in the tail times (`XB_NT` 187, `XB_ID` 166, `XB_ST` 152, `XB_SQ` 122); `snd_n` is begun at the tick's own head, for the one test that needs it (`st_div`). 10 hot bytes and 4 game bytes freed.
**What the stale charge had hidden**: the man's requirement after a tail's wait was his margin less 66, which for his usual margin (28) is 38 units under his own cost, so he began in tails he could not finish (his torn ops
3 -> 8 with the charge gone). It is his modelled cost now. `bench/tails.py` measures each kind of tail against the clock: a plain one has 185 to 187 (`XB_NT` 185), one that made its own step at least 43 (`XB_TV` 24 -> 34).

## E45 (round seven) The difference image: NOT merged, on branch `e45-shelf` by the user's decision
A move of a pixel or two lines as one image, the old picture exclusive-or the new, made by the game when it publishes and drawn by the tail like any hot image: 104 units on average for a pair's 205. With six pool places,
E46, E47 and E48, against the capped build: flicker fields 68 -> 15 (windows) and 184 -> 62 (B2), 2 sheared, but 2 -> 7 on B4; speed the same (own worst 1% -0.06%). 326 bytes of pool, some 430 of code. The user preferred the
two images drawn whole in the tail's own time: E49.

## E48 (round seven) The hot set ranked by what an image is worth now
`hot/mksp.py` valued every image as if losing it meant the sheet. Since E42 an image of 40 to 133 bytes that is not hot comes from the pool: modelled on the logs, that costs 0.07 to 0.5 of the sheet's cost, 0.23 over all of them. Such
an image's use now counts 30% (`BFW`), so small images, which have nowhere else to go, keep their places.

## E49 (round seven) Large images by lines: the pair in one tail
**The field accounted for** (`bench/fieldacct.py`, from an instruction trace; an even pair, its 16 job columns queued, 53205): from the window's exit to display end 12,484 cycles; 327 before the op (the stub 138, `sp_exec` and the queue
189); the op itself 12,785, so 630 too many at its best, and 1,400 to 2,200 with odd images. The time round the op was already its own; the waste was inside: 6,123 on bytes written and read, 2,016 on the loop's count, 2,225 on
column steps, 1,437 on cell rows, some 700 on set-up, 270 on queueing. Of the bytes gone over, 187 of 416 were blank.
**`hot/ln.6502`** (the coordinator's proposal): the boulder's palette paints 13 of its 32 lines black. A block a column, `LDA image,Y : EOR screen,Y : BPL : STA screen,Y`, unrolled over 9 columns, runs along each line that has something in it; the next such line is
in a table made when the image is filled (`ln_mk`; no one or two columns tell a blank line in every palette). The screen operands are set once a cell row. A whole cell row goes to the units by the ordinary queue while there is
room for its columns (`qu_cell`), and so does a row at the ring's end. Clipped, cut or up-down images take the plain loop.
**The restart** of a screen byte interrupted between its read and its store (`lw_iq`) is the hot bank's now, `sp_iq`, and knows the nine blocks: `hot/lwtest.py`, 8,199 return addresses, 0 wrong.
**Then runs and ranges**: any run of four columns or more and any range of lines, so that images cut by the window's edges or by the lines the ring holds go by lines too. **And one span, not two**: the executor asked whether
every square's class holds an image's lines and, if not, cut it into runs a square wide; an image of nine columns at most lies in two squares, and now only those two are asked (`xn_in`): it helps every image near the window's top
or bottom. A span of the same columns as the last (any vertical move) is not set up twice.
**A pair**, units, the worst place in a cell: even + even 183 -> 138, mixed 195 to 215 -> 154 to 164, odd + odd 227 -> 156; with no room in the units 172. `hot/lntest.py`: 5,540 images, bands staggered by class among them, 0
wrong. Cost at publish `BF_LC` 86: a pair needs 172, so it begins only in a tail with nothing in it before; `XB_SAFE` (no cost asked when this much is left) 150 -> 173, over it.
**The line jobs' 16 columns** (the user's question): the even image always had them all; the odd one always 9, since a row is queued whole or not at all. 16 columns save 39 units, 2,500 cycles; the 1,400 given in round six was a slope
fitted over all sprites. Splitting a row was not needed.

## E47, more: the budgets by B4's clock
B4's flicker went 2 -> 8 with the stale charge gone. Its tails run the scroll job, whose charge was short by up to 16 units, and the stale charge had covered it (`bench/tails.py` on a B4 set). `XB_ID` 160, `XB_ST` 149, `XB_SQ` 118,
`XB_LD` 16 a record; the man keeps his margin for a whole tail before he goes without it (`XB_PWN` 2: the count was stepped before it was asked, so he never had it).

## E50 (round seven, the user's rule again) An op the game waits for may wait for a tail that holds it
When the game reaches a slot whose last op is not drawn, it stops, and the op was drawn at once, whatever the time: half of all the torn ops left were these, the man's among them, forced into tails with a scroll step or behind
another op. The game is stopped already, and its scroll target with it. The op may now wait `FW_N` = 2 tails more for one that holds it, then is drawn whatever the time. Flicker fields 74 -> 34 on B2 and 21 -> 13 on the windows, the
man's torn ops 7 -> 2; the mean +0.05%; lateness max 1.

## Not built: holding the scroll step for a big op's tail
A tail is free of scroll work only if the slot before it did not step (the tail finishes that step) and it prepares none for the slot after: two steps a big op, not one. In the boulder's scenes a loop is about 2.3 fields with a
boulder op in each, so scrolling would all but stop while one is on the screen. After E50 it would gain at most 2 of the boulder's 180 ops.

# Round eight (2026-12-23 to 24): zero flicker, and the worst loops
Commits on branch `r8`. Each step: 112 positions state-identical, the bank tests, the windows. Figures are one run a side on the 108 windows unless said.

## E51 The drawing code's grind
Plot logic, publishing, the first cell rows, `xe_img`'s set-up: 182 hot bytes and 43 spr bytes freed.

## E52 Images standing still give their place in the pool back
A pool image shown by an object that does not move is sent back to the sheet's when its place is wanted: every image too dear from the sheet has a ready-made one when its op waits.

## E53, E54, E55 One start rule, with a proven bound
An op is begun if the most it can take fits in what is left of the tail, or at the head of a clean tail; else it waits. No margins, no counted waits, no op without a cost (E46, E50 and the budgets are gone). The cost of an image is worked out by `hot/mksp.py`
from its own pixels, with its true cell rows, and written with its record. The tails' times are the least seen over 133,000 tails and the least possible by the model. No wait is endless: while the game waits for an op nothing is published and the window's target
stands still, so the steps end, every tail after is clean, and each draws one op at the least. `optest`, `cutest`: no op over its charge.

## E56, E59 The playfield gives way
An op that would fit in a tail with no map squares asks the playfield to leave its two for one field, never two running (E56). While the game stands still for an op that needs a clean tail, the playfield makes five squares, not two, so that the clean tail comes sooner (E59).

## E57 The flash's fetch in line in the display-end stub
23 cycles a field.

## E58 "Can you reorder the queue rather than waiting?" Built twice, not merged
The ring goes on past an op that does not fit. Before the render queue (branch `reorder`): publish waits 1,017 cycles a loop against 1,009, mean lateness 1.15 fields against 1.16. On top of it (`reorder2`): mean +0.23%, own worst 1% -0.80%, waits 1,038 cycles a loop. No gain either
time, for 125 bytes: what waits are ops too long for the tail, and seldom a small one behind them that would have fitted.

## E60 A teleport draws its picture by kinds of square
25 fields to 13; interrupts are off for 9.6 fields, not 21.

## E61 The render queue
Whole images are jobs of the long slot below the window, 20 cycles a line and column, back to back at their own length, with a ledger of 290 quanta and one exact burn at the end, so that the slot is always as long. Nothing is padded to a particle's unit any more. What no image takes goes to
the particles' units. Mean -1.0%, own worst 1% -1.6%, own worst 0.1% -4.1%. The code cost 19 of the 100 hot images. `docs/render-queue.md`; tests `rqtest`, `optest`, `cutest`.

## E62 The keyboard slot's column copy by a loop
Twelve of the fourteen columns, two a turn: 54 bytes for the 62 cycles of pad the slot had; its length is the same. (Moving the whole routine to the tile bank was looked at: that bank has under 100 free bytes, not the 1,241 its build prints.)

## E63 Neighbouring squares with the same lines are one span
An image that the window's bands cut was drawn in a run for each map square it touches. The boulder pair of scene 53000, one column past a square's edge, went in runs of 7 and 2 columns with the same lines in both: 213 units, and a clean tail has 192. One span: about 163. This was the
last flicker of B2.

## E64 The pool's places begin 7 bytes in, not 6
An upside-down image can be queued only if its first byte and the lines of its last cell row come to 7 at the least; an image whose last row had one line missed it by one byte, and was drawn by the tail (87 units) with a sheet image after it. &5D at the odd alignment joins &17 in the
first places only. One flicker field in the windows, gone.

## E65 The publish, the pool's fill and the plot logic again
Some 60 cycles an image published hot, 240 cold; a fill 7% shorter; 77 hot bytes. Mean -0.5%.

## E66 A unit's room of the long slot kept from the images: NOT kept
Steps a field fell under fin13's in the fullest scenes as the loops got faster (68541 -11%, 72209 -11%, 82206 -9%, and by windows not looked at first 85404 -15%). One particles' unit's room held back while requests waited put the averages right in some, for 0.4% of the mean, but not the cause: E67.

## E67 A pass of steps after three loops without one
A unit's order was: the pass in hand, the open request's particles, a request to open, and only then a new pass. In fast loops a request is always waiting, so no pass began: in 85404 every particle stood still for seven loops running (fin13: one; the build before the queue: four). Now the unit
that opens a request's second half, which had 56 cycles of pad, begins a pass first if three loops have gone by without one (`KP_FZ`; with two, too few were made). It costs no time and no hot byte. Against fin13 (its two twins' mean): steps a field at the least +0.1% (78181), +20% over
the windows; made a field -6% in one window (53906), else more; still for eight fields or more: 85404 0% of the time (6%), 68541 12% (23%), 72209 30% (41%), 82206 13% (18%), as measured on the build before the refit.

## E68 A giant image at the even alignment may go in the pool's second page
The man teleporting in held the first; the image came from the sheet, 265 units for 192: the playthrough's last two flicker fields (piece 75000).

## E69, E70 No stall: every wait of the game's for an op ends in four fields
The start rule (E53) had a price that the windows did not show: on B1 the game stood still for 2.5 fields or more 1,036 times, up to 66 fields, 1,003 of them for the man's own update, which takes 32 to 109 units. Loops of 10 fields or more: 83 (fin13: 0); the own worst 1% 14% over fin12's.
- **E70, the bound.** An image the window's bands cut was charged 38 units over its own, a figure never measured. `hot/cuttest.py` (every hot shape, phase, step and place; 113,472 images a run): it is drawn in two runs only if it lies in two map squares and the bands' step is between them: then 27 at the most (28 once in 340,000: XB_CB); else 6. The
  sheet's keep 38: the test does not have them.
- **E69, the wait.** The first tail that fails an op the game waits for asks the playfield for the small thing (no squares, no step of the tail's own: 124 to 143 units) if that would hold it; if not, or if it did not after all, the window is held (`PF_HLD`): no step chosen, no square made. The tail after that is one the stub leaves without the playfield's work:
  192 units, which starts any op. Small, held, whole: four fields at the most by construction, and no op can wait for something the wait itself prevents. (Two forms before this one could, and stopped the game on B1, at loops 13,361 and 4,233.) The window is held in 0.38% of fields, one or two running, the game standing still.
- E59's five squares are no longer asked for (tile/eqw.6502 pt_f5 is dead code, left where it is).
- The save proof at 20,000 failed on the first build with E69: the pool's place last filled (`bf_i`) and the request (`PF_YF`) outlived a save in the game that went on, and a restored one began without them: one field's difference 1,704 loops later. Both are reset at every start now (`sp_init`).

## E71 The window keeps up with a long fall
The man falls so many lines a loop; with loops 15% shorter that is 3.3 lines a field, and the window made 2.8: in B2's scene 3000 it fell 118 lines behind (fin13: 22), the man all but off the screen. It can go four a field, two by the slot and two by the tail, but a tail that makes map squares cannot step.
- More than four lines behind (`PF_TV`, was eight), such a tail makes four squares, not two: half as many tails are lost to them.
- An op nobody waits for no longer gets a tail without squares (E56) while the window is more than eight lines behind.
Scene 3000: most 22 lines behind again; the six worst scenes 3.30 lines a field (fin13 3.19; before this 11.2).

## E72 An image the bands cut: the shared lines in one span
An image lies in two map squares at the most, and each square holds its own range of lines (they differ by 16 while a square's row is being changed). A cut image was drawn a square at a time, two runs with two set-ups of columns and rows; a narrow one of a large image went by the plain loop, black lines and all. Now each square's lines
are looked up once; what both hold is one span, and only what is left over of one of them is a second. Over the image's own charge that is 13 units at the most, not 28 (`XB_CB`; 7 if it is in one square, `XB_C1`): `hot/cuttest.py`. So ops cut by the bands also fit more tails.

## E73 What the window shows first
An op that may take more than any tail has (its two images' charges and 9 over 190 units) is begun only in a clean tail, 192 units. Large pairs could still pass that where they were cut, by up to 85 units. The ring holds up to 18 lines more than the window shows, and only there is an image cut; every square holds all the
visible lines. So such an op draws the visible lines of both images first, one span each (`x_vf` 1), and the hidden ones after them (2). A display end that falls in the second part shows nothing of it: a clean tail has no step prepared, and while a tail's drawing is under way (`pf_hold`) none is made, so the window that follows
is the one just drawn. `bench/flick.py` counts displays up to `xv_vis`, the end of the visible part, and says on its own line how many fell after it.

## E74 The line loop's set-up
- The pool's pages are aligned and a large image's columns are 32 bytes, so a block's low byte never changes and its page changes only with the image (`ln_pg`). A span begins at the block of its first column and ends by a JMP in place of the one after its last: some 100 cycles a span for 420.
- Only the blocks a span uses get their screen addresses, from the last one back.
- A cell row at the ring's end is drawn by lines too, the columns past the end moved &5000 down; it went to the plain loop, 14 to 25 units more.

## E75 The queued rows of a large image as one
The whole cell rows of a large image went to the long slot's queue one at a time, three at the most. They go as one image of up to three rows: one set-up for three, 18 quanta less, and the odd image's ninth column, which the tail draws, once for all of them.

**Together**, the time to the last visible byte (`hot/allpairs.sh`: every first line, phase, column, pixel, move of up to 16 lines, with random moves across, edges and places in the ring; the hot bank as built, on a bus-exact model in C checked against the Python one):

| pair | most before (cut / whole) | now |
|---|---|---|
| giant wall, moving | 277 / 231 | 183 |
| maggot machine, one colour to the other | 312 / 301 | 190.5 |
| maggot machine to its explosion | 247 | 167 |
| any other image from the sheet to its ready-made one | 213 | 174 |

The tool also adds the longest any old image took to the longest any new one took after it, whatever the pair: 190.5 at the most. A clean tail holds 192 (the least seen 193.0).
**What is not covered.** With two large images standing on one screen both of the pool's pages are held (a large one is never sent back to the sheet), and a third object's image comes from the sheet every time: sheet to sheet is up to 290 units. The game has three such objects, two giant walls (&2E,&C8 and &E7,&80) and the maggot machine
(&61,&D8), dozens of squares apart. One-pass drawing (both images into each screen byte at once) was built and measured too: the machine 181 to 198, the wall worse than before (its 13 black lines are no longer skipped, and each leftover strip is a set-up), 650 bytes. Not kept.

## E76 A tail's time by what it did
The time left to the drawing (`xb`) was one worst case a kind of tail, over earthquakes, 31 particles and the costliest squares together: a tail with a step prepared was credited 147 units and had 161 at the least in the recording. `bench/tailmodel.py` runs the real tile, hot and particles' banks on from the machine's own states (`bench/fieldmem.py`),
field after field, on the C model: the target wandering, resting and jumping, earthquakes or not, any request: half a million fields a minute. What varies most is `pf_sqs`, the working out of a window's squares, at a square's edge: 4 to 8 units a time, up to four times. The tail counts them (`PF_CT`), and the credit is a table by kind less that:

| the tail made | credit before | now, no step prepared / one |
|---|---|---|
| nothing | 165 / 147 | 168 / 155 |
| squares left for an op (E56) | 136 | 161 / 146 |
| two squares | 101 | 129 / 109 |
| four squares (E71) | 56 | 113 / 76 |
| a step of its own | 28 | 46 |

`bench/fieldset.sh NAME`: the least left over what is given, 1.6 wanted: the way from `sp_exec` to the first op is 3.8, and every op's charge has 2.3 in hand at the least (`hot/charge.py`). `hot/charge.py` also found the charge of an image cut by the bands short of the look at the queue, 5 units: a flicker field in the playthrough (piece 79000).

## E77 A large image is charged what it takes
114 units for any; so a pair of them always waited for a held window. The giant wall takes 88 (odd: 97) with no room in the queue and 49 (71) with all of it (`hot/largecost.py`): charged so, an even pair is 150, and an ordinary tail with a step prepared holds it. An even image in the pool's second page (E68) had its table of painted lines made from an odd one's ninth column, stale bytes: right,
but slower: mended.

## E78 The L job by runs of columns
The lines or column a step has just brought in are drawn into for every sprite there. That went column by column, a set-up each, up to 71 units over the image's own charge; after a step of the tail's own it often ran past the display end, and the next field then had no step: a third of the fields the window stood still in. A strip is one map square wide: one span
(`xe_cut`); the column alone. Now 6.6 over the charge at the most; `hot/ljtest.py`: the pictures the old loop's, 40,000 records. So the tail's own step costs less and is made from two lines behind on (`PF_TV` 2, was 4; the four squares still over four, `PF_FR`).

## E79 A held tail works out no moves
None is made while the window is held for an op, but they were worked out, up to 13 units, and the op waited a field more for them.

## E80 The owed pass of steps leaves the making its share
E67 begins a pass of steps after three loops without one. With loops a quarter shorter that came too often in the fullest scene (53906): 7% fewer particles made a field than in fin13, whatever the seed. Now 52 particles must have been asked for since the last such pass as well (`KP_MK`): +4%, and still 2.4 times fin13's steps. The unit's pad paid for it: every length the same.

## E81 The display start's pair written as soon as it is known (the real machine's glitch, 2026-12-24)
The user's Electron, fin24: "sometimes the screen glitches in a way that appears to displace it about 32 pixels to the left and 8 pixels down". A cell row is 576 bytes: &200 in &FE03 and &40 in &FE02. A field shown with the new &FE02 and the old &FE03 while the window goes down is exactly 64 bytes (8 characters, 32 of 320 pixels) left and 8 lines down;
going up, the other way. The ULA takes the start once a field. The FPGA model, and so the emulator, does it at the last line's end (h 1023); a real one's line counter goes on at the sync (h 767: display end comes there), so its field, and the taking of the start, very likely ends there. In a 312-line field the engine wrote the pair on that last line, &FE02 at
h 560 to 728 and &FE03 5 us later, at 640 to 808: before and after the sync in one field of some two thousand five hundred that change it. In every build so far, the baseline's engine too.
**Seen in the emulator** with the start taken at h 768 (`gate/glitch`: ELKLATCH=768): fin24, 13 minutes of play from sixteen places: five fields displaced, three of them 8 left and 8 down, two 8 right and 8 up, none another way. `gate/glitch/faults.sh` puts in one fault at a time: nothing else gives that picture.
**The cure**: `setup_frame` works the start out first and writes both bytes there; the look-ups that came between (the top band's modes) follow. The same instructions in another order, so the length, the lock and line 0's mode stay where they were; the pair falls 60 us earlier, 62 us before the sync at the latest. No taking of the start from h 640 to 1023 tears it (39,780 fields).

One fault at a time, on a short field whose high byte changes, fin24 (`W=469 LOOPS=300 gate/glitch/faults.sh fin24`; pixels of 320 across):

| fault, for one field | the picture |
|---|---|
| &FE03 lost, or 24 us late (past h 1023 here) | **32 pixels left, 8 lines down**, every line |
| &FE02 lost | 32 pixels right, no lines |
| both lost, or the interrupt 60 us late or more | 0, 8 lines down |
| the interrupt 25 us late | 28 left, 8 down (the lock's read just too late as well) |
| the interrupt 30 to 40 us late | sheared: a third of the lines each at another place, 8 down |
| the interrupt up to 22 us late; &FE02 or &FE03 written at another time of the field | the same picture |
| an &FE07 write of the lead-in 1 to 4 us late | 4 to 16 left, no lines |
| line 0's mode lost; the field's length taken for the other's | 132 left, 6 down (the second: every other field from then on) |

**Confirmed on hardware, by eye (24 Dec 2026)**: the user's Electron with an ElkSD128, the recorder's disc with the cure switched on by its key: "Cure works". (The recorder's own counts said nothing there: that card's 6522 has no timers.) So a real ULA takes the start at about the last line's sync, before the line's end: `gate/glitch`'s emulator now does so by itself (ELKLATCH 768 unless told otherwise), with 1023 and 832 as the other cases.

### E81: every writer of the start, and its margins (2026-12-24; `gate/glitch/start.sh NAME`: "START PASS")
A ULA may take the start at the last line's sync (h 768), at the sync's end (832), or at the line's end (1023: the FPGA, the emulator). Margins from the pair's second write to the earliest of these, and from the last taking before to the first write:

| writer | changes seen | before the earliest taking | after the latest one before |
|---|---|---|---|
| the frame (`setup_frame`), 312-line fields | 1,725 | 64.5 us | 19.9 ms |
| the frame, 313-line fields | 1,612 | 128.5 us | 19.9 ms |
| the jump and the start-up (`tile/jsync.6502` pj_go), the way out, the title, the Supervisor (the MOS's own mode changes) | 25 | none within 10 us of a taking in a field that is lit; 15 of them in fields wholly dark | |

These last are written wherever the beam is, 5 us apart. A jump's field is black, and a mode change of the MOS's is a change of the whole picture: a pair torn there would show for one field, one time in some four thousand. Shown by a ULA that takes the start at 768, and by one at 832: 39,558 fields each, none from another start than written. The control, fin24 without the cure, fails: five fields at 768.

### The other timed writes (2026-12-24; `gate/glitch/regs.sh NAME`, 19,800 fields)
What went wrong with the start was a write that *moved* (10 us, by the 1 MHz clock's phase) beside an instant the notes had only from the FPGA. So: which other writes move, and which hang on something a real ULA does otherwise?

| write | where (h in 1/16 us; the fetches 0-639, the sync 768-831) | moves | margin | a real ULA |
|---|---|---|---|---|
| line 0's mode, &FE07 | the last line but none (312) or one (313), h 696 to 856 | 10 us | 10.5 us before line 0's fetches in the 312-line field, a line more in the other; after the last line's nothing is fetched | straddles the sync at which a real one may begin the field. Only the fetches of line 0 and after look at the mode, so nothing should show. **Not proven on hardware** |
| the lock's read (not a write) | line 0, h 200 to 456 | 16 us | 12.5 us after the fetches begin, 11.5 before they end | the same if its fetches are where the captures say (within 2 ticks) |
| the interrupt's entry | 20 us after display end, within 7 us | 7 us | the lock takes it up | display end is 1 tick earlier (captured) |
| the clear, &FE05 | after the window, line 160 on | lines | some 95 lines before the next display end | none known |
| &FE07 at lines 0, 9, 19 (712, 920, 920), the palette line's (792, 920) | the blanking | no | 3.5 us or more after the fetches, 6.5 or more before the next | none: no slot to take |
| &FE08, &FE09 at line 29 (712, 856) | the blanking | no | 4.5 us, 10.5 us | none |
| &FE07 of every window line: MODE 3 in the sync at 792; the lead-in at 888 | the blanking | no | **1.5 us after the sync begins, 2.5 us before it ends** | the row's address is caught by MODE 3's "last line" in the sync: a ULA that caught it at the sync's beginning would show every line of the picture wrong, always. The user's does not |
| the lead-in's end and the blip, &FE07, in the fetches (24 to 600) | the margins | no | to the half microsecond | **takes the video slot: shows RAM[&7E07]** there (ULA-NOTES 15.4): specks in the left and right margins, known and left alone (port plan, 7 and 50.7). A Synertek's 40-column phase has not been measured: another would shift the window 8 pixels, always |
| the water's &FE08 at h 600; the exit's at 8 and 56 of the line after the window | the margins | no | | takes the slot: RAM[&7E08], [&7E09], one byte |
| &FE06 | anywhere | yes | | sound only: a divider's new value |

**What the emulator cannot show, and a real one may:**
- **A Ferranti ULA wraps mode value 7 at &8000 to &5800, not to &3000** (ULA-NOTES 15.2). With the lead-in 8 us long and the ring's row at &7FC0 in the window, that row of characters is fetched from another place: 8 lines, the window wide. With the emulator made to do so (`ELKFERR=1`): **1,693 of 19,800 fields, 8.6%**, and for as long as the man stands there. The upstream engine has it too (its notes say 1.5% on random walks). Nobody who played for minutes would miss it: a machine that does not show it has a Synertek's (or like) ULA. There is no 40-column mode that wraps to &3000 on a Ferranti, so a cure is a matter of the ring's layout, not of a write's time.
- The leaked bytes, above.

## E82 A queued image's cost is of the columns queued
The long slot spends exactly what the queue's entries say (20 cycles a quantum) and burns the rest. E75 worked a large image's cost out before the odd image's ninth column was taken off it (`ln_9`: in the next page, drawn by the tail). Of a whole image the table had it right (nine as eight); of one cut at the window's left it charged a column too many, 9 quanta a cell row: a slot up to four lines short, and the next field's lock before line 0. The recording never has it; the edge test had it in 55 of 60 seeds, and was right.
Now `ln_go` sees it when it sets the line up (`PHP` / `PLP`, six bytes). `hot/lntest.py` cuts images with room in the queue too, and stops on the old bank. `XB_CB` is 14: with the tests' records as the game writes them, two cut images of 112,032 were a unit over 13.

## E84 A steady window: behind, not after
"Long scrolls, particularly vertical falls, seem bursty: slow, then fast catchup (with lots of judder) then repeat" (the user, 24 December). The window went to its target as fast as it could and stood there until the next one: in falls of 1.5 to 2.5 lines a field fin24 showed 0 lines in 27% of the fields and 4 in 24%.
- The tail makes a second vertical step only when the window is more than 16 lines behind (`PF_TV`; it was 4, and 2 in fin25). Eight lines a loop are then 2 2 2 2, not 4 4 0 0.
- The last four lines at half the pace (`pt_sl`): 2 2 2 0 2, not a sprint and a stop. In the game's copy of the bank the routine is in main memory (`lk_s`, main/page3.6502) and its place has `lk_c` (E86).
- Four squares a tail (E71) only from 16 lines behind too (`PF_FR`): the window is some lines behind as a rule now, and two leave the drawing its time.

## E85 The window's aim is not the game's camera
The bursts begin in the game: its camera moves 0, 8 or 16 lines a loop and hunts. In a steady fall of 12 a loop it stands for seven loops, goes at 8, then at 16, and stands again, two seconds a turn, while the man slides down the view and back. That is the game's state and stays. The window has an aim of its own (`cm_p`; game/gfx.6502, `vw_make`):
- While the camera moves, and `CMN` (7) loops more, the aim moves as the man does; and, while the camera moves, an eighth of the way to it a loop.
- Only the way the camera last went (`cm_d`): when he turns back he moves in the view. Each step back would be another on again; it was two thirds of what the first form cost.
- When the camera stands the aim stands, wherever it is: no drift of its own.
- He is kept a square from the window's top and left, and a square of his own from the others (`cm_l`, `cm_out`).
- A jump is the aim itself moving a square or two and more in one loop (`gf_up` 2, then &80). A start, a restored game: the aim is the camera (`gf_up` 0).
- The game reads the window through its views, taken from the true screen: so **a window that follows the man makes the product play another course** than the game's camera would (what enters, what is near). The measuring build (VWM=1) has the same window with the game's own views: its state is the original's at every loop, but it draws by those views, and does not show what the window's place costs (bench/same.py does).

At rest it is looked at every other loop. Variables: &0330 to &033D. Its rare ways: main/page3.6502.

| | fin24 | fin27 |
|---|---|---|
| unevenness, falls of 1.5 to 2.5 lines a field (the best that steps of two allow: 0.75) | 1.31 | 0.82 |
| over five fields, as an eye follows it (0.17) | 0.74 | 0.40 |
| the longest standstill in such a fall, fields | 13.8 | 4.8 |
| fields with some of the man cut off | 17.0% | 0.7% |
| behind the target, lines, mean | 3.4 | 9.1 |

`bench/even.py`, `inview.py`; the same game in both: `bench/likeset.sh`, `like.py`, `likewhere.py`.

### E90: the view keys (2026-12-25)

E85 followed the man alone, and so pulled a view the player had moved away with his keys (`scroll_offset_*`, up to four squares) back to him. `cm_o`, worked out at the top of each axis's turn, is his square and the player's offset; all that E85 does is from there. How a key's move reaches the aim: E92. Gate: gate/viewkeys.sh.

### E91: after the game re-centres its camera (2026-12-25)

`o_b2` (a teleport, a death, a new game's first loops) puts the game's camera on him afresh; E85 then found him outside its limits and put him just inside the window's edge, where he stayed. `cm_new` (main/snd.6502, page 2) ends `o_b2`: the aim is the camera, nothing follows, the window jumps there in the next loop but one (`gf_up` 2), as for every far move. Gates: gate/camera.sh, gate/viewflow.py.

### E92: the view keys at the original camera's pace (2026-12-25)

A view key moved the aim its whole square at once. With down and left pressed together four times in eight loops (the recording's 49032) the window went both ways at once in double steps, the game had almost none of those fields, and loops of nine took ten (thirteen from the same state with another start of the field). Now the aim has an offset of its own, `cm_h`, in half squares, and once a loop, as the man is plotted, `cm_pw` (main/snd.6502) takes it half a square nearer the player's: down and up first, across when the window has 16 lines or less to go, as the original's camera moves. The same stretch: at most 8. Ordinary scrolling does not come by here: the offset is the player's keys' alone.

The room: `min_start` (71 bytes, run once a start) no longer lies in page 2: it runs from LOWIMG's tail (main/start.6502), under the screen that is not drawn yet.

## E86 &7E07 is zero
On a real ULA a write to &FE07 while the display is fetched shows RAM[&7E07] in that place (tile/ek/docs/ULA-NOTES.md 15.4): thin bars in the margins, two writes a line. The byte is now zero at every such write (`gate/leak.sh`: none of 28 million; fin24: 11.7 million of 27.3).
- `setup_frame` clears it once a field, after everything that writes the map to the ring, before line 0. A zero byte is nothing to any image (they look at bit 7 first), so what is drawn over it and taken off again leaves no trace.
- Only the strip could put it back in the window's lines. The idle strip writes a byte and then zero to the same cell, before any mode write. An entering column one of whose cells is &7E00 has its byte in the strip's buffer cleared in the column's own slot (`lk_c`: 24 cycles of what that slot has left; main/mkbanks.py puts it in the game's copy of the bank), at a place worked out in the tail when the step is chosen (`lk_t`: one column in eight can need it).
- The price, accepted: a black byte, line 7 of the cell at &7E00, in the window at 35% of its places. The picture checks allow that address holding zero and nothing else, and count it.

## E87 (tried, not kept)

A tail with a drawing waiting left its squares at once, so that the man should be drawn in the field of his step: no difference in time, wobble or evenness.

## E88 A large image asks for the first page twice (hot/bf.6502)

Of the pool's two pages the first takes a large image at the even alignment, the second either. E68 sent one to the second as soon as the first was held: there it stood in the way of its own odd image, which has no other place, and every step of a pixel came from the sheet (84 and 198 units; a tail has 192 at the most): fin27's six fields of flicker at 52718. Now what stands still in the first page is sent back to the sheet before the second is tried.

## E89 The hot set by hand at its margin (hot/mksp.py PLEFT, PFIRST)

E72 to E75 took 390 bytes from the hot set. &20/4B (48 bytes, too small for the pool) had gone, and four scenes with it (40303 to 41000: 3 to 5%); &16/7B (140 bytes, which the pool takes) goes instead, and five small images fit. The same game: worst 1% 0.4% better.

## E93 The squares that enter while the window lags (main/redraw.6502 rd_gen, 2026-12-25)

`INX` made the axis from an X of 1 that vw_make left; P89 changed vw_make's loops, and X came as &FE. Now `LDX #2`. What it did: the spans of the view now and before went 255 bytes too high (&3C0-&3C9, page 3), so that every square was judged by the spans of the last good pass. gate/leak.sh found it by the leak at &7E07: one of the four bytes is an operand of lk_t.

## E94 The man and the window's step in one field; a diagonal's lines by turns (tile/pf.6502, in the source J1, J2, J4; 2026-12-25)

The tail may make a vertical step of its own beside the slot's: four lines a field, or a column and two lines. That step leaves the tail some 46 units; the man's drawing needs about 97. So in the very tail that had his new place to draw he was passed over, a field or more, and slid with the window meanwhile.

- **J1**: the tail that takes a new target (it is published with his place, P97) makes no step of its own.
- **J2**: nor does the tail after one of its own steps: four lines and two by turns, not a run of each.
- **J4**: with a column wanted too, the slot always made the column, so with J1 and J2 alone the lines of a diagonal waited and then came in bursts (down 24.3 -> 28.3 lines back a second, recorded play). Now the slot makes the lines when the tail may not and its last step was not of lines.

He is drawn in the first tail after his place is published in 92% of loops over ten scripted scenes (J1 and J2). `pf_busy` must be exactly &40 for "no step": its low bits go on to the sprite bank as part of the step's number.

Tried, not kept: the last lines at full pace, or half pace for two lines only (no difference to him, the window less even).

## E96 The pool looks again (hot/bf.6502 bf_get, 2026-12-25)

A place in the pool is free when no record shows its image and no queued job reads its page. If none is, `bf_get` waits for the ops and the jobs and looks again; only when nothing is waiting does it take the image from the sheet. It asked that *after* the look: a tail between the two could do the last jobs, and then nothing waited, the place was free, and the sheet was taken all the same. Two explosions changing colour every loop: 142 and 152 units, more than a tail has: a field of flicker. Now what waits is noted before the look (`bg_w`'s operand).
In 75,310 loops of the recording the pool took the sheet twice, both times by this. The fault is as old as the wait; fin34 and before have it, and none of their test sets shows a flicker from it: the trials' other timing did. `hot/bftest.py` forces it (fin34: fails).

## E100 A room of exactly 128 (hot/ln.6502, 2026-12-26)

The queue of the long slot has 145 units of room, two quanta of 20 cycles each. For a large image's whole cell rows (E75) the room was turned into a limit in quanta, a byte: twice the room less a page's end, or 255 if twice the room is over a byte. At 128 it is 256, "over": the limit 255. But a page's end (6) was then not taken off, and three rows of eight columns cost 252: with the page's end 129 units. 128 - 129 went round to 255; the rows that came after it were queued too, and the slot's ledger under 0 was 65,000 quanta to burn: 32 fields with interrupts off, then the window a line out by turns until the next jump (the engine's field parity the wrong way round).

Now the page's end is always taken off, and what goes round to under 32 is "all there is": the same bytes, in code that is not timed. 251 at 128 (252 refused), 253 at 129, 255 at 130 and over. `hot/roomtest.py`: its own instructions at every room against every cost, the other way into the queue (`sj_put`) the same, and the game's images; fin35 fails in the one case, room 128 and cost 252.

## E99 Particle units in the tail (main/sndl.6502 pu_tl, 2026-12-26; fin38)

The particles' ring holds seven requests; since the loops grew shorter (fin15) and E67 moves particles while requests wait, it is full in busy scenes and requests are lost. At the tail's end, with four or more waiting, PU_N = 5 of the slots' own particle units (506 cycles each) are run there, interrupts off for each as in a slot. Not when the charges leave under 127 units: a charge is an estimate, too low for a large image upside down or the giant wall in a foreign palette (the game has neither, the edge test has); no such image is charged under 66 with its op's 9, so at 127 none was drawn, whatever its error (`hot/unitsafe.py`). At 48 (E98, fin36) a unit began at line 253 and held the display end's interrupt two lines: refused. Not when the game's loop has taken four display ends (`LW_VS`): what it cost fell on the loops already longest. `KP_MK` 160 for 52: E67's owed pass comes later.

## E101 A lost field noticed and put right (tile/ek/src/frame.s, main/low2.6502 lw_l, main/lost.6502; 2026-12-26; fin39)

The machine's fields are 312 and 313 lines by turns. The engine turns one bit a frame (`fpar`) to know which, and measured it only at a start or a jump of the window. If the interrupts are off for long enough that a display end is missed (from half a field on, and any odd number), the bit is the wrong way round from then on: the window a line too low and too high by turns until the next jump. E100's fault did that; its cause is gone; this is for causes not known.

- *Notice*. The engine's last status read before the lock is kept (`LOSTF`, &80FE). Its RTC flag (line 99) is cleared after every window, so it is set there only if line 99 has gone by since the last one. Timed code: `DELAY 40` became `LDX #7 : DEX : BNE` (36 cycles) and the store (4): the same bytes, the lock at the same cycle.
- *Ask*. The stub, after the window: `LDA LOSTF : AND #8 : ORA #state : BNE`, 9 bytes, some 20 cycles a field.
- *Put right* (65 bytes in main memory). The late frame was not at its place itself, so the next good one with the bit 0 is measured: turns of 27 microseconds from the window's exit to display end, 228 or 229 if the bit is right, 233 if not; the limit 231. Measuring waits that field's tail away, and one field has no window; the bit is set for the field after it. The view is not moved.

`gate/lose.sh` forces it: the slot given 0.3 to 32 fields' work too much. All 36 are at their place within six fields of the loss's end, the picture right; fin37 stays a line out in 10 of 24. The cost against fin38 on the product builds: mean +0.13% and +0.15%, worst 1% +0.21% and +0.42% (B2, windows).

Tried first, not kept: a jump of the window (the view would move to a square's corner).

## E102 Every square that enters the view gets its objects (main/redraw.6502 rd_go; main/snd.6502 rd_flag; 2026-12-27; fin40)

The original lists a square's objects (its background handlers) only for the leading strip, and only if the view's low byte was 0 before the move: its camera steps by a quarter square at the most, on one axis, so a square enters only from there. Since E85 the spawning view follows the window's aim (whole columns; a whole square at a pan, E92), and in fin31 to fin39 a third of the squares that entered were never listed (gate/enter.sh: fin39 469 of 1,683). Four cases go to rd_gen (every square that entered, exact): both axes moved; the axis's low byte was not 0 before and a square was crossed (a borrow on, none back); a step of a square or more; down (the original's edge, $C0 on, is the new row only after a step of 64). Inside a square nothing entered: the strip is skipped as before. rd_flag is &80 always (every strip is one that entered; fin39v read &80 at all 6,996 strips of the recording, gate/enter/flagb1.sh). `gate/enter/decide.py`: the choice for every view (16ths across, 8ths down) and motion of -2 to +2 squares, alone and with the other axis: 20,480 cases, none wrong. The cold area is full (0 bytes); a first form that sent every move inside a square to rd_gen cost +0.9% (not installed).
