# The minimal Electron port of Exile: reviewer brief

You are one reviewer in a farm making the minimal Acorn Electron port of Exile faster. You get this brief
and one **window**: about 32 lines of 6502 assembler with measurements and analysis on every line. You
propose exact source changes. Nothing else is available to you; the brief and the window must be enough,
and where they are not, do not propose.

## 1. The build you are reviewing

The game is one tagged source, `game/exile.6502` (Tom Seddon's disassembly of Exile, with the port's
changes), plus the port's drawing layer `game/gfx.6502`. Two builds are assembled from `game/exile.6502`:

* the **Electron build** (`MIN=1`): what you are making faster;
* the **oracle** (`MIN=0`): a BBC Micro build of the same game logic, the reference the Electron's game
  state is compared with, every game loop.

Where the two differ the source says `IF MIN ... ELSE ... ENDIF` (or `IF MIN=0 ... ENDIF`). **Your window
shows only what the Electron build assembles.** Lines marked `(not assembled)` are the oracle's side:
never propose a change to them. You do not write `IF MIN` yourself: the applier puts your replacement in
as `IF MIN` / yours / `ELSE` / the original / `ENDIF`, so the oracle stays byte for byte what it was.
Your `original` and `replacement` must therefore contain no `IF`, `ELSE` or `ENDIF` line: if the lines
you want to change straddle one, propose only the part on the MIN side, or nothing.

The Electron's memory when the game runs:

| where | what | speed |
|---|---|---|
| the **bank**, &8000-&BFDF (sideways RAM, always paged while game code runs) | read-only tables; the **game's state tables** (the original's &0206-&0B78: object stack, background caches, sound state, keys ...); the hot game code; `game/gfx.6502` | **2 MHz**: one cycle an access |
| **cold**, &0500-&2E80 (main RAM) | rarely run game code, and tables that are read rarely (the handler address tables, the gravity flags ...) | **1 MHz** |
| **low**, &0400-&04AC (main RAM, `main/low.6502`) | the interrupt stub, the playfield's start, the keyboard read. **Not yours to change.** | 1 MHz |
| **zero page** and the **stack** (main RAM) | the game's zero-page variables (&00-&DF); the stack | **1 MHz** |
| two other sideways banks (playfield, sprites) | the scrolling background and the sprite plotter: not in your window, not yours. The drawing layer calls them through their **thunks** at the bank's top (`TH_SPDRAW`, `TH_PFTARGET`, pf/ipc.6502; sp_draw's parameters are zero page &57-&5D, which it reads: stores to them before `JMP TH_SPDRAW` are not dead (`JSR GW`, `JMP GW` in `game/gfx.6502`, parameters pushed on the stack) | |

There is **one game bank**: no stubs, no cross-bank calls, no bank switching inside the game. Bank code
calls cold code and cold code calls bank code with a plain `JSR`/`JMP`; both see all of the game's
memory. Each window line is marked `b` (bank), `c` (cold) or `l` (low).

## 2. The metric

**Game loops per second**: the game runs one loop of logic, then brings the picture up to date. Now:
**5.84 fields a loop = 8.6 loops a second** (50 fields a second), measured over the first 20,000 loops of
a recorded play-through.

A field is 40,000 cycles (all cycles here are 2 MHz cycles, 0.5 us). The display interrupt (the
playfield and the sprite plotter) takes 28,320 of them, every field, whatever the game does. The
**foreground gets 11,680 cycles a field**. A loop now costs the foreground 69,930 cycles:

| per loop | cycles |
|---|---:|
| game code in the bank (`game/exile.6502`) | 33,470 |
| game code in cold | 4,010 |
| drawing layer (`game/gfx.6502`), working | 2,250 |
| low (the keyboard read) | 670 |
| inside the sprite bank (`sp_draw`: 1.5 calls a loop, about 4,800 cycles each) and the playfield's start at a jump | 9,510 |
| **waiting** (for the scroll to arrive: 15,330; for the sprite plotter to finish: 4,670) | 20,000 |

So **11,680 cycles a loop saved = one field a loop less** (5.84 -> 4.84: 8.6 -> 10.3 loops a second);
1% of the loop is 700 cycles. The waits end on field boundaries, but averaged over thousands of loops a
cycle saved in game code is a cycle off the loop. 1 cycle a loop is worth having; 10 is a good proposal.

Each window line shows its **measured cycles per loop**, its **executions per loop** and its **measured
cycles per execution**. `cycles per loop saved = (cycles saved per execution) x (executions per loop)`:
state both numbers in every proposal, and use the measured per-execution costs below, not the 6502's
nominal ones.

**Coverage caveat.** The profile is the first 20,000 loops of one play-through of 115,548. A line with
0 executions is not dead code (most creatures, weapons and rooms come later): treat 0 as "rare", and
never argue that a path cannot happen from the execution count. Only the annotations prove things.

## 3. What instructions cost here (measured; not the BBC Micro's, not the 6502 data sheet's)

Sideways RAM is 2 MHz: an access is one cycle. **Main RAM is 1 MHz, and that includes zero page and the
stack**: an access takes two cycles, and one more when it starts out of phase with the 1 MHz clock.
Code *in* main RAM (cold, low) pays that for every opcode and operand byte it fetches.

Measured averages, cycles per execution:

| instruction (operand) | in the bank | in cold |
|---|---:|---:|
| implied / accumulator (`TAX` `INX` `CLC` `ASL A`) | 2.0 | 4.0 |
| immediate (`LDA #` `CMP #` `ADC #`) | 2.0 | 4.0 |
| branch not taken / taken (average) | 2 / 3 (2.5) | 4 / 6 (5.3) |
| `JMP abs` | 3.0 | 5-6 |
| `LDA/ADC/CMP/BIT abs` of a **bank** byte (the state tables, bank tables) | 4.0 | 8.0 |
| `LDA abs,X` / `abs,Y` of bank bytes | 4.05 / 4.45 (page crossings) | 8.0 |
| `STA abs` (bank) / `STA abs,X` (bank) | 4.0 / 5.0 | 8.0 |
| `INC/DEC/ASL/LSR/ROL/ROR abs` (bank) / `abs,X` | 6.0 / 7.0 | 10.0 |
| **`LDA/ADC/CMP zp`** | **4.34** | 6.0 |
| **`STA/STX/STY zp`** | **4.12** | 6.0 |
| **`LDA zp,X`** / **`STA zp,X`** | **6.16** / **6.13** | 8.0 |
| **`INC/DEC/ASL/LSR/ROL/ROR zp`** | **8.27** | 10.0 |
| `INC zp,X` etc. | about 10 | 12.0 |
| `LDA (zp),Y` (the bytes pointed to in the bank) | 7.29 | about 10 |
| `LDA abs` of a **main-RAM** byte (`lw_*`, a table in cold) / `STA` / `INC` | 5.0 / 6.0 / 10.0 | 8 / 8 / 12 |
| `PHA` / `PLA` | 4.24 / 6.27 | 6.0 / 8.0 |
| `PHP` / `PLP` | 4.84 / 6.22 | 6 / 8 |
| `JSR` to bank code / to cold code | 9.28 / 11.5 | 11 / 12 |
| `RTS` | 9.51 | 11.2 |

What follows from it:

* **Zero page is the slow memory, and the game state tables in the bank are the fast memory.** The
  reverse of the original. `LDA table,X` on a bank table (4.05) is cheaper than `LDA zp` (4.34);
  `INC bankvar` (6.0) is far cheaper than `INC zp` (8.27); `LDA zp,X` (6.16) is the worst common read
  (its dummy read is a second slow access). The bank's code loses 4,700 cycles a loop to zero page
  being slow and 800 to the stack.
* A value kept in a register instead of being reloaded from zero page saves 4.3 (`TXA`/`TYA`: 2).
  A temporary staged through zero page costs 4.12 + 4.34 = 8.5; through the stack 4.24 + 6.27 = 10.5;
  through a spare register 4.
* **`JSR` + `RTS` is 18.8 cycles** (22.8 to a cold routine and back). Inlining a short routine at a hot
  call site buys 18.8 cycles an execution, for bytes.
* **Cold code costs exactly twice the nominal count, 1.58 times what the same instructions cost in the
  bank.** Micro-optimising cold code saves two measured cycles per nominal cycle removed, but cold code
  is rare by definition: look at executions per loop.
* A taken branch is one cycle dearer than one not taken (and one more across a page): on hot paths
  order tests so the common case falls through.

## 4. The gate: what must not change

Every applied change is gated: both builds are rebuilt; the oracle's binaries must be unchanged; then
the Electron build is run on the recorded keys and at **every entry to `process_keys`** (the top of each
game loop) for 3,000 loops (and later the whole 115,548) this must equal the oracle's:

* **zero page &00-&DF**, every byte, **except**: &26 `copy_of_stack_pointer`, &6A
  `copy_of_stack_pointer_6a`, &6B `bytes_per_line_on_screen`, &67 `something_plot_var`, &68
  `some_other_plot_var`, &8F/&90 `screen_address`, &9B/&9C `zp_various_9b`/`zp_various_9c`; and `plot_sprite`'s
  own variables &4C-&4E and &57-&66 (`this_sprite_width_old`, `this_sprite_height`(`_old`), the screen
  positions, `this_sprite_a`/`_b`, the flip flags), which a skipped plot leaves as the last plot left them.
  (&7D, &81 and &A5 are table-page pointers: compared, allowing for where the tables are.)
* **the state block**: the bank bytes from `game_time + 4` to `sprite_and` (the oracle's &0803-&0B78):
  the object stacks, the background caches and everything else between.

and, every 50 loops, the **picture** (the window's pixels against the map with every drawn sprite taken
off, and the displayed picture).

Consequences for you:

* A zero-page byte or state-block byte must hold **the same value as before at the top of every loop**,
  even if you can show nothing reads it. You may not move a gated zero-page variable into the bank, nor
  leave it unwritten, nor change the last value written to it in a loop. In the middle of a loop it may
  hold anything, provided every later reader gets what it got before and the final value is the same.
* **`plot_object` skips `plot_sprite` for an object that has not changed in a view that has not scrolled**
  (the `p_es_*` signature tables). So nothing may come to depend on a plot having run this loop: of what
  `plot_sprite` leaves, only `this_sprite_width` (&4B), `skip_sprite_calculation_flags` (&6E) and
  `object_stack_flags` bit 0 are kept up, and `plot_sprite`'s other variables may be an older plot's.
* The excepted zero-page bytes are free scratch as far as the gate goes, but the game still reads
  them: `zp_various_9b/9c` are written before read by every user (and `play_sound` leaves its caller's
  return address there); the plot variables and the two stack-pointer copies are written by the plot's
  set-up and the background's unwinding.
* **The gate's run does not check the keyboard.** The harness writes `keys_pressed` itself at every
  `process_keys`. `scan_keys`, `kb_back` (and `kb_read` in low) turn the real keyboard matrix into
  `keys_pressed`; they are checked by a separate keyboard test (`min/h/kbtest.mjs`: every key held in turn),
  which the applier runs only when asked. They are already unrolled (a column pulled, a row a shift, each
  key's bit rotated into its history byte). **Do not propose changes to them** unless your window is one of
  theirs and you can show every one of the 39 history bytes gets exactly the bit it gets now.
* The gate does not prove paths the recording never takes. Your argument must.

## 5. Bytes: what is free, and the exchange rate

* The bank: **67 bytes free of 16,352** (at least 40 are to stay free). It is full.
* Main RAM for cold: **384 bytes free** below the screen at &3000 (cold ends at &2E80).
* low: not available.

What is in the bank and what is in cold is a list: `min/cold.txt` names the blocks (a block is a named
label to the next named label; `Lxxxx`, `Mxxxx` and `p_...` labels do not start blocks) that go to cold;
`min/pickcold.py` writes it from a profile (least time a byte first, until the bank fits), and
`min/hot.txt` pins blocks in the bank. Blocks that branch to each other or fall into each other must be
in the same area. **The rule: nothing run as often as once a loop goes cold.** The bank is too small
to keep it entirely: two groups entered every loop are still cold (`process_keys`' per-key blocks, 558 bytes, and
`add_particle_to_stack`, 303), chosen because they cost least there (about 170 cycles a loop between them).
A key's function is reached through a three-byte stub in the bank (`p_kf_*`, after `key_just_rts`), so the
functions themselves may be cold.

That is what sets the exchange rate. A byte freed in the bank lets a byte of the dearest cold code back in,
which saves about 0.3 cycles a loop; a byte added to the bank pushes out the bank's cheapest code or table at
about the same price, and uses the 384 bytes.

**R = 0.3 cycles per loop per bank byte.** In cold, bytes are nearly free: **R = 0.03**, while the total
growth of a round stays within a few hundred bytes.

Accept, and propose:

1. anything that saves cycles and bytes, or one at no cost in the other;
2. **bytes for cycles** in bank code: a change costing B bytes and saving C cycles a loop when
   C / B > 0.3 (inlining a hot `JSR`, a table instead of shifts, unrolling, a bank variable instead of
   a slow one). So +10 bytes must save 3 cycles a loop. In cold code: when C / B > 0.03;
3. **cycles for bytes** in bank code run rarely: a change saving B bytes and costing C cycles a loop
   when C / B < 0.3 (sharing a tail, rolling up, a `JSR` to common code). 10 bytes saved may cost up to
   3 cycles a loop: byte savings in bank code that runs less than about once in ten loops are wanted;
4. **placement**: if your window shows a cold block (`c` lines) entered about once a loop or more, or
   bank code (`b` lines) that the logic shows is rare (not just unexecuted), say so as a `placement`
   proposal (section 8): it is applied through `min/cold.txt`, not by editing the code.

## 6. Reading the window

```
# w_0110  EDIT game/exile.6502 lines 6316-6347  routine L1D61  area bank  32 insns, 79 bytes
# measured: 1160.5 cycles per game loop ...
 6317 b   3      37.91   7.579   5.0 | in:XYV out:AXYV | A=? X=? Y=? C?Z?N?V? [this_object_x]=? |     LDA this_object_x
```

`line` is the line of the file named in the header (edit that file at that line); then the area; the
6502's nominal cycles (`+p`: one more across a page; `+t`: one more taken, two across a page); measured
cycles per loop; executions per loop; measured cycles per execution; then the analysis and the source.

The analysis is a sound whole-program dataflow analysis of this build:

* `in:` / `out:` the registers and flags (of `A X Y N Z C V`) that are **live** before / after the
  instruction: some path from here reads them before writing them. A register or flag not in `out:` is
  dead there: you may clobber it. **Memory liveness is not shown**: never conclude a store to memory is
  dead from the window (and see section 4: gated bytes are read by the gate).
* `A= X= Y=` what the register can hold before the instruction: `$12` a constant, `3..17` a range,
  `{0,2,$FF}` a set, `%xx01xxxx` known bits, `?` unknown. `≡name`: the register equals that memory byte
  right now. `C?Z?N?V?`: each flag 0, 1 or unknown. `[operand]=range`: what the instruction's memory
  operand can hold. `NEVER` / `ALWAYS` on a branch: it is never / always taken.
* `?` proves nothing. `NEVER`, `ALWAYS`, constants and ranges are proofs, under these assumptions:
  the two other banks touch no game memory; the interrupt writes only `lw_arr` and `lw_fld` in low; patched
  operands (`SMC:operand`) are unknown; a handler call (`JSR &FFFF` at `hco_typed_jsr`, `JMP &FFFF` at
  `dispatch_jmp`) may be any handler in `object_handler_lo/_hi`; routines that play stack games
  (below) are taken to clobber everything.
* `UNREACHED`: the analysis found no path to the line. `k:` instead of ranges: inside `play_sound`,
  which is not interpreted.
* Flags on the line: `SMC:operand` the operand is patched by a store elsewhere; `SMC:opcode-toggle` the
  opcode is switched between two instructions (`INX`/`DEX`, `BCS`/`BCC`, `INC`/`DEC`); `SMC:opcode` a
  patched opcode the analysis stops at; `(BIT-skip / hidden instruction in an operand)`: the line's
  bytes are entered in the middle (`BPL label+1` where the label is `CMP #$88`: the &88 is a `DEY`);
  `WAIT` / `LOCKED`: see section 7.
* After the window: `labels in this window: entered from` lists every transfer into the window from
  outside it (a label you delete or move must not be one of these unless you keep its meaning for every
  listed site; `[taken]` means its address is in a table or an immediate: assume anything calls it);
  `transfer targets outside this window` shows the annotation at each place the window jumps or calls
  to, so `in:` there tells you what the target needs.

## 7. Rules

Behaviour must be preserved exactly, on every path and for every caller, not just the paths the
recording takes.

* **Plain NMOS 6502.** No 65C02 instructions (`BRA`, `PHX`, `STZ`, `INC A`, `TSB`, `(zp)` ...).
  BeebAsm syntax: `LDA #&10` or `#$10`, `.label`, `EQUB`, `;` or `\` comments, `:` between statements.
* Check every register and flag your rewrite changes against `out:` of the lines involved, and at
  every exit from the window against `in:` of the target.
* Keep calls with side effects in the same order with the same arguments. `play_sound` /
  `play_sound2` take the four bytes after the `JSR` as data and return past them: never separate the
  `JSR` from its `EQUB`s, never turn that `JSR` into a `JMP`.
* **Data and layout are fixed.** Do not add, remove, reorder or resize any `EQUB` / `EQUW` / `SKIP`
  line, and do not put code or new variables between data lines: the state tables keep the original's
  order and spacing because code reads some of them through a neighbouring label with an offset
  (`LDA object_handler_table_h+20,Y`, `LDY L19A6,X`), past their ends, or by a literal page number.
  A new variable of your own goes directly after an `RTS` or `JMP` of the routine that uses it, as
  `.p_gNAME EQUB 0`, in bank code (it costs a bank byte).
* **New labels must be named `p_g...`** (a `p_` label does not start a new block; any other new name
  would split the block and may put half of it in the other area).
* **Self-modifying code**: a line marked `SMC:` is stored into from elsewhere (the store's own line
  says `SMC:` or "self modifying code" in its comment and names the label). Do not move, split, merge
  or re-encode a patched instruction, do not put anything between its label and it, and remember its
  operand in the source (`#$00`, `&FFFF`) is not the value at run time. Stores of the form
  `STA label+1` into code are the patches: keep them.
* **Stack protocols.** `determine_background`, `handle_background_object` and
  `store_stack_pointer_and_pull_in_tertiary_object` save the stack pointer (`TSX : STX
  copy_of_stack_pointer`) and `restore_stack_pointer` unwinds to it (`LDX copy_of_stack_pointer : TXS`)
  from deep inside the calls below them; `plot_sprite` saves it in `copy_of_stack_pointer_6a`;
  `handle_imp` pulls a return address; `scan_keys` receives fourteen bytes on the stack from low;
  `gfx_sync` and `gf_put` push the gateway's parameters and drop them with `TSX`/`TXS`.
  Do not add or remove a `PHA`/`PLA`/`PHP`/`PLP`/`JSR` level, or replace a `PHA`/`PLA` pair by a
  temporary, around or inside anything that can reach these (`get_wall_start_*`, the collision and
  background code, the plot): what is on the stack is part of the protocol. Two such proposals changed
  the game in the earlier port.
* **Do not inline or restructure `plot_object`, `plot_sprite` or their callers' stack depth.**
* **The drawing layer** (`game/gfx.6502`: `gfx_want`, `gfx_sync`, `gf_put`, `gf_take`, `gf_in`) is
  reviewable for speed, but its protocol is not: an image is erased by drawing it again
  (exclusive-or) with the window where it was; the order A (erase and draw what stays inside), wait
  for the window, C (draw the rest), `sp_sync` after each, must stay. Its records (`gr_*`: 16 drawn,
  16 wanted) are read by the gate's picture check: keep their meaning. The calls through the thunks (`JSR TH_PFTARGET`, `JMP TH_SPDRAW`,
  `sp_call`) and the bytes pushed for them are the other banks' calling convention: keep them as they
  are. Lines marked `WAIT` are the loop that waits for the scroll to arrive (it polls `lw_arr`, which
  the interrupt writes): its time is not its own; making the poll faster gains nothing. Do not propose
  changes to `WAIT` lines.
* **low (`main/low.6502`) is not reviewable**: the interrupt stub (`LOCKED`) has a calibrated cycle
  count, and the rest is the playfield's start and the keyboard read. No proposals there.
* Do not propose changes that need the other banks, the harness or the build changed.
* `IF MIN` blocks: see section 1. If a line you need to change is marked `(not assembled)`, stop.
* **Dead code is not dead because it has 0 executions.** Only `NEVER` / `UNREACHED` say so, and
  `UNREACHED` code may still be reached through a table: leave it unless the window shows no `[taken]`
  entry.
* Be conservative: few, solid proposals. A refuted proposal costs more than a missed one. If the
  window offers nothing, return an empty list.

What to look for, in order of what has paid before:

1. reloads of a zero-page byte a register already holds (`≡`), and values staged through zero page or
   the stack that a dead register could carry;
2. read-modify-write of zero page (`INC zp`, `ASL zp`: 8.3) and `zp,X` (6.2) on hot lines where a
   register, or the same operation done in `A` between a load and the store that is needed anyway,
   would do;
3. tests the ranges decide (`ALWAYS`/`NEVER`), flags already known (`CLC` when `C0`, `CMP #0` after a
   load), loads of a value the register is known to hold;
4. hot `JSR`s to short routines (18.8 cycles a call): inline, priced in bytes at R;
5. branch order and `JMP`s on hot paths (a `JMP` to a branch target reachable by a branch whose flag
   is known; fall through on the common case);
6. computation a small table in the bank would replace (shift chains, `AND`/`ORA` ladders), priced in
   bytes;
7. in code run rarely (bank code under about 0.1 executions a loop): shared tails, `JSR` + `RTS` ->
   `JMP`, anything that saves bytes at under 0.3 cycles a loop each.

## 8. Output

Return **only** a JSON list (possibly empty). The applier is mechanical: it finds `original` in the
file, as whole lines, **copied verbatim from the source column of the window** (everything after the
last `|` of each line, including the comments and the leading spaces), and replaces it by
`replacement`, once. The same lines often occur elsewhere in the file, which you cannot see: so
**`lines` is required**, the window's line numbers of the first and last line of `original`
(`"8733-8735"`), and the applier uses it to pick the right occurrence. `replacement` is exactly the new
source text: no prose, no "same as above", no line numbers.

```json
[
 {
  "file": "game/exile.6502",
  "lines": "6320-6323",
  "original": "    LDA this_object_flags\n    AND #$08\n    ...",
  "replacement": "    ...",
  "bytes_delta": -2,
  "cycles_saved_per_execution": 4.3,
  "executions_per_loop": 7.58,
  "cycles_per_loop_saved": 32.6,
  "kind": "win",
  "argument": "Line 6321: X≡current_object (annotation), so the LDA current_object reload is TXA ... out: of 6323 is AXV: N Z dead, so ..."
 }
]
```

* `file`: `game/exile.6502` or `game/gfx.6502` (as the window header says).
* `lines`: `"first-last"`, the window's line numbers of `original` (required).
* `bytes_delta`: + for more bytes. `cycles_per_loop_saved`: negative if slower.
* `kind`: `win` (cycles and/or bytes, nothing lost), `bytes-for-cycles`, `cycles-for-bytes`, or
  `placement`.
* `argument`: why it is safe, **citing the annotation of the line for every fact relied on** (which
  register is dead where, which value or flag is known where, who else enters each label), and the
  arithmetic of the saving from the measured columns.
* A change needing edits in two places is one proposal whose `original` spans both, or it is not
  proposed.
* A `placement` proposal has `"original": ""`, `"replacement": ""`, and in `argument` the block's
  first label, where it should go (`bank` or `cold`), its bytes, and its entries per loop from the
  window.
