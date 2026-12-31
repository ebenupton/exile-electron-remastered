#!/bin/bash
# mkshots.sh: the real-time emulator with the loggers (bench/worst10/mkemu.sh's), and one command more: shots FILE: from now on every field as displayed is added to FILE: the time as the loggers have it (8 bytes), then lines 20 to 172, 1,024 places of a byte each -> build/stage/jank/elkx-shots (bench/janksee.py)
set -e; REPO=$(cd "$(dirname "$0")/.." && pwd); . "$REPO/emu/env.sh"; R=$(cd "$(dirname "$0")/.." && pwd); O=$R/build/stage/jank; S=$R/build/stage/an-worst/emu/rt; mkdir -p $O
python3 - $S/elkx-w10.cpp $O/elkx-shots.cpp <<'P'
import sys, re
s = open(sys.argv[1]).read(); i = s.index("	auto run_slice = [&]() {"); j = s.index("\n	};", i) + 4; body = s[i:j]
new = body.replace("auto run_slice = [&]() {", "static FILE *sh_f = nullptr; static int sh_l = -1;\n	auto run_slice0 = [&]() {", 1) + """
	auto run_slice = [&]() { run_slice0(); if(sh_f && m.video_.fields_completed != sh_l) { sh_l = m.video_.fields_completed; const auto *c = m.video_.completed; if(c) { const uint64_t t = gclk; std::fwrite(&t, 8, 1, sh_f); for(int y = 20; y < 172; y++) std::fwrite(c->pix[y], 1, 1024, sh_f); std::fflush(sh_f); } } };"""
s = s[:i] + new + s[j:]; c = '\t\telse if(cmd == "screen")'; assert s.count(c) == 1; s = s.replace(c, '\t\telse if(cmd == "shots") { std::string f; in >> f; sh_f = std::fopen(f.c_str(), "wb"); sh_l = m.video_.fields_completed; std::printf("@ok\\n"); }\n' + c); open(sys.argv[2], 'w').write(s)
P
c++ -O3 -DNDEBUG $EMU_ARCH -std=c++20 -DCLK_HEADLESS -Wno-everything -I$S -I$EMU_CLK/Machines/Acorn/Electron -I$EMU_DIR -I$EMU_CLK -I$R/gate/elkemu $O/elkx-shots.cpp -o $O/elkx.new $EMU_LIB $EMU_SYSLIBS
mv $O/elkx.new $O/elkx-shots; echo built $O/elkx-shots
