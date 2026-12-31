# The worst ten: findings from the instruction traces, merged and ranked (2026-12-22/23)

The user's directive: "pick ten disparate frames from the worst 1% and go through them instruction by instruction
looking for opportunities to save; in general a 10% saving on a worst frame is worth more than a 10% increase on an
easy frame". The pick and the clusters: `docs/history/audits/worst-ten-pick.md`; the bench: `bench/worst10/`; the traces:
`build/stage/an-worst/NN/` (not in the repository: 250 MB; `bench/worst10/mktraces.sh` remakes them). Five readers
took two loops each (their brief: `bench/worst10/reader-brief.txt`); their findings were returned as text and are
merged here. Cycles are 2 MHz cycles of VARIABLE time saved in the named loop, counted from the trace, not measured;
a field has about 12,160 of them, so 1,200 is about a tenth of a field in these loops.

## What the ten loops spend their variable time on

Foreground logic is the largest term in all ten (61k-109k of 100k-134k). Within it: one object often dominates (W07:
one imp's targeting pass 41% of the logic; W08: two deadly suckers 61%; W03: one explosion's blow loop a quarter;
W05: an off-screen robot's route casts 23%; W02: thirteen objects standing on a mushroom floor, each running its
handler with a sound and a particle: 12%). Off-screen objects take 16-28%. Zero page at 1 MHz is 12-13% of the logic
and cannot be saved. The micro level is ground: no store-then-load pairs, about twenty tiny calls. The tail: a 2x2
bullet costs about 1,250 cycles for 8 screen bytes (set-up, not line loops); sheet images cost 3-4 times their hot
cost; the tick runs in the tail in every stepping field. No loop has a wait. 5 to 69 long-slot units a loop find
"nothing due", but not in the stepping fields, and nothing of the logic can run in them.

## Ranked list (by saving on the worst loops)

| # | finding | where | saved (loops) | recurs | bytes | state risk | status |
|---|---|---|---|---|---|---|---|
| 1 | Line of sight walked for an object the suck loop then rejects on tests whose inputs were known before it (static and no damage; weight beyond reach) | `is_object_close_enough` / `suck_object_ok`, game | 11,242 (W08), 8,371 (W03) | every sucker / blower / explosion loop | ~35 game | **NOT bit-identical**: dead scratch (&24 bit history, &B5, &83, &84, LOS and wall scratch, &2D) differs at the loop's end | needs a ruling on the trace compare: NOT BUILT |
| 2 | Far objects in the suck / blow loop: full angle and distance (870-1,200 each) then a range reject | `suck_loop_over_objects`, game | ~7,700 (W08), 950-2,700 (W03) | every suck or blow, per live object out of range | ~40 game + ~30 main | exact if the last three non-empty slots take the full way (&99's shift register) | to build |
| 3 | The same line of sight twice in one handler (find_nearest_object, then the suck loop, on the attractor) | deadly sucker, game | 7,530 (W08) | per sucker with its attractor in sight | ~110 main (memo) | exact but for three long-way bytes (need a written bit each) | to build after 2 |
| 4 | Line of sight's water test at every step though the line cannot reach the water's row | `p_lg_los_w`, game | 5,016 (W08; 1,900 after 2-3), 1,160 (W10), 855 (W03), 285 (W09), 260 (W05) | per line-of-sight step | 28-55 game | exact (V replayed at the clear exit) | to build |
| 5 | The sheet loop: the column step re-patches everything (111 cycles a column against 30 in the hot loops); the two-read column goes through two JMPs a byte; upright spans look the colour up by self-modification | `spr/ax.6502` | ~3,750 (W09), about a fifth of every sheet op (W08's sucker 13,687, W04's 6,200, W03's 4,240) | every sheet draw | ~100 spr | none (picture); the cost model `xr_ci` and the restart rule `ax_iq` to redo | to build |
| 6 | The sound tick run in the tail in every stepping field (the slot steps, so it is never handed to the units) | `sq_end`, `ss_mv` | up to 3,481 (W10), 3,378 (W04), 2,596 (W07) | every stepping field with a channel sounding: the vertical-scroll clusters are 44% of the worst 1% | design (hot / spr) | sound sequences, particle fidelity | to design and build |
| 7 | The scroll (L) job's scan after a step: 82 cycles a drawn record to find no record meets the strip (straight loop: 37); and records listed by rows only, then walked column by column to draw nothing (add a column-class test) | `xq_1` / `xl_rt` / `xl_run`, `hot/dx.6502` | 1,260 (W04), 1,080 (W07); 2,500 (W05) | every tail after a vertical step x drawn records | ~43 + ~40 hot (56 free) | none | to build (fit both or the larger) |
| 8 | The dry plot's fast accept refused on one axis only (the window stepped): take the clear axis | `ps_fast`, `spr/pl.6502` | ~1,100 (W02), ~540 (W05) | per plotted object near the view's edge after a step | 100-175 spr | low | to build |
| 9 | `ppl_2`: a map square's palette number by a linear search of 34 | `tile/pf.6502` | 1,060 (W04) | per map square made (10 a row, 8 a column) | 256 tile | none | **W2: built** |
| 10 | The fire key alone forces the 38-key scan (its column is in the summary byte) | `process_keys`, `kp_kbd` | ~750 (W02) | every loop with fire held | 13 game, 1 hot | low (exact order kept) | to build |
| 11 | `pf_try` run at four window positions of sixteen where one can fail | `pt_v1`, `tile/pf.6502` | 570 (W04), 570 (W07) | 3 of 16 fields of a vertical scroll | 0 | none | **W1: built** |
| 12 | `closeness_loop`: the first eight turns are a byte move; register loops | game | 286 (W04), 480 (W07), ~570 (W03), ~1,050 (W08) | per `is_object_close_enough` | 22-35 game | low (exact) | to build |
| 13 | `get_object_centre` recomputed for the same object on every suck-loop call | game | 845 (W08), 780 (W03) | per suck-loop object after the first | ~20 game | exact | to build |
| 14 | `pq_push`: an off-screen request rejected only after five main-memory stores; four stores for kinds that use no size | `game/part.6502` | ~400 (W10), ~400 (W02) | per particle request | ~31 game | none | to build |
| 15 | The hover ball works out the same target angle twice in one handler | `L4415`, cold | ~760 (W03) | per thrusting hover ball | ~30 main | exact with &99 emulated | to build |
| 16 | `q_locate` probes a sprite's hot images in palette order, not order of use | `hot/mksp.py` | 95-520 a loop (all ten) | per plot of a multi-palette sprite | 0 | none | to build |
| 17 | The imp's line of sight starts with the same slow-way square eleven times; handler squares' wall data not kept | `gw_slow`, game | 1,900-2,850 (W07), ~1,000 (W02), ~600 (W05) | NPC targeting from a background-object square | ~120 main / ~50 game | medium to medium-high (nine zero-page bytes; handlers' gates) | later, with a write-trace check |
| 18 | Small: `p_wb_mark` at 1 MHz and the explosion's mark in line (76-96); `play_sound`'s PHP/PLP (154, W02); `L1761`'s reload (16-48); `q_wh`'s shifts (60-91, -4 hot); executor reloads (44-56, -3 hot); `lw_ep` paging tile only for `PF_HOLD` (~350); `eq_add`'s JMP chain (18); `snd_nr` at 1 MHz (230); small JSR bodies (285-380) | various | 100-400 each | per object / op / tail | small | none | to build as bytes allow |
| 19 | Images the hot set lacks in these scenes: the sucker &70 (9,800), the fireball's palettes, the boulder &20, the man's damage-flash palette &38 (W02: 6,555-cycle op), hover ball variants, the energy capsule | the pick | 2,500-9,800 a loop where they occur | scene | hot bytes (2 free) | none | for the pick: needs hot bytes (finding 7 frees none) |
| 20 | Placement: enemy-fire aiming (418, W10) and the redraw strip glue (111) at 1 MHz | cold | ~500 | per NPC shot; per loop the view moved | ~295 game | none | with the handlers-hot byte swap |

Not savings: off-screen objects' logic (state), the object pass's floor (2,000-2,500 a do-nothing object), the hot
line loops, the per-op executor path, bank crossings per plot (the game-bank plot logic was built and rejected), the
playfield tail's decisions, idle units (nothing can use them as the engine stands).

Finding 1 is the largest and the only one that cannot be exact: it leaves scratch zero-page bytes different from
the reference trace (bytes written before they are next read, by the readers' analysis). The gates compare all of
zero page; changing what the gate compares is a weakening of a gate and is not done here without the user's ruling.

## Added from the fifth reader (W01, W06: the earthquake's vertical and diagonal scroll)

| # | finding | where | saved (loops) | recurs | bytes | state risk | status |
|---|---|---|---|---|---|---|---|
| 21 | The playfield tail's own vertical step (catching up when more than 8 lines behind, or a diagonal): 8,546 and 6,336 cycles in two fields that left the foreground 696 and 2,690 | `pt_h7` -> `vj_do`, `tile/pf.6502` | 13,186 (W01: 10%) | every field the window is far behind or moves diagonally | 0-10 tile | none to state: a policy (how fast the window catches up) | to evaluate: picture and scroll rules |
| 22 | `rd_gen` tests all 40 squares of the spawning view to find the 8 that entered (1 MHz) | `main/redraw.6502` | ~3,400 (W01) | loops where the view moves while the window lags | ~35 main | low | to build |
| 23 | The quake re-makes the wanted rectangle every tail, unchanged (448 of a quiet quake tail's 848) | `pq_t`, `tile/pf.6502` | ~2,360 (W01), ~1,685 (W06) | every earthquake field with an offset out | ~40 tile | none (engine) | to build |
| 24 | The explosion's scan: the start square's slow wall lookup repeated for each of ten lines of sight | game | ~3,800 (W06) | per candidate when the source square is not plain | ~40 game | medium: a design | later, with 17 |
| 25 | Random wind works out the wind, then leaves on a test it could make first | game | 2,775 (W01) | per object per wind square, half the loops | ~12 game | medium: scratch left stale (&B4-&B6, &9D): same class as finding 1 | with finding 1's ruling |
| 26 | Off-screen full plots go on to the hot bank to hide nothing | `psf_rts`, `dw_hide` | ~910 (W01), ~390 (W06) | per edge-row object with nothing drawn | ~27 spr/hot/main | none | to build |
| 27 | Small: `xl_rt` by JSR (640, W01: with finding 7), `increment_timers` by JSR in the find loop (314; 56 bytes), `pwl_e1` runs the range body twice (238; 9 bytes), `calculate_object_centre_deltas`' call chain (110-242; 4 bytes), `count_objects_of_type_a_in_stack` through the general loop (~800; 30 bytes; medium) | game / hot | as given | | | none-medium | as bytes allow |

The fifth reader confirms finding 6 from the stepping slot's own side: in W01 and W06 the tick ran in the tail
(766-1,714 cycles) just before stepping long slots that then burnt 5-7 units with nothing due: W06's largest item
in the tail (7,537 of 16,909). It moves up the list: second only to the logic findings 2-4 across the scroll clusters.
