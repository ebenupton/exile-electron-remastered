# port4 NOTES (running log for the implementation agent; read this first after any restart)

Directive (user, 2026-12-21): tidy rebuild of Electron Exile: four banks by role (game / tile / spr / hot) + cold in main 1 MHz RAM,
game source = original + per-routine Area tags, emitted twice (hot -> game bank, cold -> main), + numbered small patches; then perf
patches; re-pick hot code and sprites from the enhanced playthrough; no rearchitecting; aim 10% faster than port @ 5968c52.
Rules: no push, no deletes outside port4, no rm -rf through symlinks, no jsbeeb, kill only own PIDs, df check (stop < 15 GB), "the man".
Never touch /Users/ebenupton/exile/port (baseline), autoplay/pin3. Web server PID 58524 is the coordinator's.

## State of the tree
- Commit 1: baseline import of port@5968c52 (min pf sp src tools world harness) + private elkgame copy `ek/` (no .git, no roms link).
  Build: `sh sp/build.sh && ELKGAME=$PWD/ek sh pf/build.sh && PFBIN=build/pf/PF.bin SPBIN=build/sp/SP.bin sh min/build.sh`
  -> byte-identical to the installed images (checked 2026-12-21).
  build/ inputs copied from port/build: elk-*.bin, elk-symbols.txt, pf/, world/, sprite-combos.json, min/{init.bin,loopkeys.bin,sprites.json,elkx};
  build/min/otrace.bin is a SYMLINK to port's (128 MB; never rm -rf build/min through it... it is a file link, rm is safe).
- bench/: env.sh (paths), snap.sh NAME (keep the build as build/stage/bench/tree-NAME), posset.sh KIND NAME [rt|tn] [J]
  (KIND w = 108 windows with loggers, b2 = 112 underground, b4 = 30 endgame), o4an.py SETA SETB (sets by name = w-NAME, or abs dir),
  posan.py LIST DIRA DIRB x x.  Emulators: port's delta/emu/elkx-o4 (rt) and s43/tn/elkx (TN), read only.  Shared harness bench/h/elkrun.mjs
  (ROOT inside it still points at port for otrace/keys defaults: read only).
- Baseline reproduced exactly from port4 (set "base"): W 3.426 / 5.387 / 11.957 / 14.562 (max 16); B2 4.098 / 10.976 / 13.676; B4 6.248 / 13.568 / 16.000.
  108 windows take 70 s (J=7); b2+b4 140 s.
- docs/perf-inventory.md: the helper's inventory of every perf suggestion in the record (status, worth, prerequisites).

## Plan (see docs/plan.md once written)
1 survey/plan  2 structure (banks by role, tagged two-pass source, patch series)  3 perf patches  4 re-pick  5 finish.

## Log
- 2026-12-21: tree created, baseline built identical, benches reproduce the delta report's figures.
- game/exile.6502 is now THE game source: Electron only (MIN flattened), sticky `; Area:` tags hot/cold/low/common (cold = main memory;
  internally streams' "lowhot": AREAMAP=cold=lowhot in min/build.sh).  cold.txt/banked.txt/hot.txt no longer read.  Images byte-identical.
  tools/retag.py SRC STREAMS_TXT OUT [COLDLIST] rewrites the tags (re-pick path).  min/exile.6502 is kept ONLY for the oracle build.
- Patch series plan: game/orig.6502 = pristine original; game/series0/{base,target,tagged}.6502 + hunks.json = the carry-over snapshot
  (base = orig flattened SRAM=0; target = game source without tag lines at commit 3; 594 hunks).  A helper agent is classifying the hunks
  into named patches -> build/series/classify.json + patches-draft.md.  Then: tools/series.py to emit game/patches/NNN-name.diff so that
  orig + series == game/exile.6502 (check), later perf patches appended as real diffs.
- Bench timings: TN whole recording ~22 min (bench/tn.sh NAME v); `bench/vbuild.sh NAME` builds the VWM=1 tree.
- SERIES DONE (carry-over): game/patches/ (64 diffs + series.json), `python3 tools/series.py check` PASSES.  New game patch workflow:
  edit game/exile.6502 -> build/gate/measure -> `python3 tools/series.py new NNN-name "Title" "Desc" ["worth"]` -> `series.py doc` -> commit.
  (`refresh` rewrites the last patch.)  Carried patches' intermediate states are not guaranteed to assemble (hunks grouped by idea).
  Helper's caveats on the classification (mixed hunks etc.) are in game/series0/classify.json "mixed" and patches-draft.md.
- gate/whole.sh [N] = min/grind/gate.sh on the tree (oracle bins, oracle trace, kbtest, VWM=1 vs clip/tn-c12 reference, pictures, pfid).
  3000 loops: GATE PASS, 2 min.  All tool ROOT paths in min/ sp/ pf/ harness/ world/ tools/ re-pointed to port4 (bench/h still reads port).
