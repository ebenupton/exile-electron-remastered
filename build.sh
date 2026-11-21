#!/bin/sh
# build.sh -- the banked BBC Micro build of enhanced Exile: build/exile-port.ssd
# (boots like the original disc; needs sideways RAM in banks 6 and 7).
#   DEFERRED=0 ./build.sh   the original's behaviour exactly (default 1: deferred rendering)
set -e
cd "$(dirname "$0")"
BEEBASM=${BEEBASM:-tools/beebasm}
NARROW=${NARROW:-0}              # 1: the Electron's view (7 x 5 squares) on the BBC Micro: the
                                 # Electron build's oracle
DEFERRED=${DEFERRED:-1}          # 1: the deferred-rendering build (particles transparent, keys scanned in
                                 # process_keys); 0: the original's behaviour exactly
ELK=${ELK:-0}                    # 1: the Electron build (implies NARROW, NOSOUND, DEFERRED=0): build/elk-*
NOSOUND=${NOSOUND:-0}            # 1: no sound (the Electron build's oracle on the BBC Micro)
SYNCKEYS=${SYNCKEYS:-0}          # 1: the keys scanned at the end of process_keys (the oracle; the Electron's
                                 # are anyway): the original's interrupt scan races the loop
if [ "$ELK" = 1 ]; then NARROW=1; NOSOUND=1; DEFERRED=0; SYNCKEYS=1; else KQ=0; fi
NVH=${NVH:-4}                    # the narrow view's height in squares: 4 (128 lines); 5 was the first Electron build's
KQ=${KQ:-1}                      # 1 (ELK): sprites drawn by the kernel queue in the engine's fixed slot (src/kq.6502)
PISO=${PISO:-$NARROW}            # 1: the particles fenced off from the game's logic (their own random numbers; what
                                 # they leave restored): the Electron's particles are the kernel queue's, and differ
TB_FPL=${TB_FPL:-4}              # (TESTBED) fields a camera step
TB_VMAX=${TB_VMAX:-4}            # (TESTBED) the camera's most columns a step
TB_CONST=${TB_CONST:-0}          # (TESTBED) 1: the camera at TB_VMAX always
TBCAL=${TBCAL:-0}                # (TESTBED) 1: the scroll scheduler's costs for the probe (harness/tbcal.mjs)
TB_DUMP=${TB_DUMP:-0}            # (TESTBED) 1: dump every square's descriptor (harness/tbdump.mjs)
TESTBED=${TESTBED:-0}            # 1: no game: the scrolling testbed (docs/scroll-elkgame.md 14)
STRIP=${STRIP:-0}                # 1: the scroll bank (src/engs.6502): tiles decoded a column pair at a time into the strip (docs/scroll-bank-proposal.md)
ROWS=${ROWS:-$(( TESTBED && ! STRIP ))}           # 1: vertical steps through elkgame: the row renderer (src/engrow.6502, docs/scroll-elkgame.md 15)
TB_DY=${TB_DY:-0}                # (TESTBED) the camera's walk: 0 across only, 1 in all directions, 2 up and down only
KPC=${KPC:-0}                    # 1: the third slot above the window is the particles' alone, as the first is
KPSTAT=${KPSTAT:-0}              # 1: the particle kernels' service counted (kp_st, src/kq.6502; harness KPSTAT=1)
NOPART=${NOPART:-0}              # 1: no particle is drawn (both builds: then KQFL=1's screens compare exactly)
KQFL=${KQFL:-0}                  # 1: the queue flushed at each loop's end (for the harness's screen compare)
SQVERIFY=${SQVERIFY:-0}          # 1 (ELK): elkgame's square renderer checks each entering column against the strip (sqr_bad)
EY0=${EY0:-30}                    # the Electron window's first line: 30 (the band: 2-line vertical scrolling); 8, 16, 24 have none
RTC=${RTC:-0}                    # 1 (with ELK=1): the engine starts on the RTC interrupt, not display end: a
                                 # 120-line window low in the frame, and twice the game time (docs/later-interrupt.md)
mkdir -p build
if [ "$ELK" = 1 ]; then
  # the engine: elkgame, hosted, MODE 2 (its labels become build/engine.6502)
  ELKGAME=${ELKGAME:-$HOME/exile/elkgame}   # (a clone of elkgame's latest, with the HOSTED option)
  if [ "$RTC" = 1 ]; then EB=build/rtc; EO="RTCSTART=1 WINH=128 Y0=16"; elif [ "$STRIP" = 1 ]; then EB=build/strip; EO="WINH=$((NVH*32)) Y0=$EY0 HSLOT=$KQ HOSTBUF=1 HBUF_COLS=8"; else EB=build/hosted; EO="WINH=$((NVH*32)) Y0=$EY0 HSLOT=$KQ HOSTBUF=1"; fi
  make -s -C "$ELKGAME" BUILD=$EB SCRMODE=2 HOSTED=1 $EO START_WX=0 START_WY=0 $EB/elk.bin
  cp "$ELKGAME/$EB/elk.bin" build/elk-ENG.bin
  python3 tools/englabels.py "$ELKGAME/$EB/elk.lbl" > build/engine.6502
fi
INLINE=${INLINE:-1}              # 1: every routine with one caller is inlined there (tools/inline.py)
export KERN=$ELK                 # tools/streams.py: the kern area is the kernel bank (else cold)
perl -pe 's/(\w)_C\b/$1_K/g' src/fused.6502 > build/fused-k.6502   # (the fused line in the kernel bank, with the plotter: its labels _K)
python3 tools/streams.py src/exile.6502 build src/glue.6502 src/glue-common.6502 src/deferred.6502 src/kernels.6502 src/elk.6502 src/fused.6502 src/kq.6502 src/kqk.6502
if [ "$INLINE" = 1 ]; then
  cp build/xrefs.json build/xrefs0.json
  python3 tools/inline.py src/exile.6502 build/xrefs0.json build/exile-inl.6502 --skip src/inline-skip.txt --long src/inline-long.txt --clone src/inline-clone.txt \
    --other src/glue.6502 --other src/glue-common.6502 --other src/elk.6502 --other src/deferred.6502 --other src/kernels.6502 --other src/fused.6502 --other src/kq.6502 --other src/kqk.6502 --other src/layout.6502 --other src/loader.6502
  python3 tools/streams.py build/exile-inl.6502 build src/glue.6502 src/glue-common.6502 src/deferred.6502 src/kernels.6502 src/elk.6502 src/fused.6502 src/kq.6502 src/kqk.6502
fi
KQCHK=${KQCHK:-0}                # 1: the kernel queue header self-check (src/kqk.6502: kq_consts against kq_try's old code)
D="-D KQCHK=$KQCHK -D DEFERRED=$DEFERRED -D NARROW=$NARROW -D NOSOUND=$NOSOUND -D SYNCKEYS=$SYNCKEYS -D ELK=$ELK -D RTC=$RTC -D NVH=$NVH -D KQ=$KQ -D KQFL=$KQFL -D PISO=$PISO -D NOPART=$NOPART -D KPSTAT=$KPSTAT -D KPC=$KPC -D SQVERIFY=$SQVERIFY -D TESTBED=$TESTBED -D TB_FPL=$TB_FPL -D TB_VMAX=$TB_VMAX -D TB_DUMP=$TB_DUMP -D TBCAL=$TBCAL -D TB_CONST=$TB_CONST -D ROWS=$ROWS -D TB_DY=$TB_DY -D STRIP=$STRIP -D ESDBG=${ESDBG:-0} -D TB_OBJ=${TB_OBJ:-1} -D WORLD=0"
if [ "$INLINE" = 1 ]; then
  # a branch that no longer reaches across an inlined routine becomes a branch over a JMP
  # (src/inline-long.txt; tools/pcprof.py prices them)
  n=0
  while ! $BEEBASM $D -i src/layout.6502 -v > build/try-compile.txt 2>&1; do
    python3 tools/inlfix.py build/try-compile.txt build/exile-inl.6502 src/inline-long.txt || { tail -8 build/try-compile.txt; exit 1; }
    python3 tools/inline.py src/exile.6502 build/xrefs0.json build/exile-inl.6502 --skip src/inline-skip.txt --long src/inline-long.txt --clone src/inline-clone.txt \
      --other src/glue.6502 --other src/glue-common.6502 --other src/elk.6502 --other src/deferred.6502 --other src/kernels.6502 --other src/fused.6502 --other src/kq.6502 --other src/kqk.6502 --other src/layout.6502 --other src/loader.6502 > /dev/null
    python3 tools/streams.py build/exile-inl.6502 build src/glue.6502 src/glue-common.6502 src/deferred.6502 src/kernels.6502 src/elk.6502 src/fused.6502 src/kq.6502 src/kqk.6502 > /dev/null
    n=$((n+1)); [ $n -gt 60 ] && exit 1
  done
fi
if [ "$ELK" = 1 ]; then
  $BEEBASM $D -i src/layout.6502 -v > build/elk-compile.txt
  $BEEBASM $D -i src/layout.6502 -d 2>/dev/null | grep "^\[{" > build/elk-symbols.txt
  if [ "$STRIP" = 1 ]; then python3 tools/scroll/stripsplice.py build "$ELKGAME/$EB/elk.map"; else python3 tools/scroll/engsplice.py build; fi   # (the engine bank's extension: the tile set and tables)
  grep -E "^(low|common|hot|cold|kernel|engine) " build/elk-compile.txt
  exit 0
fi
$BEEBASM $D -i src/layout.6502 -v > build/compile.txt
$BEEBASM $D -i src/layout.6502 -d 2>/dev/null | grep "^\[{" > build/symbols.txt
python3 tools/mkdisc.py ../disc/Exile.ssd build build/exile-port.ssd
grep -E "^(low|common|hot|cold) " build/compile.txt || grep -E "^(low|common|hot|cold)" build/compile.txt
