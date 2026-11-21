# The Exile Electron grind: reviewer brief

You are one reviewer in a farm making the Electron port of enhanced Exile faster.  The port is
6502 assembler for BeebAsm; the single source is `~/exile/port/src/exile.6502` (Tom Seddon's
disassembly, tagged by `; Area:` into banks) plus the port's own files in `~/exile/port/src/`
(`glue.6502`, `glue-common.6502`, `elk.6502`, `fused.6502`, `kq.6502`, `kqk.6502`, `kqc.6502`).
The build splits `src/exile.6502` into per-bank copies (`build/exile-hot.6502`, `-cold`, `-low`,
`-common`), renaming every cold-bank label `NAME_C`; routines with one caller are inlined there
(an inlined body keeps its labels, its RTS becomes `JMP p_NAME_end`).  The windows you review show
the generated copy; each line also gives `s<N>`, the line of `src/exile.6502` it came from (or the
line of the `src/` file itself for the port's files).  Proposals must be written against the
**source** files, never the generated copies.

## The metric: Electron cycles per game loop, and bytes

The target is game loops per field (now 4.0 fields a loop; the goal is 3.0, which needs a quarter of
the game's own time to go).  Only the game's time counts: the engine's display code and its fixed-time
slots (the kernel queue, the particles) take the same time whatever the game does, so a cycle saved in
game code is worth more than the loop total suggests (the game gets about 12,750 cycles a field).  Speed is measured
in 2 MHz Electron cycles per game loop, over the first 3,000 loops of a recorded play-through.
**Coverage caveat:** that is the opening of one play-through.  A line with 0 executions per loop is
not dead code (firing, throwing, most creatures and many rooms come later): treat 0 as "rare" and
argue the frequency of anything you trade from the game's logic, not the count alone.
Each window line shows the measured cycles per loop and the executions per loop of that line.

The Electron's memory timing is NOT the BBC Micro's:

* Sideways RAM (&8000-&BFFF: all the banked code and its tables) runs at 2 MHz: an access is 1 cycle.
* Main RAM (&0000-&7FFF: zero page, the stack, the game's tables at &0100-&2FFF, the low code,
  the screen) is 1 MHz: an access takes 2 cycles, plus 1 when it starts out of phase (on average
  about 2.5).  Code *in* main RAM pays this for every opcode and operand fetch too.
* So zero page is not fast here.  `LDA zp` from banked code is 2 cycles of fetch plus ~2.5 for
  the read: about 4.5, where `LDA abs` of a sideways-RAM byte is 4.  `STA zp` likewise.
  `INC zp` is ~2 + 2 x 2.5 = 7.  `PHA`/`PLA`/`JSR`/`RTS` touch the stack (main RAM): JSR+RTS
  costs about 12 + 4 x 1.5 = 18.  `(zp),Y` reads the pointer from main RAM (2 slow accesses).
* Rule of thumb: count each main-RAM data byte touched as 2.5 cycles, each sideways-RAM byte or
  fetch as 1, internal cycles as 1.
* A read-only table placed in the same bank as the code that uses it costs nothing in main RAM:
  `LDA table,X` is 4 cycles (5 crossing a page).

**Variables shared between banks must stay in main RAM** (the hot bank and the cold bank cannot
see each other's sideways RAM; low and common code see main RAM only).  A variable used only by
code in one bank may in principle move into that bank, but zero page `&00-&DF` and `&0800-&0B78`
are the game state the regression gate compares against the original: **do not move those**.
Moving other main-RAM variables or tables into a bank is allowed when every user is in that bank.

## The trade ratio

Bytes are a currency.  The exchange rate is **R = 0.1 cycles per loop per byte** in the hot bank
and in the cold bank.  Free space now: HOT IS FULL (about 30 bytes): hot changes must be byte-neutral or
byte-saving unless the gain is at least 1 cycle/loop per byte; byte savings in hot are valuable.  The sprite plotter, the background strip plotter and
the fused line builder (src/fused.6502) are now in the KERNEL bank (`; Area: kern`, about 780 bytes free):
kern code IS reviewed, and bytes-for-cycles trades there (unrolling, tables, specialised copies) are wanted
up to that space.  The cold bank has about 3,900 bytes free: bytes-for-cycles trades in cold code are wanted,
and rarely-run HOT code (less than about once a loop) may move to cold (`; Area: cold`, reached from hot
behind a cross-bank stub (about 120 cycles an entry), which is what sets R.  So: a change costing
10 bytes must save at least 1 cycle per loop; a change saving 10 bytes may cost at most 1 cycle per
loop (in practice: only code run less than about once every 10 loops).  The game loop is about
96,000 cycles of game code plus the engine's plotting; 1 cycle per loop is worth having.  Accept, and propose:

1. anything that saves cycles and bytes (or one of them at no cost in the other);
2. **bytes for cycles**: a change that costs B bytes and saves C cycles per loop, when C / B > R
   (unrolling, a lookup table instead of shifts or a loop, inlining a hot JSR, a specialised copy
   of a routine for its hot caller, replacing zero-page temporaries by sideways-RAM ones);
3. **cycles for bytes**: a change that saves B bytes and costs C cycles per loop, when C / B < R
   (rolling up, sharing tails, a JSR to common code, a table replaced by computation) -- in code
   executed rarely (look at executions per loop: 0.01 means once in a hundred loops).

Cycles per loop = (cycles saved per execution) x (executions per loop of that line).  State both
numbers in every proposal.  Where the measured per-line cycles differ from the nominal, the
measured ones include the main-RAM stretch: use them.

## What to look for

The annotations (`in:`/`out:` liveness of A X Y N Z C V; `A= X= Y=` value ranges before the
instruction, `≡name` a register equal to that memory byte, flags known 0/1, `[operand]=range`,
`NEVER`/`ALWAYS` on branches) are a sound whole-program analysis (see
`~/pacman/beebgame/tools/dataflow/README.md`, "The annotations").  `never` is reliable; `?` proves
nothing.  Look for:

* (zp),Y and (zp,X) on hot paths: the pointer is two main-RAM reads every time; a patched absolute,Y
  operand in the bank's own code (SMC, stored once when the pointer is set up) reads none -- check that
  every write of the pointer is matched by a patch, and that the pointer's zero-page bytes are still
  written if anything else reads them (they may be gated state);
* main-RAM traffic on hot paths: reloads of a byte a register already holds (`≡`); values staged
  through zero page that a dead register could carry; read-modify-write of zero page (`INC zp`,
  `ASL zp`) where a register would do; stack use (PHA/PLA, JSR/RTS) in hot loops; repeated
  `(zp),Y` pointer use where an absolute,Y with a patched operand in sideways RAM would serve;
* computation a table in the same bank would replace (shifts, multiplies by constants, bit
  reversals, `AND #n : TAX : LDA table,X` chains, clamps), priced in bytes;
* tests the ranges decide, flags already known, dead code (`NEVER`), dead stores;
* hot JSRs to short routines (inline them: bytes for cycles), cold code that could be shared or
  rolled up (cycles for bytes, in code run rarely);
* branches: the taken/not-taken cost (3 vs 2, +1 crossing a page) on hot paths -- order tests so
  the common case falls through.

## Rules

* Behaviour must be exactly preserved for the game's state: every path, every caller.  The gate
  compares zero page &00-&DF and &0800-&0B78 with the original game's after every game loop for
  thousands of loops; it does not prove paths it never runs, so your argument must.
* Check every register and flag your rewrite relies on against `out:` of the lines involved, and
  every label (entry point, branch target from outside the window: see "labels in this window").
* Keep calls with side effects in the same order with the same arguments.
* Plain NMOS 6502.  BeebAsm syntax (`LDA #&10`, `\` comments, `.label`, `EQUB`, `IF/ENDIF`).
* The game's side of the kernel queue IS reviewable: `kq_try`, `kq_clear`, `kq_flush_k`'s own control
  code (src/kqk.6502, from `.kq_clear` on) and `pq_push` (src/kq.6502) run in the game's time, not in
  a fixed slot; the units they call or patch (kq_line, kqa_*, kqo_*, kc_*, kp_*) are fixed-time.
* Do not touch fixed-time code (the kernels in `src/kq.6502`/`src/kqk.6502`, the interrupt's slot
  code in `src/elk.6502`, anything with "cycles"/"fixed time" timing comments): its length is
  calibrated.  Code in `IF ... ELSE ... ENDIF` blocks: change only the branch the Electron build
  assembles (ELK=1, KQ=1, PISO=1, NOSOUND=1, NARROW=1, DEFERRED=0, NVH=4) and say so, or keep
  both behaviours identical.
* Do not change the stack depth at which the plotter runs (do not inline plot_object or anything
  that calls plot_sprite, nor add/remove PHA/PLA or JSR levels above it): the original plotter uses
  the stack pointer's value (copy_of_stack_pointer_6a) and the stack page as a buffer, so the game
  changed when plot_object was inlined.
* The drawing and the display (the plotter, the scroll, set_screen_start_address, the fused line,
  the kernel queue's game side) must also be pixel-exact: the gate's screen compare checks them.
  A change there that keeps the game state but moves a pixel is a failure.
* Self-modifying code is marked `SMC:`; patched operands are unknown to the analysis.
* Do not replace a PHA/PLA (or any stack use) around a call that can reach `determine_background`
  (get_wall_start_*, the collision code): it saves the stack pointer and may unwind through
  `restore_stack_pointer`, so what is on the stack is part of the protocol.  Two proposals that
  replaced such a PHA/PLA by an SMC operand changed the game.
* Be conservative: few, solid proposals.  A refuted proposal costs more than a missed one.

## Output

The applier is mechanical: it replaces `original` by `replacement`, once, and nothing else.  So the
replacement must be exactly the new source text (no prose, no bracketed instructions, no "same as
above except"), and a change that needs a second edit elsewhere (an ELSE branch, a table, a label)
must be split into separate proposals each saying `PART n of m` in its argument -- or, better, one
proposal whose `original` spans both places.  A forgotten second edit in an `IF ELK ... ELSE`
block breaks the BBC oracle build silently.


For each proposal: `file` (a source file under `src/`), `original` (lines copied verbatim from
that source file, enough to be unique), `replacement`, `bytes_delta` (+ = more bytes), the cycles
saved per execution and the executions per loop, `cycles_per_loop_saved` (negative = slower),
`kind` (win / bytes-for-cycles / cycles-for-bytes), and an argument citing the annotations for
every fact it relies on.
