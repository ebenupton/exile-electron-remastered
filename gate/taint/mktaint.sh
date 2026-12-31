#!/bin/sh
# mktaint.sh: the timing-neutral emulator (emu/variants/build.sh tn43: the stage's s43/tn, as bench/worst10/mkemu.sh takes it) with a taint check on main
# memory bytes -> build/stage/taint/elkx-taint.  Nothing outside build/stage/taint is written.  One command more:
#   taint LOG SLOT HEXPC ADDR,ADDR,...   (hex, below &8000) at every opcode fetch of HEXPC with SLOT paged (process_keys: the trace's
#       sampling point) every listed byte is TAINTED, whatever it holds.  A write to it clears the taint; a read of a tainted byte is a
#       FAULT.  Reads and writes are those the instruction means (effective addresses worked out from the registers at the fetch),
#       so the 6502's dummy bus reads are not taken for reads.  Any read of a listed byte with I set (interrupt code) is a FAULT too,
#       tainted or not: so an interrupt between a fetch and its write cannot hide one.
#       LOG is rewritten every 10 samples and at each new fault: "samples N faults N reads N writes N", then a line for each distinct fault.
#       "reads" (of a listed byte after its write) and "writes" show the check is seeing the bytes used.
#   dead FILE                          (the search for more dead scratch, tools/deadstores.py) every store of every instruction is followed to
#       the next read or write of its byte (main memory and the paged bank; an instruction's own bytes count as read when it runs): FILE,
#       rewritten every 1000 process_keys samples (give `taint` too), has a line per storing instruction: slot PC writes dead
set -e; REPO=$(cd "$(dirname "$0")/../.." && pwd); . "$REPO/emu/env.sh"
R=$REPO; O=$R/build/stage/taint; sh "$REPO/emu/variants/build.sh" tn43 > /dev/null; PS=$EMU_DIR; mkdir -p $O
python3 - "$O" "$EMU_DIR" "$PS" <<'P'
import sys
O, E, PS = sys.argv[1:4]
def rep(s, a, b, n=1):
    assert s.count(a) == n, (a, s.count(a)); return s.replace(a, b)
open(O + '/Electron-tn.cpp', 'w').write(open(PS + '/build/tn43/Electron-tn.cpp').read())
open(O + '/machine.hpp', 'w').write(rep(open(E + '/machine.hpp').read(), '#include "Machines/Acorn/Electron/Electron.cpp"', '#include "Electron-tn.cpp"'))
# addressing modes: 0 none, 1 zp, 2 zp,X, 3 zp,Y, 4 abs, 5 abs,X, 6 abs,Y, 7 (zp,X), 8 (zp),Y, 9 JMP (abs); access: 1 read, 2 write, 3 both
mode = [0] * 256; acc = [0] * 256
def op(c, m, a): mode[c] = m; acc[c] = a
for b in (0x00, 0x20, 0x40, 0x60, 0x80, 0xA0, 0xC0, 0xE0):          # ORA AND EOR ADC STA LDA CMP SBC
    for lo, m in ((0x05, 1), (0x15, 2), (0x0D, 4), (0x1D, 5), (0x19, 6), (0x01, 7), (0x11, 8)): op(b + lo, m, 2 if b == 0x80 else 1)
for b in (0x00, 0x20, 0x40, 0x60, 0xC0, 0xE0):                      # ASL ROL LSR ROR DEC INC
    for lo, m in ((0x06, 1), (0x16, 2), (0x0E, 4), (0x1E, 5)): op(b + lo, m, 3)
for c, m, a in ((0x24, 1, 1), (0x2C, 4, 1), (0x84, 1, 2), (0x94, 2, 2), (0x8C, 4, 2), (0x86, 1, 2), (0x96, 3, 2), (0x8E, 4, 2),
                (0xA4, 1, 1), (0xB4, 2, 1), (0xAC, 4, 1), (0xBC, 5, 1), (0xA6, 1, 1), (0xB6, 3, 1), (0xAE, 4, 1), (0xBE, 6, 1),
                (0xC4, 1, 1), (0xCC, 4, 1), (0xE4, 1, 1), (0xEC, 4, 1), (0x6C, 9, 1)): op(c, m, a)
STATE = r'''
	static FILE *d_f = nullptr; static std::string d_n; static std::vector<uint32_t> d_lw, d_wr, d_dd; static std::vector<uint8_t> d_rd;
	static auto d_ix = [](unsigned a, unsigned sl) -> unsigned { return a < 0x8000 ? a : 0x8000 + ((sl & 15) << 14) + (a & 0x3fff); };
	static auto d_dump = [&]() { if(d_n.empty()) return; FILE *f = std::fopen(d_n.c_str(), "w"); if(!f) return; for(size_t i = 0; i < d_wr.size(); i++) if(d_wr[i]) std::fprintf(f, "%%d %%04X %%u %%u\n", i < 0x8000 ? -1 : int((i - 0x8000) >> 14), i < 0x8000 ? unsigned(i) : unsigned(0x8000 + ((i - 0x8000) & 0x3fff)), d_wr[i], d_dd[i]); std::fclose(f); };
	// ---- taint (gate/taint/mktaint.sh)
	static const uint8_t t_mode[256] = {%s}, t_acc[256] = {%s};
	static std::string t_log; static int t_pc = -1, t_slot = 0; static std::vector<int> t_list; static uint8_t t_is[0x8000], t_ta[0x8000];
	static long t_samples = 0, t_faults = 0, t_reads = 0, t_writes = 0; static std::map<std::string, std::pair<long, long>> t_seen;
	static auto t_dump = [&]() { FILE *f = std::fopen(t_log.c_str(), "w"); if(!f) return; std::fprintf(f, "samples %%ld faults %%ld reads %%ld writes %%ld\n", t_samples, t_faults, t_reads, t_writes);
		for(auto &q : t_seen) std::fprintf(f, "FAULT %%s: %%ld times, the first after sample %%ld\n", q.first.c_str(), q.second.first, q.second.second); std::fclose(f); };
''' % (",".join(map(str, mode)), ",".join(map(str, acc)))
HOOK = r'''
		if(t_pc >= 0) { using RT = CPU::MOS6502::Register;
			if(int(pc) == t_pc && (pc < 0x8000 || slot == t_slot)) { for(int a : t_list) t_ta[a] = 1; if(++t_samples % 10 == 0) t_dump(); if(t_samples % 1000 == 0 || t_samples == 290) d_dump(); }
			auto rb = [&](unsigned a) -> unsigned { a &= 0xffff; return a < 0x8000 ? m.ram_[a] : a < 0xc000 ? m.roms_[slot & 15][a & 0x3fff] : m.os_[a & 0x3fff]; };
			const uint8_t op = uint8_t(rb(pc)), md = t_mode[op], ac = t_acc[op];
			if(!d_n.empty() && pc < 0xc000) for(int k = 0; k < 3; k++) if(pc + k < 0xc000) d_rd[d_ix(pc + k, slot)] = 1;
			if(md && t_samples) { const unsigned b1 = rb(pc + 1), b2 = rb(pc + 2), X = m.m6502_.value_of(RT::X) & 255, Y = m.m6502_.value_of(RT::Y) & 255; const bool isr = m.m6502_.value_of(RT::Flags) & 4;
				auto rd = [&](unsigned a) { a &= 0xffff; if(a >= 0x8000 || !t_is[a]) return; if(!t_ta[a] && !isr) { t_reads++; return; }
					char k[80]; std::snprintf(k, sizeof k, "read of &%%04X by &%%04X (slot %%d)%%s", a, pc, pc < 0x8000 ? -1 : int(slot), isr ? " with I set" : ""); t_faults++; auto &q = t_seen[k]; if(!q.first++) { q.second = t_samples; t_dump(); } };
				unsigned ea = 0;
				switch(md) { case 1: ea = b1; break; case 2: ea = (b1 + X) & 255; break; case 3: ea = (b1 + Y) & 255; break; case 4: ea = b1 | b2 << 8; break; case 5: ea = (b1 | b2 << 8) + X; break; case 6: ea = (b1 | b2 << 8) + Y; break;
					case 7: { const unsigned z = (b1 + X) & 255; rd(z); rd((z + 1) & 255); ea = rb(z) | rb((z + 1) & 255) << 8; break; }
					case 8: rd(b1); rd((b1 + 1) & 255); ea = (rb(b1) | rb((b1 + 1) & 255) << 8) + Y; break;
					case 9: ea = b1 | b2 << 8; rd(ea + 1); break; }
				if(ac & 1) rd(ea);
				if(!d_n.empty()) { auto dr = [&](unsigned a) { a &= 0xffff; if(a < 0xc000) d_rd[d_ix(a, slot)] = 1; };
					if(md == 7) { const unsigned z = (b1 + X) & 255; dr(z); dr((z + 1) & 255); } else if(md == 8) { dr(b1); dr((b1 + 1) & 255); } else if(md == 9) dr(ea + 1);
					if(ac & 1) dr(ea);
					if((ac & 2) && (ea & 0xffff) < 0xc000) { const unsigned i = d_ix(ea & 0xffff, slot), me = d_ix(pc, slot); if(d_lw[i] && !d_rd[i]) d_dd[d_lw[i] - 1]++; d_lw[i] = me + 1; d_rd[i] = 0; d_wr[me]++; } }
				ea &= 0xffff; if((ac & 2) && ea < 0x8000 && t_is[ea]) { t_ta[ea] = 0; t_writes++; } } }
'''
CMD = r'''		else if(cmd == "dead") { in >> d_n; const size_t z = 0x8000 + 16 * 0x4000; d_lw.assign(z, 0); d_wr.assign(z, 0); d_dd.assign(z, 0); d_rd.assign(z, 0); std::printf("@ok\n"); }
		else if(cmd == "taint") { std::string a, l; in >> t_log >> t_slot >> a >> l; t_pc = int(std::stoul(a, nullptr, 16)); std::memset(t_is, 0, sizeof t_is); std::memset(t_ta, 0, sizeof t_ta); t_list.clear(); std::stringstream ls(l); std::string z; bool ok = true;
			while(std::getline(ls, z, ',')) { const int q = int(std::stoul(z, nullptr, 16)); if(q < 0 || q >= 0x8000) { ok = false; continue; } t_list.push_back(q); t_is[q] = 1; } t_dump(); std::printf(ok && !t_list.empty() ? "@ok\n" : "@err taint\n"); }
'''
x = open(PS + '/variants/tn43-elkx.cpp').read()
x = rep(x, "\tElectron::VideoOutput::real_m5_phase = true;\n", ""); x = rep(x, 'Electron::VideoOutput::real_m5_phase = v != 0; ', '')
H = "\tm.opcode_hook = [&](uint16_t pc, uint8_t slot, uint8_t sp) {\n"; C = '\t\telse if(cmd == "romm")'
x = rep(x, H, STATE.replace('%%', '%') + H + HOOK.replace('%%', '%')); x = rep(x, C, CMD + C)
open(O + '/elkx-taint.cpp', 'w').write(x)
P
c++ -O3 -DNDEBUG $EMU_ARCH -std=c++20 -DCLK_HEADLESS -Wno-everything -I$O -I$EMU_CLK/Machines/Acorn/Electron -I$EMU_DIR -I$EMU_CLK -I$R/gate/elkemu $O/elkx-taint.cpp -o $O/elkx.new \
  $EMU_LIB $EMU_SYSLIBS
mv $O/elkx.new $O/elkx-taint; echo built $O/elkx-taint
