#!/bin/sh
# emu/variants/build.sh NAME...: the gates' emulators that are not emu/elkx.cpp's own build -> emu/build/elkx-NAME.  Each is the
# source the gates ran, copied here (emu/README.md, "Variants"), compiled against emu/build/libclkcore.a (emu/env.sh) as they were.
#   tn43   the timing-neutral emulator of the gates and benches (bench/env.sh ELKX_TN): the driver emu/variants/tn43-elkx.cpp
#          (the stage's s43/tn/elkx.cpp) on the Electron of emu/tn.py with its inirq form; its sources in emu/build/tn43, which
#          gate/taint/mktaint.sh and gate/outs/mkouts.sh patch further
#   o4     the real-time emulator of the benches (bench/env.sh ELKX_RT): emu/variants/o4-elkx.cpp (the stage's o4-drawn/emu/elkx-o4.cpp,
#          autoplay/pin3's driver: the gate's commands and the loggers, blog and blogend) on the stock Electron
#   w10    bench/worst10/mkemu.sh: elkx-w10 and elkx-w10tn (o4's and tn43's drivers with bus counters) -> build/stage/an-worst/emu
#   y      build/stage/jank/elkx-y (gate/enter.sh, bench/pdrops.sh): elkx-w10's real-time source with the loggers' "y" item (the Y
#          register), on w10's real-time Electron (the stage's jank/elkx-y.cpp)
#   taint  gate/taint/mktaint.sh -> build/stage/taint/elkx-taint;  outs  gate/outs/mkouts.sh -> build/stage/outs/elkx-outs
#   et     gate/edgetest/mkelkx-et.sh -> build/min/edgetest/elkx-et (emu/elkx.cpp with the edge test's block)
# An emulator already built is left alone unless its sources are newer.
set -e
cd "$(dirname "$0")/../.."; REPO=$PWD; . "$REPO/emu/env.sh"
for n in "$@"; do case $n in
tn43) O=$EMU_DIR/build/tn43; X=$EMU_DIR/build/elkx-tn43
  if [ -x "$X" ] && [ "$X" -nt emu/variants/tn43-elkx.cpp ] && [ "$X" -nt emu/tn.py ]; then continue; fi
  python3 -B emu/tn.py "$EMU_CLK" emu/elkx.cpp emu/machine.hpp "$O" inirq
  # (as gate/taint/mktaint.sh has always taken the driver: Clock Signal's ULA has had the real lead-in phase alone since the core's
  # ULA fixes, so the switch for it goes)
  python3 - "$O" <<'P'
import sys
O = sys.argv[1]; x = open('emu/variants/tn43-elkx.cpp').read()
for a in ("\tElectron::VideoOutput::real_m5_phase = true;\n", 'Electron::VideoOutput::real_m5_phase = v != 0; '):
    assert x.count(a) == 1, a; x = x.replace(a, '')
open(O + '/elkx-tn43.cpp', 'w').write(x)
P
  c++ -O3 -DNDEBUG $EMU_ARCH -std=c++20 -DCLK_HEADLESS -Wno-everything -I"$O" -I"$EMU_CLK/Machines/Acorn/Electron" -I"$EMU_DIR" -I"$EMU_CLK" \
    "$O/elkx-tn43.cpp" -o "$X.new" "$EMU_LIB" $EMU_SYSLIBS
  mv "$X.new" "$X"; echo "built $X";;
o4) X=$EMU_DIR/build/elkx-o4; [ -x "$X" ] && [ "$X" -nt emu/variants/o4-elkx.cpp ] && continue
  c++ -O3 -DNDEBUG $EMU_ARCH -std=c++20 -DCLK_HEADLESS -Wno-everything -I"$EMU_CLK/Machines/Acorn/Electron" -I"$EMU_DIR" -I"$EMU_CLK" \
    emu/variants/o4-elkx.cpp -o "$X.new" "$EMU_LIB" $EMU_SYSLIBS
  mv "$X.new" "$X"; echo "built $X";;
w10) X=build/stage/an-worst/emu/elkx-w10tn; [ -x "$X" ] && [ "$X" -nt bench/worst10/mkemu.sh ] && [ "$X" -nt emu/variants/o4-elkx.cpp ] && continue; sh bench/worst10/mkemu.sh;;
y) X=build/stage/jank/elkx-y; [ -x "$X" ] && [ "$X" -nt emu/variants/build.sh ] && [ "$X" -nt emu/variants/o4-elkx.cpp ] && continue; sh emu/variants/build.sh w10; mkdir -p build/stage/jank
  python3 - <<'P'
x = open('build/stage/an-worst/emu/rt/elkx-w10.cpp').read()   # (the stage's jank/elkx-y.cpp: elkx-w10's real-time source and these two)
for a, b in (('for(auto &q : b.it) { if(q[0] < 0) {', 'for(auto &q : b.it) { if(q[0] == -2) std::fputc(int(m.m6502_.value_of(CPU::MOS6502::Register::Y)) & 255, b.f); else if(q[0] < 0) {'),
             ('b.it.push_back({s0 == "r" ? -1 : std::stoi(s0, nullptr, 16),', 'b.it.push_back({s0 == "r" ? -1 : s0 == "y" ? -2 : std::stoi(s0, nullptr, 16),')):
    assert x.count(a) == 1, a; x = x.replace(a, b)
open('build/stage/jank/elkx-y.cpp', 'w').write(x)
P
  c++ -O3 -DNDEBUG $EMU_ARCH -std=c++20 -DCLK_HEADLESS -Wno-everything -Ibuild/stage/an-worst/emu/rt -I"$EMU_CLK/Machines/Acorn/Electron" -I"$EMU_DIR" -I"$EMU_CLK" \
    build/stage/jank/elkx-y.cpp -o "$X.new" "$EMU_LIB" $EMU_SYSLIBS
  mv "$X.new" "$X"; echo "built $REPO/$X";;
taint) [ -x build/stage/taint/elkx-taint ] && [ build/stage/taint/elkx-taint -nt gate/taint/mktaint.sh ] || sh gate/taint/mktaint.sh;;
outs) [ -x build/stage/outs/elkx-outs ] && [ build/stage/outs/elkx-outs -nt gate/outs/mkouts.sh ] || sh gate/outs/mkouts.sh;;
et) [ -x build/min/edgetest/elkx-et ] && [ build/min/edgetest/elkx-et -nt gate/edgetest/et_block.cpp ] && [ build/min/edgetest/elkx-et -nt emu/elkx.cpp ] || sh gate/edgetest/mkelkx-et.sh;;
*) echo "emu/variants/build.sh: no variant $n"; exit 1;;
esac; done
