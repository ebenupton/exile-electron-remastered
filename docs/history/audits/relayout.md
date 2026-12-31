# The re-layout by role (2026-12-22): the script's run on the live tree

`tools/relayout.py` (kept for the record: it refuses a tree already moved). Proof: all 47 image and symbol sums
identical before and after a build from scratch (`tools/md5all.sh`). Its output:

```
relayout: /Users/ebenupton/exile/port4: 224 files to move, 652 leftovers to remove, 0 placed by rule, 165 files to rewrite
== moved (old -> new)
ek/.gitignore -> tile/ek/.gitignore
ek/.gitmodules -> tile/ek/.gitmodules
ek/Makefile -> tile/ek/Makefile
ek/README.md -> tile/ek/README.md
ek/bin/elkscroll_mode1.ssd -> tile/ek/bin/elkscroll_mode1.ssd
ek/bin/elkscroll_mode1.uef -> tile/ek/bin/elkscroll_mode1.uef
ek/bin/elkscroll_mode2.ssd -> tile/ek/bin/elkscroll_mode2.ssd
ek/bin/elkscroll_mode2.uef -> tile/ek/bin/elkscroll_mode2.uef
ek/build/pfw/defines -> tile/ek/build/pfw/defines
ek/build/pfw/elk.bin -> tile/ek/build/pfw/elk.bin
ek/build/pfw/elk.dbg -> tile/ek/build/pfw/elk.dbg
ek/build/pfw/elk.lbl -> tile/ek/build/pfw/elk.lbl
ek/build/pfw/elk.lst -> tile/ek/build/pfw/elk.lst
ek/build/pfw/elk.map -> tile/ek/build/pfw/elk.map
ek/build/pfw/elk.o -> tile/ek/build/pfw/elk.o
ek/build/pfw/gen/config.inc -> tile/ek/build/pfw/gen/config.inc
ek/build/pfw/gen/gen_loop2.s -> tile/ek/build/pfw/gen/gen_loop2.s
ek/build/pfw/gen/gen_tables.s -> tile/ek/build/pfw/gen/gen_tables.s
ek/build/pfw/gen/gen_variants.s -> tile/ek/build/pfw/gen/gen_variants.s
ek/build/pfw/gen/model.bin -> tile/ek/build/pfw/gen/model.bin
ek/build/pfw/gen/stamp -> tile/ek/build/pfw/gen/stamp
ek/cfg/elk.cfg -> tile/ek/cfg/elk.cfg
ek/cfg/loader.cfg -> tile/ek/cfg/loader.cfg
ek/cfg/pf.cfg -> tile/ek/cfg/pf.cfg
ek/docs/DESIGN.md -> tile/ek/docs/DESIGN.md
ek/docs/ULA-NOTES.md -> tile/ek/docs/ULA-NOTES.md
ek/docs/VERIFICATION.md -> tile/ek/docs/VERIFICATION.md
ek/docs/demo-mode1.png -> tile/ek/docs/demo-mode1.png
ek/docs/demo-mode2.png -> tile/ek/docs/demo-mode2.png
ek/src/cal.inc -> tile/ek/src/cal.inc
ek/src/colop.s -> tile/ek/src/colop.s
ek/src/display.s -> tile/ek/src/display.s
ek/src/elkscroll.s -> tile/ek/src/elkscroll.s
ek/src/frame.s -> tile/ek/src/frame.s
ek/src/hw.inc -> tile/ek/src/hw.inc
ek/src/init.s -> tile/ek/src/init.s
ek/src/kbd.s -> tile/ek/src/kbd.s
ek/src/loader.s -> tile/ek/src/loader.s
ek/src/logic.s -> tile/ek/src/logic.s
ek/src/macros.inc -> tile/ek/src/macros.inc
ek/src/notch.s -> tile/ek/src/notch.s
ek/src/pfvars.s -> tile/ek/src/pfvars.s
ek/src/raster.s -> tile/ek/src/raster.s
ek/src/strip.s -> tile/ek/src/strip.s
ek/src/tables.s -> tile/ek/src/tables.s
ek/src/vars.s -> tile/ek/src/vars.s
ek/test/fingerprint.sh -> tile/ek/test/fingerprint.sh
ek/test/fpcompare.py -> tile/ek/test/fpcompare.py
ek/test/fpmarkers.py -> tile/ek/test/fpmarkers.py
ek/test/soak.sh -> tile/ek/test/soak.sh
ek/test/soak1.sh -> tile/ek/test/soak1.sh
ek/tools/gen.py -> tile/ek/tools/gen.py
ek/tools/mkimages.py -> tile/ek/tools/mkimages.py
ek/tools/pagecheck.py -> tile/ek/tools/pagecheck.py
ek/tools/swatch35.py -> tile/ek/tools/swatch35.py
elkemu/build.sh -> gate/elkemu/build.sh
elkemu/elkx.cpp -> gate/elkemu/elkx.cpp
elkemu/mkfs.py -> gate/elkemu/mkfs.py
harness/elk.mjs -> gate/h/elk.mjs
harness/pbj.mjs -> gate/h/pbj.mjs
harness/pftb.mjs -> gate/h/pftb.mjs
harness/water.mjs -> gate/h/water.mjs
min/boot.6502 -> main/boot.6502
min/build.sh -> main/build.sh
min/defs.6502 -> main/defs.6502
min/edgetest/README.md -> gate/edgetest/README.md
min/edgetest/classdetail.py -> gate/edgetest/classdetail.py
min/edgetest/driver.6502 -> gate/edgetest/driver.6502
min/edgetest/et_block.cpp -> gate/edgetest/et_block.cpp
min/edgetest/etclass.py -> gate/edgetest/etclass.py
min/edgetest/etlib.py -> gate/edgetest/etlib.py
min/edgetest/etoracle.py -> gate/edgetest/etoracle.py
min/edgetest/etpic.py -> gate/edgetest/etpic.py
min/edgetest/etrun.py -> gate/edgetest/etrun.py
min/edgetest/etscen.py -> gate/edgetest/etscen.py
min/edgetest/ettrace.py -> gate/edgetest/ettrace.py
min/edgetest/exemplars.py -> gate/edgetest/exemplars.py
min/edgetest/handcase.py -> gate/edgetest/handcase.py
min/edgetest/harvest.py -> gate/edgetest/harvest.py
min/edgetest/imgcheck.py -> gate/edgetest/imgcheck.py
min/edgetest/mkdrv.py -> gate/edgetest/mkdrv.py
min/edgetest/mkelkx-et.sh -> gate/edgetest/mkelkx-et.sh
min/edgetest/mkpng.py -> gate/edgetest/mkpng.py
min/edgetest/mutcheck.py -> gate/edgetest/mutcheck.py
min/edgetest/n1pic.py -> gate/edgetest/n1pic.py
min/edgetest/summarize.py -> gate/edgetest/summarize.py
min/edgetest/targeted.sh -> gate/edgetest/targeted.sh
min/exile.6502 -> gate/oracle/exile.6502
min/gfx.6502 -> game/gfx.6502
min/gfxc.6502 -> main/gfxc.6502
min/grind/gate.sh -> gate/oracle/gate.sh
min/grind/oracle.md5 -> gate/oracle/oracle.md5
min/grind/oracle.mjs -> gate/oracle/oracle.mjs
min/grind/snap.sh -> gate/oracle/snap.sh
min/h/dbg.mjs -> gate/h/dbg.mjs
min/h/elkrun.mjs -> gate/h/elkrun.mjs
min/h/eqstick.sh -> gate/h/eqstick.sh
min/h/eqstick/97528.pos -> gate/h/eqstick/97528.pos
min/h/eqstick/keys.bin -> gate/h/eqstick/keys.bin
min/h/eqstick/mkpos.py -> gate/h/eqstick/mkpos.py
min/h/initstate.mjs -> gate/h/initstate.mjs
min/h/jcal.mjs -> gate/h/jcal.mjs
min/h/kbtest.mjs -> gate/h/kbtest.mjs
min/h/keys.mjs -> gate/h/keys.mjs
min/h/keysrec.mjs -> gate/h/keysrec.mjs
min/h/mkelkx-tn.sh -> gate/h/mkelkx-tn.sh
min/h/mkelkx.sh -> gate/h/mkelkx.sh
min/h/oracle.mjs -> gate/h/oracle.mjs
min/h/pcal.mjs -> gate/h/pcal.mjs
min/h/pcases.mjs -> gate/h/pcases.mjs
min/h/pfid-bbc.mjs -> gate/h/pfid-bbc.mjs
min/h/pfid-ref.json -> gate/h/pfid-ref.json
min/h/pfid.mjs -> gate/h/pfid.mjs
min/h/pfidlib.mjs -> gate/h/pfidlib.mjs
min/h/plib.mjs -> gate/h/plib.mjs
min/h/pmake_t.mjs -> gate/h/pmake_t.mjs
min/h/pslot_t.mjs -> gate/h/pslot_t.mjs
min/h/pstep_t.mjs -> gate/h/pstep_t.mjs
min/h/pvis.py -> gate/h/pvis.py
min/h/slotlen.json -> gate/h/slotlen.json
min/h/sprdump.py -> gate/h/sprdump.py
min/h/stubtime.mjs -> gate/h/stubtime.mjs
min/h/tkcal.mjs -> gate/h/tkcal.mjs
min/h/tkpage.py -> gate/h/tkpage.py
min/h/tracecmp.mjs -> gate/h/tracecmp.mjs
min/h/video.mjs -> gate/h/video.mjs
min/h/viewcmp.mjs -> gate/h/viewcmp.mjs
min/layout.6502 -> main/layout.6502
min/loader.6502 -> main/loader.6502
min/low.6502 -> main/low.6502
min/low2.6502 -> main/low2.6502
min/lowfx.6502 -> main/lowfx.6502
min/lowsd.6502 -> main/lowsd.6502
min/memo.6502 -> main/memo.6502
min/mkbanks.py -> main/mkbanks.py
min/mkgame.py -> main/mkgame.py
min/part.6502 -> game/part.6502
min/redraw.6502 -> main/redraw.6502
min/sizes.py -> main/sizes.py
min/snd.6502 -> main/snd.6502
min/sndc.6502 -> main/sndc.6502
min/sndg.6502 -> game/sndg.6502
min/sndk.6502 -> spr/sndk.6502
min/sndl.6502 -> main/sndl.6502
min/sndz.6502 -> main/sndz.6502
min/streams.py -> game/streams.py
min/super.6502 -> main/super.6502
min/sv.6502 -> main/sv.6502
min/sv/README -> main/sv/README
min/sv/fin.py -> main/sv/fin.py
min/sv/gen_aux.6502 -> main/sv/gen_aux.6502
min/sv/gen_eq.6502 -> main/sv/gen_eq.6502
min/sv/gen_main.6502 -> main/sv/gen_main.6502
min/ui.6502 -> main/ui.6502
min/ui/README -> main/ui/README
min/ui/bar.rle -> main/ui/bar.rle
min/ui/font-c1.bin -> main/ui/font-c1.bin
min/ui/font.bin -> main/ui/font.bin
min/ui/title.bin -> main/ui/title.bin
min/uiaux.6502 -> spr/uiaux.6502
min/uilow.6502 -> main/uilow.6502
min/uilow2.6502 -> main/uilow2.6502
min/vwe.6502 -> main/vwe.6502
min/wpub.6502 -> main/wpub.6502
pf/aux.6502 -> spr/aux.6502
pf/build.sh -> tile/build.sh
pf/demo.6502 -> tile/demo.6502
pf/eqw.6502 -> tile/eqw.6502
pf/ipc.6502 -> common/ipc.6502
pf/memcheck.py -> tile/memcheck.py
pf/mkpf.py -> tile/mkpf.py
pf/mkpfmap.py -> tile/mkpfmap.py
pf/pf.6502 -> tile/pf.6502
pf/sim.py -> tile/sim.py
pf/sqcheck.py -> tile/sqcheck.py
pf/water.6502 -> tile/water.6502
sp/ax.6502 -> spr/ax.6502
sp/axth.6502 -> spr/axth.6502
sp/build.sh -> hot/build.sh
sp/costs-bg0.6502 -> hot/costs-bg0.6502
sp/costs.6502 -> hot/costs.6502
sp/dx.6502 -> hot/dx.6502
sp/ebtest.py -> hot/ebtest.py
sp/fatest.py -> spr/fatest.py
sp/hotuse.json -> hot/hotuse.json
sp/hotuse.json.orig0 -> hot/hotuse.json.orig0
sp/hotuse.py -> hot/hotuse.py
sp/kftest.py -> hot/kftest.py
sp/loops.6502 -> hot/loops.6502
sp/lwtest.py -> hot/lwtest.py
sp/mksp.py -> hot/mksp.py
sp/mkvars.py -> hot/mkvars.py
sp/pa.6502 -> spr/pa.6502
sp/papads.6502 -> spr/papads.6502
sp/paplace.py -> spr/paplace.py
sp/part.6502 -> hot/part.6502
sp/partf.6502 -> hot/partf.6502
sp/patcheck.py -> spr/patcheck.py
sp/path.6502 -> spr/path.6502
sp/pl.6502 -> spr/pl.6502
sp/place.py -> hot/place.py
sp/plot.6502 -> hot/plot.6502
sp/po.6502 -> hot/po.6502
sp/sp.6502 -> hot/sp.6502
sp/tcheck.py -> hot/tcheck.py
sp/vw.6502 -> spr/vw.6502
src/espad.6502 -> common/espad.6502
src/exile.6502 -> tile/mapsrc/exile.6502
src/exilemc_data.dat -> tile/mapsrc/exilemc_data.dat
src/fused.6502 -> gate/oracle/fused.6502
src/glue-common.6502 -> gate/oracle/glue-common.6502
src/glue.6502 -> gate/oracle/glue.6502
src/kernels.6502 -> gate/oracle/kernels.6502
src/layout.6502 -> gate/oracle/layout.6502
src/loader.6502 -> gate/oracle/loader.6502
src/stubs-common.txt -> gate/oracle/stubs-common.txt
tools/scroll/mkwmap.py -> tile/mkwmap.py
tools/scroll/squares.bin -> tile/data/squares.bin
tools/sprites/hotset.json -> hot/sprites/hotset.json
tools/sprites/spdata.py -> hot/sprites/spdata.py
world/ptv.bin -> tile/data/ptv.bin
world/pvv.bin -> tile/data/pvv.bin
world/tiles.bin -> tile/data/tiles.bin
world/tiles.json -> tile/data/tiles.json
== removed (leftovers; reason)
bench/h/ (26 files): copies of the baseline's harness directory: the benches run bench/h/elkrun.mjs alone, which imports the baseline's own modules by absolute path
*.pyc (9 files): python cache
    ek/tools/__pycache__/swatch35.cpython-313.pyc gate/snd/__pycache__/elk.cpython-313.pyc gate/snd/__pycache__/render_ula.cpython-313.pyc min/edgetest/__pycache__/etlib.cpython-313.pyc min/edgetest/_
harness/ (43 files): the previous builds' harnesses (all but pbj, elk, pftb and water, which the gates run: moved to gate/h)
min/banked.txt (1 file): an old block list: min/streams.py reads one only through BANKED, which no script sets
min/cold.txt (1 file): the old cold-block list: min/streams.py reads one only through OVERFLOW, which no script sets (placement is the source's Area tags)
min/flatten.py (1 file): nothing runs it
*.orig (4 files): a patch backup
    min/gfx.6502.orig pf/ipc.6502.orig sp/hotuse.json.orig sp/plot.6502.orig
min/grind/ (42 files): the previous build's grind study (all but the gate, its snapshot script and the oracle's trace maker and sums, which move to gate/oracle)
min/hot.txt (1 file): read only by min/pickcold.py
min/inventory.py (1 file): nothing runs it
min/pickcold.py (1 file): wrote min/cold.txt: superseded by the Area tags and tools/cold.py
min/stim/ (390 files): the previous build's stimulus workshop (segments, old builds' runs): the benches' keys are bench/p20-full.keys.bin, the gates' build/min/loopkeys.bin; nothing here names it
min/strict/ (18 files): the previous build's strict variant (its own sources, build and gate): nothing here names it
min/v/ (9 files): the previous build's v variant (route and fidelity studies): nothing here names it
    min/v/build.sh min/v/cmp.mjs min/v/fid92.py min/v/fid92disp.py min/v/fixes.py min/v/otr.mjs min/v/prep.py min/v/route.mjs min/v/runall.sh
pf/pf-demo.mp4 (1 file): a stored recording of the old playfield demo
pf/pf.ssd (1 file): a stored image: pf/build.sh writes build/pf/pf.ssd
pf/simx.py (1 file): the BG8=0 against BG8=1 comparison of section 50: nothing runs it
sp/DRIVER (1 file): a stored image of the old stand-alone sprite demo's driver (the harness read build/sp/DRIVER, not this)
sp/costs-noparticles.6502 (1 file): included only by sp/sp-noparticles.6502, which nothing assembles
sp/driver.6502 (1 file): the old stand-alone sprite demo's driver: sp/build.sh no longer assembles it
sp/dtest.py (1 file): the old sp_draw test (imports tools/sprites/twobank.py's model of the two-bank build): no gate runs it
sp/kcal.py (1 file): the old kernel timing tool (superseded by the node unit tools pcal, jcal): nothing runs it
sp/ktest.py (1 file): the old line-loop test against a build of the previous tree's stage: nothing runs it
sp/mkrec.py (1 file): hand-made records for the old sprite demo (harness/spk.mjs): nothing runs it
sp/sp-noparticles.6502 (1 file): an old variant of the hot bank's top file: no build script names it
sp/sp-queue.6502 (1 file): an old variant of the hot bank's top file: no build script names it
sp/sp-records-layer.6502 (1 file): an old variant of the hot bank's top file: no build script names it
src/ (13 files): the previous build's kernel-queue engine and testbed (elk, engr*, engs, kq*, deferred, testbed, the inline lists): the oracle is assembled with ELK=0 and none of them (all but the fil
tools/callprice.py (1 file): nothing runs it
tools/candidates.py (1 file): nothing runs it
tools/crossings.py (1 file): nothing runs it
tools/englabels.py (1 file): nothing runs it
tools/farhandlers.py (1 file): nothing runs it
tools/grind/ (25 files): the previous build's grind tools: nothing here names them
tools/inlfix.py (1 file): nothing runs it
tools/inline.py (1 file): nothing runs it
tools/kcyc.py (1 file): nothing runs it
tools/kqfit.py (1 file): nothing runs it
tools/longbranch.py (1 file): nothing runs it
tools/objbank.py (1 file): nothing runs it
tools/pcprof.py (1 file): nothing runs it
tools/scroll/ (6 files): the scroll studies' tools (all but mkwmap.py and squares.bin, moved to tile)
    tools/scroll/README.md tools/scroll/engsplice.py tools/scroll/sqmodel.py tools/scroll/stripsplice.py tools/scroll/tiles.py tools/scroll/transpose.py
tools/sprites/ (7 files): the hot set's first studies (all but spdata.py and hotset.json, moved to hot/sprites)
    tools/sprites/align.py tools/sprites/combos.py tools/sprites/final.py tools/sprites/hotlog.mjs tools/sprites/hotset.py tools/sprites/reach.py tools/sprites/twobank.py
tools/streams.py (1 file): the previous build's splitter: the build runs min/streams.py (now game/streams.py)
tools/stubregs.py (1 file): nothing runs it
tools/tmap.py (1 file): nothing runs it
world/ (26 files): the stand-alone world scroller and its test bed (all but the four data files the tile and hot banks' generators read, moved to tile/data)
== paths under another root, left alone
   1  /Users/ebenupton/exile/port/min/h/keys.mjs
   1  /Users/ebenupton/exile/port/harness/water.mjs
   1  /Users/ebenupton/exile/port/elkemu/elkx
== old-style paths still named outside comments (files that no longer exist, or outputs under build/: look)
harness/elkloop.mjs: gate/oracle/layout.6502
min/*.6502: tools/bytegrind/reach.py
min/gfx.6502.orig0: tools/bytegrind/chain.sh
min/gfxc.6502.orig0: tools/bytegrind/chain.sh
min/stim: tools/bytegrind/symcheck.py
min/v: tools/bytegrind/symcheck.py
src/deferred.6502: gate/oracle/layout.6502
src/elk.6502: gate/oracle/layout.6502
src/engr-low.6502: gate/oracle/layout.6502
src/engr.6502: gate/h/elk.mjs gate/oracle/layout.6502
src/engrow.6502: gate/oracle/layout.6502
src/engs.6502: gate/oracle/layout.6502
src/kq.6502: gate/oracle/layout.6502
src/kqc.6502: gate/oracle/layout.6502
src/kqk.6502: gate/oracle/layout.6502
src/testbed.6502: gate/oracle/layout.6502
relayout: moved 224, removed 652, rewrote 165 files.  Next: git add -A; ./build.sh; the checks of REPORT.md
```
