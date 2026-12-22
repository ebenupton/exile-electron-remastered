# worst10: ten heavy game loops as a standing benchmark

Ten game loops ("frames": one pass of the game's logic, several display fields each) taken from the worst 1% of the
final build's loops, one from each of ten clusters of what makes a loop heavy. How they were chosen, the clusters
and their shares: `build/stage/an-worst/PICK.md`. Each loop's full instruction trace on the final build:
`build/stage/an-worst/NN/` (`README.md` there: the scene, the split, field by field).

## Run it

    bench/worst10/run.sh NAME [PREV]      # NAME: a snapshot made by bench/snap.sh (build/stage/bench/tree-NAME, and tree-NAMEv)

prints one line a loop and, with PREV (a NAME run before, or `fin7` / `base`: the reference tables kept here), the
difference per loop and in sum. One to two minutes. The TN column needs tree-NAMEv (`bench/vbuild.sh`'s snapshot) and is `-` without it. It writes only under `build/stage/an-worst/w10-NAME/` (`result.json`
there is what a later `run.sh OTHER NAME` compares with). `J=n` jobs at once (default 5); `KEEP=1` keeps the traces.
The first run builds the two emulators (`mkemu.sh`, 30 s) if `build/stage/an-worst/emu/` has gone.

Reference tables: `ref-fin7.txt` (the final build, with its differences from the baseline: `run.sh fin7 base`),
`ref-base.txt` (the baseline `port` @ 5968c52, with its differences from fin7: `run.sh base fin7`); `ref-fin7.json`,
`ref-base.json` the same as data (what `run.sh NAME fin7` or `run.sh NAME base` compares with when the stage
directory has gone). `check.sh` ran each of the ten three times on fin7: the same fields at every loop and the same
trace of THE loop each time, all ten.

## What a line says

    id  scene  fields  cycles  logic  wait  tail  frame+slots  (pf tail  units)  TN logic

Real time (tree-NAME on `elkx-w10`, the benches' real-time emulator with a trace): the build is started from the
loop's position (`pos/NN.pos`: the game's state 13 loops before, taken from the final build's own real-time run),
given the recording's keys, and THE loop, from the fetch of `main_loop` numbered N in `list.txt` to the next, is
traced instruction by instruction. Every instruction's cycles (2 MHz cycles, 1 MHz stretches included) go to one class:

- **logic**: foreground (interrupt depth 0): the game bank, main memory's cold code, the plot logic and map lookup in
  the spr bank, the records built in the hot bank; everything but the wait.
- **wait**: the foreground spinning for the tail's drawing. Detected by address: the loop `sd_w: LDA D_c,X / BNE sd_w`
  in the hot bank (`hot/po.6502`: PC from `sd_w` to `sw_x` - 1), the one place the foreground waits (the loop
  start's drain `sp_dr` and the publish wait `dw_bw` both call it).
- **tail**: the interrupt's variable-time drawing: from the fetch of `sp_exec` (hot bank) at an interrupt's depth to
  that interrupt's RTI: the sound tick it runs, the executor, the line loops, the sheet loop. A display end that
  interrupts it is a frame of its own (depth 2) and is not counted here.
- **frame+slots**: the rest of the interrupt: the OS's entry, the stub, the tile bank's frame (elkgame's engine, the
  window, the water's split), the slots' units and pads. Two parts of it are shown: **pf tail** (under the stub's
  `JSR PF_TAIL`: the playfield's own tail, a step's edge work: variable) and **units** (line-loop jobs, particles'
  units, the sound tick's items, the keyboard's read, the slots' pads: fixed time, whatever ran in them).
  `result.json` has every class (`unit.job`, `unit.part`, `unit.snd`, `unit.kbd`, `slot.pad`, `frame`, `irq.entry`).
- **fields**: the display's line 0 passed during the loop, and the loop's cycles / 40,000 (a field is 312.5 lines).

Timing-neutral (tree-NAMEv, the VWM=1 build, on `elkx-w10tn`, TN "1 30" as `bench/tn.sh` and `bench/posrun.sh`):
**TN logic** = the foreground's cycles of the loop of the same number, from the same position: bus cycles + 1 for
each 1 MHz bus cycle (main memory, &FCxx-&FExx): what the loop's logic costs with no stretch for the clock's phase.
The TN stalls and everything in interrupt context are left out.

## Which figure to trust for what

- **A change to the game's logic, the plot logic, record building (foreground code): TN logic.** In a TN run the
  fields fall at marked fetches by the emulator's own sequence, so two builds whose logic is the same play the same
  game to the loop: the count is of the same work in both, exactly comparable, to the cycle. It counts a move of
  code or data between a bank and main memory (the 1 MHz term). It is not the real-time loop: the VWM=1 game from
  the same position is the same scene, a few loops on, not the same state.
- **A change to the tail, the frame, the units, the waits: the real-time split**, and only where the line under it
  does not say "the game state at the loop start differs". A real-time run of a changed build drifts: a faster
  build reaches the loop in another field phase, the views differ, the random numbers with them, and after thirteen
  loops the game may be elsewhere. `result.json` keeps a hash of the game's state (the block and zero page, but `game_time`, which counts real time, and the bytes the gates except) at THE
  loop's start; when it equals PREV's the two loops are the same loop of the same game and the split compares like
  for like. When it differs, the logic column is another loop's logic; the tail and frame columns are still the same
  scene's as a rule (the same objects on screen) but treat a difference of a few percent as noise.
- **Fields (real time)**: what the player would see, and what the worst 1% is counted in; but whole numbers, and
  one more or fewer by phase alone. Judge fields in sum over the ten, and with the cycles beside them.
- The base table shows both: the baseline reaches every one of the ten in the same game state as fin7 (10 of 10: thirteen loops were
  too few for it to drift, though it is 10% slower), so its real-time columns are the same loop of the same game, and they say what the TN column cannot:
  the tail (-36%) and the frame's fields. Its TN column says what the logic alone gained (-4.2%).

## Files

| file | what |
|---|---|
| `list.txt` | the ten: `NN id L N tag description`: position `pos/NN.pos`; L: the recording's loop the position is (keys from L + 1); N: THE loop is from the N-th fetch of `main_loop` after the start (0: the restored game's first) to the next |
| `pos/NN.pos` | the positions (`bench/mkpos.py`'s format; made by `dump2pos.py` from the final build's real-time run) |
| `run.sh`, `w10one.sh`, `w10tab.py` | the bench: one loop's two runs; the table |
| `prun.sh` | a build from a position on this bench's emulators (as `bench/posrun.sh`), with extra emulator commands |
| `mkemu.sh` | builds `elkx-w10` (= elkx-o4 + trace) and `elkx-w10tn` (= the TN emulator + the same) under `build/stage/an-worst/emu/`; the commands `itr`, `imark`, `cb`, `mdump` are described at its head |
| `w10cmds.py` | the emulator commands for a traced loop |
| `tan.py` | reads a trace: the classes, the split, field by field, by routine; `tan.py TREE DUMP TRACE OUT ID SCENE` writes a trace directory's files |
| `symtab.py` | address -> label for each bank and main memory from a tree's listings and a memory dump |
| `mktraces.sh` | the ten full traces -> `build/stage/an-worst/NN/` |
| `check.sh` | determinism: each of the ten three times, the same fields and the same trace |
| `survey.sh`, `mkfeat.py` | the survey behind the pick: every loop of the playthrough's pieces, B2, B4 and the windows with cycles by bucket |
| `dump2pos.py` | a position from an emulator memory dump at `main_loop` |

The emulators are checked against the benches' own: `elkx-w10` gives the same fields at every loop and the same
state trace as `elkx-o4` (window 4031, 60 loops; and every survey run of the windows equals `w-fin7`'s fields);
`elkx-w10tn` the same marks, stalls, free cycles, fields and state trace as the TN emulator (16 loops from a position).

## The trace's line

    CYCLE PC BYTES A= X= Y= S= P= B= I= c= b= s=

CYCLE: 2 MHz cycles since power-on at the instruction's fetch. Registers before the instruction. B: the sideways
bank paged (the last write to &FE05): 4 game, 5 hot, 6 tile, 7 spr. I: interrupt nest depth (0 foreground; 2: a
display end inside the tail's drawing). c: the cycles the instruction took, 1 MHz stretches included; b: its bus
cycles (c - b: what the 1 MHz clock cost); s: how many of its bus cycles were 1 MHz ones. `FFFE IRQ` lines: an
interrupt's entry (7 bus cycles), with the raster place. `# field N`: the display's line 0. `# m TAG ...`: memory
at marked places (see `w10cmds.py`).
