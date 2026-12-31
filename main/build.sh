#!/bin/sh
# main/build.sh: the minimal port.  ORACLE=1: the BBC Micro oracle (standard Model B logic, 7 x 4 view, no
# particles, no sound; banked as the staging build is) -> build/min/o; else the Electron's game bank -> build/min/e
set -e
cd "$(dirname "$0")/.."
BEEBASM=${BEEBASM:-$(sh tools/beebasm-path.sh)}
D="-D KQCHK=0 -D DEFERRED=0 -D NARROW=1 -D NOSOUND=1 -D SYNCKEYS=1 -D RTC=0 -D NVH=4 -D KQ=0 -D KQFL=0 -D PISO=1 -D NOPART=1 -D KPSTAT=0 -D KPC=0 -D SQVERIFY=0 -D TESTBED=0 -D TB_FPL=4 -D TB_VMAX=4 -D TB_DUMP=0 -D TBCAL=0 -D TB_CONST=0 -D ROWS=0 -D TB_DY=0 -D STRIP=0 -D ESDBG=0 -D TB_OBJ=1 -D WORLD=0"
if [ "${ORACLE:-0}" = 1 ]; then
  D="$D -D MIN=0 -D SUBSQ=1"                  # (section 77: the oracle keeps the sub-square term: it is the original)
  B=build/min/o
  mkdir -p $B
  SRAM=0 KERN=0 python3 game/streams.py gate/oracle/exile.6502 $B gate/oracle/glue.6502 gate/oracle/glue-common.6502 gate/oracle/kernels.6502 gate/oracle/fused.6502 gate/oracle/names/*.6502   # (names: the live files the placer reads names from, as at commit 64cd6dd: what they refer to moves the oracle's own blocks)
  sed -e "s#build/EXMC#$B/EXMC#" gate/oracle/loader.6502 > $B/loader.6502
  sed -e "s#build/exile-#$B/exile-#g" -e "s#\"build/EX#\"$B/EX#g" -e "s#gate/oracle/loader.6502#$B/loader.6502#" gate/oracle/layout.6502 > $B/layout.6502
  $BEEBASM $D -D ELK=0 -i $B/layout.6502 -v > $B/compile.txt 2>&1 || { grep -B3 -A6 -i "error" $B/compile.txt | head -30; exit 1; }
  $BEEBASM $D -D ELK=0 -i $B/layout.6502 -d 2>/dev/null | grep "^\[{" > $B/symbols.txt
  OD=${ORIGDISC-../disc/Exile.ssd}   # (the original disc, for the oracle's own disc: optional; ORIGDISC= leaves it out)
  if [ -n "$OD" ] && [ -f "$OD" ]; then python3 tools/mkdisc.py "$OD" $B $B/exile.ssd; else rm -f $B/exile.ssd; echo "main/build.sh: no original disc (${OD:-none given}): the oracle's binaries only, no exile.ssd"; fi
  grep -E "^(low|common|hot|cold)" $B/compile.txt
  exit 0
fi
# ---- the Electron's game bank: common (page-aligned tables first), low (the original's tables and state, in its
# order), then everything else folded into hot: all in the bank at &8000; except lowhot: the cold area, in main RAM
# from &0500 (rarely run code, rarely read data): the source's lowhot blocks and those named in min/cold.txt
# (min/pickcold.py chooses them from a profile).  The two other banks' images: PFBIN, SPBIN (default: the durable pf/PF.bin, sp/SP.bin)
B=build/min/e
mkdir -p $B
python3 main/mkbanks.py ${PFBIN:-build/pf/PF.bin} ${SPBIN:-build/sp/SP.bin} $B ${PFSYM:-build/pf/symbols.txt}
FLAT=1 SRAM=0 KERN=0 AREAMAP=cold=lowhot python3 game/streams.py game/exile.6502 $B main/low.6502 game/gfx.6502 main/defs.6502 game/part.6502 main/memo.6502 main/losmemo.6502 common/ipc.6502 main/uilow.6502 main/uilow2.6502 main/snd.6502 main/sndz.6502 main/redraw.6502 main/vwe.6502 main/gfxc.6502 $B/banks.6502 > $B/streams.log 2>&1 || true
grep -v "^  .*port: ok" $B/streams.log | head -40
! grep -q "^streams: [0-9]* errors" $B/streams.log || { echo "main/build.sh: streams errors (above): not built"; exit 1; }   # (section 20: a fall-through across areas once built silently)
$BEEBASM $D -D MIN=1 -D ELK=0 -D NOGUARD=${NOGUARD:-0} -D VWMX=${VWMX:-5} -D VWMY=${VWMY:-20} -D VWSX=${VWSX:-8} -D VWSY=${VWSY:-32} -D VWM=${VWM:-0} -D SUBSQ=${SUBSQ:-${VWM:-0}} -D VWDBG=${VWDBG:-0} -i main/layout.6502 -v > $B/compile.txt 2>&1 || { grep -B3 -A6 -i "error" $B/compile.txt | head -30; exit 1; }
$BEEBASM $D -D MIN=1 -D ELK=0 -D NOGUARD=${NOGUARD:-0} -D VWMX=${VWMX:-5} -D VWMY=${VWMY:-20} -D VWSX=${VWSX:-8} -D VWSY=${VWSY:-32} -D VWM=${VWM:-0} -D SUBSQ=${SUBSQ:-${VWM:-0}} -D VWDBG=${VWDBG:-0} -i main/layout.6502 -d 2>/dev/null | grep "^\[{" > $B/symbols.txt
grep -E "^low" $B/compile.txt
python3 main/sizes.py $B
if [ -f main/sv.6502 ]; then   # (sv, plan section 56: the Supervisor's F1, F2, F6 overlay, SV and SVA)
  $BEEBASM -i main/sv.6502 -v > $B/sv-compile.txt 2>&1 || { grep -B3 -A6 -i "error" $B/sv-compile.txt | head -30; exit 1; }
  grep -E "^sv main|^sva" $B/sv-compile.txt; python3 main/sv/fin.py $B
fi
python3 main/mkgame.py $B
