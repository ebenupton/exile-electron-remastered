#!/bin/sh
# min/v/build.sh [NARROW]: the ground source as the unmodified standard Model B game (SRAM=0, full 8 x 4 view,
# particles, sound, keys by interrupt), banked as ORACLE=1 min/build.sh does it -> build/stdb (exile.ssd)
set -e
cd "$(dirname "$0")/../.."
BEEBASM=${BEEBASM:-tools/beebasm}
# PORTCFG=1: the port's configuration but for the view (PISO=1 NOSOUND=1 SYNCKEYS=1 NOPART=1, NARROW=0) -> build/stdb/p
# PORTCFG=2: the port's configuration (as the min oracle: NARROW=1 too) -> build/stdb/n
case "${PORTCFG:-0}" in
  1) B=build/stdb/p; N=0; O=1;;
  2) B=build/stdb/n; N=1; O=1;;
  *) B=build/stdb; N=0; O=0;;
esac
# or one flag at a time: PISO=1 / NOSOUND=1 / SYNCKEYS=1 / NOPART=1 with OUT=dir
PISO=${PISO:-$O}; NOSOUND=${NOSOUND:-$O}; SYNCKEYS=${SYNCKEYS:-$O}; NOPART=${NOPART:-$O}; B=${OUT:-$B}
D="-D KQCHK=0 -D DEFERRED=0 -D NARROW=$N -D NOSOUND=$NOSOUND -D SYNCKEYS=$SYNCKEYS -D RTC=0 -D NVH=4 -D KQ=0 -D KQFL=0 -D PISO=$PISO -D NOPART=$NOPART -D KPSTAT=0 -D KPC=0 -D SQVERIFY=0 -D TESTBED=0 -D TB_FPL=4 -D TB_VMAX=4 -D TB_DUMP=0 -D TBCAL=0 -D TB_CONST=0 -D ROWS=0 -D TB_DY=0 -D STRIP=0 -D ESDBG=0 -D TB_OBJ=1 -D WORLD=0"
mkdir -p $B
python3 min/v/prep.py $B/exile.6502 SRAM=0 ELK=0 KQ=0 DEFERRED=0 NARROW=$N PISO=$PISO NOSOUND=$NOSOUND SYNCKEYS=$SYNCKEYS SQVERIFY=0 TESTBED=0 KPSTAT=0 KQFL=0 NOPART=$NOPART
SRAM=0 KERN=0 python3 min/streams.py $B/exile.6502 $B src/glue.6502 src/glue-common.6502 src/kernels.6502 src/fused.6502
sed -e "s#build/EXMC#$B/EXMC#" src/loader.6502 > $B/loader.6502
sed -e "s#build/exile-#$B/exile-#g" -e "s#\"build/EX#\"$B/EX#g" -e "s#src/loader.6502#$B/loader.6502#" src/layout.6502 > $B/layout.6502
$BEEBASM $D -D ELK=0 -i $B/layout.6502 -v > $B/compile.txt 2>&1 || { grep -B3 -A6 -i "error" $B/compile.txt | head -30; exit 1; }
$BEEBASM $D -D ELK=0 -i $B/layout.6502 -d 2>/dev/null | grep "^\[{" > $B/symbols.txt
python3 tools/mkdisc.py ../disc/Exile.ssd $B $B/exile.ssd
grep -E "^(low|common|hot|cold)" $B/compile.txt
