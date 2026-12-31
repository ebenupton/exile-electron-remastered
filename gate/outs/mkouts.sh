#!/bin/sh
# mkouts.sh: the timing-neutral emulator (as gate/taint/mktaint.sh takes it) with checksums of what the game sends out -> build/stage/outs/elkx-outs.  Nothing outside build/stage/outs is written.
#   outs FILE SLOT PC            the loop's sampling point; FILE rewritten every 1,000 loops: a line a channel: name, events, checksum, then events:checksum at each 1,000 loops
#   outp NAME PC SLOT KEY ITEMS  an event at each fetch of PC: ITEMS A, X, Y, mADDR.LEN.MASK (memory), iZP.LEN (LEN bytes from the pointer at ZP, + 1), qOFF.LEN (the particle ring's place at its head).  KEY -: every one; 0: only when it is not the last one;
#                                ADDR: only when it is not the last one with the same byte there (an object's slot)
#   outr NAME FILE               (2026-12-25, gate/reqs.sh) channel NAME's events (an outp's) written out too, a line each: the loop (process_keys passed), the items' bytes
#   outb SLOT LO HI FILE         (2026-12-25, gate/memaudit.py) every store by anyone into LO..HI (a bank: with SLOT paged; or main memory), the first 4,000: who, where, the registers
#   outw NAME LO HI CHANGES      an event at each store by the game (I clear) into LO..HI (main memory): its value; CHANGES 1: only a value that is not the last at that address
set -e; REPO=$(cd "$(dirname "$0")/../.." && pwd); . "$REPO/emu/env.sh"
R=$REPO; O=$R/build/stage/outs; sh "$REPO/emu/variants/build.sh" tn43 > /dev/null; PS=$EMU_DIR; mkdir -p $O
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
	// ---- outs (gate/outs/mkouts.sh)
	struct OutP { std::string nm; int pc, slot, key; std::vector<std::string> it; long n = 0; FILE *raw = nullptr; uint64_t h = 1469598103934665603ull; std::map<int, std::string> last; std::string cp; };
	static std::vector<OutP> o_p; static std::vector<OutP> o_w; static int o_spc = -1, o_ssl = 0; static long o_loops = 0; static std::string o_file; static int b_sl = -1, b_lo = 0, b_hi = -1; static FILE *b_f = nullptr; static long b_n = 0; static const uint8_t t_mode[256] = {%s}, t_acc[256] = {%s};
	static auto o_dump = [&]() { if(o_file.empty()) return; FILE *f = std::fopen(o_file.c_str(), "w"); if(!f) return; std::fprintf(f, "loops %%ld\n", o_loops); for(auto *L : {&o_p, &o_w}) for(auto &q : *L) std::fprintf(f, "%%s %%ld %%016llx %%s\n", q.nm.c_str(), q.n, (unsigned long long)q.h, q.cp.c_str()); std::fclose(f); };
	static auto o_add = [](OutP &q, int key, const std::string &b) { if(key >= 0) { auto &l = q.last[key]; if(l == b) return; l = b; } if(q.raw) { std::fprintf(q.raw, "%%ld ", o_loops); for(unsigned char c : b) std::fprintf(q.raw, "%%02x", c); std::fprintf(q.raw, "\n"); } q.n++; for(unsigned char c : b) { q.h ^= c; q.h *= 1099511628211ull; } if(key >= 0) { q.h ^= (unsigned)key & 255; q.h *= 1099511628211ull; } };
''' % (",".join(map(str, mode)), ",".join(map(str, acc)))
HOOK = r'''
		{ using RT = CPU::MOS6502::Register; auto rb = [&](unsigned a) -> uint8_t { a &= 0xffff; return a < 0x8000 ? m.ram_[a] : a < 0xc000 ? m.roms_[slot & 15][a & 0x3fff] : m.os_[a & 0x3fff]; };
			if(b_f && b_n < 4000) { const uint8_t op = rb(pc), md = t_mode[op], ac = t_acc[op]; if(ac & 2) { const unsigned X = m.m6502_.value_of(RT::X) & 255, Y = m.m6502_.value_of(RT::Y) & 255, o1 = rb(pc + 1), o2 = rb(pc + 2); unsigned ea = md == 1 ? o1 : md == 2 ? (o1 + X) & 255 : md == 3 ? (o1 + Y) & 255 : md == 4 ? o1 | o2 << 8 : md == 5 ? (o1 | o2 << 8) + X : md == 6 ? (o1 | o2 << 8) + Y : md == 7 ? rb((o1 + X) & 255) | rb((o1 + X + 1) & 255) << 8 : md == 8 ? (rb(o1) | rb((o1 + 1) & 255) << 8) + Y : 0xffffff;
				if(int(ea) >= b_lo && int(ea) <= b_hi && (ea < 0x8000 || (slot & 15) == b_sl)) { std::fprintf(b_f, "pc %04x slot %d ea %04x a %02x x %02x y %02x loop %ld\n", pc, slot & 15, ea, unsigned(m.m6502_.value_of(RT::A)) & 255, X, Y, o_loops); std::fflush(b_f); b_n++; } } }
			if(int(pc) == o_spc && (pc < 0x8000 || slot == o_ssl)) { if(++o_loops % 1000 == 0) { for(auto *L : {&o_p, &o_w}) for(auto &q : *L) { char k[40]; std::snprintf(k, sizeof k, "%ld:%08x,", q.n, unsigned(q.h ^ (q.h >> 32))); q.cp += k; } o_dump(); } }
			if(o_loops) { for(auto &q : o_p) if(int(pc) == q.pc && (pc < 0x8000 || slot == q.slot)) { std::string b; int key = q.key == -1 ? -1 : q.key < 0 ? 0 : rb(q.key);
					for(auto &t : q.it) { if(t == "A") b += char(m.m6502_.value_of(RT::A)); else if(t == "X") b += char(m.m6502_.value_of(RT::X)); else if(t == "Y") b += char(m.m6502_.value_of(RT::Y));
						else { unsigned a, n, mk = 255; int k = std::sscanf(t.c_str() + 1, "%x.%x.%x", &a, &n, &mk); if(t[0] == 'i') { a = rb(a) | rb(a + 1) << 8; a++; } else if(t[0] == 'q') { a = 0x2f80 + rb(0x2f70); a = 0x2f80 + ((rb(0x2f70)) & 0x7f) + 0; unsigned z; std::sscanf(t.c_str() + 1, "%x.%x", &z, &n); a += z; } (void)k; for(unsigned z = 0; z < n; z++) b += char(rb(a + z) & mk); } }
					o_add(q, key, b); }
				const uint8_t op = rb(pc), md = t_mode[op], ac = t_acc[op];
				if(ac == 2 && (md == 4 || md == 5 || md == 6) && !(m.m6502_.value_of(RT::Flags) & 4)) { const unsigned X = m.m6502_.value_of(RT::X) & 255, Y = m.m6502_.value_of(RT::Y) & 255; unsigned ea = rb(pc + 1) | rb(pc + 2) << 8; ea = (ea + (md == 5 ? X : md == 6 ? Y : 0)) & 0xffff;
					if(ea < 0x8000) for(auto &q : o_w) if(int(ea) >= q.pc && int(ea) <= q.slot) { const uint8_t v = (op & 3) == 1 ? m.m6502_.value_of(RT::A) : (op & 3) == 2 ? X : Y; o_add(q, q.key ? int(ea) : -1, std::string(1, char(v))); } } } }
'''
CMD = r'''		else if(cmd == "outs") { std::string a; in >> o_file >> o_ssl >> a; o_spc = int(std::stoul(a, nullptr, 16)); o_dump(); std::printf("@ok\n"); }
		else if(cmd == "outp") { OutP q; std::string a, k, l, z; in >> q.nm >> a >> q.slot >> k >> l; q.pc = int(std::stoul(a, nullptr, 16)); q.key = k == "-" ? -1 : k == "0" ? -2 : int(std::stoul(k, nullptr, 16)); std::stringstream ls(l); while(std::getline(ls, z, ',')) q.it.push_back(z); o_p.push_back(q); std::printf("@ok\n"); }
		else if(cmd == "outw") { OutP q; std::string a, b; int d; in >> q.nm >> a >> b >> d; q.pc = int(std::stoul(a, nullptr, 16)); q.slot = int(std::stoul(b, nullptr, 16)); q.key = d; o_w.push_back(q); std::printf("@ok\n"); }
		else if(cmd == "outr") { std::string n, f; in >> n >> f; for(auto &q : o_p) if(q.nm == n) { q.raw = std::fopen(f.c_str(), "w"); std::setvbuf(q.raw, nullptr, _IOLBF, 1 << 16); } std::printf("@ok\n"); }
		else if(cmd == "outb") { std::string a, b, f; in >> b_sl >> a >> b >> f; b_lo = int(std::stoul(a, nullptr, 16)); b_hi = int(std::stoul(b, nullptr, 16)); b_f = std::fopen(f.c_str(), "w"); std::printf("@ok\n"); }
		else if(cmd == "outq") { o_dump(); std::printf("@ok\n"); }
'''
x = open(PS + '/variants/tn43-elkx.cpp').read()
x = rep(x, "\tElectron::VideoOutput::real_m5_phase = true;\n", ""); x = rep(x, 'Electron::VideoOutput::real_m5_phase = v != 0; ', '')
H = "\tm.opcode_hook = [&](uint16_t pc, uint8_t slot, uint8_t sp) {\n"; C = '\t\telse if(cmd == "romm")'
x = rep(x, H, STATE.replace('%%', '%') + H + HOOK.replace('%%', '%')); x = rep(x, C, CMD + C)
open(O + '/elkx-outs.cpp', 'w').write(x)
P
c++ -O3 -DNDEBUG $EMU_ARCH -std=c++20 -DCLK_HEADLESS -Wno-everything -I$O -I$EMU_CLK/Machines/Acorn/Electron -I$EMU_DIR -I$EMU_CLK -I$R/gate/elkemu $O/elkx-outs.cpp -o $O/elkx.new \
  $EMU_LIB $EMU_SYSLIBS
mv $O/elkx.new $O/elkx-outs; echo built $O/elkx-outs
