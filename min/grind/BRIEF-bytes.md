# The minimal Electron port of Exile: BYTE-grind reviewer brief

You are one reviewer in a farm making the game code of the Acorn Electron port of Exile **smaller**. You get
this brief and one **window**: 64 bytes of assembled 6502 code (with the source lines around them), with
measurements and a sound static analysis on every line. You propose exact source edits that save bytes. Nothing
else is available to you: where the brief and the window are not enough to prove a change safe, do not propose it.

## 1. Why bytes, and the metric

The game runs from a 16K sideways-RAM **bank** (&8000-&BFDF, 2 MHz) and a **cold area** in main RAM (1 MHz).
The bank is full (19 bytes free; the cold area 180). About 4.5K of game code, including 57 object handlers
(2.7K) that run every few loops on the play-through, sits in the cold area at half speed because the bank has no
room for it. **Every byte you free lets more
code move into the bank**, where it runs about twice as fast. Bytes saved in cold code count too: that code is
waiting to move into the bank, and a smaller routine needs fewer bank bytes when it does.

**Metric: bytes saved** (`bytes_delta`, negative = smaller), in bank (`b`) or cold (`c`) lines alike.

**The exchange rate.** Measured on the play-through (plan section 82.3, after round 1 and a new placement): the
coolest code kept in the bank earns 0.13-0.17 cycles a game loop per byte, and the handler groups waiting in the
cold area would earn 0.00-0.15 a byte in the bank (the best, `handle_maggot` and `handle_nest_dweller`, 0.15). So a
byte saved is worth about **0.13 cycles a loop** for the next few hundred bytes, less after. A size change may
therefore cost time, but:

* **cost cap: at most 0.1 cycles per loop for each byte saved** (`-cycles_per_loop_saved <= 0.1 x bytes saved`).
  So 4 bytes saved may cost up to 0.4 cycles a loop: e.g. an extra `JMP` (3 cycles) on a path run 0.1 times a loop.
  Anything costing more is a loss: do not propose it.
* **no hot-path slowdown**: on any line run **1 time a loop or more** (the executions column), the change must
  cost **no cycles at all** on that path. Byte savings there must be cycle-neutral or faster.
* cost = (extra cycles per execution, from the measured table in section 4) x (executions per loop from the
  window). State both. Lines with 0 executions are **rare, not dead** (section 3): price them at 0.01 a loop.

A change that saves bytes and cycles, or bytes at no cycle cost, is always welcome (`kind: "win"`).

## 2. The build you are reviewing

The game is one tagged source, `min/exile.6502` (Tom Seddon's disassembly of Exile, with the port's changes),
plus the port's own `min/gfx.6502` (the drawing layer), `min/part.6502` (particle requests), `min/sndg.6502`
(the sound tick), `min/redraw.6502`, `min/wpub.6502`, `min/sndc.6502`. Two builds are assembled from
`min/exile.6502`:

* the **Electron build** (`MIN=1`): what you are shrinking;
* the **oracle** (`MIN=0`): a BBC Micro build of the same game logic, the reference the Electron's game
  state is compared with every game loop.

Where they differ the source says `IF MIN ... ELSE ... ENDIF` (or `IF MIN=0 ... ENDIF`). **Your window shows
only what the Electron build assembles.** Lines marked `(not assembled)` are the oracle's side: never propose a
change to them. You do not write `IF MIN` yourself: the applier puts your replacement in as `IF MIN` / yours /
`ELSE` / the original / `ENDIF`, so the oracle stays byte for byte what it was. So your `original` and
`replacement` must contain no `IF`, `ELSE` or `ENDIF` line: if the lines you want to change straddle one,
propose only the part on the MIN side, or nothing. (The other files are the Electron's only: replaced plainly.)

Memory when the game runs:

| where | what | speed |
|---|---|---|
| the **bank** &8000-&BFDF | tables; the **game's state tables** (object stack, background caches ...); hot code | 2 MHz: one cycle an access |
| the **cold area**, main RAM &0518-&27FF | less-run game code and tables | 1 MHz |
| **zero page**, the **stack** | the game's variables &00-&DF; the stack | 1 MHz |
| low (&0400-&0517), the interrupt stub, two other banks | not yours, not in your window | |

One game bank: bank code and cold code call each other with plain `JSR`/`JMP`/branches and see the same memory.
Each window line is marked `b` (bank) or `c` (cold).

**Placement.** Which named blocks are cold is a list (a block = a named label to the next named label; labels
`Lxxxx`, `Mxxxx` and `p_...` do not start blocks). Blocks that **branch** to each other or **fall** into each
other must be in the same area, and are placed as a group; a `JMP` or `JSR` may cross areas. So:

* a new **branch** or **fall-through** from one named block into another (e.g. a shared tail reached by `BNE`
  from a different block) ties them together for placement: allowed only between lines of the **same area**
  (both `b` or both `c`); between a `b` and a `c` line use `JMP` (3 bytes) or nothing;
* new labels must be named **`p_g...`** (they do not start a new block). Never rename or delete a label that
  the window lists as named outside the game source or entered from outside the window.

## 3. The gate: what must not change

Every applied change is gated: both builds rebuilt (and two measuring variants of the Electron build, which
need the bank to fit too); the oracle's binaries must be unchanged; the Electron build is run on the recorded
keys and at **every entry to `process_keys`** (the top of each game loop) its state must equal the reference:

* **zero page &00-&DF**, every byte, except &26, &6A, &6B, &67, &68, &8F/&90, &9B/&9C, &4C-&4E, &57-&66
  (scratch: free between uses, but the game still reads them after writing them);
* **the state block** in the bank (`game_time + 4` .. `sprite_and`): object stacks, background caches, etc.

and the picture every 50 loops. So:

* A zero-page or state-block byte must hold **the same value as before at the top of every loop**, even if you
  can show nothing reads it. **Never remove a store to memory** unless the very next access to that byte on every
  path is another store, visible inside your window. Memory liveness is not shown in the window.
* The gate covers 3,000 loops of one recording; then the whole recording (115,570 loops, timing-neutral) and 112
  positions of a play-through underground (34,000 loops). A defect on a path the 3,000 loops never take is caught
  late and costs a bisection of the whole batch. Paths no recording takes are still paths: **your argument must
  hold on every path**, not just the measured ones.
  A line with 0 executions is rare, not dead (most creatures and rooms come late in the game).

## 4. What instructions cost here (measured, cycles per execution: to price a cost)

| instruction | bank | cold |
|---|---:|---:|
| implied / immediate (`TAX`, `CLC`, `LDA #`) | 2.0 | 4.0 |
| branch not taken / taken | 2 / 3 | 4 / 6 |
| `JMP abs` | 3.0 | 6 |
| `LDA/STA abs` of a bank byte | 4.0 | 8 |
| `LDA zp` / `STA zp` | 4.3 / 4.1 | 6 |
| `INC/DEC/ASL... zp` / `abs` (bank) | 8.3 / 6.0 | 10 |
| `PHA` / `PLA` | 4.2 / 6.3 | 6 / 8 |
| `JSR` + `RTS` (a call and return) | 18.8 | 22.8 |
| `BIT abs` (as a skip) | 4.0 | 8 |

A taken branch costs one cycle more than one not taken. Cold code costs twice the nominal cycle count.

## 5. How to review the window (do all of this before answering)

Reviewers in the trial answered `[]` after a glance and missed a `SEC` whose carry the annotation proved already
set. Work through the window **line by line**:

1. Start with the section **"the analyser's mechanical findings on these lines"** near the end of the window:
   each is a candidate the analysis found (a dead instruction, a known flag, a known value, a `JMP` that can be a
   branch, a branch over a `JMP`). Check each against the rules of section 7 and, if it holds, propose it.
2. Then every line, in order: `CLC`/`SEC`/`CLV` where the state shows the flag already so; `LDA`/`LDX`/`LDY`
   of a value the register already holds (`X=$00`, `A=?≡name`) with N and Z not in `out:`; an instruction whose
   results are all dead (not in `out:`) and that writes no memory; a branch marked `NEVER`; a `JMP` where a flag is
   known (section 6, item 2); `JSR x` followed by `RTS`; a `JMP` over code to an `RTS` or to a copy of what follows.
3. Then pairs: two runs of identical instructions ending the same way (shared tails), the same value loaded
   twice, `PHP`/`PLP` or `PHA`/`PLA` pairs a register could replace **only** where section 7's stack rules allow.
4. Count bytes exactly (implied 1, immediate/zero page/relative 2, absolute 3) and price any cycle cost (section 1).

Return `[]` only after doing this. Do not stop at the first finding: a window may hold several.

## 6. Size tricks that are safe here (with the proofs each needs)

1. **`JSR x` + `RTS` -> `JMP x`** (tail call): saves 1 byte and 6+ cycles. Needs: nothing after the `RTS`
   depends on the stack depth between them (see the stack rules in section 7), and `x` is not `play_sound` /
   `play_sound2` (they read data bytes after their `JSR`) nor a routine that pulls its return address.
2. **`JMP x` -> a branch** whose flag the annotation proves (`C0` -> `BCC`, `Z1` -> `BEQ`, `N0` -> `BPL`, `V?`
   unknown: no): saves 1 byte; a taken branch costs 3 cycles like the `JMP`, but 4 if it crosses a page. Only
   where the target is in reach (-128..+127 bytes): count it from the window's byte lengths, or take it from a
   mechanical finding, which states the distance and the page. If you cannot establish the distance, do not.
   On a path run 1 time a loop or more it must not cross a page (the finding says "same page", or the window's
   addresses show it); elsewhere price the possible extra cycle under the cap. Same-area rule (section 2).
3. **Falls-through**: a `JMP` to the very next instruction, or a `JMP` to a block that could be placed right
   after: only the first is safe for you (you cannot move blocks).
4. **Shared tails**: two sequences ending in the same instructions (`... STA x : RTS` twice): keep one, branch
   or `JMP` to it with a new `.p_g...` label. Count the bytes: a shared tail of N bytes reached by a 2-byte branch
   saves N-2, by a `JMP` N-3. Both copies must be in your window (an `original` covers both, as one proposal),
   and the state (registers, flags) entering the shared copy must be the same on both paths, per the annotations.
5. **`BIT` skip**: `EQUB &2C` (BIT abs) skips the next 2-byte instruction, so `LDA #1 : BNE over : .p_g LDA #2
   : .over` becomes `LDA #1 : EQUB &2C : .p_g LDA #2`. Saves 1 byte for 2 entries. Needs: N, V and Z
   after it dead on the skipping path (`out:` shows no N Z V), and the 2 skipped bytes read as an address that is
   **not I/O** (`&FCxx`-`&FEFF`: `LDA #$FE`-style operands would make `BIT &FExx` touch hardware): only skip
   instructions whose operand byte is under &FC. Its cycle cost: 4 vs 3 (taken branch): +1 cycle.
6. **Flag reuse**: drop `CLC`/`SEC` when the annotation shows `C0`/`C1` already; drop `CMP #0` after a load or
   arithmetic that set Z and N from the same value; drop `AND #$FF`, a second `TAX` of a value X already
   holds (`X=...≡`). Each saves bytes and cycles. Cite the annotation.
7. **Dead register work**: an instruction whose only result is a register or flag that is not in `out:` (dead)
   and that touches no memory: remove it. (Stores to memory: section 3.)
8. **Known values**: `LDA #k` when `A=k` already, `LDX #k` when `X=k`: remove; a branch marked `NEVER`: remove;
   `ALWAYS`: the code after it, up to the next label anyone enters, is unreachable from here: remove only if
   the window shows no other entry to it (no label, or a label with no `entered from` and no other reference).
9. **Register for immediate**: `LDY #0` when X is known 0 ... use `TXA`/`TAY` style transfers (1 byte vs 2).
10. **Loops**: a straight run of repeated code rolled into a loop, only where it runs under 0.1 times a loop
    and the cost cap holds; never in a hot window.
11. **Tables**: the window never offers data for rewriting (see section 7). Code that computes what a table
    already holds may be replaced by a read of that table if the table is in the window's or the target's
    annotation and its contents are visible to you: practically never.

## 7. Rules and hazards (each of these has broken the game before)

* **Plain NMOS 6502.** No 65C02 instructions (`BRA`, `PHX`, `STZ`, `INC A`, `TSB`, `(zp)`). BeebAsm syntax:
  `LDA #&10`/`#$10`, `.label`, `EQUB`, `;` or `\` comments, `:` between statements, `P%`.
* Check every register and flag your rewrite changes against `out:` of the lines involved, and at every
  exit from the window against `in:` at the target (shown under "transfer targets outside this window").
* **Data and layout are fixed.** Do not add, remove, reorder or resize any `EQUB`/`EQUW`/`EQUS`/`SKIP` line
  (shown as `(DATA: fixed)`), and do not put code between data lines: tables are read through neighbouring
  labels with offsets, past their ends, or by page (`ASSERT LO(x) = 0`). A new variable of your own: no
  (it costs a byte; the point is to save them).
* **Self-modifying code** (`SMC:` on a line, or a store `STA label+1` elsewhere listed under "other references"):
  do not move, split, merge or re-encode a patched instruction, put nothing between its label and it, and remember
  its source operand (`#$00`, `&FFFF`) is not its value at run time. Keep the patching stores.
* **Entries into the middle of instructions**: `BPL label+1`, `JSR label+1` (the window's "other references"
  shows them; `(BIT-skip / hidden instruction in an operand)` on a line): the bytes at label+1 are code too.
  Do not change those instructions or their operands.
* **Code read as data / address taken**: a label listed under "other references" as `EQUB LO(label)`,
  `EQUW`, `LDA #LO(label)`, `LDA label,X` ... is in a table or read as bytes: keep the label at the same
  instruction and the bytes of any code read as data unchanged.
* **Labels named outside the source** (the window lists them: the harness's `P.<label>`, e.g. `pq_tick`,
  `process_keys`; the placement lists `min/cold.txt`, `hot.txt`, `banked.txt`; other banks): keep each label, at
  the same instruction, meaning the same thing. The harness counts executions at some (`pq_tick`).
* **`play_sound` / `play_sound2`** take the four bytes after the `JSR` as data and return past them: never
  separate the `JSR` from its `EQUB`s, never make it a `JMP`, never share its tail.
* **Stack protocols.** `determine_background`, `handle_background_object` and
  `store_stack_pointer_and_pull_in_tertiary_object` save the stack pointer and `restore_stack_pointer` unwinds to
  it from deep inside the calls below; `plot_sprite` saves it in `copy_of_stack_pointer_6a`; `handle_imp` pulls a
  return address; `scan_keys` gets fourteen bytes on the stack from low; `gfx_sync`/`gf_put` push parameters for
  another bank and drop them with `TSX`/`TXS`. Do not add or remove a `PHA`/`PLA`/`PHP`/`PLP`/`JSR` level, nor
  turn a `JSR`+`RTS` into `JMP`, around or inside anything that can reach these (`get_wall_start_*`, collision,
  background, plot code), or in a routine the annotation marks as having an unknown summary. Two such changes
  broke the game in an earlier port.
* **Timed and interrupt code**: lines marked `WAIT` (the wait for the window: polls a byte the interrupt
  writes); `min/sndg.6502`, `min/wpub.6502`, `min/sndc.6502` (interrupt-time code, whose time is charged by
  calibrated constants): bytes only at **zero** cycle cost on every path. `scan_keys`/`kb_back` (the keyboard):
  do not touch.
* **The drawing layer** (`min/gfx.6502`): its protocol (erase by redrawing with exclusive-or; draw order;
  `sp_sync` after each) and the calls through the thunks (`JSR TH_PFTARGET`, `JMP TH_SPDRAW`, the bytes pushed
  for them) stay as they are; its `gr_*` records are read by the gate's picture check.
* **Do not inline or restructure `plot_object`, `plot_sprite` or their callers' stack depth.**
* **`UNREACHED` / 0 executions are not proof of dead code** unless the window shows no entry: code is reached
  through tables (`[taken]`). Only `NEVER`, `ALWAYS` and constants are proofs.
* **Page-sensitive code**: a branch's reach is -128..+127 bytes: if you shorten code between a branch and its
  target, it only gets nearer (fine); if you lengthen, count. Do not propose anything whose correctness depends
  on where a page boundary falls.
* Be conservative: **few, solid proposals**. A refuted proposal costs a gate run; a missed one costs nothing.
  If the window offers nothing safe, return `[]`. Most windows of this long-ground code will offer 0-3 bytes;
  1 byte is worth proposing.

## 8. Reading the window

```
# b_0400  EDIT min/exile.6502 lines 13922-13961  routines ...  area cold  33 insns, 63 code bytes (0 bank, 63 cold)
13923 c   3       0.00   0.000     - | in:V out:YV | A=0..7 X=? Y=? C1Z?N?V? [new_object_data_pointer]=? |     LDY new_object_data_pointer
```

`line` (of the file in the header: edit that file) and area; nominal cycles (`+p` one more across a page, `+t`
taken); measured cycles per loop; executions per loop; measured cycles per execution; then the analysis and the
source. The analysis is sound over the whole program:

* `in:` / `out:` the registers and flags (of `A X Y N Z C V`) **live** before / after the line: some path reads
  them before writing them. Not in `out:` = dead: you may clobber it.
* `A= X= Y=`: `$12` a constant, `3..17` a range, `{0,2,$FF}` a set, `%xx01xxxx` known bits, `?` unknown,
  `≡name` equals that byte now. `C?Z?N?V?` each flag 0, 1 or unknown. `[operand]=range`. `NEVER`/`ALWAYS` on a
  branch. `?` proves nothing.
* After the lines: the labels in the window and every transfer into them from outside (`[taken]`: its address
  is in a table: anything may call it); other references to them (data reads, address taken, label+N, SMC
  stores); labels named outside the source; the transfer targets outside the window with their annotations
  (`in:` there is what the target needs from you).
* Context lines before the window and lines after its end are not yours: `original` must lie inside the window.

## 9. Output

Return **only** a JSON list (possibly empty), nothing else. The applier is mechanical: it finds `original` in
the file as whole lines **copied verbatim from the source column of the window** (everything after the last
`|`, including leading spaces and comments) and replaces it with `replacement`, once. The same lines often
occur elsewhere in the file, so **`lines` is required**: the window's line numbers of the first and last line
of `original` (`"8733-8735"`). The window shows every source line in its range (blank and comment-only lines
too): `original` must be a run of consecutive lines, all of them, exactly as shown. `replacement` is exactly the new source text.
**Your original must be copied from the window's lines exactly; proposals that don't match at their stated lines are
discarded** (the applier never looks for the lines anywhere else).

```json
[
 {
  "file": "min/exile.6502",
  "lines": "13958-13961",
  "original": "    ADC #$28\n.L3F3B\n    JSR determine_velocities_from_angle\n    JMP L3F4F ; becomes reserve_object_for_background",
  "replacement": "    ...",
  "bytes_delta": -1,
  "area": "c",
  "executions_per_loop": 0.0,
  "cycles_per_loop_saved": 0.0,
  "kind": "win",
  "argument": "line 13960: ... (cite the annotation for every fact relied on: dead registers, known flags, who enters each label); bytes: ...; cycles: ..."
 }
]
```

* `file`: as the window header says. `lines`: "first-last" (required).
* `bytes_delta`: the change in assembled bytes (negative = saved): count it exactly from the instruction sizes.
* `cycles_per_loop_saved`: negative if slower (then `kind: "cycles-for-bytes"`, within the cap of section 1).
* `kind`: `win` (bytes saved, no cycles lost) or `cycles-for-bytes`.
* A change needing edits in two places is one proposal whose `original` spans both (and everything between).
* Never two proposals whose `original`s overlap: merge them or pick one.
