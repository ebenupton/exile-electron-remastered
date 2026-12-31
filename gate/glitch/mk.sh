#!/bin/bash
# mk.sh: build/stage/glitch/elkx-g: the real-time emulator (as gate/outs/mkouts.sh's) with the ElkSD128's own paging latch, its 6522 at &FCB0 (timers 1 and 2, IFR, IER, ACR: enough for a program that only times), faults to order,
# and a log of where every field's display registers were written and what start the ULA then took.  Commands, beside elkx's:
# ELKLEAK (for looking at the leak test's disc under each guess, dbg/mkleak.py; a gate never sets it): own: a write to &FExx in a MODE 2 line's fetches shows RAM[&7Exx]; base: RAM[&7E0x].  ELKNOALIAS: a write to &FE10-&FEFF does nothing
# ELKVIA: empty: no 6522; nt: one without timers, as the user's ElkSD128 has (T1 reads one value: the recorder's photograph, 2026-12-24); else a whole one
#   glog FILE IRQPC        a line a field: field parity | &FE02 v h value | &FE03 v h value | the last &FE07 before line 0 v h value | the lock's marker v h | the interrupt's entry v h | the first address fetched, the first on line 60 | FE07 writes on lines 0-40
#   slog FILE              every write of &FE02, &FE03 (W field parity v h reg value instruction), and of each field with one, or following one, how many of its pixels were lit (F field parity lit)
#   force F ADDR           the field that begins when F fields are complete + 1 (that is: what the end of field F finds as the start) shows from ADDR (hex), whatever was written; what the program wrote stands for the fields after
#   inject F H A B         &FE02 = A, &FE03 = B written at tick H of line 0 of field F, by nobody (its instruction in the log: 65535): a start write beside the take in a field that may be lit: gate/glitch/start.sh prove
#   alog FILE SLOT:PC:N ... every write of &FE06, the sound divider (A field parity v h value), and every time PC is reached (K N field v h): bench/audio.sh
#   rhist FILE             every access to a ULA register, by register, value, part of the field and the field's length: how many, and the least and the most h (written again every 100 fields)
#   gaddr FILE N           the next N fields' fetched addresses (313 x 128 words each)
#   fault AFTER KIND A B   AFTER fields from now, once (KIND in caps: every field from then on):
#       stall PC N         N 2 MHz cycles lost at the first fetch from PC (hex; 6815b: only in bank 6)
#       drop R 0           the write to &FE0R at the field's end is lost
#       wait R N           N cycles lost just before that write (stretching the CPU)
#       nolock N 0         the lock's read does not wait: N cycles only
#       lockline N 0       the lock's read takes N more cycles (128: the next line)
#       fe07 K N           N cycles lost before the K-th &FE07 write from line 0 on
#       parity 0 0         the field's length changes over (312 for 313)
#       spurious R V       &FE0R gets V (hex) once, at line 120
# ELKFERR=1 (environment): mode value 7 wraps at &8000 to &5800, as a Ferranti ULA's does (tile/ek/docs/ULA-NOTES.md 15.2), not to &3000.  BIN: the name to build (elkx-g)
set -e; REPO=$(cd "$(dirname "$0")/../.." && pwd); . "$REPO/emu/env.sh"; BIN=${BIN:-elkx-g}; R=$(cd "$(dirname "$0")/../.." && pwd); O=$R/build/stage/glitch; sh "$REPO/emu/variants/build.sh" sd > /dev/null; PS=$EMU_DIR; mkdir -p $O
python3 - $O $PS <<'P'
import os, sys
O, PS = sys.argv[1:]
def rep(s, a, b, n=1): assert s.count(a) >= 1, a; return s.replace(a, b, n)
x = open(PS + '/build/sd/Electron-sd.cpp').read()   # (the stage's rhw/clkov Electron: emu/variants/build.sh sd)
x = rep(x, "	forceinline Cycles perform_bus_operation(const CPU::MOS6502::BusOperation operation, const uint16_t address, uint8_t *const value) {\n		const auto [cycles, video_interrupts] = run_for_access(address);\n		signal_interrupt(video_interrupts);\n",
"""	std::function<int(uint16_t, bool, uint8_t, bool &)> g_pre;	// (glitch) before an access to &FExx: cycles lost, or the write lost
	bool tn_on = false, tn_inirq = false; int tn_stall_pc = -1, tn_stall_slot = 0; long tn_free_cycles = 0;	// (the harness's: not used here: real time)
	int g_ff = -1; uint16_t g_fv = 0; uint16_t g_op = 0; std::vector<uint16_t> g_wpc; int g_inj = -1, g_injh = 0; uint8_t g_injv[2] = {0, 0};	// (force; the instruction that wrote each start byte; inject)
	int g_stall = 0, g_lock = -1; uint64_t g_now = 0;			// cycles lost before the next access; the lock's read: this many, whatever the ULA
	struct Via { uint16_t l1 = 0xffff; uint64_t t1 = 0, t2 = 0; uint16_t c1 = 0xffff, c2 = 0xffff; uint8_t l2 = 0xff, acr = 0, ier = 0, ifr = 0, pcr = 0, ddrb = 0, ddra = 0, orb = 0, ora = 0; } via_;
	uint16_t via_count(uint16_t c, uint64_t t) const { return uint16_t(c - uint16_t((g_now - t) / 2)); }
	const bool g_nt = std::getenv("ELKVIA") && !std::strcmp(std::getenv("ELKVIA"), "nt");
	uint8_t via_rd(int r) {
		const uint64_t e1 = (g_now - via_.t1) / 2, e2 = (g_now - via_.t2) / 2; if(e1 > via_.c1) via_.ifr |= 0x40; if(e2 > via_.c2) via_.ifr |= 0x20;
		if(g_nt && (r == 4 || r == 5 || r == 8 || r == 9)) return r & 1 ? uint8_t(via_.l1 >> 8) : uint8_t(via_.l1);	// (no timers: the last value written, for ever)
		switch(r) { case 0: return via_.orb; case 1: case 15: return via_.ora; case 2: return via_.ddrb; case 3: return via_.ddra;
			case 4: via_.ifr &= ~0x40; return uint8_t(via_count(via_.c1, via_.t1)); case 5: return uint8_t(via_count(via_.c1, via_.t1) >> 8); case 6: return uint8_t(via_.l1); case 7: return uint8_t(via_.l1 >> 8);
			case 8: via_.ifr &= ~0x20; return uint8_t(via_count(via_.c2, via_.t2)); case 9: return uint8_t(via_count(via_.c2, via_.t2) >> 8); case 11: return via_.acr; case 12: return via_.pcr; case 13: return uint8_t(via_.ifr | ((via_.ifr & via_.ier & 0x7f) ? 0x80 : 0)); case 14: return via_.ier | 0x80; }
		return 0xff; }
	void via_wr(int r, uint8_t v) {
		switch(r) { case 0: via_.orb = v; break; case 1: case 15: via_.ora = v; break; case 2: via_.ddrb = v; break; case 3: via_.ddra = v; break; case 4: case 6: via_.l1 = uint16_t((via_.l1 & 0xff00) | v); break; case 7: via_.l1 = uint16_t((via_.l1 & 0xff) | v << 8); break;
			case 5: via_.l1 = uint16_t((via_.l1 & 0xff) | v << 8); via_.c1 = via_.l1; via_.t1 = g_now; via_.ifr &= ~0x40; break; case 8: via_.l2 = v; break; case 9: via_.c2 = uint16_t(v << 8 | via_.l2); via_.t2 = g_now; via_.ifr &= ~0x20; break;
			case 11: via_.acr = v; break; case 12: via_.pcr = v; break; case 13: via_.ifr &= ~v; break; case 14: if(v & 0x80) via_.ier |= v & 0x7f; else via_.ier &= ~v; break; } }
	const int g_latch = std::getenv("ELKLATCH") ? std::atoi(std::getenv("ELKLATCH")) : 768; std::vector<std::pair<int, uint8_t>> g_held; uint8_t *g_used = nullptr;
	struct LK { uint16_t v, h, a; }; std::vector<LK> g_leaks; const int g_leak = !std::getenv("ELKLEAK") ? 0 : std::getenv("ELKLEAK")[0] == 'o' ? 1 : 2; const bool g_noal = std::getenv("ELKNOALIAS") != nullptr;
	const bool g_ferr = std::getenv("ELKFERR") && *std::getenv("ELKFERR"); bool g_m7 = false;
	const bool g_via = std::getenv("ELKVIA") && *std::getenv("ELKVIA");
	forceinline Cycles perform_bus_operation(const CPU::MOS6502::BusOperation operation, const uint16_t address, uint8_t *const value) {
		if(g_ferr) { if(g_m7) video_.mode_base_ = 0x5800; g_m7 = !is_read(operation) && (address & 0xff0f) == 0xfe07 && (*value & 0x38) == 0x38; }
		const bool g_fo = g_ff >= 0 && video_.fields_completed == g_ff; const uint16_t g_rb = video_.screen_base_; if(g_fo) video_.screen_base_ = g_fv;	// (force: the start is read in one place, at the field's first line: what this field's end finds there)
		if(operation == CPU::MOS6502::BusOperation::ReadOpcode) g_op = address;
		bool g_drop = false; int g_ex = g_stall; g_stall = 0; if(g_pre && (address & 0xff00) == 0xfe00) g_ex += g_pre(address, is_read(operation), is_read(operation) ? 0 : *value, g_drop);
		uint8_t g_vi = 0; if(g_ex > 0) g_vi = video_.run_for(Cycles(g_ex)); else g_ex = 0;
		std::pair<Cycles, uint8_t> g_r; if(g_lock >= 0) { g_r = std::make_pair(Cycles(g_lock), video_.run_for(Cycles(g_lock))); g_lock = -1; } else g_r = run_for_access(address);
		const auto [g_c, g_v] = g_r; const Cycles cycles = g_c + Cycles(g_ex); const uint8_t video_interrupts = g_v | g_vi; g_now += cycles.template as<int>();
		if(g_fo) video_.screen_base_ = g_rb;
		signal_interrupt(video_interrupts);
		if(!is_read(operation) && (address == 0xfe02 || address == 0xfe03)) g_wpc.push_back(g_op);
		if(g_inj >= 0 && video_.fields_completed == g_inj && video_.v_count_ == 0 && video_.h_count_ >= g_injh) { g_inj = -1; for(int q = 0; q < 2; q++) { video_.write(uint16_t(0xfe02 + q), g_injv[q]); if(video_.capture) video_.capture->io.push_back({uint16_t(video_.v_count_), uint16_t(video_.h_count_), uint8_t(2 + q), g_injv[q], true}); g_wpc.push_back(0xffff); } }
		if(g_drop) return cycles;
		if(g_leak && !is_read(operation) && (address & 0xff00) == 0xfe00 && video_.v_count_ < 256 && video_.h_count_ < 640) g_leaks.push_back({uint16_t(video_.v_count_), uint16_t(video_.h_count_), g_leak == 1 ? uint16_t(address & 0x7fff) : uint16_t(address & 0x7f0f)});
		if(g_noal && !is_read(operation) && (address & 0xff00) == 0xfe00 && (address & 0xf0)) return cycles;
		if(g_latch) { if(!g_held.empty() && video_.v_count_ < 200) { for(auto &w : g_held) video_.write(w.first, w.second); g_held.clear(); }	// (ELKLATCH=H: a ULA that takes the start at tick H of the field's last line: what is written after that waits for the next)
			if(!is_read(operation) && (address == 0xfe02 || address == 0xfe03) && video_.v_count_ == video_.v_total() && video_.h_count_ >= g_latch) { g_held.push_back({address, *value}); if(video_.capture) video_.capture->io.push_back({uint16_t(video_.v_count_), uint16_t(video_.h_count_), uint8_t(address), *value, true}); return cycles; } }
		if(g_used && address < 0x8000) g_used[address] |= operation == CPU::MOS6502::BusOperation::ReadOpcode ? 4 : is_read(operation) ? 1 : 2;
		if(g_via && (address & 0xfff0) == 0xfcb0) { if(is_read(operation)) *value = via_rd(address & 15); else via_wr(address & 15, *value); return cycles; }
""")
open(O + '/Electron-g.cpp', 'w').write(x)
h = open(os.environ['EMU_DIR'] + '/machine.hpp').read(); open(O + '/machine.hpp', 'w').write(rep(h, '#include "Machines/Acorn/Electron/Electron.cpp"', '#include "Electron-g.cpp"'))
x = open(PS + '/variants/tnfs-elkx.cpp').read(); x = x.replace("\tElectron::VideoOutput::real_m5_phase = true;\n", "").replace('Electron::VideoOutput::real_m5_phase = v != 0; ', '')
import re; x = re.sub(r'#include "Electron[^"]*"', '', x)
H = "\tm.opcode_hook = [&](uint16_t pc, uint8_t slot, uint8_t sp) {\n"; assert H in x
x = rep(x, H, """	// (glitch)
	struct GF { int at; std::string k; int a, b; bool every, done; }; static std::vector<GF> gf; static std::string g_h; static FILE *g_s = nullptr; static int g_sn = 0; static FILE *g_f = nullptr, *g_a = nullptr; static FILE *g_al = nullptr; static std::vector<std::array<int, 3>> g_ap; static std::set<int> g_fl; static int g_an = 0, g_irq = -1, g_iv = -1, g_ih = -1, g_seven = 0, g_lockf = -1;
	auto g_on = [&](const char *k) -> GF * { for(auto &f : gf) if(!f.done && f.k == k && m.video_.fields_completed >= f.at) return &f; return nullptr; };
	m.g_pre = [&](uint16_t ad, bool rd, uint8_t v, bool &drop) -> int {
		const int r = ad & 15, lv = m.video_.v_count_; auto end = [&](GF *f) { if(!f->every) f->done = true; }; if(gf.empty()) return 0;
		if(!rd && lv >= 256 && lv < 314) { if(GF *f = g_on("drop")) if(f->a == r && (r != 7 || lv >= 308)) { drop = true; end(f); } if(GF *f = g_on("wait")) if(f->a == r && (r != 7 || lv >= 308)) { end(f); return f->b; } }
		if(rd && r == 0 && (lv <= 1 || lv >= 311) && g_lockf != m.video_.fields_completed + (lv >= 311)) { }
		if(!rd && r == 7 && lv < 200) { static int ff = -1, n = 0; if(ff != m.video_.fields_completed) { ff = m.video_.fields_completed; n = 0; } n++; if(GF *f = g_on("fe07")) if(f->a == n) { end(f); return f->b; } }
		return 0; };
""" + H + """		if(int(pc) == g_irq) { g_iv = m.video_.v_count_; g_ih = m.video_.h_count_; }
		if(g_al) for(auto &q : g_ap) if(q[1] == int(pc) && (pc < 0x8000 || q[0] == int(slot))) std::fprintf(g_al, "K %d %d %d %d\\n", q[2], m.video_.fields_completed, int(m.video_.v_count_), int(m.video_.h_count_));	// (alog: a place of the sound driver's reached)
		if(!gf.empty()) { if(GF *f = g_on("stall")) if((f->a & 0xffff) == int(pc) && (f->a < 0x10000 || f->a >> 16 == int(slot))) { m.g_stall = f->b; if(!f->every) f->done = true; }
			if(GF *f = g_on("lockpc")) if(f->a == int(pc) && slot < 8) { m.g_lock = f->b; if(!f->every) f->done = true; }
			if(m.video_.v_count_ == 120) { if(GF *f = g_on("parity")) { m.video_.field_ = !m.video_.field_; f->done = true; } if(GF *f = g_on("spurious")) { m.video_.write(0xfe00 + f->a, uint8_t(f->b)); f->done = true; } } }
""")
x = rep(x, "		const auto *c = m.video_.completed; if(!c) return;\n", """		const auto *c = m.video_.completed; if(!c) return;
		if(m.g_leak) { auto *cw = const_cast<std::remove_const_t<std::remove_pointer_t<decltype(c)>> *>(c); for(const auto &k : m.g_leaks) { const uint8_t b = m.ram_[k.a]; const int x = k.h & ~7; for(int q = 0; q < 8; q++) { const uint8_t t = q < 4 ? b >> 1 : b; cw->pix[k.v][x + q] = uint8_t((t & 1) << 2 | (t >> 1 & 2) | (t >> 4 & 1)); } } m.g_leaks.clear(); }
		if(g_f) { int e[6] = {-1, -1, -1, -1, -1, -1}, d[3] = {-1, -1, -1}, mk = -1, mh = -1, n7 = 0; bool f7 = false; for(const auto &a : c->io) { if(a.write && a.v >= 300) for(int q = 0; q < 3; q++) if(a.reg == (q == 2 ? 7 : 2 + q)) { e[2 * q] = a.v; e[2 * q + 1] = a.h; d[q] = a.value; } if(a.write && a.reg == 7 && a.v < 40) { f7 = true; n7++; } if(!a.write && a.reg == 0 && !f7) { mk = a.v; mh = a.h; } }
			int a0 = 0xffff, a1 = 0xffff; for(int q = 0; q < 128 && a0 == 0xffff; q++) a0 = c->addr[0][q]; for(int q = 0; q < 128 && a1 == 0xffff; q++) a1 = c->addr[60][q];
			std::fprintf(g_f, "%d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d\\n", oldfield, int(c->field), e[0], e[1], d[0], e[2], e[3], d[1], e[4], e[5], d[2], mk, mh, g_iv, g_ih, a0, a1, n7); std::fflush(g_f); }
		if(!g_h.empty()) { static std::map<std::string, std::array<long, 3>> H; static int n = 0;
			for(const auto &a : c->io) { const int v = a.v; const char *z = v == 0 ? "0" : v < 9 ? "1-8" : v == 9 ? "9" : v < 19 ? "10-18" : v == 19 ? "19" : v < 29 ? "20-28" : v == 29 ? "29" : v < 199 ? "30-198" : v == 199 ? "199" : v < 255 ? "200-254" : v < 300 ? "255-299" : v < 311 ? "300-310" : v == 311 ? "311" : "312";
				char k[64]; std::snprintf(k, sizeof k, "%c %x %02x %s %d", a.write ? 'W' : 'R', a.reg, a.write ? a.value : 0, z, int(c->field)); auto &e = H.try_emplace(k, std::array<long, 3>{0, 99999, -1}).first->second; e[0]++; e[1] = std::min<long>(e[1], a.h); e[2] = std::max<long>(e[2], a.h); }
			static int wf = 0, wl = 0, wm = 0; { int l = 0; for(int v = 30; v < 200; v++) { int last = -1; for(int q = 0; q < 128; q++) { const int d = c->addr[v][q]; if(d == 0xffff) continue; if(last >= 0x7f00 && d >= 0x5800 && d < 0x5a00) { l++; break; } last = d; } } if(l) { wf++; wl += l; wm = std::max(wm, l); } }
			if(++n % 100 == 0) { FILE *q = std::fopen(g_h.c_str(), "w"); std::fprintf(q, "N %d\\nwrapped-to-5800 fields %d lines %d most %d\\n", n, wf, wl, wm); for(auto &e : H) std::fprintf(q, "%s %ld %ld %ld\\n", e.first.c_str(), e.second[0], e.second[1], e.second[2]); std::fclose(q); } }
		if(g_s) { size_t g_wn = 0; static bool g_wbad = false; for(const auto &a : c->io) if(a.write && (a.reg == 2 || a.reg == 3)) { std::fprintf(g_s, "W %d %d %d %d %d %d %d\\n", oldfield, int(c->field), a.v, a.h, a.reg, a.value, g_wn < m.g_wpc.size() ? int(m.g_wpc[g_wn]) : -1); g_wn++; if(a.v < 300) g_sn = 3; } if(g_wn != m.g_wpc.size() && !g_wbad) { g_wbad = true; std::fprintf(g_s, "X %d writes and instructions out of step\\n", oldfield); } m.g_wpc.clear(); if(g_fl.count(oldfield)) g_sn = std::max(g_sn, 1);
			if(g_sn) { long lit = 0; for(int y = 0; y < 313; y++) for(int q = 0; q < 1024; q++) lit += c->pix[y][q] != 0;	/* (every pixel of the field, borders too) */ std::fprintf(g_s, "F %d %d %ld\\n", oldfield, int(c->field), lit); g_sn--; } std::fflush(g_s); }
		if(g_al) { for(const auto &a : c->io) if(a.write && a.reg == 6) std::fprintf(g_al, "A %d %d %d %d %d\\n", oldfield, int(c->field), a.v, a.h, a.value); std::fflush(g_al); }
		if(g_a && g_an > 0) { std::fwrite(c->addr, 1, sizeof c->addr, g_a); if(!--g_an) { std::fclose(g_a); g_a = nullptr; } }
""")
C = '\t\telse if(cmd == "romm")'
x = rep(x, C, """		else if(cmd == "glog") { std::string f, a; in >> f >> a; if(g_f) std::fclose(g_f); g_f = f == "-" ? nullptr : std::fopen(f.c_str(), "w"); if(!a.empty()) g_irq = int(std::stoul(a, nullptr, 16)); std::printf("@ok\\n"); }
		else if(cmd == "slog") { std::string f; in >> f; g_s = std::fopen(f.c_str(), "w"); std::printf("@ok\\n"); }
		else if(cmd == "alog") { std::string f, z; in >> f; g_ap.clear(); while(in >> z) { const size_t c1 = z.find(':'), c2 = z.find(':', c1 + 1); g_ap.push_back({std::stoi(z.substr(0, c1)), int(std::stoul(z.substr(c1 + 1, c2 - c1 - 1), nullptr, 16)), std::stoi(z.substr(c2 + 1))}); } g_al = std::fopen(f.c_str(), "w"); std::setvbuf(g_al, nullptr, _IOFBF, 1 << 20); std::printf("@ok\\n"); }
		else if(cmd == "force") { std::string v; in >> m.g_ff >> v; m.g_fv = uint16_t(std::stoul(v, nullptr, 16)); g_fl.insert(m.g_ff); g_fl.insert(m.g_ff + 1); std::printf("@ok\\n"); }
		else if(cmd == "inject") { std::string a, b; in >> m.g_inj >> m.g_injh >> a >> b; m.g_injv[0] = uint8_t(std::stoul(a, nullptr, 16)); m.g_injv[1] = uint8_t(std::stoul(b, nullptr, 16)); std::printf("@ok\\n"); }
		else if(cmd == "rhist") { in >> g_h; std::printf("@ok\\n"); }
		else if(cmd == "gaddr") { std::string f; in >> f >> g_an; g_a = std::fopen(f.c_str(), "wb"); std::printf("@ok\\n"); }
		else if(cmd == "fault") { GF f; std::string a, b; int n; in >> n >> f.k >> a >> b; f.at = m.video_.fields_completed + n; f.every = f.k[0] >= 'A' && f.k[0] <= 'Z'; for(auto &ch : f.k) ch = char(std::tolower(ch)); f.done = false; const bool hx = f.k == "stall" || f.k == "lockpc"; f.a = int(std::stoul(a, nullptr, hx ? 16 : 10)); f.b = int(std::stol(b, nullptr, f.k == "spurious" ? 16 : 10)); gf.push_back(f); std::printf("@ok\\n"); }
		else if(cmd == "used") { static uint8_t u[0x8000]; if(!m.g_used) { m.g_used = u; std::printf("@ok\\n"); } else { std::string s; int q = 0; while(q < 0x3000) { int e = q; while(e < 0x3000 && !u[e]) e++; if(e - q >= 6) { char b[32]; std::snprintf(b, sizeof b, " %04x-%04x(%d)", q, e - 1, e - q); s += b; } q = e + 1; } std::fprintf(stderr, "UNUSED%s\\n", s.c_str()); std::printf("@ok\\n"); } }
		else if(cmd == "faultoff") { gf.clear(); std::printf("@ok\\n"); }
""" + C)
open(O + '/elkx-g.cpp', 'w').write('#include <cstring>\n#include <map>\n#include <array>\n#include <set>\n' + x)
P
c++ -O3 -DNDEBUG $EMU_ARCH -std=c++20 -DCLK_HEADLESS -Wno-everything -I$O -I$EMU_CLK/Machines/Acorn/Electron -I$EMU_DIR -I$EMU_CLK -I$R/gate/elkemu $O/elkx-g.cpp -o $O/$BIN.new $EMU_LIB $EMU_SYSLIBS
mv $O/$BIN.new $O/$BIN; echo built $O/$BIN
