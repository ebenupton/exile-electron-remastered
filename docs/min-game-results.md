# The minimal port's game side: results (2026-11-22)

Companion to `docs/minimal-port-plan.md` (the plan) and `docs/min-game-design.md` (the design and "As built").
This is where the game bank stands after the placement, skip, keyboard and review work, with the measurements
behind it. Everything here was measured with `min/grind/` (its README has the commands) on one set of banks:
`pf/PF.bin` md5 `7c78efdb...`, `sp/SP.bin` md5 `6f8a2563...` (installed 03:11 on 22 Nov, copies in
`build/min/grind/banks/`). Unit of time: 2 MHz cycles (0.5 us); a field is 40,000.

## Layout and sizes

| area | where | bytes | what |
|---|---|---:|---|
| common | bank &8000-&835D | 862 | `wall_base_y_lookup` (page-aligned) and the other read-only tables and leaf code first |
| entry | &835E | 3 | `JMP min_start` |
| tables and state | &8361-&93D1 | 4,209 | the original's &0206-&0B78 in its order; the gated state block is &895E-&8CD3 |
| hot code | &93D2-&BA93 | 9,922 | game code and the tables it reads often; `plot_object`'s signature tables (176 bytes); the key-function stubs (78) |
| drawing layer | &BA94-&BF9C | 1,289 | `min/gfx.6502`: the records (256), variables, `gfx_want`, `gfx_sync`, `gf_*` |
| **the bank** | &8000-&BF9C | **16,285 of 16,352** | **67 free**; &BFE0-&BFFF is the inter-bank area (the gateway's bytes) |
| low | &0400-&04AC | 173 | variables (11), the interrupt stub (44), `pf_start` (34), `kb_read` (84) |
| cold | &0500-&2E7F | 10,624 | 440 blocks: rarely run code, and tables read rarely; **384 free** below the screen at &3000 |

What is cold is `min/cold.txt`, chosen by `min/grind/place.py` from a whole-recording profile: every group of
blocks (blocks that branch or fall into each other move together) is priced for being cold, in cycles a loop
(code: its time times cold's slowdown less one, 0.58; a table: its direct accesses a loop times 1.3), and the
cheapest a byte go cold until the bank fits with room to spare. Tables whose address is taken, `key_just_rts`
with the key stubs, and `min/hot.txt`'s pins stay in the bank. Cold code costs exactly twice the 6502's nominal
count (every fetch is a 1 MHz access), 1.58 times what the same instructions cost in the bank.

The rule "nothing entered as often as once a loop is cold" is met as far as the bank's size allows. Still cold
and entered every loop: `process_keys`' unrolled per-key blocks (558 bytes) and the `add_particle_to_stack`
group (303 bytes, 15 cycles a loop of it actually run). By blocks entered at least 0.9 times a loop that is 521
bytes and 442 cycles a loop, from 1,074 bytes and 1,795 cycles at the start. Bringing `process_keys` in would
push out code of the same price a byte (about 0.3 cycles a loop a byte): no gain.

## Speed

Fields per game loop (50 fields a second), state identical to the oracle's in every loop of each run:

| | start (02:22 sources) | now |
|---|---:|---:|
| first 3,000 loops (the gate) | 5.52 | 5.17 |
| first 20,000 loops | 5.54 | 5.31 |
| whole recording, 115,570 loops | 4.81 (10.4 loops a second) | **4.51 (11.1 loops a second)** |

The interrupt (the playfield's frame, with the sprite kernels in its slots) takes 28,290 cycles of every field;
the foreground gets about 11,700. Foreground cycles per game loop, now:

| | first 20,000 loops | whole recording |
|---|---:|---:|
| game code in the bank (`min/exile.6502`) | 33,796 | 35,679 |
| game code in cold | 1,612 | 1,678 |
| drawing layer, working | 1,861 | 1,619 |
| low (the keyboard read; `pf_start` at jumps) | 265 | 265 |
| inside the sprite bank: `sp_draw` (1.5 calls a loop) | 7,225 | 4,598 |
| inside the playfield bank: `pf_init` at jumps (interrupts off), `pf_target` | 1,319 | 1,252 |
| **working** | **46,134** | **45,136** |
| waiting for the window to arrive | 13,598 | 6,786 |
| waiting for the sprite kernels (`sp_sync`) | 3,097 | 1,974 |
| **foreground, all** | **62,829** | **53,896** |

At the start the first 20,000 loops cost 65,667 (working 49,005). What changed it, in order (first 20,000
loops; working cycles a loop):

| step | working | fields a loop |
|---|---:|---:|
| start | 49,005 | 5.544 |
| hot/cold split by price; the handler table's mask | 48,465 | 5.499 |
| `plot_object` skips unchanged objects | 47,782 | 5.441 |
| keyboard path unrolled; key-function stubs | 46,556 | 5.341 |
| drawing-layer review round; final split | 46,134 | 5.306 |

Of the bank's game code, 4,700-5,000 cycles a loop are what zero page being 1 MHz costs (measured less nominal
on zero-page instructions), and 850 the stack.

## What the gate compares, and what it excepts

`min/grind/gate.sh N` (README there): both builds from a private copy of the sources; the oracle's binaries must
be those of `min/grind/oracle.md5`; the oracle's first 300 loops must have trace md5
`8933636da00d3bebad8efc6400885b22`; then `min/h/elkrun.mjs`: at every entry to `process_keys`, zero page &00-&DF
and the state block (the oracle's &0803-&0B78) equal to the oracle's trace, and every 50 loops the picture
(against the map, and as displayed). `KB=1` adds the keyboard test. The final state passes all of it over the
whole recording (2,312 pictures).

Not compared in zero page (`elkrun.mjs` IGN), and why each is safe:

| bytes | what | why |
|---|---|---|
| &26, &6A | `copy_of_stack_pointer`, `copy_of_stack_pointer_6a` | stack pointers (the oracle's calls go through bank stubs); only ever put back in S |
| &6B | `bytes_per_line_on_screen` | made from the stack pointer; read only by the plot's line loop, which is not here |
| &67, &68 | `something_plot_var`, `some_other_plot_var` | the line loop's; no line loop |
| &8F, &90 | `screen_address` | a screen pointer of the plot and the clears; written before read; nothing here writes the screen |
| &9B, &9C | `zp_various_9b/9c` | scratch; `play_sound` leaves its caller's return address there; written before read by every user |
| &4C-&4E, &57-&66 (19 bytes) | `plot_sprite`'s own variables | since `plot_object` skips plots: a skipped plot leaves the last plot's. No instruction outside the code reachable from `plot_sprite` reads any of them (`min/grind/zpcheck.py`, from the analyser's instruction records), except `gfx_want` reading &63, which runs only after a real plot. And a build that stores &A5 into all nineteen at every skip passes the whole recording, state and pictures: nothing reads them before `plot_sprite` writes them again |

Compared less a constant: &7D and &81 (`wall_base_y_lookup`'s page), &A5 (`map_data`'s page). `this_sprite_width`
(&4B), `skip_sprite_calculation_flags` (&6E) and `object_stack_flags` bit 0 are what the game reads of a plot;
the skip keeps them a slot and puts them back, and they are compared.

The gate's run cannot see the keyboard (the harness writes `keys_pressed`). `min/h/kbtest.mjs` does: the game
run with nothing writing `keys_pressed` but zeros before each `process_keys`, each of the 37 Electron keys the
game uses held in turn (9 and P each stand for two of the game's keys), 17 keys it does not use, 17 pairs and
triples including keys that share a column, and no key: `keys_pressed` read at the scan's end must show &80 in
exactly the right bytes. 73 tests, all right; a wrong entry in the key table makes it fail. It needs elkx's new
`key` command (`min/h/mkelkx.sh`).

## Layout hazards found, and how each is held

| hazard | found how | held by |
|---|---|---|
| `LDY L19A6,X` reads `funny_table_19a7` through the last label of the block before it (`some_background_calc_thing`) | a cold list that parted them diverged at loop 8 | `min/hot.txt` pins `some_background_calc_thing`; `min/grind/hazards.py` reports it |
| `object_handler_table_h` held `HI(handler - handlers_start)` in its low bits under the flags in bits 4-7: with the handler and `handlers_start` in different areas the difference spilt into the flags | a cold list that moved `handlers_start` alone diverged at loop 1,742; found by moving each changed group alone | fixed in the source: `handler_address_mask` (0 in the Electron build, 255 in the oracle) ANDed into every entry; the dispatch uses `object_handler_lo/_hi` |
| `function_table_h` keeps seven bits of a key function's high byte (`ORA #$80`): the function had to be in the bank | by reading it | the tables name three-byte stubs (`p_kf_*`, after `key_just_rts`, pinned); the functions may be cold |
| the state tables are read past their ends, through neighbours with offsets, and by page number | the earlier port | the `low` stream keeps the original's order; `min/layout.6502` asserts the distances; `wall_base_y_lookup` asserted page-aligned |
| `compare_wall_collision_angle_with_3962` reads past its tables into what was the original's code | the earlier port | `port_orig_3962_code`: those 221 bytes as a table (cold) |
| `plot_object`'s skip marks the slot's wanted record valid (`gr_v+16,X`) and relies on `gfx_sync` clearing only the valid flags | new with the skip | stated in `min/gfx.6502`'s reviewer addendum (`min/grind/BRIEF-gfx.md`) and at `plot_object`; a hook in gfx would be cleaner |
| other indexed reads whose index range, as the analyser sees it, reaches a neighbouring block (`weight_when_held,Y`, `throw_velocities,Y`, 0..7) | `hazards.py` | not pinned: the passing layouts already part them, so the index never gets that far in the recording; they are the first suspects if a new cold list diverges |
| the picture check reads the sprite bank's variables by `build/sp/symbols.txt` | every picture failed while that file was newer than the installed `sp/SP.bin` | gate with the installed image's symbols (`build/min/grind/banks/env.sh` freezes a set) |

## What was done to the game source (`min/exile.6502`, MIN side only; the oracle's binaries are unchanged)

* `plot_object`: the earlier port's `elk_stable` skip, widened: an object unchanged from last loop (seven
  fields), not teleporting, in a view not scrolling, whose slot's last plot had the same inputs (the `p_es_*`
  signature, with the skip flags at entry) does none of `plot_sprite`'s calculations; `narrow_clear_screen`
  clears the signatures at a view jump. 1.7 of 7.6 plots a loop are skipped in the first 20,000 loops (a third
  of the calls fail on scrolling, half of the rest on `y_low` changing).
* The keyboard: `kb_read` (low) is fourteen loads and pushes; `kb_back` pulls each column and shifts each row's
  bit straight into its key's history (no buffer, no tables). 1,945 -> 718 cycles a loop, +59 bank bytes, +25 in low.
* Key-function stubs, the handler table's mask (above); three small changes in the dry plot and five in
  `min/gfx.6502` from the review rounds (the target's arithmetic in registers, the empty-slot path of phase A,
  the wanted flags cleared by sixteen stores, `gf_put` calling the gateway itself, `gfx_want`'s flip bits).

## Not done

* **Waiting** is still 16,700 cycles a loop in the first 20,000 loops (8,760 over the whole recording): 13,600
  for the window to arrive after a scroll, 3,100 in `sp_sync`. It is more than any of the above saved. The game's
  logic for the next loop could run during it.
* `sp_draw` is about 4,800 cycles a call in the sprite bank's foreground entry (7,200 a loop early on).
* `process_keys` (558 bytes, every loop) and `add_particle_to_stack` are cold for want of room.
* Zero page: 4,700-5,000 cycles a loop of 1 MHz penalty in bank code, nearly all on gated bytes; moving any
  needs the harness to read them from the bank.
* `plot_object`'s own tests now cost 1,140 cycles a loop; their order has not been tuned, and the new code has
  had no real review (the reviewers' answers for its windows were immediate and empty).
* The review rounds covered the MIN-side code, the keyboard and the drawing layer only; the rest of the game
  code carries the earlier port's rounds, and the three hottest windows tried returned nothing.
* `game_time` is not counted; the disc's first stage has not run anywhere (as in the design notes).
* `build/min/elkx` itself has not been rebuilt with the `key` command (a private copy is
  `build/min/grind/elkx-kb`); `build/min/e` was left for the coordinator to rebuild.
