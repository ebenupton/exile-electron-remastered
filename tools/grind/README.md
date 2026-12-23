# tools/grind in port4

Brought from `port/min/grind` (2026-12-23) for round eight; the rest of this file is that one's, its paths changed. Here:
- `LIVE=0 python3 tools/grind/analyse.py [--no-ranges]` works on a private copy (`snap.sh`), out to `build/stage/grind/`. Leave `LIVE=0` off only when the live build is the product build of the same sources.
- **A call out of the game's bank reads everything and may write anything** (`min_config.py` `EXT_ALL`): the plot logic is the spr bank's now and uses the game's zero page. The old assumption (other banks touch no game memory) is unsound here.
- It covers the game bank, main memory and the loader, not the insides of the hot, spr and tile banks.
- The gate is port4's (`gate/`), not `gate.sh`; `tools/deadstores.py` and `gate/taint/` have the dead-scratch rules.

---

# min/grind -- the grind set-up for the minimal port's GAME code (Electron build)

The machinery of `tools/grind` (the beebgame static analyser: liveness, constants, value ranges over the whole
program; overlapping review windows weighted by a measured cycle profile; a reviewer per window; every applied
change gated), set up for `main/build.sh`'s Electron build: one tagged source `game/exile.6502` plus `game/gfx.6502`
and `main/low.6502`, a 16K game bank at &8000 (2 MHz), `low` and the permanent `cold` area in main RAM (1 MHz),
beside the playfield and sprite banks (called through the gateway at &BFEC). `tools/grind` itself is untouched and still serves the old staging build.

Nothing here edits the game's sources or `build/min/{e,o}`: every tool works on a private copy of `min/`
(`snap.sh`), so it can run while other work goes on in the tree. Outputs go to `build/tools/grind/`.

## One grind round: the commands (from `~/exile/port`), and how long each takes

    python3 tools/grind/analyse.py            # 40-55 s  provenance build (1 s) + model, liveness (3 s) + ranges (35-50 s)
    node tools/grind/prof.mjs 20000           # ~4.7 min profile run of that same build (115570 = the whole recording: ~27 min)
    python3 tools/grind/mkprofile.py          # 2 s      -> profile.json, profile.md (totals, routines, costs, exchange rate)
    python3 tools/grind/windows.py            # 3 s      -> windows/w_NNNN.txt, windows.json, windows.md (the ranking)

    # review: one agent (Sonnet) per window, top of build/tools/grind/windows.md first.  Its whole prompt is
    #   tools/grind/BRIEF.md + build/tools/grind/windows/w_NNNN.txt
    # and its answer a JSON list of proposals (BRIEF.md section 8), saved as build/tools/grind/proposals/w_NNNN.json.
    # About 220 windows have 20 cycles a loop or more; the top 80 hold 36,000 of the game's 41,000.

    T=$(sh tools/grind/snap.sh build/tools/grind/work)                              # a private copy of the sources as they are
    python3 tools/grind/apply.py --root $T --gate 3000 build/tools/grind/proposals/*.json
                                            # applies (each wrapped IF MIN / ELSE original / ENDIF), gates all, bisects on
                                            # failure: ~35 s a gate; -> build/tools/grind/work/applied.json
    diff -u game/exile.6502 $T/game/exile.6502 | less                              # what was accepted
    cp $T/game/exile.6502 $T/game/gfx.6502 min/                                    # take it (if min/ has not changed meanwhile)
    tools/grind/gate.sh 3000                  # ~35 s    the gate on the live sources: must say GATE PASS
    main/build.sh && node min/h/elkrun.mjs   # ~16 min  the whole recording (115,570 loops), after structural changes

`tools/grind/gate.sh [N]` alone is the gate for any change, by hand or by an agent (see below).

If the bank overflows after a round (the Electron build fails with a GUARD error; `NOGUARD=1 main/build.sh` shows by
how much): move the next blocks of profile.md's "The bank's cheapest code" table into `min/cold.txt` (with the
blocks they branch or fall into: `game/streams.py` names them), or regenerate the list as the game's own notes say:
`NOGUARD=1 main/build.sh; PCPROF=build/min/pcprof.bin node min/h/elkrun.mjs; python3 min/pickcold.py build/min/e
build/min/pcprof.bin; main/build.sh` (that build must be the one profiled). Conversely, bytes a round frees in the
bank should be refilled with the warmest cold blocks (profile.md, "Cold blocks that run most"): remove their names
from `min/cold.txt`. The rule is that nothing run as often as once a loop is cold.

## Files

| file | what |
|---|---|
| `snap.sh OUT [ROOT]` | a private build tree `OUT/port`: `min/` copied (not `grind/`, `v/`), the rest (`src tools pf sp harness build/pf build/sp build/min/init.bin ../disc`) linked. `COLD=file` puts that list in place of the copy's `min/cold.txt` (every tool here passes it on: `COLD=... tools/grind/gate.sh` gates another choice of cold blocks, `COLD=... LIVE=0 python3 tools/grind/analyse.py` analyses it) |
| `mkbuild.sh OUT [ROOT]` | the provenance build: `main/build.sh` in the private tree, then the same assembly with the patched BeebAsm (`tools/grind/bin/beebasm-grind`) writing `OUT/gmap.tsv`; fails unless GAME.bin, LOW.bin, LOADER.bin are identical between the two assemblers and (unless `LIVE=0`) identical to `ROOT/build/min/e`'s |
| `df/` | the dataflow tools, copied from `tools/grind/df` and adapted (below) |
| `min_config.py` | this build's model: the interrupt, patched jumps and opcode toggles, opaque helpers, the gate |
| `analyse.py [--no-build] [--no-ranges] [--out DIR]` | build + analyses -> `insns.json`, `annotated/`, `findings.md/json`, `summary.md` |
| `prof.mjs [LOOPS]` | the profile run (elkx `pcprof` per (slot, PC) and `pmark` call contexts) -> `pcprof.bin`, `ctx.json` |
| `mkprofile.py [DIR]` | -> `profile.json` (for windows.py), `profile.md` |
| `windows.py` | -> `windows/`, `windows.json`, `windows.md` |
| `BRIEF.md`, `BRIEF-gfx.md` | the reviewer brief: with one window it is a reviewer's whole context; the addendum goes with windows of `game/gfx.6502` and `main/low.6502` |
| `apply.py --root TREE [--gate N] [--both] FILE.json...` | the mechanical applier, with gated bisection |
| `gate.sh [N]`, `oracle.mjs`, `oracle.md5` | the gate |

## The gate: `tools/grind/gate.sh [N]` (N loops, default 3000)

In a fresh private copy of the sources (`WORK`, default `build/tools/grind/gate`; `TREE=dir` gates an existing copy):

1. `ORACLE=1 main/build.sh` and `main/build.sh`: any build error, assertion or overflowing bank fails;
2. the oracle's binaries (EXL, EXH, EXC, EXMC) must have the sums in `tools/grind/oracle.md5`. `BOTH=1` allows them to
   differ (a change meant to touch both sides of the source), `BOTH=1 BLESS=1` records the new sums on PASS;
3. the oracle is run for 300 loops (`oracle.mjs`): its trace's md5 must be `8933636da00d3bebad8efc6400885b22`;
4. `min/h/elkrun.mjs N` on the Electron build: state identical to `build/min/otrace.bin` every loop, pictures right
   (`PIC`, default every 50 loops: use `PIC=5` for a change in `game/gfx.6502`).

`KB=1` adds the keyboard test before step 4 (`min/h/kbtest.mjs`: the game run with nothing writing `keys_pressed`,
each of the 37 Electron keys the game uses held in turn, then keys it does not use, then pairs and triples; exactly
the right history bytes must show &80 and nothing else; 73 tests, ~10 s). It needs an elkx with the `key` command:
`min/h/mkelkx.sh` now builds it in (`ELKXCPP=build/tools/grind/elkx-kb.cpp ELKXOUT=build/tools/grind/elkx-kb sh
min/h/mkelkx.sh` makes a private copy, which the gate prefers if it is there). **Use `KB=1` for any change to
`scan_keys`, `kb_back` or `main/low.6502`.**

It prints each step and a last line `GATE PASS N loops; F fields a loop; bank free B bytes ...; cold ...; low ...` or
`GATE FAIL <step>`; exit status 0 only on PASS. Logs in `WORK`. 3000 loops: ~35 s. It does not touch
`build/min/e` or `build/min/o`; after a PASS run `main/build.sh` to bring `build/min/e` up to date.
What the gate cannot see: the keyboard without `KB=1` (the harness writes `keys_pressed` itself), paths the recording never
takes, and anything after loop N (the earlier port's grind had a failure at loop 1,926: never gate with fewer than
3,000 loops, and soak the whole recording after structural changes).

## The model (df/model.py, df/analysis.py, min_config.py): what was changed from tools/grind

* **Segments by address**: `low` (&0400-&04FF, main/low.6502), `cold` (&0500-&2FFF), `bank` (&8000-&BFDF: the image is
  GAME.rom, i.e. with the game's first state in the state block), `BOOT` (the loader). One bank: every reference to
  &8000-&BFFF is the game bank's, except operands that name the other banks' entries (`PF_*` equates in
  main/low.6502) or the gateway into them (`GW` at &BFEC, pf/ipc.6502: `JSR GW` / `JMP GW` in game/gfx.6502), which
  reach the pseudo-segment `ENG`: a call there reads A X Y, may change every register and flag, and touches no game
  memory but the gateway's own two bytes (reads `lw_gm`, writes `cur_bank`: `EXT_READS` / `EXT_WRITES`). No MOS calls
  exist outside the loader.
* **Source lines**: the stream files `build/min/e/exile-*.6502` have game/exile.6502's line numbers (game/streams.py
  blanks what is not in a stream), so every instruction is reported at `game/exile.6502:line`, and only lines
  assembled for the Electron (the MIN side of each IF) are instructions.
* **The interrupt** is `lw_irq`: it reads lw_b30, cur_bank, lw_fld, &FC and writes lw_arr, lw_fld, &FC; nothing else
  (worked out from the stub's code at each run and stated in summary.md).
* **Patched jumps** (`PATCHED_TARGETS`, built from the source's tables at each run): `dispatch_jmp` -> every handler
  in `object_handler_lo`; `hco_typed_jsr` -> those from entry &14; `cf_jmp` -> `function_table`; `tpr_br` (a branch
  with a patched displacement) -> its eight targets. **Opcode toggles** (`OPCODE_VARIANTS`: INX/DEX at L0FB8, BCS/BCC
  and INC/DEC in the line-of-sight walk): liveness as written (identical for either), values havocked, both branch
  edges taken. Other patched opcodes stay barriers. (tools/grind's `_succ_fix`, which analysed patched opcodes as
  written, is off: it was unsound for a toggle.)
* **Hidden instructions**: a branch into an operand byte that is a one-byte instruction (`BPL p+1`, p: `CMP #$88` =
  DEY) is modelled as that instruction; the host is excluded from the findings.
* **The gate's reads**: zero page &00-&DF and the state block, less elkrun.mjs's excepted bytes, are read at
  `process_keys`: a store to one is never dead across the top of the loop.
* **Variables in the bank**: the state block and `keys_pressed` are never link-time constants.
* `summary.md` lists everything unknown or conservative: routines with unknown summaries (stack games), unresolved
  exits, self-modified instructions, opcode toggles, unbounded pointer stores, unreached code, and a fixed section
  on the assumptions.

## The profile (prof.mjs, mkprofile.py)

`prof.mjs` starts the game as `min/h/elkrun.mjs` does, runs to the trace's first `process_keys`, then profiles LOOPS
loops with the recorded keys: elkx's per-(slot, PC) time and executions, and call-context times by marks at the
interrupt stub, the playfield's frame, `gf_put` / `gf_sync` / `sp_call` (the sprite bank through the gateway), the
playfield's target call (found in the playfield image's copy of the gateway), `pf_init`, `pf_link` and `kb_read`. At the end the state is compared with the oracle's once.
`mkprofile.py` turns it into: per-instruction cycles and executions per loop; the totals (interrupt; foreground split
into bank game code, drawing layer, cold, low, inside the sprite and playfield banks, and waiting); routines by
cycles per loop with bytes; cold blocks that run most; the bank's cheapest code; the two curves that give the
exchange rate; zero page by what its slowness costs; the measured cost of each instruction form in the bank and in
cold. **Unit: 2 MHz cycles (0.5 us) per game loop.** A profile belongs to the build it was taken from: run
`analyse.py` first, then `prof.mjs` (it profiles `build/tools/grind/port/build/min/e`), then `mkprofile.py`.

## Outputs (build/tools/grind/)

`insns.json` (one record per instruction: seg, addr, file, line, text, disasm, bytes, cycles, routine, label,
live_in/out, known, ranges, targets, smc/variant/pseudo flags, ann), `annotated/exile.6502.txt` (line N is source
line N: `annotation | source`), `findings.md`, `summary.md`, `profile.json`, `profile.md`, `windows/`, `windows.json`,
`windows.md`, and the provenance build (`port/`, `gmap.tsv`, `compile.txt`).

A window line: `line area | nominal cycles | measured cycles/loop | executions/loop | measured cycles/execution |
annotation | source`; lines of the oracle's side of an IF are marked `(not assembled)`; `WAIT` and `LOCKED` lines
(the wait loop, the interrupt stub) are left out of a window's ranking figure.

## Measuring a round

The gate's `fields a loop` (3,000 loops: about 17,100 fields; now 5.70) resolves about 0.01 field, i.e. 120 cycles a loop.
For anything finer, and for where the time went, profile again (`analyse.py`, `prof.mjs 20000`, `mkprofile.py`) and
compare profile.md's `foreground: working` (now 49,930 cycles a loop) and its parts; 11,680 foreground cycles are one
field. Figures in BRIEF.md (fields a loop, the foreground's cycles, free bytes, the exchange rate, the cost table) are
from `build/tools/grind/profile.md` of 2026-11-22: after a round that moves them, copy the new ones in.

## Trial (2026-11-22): what to expect of a round

Five Sonnet reviewers were run, each given only BRIEF.md and one window. The three highest-ranked windows (w_0020
plot_sprite_continued, w_0171 the support scan, w_0110 the object store-back) each returned an empty list. Two
windows were then picked because findings.md already had a mechanical finding on an executed line in them
(w_0091: a dead `CLC`; w_0173: `CLC` with C known clear), as a check that a reviewer can see and write up what is
there: each returned one proposal (the second went further than the finding: `CLC : SBC #$07` -> `ADC #$F8`), and
`apply.py --gate 3000` accepted both in a private tree (19.6 cycles a loop and 2 bytes claimed; GATE PASS). They
are in `build/tools/grind/proposals/` and are NOT applied to `game/exile.6502`.

So the path works end to end, but the sample says little about yield, and what it says is not encouraging for the
hottest windows: this source already carries the earlier port's eleven grind rounds, and findings.md's mechanical
candidates on executed lines come to 32 cycles a loop in all. One thing the trial did show: reviewers quote lines
that occur more than once in the file, so `lines` is required in a proposal and the applier uses it.

## Placement tools (2026-11-22, the hot/cold work)

Since section 13 the state gate (`gate.sh`, `oracle.md5`'s trace identity) applies only to the strict build
(`sh min/strict/gate.sh`); the live build is checked by `node min/h/elkrun.mjs` as a soundness run. `prof-cmp.mjs`,
`prof.mjs`, `prof-loops.mjs` mark the sprite bank's plotter (`sprite`: the thunk `TH_SPDRAW`; `blit`: its line loop).


| file | what |
|---|---|
| `place.py TREE PCPROF [OUT]` | the choice of cold blocks from a whole-game pcprof of TREE's build: groups as min/pickcold.py's, each priced for being cold (code: its time times cold's slowdown less one; data: its direct accesses a loop from the profile; data whose address is taken, key functions and min/hot.txt's pins stay), the cheapest a byte going cold until the bank has `FREE` bytes free. Writes the list to OUT: gate it with `COLD=OUT tools/grind/gate.sh` before installing it as min/cold.txt |
| `hazards.py [GRIND] [LIST...]` | layout dependencies it can see: an operand naming one block's label whose address, or indexed reach by the range analysis, lies in another block (`LDY L19A6,X`); says which a cold list splits. Wide index ranges give false alarms; the gate decides |
| `refill.py BUILD PCPROF [OUT]` | (2026-11-22, docs/minimal-port-plan.md section 13) the bank's free bytes refilled with the warmest cold code: groups as `min/pickcold.py`'s, each code group priced by its time in main memory from a whole-recording pcprof of BUILD (`PCPROF=file node min/h/elkrun.mjs`), the dearest a byte coming back until `FREE` bytes (48) are left; data stays. With OUT: the new cold list (copy it to `min/cold.txt`, build, run the whole recording). `place.py` above predates the thunks (it names `gr_v`, which is gone) and has not been brought up to date |
| `zpcheck.py GRIND ENTRY ADDR,...` | for zero-page bytes a skipped call of ENTRY leaves stale: the instructions that may read each and are not reachable from ENTRY (its "read before written" column is pessimistic: use a poison run, below) |

While another build of the sprite or playfield bank is under way, gate and measure on a frozen set:
`. build/tools/grind/banks/env.sh` (PFBIN, SPBIN, PFSYM, SPSYM, LIVE=0) before `gate.sh`, `analyse.py`, `prof.mjs`.
The picture check reads the sprite bank's variables by `build/sp/symbols.txt`, which must be the installed image's.

A poison run justifies a gate exception dynamically: in a private tree, store a marker (&A5) into the excepted
bytes at the point where they are left stale, and gate the whole recording (115,570 loops): if state and pictures
still match, nothing read them before writing them anywhere in the recording.

## Comparing two builds' game logic (2026-11-22, docs/minimal-port-plan.md section 14)

In real time no two builds play the same game (the state depends on where in a loop the window steps), and the
state gate applies only to the strict build.  To show that a change leaves the logic alone, compare the two builds
in the timing-neutral run: `sh min/h/mkelkx-tn.sh` (once), then for each build
`BUILD=... SPSYM=... ELKX=build/min/tn/elkx TN="1 30" PIC=0 TRACEOUT=x.trace node min/h/elkrun.mjs`, and
`node min/h/tracecmp.mjs a.trace b.trace a/symbols.txt b/symbols.txt` (`EXTRA=hex,...` for zero-page bytes the change
itself stops writing, each with its reason).  Its `free_cycles` is the foreground's bus cycles on the same game:
the like-for-like cost of a change.  A table read past its end makes the state depend on the layout and shows up
here as a difference at the same loop in every build (section 14's `sprite_height_lookup`).

## The byte grind (2026-12-14): bytes freed in the game bank so more cold code can move in

The user's directive: grind the code's SIZE so more of the cold area (object handlers above all) fits in the game bank.
Outputs in `build/tools/grind/bytes/`; nothing here touches `min/` or `build/min/{e,o}`.

    python3 tools/grind/analyse.py --out build/tools/grind/bytes/an          # ~90 s: the static analysis of the build as it is
    python3 tools/grind/bwindows.py --pcprof PCPROF [--loops N]            # 4 s: 64-byte windows at a 32-byte stride
          # -> bytes/bwindows/b_NNNN.txt, windows.json, windows.md, windows.txt (PCPROF: an elkx pcprof dump of THIS build,
          #    e.g. a copy of build/min/stage/place2/prof/pc.N.bin, the whole recording's first N loops; --loops from its name)
    # review: one Sonnet reviewer a window; its whole prompt is  tools/grind/BRIEF-bytes.md + bytes/bwindows/b_NNNN.txt;
    #         its answer (a JSON list) saved as build/tools/grind/bytes/proposals/b_NNNN.json
    python3 tools/grind/bapply.py --chunk 25 --jobs 3 build/tools/grind/bytes/proposals/*.json
          # chunks gated in parallel private trees (apply.py --gate 3000: ~3.5 min a gate), then the union gated once in
          # bytes/apply/final; its last gate line gives the bank's and the cold area's free bytes (baseline: bank 18)

Every proposal of one batch must come from windows cut from the same sources: after a batch is installed in `min/`, run
`analyse.py` and `bwindows.py` again before the next.  The windows cover game/exile.6502 (MIN side), gfx, part, sndg,
redraw, wpub, sndc (bank and cold); not low, low2 (the stub), the loader or the UI.  Each window carries the analysis,
the profile's cycles and executions a loop, the labels and who enters them, other references to them (data reads,
address taken, label+N, SMC), labels named by the harness and the placement lists, the analyser's mechanical findings
(df/findings.py's and, sharper, ones read from the range states), and the transfer targets with their annotations.

Changes made for it: `mkbuild.sh` passes main/build.sh's VWM/SUBSQ/VW* defines (the patched assembly failed without them);
`df/model.py` models only the game's own images (the UI overlays AUXUI, SUPER, BOOT, assembled after GAME over the same
addresses, had broken 7,520 records) and merges images that share a segment (SND, SND1, LOW); `apply.py` edits part,
sndg, redraw, wpub, sndc too (plainly) and matches lines ignoring trailing white space.  After a batch that moves code,
check the support search's loop still sits in one page (plan 78.4, `build/min/stage/place/tools/cross.py`).

Round 2 (2026-12-14, on the install of plan 82; work in `build/tools/grind/bytes2/`).  Round 1's defect (plan 82.1): two
reviewers' identical edit (overlapping windows) was applied twice, the second copy at ANOTHER place with the same lines, and
only a whole-recording run found it.  So:

    python3 tools/grind/analyse.py --out build/tools/grind/bytes2/an
    python3 tools/grind/bwindows.py --grind build/tools/grind/bytes2/an --out build/tools/grind/bytes2 \
            --pcprof build/tools/grind/bytes2/prof/pc.10000.bin --loops 10000
          # the profile: the play-through on the installed build, half the 68 worst windows (g82/prof-worst-gb.bin,
          # 10,245 loops), half the 40 random windows (bytes2/prof/run-rand.sh -> prof-rand-gb.bin, 5,880 loops), scaled
          # to 10,000 loops; not loopkeys.bin's recording, which never goes underground
    python3 tools/grind/bapply.py --out build/tools/grind/bytes2/apply --windows build/tools/grind/bytes2/windows.json \
            --chunk 25 --jobs 3 build/tools/grind/bytes2/proposals/*.json
    sh tools/grind/bfinal.sh build/tools/grind/bytes2/apply/final/port

* `apply.py` locates every proposal ONCE, on the sources as they were when the windows were cut: `original` must be the
  lines `lines` states (white space aside), else refused, never searched for elsewhere; exact duplicates (same lines, same
  replacement) dropped; of overlapping proposals one kept (most bytes, then a win, then the cheapest).  The edits never
  overlap, so any subset applies the same way (bottom up).  Tested on round 1's 166: the stray is "dropped: duplicate".
* `bapply.py` runs that check over the whole batch first (`OUT/check`), and with `--windows` refuses to start if min/'s
  sources are not those the windows were cut from.
* `bfinal.sh TREE` (bfinal.py): (a) the whole recording timing-neutral against section 78's `place/ref` (115,570 loops, trace
  and game_time) and (b) the 112 underground positions (`hot/gate-list.txt`, `hot/posrun.sh` TN) against the installed
  build's runs (`g82/runs/gb-tn`; POSREF/POSREFSYM to change), all paths absolute and every run under a timeout; prints
  `BFINAL PASS|FAIL` and where it diverged; on FAIL it bisects by proposal (groups applied alone to a fresh base, run only
  as far as the failure), drops the culprits, and re-gates the rest (gate.sh 3000, then (a) and (b)), up to 3 rounds.

Structural cuts (2026-12-15, plan section 84; work in `build/min/stage/g84/`).  The window grind was dry (round 3: 4 bytes).
Tools installed here from that work (each written against the installed numbering of that day; read its docstring first):

* `outline.py SRCROOT SPEC [--dry]` (env `MINB`, `MAXE`): rare runs (lines A..B of `game/exile.6502`, the numbering the
  analysis `build/tools/grind/bytes3/an` saw) moved, on the MIN side only, into blocks of their own `o_NAME` (a `JMP` in place;
  labels renamed `p_oNAME_*`; trampolines for branches out; entries kept as `JMP`s; split at block labels; refuses runs whose
  labels are read as data, IF/brace imbalance, insertion points that would push a branch out of reach or change area tag).
  The placement (`repick3.py`) then decides where each block lives.
* `outverify.py OLD_E NEW_E SPEC`: every moved instruction against the old build's, operand and target (0 problems required).
* `remap2.py OLD_E NEW_E PROF OUT`: `remap.py` with every label an anchor wherever it lives (bank, cold area, low): a block
  moved between the bank and the cold area keeps its counts (`remap.py` loses them).
* `fixo.py OLD_E NEW_E SPEC OLDPROF REMAPPED OUT`: the outlined copies take their runs' counts in a remapped profile.
* `repick3.py`, fixed twice: a DATA run already in the cold area counts as cold (the bank's room was overstated by the
  2,638 bytes of tables moved in plan 82), and the new `banked.txt` keeps every lowhot-tagged block the pick leaves in the
  bank (it dropped those the old list had already banked: they went cold unseen).
