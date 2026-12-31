# Performance inventory for the Electron port at 5968c52 (plan section 93)

Compiled read-only from four parallel reading passes over the plan, side docs, stage reports, v2/v3 docs and memory, reconciled by me; nothing was built or run. Plan sections 47-52, 54-57, 62-64, 66-70, 86, 87 and 92 were skimmed for cost lines only, and the v2 lessons files were grepped, not read in full.

**Conventions.** M = measured, E = estimated. Cycles are 2 MHz foreground cycles a game loop unless stated; one field gives the game about 12,350. Percentages are fields a loop on the 108 playthrough windows as random mean / worst-window mean / own worst 1% / own worst 0.1%, unless "p4" (the older playthrough) or "8k" (first 8,000 loops) is named. Sources are `/Users/ebenupton/exile/port/docs/minimal-port-plan.md` sections unless a file is named.

**Baseline at section 93.**
- Fields a loop: 3.426 random mean, 5.387 worst windows, 11.957 own worst 1%, 14.562 own worst 0.1%, heaviest loop 16.
- Free bytes: game bank 19 (7 on `SUBSQ=1`), SP 69 (+51), PF 839 + 21, AUX 1,672 + 149 in the reload area and about 832 surviving the Supervisor (largest piece 422), cold main memory 3, below LOW2 127.
- Where time goes (last full breakdown, `build/min/stage/worst/REPORT.md`, 2026-12-11, before sections 88-93):

| cycles a loop | all loops | worst 1% | worst 0.1% |
|---|---|---|---|
| game logic | 29,294 (70%) | 71,870 | 100,200 |
| tail sprite ops | 6,632 (16%) | 26,019 | 33,880 |
| `sp_po` | 3,051 | 9,327 | 12,519 |
| sound tick | 1,681 | 6,844 | 11,601 |

- About 61-70% of particle units idle, and 6,500-7,000 cycles a field are burnt in timed slots.
- Logic after sections 88-90: 32,551 on random windows, about 51,100 on worst windows.
- d6's waits cost 1,308 + 217 cycles a loop.

## Game logic

| Name | What | Source | Worth | Status | Prerequisite |
|---|---|---|---|---|---|
| WST wall-start tables | v3's four 256-entry tables read after `determine_background` | 88.1, 88.5; port3 p2 §2 | E 250-340 (worst) / 190 (random) | OPEN, no room | 768 B main memory or game bank |
| Map read from AUX ("m") | `calculate_background` reads AUX's copy of the 1,024-byte map via `rd_map` | 89.1; `o3-memo/REPORT.md` | Costs about 26; frees 1,024 B main memory | OPEN, enabler for WST and the gravity tables | `tracecmp` rule for &A5 |
| Gravity bits by full table | 256-entry `gravity_flags_hi`/`_18` instead of section 92's stride-4 computation | 92.3, 92.8 | M 0.18% TN, about 50 | OPEN | About 300 B main memory |
| Support search Y from 0 | `consider_next_support`..`L2A8C` counts from &F0, so every object-stack read crosses a page | 78.4, 78.9; item 37 (28) | E about 150 (p4); indexed crossings M 281 in all | OPEN (item 37's array move was REJECTED: it moves `map_data` and a traced pointer) | Rework the exit's Y path |
| Water level once a loop | Memo of `water_level` cleared at its five writers | 41 | E about 70 | OPEN | 26 B game bank; proof of the writers |
| Branch flips left | `move_object` (4), `p_acy_posi`/`p_acx_posi`, `not_held_object`/`2`, `not_underwater` | 20.3; worklist 20 | E 60-80 | OPEN | Over 100 game-bank B |
| Small leftovers | `do_object_wall_collisions` laid after `leave_supporting` (16); `w_0026` branch inversion (27) | 27; 8 | E 16 + 27 | OPEN | none |
| v3 leftover inlines | `is_object_offscreen` unrolled; `stop_supporting_objects` without PHA/PLA; once-a-loop leaves | port3 `STATUS.md` | E about 18 a call | OPEN | Bank bytes a site |
| Exact-repeat line-of-sight memo | Foreground-filled checked cache | `fixlogic/REPORT.md` 3 | Repeats 8% / 10% / 27% of calls; unpriced | OPEN | Bank bytes |
| Bigger square memo | 256-512 places | `o3-memo/REPORT.md`; fixed-length-study 4.2 | E up to 250-430 | OPEN, no room | 1,152 B main memory per 128 places |
| Few-keys way takes COMMA/SPACE/CONTROL | Second packed byte so `pk_all` (852 cycles) runs less | 85.7 | Runs 0.085 a loop, 0.2-0.31 in worst loops; about 70-250 | OPEN | SP keyboard-slot change |
| Column-scan `process_keys` | 14 columns against masks | 85.7; v2-plan 4.2 | E about 150 B less; 50-150 cycles | OPEN | none |
| Drop the window margin | Visibility margin of 5 columns / 20 lines | `fixlogic/REPORT.md` 7 | E up to 1.1% | OPEN (visible spawn pops need justifying) | none |
| `pq_push` at 2 MHz | Out of 1 MHz cold memory | v2-plan 6.1; logic-ratio §4 | E 150-190; M 468 in worst loops | OPEN | Bank bytes |
| Object block in the game bank | v3's &0100-&0BA8 block at 2 MHz | port3 `LOGIC.md` | M 1,393 / 2,271 / 2,473 (v3 model) | OPEN in port | 1.4K game bank; trace map; save thunk |
| ZPMOVE | 30 hottest zero-page variables to bank absolutes | 88.1 | Ceiling 1,470 / 920 | REJECTED: gate compares zero page; SP reads them | About 1,750 bank B |
| SCU / MEMO / WLX / GWS2 | v3 patches | 88.1 | SCU about 70 for 565 B; MEMO dearer per hit (143 vs 105); WLX 28 slower; GWS2 unsafe | REJECTED | — |
| Item 41, five flags off zero page | — | 28 | E 60 | REJECTED: moves traced state | — |
| Unrolled support scan | 16 ways | 41 | 100-200 net for 340-450 B | REJECTED (bytes, delicacy) | 340-450 B |
| Close-enough cache; removal radius 8/6/4 | — | `fixlogic/REPORT.md`; 76.4, 77 | -5 to -10% worst 0.1%; -3.4 / -3.9 / -5.8% M | REJECTED by the user | — |
| Broad phase; speculative walls; load/store in place | — | fixed-length-study 4.3, 4.4, 4.10 | 1,000-1,900; 2,000-4,000; 5,200 | REJECTED (risk, rewrite) | — |
| DONE | Section 14 items; wind (28) -723; skip (13, 29) -289 / -468; hash memo (30) -305; inlines (32, 33); `gfx_sync` early out (38); teleport redraw (34); whole-square removal (77) -1.24%; v3 port ANG, INL, INLX, LOS, CWO, GWM, GWMB, SNDU (88) -1.73 / -2.40 / -4.50 / -3.32%; memo u + s (89) -0.88% | | | DONE | |

**Section 88 against v3's patch list.**
- Ported: ANG (`calculate_object_centre_deltas` only), INL (9 of 18 sites), INLX, LOS, CWO, GWM, GWMB, SNDU.
- Not ported: MEMO, WST, SCU, WLX, ZPMOVE and the wall-collision revert. FRZ/NFZ were done later in section 92.
- Redundant (already in the port): GWS2, LOT, SUP, SOV, CSC, CMX, INL4, INL3, WFP, MVI, INL2, ACX, AXJ, GOV, OHT.

## Code placement

| Name | What | Source | Worth | Status | Prerequisite |
|---|---|---|---|---|---|
| `vw_make` to AUX | `vw_make` and helpers (510 B in `game/gfx.6502`) behind a 40-cycle thunk | 81.8, 82.8, 84.7 | E +470 bank B = 60 / 30 / 120 | OPEN | 470 B of AUX that survives the Supervisor (largest 422) |
| Remaining handlers into the bank | 39 of 82 entries banked; `handle_bird_red`, `handle_frogman_red`, `handle_maggot`, `enemy_fire_velocity_calculation` are cold | 82.3, 84.7 | E 0.10-0.15 a byte; all about 206 weighted | PARTIAL | About 1,900 bank B |
| All handlers pinned | Literal "handlers are hot" | 81.3; `place2/REPORT.md` | M +6.0% mean, +8.1% worst 1% at that room | REJECTED at current room | 1,500 B to break even |
| Warm cold code back | e.g. the 298 B evicted in 88 (about 30 cycles) | 41, 88.2 | 0.1-0.24 a byte | OPEN | Bank bytes |
| Page-aware placement | `repick3.py` ignores pages | 78.9, 85.7 | M 100 taken + 281 indexed crossings | OPEN | Tool change |
| More outlining | Rare runs of 8-11 B | 84.7 | 0.14 a byte freed | OPEN | none |
| Fourth bank for game code; state tables out; un-inlining | — | 41, 84.1 | 55-cycle call eats the gain; 16; 12 an execution | REJECTED | — |
| DONE | Refills (20), re-pick (78) -0.83%, BEST + grind 1 (82) -1.2%, grind 2-3, outlining (84), `pk_all` rolled (85) | | | DONE | |

## Sprite drawing hot path

| Name | What | Source | Worth | Status | Prerequisite |
|---|---|---|---|---|---|
| `sp_po` fast path | Whole unclipped hot images: record built straight from the clip | v2-plan 6.2 | E 1.5-2.5K at worst 1% (`sp_po` M 9.3K there) | OPEN | SP/game bytes |
| v3 P4b hot kernel | Pre-coloured, pre-shifted, trimmed bytes; exact; 87 + 16 a column set-up against the port's about 500 an image | port3 p4b §3 | M hot 26.7 c/B all-in; the man's pair mean 4,165 against 4.8k | OPEN, v3 only | SP rewrite (about 650 B code, 10 B an item) |
| Row-reversed man | Second copy of the man's 8 sprites | port3 p4 §8 | M pair cost 9,186 → 8,210 (v3) | OPEN | 1,252 B |
| Old image's set-up cached | 57% of erases match the last plot | 26 | E about 100 | OPEN | SP bytes |
| Minor | `q_odd` index (9); set-up falls into its loop (10); column overlap packing (9% data) | 26, 17; p4b §5 | small | OPEN | — |
| One-pass move (item 5) | Old XOR new over the union | 26 | -80..+80 | REJECTED (about 450 B, no gain) | — |
| Unroll by two; zero-page plotter variables; row-major loop | — | 17, 13 | +366; slower | REJECTED | — |
| Unrolled `qk_*` kernel | 14.7 against 21.6 cycles a hot byte | 16, 17 | Rolled loop costs +255 | SUPERSEDED at the user's request; viable again with bytes | 332 SP B |
| Big ops split by columns | `xp_big` | 61.5 | TN +83.5; bed -3 to -10% | REJECTED | — |
| DONE | Rolled loops, rewind (16-17), set-up trim (26) -408, D1 interrupt drawing (43), retained scene (59), the man first (60, 65), d6 + the man's block (91) +1.31% by choice | | | DONE | |

## Sprite slow path (sheet)

| Name | What | Source | Worth | Status | Prerequisite |
|---|---|---|---|---|---|
| Cheaper cost model for sheet ops | Model over-charges large sheet ops about twice, so they are held | 65.8 | E fewer held or torn ops | OPEN | SP bytes |
| v3 cold chains | One-read / two-read 2-bit kernels | port3 p4b §2 | M 32 / 46 c/B against port 52.5 + 614 + 62 a column | OPEN, v3 only | About 2.3K in AUX (1,672 free) |
| Sheet jobs | One-read columns in idle units | 75, 93 | M 0.7% random, 2.3% own worst 1% | REMOVED in 93 (traded for the hot pool) | AUX visible from units |
| Rendered-image cache | — | 42 | 55-60 | REJECTED: a miss stalls 5-17K | — |
| Two-read half-column jobs; expand-then-draw | — | 75.2; p4b §8 | no gain | REJECTED | — |
| DONE | Sheet kept once (35/38); sheet + renderer in AUX (93) | | | DONE | |

## Hot set

| Name | What | Source | Worth | Status | Prerequisite |
|---|---|---|---|---|---|
| Further growth | Pool is 8,122 B (89.4%) | 93; sprite-combos | About 10.5 TN cycles per 100 B, falling | PARTIAL | SP bytes (69 free) |
| Two-column units | Hot rows of up to 4 lines take two columns in a 506-cycle unit | 75.6 | unpriced | OPEN | SP bytes |
| Man in both palettes; forced &33 set | — | 93.3, 90.2 | +0.5%; +0.2% | REJECTED | — |
| DONE | Re-pick from p20 (90) -1.23 / -1.16 / -2.29 / -4.98%; pool 2,773 → 8,122 B (93) -0.86 / -1.58 / -4.89 / -10.04% | | | DONE | |

## Tail and interrupt overheads

| Name | What | Source | Worth | Status | Prerequisite |
|---|---|---|---|---|---|
| Particle staging won back | Since 93 `sp_field` stages particle state through main memory; pass clip and step in registers | 93.4; `o5-aux/NOTES.md` | M 0.3% mean | OPEN | none |
| `kp_forget` out of `sp_field` | Into slot leftover or pads | slot-usage-report 5.1; v2-plan 4.2 | E 100-300 | OPEN | Bounded form (worst 2,189; `ky` trick → 1,700, 10 B) |
| Tail's map squares into the long slot | — | slot-usage-report 5.2; fixed-length-study 4.12 | E 280-1,400 | OPEN | PF bytes (839 free now) |
| `PF_TV` less often | Tail's vertical step | 71.3 | E under 600, under 1.3% | OPEN (more vertical lag) | — |
| Vertical step per-cell patching | Tail's vertical step is about 6,500 | 21; worklist 24 | unpriced | OPEN | PF bytes (now free) |
| PF yields its vertical step to the man | — | port2 m0 §2.3 | M free (+0.05%) | OPEN | 35 PF B |
| Tick-charge brake x2 | `SND_C0`/`SND_CC` | `g93/NOTES.txt`; 91.4 | -2.8% without d6; +1.08% / +9.4% under d6 | REJECTED under d6 | — |
| Queued-row credit; ops ahead of `PF_TAIL`; V4/V6 | — | 73.3; `worst/REPORT.md` | worse | REJECTED | — |
| DONE | Tail skip (12), `pf_fill` skip, `sp_field` shifts (29), honest budget (65), `pt_tvb` (76), V5 (80) | | | DONE | |

## Fixed slots and particle units

| Name | What | Source | Worth | Status | Prerequisite |
|---|---|---|---|---|---|
| Sound tick in units (study 2 / g93) | Five exact 448-cycle items | OVERNIGHT-1216; `g93/NOTES.txt` | M -0.58 / -0.36 / -0.25 / -1.91% at equal charge | PARTIAL: built, gated, not installed | Rebase on 93; 2 B on `SUBSQ=1` |
| Constant-time tick in the idle long slot | `tk_body`, 2,196 cycles | 71.3, 73.6; port2 m0 §3 | E 1,100-1,200 (-2.4% p4); M -2.07 / -3.11 / -3.09% on v2's D7 | OPEN in this form | About 300 B where the sound tables page; 816 B in v2 |
| Jobs in the stepped burn | About 300 cycles still burnt | 73.6 | M bound 0.1% | OPEN | — |
| Cheaper particle step / two a unit | — | 72.10 | unpriced | OPEN | — |
| Slot merge by band phase | — | 33, 37 | 45-90 a field of slot time | OPEN | Four slot plans; timed bytes |
| `frame_tail`'s 40; `setup_frame` skip | — | 33 | 40 / 215 a field of slot time | OPEN / REJECTED (5 foreground cost) | elkgame; PF bytes (now free) |
| Lean `colop` | Column step without dummy stores, 1,300 against 3,846 | port3 spec 7.2 | M 300-330 (v3 replay) | OPEN | elkgame recalibration |
| `nprep` ahead in the top slots | — | port3 spec 7.2 | E 1.3K a step | OPEN | elkgame |
| Short rows as jobs; long-slot burner; one entry an image | — | 74.5, 72.10 | worse or small | REJECTED | — |
| DONE | Item 44 (30-33), keyboard in slot 7 (12, 24), particles in idle and stepped long slot (66, 73), line-loop jobs (72) -1.17%, reserve dropped (74) -0.98% | | | DONE | |

## Playfield and scroll

| Name | What | Source | Worth | Status | Prerequisite |
|---|---|---|---|---|---|
| Gap-only ring clear on jumps | Clear 3K of 20K | port2 lessons 20 | E 5 fields a jump, 25 B | OPEN | PF bytes (free) |
| First scroll move a field sooner | `pf_target` | 7 | 0.23 field a loop then | OPEN | Second gateway or `sp_field` protocol |
| Deferred column zeroing | — | port2 lessons 11 §7.3 | 644 in column-step fields (slot time) | OPEN | PF bytes |
| Column-step items 1-3; map lookup to the game bank | — | 19-20 | Slot time only | REJECTED | — |
| DONE | Blank tiles, column-step grind (21), ring clear (29), `pf_fl` (55) | | | DONE | |

## Sound and keyboard

| Name | What | Source | Worth | Status | Prerequisite |
|---|---|---|---|---|---|
| `snd_w2` in a slot pad | Noise's second divider write | 73.6 | E 100-150 | OPEN | Divider may come earlier in the field |
| DONE | Tick scan at 2 MHz (71.4) -1.9%; `st_div`/`snd_out` to the bank (73); `lw_kbd` copy (39) | | | DONE | |

## Waits and sync

| Name | What | Source | Worth | Status | Prerequisite |
|---|---|---|---|---|---|
| d6's waits | 0.032 publish waits a loop (1,308) + 217 of drains | 91; `delta/REPORT.md` | M about 1,500, about 4% of a mean loop | OPEN as a target, no design on record | Must keep every update shown |
| RTC-started frame | No long slot | later-interrupt.md; 71.3 | E about 8,000 a field, -30% | EXCLUDED (frame limits; user) | — |
| Cassette TX-empty timer | Interrupt near line 300 | later-interrupt.md | E +70% game time | OPEN, never tried | Real-machine probe; conflicts with sound |
| DONE | Deferred sync (8) 4.51 → 3.85 | | | DONE | |

## Memory and bytes

| Name | What | Source | Worth | Status | Prerequisite |
|---|---|---|---|---|---|
| PF bank's 839 free bytes | Unspent | 93 | Unblocks every "needs PF bytes" row | OPEN | — |
| Fifth bank | Allowed 16 Dec, "don't use bank 5" 17 Dec | 88.5; memory | unmeasured | RULED OUT at present | — |
| Leak bytes kept zero | — | 50.7 | 20 cycles of pad | OPEN (picture, not speed) | — |
| DONE | SP grind (44-45) -185 TN; `AUX_OS` removed (93) | | | DONE | |

## Top 15 open candidates, by gain per effort

1. **Tidy layout gives 2 MHz room.** Most rejections were for bytes; a role-split bank layout can fund the next three items.
2. **Remaining handlers and evicted warm code into the game bank** — measured 0.1-0.15 cycles a byte, aimed at the worst loops.
3. **WST with the map read from AUX** — 190-340 cycles for a net 26-cycle enabler, with v3 code to copy.
4. **Gravity tables back** — a measured 50 cycles for 300 B.
5. **Particle staging** — a measured 0.3% regression introduced in section 93, with no prerequisite.
6. **Support search from Y = 0** — about 150 cycles and most of the 281 crossing cycles, in the heaviest logic.
7. **`sp_po` fast path** — `sp_po` is 3K mean and 9-12K in the worst loops.
8. **Sound tick out of the tail** — two built forms exist; the tick is 1.7K mean and 11.6K at the worst 0.1%. Under d6 the charge effect must be re-measured.
9. **d6's waits** — about 1,500 cycles a loop of pure waiting, the largest non-work item.
10. **`vw_make` to AUX** — 470 bank bytes and its 844 cycles in the worst loops.
11. **`pq_push` at 2 MHz** — 150-190 cycles for a small move.
12. **Few-keys second byte** — removes most 852-cycle `pk_all` runs.
13. **Page-aware placement** — about 380 cycles of crossings are on the table every re-pick.
14. **Tail work into slots with PF's free bytes** (`kp_forget`, map squares, `snd_w2`) — 100-300 each.
15. **Sheet jobs restored or v3 cold chains in AUX** — the sheet jobs measured 2.3% at own worst 1% before removal.

## Ruled out by the user (a patch must not break these)

- **Raster:** palette line 29, exit 158; slot lengths fixed; every unit exactly 506 cycles; no RTC-start frame.
- **Paging:** &FE05 gets plain bank numbers only.
- **Banks:** four only; no fifth.
- **Scrolling:** no game-side framebuffer writes; the strip buffer stays in sideways RAM; no big jumps.
- **Drawing:** all sprite drawing in interrupt context; the engine alone clips.
- **Display:** every update shown, at most one loop late; the man drawn first and never torn.
- **Idle:** none between window bottom and vsync.
- **Camera:** the game publishes only the target; the true screen drives visibility. Pan range as the Model B.
- **Logic fidelity:** removal radius stays 12 (sub-square term dropped); no close-enough cache; TN trace identical over 115,570 loops and the 112 underground positions; `SUBSQ=1` must still fit.
- **Features:** none cut. Shake only in idle long slots; border always black.
- **Placement:** handlers presumed hot; calibrate on the enhanced playthrough, weighted to the heaviest loops.
- **Process:** when a bank is full, grind bytes; no rearchitecting (tidy v4); no jsbeeb.