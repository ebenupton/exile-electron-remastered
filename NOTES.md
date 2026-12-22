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
- TN whole recording on tree-basev: IDENTICAL to clip/tn-c12 and to the oracle variant (eq/otrace-eq.bin); free_cycles 3,199,657,853
  (= the delta report's).  game_time vs pm/tn-f5 differs since d6 (expected; not a gate).  20 min.
- gate/quick.sh NAME (eqstick rt/tn, fxt A/B/C, uiflow x4 SECOND=1; 3.6 min): all PASS on base.  gate/posab.sh NAME [BASE] (112 positions TN
  vs tree-BASEv; needs bench/vbuild.sh NAME first).  STILL TO PORT: tools gate (sp/pf unit tests, pslot/pstep/pmake/pcal/jcal), edge sweep
  301-360, save/restore proofs (o5-aux/proof.sh), firstloop/titletime/worldtb.  Source scripts: port/build/min/stage/o5-aux/{gate,etsweep2,p2b,proof}.sh.
- DO NOT rebuild build/min/e while a gate/quick.sh or gate/whole.sh is running (they read/build the live tree); bench/* use snapshots (safe).
- Profile: bench/prof.sh NAME; bench/profan.py NAME [TOP]; per-label dump build/stage/bench/prof-base/labels.txt.
  Findings: variable time ~12.4K cycles a field; game logic 30.7K/48.4K a loop (rand/worst); idle particle-unit pads 13.5K/22.8K a loop
  (3.7K a field burnt); tail queueing qu_* ~2K a loop; jobs kj_* ~5K (in units, free); particles' thunk th_po ~730 (slot time).
- Analysis helpers launched 22:40 (read-only; write only build/stage/an-logic, an-tail): logic hot spots; executor/tail/sound/d6.
- P01 map-in-spr committed (main memory 985 free; +0.10%).  bench/measure.sh NAME [PREV] = snapshot + windows + B2 + B4 + table (5.5 min).
- E2' IN PROGRESS (uncommitted at 23:5x): the plot logic (sp_po, e_view, sp_eb, plot_sprite) moved from the hot bank to the spr bank:
  new sp/pl.6502 (AUX, after the particles, entry SPR_PO=&AAB0; part of PAX.bin), hot entry &8003 = sp_act (X: 0 show, 1 ensure, >=&80 sp_dr),
  thunk TH_ACT (TH_AX+46, same bytes in SP and AUX), TH_SPDRAW pages AUX (loader ld_th X=3..0, TH_SPDRAW+1 = ld_bank+3), shared zero page
  SH_FLIP &5B, SH_TW..SH_TB &5C-&5F, ev_g &60; mkbanks copies TH_AX..&BF1F and TH_FG into AUX; mksp prep writes build/sp/swl.6502.
  Top-level ./build.sh (sp, pf with ek, min).  min/build.sh now defaults to build/pf/PF.bin, build/sp/SP.bin; stored images moved to
  build/old-images (untracked).  State identical on 3000 loops; first try had 6 wrong pictures (SH_FLIP not set on the ensure path: fixed,
  re-gating).  TO DO for E2': sp/ebtest.py (tests sp_eb in SP.bin: re-point to PAX/AUX), edge test symbols (SP_PO, PLOT_SPRITE, P_VL slots),
  raise HOTBYTES in sp/mksp.py (sprite bank 729 free), measure, TN+posab, commit.
- Logic helper's report: build/stage/an-logic/REPORT.md + NN-*.md (12 proposals, ~865 rand / 1,525 worst cycles a loop; exact code each).
  Tail helper still running (an-tail).
- E2' status 23:2x: 3000-loop gate PASS (state identical, pictures 0 wrong), ebtest 0 wrong (re-pointed to PAX.bin), edge 301-306 clean on
  the rebuilt elkx-et (PLSLOT; port's elkemu/ imported for min/h/mkelkx.sh), HOTBYTES 9250 (97 images, 90.1%).  Measuring as set "e2".
  docs/engine-patches.md written (E1, E2).  Still to run before committing E2 as done: bench/vbuild.sh e2 + bench/tn.sh e2 v + gate/posab.sh e2.
- Tail helper's report: build/stage/an-tail/REPORT.md + NN-*.md.  Its ranking (cycles a loop rand/worst): 01 tail-less stub 350/575;
  02 sheet jobs in AUX's unit 220/600; 03 span vars back at 2 MHz 165/172; 04 tick in idle units 260-370 (bound 1,170/2,290);
  05 rows queued directly 135; 06 quiet tick 110; 07 ct_used 2 MHz 69; 08 particle staging 46; 09 223 unused SP bytes (&825C-&82FF,
  &80BB-&80F5); 10 short rows queued 100/180.  d6 publish waits cost a whole field each but only 0.031 a loop (~0.9% of fields).
- My own candidate C: a "fully inside the view" fast accept in the plot logic (sp/pl.6502): plot logic is 1,423 cycles a loop for 2.35 plots
  (4 axis passes of ~83 + 2 ps_size); when the object's old and new images are clear inside both views the outputs are known.  Est. 600.
- Budget reality: logic helper ~800 (2%), tail helper ~1,400 (3.2%), C ~600, tick bound +900: about 7-8% in sight; 10% needs all of it
  plus the re-pick.  Bigger untried lever (not attempted: needs real hardware, conflicts with sound): later-interrupt.md's cassette timer.
- ORDER NOW: finish/commit E2; then logic patches (an-logic 05, 02, 06, 11, 08, 09, 01, 04, 03, 10) one at a time (3000 gate + windows each,
  TN+posab every few); then tail 01, 03, 05, 07, 08, 06; then C; then sheet jobs / tick in units; then re-pick; then tree layout + docs.
- 23:4x STATE.  Committed: E2 + P02 (loop start direct) + P03 (width-loop-x, -0.17%).  TN e2v + posab e2 running in background
  (results: build/stage/bench/tn-e2v.out, posab-e2.out).
  P04 (an-logic 02, cwld open fast path): posab 0/112, windows -0.34% (3.419/5.376/11.919/14.500 = -0.21% vs base): source saved as
  build/stage/lp/before-p05.6502, NOT YET in the series/committed.
  Queue running (bench/lpq.sh p04 p05:- p06:08 p07:09 p08:06): p05 = an-logic 11 (x loaded last), p06 = 08 (memo hit skips intro test),
  p07 = 09 (probe reorder), p08 = 06 (plot_object fallen into).  Sources build/stage/lp/pNN.6502; results build/stage/bench/lp-pNN.txt.
  BOOK-KEEPING TO DO when results are in: for each kept N in order: cp build/stage/lp/N.6502 game/exile.6502; tools/series.py new
  PNN-name ...; git add game docs; commit (engine files in the working tree hold T1, uncommitted: do not `git add -A`).
  Then restore game/exile.6502 = build/stage/lp/p08.6502 (+ later edits).
  Edit script for the logic proposals: build/stage/lp/apply.py NN (05 02 11 08 09 06 04 defined; 04 = side-collision constant, not yet applied).
  NEVER use pkill; kill own PIDs only.  Foreground commands are backgrounded after 180 s: use `until ...; do sleep 4; done` waits.
- T1 (an-tail 01, tail-less stub) implemented in the working tree: sp/mkvars.py (W_w @&2F01), pf/ipc.6502 (SP_EXEC2 &80F3, LW_WW, XB_NT),
  sp/dx.6502 (sp_exec2, sx_p/sx_t/sx_c), sp/sp.6502 (JMP sp_exec2 at &80F3), min/low2.6502 (lw_nt -> lw_ntx), min/lowsd.6502 (lw_ntx).
  Builds; gating (3000 + lwtest) in background.  Then: tools (pslot/pcal/kbtest), windows, edge sweep (late fields), commit as E3.
- 00:1x (22 Dec) STATE.  Committed through E4: -1.97% vs base (3.358 / 5.290 / 11.907 / 14.562; torn 1.43% - limit 1.38%: to fix).
  Series: P01..P08 (check passes).  docs/engine-patches.md has E1..E4.  TN e2v: identical to reference + oracle variant.
  gate/all.sh t23 running: tools ALL PASS, quick (eqstick/fxt/uiflow) see build/stage/gate/t23/quick.out, TN t23v + posab t23 running,
  edge 301-360 running on the LIVE tree (do not rebuild until build/stage/gate/t23/live.done).
  NEW: gate/gtree.sh NAME makes a private re-rooted copy (build/stage/gt-NAME) so tools+edge no longer block the live tree; gate/all.sh
  uses it from now on (live.done appears after ~1 min).  Old gt-* copies can be deleted (rm -rf build/stage/gt-NAME: they are inside port4).
- Applied to the SOURCE but not built/measured yet: C1 fast accept in sp/pl.6502 (build/stage/lp/apply_c.py), test sp/fatest.py (new).
  Next in line: build -> python3 sp/fatest.py -> gate 3000 -> bench/wm.sh c1 t23 -> commit as E5.  Then apply.py 04 (P09 side collision).
- Ideas queue (with my estimates): S = support scan x-prefilter unrolled with CPX/CPY abs (design in my head: X = x-2, Y = x+1, chain of 16
  "CPX object_stack_x+k : BCS next : CPY object_stack_x+k : BCC next : LDY #&F0+k : JMP sk_hit"; re-entry after a rejected hit through a
  16-entry jump table from consider_next_support; wrap cases x<2 or x>=&FE fall back to the rolled loop by patching; ~350 cycles a loop,
  ~290 bank bytes); an-logic 01 sound tick inline (208/485; needs a sound-identity check: tools/sndcmp.py in port's stage "st"?), 03
  (support scan page crossing: superseded by S), 04 (ready), 10 (gw_slow SMC: medium risk, skip unless needed); an-tail 05, 08, 06, 10,
  02 (sheet jobs), 04 (tick in units).  WST tables (768 B main: 966 free now), gravity tables (300 B).
- 00:5x STATE.  Committed through E8 + P10: -3.60% / -3.35% / -2.55% / -2.58% vs base (3.302 / 5.207 / 11.652 / 14.188), torn 1.37%.
  Kept so far: E1 P01 map-in-spr (+0.10); E2 P02 plot logic to spr (+0.21); P03..P08 logic (-0.9 together); E3 tail-less stub (-0.82);
  E4 span vars 2 MHz + ct_used (-0.56); E5 fast accept (-0.75); E6 vw_make first part to spr (+0.09, +276 bank bytes); P09 side collision
  (-0.31); E7 sound tick inline (-0.46/-0.72/-1.36/-2.14); E8+P10 quiet tick (-0.25).
  Full gates passed on t23 (=E4): TN identical (free cycles -3.96%), posab 0, tools, edge 301-360, eqstick, fxt, uiflow x4.
  gate/snd.sh NAME [REF] = sound write-sequence gate (gate/snd/fxcap.py pokes &F9 = snd_act).
- IN FLIGHT: lpq e9 (vw_make's game part to the cold area: min/vwe.6502; bank 338 free, cold 815 free) and lpq p11 (the unrolled
  support scan from build/stage/an-scan: new_scan.inc replaced old_scan.inc in game/exile.6502; bank 31 free; pre-scan source saved as
  build/stage/lp/before-scan.6502).  Results: build/stage/bench/lp-e9.txt, lp-p11.txt.  If p11 is kept: series new P11-support-scan-unrolled.
- Helpers' outputs: build/stage/an-wst (WST ready: apply.py/wst.diff/layout.diff/mkwst.py; only ~73/134 cycles for 822 B of main: low
  priority), build/stage/an-scan (scan: ~500/580 cycles).
- TO DO NEXT: tail proposals 05 (rows queued directly), 08 (particle staging), 10 (short rows), 02 (sheet jobs), 04 (tick in units);
  torn% watch (limit 1.38%); WST; then full gates (gate/all.sh), B2/B4 (bench/measure.sh), re-pick (hot set + tags), tree layout, docs.
- 01:3x STATE.  Committed: E9 (vw game part cold), P11 (scan unrolled, -1.08%), E10 (fast accept moved views, -0.26%), E11 (glue to cold).
  Now: 3.261 / 5.166 / 11.720 / 14.188 = -4.81% / -4.11% / -1.97% / -2.58% vs base; torn 1.37%; game bank 78 free (VWM=1 build needs 12
  more than the product build: keep >= 20 free), cold 780ish free, spr 268 free, hot 19 + gap (~76 at &82B3, 56 at &80BB).
  Sound gate fixed (LFSR pinned in gate/snd/fxcap.py); e8, e11b identical to base.
  Tried/dropped: settled-silence tick fast path (-0.07%); moving warm cold routines to the bank (blocked by cross-area branches;
  mx_sync must stay in main memory since P02: it pages banks).  WST (an-wst) needs 822 B of main (not enough room now): dropped.
- NEXT: an-tail 05 (qu_nx part) + 10, 08; sheet jobs 02; then full gates (gate/all.sh NAME) + bench/measure.sh; HOTBYTES tune; tree
  layout by bank; docs (README, memory-map, engine-api, REPORT).  If budget remains: tick in units (an-tail 04).
- 02:3x STATE (22 Dec).  HEAD: E14.  3.251 / 5.154 / 11.634 / 14.250 = -5.09% / -4.33% / -2.70% / -2.15% vs base; torn 1.30%; never 0.
  Since the last note: E12 (rows queued directly + others' short rows, HOTBYTES 9100, -0.29%), E13 (particles' clip, -0.08%),
  E14 (XB_BIG 165: torn 1.41 -> 1.30).  Dropped: waited-op-first (E15), XB_SAFE 165, settled-silence tick.
  fin1 (= E11) full gates: TN identical, free cycles 3,005,982,233 (-6.05%); posab 0; quick all PASS; edge 301-360 clean; tools OK except
  pslot_t in the gate COPY ("no slot: @timeout": rerun live: at E13 live it was 1040/0); proofs running (build/stage/gate/fin1/proof-*).
  fin1 full measure: B2 -4.33% / -2.25% / -1.72%; B4 -2.80% / -2.35% / -1.56%.
  gate/whole.sh must be run on the LIVE tree at the end (it is not in gate/all.sh); the ORACLE build needs min/gfxc.6502 min/vwe.6502
  in its glue list (done).
  Docs written: README.md, docs/memory-map.md, docs/engine-api.md, docs/engine-patches.md, docs/patches.md (auto), docs/plan.md.
  STILL TO WRITE: REPORT.md (final table, gates, decisions, open items).
- HELPERS RUNNING: (1) sheet jobs implementation in the private copy build/stage/gt-sj (will leave SJ.patch + SJ-REPORT.md there):
  UNTIL IT REPORTS DO NOT EDIT sp/part.6502 sp/pa.6502 sp/ax.6502 sp/plot.6502 sp/sp.6502 sp/path.6502 sp/costs*.6502 sp/dx.6502 in the
  live tree (its patch must apply).  (2) logic round 2 analysis -> build/stage/an-logic2/ (current profile: build/stage/bench/prof-e14/labels.txt).
- Tick in units (an-tail 04) not attempted: the one >1% item left; needs a private copy + timed code; do after sheet jobs if at all.
- Directory re-layout (game/ tile/ spr/ hot/ main/) NOT done: files' banks are in docs/memory-map.md; say so in the report.
- fin1 (= E11) proofs: PROOF PASS at 3000, 20000, 60000, 100000.  So the complete gate set passed at E11 except the whole-recording gate
  (running now on E14, live tree: build/stage/gate-whole-e14.out) and pslot_t in the copy (transient; passes live).
- REPORT.md must be written with a shell heredoc (the Write tool refuses that file name); a full draft's content is in my
  conversation at 02:5x: sections Structure / Patches made here / Measurement / Gates / Open and decisions.
- 03:0x.  Sheet jobs helper DONE: built and gated in build/stage/gt-sj, only -0.09% mean / -0.13% worst (torn 1.26%, most fields 16 -> 15),
  uses nearly all spare bytes (hot 42 -> 16, AUX 264 -> 36).  NOT MERGED (my call: tiny gain, a second queue and a new timed way);
  patch + report kept in experiments/sheet-jobs/.  The copy build/stage/gt-sj can be deleted when disk is needed.
- Tick-in-units helper RUNNING in build/stage/gt-tk (will leave TK.patch + TK-REPORT.md).  Until it reports avoid editing: sp/part.6502
  sp/dx.6502 sp/sp.6502 sp/path.6502 sp/costs*.6502 min/sndg.6502 min/snd*.6502 min/lowsd.6502 min/low2.6502 (small additions to
  pf/ipc.6502 are fine).
- Logic round 2 helper RUNNING (build/stage/an-logic2).
- Idea ready to build when the live tree is free (it is locked while build/stage/gate-whole-e14.out is being made): "M1" skip the
  loop start's hot-bank call when nothing is dirty: mx_sync (game, cold) calls the hot bank only if LW_WW != 0 or the man's block
  is in the other palette (new main-memory byte MX_ST = mx_in, written by sp/po.6502 mx_go); the loop tag flip in sp_dr is only
  needed while ops are outstanding (reasoned in my notes: no outstanding D_c tags when W_w = 0).  Est. ~95 cycles a loop.
- 04:2x STATE.  HEAD: P19.  3.216 / 5.100 / 11.503 / 14.062 = -6.13% / -5.33% / -3.79% / -3.43% vs base; torn 1.31%; never 0.
  Since E14: P12-P17 (logic round 2: an-logic2 03 04 05 06 08 02), P18+E15 (mx_sync skips the hot bank when nothing is dirty),
  P19 (write-back group: an-logic2 01, audit in docs/audits/).  All: posab 0 of 112.
  Whole-recording gate PASS at E14 (115,570 loops); proofs PASS at E11; B1 at E14 -3.99% / -1.81% / -3.15%.
  Not applied from an-logic2: 07 (tables off the page edge, 18/25, needs convert_to_coronium_boulder unmarked), the &13/&3F stores
  (would need the trace's ignore list widened: no), gw_slow's SMC (unproven).
- RUNNING: tick-in-units helper in build/stage/gt-tk (TK.patch, TK-REPORT.md when done).  gate/all.sh fin2 + bench/measure.sh fin2 on P19.
- After the tick helper: decide/merge; final: gate/all.sh + gate/whole.sh (live) + bench/measure.sh + bench/b1.sh + gate/snd.sh;
  REPORT.md (by heredoc); disc image path build/min/e/exile-min.ssd (copy to port4/exile-min.ssd? it is under build/, untracked).
- 06:xx STATE.  HEAD: E17.  3.161 / 4.963 / 11.019 / 13.312 = -7.74% / -7.87% / -7.84% / -8.58% vs base; torn 1.30%; never 0.
  E16 + P20 (the sound tick in the long slot's idle units; tables in main memory): helper's TK.patch merged; MX_ST moved to &2F05
  (it clashed with SQ_N at &2F03: 33 positions differed until fixed).  E17: handed-over tick's charge.  Dropped: silent tick with one column.
  Gates at P19 (fin2): all PASS (TN identical, free cycles 2,960,706,905 = -7.47%; whole.sh GATE PASS 115,570; proofs PASS).
- RUNNING: (1) tick round two helper in build/stage/gt-e17c (TK2.patch / TK2-REPORT.md); (2) logic round three analysis
  (build/stage/an-logic3/*.diff); (3) gate/all.sh fin3 + whole.sh + measure fin3 on E17 (checkpoint for the final report).
- Do not edit meanwhile: sound files, sp/part.6502, sp/dx.6502 (tick helper); game/exile.6502 is free once whole.sh is done.
- 09:xx STATE.  HEAD: P27 + E19.  3.149 / 4.958 / 10.975 / 13.438 = -8.08% / -7.96% / -8.21% / -7.73% vs base; torn 1.26%.
  Since E17: whole.sh on E17 FAILED particle fidelity (wind 0.81 < 0.85).  E18: tick round two (C2 + A of TK2; C1 not taken) and a
  guard in sq_del (later removed).  P21-P27: logic round three (an-logic3: all seven; -1.07%); pfid failed again (0.80): the game's
  speed starves the particles' pass in scrolling scenes.  E19: pq_wait (a new loop waits while >= 10 particles of the pass are to
  step; PQ_PS written by the new-pass unit, KP_NEW 378).  LESSON: an SEI window in the foreground upsets the units (pstep_t/pmake_t
  wrong): page with cur_bank instead.  gate/pfid.sh runs the fidelity check alone (needs the live tree; ~3 min).
  pfid is noisy (+-0.03) and falls as the game gets faster: check it after every speed patch from now on.
- RUNNING: gate/all.sh fin4, gate/whole.sh, bench/measure.sh fin4, gate/snd.sh fin4 (final set).  Then bench/b1.sh, REPORT.md.
- Bytes: game bank 21 free (VWM build 9), cold 375, hot 38 + 51, spr AUX pieces small, tile 839 + 21.
- Not done / ideas left: TK2's C1 (sq_del in the game bank, -0.16%, 39 bytes); a pass started from the foreground (saves a unit a
  loop); particles two a unit; partial hand-over; an-logic3's page pads (9-11 bytes for ~18 cycles).

## ROUND TWO (coordinator's message, 2026-12-22, after the first final report at -8.08%)
Target still 10%. Same rules and gates (pfid on every speed patch: gate/pfid.sh), one implementation stream, commit each kept step,
update REPORT.md and dist/exile-electron.ssd at the end.  In this order:
 1. BYTES FIRST: grind the game bank (21 free).  (a) re-evaluate the 64 carried patches (bytes for little gain, obsolete: drop or
    shrink); (b) data / rare code to the cold pass (main 375 free, spr 264, tile 839); (c) size optimisation of hot code, trace-
    identical.  Then spend: C1 (sq_del in the game bank, -0.16%, 39 bytes: build/stage/gt-e17c/TK2.patch has it), byte-blocked logic
    proposals, a fourth logic round on the heaviest windows.
 2. RE-PICK properly, on the FINAL code, weighted to the heaviest frames: code (placement pick on a fresh profile; before/after
    cold-code cycles mean and worst) and sprites (re-rank by heavy-frame draw counts x (cold - hot cost per draw); tighten blitter
    data / the man's block to admit more images; measure).  Method and tables in docs/repick.md even if little moves.
 3. THE OPEN 2%: publish waits (883 cycles a loop), particle capacity in scrolling fields (buys back E19's wait), where each
    field's cycles go now (idle unit padding: was 3.7K a field), what else can use it.  No weakening of pfid or any gate.
 4. DIRECTORY LAYOUT by role: game/ tile/ spr/ hot/ main/ (+ tools, gate, bench, docs); builds byte-identical across the move
    (prove); fix script paths; remove leftovers of the old build.  Carried patches: regroup where cheap into coherent diffs with a
    sentence each; say which are not individually buildable.
 5. FINAL: all gates, full table vs 5968c52, REPORT.md, dist/exile-electron.ssd; clean build/stage (own files); disk > 15 GB.
 Report: table, kept/dropped with numbers, what is open; say plainly if 10% is not reached and what the gap would take.
- Round two started.  Three helpers RUNNING (do not duplicate; the live tree is mine, they work in copies / read-only):
  (1) byte grind of the game bank in build/stage/gt-by -> BY.patch-NN-*.diff + BY-REPORT.md (incl. a verdict on each carried patch);
  (2) field-cycle breakdown, publish waits, particle capacity -> build/stage/an-field/REPORT.md (+ patches; may use gt-af);
  (3) hot sprite re-pick in build/stage/gt-rp -> RP-REPORT.md (to become docs/repick.md) + RP.patch.
  gate/gcopy.sh NAME makes a complete built private copy (build/stage/gt-NAME).
  While they run: nothing in the live tree is in flight.  Next for me: merge (1) step by step (posab + wm + pfid), then C1 from
  build/stage/gt-e17c/TK2.patch (sq_del in the game bank), then logic round four on the fin tree; then (2), (3); then the
  directory re-layout (step 4) LAST before the final gates (it touches every path: do it when no helper copy is outstanding).

## NEW RULINGS (user, 2026-12-22, verbatim): "Relax particle fidelity bar in worst scenes; eval if we can squeeze to (say) 12
## particles in long slot; eval padding of other jobs to particle size; eval cross bank thunk approach; relax my stipulation about
## plot logic location."
Coordinator's reading; fold in at safe points; write the four evaluations up in docs/evals-1222.md (numbers, decision, built):
 1. Fidelity bar relaxed in the worst scenes: a concrete rule, gate/pfid changed to it, E18 guard / E19 wait re-evaluated; report
    fidelity per scene before/after and the speed bought; ordinary scenes must not degrade.
 2. 12+ particle units in the long slot instead of 11: where the cycles come from; build and measure if it fits.
 3. Padding of other jobs to particle size: real work per unit by job type against 506; alternatives; build the best if it pays.
 4. Cross-bank thunks: crossings a loop / a field by pair of banks, their cost, cheaper schemes; build what pays.
 5. Plot logic (and any support function) wherever fastest overall, by measurement incl. the hot-set consequence; document each
    exception to the roles in docs/memory-map.md.
 Everything in ROUND TWO still stands.  Target 10%+.
 My plan: (1) myself now (wind is the particle-worst scene: fast scrolling loops, not heavy loops; heavy loops have many fields so
 the pass keeps up); (2)(3)(4) added to the field helper's brief; (5) cost model from the field helper's thunk counts + the re-pick
 helper's bytes-for-images figures, then build.
- User ruling (verbatim): "Apply anything you find autonomously": build, gate, measure and keep whatever pays, without asking;
  record each in docs and the final report.
- Evals 2, 3, 4 (12 units, job padding, thunks incl. the plot logic's place) sent to the field helper as additions (it builds in gt-af).
- Eval 1 in hand (live tree): wind's bar 0.85 -> 0.70 in min/h/pfid.mjs (thrust stays 0.9), PQ_WT 20 (the wait a safety net).
- HEAD E21: 3.111 / 4.910 / 10.969 / 13.250 = -9.18% / -8.86% / -8.26% / -9.01%; torn 1.28%; pfid thrust 0.98 wind 0.81 (floor 0.70).
  Field helper DONE (docs/audits/field-cycles-1222.md): idle units 2,705 cycles a field still but unusable (jobs must fit the
  next window); evals: 12 units not worth (532 a unit, pads 66), padding is fixed time, crossings 260/440 a loop; plot logic back
  to hot = a wash; fast accept in the GAME bank ~75/125 a loop for ~200 bytes (wants the byte grind).  Game bank now 35 free.
  Still running: byte grind (gt-by), sprite re-pick (gt-rp).  To write: docs/evals-1222.md sections 2-4 from the audit file.
- HEAD E22 (sprite re-pick merged; docs/repick.md): 3.099 / 4.857 / 10.714 / 13.000 = -9.53 / -9.85 / -10.39 / -10.73%; torn 1.05%; pfid 0.97 / 0.77. Hot bank 2 bytes free (HOTCAP in sp/mksp.py is the knob). Waiting: byte grind (gt-by). gt-rp, gt-af, gt-e17c, gt-fin4 can be deleted.
- HEAD E23: 3.095 / 4.848 / 10.665 / 13.062 = -9.67 / -10.00 / -10.81 / -10.30%; torn 1.08%.  P28-P34 byte grind merged (game bank
  805 free; cold area 114; docs/audits/P28-P34-byte-grind.md has the verdicts on the carried patches).  E23 = C1.
- RUNNING: (1) logic round four + placement re-pick analysis -> build/stage/an-logic4/ (A-placement.diff/.md, NN-*.diff);
  (2) fast accept / plot logic in the game bank, built in build/stage/gt-fa -> FA.patch, FA-REPORT.md.
  Both compete for the game bank's bytes: apply (2) first if it pays (cycles per byte), then A, then B's diffs through bench/lpq.sh
  (add pN functions for an-logic4 in build/stage/lp/apply.py as for an-logic3: _diff with the directory changed).
- THEN: docs/evals-1222.md sections 2-5 (from docs/audits/field-cycles-1222.md + FA report), docs/repick.md code section (from
  A-placement.md), tools/mapreport.py text (121 images, gap), the directory re-layout (step 4; do it with NO helper outstanding;
  prove images byte-identical before/after), carried patches' regroup/verdicts into docs/patches.md, final gates + REPORT + dist.
- RUNNING too: (3) directory re-layout SCRIPT developed on build/stage/gt-rl -> build/stage/an-layout/relayout.py + REPORT.md (run it on the live tree LAST, with no helper outstanding; then git add -A; prove md5s with an-layout/md5all.sh before/after).
- HEAD P41 + E24: 3.068 / 4.803 / 10.627 / 13.125 = -10.45 / -10.85 / -11.12 / -9.87%; torn 1.06%; pfid 0.98 / 0.84.  Game bank 69
  free, cold 627.  Round four all applied (P35 placement, P36-P41, E24 vwe).  FA (fast accept in game bank) NOT merged (experiments/).
- RUNNING: checkpoint gates fin5 (gate/all.sh, whole.sh, measure, snd, b1); the re-layout script helper (an-layout).
- LEFT: run relayout on the live tree (md5 proof), docs (repick.md code section from docs/audits/P35-placement-repick.md; memory-map:
  exceptions + 121 images; mapreport text; patches.md: carried patches' verdicts from docs/audits/P28-P34-byte-grind.md), final gates
  after the move, REPORT.md rewrite (table, kept/dropped, open), dist ssd, clean build/stage.
- THE TREE IS RE-LAID (commit "The tree re-laid by role"): game/ tile/ spr/ hot/ main/ common/ tools/ gate/ (h/, edgetest/, oracle/,
  elkemu/) bench/ docs/.  Old names min/ pf/ sp/ src/ world/ harness/ ek/ are GONE (ek is tile/ek; harnesses gate/h/*.mjs; costs in
  hot/costs.6502; ipc in common/ipc.6502; the link step main/build.sh; streams game/streams.py).  build/ output names unchanged.
  Images identical across the move.  Old helper copies (gt-*) and notes above use the OLD paths: translate.
  Checkpoint before the move (fin5 = same images): ALL GATES PASS; W -10.45 / -10.85 / -11.12 / -9.87%; B2 -9.96 / -10.53 / -10.32;
  B4 -12.89 / -11.56 / -7.81; B1 -8.81 / -4.86 / -7.35; TN free cycles 2,905,273,249 (-9.20%); torn 1.06%; waits 0.009 a loop.
- RUNNING: final gates on the moved tree (fin6).  LEFT: REPORT.md rewrite, dist ssd, clean build/stage, final message.
- Audit findings folded in (sizes.py, mapreport.py, docs; docs/explainer-memory committed as given; evals section 6).
- USER QUESTION (verbatim): "water is big; can you squeeze it somehow to fit the map lookup in there": shrink the water's share
  of the tile bank (and whatever else: tile has 33 free; the lookup is 2,662 bytes in spr &8000-&8A66) so the map lookup lives in
  tile.  Evaluate: (a) the water's two pages; (b) the lookup itself (1,024-byte map copy vs code vs tables; squeeze; code in tile,
  data elsewhere); (c) other squeezes in tile (line tails span, pads, unused elkgame parts, duplicated tables, is the map stored
  twice?); (d) cycles (crossings saved vs game-side calls paging tile).  Byte budget table; build the best if it closes (neutral
  speed that moves it is a win; a small measured cost may be acceptable: report); else say by how many bytes and the nearest
  alternative.  Do it AFTER the final gate set in hand (fin6) completes; then final gates + report again on the result.
- fin6 (the moved tree): ALL GATES PASS (TN identical, posab 0, whole.sh GATE PASS + pfid PASS, tools, edge 301-360, quick, proofs, snd); same figures as fin5. dist/exile-electron.ssd updated. REPORT.md NOT yet rewritten (still the -8.08% text).
- RUNNING: water / map-lookup-into-tile helper in build/stage/gt-wm -> WM-REPORT.md, WM.patch. REPORT.md rewritten for fin6 meanwhile (add the result after).
- E25 merged (water squeeze; tile 887 free; lookup stays in spr: 1,745 short). RUNNING: final gates fin7. Then: dist ssd from fin7, REPORT gate section says fin7, clean build/stage, final message.
- ROUND TWO DONE.  HEAD: E25 + final docs.  fin7: ALL GATES PASS.  W -10.45 / -10.85 / -11.12 / -9.87%; B2 -9.96 / -10.53 / -10.32;
  B4 -12.89 / -11.56 / -7.81; B1 (fin5, same game image) -8.81 / -4.86 / -7.35; TN free cycles -9.20%.  dist/exile-electron.ssd = fin7.
  build/stage cleaned (kept: base and fin5/fin7 sets, prof-by, the analyses an-*, lp/).  Helper copies gt-* deleted.
  Open list: REPORT.md "Open" and docs/evals-1222.md section 6.

## ROUND THREE (coordinator, after the -10.45% report).  Same rules, gates, apply what pays, one implementation stream.
 1. HANDLERS HOT (standing user rule: all object handlers in the game bank unless PROVEN dead; Chatter's at 1 MHz is forbidden).
    27 cold handler groups (1,957 bytes).  Free the bytes: another game-bank grind; rare non-handler hot code/data to main (688) or
    tile (887) / spr (486) where a crossing is already paid or the code is glue (E23/E24, gfx/part/sndg pieces: by cycles per
    byte); carried patches with poor verdicts.  Bring handlers back in order of run count and worst-case cost if woken (Chatter
    first among the never-profiled).  Report which stay cold with proof of death or the cycles at stake.
 2. B1 (whole-recording mean) is -8.8%: target 10% there too: ~450 cycles a loop on ORDINARY loops: profile B1's ordinary loops
    (logic, tail, fixed costs in a light loop; loops held at the two-field minimum; what pushes a loop that would fit two fields
    into a third; per-loop fixed overheads: loop start, publish, sync, keyboard, tick).  Then evals section 6's candidates and
    what the profile shows; tile's 887 bytes too.  RERUN B1 on the final build.
 3. HOUSEKEEPING: (a) docs/explainer-memory is mine now: re-run its snap.sh + gen.py on the final build (apply the helper's
    gen.py edit from the water work if needed), tools/mapreport.py computes totals itself (not from check.txt), tell the
    coordinator the page changed; (b) REPORT.md: the re-pick's in-sample caveat with an out-of-sample figure.
 Final: all gates, full table incl. fresh B1, REPORT.md, dist, clean stage; say plainly what was and was not reached.
- Round three: helpers RUNNING: (1) grind 2 + handlers hot in build/stage/gt-h2 -> H2.patch-NN-*.diff, H2-REPORT.md; (2) B1 ordinary-loop study in gt-b1 -> build/stage/an-b1/REPORT.md + patches. REPORT caveat (3b) done. TODO at the end: 3a explainer-memory regen + mapreport totals; fresh B1 on the final build.

## NEW USER DIRECTIVE (verbatim): "pick ten disparate frames from the worst 1% and go through them instruction by instruction
## looking for opportunities to save; in general a 10% saving on a worst frame is worth more than a 10% increase on an easy frame"
Re-weights round three: the HEAVY END FIRST, ahead of B1's ordinary loops (keep handlers-hot and housekeeping; B1's mean after;
never buy an easy-loop gain at a worst-loop cost).
 1. Ten loops from the worst 1% (fields a loop, final build, whole playthrough + B2/B4), genuinely different: cluster by what makes
    them heavy; one from each of ten clusters; list loop number, scene, fields, cycle split (logic / tail / slots / waits / idle).
 2. Full instruction trace of each loop (every instruction, cycles, foreground/interrupt, bank), read instruction by instruction
    by read-only helpers in parallel (one or two loops each; they write only build/stage/an-worst/NN): repeated work, calls to
    in-line, invariants, early exits, work for off-screen/unchanged objects, 1 MHz executions, crossings in bursts, erase+draw
    pairs that cancel, draws of unchanged images, cold-sheet draws, waits/idle while work is queued, discarded results.  Each
    finding: label, instructions and cycles saved in THIS loop, recurrence in the worst 1% and in all loops, bytes, risk.
 3. One ranked list docs/audits/worst-ten.md (weighted by worst-loop saving); implement one at a time (posab, pfid, windows;
    report own worst 1% / 0.1% and the ten loops' before/after fields and cycles for every kept patch); worst-loop savings that
    are neutral or slightly negative on the mean are acceptable: say so.
 4. bench/worst10: the ten loops as a standing bench.
 Final report: the ten loops' before/after table beside the usual one.
- RUNNING (3): worst-ten setup helper: picks the ten, makes bench/worst10/ (run.sh, positions, ref tables) and traces in build/stage/an-worst/NN (trace.txt, trace-annot.txt, README, summary). WHEN IT REPORTS: launch ~5 read-only reader helpers in parallel (two loops each, write only an-worst/NN/FINDINGS.md), then merge into docs/audits/worst-ten.md and implement one at a time (posab, pfid, wm, bench/worst10/run.sh).
- Worst-ten setup DONE: bench/worst10/ (run.sh NAME [PREV]: needs tree-NAME and tree-NAMEv; refs for base and fin7), traces in
  build/stage/an-worst/01..10.  Sum of the ten: 113 fields at base -> 102 at fin7; TN logic 866,657 -> 830,653.  Vertical-scroll
  clusters are 44% of the worst 1%; logic is the largest variable term in all ten; the playfield's tail next in vscroll loops.
- RUNNING: five trace readers (pairs 01+06, 02+05, 03+08, 04+07, 09+10) -> an-worst/NN/FINDINGS.md (brief: bench/worst10/
  reader-brief.txt).  Also still running: handlers-hot grind (gt-h2), B1 ordinary-loop study (gt-b1, an-b1).
  NEXT: merge findings -> docs/audits/worst-ten.md (ranked by worst-loop saving); implement one at a time; every kept patch:
  posab, pfid, wm, bench/worst10/run.sh NAME fin7.
- Reader 04+07 DONE (files being saved to an-worst/04,07/FINDINGS.md).  Top: (1) the tail's L-job record test after a vertical
  step (hot/dx.6502 xq_1/xl_rt): 82 cycles a drawn record, all misses; straight loop 37: ~1,100-1,260 a loop, 43 hot bytes;
  (2) ppl_2 (tile/pf.6502): palette number by linear search of 34 -> 256-byte inverse table: 1,060 in W04; (3) pt_v1: pf_try run
  at 4 window positions of 16 where 1 can fail: 570 a loop, -3 bytes; (4) closeness_loop first 8 turns = a byte move: 286-480, 22
  game bytes; (5) line-of-sight's first square the slow way 11 times (imp targeting): 1,900-2,850, ~120 bytes (cache of one);
  (6) q_locate's list order (mksp.py sort): ~100-300, free; (7) in-tail sounding ticks in stepping fields: up to 3,378 (design);
  (8) small JSR bodies; snd_nr at 1 MHz.  Idle long-slot units 24-48 a loop but not in the stepping fields.
- WORST-TEN: findings merged in docs/audits/worst-ten.md (27 items).  E26 built (ppl_2 table, pt_v1): ten loops 102 -> 100.
  FIVE IMPLEMENTERS RUNNING (the readers, resumed; common brief scratchpad/impl-brief.txt; each delivers PATCH-NN-*.diff +
  RESULT.txt in its copy; `patch -p0` from the root):
   gt-wg: game logic exact set (far reject, LOS water test, centre once, closeness, hover ball, dup-LOS memo)
   gt-ws: sheet loop A3/A1/A2 (+ cost model), pq_push on-screen first, p_wb_mark, L1761, q_wh, executor loads, eq_add
   gt-wh: scroll-job scan (straight loop + column class), q_locate order (mksp.py), snd_nr, cg_1
   gt-wt: fast accept per axis (spr/pl.6502), fire key (kp_kbd pad), pq_push size stores, play_sound PHP
   gt-wk: tick in stepping fields, quake rectangle, rd_gen rows, hidden plots, pwl_e1, EVALUATE the tail's vertical step
  Finding 1 (LOS skipped for objects the suck loop rejects: 8-11K cycles in two loops) is NOT bit-identical: NOT built: needs
  the user's ruling (ask via the final report).  Same for random wind's early exit.
- B1 study DONE (build/stage/an-b1/REPORT.md): no step function, no two-field minimum; gain linear; B1 lags because the VWM=1
  measuring build runs vw_make's long way every loop.  stub-in-tile.patch: B1 -0.58%, windows -0.53% / -0.52% (applying now).
  vwm-measuring-build.patch speeds only the measuring build: NOT applied (would flatter B1: report like for like instead).
- Handlers-hot (gt-h2) still running.  Merge order when things report: whatever is ready, one at a time: posab, wm, worst10, pfid.
- HEAD E27 (stub in tile): W 3.048 / 4.775 / 10.528 / 12.750 = -11.02 / -11.37 / -11.95 / -12.45%; ten loops 100 fields; torn 1.01%. Note: the five implementers' copies are of E26 (before E27): their patches touching main/low2, lowsd, layout, ipc, tile/pf.6502 may need care on merge.

## USER RULING on worst-ten findings 1 and 25 (dead scratch): APPROVED: "yes do that please; and look for other opportunities
## to do the same sort of thing".  Method: prove the scratch bytes dead, then exclude them from the trace compare.
Rules for "dead-scratch" patches (coordinator):
 1. Proof per byte: a read-before-write TAINT trace over the WHOLE 115,570-loop recording (and B2/B4) on the patched build and the
    oracle: from every point the patched value differs from the oracle's, no instruction reads the byte before it is next
    written (instrumented emulator: taint at divergence, fault on read).  PLUS a static argument (every reader dominated by a
    write).  No static argument -> do not exclude: restore the byte (write what the skipped code would have left, where cheap)
    or drop the patch.
 2. The ignore list is explicit, minimal, documented: docs/audits/dead-scratch.md (byte, patch, static argument, trace result).
    Save files must stay byte-identical to the oracle's unless the byte is excluded scratch: check the saved block: if an
    excluded byte is in it, restore it before saving (or at the loop's end).
 3. Standing gate: the taint check runs with the whole-recording gate from now on.
 4. Each such patch its own named patch, marked "state identical but for dead scratch".
 Then build findings 1 and 25 (wind: medium risk: the proof matters), gate, measure incl. the ten loops.
 And look for more of the same (work before a test that makes it moot; results discarded; exact patches made costlier by
 scratch: &13/&3F stores (an-logic2), finding 3's long-way bytes, worst-ten.md items marked not exact (6 of W01: far objects
 in targeting; 24), an-logic..4, perf-inventory).  Ask the trace readers for this class in the ten loops.  Rank by worst-loop
 saving; build one at a time.
 PROCESS: merge the five implementers strictly one at a time with gates; if merges need rework, stop spawning parallel
 implementers and go back to one stream.
- HEAD E28 (gt-wh merged): W 3.043 / 4.765 / 10.460 / 12.812; ten loops 97 fields (base 113); torn 0.99%. Hot bank 1 + 3 free. NEXT MERGES in order as they finish: gt-wg (3 game patches: far reject, LOS water x2; game bank left 13), gt-wk (4 steps), gt-ws, gt-wt; then H2 (handlers) - CONFLICT on game-bank bytes: wg used 43, handlers want all: decide with H2's ledger.
