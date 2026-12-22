# 01-AUDIT: every writer of the write-back group, in the listing assembled from 01-new.6502

## How it was made
- `01-new.6502` = `lp/p17.6502` with proposal 01 applied by `apply01.py` (47 edited lines, each asserted against the text it expects). `01.diff` = `diff -u p17.6502 01-new.6502` (22 hunks); `patch` on a copy of p17 reproduces 01-new.6502 byte for byte.
- Assembled in a mirror tree (`an-logic2/tree`: symlinks to port4's min, pf, sp, src, tools; its own build/min/e) by `bld.sh`, which is main/build.sh's recipe as far as the symbols (mkbanks, streams with the same glue list, beebasm on main/layout.6502). streams reports no errors; both the product build and VWM=1 assemble.
- The listing is `01-compile.txt`, the symbols `01-symbols.txt` (p17's own: `p17-compile.txt`, `p17-symbols.txt`). `audit01.py` reads the listing: every STA/STX/STY/INC/DEC/ASL/LSR/ROL/ROR whose operand is one of the five zero-page bytes (direct, or as &00xx), every absolute indexed store whose base is one of the five tables or within 255 below one, every indexed zero-page store, every indirect store. The listing holds the game source and all the glue assembled with it (min/low*, gfx, part, memo, snd*, redraw, vwe, gfxc, uilow*, pf/ipc, loader, super).

## Addresses (checked against the source's equates and the symbols)
this_object_tx = &14, this_object_ty = &16, this_object_data_pointer = &3D, this_object_type = &41, this_object_sprite = &75, current_object = &AA (lines 56, 58, 97, 101, 152, 205 of the source). object_stack_type &83ED, _sprite &83FD, _tx &84A3, _ty &84C3, _data_pointer &84F3. p_wb_j &9879, p_wb_grp &987B, p_wb_clean &9899 (the BMI does not cross a page).

## Bytes
| | p17 | 01-new | |
|---|---|---|---|
| game bank | 16,279 (73 free) | 16,309 (43 free) | +30: write-back 7, seven JSRs to stubs 7, two in-line marks 10, reserve's test 7, convert_to_coronium_boulder -1 |
| game bank, VWM=1 | | 16,321 (31 free) | |
| main memory (cold) | | | +81: marks 17, eight stubs 43, cold sites 21 (five JSRs, three JMPs for RTSs) |

## Marked sites: 21
Calls of the marks and stubs, from the listing:
| at | in | how |
|---|---|---|
| &0B73 | L0CD8 (cold) | `JSR p_wb_mark` |
| &11AB | set_object_x_y_tx_ty_to_square_x_y (cold) | `JMP p_wb_mark_y` |
| &11B8 | get_object_x_y_to_tx_ty (cold) | `JMP p_wb_mark` |
| &1885 | handle_background_object_from_data (cold) | `JMP p_wb_mark_y` |
| &18F2 | explode_without_sound (cold) | `JSR p_wb_mark` |
| &1F24 | no_red_drop2 (cold) | `JSR p_wb_mark` |
| &1F8D | L49A3, handle_switch (cold) | `JSR p_wb_mark` |
| &218F | o_b16 (cold) | `JSR p_wb_mark_y` |
| &9B0C-&9B10 | reserve_object_in_this_slot | in line: `CPY current_object : BNE p_rsv_n : STA p_wb_j+1` (A = 0) |
| &A9D8 | convert_object_to_another | `JSR p_wbs_type` |
| &A9F2-&A9F4 | convert_object_keeping_palette | in line: `LDA #0 : STA p_wb_j+1` |
| &B00B | L3AE1 | `JSR p_wbs_tx` |
| &B2BC | store_square_x_y_in_tx_ty | `JSR p_wbs_ty` |
| &B38F | L3EC4 | `JSR p_wbs_tx_y` |
| &B51F | L407E | `JSR p_wbs_dp_y` |
| &B72D | convert_to_coronium_boulder | `JMP p_wbs_type_y` (was STA : RTS) |
| &B7BC | teleport_away | `JSR p_wbs_ty` |
| &B8C5 | L4A70 | `JSR p_wbs_dp` |
| &B9A3 | L4B7F | `JSR p_wbs_type` |
| &BAA2-&BAA4 | L4D3B, handle_door | in line: `LDY #0 : STY p_wb_j+1` |
| &BC42 | handle_explosion (explosion_loop_y's tail) | `JSR p_wbd_dp` |
8 cold, 13 hot. (convert_to_coronium_boulder is marked here; my earlier note argued it need not be. Marked is the safe choice and a byte shorter. Proposal 07 then needs another six-byte routine, or this one left unmarked.)

## Every store to the five zero-page bytes and to the five tables (44 instructions)
| at | label | instruction | writes | covered by |
|---|---|---|---|---|
| &0B6C | L0CD8 | `STA &14` | this_object_tx | marked: `JSR p_wb_mark` after the ty store (cold, in line) |
| &0B71 | L0CD8 | `STA &16` | this_object_ty | marked: `JSR p_wb_mark` after the ty store (cold, in line) |
| &11A0 | set_object_x_y_tx_ty_to_square_x_y | `STA &84A3,Y` | object_stack_tx,Y | marked if Y = current_object: `JMP p_wb_mark_y` in place of the RTS |
| &11A8 | set_object_x_y_tx_ty_to_square_x_y | `STA &84C3,Y` | object_stack_ty,Y | marked if Y = current_object: `JMP p_wb_mark_y` in place of the RTS |
| &11B1 | get_object_x_y_to_tx_ty | `STA &14` | this_object_tx | marked: `JMP p_wb_mark` in place of the RTS |
| &11B6 | get_object_x_y_to_tx_ty | `STA &16` | this_object_ty | marked: `JMP p_wb_mark` in place of the RTS |
| &11CC | p_wbs_type | `STA &41` | this_object_type | the stub: its `JMP p_wb_mark` follows |
| &11D1 | p_wbs_dp | `STA &3D` | this_object_data_pointer | the stub: its `JMP p_wb_mark` follows |
| &11D6 | p_wbd_dp | `DEC &3D` | this_object_data_pointer | the stub: its `JMP p_wb_mark` follows |
| &11DB | p_wbs_tx | `STA &14` | this_object_tx | the stub: its `JMP p_wb_mark` follows |
| &11E0 | p_wbs_ty | `STA &16` | this_object_ty | the stub: its `JMP p_wb_mark` follows |
| &11E5 | p_wbs_type_y | `STA &83ED,Y` | object_stack_type,Y | the stub: its `JMP p_wb_mark_y` follows |
| &11EB | p_wbs_dp_y | `STA &84F3,Y` | object_stack_data_pointer,Y | the stub: its `JMP p_wb_mark_y` follows |
| &11F1 | p_wbs_tx_y | `STA &84A3,Y` | object_stack_tx,Y | the stub: its `JMP p_wb_mark_y` follows |
| &1882 | handle_background_object_from_data | `STA &83ED,Y` | object_stack_type,Y | marked if Y = current_object: `JMP p_wb_mark_y` in place of the RTS |
| &18EC | explode_without_sound | `STA &3D` | this_object_data_pointer | marked: `JSR p_wb_mark` after the type store (cold, in line) |
| &18F0 | explode_without_sound | `STA &41` | this_object_type | marked: `JSR p_wb_mark` after the type store (cold, in line) |
| &1F22 | no_red_drop2 | `STA &75` | this_object_sprite | marked: `JSR p_wb_mark` (cold, in line) |
| &1F8B | L49A3 | `ROR &14` | this_object_tx | marked: `JSR p_wb_mark` (cold, in line; N kept for the BPL) |
| &2186 | o_b16 | `STA &84A3,Y` | object_stack_tx,Y | marked if Y = current_object: `JSR p_wb_mark_y` after the ty store |
| &218C | o_b16 | `STA &84C3,Y` | object_stack_ty,Y | marked if Y = current_object: `JSR p_wb_mark_y` after the ty store |
| &9322 | process_object | `STA &75` | this_object_sprite | the load itself (makes the invariant true) |
| &9330 | process_object | `STA &41` | this_object_type | the load itself (makes the invariant true) |
| &9335 | process_object | `STA &3D` | this_object_data_pointer | the load itself (makes the invariant true) |
| &9345 | process_object | `STA &14` | this_object_tx | the load itself (makes the invariant true) |
| &934F | process_object | `STA &16` | this_object_ty | the load itself (makes the invariant true) |
| &987D | p_wb_grp | `STA &83FD,X` | object_stack_sprite,X | the write-back's group itself |
| &9882 | p_wb_grp | `STA &83ED,X` | object_stack_type,X | the write-back's group itself |
| &9887 | p_wb_grp | `STA &84F3,X` | object_stack_data_pointer,X | the write-back's group itself |
| &988C | p_wb_grp | `STA &84A3,X` | object_stack_tx,X | the write-back's group itself |
| &9891 | p_wb_grp | `STA &84C3,X` | object_stack_ty,X | the write-back's group itself |
| &9AF9 | reserve_object_in_this_slot | `STA &83FD,Y` | object_stack_sprite,Y | marked if Y = current_object: the in-line `CPY current_object : BNE : STA p_wb_j+1` seven instructions on (straight line; at &9B0C) |
| &9B13 | p_rsv_n | `STA &84F3,Y` | object_stack_data_pointer,Y | reserve_object_in_this_slot again: the same in-line test, just before (straight line from the routine's top) |
| &9B23 | p_rsv_n | `STA &83ED,Y` | object_stack_type,Y | reserve_object_in_this_slot again: the same in-line test, just before (straight line from the routine's top) |
| &A9EF | convert_object_keeping_palette | `STA &75` | this_object_sprite | marked in line: `LDA #0 : STA p_wb_j+1` |
| &B2B8 | store_square_x_y_in_tx_ty | `STA &14` | this_object_tx | marked: the `JSR p_wbs_ty` two instructions on (straight line; at &B2BC) |
| &B382 | L3EC4 | `STA &84C3,Y` | object_stack_ty,Y | marked if Y = current_object: the `JSR p_wbs_tx_y` at &B38F (straight line) |
| &BAA0 | L4D3B | `STA &14` | this_object_tx | marked in line: `LDY #0 : STY p_wb_j+1` |
| &5DAA | ld_r3 | `STA &75` | this_object_sprite | the loader (main/loader.6502), before the game runs: its own use of &75 |
| &5DBE | ld_r3 | `STA &75` | this_object_sprite | the loader (main/loader.6502), before the game runs: its own use of &75 |
| &5E10 | ld_axmv | `STX &75` | this_object_sprite | the loader (main/loader.6502), before the game runs: its own use of &75 |
| &5E29 | ld_page0 | `STX &75` | this_object_sprite | the loader (main/loader.6502), before the game runs: its own use of &75 |
| &5E41 | ld_m1 | `INC &75` | this_object_sprite | the loader (main/loader.6502), before the game runs: its own use of &75 |
| &1DDE | sv_ov | `STA &75` | this_object_sprite | the Supervisor (main/super.6502, F1/F2/F6: the option's number for *RUN SV): a separate program, the game is not running |

No other instruction in the listing writes &14, &16, &3D, &41 or &75 directly, and none uses the &00xx absolute form.

## Indexed zero-page stores (47 instructions): none can reach the five
By base and the index's range (read from the source at each):
- `&F5,X` (snd_w1), `&E9,X` (ld_sn), `&70,X` and `&00,X` (af_zz, ld_z: the loader and the BREAK intercept, not the game loop).
- `&87,X` `&8B,X` `&B4,X` `&95,X` `&80,X` `&A0,X` `&BA,X` `&57,X` `&58,X` `&7C-&7F,X`: bases above &75 with X small (0, 2, 4), or X = 0..3.
- `&4F,X` `&53,X` `&4B,X` `&43,X`: X = 0 or 2 (the axis; at L4D3B X = this_object_ty, the door's axis 0 or 2; at p_tp_* X = 0..3). &75 would need X = &22 or more.
- `&37,X` (L42DB): X = timer_2 AND 2. `&40,X` (L3AB2, p_sx_4F85): X = 2, 0 or A AND 2. &3D / &41 would need X = 6 / 10 or 1.
- `&00,X` at done_strip_plotting: X = strip_axis, &95 or &97.
**Not sure of:** these ranges are from reading each site, not from a run.

## Indirect stores (3): `(&77),Y` in the loader, `(&84),Y` and `(&86),Y` in the save code (sv_d3, sv_bput): not the game loop.

## Indexed stores with a base below one of the five tables (the "near" lines of `audit01.out`)
They reach a group table only with an index of 16 or more on a sixteen-entry table (the table before each of the five is type -> sprite, target -> tx, energy -> ty, timer -> data_pointer; before type are the weapon and state tables, indexed by weapon 0-5 or range 0-3), or are the `-&F0,Y` forms with Y = &F0 + slot (vel_x, vel_y at no_bigger; supporting at L2B1A is plain since proposal 02). The seventeen- and eighteen-long tables (x_low, x, y_low, y: slots 16 and 17) do not precede any of the five.
**Not sure of:** that no store indexes a sixteen-entry table with 16 or more; I have no run that checks it. The original has the same layout, so such a store would be the original's bug too, and the write-back would then differ from p17 only if it hit the current object's row of a group table.

## The glue and the other banks (item 4)
Read as text (comments stripped, every statement on a line): min/gfx, part, redraw, vwe, gfxc, wpub, memo, snd, sndc, sndg, sndl, sndz, low, low2, lowfx, lowsd, uilow, uilow2, defs; pf/ipc; sp/pl, vw, plot, po, dx; build/sp/gzp.6502 (26 files).
- **No store to this_object_type, _data_pointer, _tx, _ty or _sprite by name, and none to &41, &3D, &14, &16, &75 by number.** build/sp/gzp.6502 gives the sprite bank only this_object_sprite of the five (= &75, as the source); spr/pl.6502 and hot/plot.6502 read it (LDY).
- The sprite bank's indexed zero-page stores are all in spr/pl.6502: `this_sprite_width-2,X` (&49 + X), `this_sprite_height-2,X` (&4B + X), `this_object_y_low-2,X` (&4F + X), `this_object_y-2,X` (&53 + X), with X = 0..3: at most &56. The `this_sprite_a/b/flipping_flags-2,X` stores are to `pz`, sixteen bytes in the bank (spr/pl.6502 line 23), not zero page. hot/dx.6502's `D_c,X` and game/part.6502's `PQ_Q+15,X` are main-memory tables.
- The min glue that is in the listing is covered by the listing audit above as well (only the loader and the Supervisor write &75, outside the game).
- Every other sp/*.6502 and pf/*.6502 was then grepped for the same direct stores (by name and by number): none.

## What the listing audit does not prove
- That the walk "straight line to the mark" is the only way through each covered store: I checked each by eye in the source (no label that is a branch target between a store and its mark, except `p_rsv_n`, which is after the test, and `.L3AFC` / `.L3E0D` / `.L3EE2`, which follow the stubs' JSRs).
- The dynamic claims in 01-write-back-group.md (X at the write-back is current_object; current_object is written only at p_found, po_end, L2619): unchanged by this build (`STX &AA` / `STY &AA` appear at those three places only in the listing).
- Timing: nothing was run on the emulator. `test_wb.py` still passes on the fragment text (the labels there are wb_*, here p_wb_*).
