#!/bin/sh
# mkelkx-tn.sh: a private emulator for the TIMING-NEUTRAL comparison of two builds (docs/minimal-port-plan.md
# section 14) -> build/min/tn/elkx.  It is build/min/elkx's source (gate/h/mkelkx.sh) on a private, patched copy of
# Clock Signal's Electron (~/elkgame is read, never written), with one command more:
#   tn SEED P256 ARMPC ARMSLOT PC:SLOT:ALWAYS ...
#   tnz PC SLOT ADDR:VAL ...   (at every fetch of PC, main-memory bytes are set: see section 14, play_sound's leftover)
# From the first fetch of ARMPC (the game's min_start), the FOREGROUND TAKES NO TIME: a bus cycle made with the
# processor's I flag clear does not advance the video (or anything else).  Time passes only (a) with I set (the
# interrupt, from its entry to its RTI; and the game's own SEI stretches: the start, a view jump), and (b) in a
# STALL: at a fetch of one of the marked PCs with I clear the emulator, by its own pseudo-random sequence (SEED;
# P256 in 256 a marked fetch, or always), holds the processor at that instruction (it reads JMP-to-itself there)
# until one whole interrupt has been taken and has returned.  So where the fields fall in the game's loop is a
# function of the sequence of marked fetches alone, not of how long the code between them takes: two builds whose
# game logic is the same see the same views at the same points and must leave the same state at every loop.
set -e
cd "$(dirname "$0")/../.."
E=$HOME/elkgame; T=build/min/tn; mkdir -p $T
mkdir -p $T/base; ELKXCPP=$T/base/elkx0.cpp ELKXOUT=$T/base/elkx0 sh gate/h/mkelkx.sh > /dev/null
python3 - <<'P'
import os
E = os.path.expanduser('~/elkgame/emu'); T = 'build/min/tn'
s = open(E + '/clk/Machines/Acorn/Electron/Electron.cpp').read()
a = "\t\tconst auto [cycles, video_interrupts] = run_for_access(address);\n"
assert s.count(a) == 1
s = s.replace(a, "\t\tconst bool tn_free = tn_on && tn_stall_pc < 0 && !(m6502_.value_of(CPU::MOS6502::Register::Flags) & 0x04);\n"
    "\t\tif(tn_free) ++tn_free_cycles;\n"
    "\t\tconst auto [cycles, video_interrupts] = tn_free ? std::pair<Cycles, uint8_t>(Cycles(0), uint8_t(0)) : run_for_access(address);\n")
b = "\t\tif(os_trap && operation == CPU::MOS6502::BusOperation::ReadOpcode && address >= 0xff00) {"
assert s.count(b) == 1
s = s.replace(b, "\t\tif(tn_stall_pc >= 0 && is_read(operation) && unsigned(int(address) - tn_stall_pc) < 3u && (address < 0x8000 || int(active_rom_) == tn_stall_slot)) {\n"
    "\t\t\tconst int q = int(address) - tn_stall_pc; *value = q == 0 ? 0x4c : q == 1 ? uint8_t(tn_stall_pc & 255) : uint8_t(tn_stall_pc >> 8);\n\t\t}\n" + b)
c = "\t\treturn cycles;\n\t}\n\n\tvoid flush_output(int outputs) final {"
assert s.count(c) == 1
s = s.replace(c, "\t\treturn tn_free ? Cycles(1) : cycles;\n\t}\n\n\tvoid flush_output(int outputs) final {")
d = "\tstd::function<void(uint16_t, uint8_t, uint8_t)> opcode_hook;"
assert s.count(d) == 1
s = s.replace(d, "\tbool tn_on = false; int tn_stall_pc = -1, tn_stall_slot = 0; long tn_free_cycles = 0;\n" + d)
open(T + '/Electron-tn.cpp', 'w').write(s)
m = open(E + '/machine.hpp').read()
i = '#include "Machines/Acorn/Electron/Electron.cpp"'
assert m.count(i) == 1
open(T + '/machine.hpp', 'w').write(m.replace(i, '#include "Electron-tn.cpp"'))
x = open(T + '/base/elkx0.cpp').read()
h = "\tm.opcode_hook = [&](uint16_t pc, uint8_t slot, uint8_t sp) {\n"
assert x.count(h) == 1
x = x.replace(h, "\tstatic int tn_arm_pc = -1, tn_arm_slot = 0, tn_p = 0, tn_irqs = 0; static uint32_t tn_rng = 1; static long tn_stalls = 0, tn_marks = 0, tn_run = 0; struct TM { int pc, slot, always; }; static std::vector<TM> tn_m; static bool tn_dead = false; struct TZ { int pc, slot, addr, val; }; static std::vector<TZ> tn_z; static long tn_zn = 0;\n" + h +
    "\t\tif(!tn_z.empty() && m.tn_on) for(auto &q : tn_z) if(q.pc == int(pc) && (pc < 0x8000 || q.slot == slot)) { m.ram_[q.addr & 0x7fff] = uint8_t(q.val); tn_zn++; }\n"
    "\t\tif(tn_arm_pc >= 0) {\n"
    "\t\t\tif(!m.tn_on) { if(int(pc) == tn_arm_pc && slot == tn_arm_slot) m.tn_on = true; }\n"
    "\t\t\telse if(m.tn_stall_pc >= 0) { if(pc == 0xDAE7) tn_irqs++; else if(int(pc) == m.tn_stall_pc && (pc < 0x8000 || slot == m.tn_stall_slot) && tn_irqs >= 1) { m.tn_stall_pc = -1; tn_run = 0; } }\n"
    "\t\t\telse { using R2 = CPU::MOS6502::Register; if(!(m.m6502_.value_of(R2::Flags) & 4)) { if(++tn_run > 400000000L && !tn_dead) { tn_dead = true; std::fprintf(stderr, \"tn: the foreground has run 400M instructions without a marked fetch (pc %04x)\\n\", pc); }\n"
    "\t\t\t\tfor(auto &q : tn_m) if(q.pc == int(pc) && (pc < 0x8000 || q.slot == slot)) { tn_marks++; tn_rng = tn_rng * 1664525u + 1013904223u; if(q.always || int((tn_rng >> 16) & 255) < tn_p) { m.tn_stall_pc = pc; m.tn_stall_slot = slot; tn_irqs = 0; tn_stalls++; } break; } } }\n"
    "\t\t}\n")
c2 = '\t\telse if(cmd == "romm")'
assert x.count(c2) == 1
x = x.replace(c2, '\t\telse if(cmd == "tn") { std::string a; unsigned sd; in >> sd >> tn_p >> a >> tn_arm_slot; tn_rng = sd; tn_arm_pc = int(std::stoul(a, nullptr, 16)); tn_m.clear(); std::string z; while(in >> z) { size_t c1 = z.find(\':\'), c3 = z.find(\':\', c1 + 1); tn_m.push_back({int(std::stoul(z.substr(0, c1), nullptr, 16)), std::stoi(z.substr(c1 + 1, c3 - c1 - 1)), std::stoi(z.substr(c3 + 1))}); } std::printf("@ok\\n"); }\n'
    '\t\telse if(cmd == "tnz") { std::string a; int sl; in >> a >> sl; int pc = int(std::stoul(a, nullptr, 16)); std::string z; while(in >> z) { size_t c1 = z.find(\':\'); tn_z.push_back({pc, sl, int(std::stoul(z.substr(0, c1), nullptr, 16)), int(std::stoul(z.substr(c1 + 1), nullptr, 16))}); } std::printf("@ok\\n"); }\n'
    '\t\telse if(cmd == "tnlog") { std::printf("@tn marks %ld stalls %ld free_cycles %ld dead %d pokes %ld\\n", tn_marks, tn_stalls, m.tn_free_cycles, int(tn_dead), tn_zn); }\n' + c2)
open(T + '/elkx.cpp', 'w').write(x)
P
c++ -O3 -DNDEBUG -arch arm64 -std=c++20 -DCLK_HEADLESS -Wno-everything -I$T -I$E/emu/clk/Machines/Acorn/Electron -I$E/emu -I$E/emu/clk -Igate/elkemu $T/elkx.cpp -o $T/elkx.new \
  $E/build-emu/libclkcore.a -lz -framework Accelerate
mv $T/elkx.new $T/elkx
echo built $T/elkx
