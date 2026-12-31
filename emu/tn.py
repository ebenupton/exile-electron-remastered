#!/usr/bin/env python3
# tn.py CLK ELKX_CPP MACHINE_HPP OUTDIR: the sources of elkx-tn, the TIMING-NEUTRAL emulator (docs/minimal-port-plan.md section 14),
# written into OUTDIR (emu/CMakeLists.txt runs it; nothing outside OUTDIR is written):
#   OUTDIR/Electron-tn.cpp  Clock Signal's Electron (CLK/Machines/Acorn/Electron/Electron.cpp), patched: from the arming fetch on,
#                           a bus cycle made with the processor's I flag clear does not advance the machine; and the stall
#   OUTDIR/machine.hpp      MACHINE_HPP, including Electron-tn.cpp in place of the stock Electron
#   OUTDIR/elkx-tn.cpp      ELKX_CPP (emu/elkx.cpp) with the commands tn, tnz and tnlog (gate/h/mkelkx-tn.sh documents them)
# The patches are gate/h/mkelkx-tn.sh's, unchanged; that script now builds through here.
# A sixth argument, inirq, writes the Electron as the gates' timing-neutral emulator had it (emu/variants/build.sh tn43): in a stall,
# from the interrupt's entry until the stalled instruction is fetched again, a cycle made with I clear takes no time either.
import os, sys
CLK, ELKX, MACH, T = sys.argv[1:5]; INIRQ = sys.argv[5:6] == ['inirq']
os.makedirs(T, exist_ok=True)
s = open(CLK + '/Machines/Acorn/Electron/Electron.cpp').read()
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
if INIRQ:
    e = "const bool tn_free = tn_on && tn_stall_pc < 0 && "
    assert s.count(e) == 1
    s = s.replace(e, "const bool tn_free = tn_on && (tn_stall_pc < 0 || tn_inirq) && ").replace("\tbool tn_on = false; int tn_stall_pc", "\tbool tn_on = false, tn_inirq = false; int tn_stall_pc")
open(T + '/Electron-tn.cpp', 'w').write(s)
m = open(MACH).read()
i = '#include "Machines/Acorn/Electron/Electron.cpp"'
assert m.count(i) == 1
open(T + '/machine.hpp', 'w').write(m.replace(i, '#include "Electron-tn.cpp"'))
x = open(ELKX).read()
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
open(T + '/elkx-tn.cpp', 'w').write(x)
