// elkx: an Acorn Electron (Clock Signal's core, third_party/CLK) driven over stdin, for the Electron build of
// Exile: the harness emulator every test and proof of the port runs on.  One command a line; each command that
// answers prints one line starting "@".  Built by emu/CMakeLists.txt (emu/README.md).
//
// This is the one source of the emulator.  It is, byte for byte apart from these comments, the playthrough's
// emulator (autoplay/pin7/elkx.cpp): the gate's emulator (formerly gate/elkemu/elkx.cpp), with the commands
// gate/h/mkelkx.sh added (rput, snapr, key, hits, hitlog, pokeat, espan, espanlog; lspan with sixteen marks)
// and those the playthrough's tools added (fork, exit, kmat, tlog, cnt, cntget, now).
//
// Usage: elkx [ROMDIR]  (default "roms": os.rom, basic.rom and, for a disc machine, DFS-1770-2.20.rom;
// the build writes emu/build/roms).  Environment:
//   ELKDISC=SSD             a machine with a disc: Plus 3 hardware, the DFS in slot ELKFS (default 7), sideways
//                           RAM only in ELKRAM's slots (hex digits, default "0123456")
//   ELKTIMLATE, ELKTIMLOG   (diagnostics on stderr from the timing check)
//
//   boot SECS               run SECS seconds of emulated time
//   shiftbreak              hold SHIFT through the next reset (SHIFT+BREAK: the disc boots)
//   break                   BREAK pressed for 200 slices, then let go
//   quit                    "@ok", and end
//   type TEXT               type through the OS ("\n" = RETURN)
//   ram HEXADDR FILE        load FILE into main RAM
//   rom SLOT HEXOFS FILE    load FILE into sideways RAM slot SLOT at offset HEXOFS (0-&3FFF)
//   romput SLOT HEXADDR HEX bytes into sideways RAM slot SLOT, at once
//   bp HEXPC SLOT           the breakpoint: an opcode fetch at HEXPC (with sideways slot SLOT paged,
//                           when HEXPC is in &8000-&BFFF; SLOT 99: any)
//   wild LO HI SLOT         a second breakpoint: any opcode fetch in LO-HI
//   put HEXADDR HEX         bytes to write into main RAM at the next breakpoint, before its snapshot
//   rput SLOT HEXADDR HEX   bytes to write into sideways RAM slot SLOT at the next breakpoint
//   run MAXFIELDS           run to the breakpoint: "@hit FIELDS" (main RAM snapshotted there), or
//                           "@timeout"
//   snap HEXADDR HEXLEN     the snapshot's bytes: "@m HEX"
//   snapr HEXADDR HEXLEN    the breakpoint's paged slot as it was at the hit: "@m HEX"
//   mem HEXADDR HEXLEN      main RAM now: "@m HEX"
//   romm SLOT HEXADDR HEXLEN   sideways RAM now: "@m HEX"
//   fields N                run N fields: "@ok"
//   key HEX 0|1             a key of the Electron's matrix (Electron::Key: column * 16 + bit) held or let go
//   kmat HEX28              the keyboard matrix's fourteen columns (column 0 first; a key's bits as the game
//                           reads them), at once
//   fork BASE / exit        a copy of the whole machine (fork(2)), driven through the FIFOs BASE.in and
//                           BASE.out: "@ok PID"; exit ends a copy
//   lockr                   the marker read before the lock read (&FE00, line 0): "@lr MINH MAXH FIELDS OFFLINE0 TMIN TMAX", since the
//                           last; TMIN, TMAX: where in its line the field before's last &FE07 write (line 0's mode) fell
//   leak [Y0 Y1]            the leak byte, &7E07, since the last: "@lk shown N stores M checked K": &FE07 writes in the fetches of
//                           lines Y0-Y1 (default 29-157) made with it non-zero; non-zero stores to it on those lines; writes checked;
//                           then (port section 50) for &FE07, &FE08 and &FE09 (RAM[&7E07], [&7E08], [&7E09]) over lines 29-158:
//                           "| ... fe07 S/W fe08 S/W fe09 S/W; where: REG@{win,158}{L,M,R}xN" (L: h < 128, R: h >= 576)
//   timing                  the raster positions of the window's palette line and exit writes over
//                           the fields since the last "timing": "@t ..."
//   screen FILE             the last field's picture as a PPM (1024 x 313, colours 0-7)
//   io                      the last field's &FExx accesses: "@io V/HRrr=vv ..."
//   regs                    "@r PC A X Y S P SLOT FIELDS V H"
//   trace N                 the last N (up to 4096) instructions: "@tr PC SLOT A X Y S" lines
//   irqlog                  the last 16 interrupt entries: "@il ..." lines
//   irqpos TH               where the interrupt was entered against display end: "@ip ... | late ..."
//   ww LO HI [PCLO PCHI [STOP]] / wwlog    a watch on main-RAM stores into [LO, HI): the last 64, "@w ..." lines
//   span TOP EXIT SLOT DECL TAG / span2 TOP SLOT DECL TAG / spanlog   the time between arrivals at a
//                           scheduler's loop top, against the declared cost it keeps in sideways RAM: "@s ..."
//   lspan A B [MARK...] / lspanlog    the time from PC A to PC B, by which of up to sixteen marked PCs came
//                           between: "@l path M: LEN xN"
//   espan S:E ... [m MARK ...] / espanlog   spans from each start PC to its end PC, in 2 MHz cycles: "@e ..."
//   hits SPC... / hitlog    how often each PC is reached (SPC: hex, slot * &10000 + PC; below &8000 any slot): "@h ..."
//   cnt PC... / cntget      counts of opcode fetches at the PCs since the last cntget: "@c n n ..."
//   tlog FILE PC... / tlog -   every opcode fetch at one of the PCs: "pc time v h mode slot" lines to FILE
//                           (time: 1/16 us, continuous)
//   now                     "@n TIME V H MODE": the continuous time (1/16 us), the raster and the mode
//   pokeat HEXPC SLOT HEXADDR HEX   at every opcode fetch of HEXPC, the bytes are written to main memory at HEXADDR
//   plog FILE SLOT PC A:N,... / plogend   at PC in SLOT, a line of the slot's bytes at the ranges, to FILE
//   pmark NAME PC SLOT / prof 0|1   a profile of time by marked routine: "@p NAME=TIME/COUNT ..."
//   pcprof [1|FILE]         a profile of time and executions by (slot, PC): on, or written to FILE
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <iostream>
#include <map>
#include <sstream>
#include <unistd.h>
#include <csignal>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/types.h>
#include "machine.hpp"

namespace {
std::vector<uint8_t> slurp(const std::string &p) {
	std::vector<uint8_t> d; FILE *f = std::fopen(p.c_str(), "rb");
	if(!f) { std::printf("@err nofile %s\n", p.c_str()); return d; }
	uint8_t b[65536]; size_t n; while((n = std::fread(b, 1, sizeof b, f)) > 0) d.insert(d.end(), b, b + n);
	std::fclose(f); return d;
}
std::string hexs(const uint8_t *p, size_t n) { static const char *H = "0123456789abcdef"; std::string s; for(size_t i = 0; i < n; i++) { s += H[p[i] >> 4]; s += H[p[i] & 15]; } return s; }
}

// (ui stage) a machine with a disc: Plus 3 hardware, the DFS in slot ELKFS, sideways RAM only in ELKRAM's slots
std::unique_ptr<elk::Machine> make_fs_machine(const std::string &romdir, const std::string &media) {
	Analyser::Static::Acorn::ElectronTarget target;
	target.has_sideways_ram = true;
	for(auto &t : Analyser::Static::GetTargets(media)) {
		if(t->machine == Analyser::Machine::Electron) target.media = static_cast<Analyser::Static::Acorn::ElectronTarget *>(t.get())->media;
		else if(t->machine == Analyser::Machine::BBCMicro && target.media.empty()) target.media.disks = static_cast<Analyser::Static::Acorn::BBCMicroTarget *>(t.get())->media.disks;
	}
	if(target.media.disks.empty()) throw std::runtime_error("no disc in " + media);
	target.has_dfs = true; target.has_acorn_adfs = false; target.has_pres_adfs = false;
	target.loading_command.clear(); target.should_shift_restart = false;
	auto m = std::make_unique<elk::Machine>(target, [&](const ROM::Request &r) { return elk::fetch_roms(romdir, r, "elkx"); });
	auto opts = m->get_options(); dynamic_cast<Electron::Machine::Options *>(opts.get())->quick_load = false; m->set_options(opts);
	m->shift_restart_counter_ = 0;
	const int fs = std::getenv("ELKFS") ? std::atoi(std::getenv("ELKFS")) : 7;
	const std::string ram = std::getenv("ELKRAM") ? std::getenv("ELKRAM") : "0123456";
	static uint8_t dfs[16384]; std::memcpy(dfs, m->roms_[0], 16384);
	for(int sl = 0; sl < 16; sl++) {
		if(sl >= 8 && sl < 12) continue;	// (keyboard, BASIC)
		const bool isram = ram.find(char(sl < 10 ? '0' + sl : 'a' + sl - 10)) != std::string::npos;
		std::memset(m->roms_[sl], 0xff, 16384);
		m->rom_inserted_[sl] = isram; m->rom_write_masks_[sl] = isram;
	}
	std::memcpy(m->roms_[fs], dfs, 16384); m->rom_inserted_[fs] = true; m->rom_write_masks_[fs] = false;
	return m;
}

int main(int argc, char **argv) {
	std::string romdir = argc > 1 ? argv[1] : "roms";
	std::unique_ptr<elk::Machine> mp;
	const char *ed = std::getenv("ELKDISC");
	try { mp = ed ? make_fs_machine(romdir, ed) : elk::make_machine(romdir, "", "elkx"); } catch(const std::exception &e) { std::printf("@err %s\n", e.what()); return 1; }
	auto &m = *mp;
	m.video_.capture = new Electron::VideoOutput::Capture();
	m.video_.completed = new Electron::VideoOutput::Capture();

	int bp_pc = -1, bp_slot = 99; bool hit = false; int wild_lo = -1, wild_hi = -1, wild_slot = 99;
	std::vector<std::pair<uint16_t, std::vector<uint8_t>>> puts;
	static uint8_t snap[0x8000];
	static uint8_t snaprom[0x4000]; struct RP { int slot; unsigned addr; std::vector<uint8_t> d; }; static std::vector<RP> rputs;
	struct PM { std::string name; int pc, slot; }; static std::vector<PM> pmarks; static bool prof_on = false; static long prof_last = 0;
	static std::vector<std::pair<std::string, int>> pstack = {{"game", 0x1ff}}; static std::map<std::string, long> ptime, pcount;
	static uint64_t *pcprof = nullptr; static size_t prof_prev = 0;	// per (slot, PC): time (1/16 us), executions
	struct TR { uint16_t pc; uint8_t slot, a, x, y, s; };
	static TR ring[4096]; static unsigned rn = 0;
	struct IL { uint16_t pc; uint8_t slot, f4, now, s; }; static IL irqlog[16]; static unsigned irqn = 0;
	static std::map<int, long> irqpos; static std::map<std::string, long> late; static int late_at = 1 << 30;
	// span: the time between successive arrivals at one PC (a scheduler's loop top), against a declared
	// cost the program keeps in sideways RAM: "tag declared actual" counted (spanlog)
	static int sp_top2 = -1, sp_slot2 = -1; static int sp_top = -1, sp_exit = -1, sp_slot = 0, sp_d1 = 0, sp_t1 = 0, sp_d2 = 0, sp_t2 = 0; static long sp_last = -1; static std::map<std::string, long> sp_log;
	// lspan: the time from one PC to another (any slot), counted by which of up to four marked PCs came between
	static int ls_a = -1, ls_b = -1, ls_m[16] = {-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1}; static long ls_t0 = -1; static int ls_seen = 0; static std::map<std::string, long> ls_log;
	// plog: at a PC in a slot, append the given sideways-RAM bytes (of that slot) to a file, a line a hit
	static FILE *pl_f = nullptr; static int pl_pc = -1, pl_slot = -1; static std::vector<std::pair<int,int>> pl_r;
	static long *hitc = nullptr; static std::vector<int> hit_pcs;
	struct PKA { int pc, slot; unsigned addr; std::vector<uint8_t> d; }; static std::vector<PKA> pokeats;
	static std::vector<std::pair<int,int>> es_p; static std::vector<int> es_m; static long es_t0 = -1; static int es_k = -1, es_seen = 0; static std::map<std::string, long> es_log;
	static FILE *tl_f = nullptr; static std::vector<int> tl_pcs; static std::vector<int> cn_pcs; static std::vector<long> cn_n; static long t_acc = 0; static int t_f = -1, t_v = 0;
	auto tnow = [&]() { if(int(m.video_.fields_completed) != t_f) { if(t_f >= 0) t_acc += 1024L * (t_v + 1); t_f = int(m.video_.fields_completed); } t_v = int(m.video_.v_count_); return t_acc + long(m.video_.v_count_) * 1024 + m.video_.h_count_; };
	m.opcode_hook = [&](uint16_t pc, uint8_t slot, uint8_t sp) {
		{ const long tn = tnow(); const int key = pc < 0x8000 ? pc : ((slot & 15) << 16) | pc;
		  for(size_t q = 0; q < cn_pcs.size(); q++) if(cn_pcs[q] == key) cn_n[q]++;
		  if(tl_f) for(int q : tl_pcs) if(q == key) { std::fprintf(tl_f, "%x %ld %d %d %d %d\n", key, tn, int(m.video_.v_count_), int(m.video_.h_count_), int(m.video_.mode_), int(slot)); break; } }
		if(!es_p.empty()) { static long es_acc = 0; static int es_f = -1, es_v = 0; if(int(m.video_.fields_completed) != es_f) { if(es_f >= 0) es_acc += 1024L * (es_v + 1); es_f = int(m.video_.fields_completed); } es_v = int(m.video_.v_count_);
			const long enow = es_acc + long(m.video_.v_count_) * 1024 + m.video_.h_count_;   // (continuous across fields: a field is as many lines as it was seen to have)
			if(es_k >= 0 && int(pc) == es_p[es_k].second) { char k[64]; std::snprintf(k, sizeof k, "span %d marks %x: %ld", es_k, es_seen, (enow - es_t0) / 8); es_log[k]++; es_k = -1; }
			if(es_k >= 0) { for(size_t q = 0; q < es_m.size(); q++) if(int(pc) == es_m[q]) es_seen |= 1 << q; }
			for(size_t q = 0; q < es_p.size(); q++) if(int(pc) == es_p[q].first) { es_k = int(q); es_t0 = enow; es_seen = 0; } }
		for(auto &q : pokeats) if(q.pc == int(pc) && (pc < 0x8000 || q.slot == slot)) for(size_t k = 0; k < q.d.size(); k++) m.ram_[(q.addr + k) & 0x7fff] = q.d[k];
		if(hitc) { long &hq = hitc[pc < 0x8000 ? pc : ((slot & 15) << 16) | pc]; if(hq >= 0) hq++; }
		if(pl_f && int(pc) == pl_pc && slot == pl_slot) { for(auto &q : pl_r) { for(int k = 0; k < q.second; k++) std::fprintf(pl_f, "%02x", m.roms_[slot][(q.first + k) & 0x3fff]); std::fputc(' ', pl_f); } std::fputc('\n', pl_f); }
		if(ls_a >= 0) { const long lnow = long(m.video_.fields_completed) * 400000L + long(m.video_.v_count_) * 1024 + m.video_.h_count_;
			if(int(pc) == ls_a) { ls_t0 = lnow; ls_seen = 0; }
			else if(ls_t0 >= 0) { for(int q = 0; q < 16; q++) if(int(pc) == ls_m[q]) ls_seen |= 1 << q;
				if(int(pc) == ls_b) { char k[48]; std::snprintf(k, sizeof k, "path %x: %ld", ls_seen, (lnow - ls_t0) / 8); ls_log[k]++; ls_t0 = -1; } } }
		if(sp_top >= 0 && (((slot == sp_slot || pc < 0x8000) && int(pc) == sp_top) || ((pc < 0x8000 || slot == (sp_slot2 < 0 ? sp_slot : sp_slot2)) && (int(pc) == sp_top2 || int(pc) == sp_exit)))) {
			const long now = long(m.video_.fields_completed) * 400000L + long(m.video_.v_count_) * 1024 + m.video_.h_count_;
			if(sp_last >= 0) { const bool q = int(pc) == sp_top; const uint8_t *r = m.roms_[q || sp_slot2 < 0 ? sp_slot : sp_slot2]; const int sp_t = q ? sp_t1 : sp_t2, sp_d = q ? sp_d1 : sp_d2; char k[64];   // (the tag and declared cost of the scheduler that reached here)
				std::snprintf(k, sizeof k, "%02x%02x%02x%02x %d %ld%s%s", r[sp_t & 0x3fff], r[(sp_t + 1) & 0x3fff], r[(sp_t + 2) & 0x3fff], r[(sp_t + 3) & 0x3fff], r[sp_d & 0x3fff] | r[(sp_d + 1) & 0x3fff] << 8, (now - sp_last) / 8, m.video_.v_count_ < 60 ? "T" : "", int(pc) == sp_exit ? " x" : "");
				sp_log[k]++; }
			sp_last = int(pc) == sp_exit ? -1 : now; }
		using R = CPU::MOS6502::Register;
		if(pc == 0xDAE7) { const TR &pv = ring[(rn - 1) & 4095]; irqlog[irqn++ & 15] = {pv.pc, pv.slot, m.ram_[0xF4], slot, sp};
			const int pos = m.video_.v_count_ * 1024 + m.video_.h_count_;   // the interrupt's entry, against display end
			if(m.video_.v_count_ >= 249 && m.video_.v_count_ < 262) { irqpos[(pos - 249 * 1024) >> 6]++; if(pos > late_at) { char k[48]; std::snprintf(k, sizeof k, "%04x/%d", pv.pc, pv.slot); late[k]++; } } }
		ring[rn++ & 4095] = {pc, slot, uint8_t(m.m6502_.value_of(R::A)), uint8_t(m.m6502_.value_of(R::X)), uint8_t(m.m6502_.value_of(R::Y)), sp};
		if(!hit && wild_lo >= 0 && pc >= wild_lo && pc <= wild_hi && (slot == wild_slot || pc < 0x8000)) { std::memcpy(snap, m.ram_, 0x8000); hit = true; return; }
		if(prof_on) {
			const long pos = long(m.video_.v_count_) * 1024 + m.video_.h_count_;
			long d = pos - prof_last; if(d < 0) d += 312 * 1024 + 512; if(d < 0) d += 512; if(d < 0) d = 0; prof_last = pos;
			if(pcprof) { pcprof[prof_prev * 2] += uint64_t(d); pcprof[prof_prev * 2 + 1]++; prof_prev = (size_t(slot & 15) << 16) | pc; }
			while(pstack.size() > 1 && sp > pstack.back().second) pstack.pop_back();
			{ std::string k; for(size_t q = 1; q < pstack.size(); q++) { if(q > 1) k += ">"; k += pstack[q].first; } ptime[k.empty() ? "game" : k] += d; }
			for(auto &mk : pmarks) if(mk.pc == pc && (mk.slot == 99 || pc < 0x8000 || mk.slot == slot)) { pstack.push_back({mk.name, sp}); pcount[mk.name]++; break; }
		}
		if(hit || int(pc) != bp_pc) return;
		if(pc >= 0x8000 && pc < 0xC000 && bp_slot != 99 && slot != bp_slot) return;
		for(auto &p : puts) for(size_t k = 0; k < p.second.size(); k++) m.ram_[(p.first + k) & 0x7fff] = p.second[k];
		puts.clear();
		for(auto &p : rputs) for(size_t k = 0; k < p.d.size(); k++) m.roms_[p.slot][(p.addr + k) & 0x3fff] = p.d[k];
		rputs.clear();
		std::memcpy(snap, m.ram_, 0x8000);
		std::memcpy(snaprom, m.roms_[slot & 15], 0x4000);
		hit = true;
	};
	// store watch: main-RAM stores into [ww_lo, ww_hi) from code at or above &8000 or in the given
	// PC range: the last 64, with the storing instruction's PC
	int ww_lo = -1, ww_hi = -1, wwpc_lo = 0, wwpc_hi = 0xffff; bool ww_stop = false;
	struct WW { uint16_t pc, a; uint8_t slot, v, old; int field; }; static WW wwl[64]; static unsigned wwn = 0;
	// the leak byte (elkgame DESIGN.md 4.5): on a real ULA a write to &FE07 during a line's fetches shows RAM[&7E07]:
	// every store to it is kept, a field at a time, and looked up at each such write of the window's lines (field_done);
	// and non-zero stores while the window is displayed (the palette line to the exit) are counted
	struct LK { int field; int pos; uint8_t v; uint16_t pc; }; static std::vector<LK> lk_ev; static uint8_t lk_start = 0; static long lk_shown = 0, lk_stores = 0, lk_checked = 0; static std::string lk_first;
	static int lk_y0 = 29, lk_y1 = 157;
	// (port section 50) the palette registers too: a write to &FE08 or &FE09 in a line's fetches shows RAM[&7E08] or RAM[&7E09] on a
	// real ULA (elkgame ULA-NOTES 15.4: RAM[&7E00 + the register]).  For &FE07, &FE08 and &FE09: the writes in the fetches (h < 640) of
	// lines 29-158 (the window's lines and its exit's), and how many of them were made with that byte non-zero; the first of each
	struct LK2 { int field; int pos; uint8_t v; }; static std::vector<LK2> lk2_ev[3]; static uint8_t lk2_start[3] = {0, 0, 0};
	static long lk2_chk[3] = {0, 0, 0}, lk2_shown[3] = {0, 0, 0}; static std::string lk2_first[3]; static std::map<std::string, long> lk2_where;
	m.ram_write_hook = [&](uint16_t a, uint8_t v) {
		if(a >= 0x7e07 && a <= 0x7e09) lk2_ev[a - 0x7e07].push_back({m.video_.fields_completed, m.video_.v_count_ * 1024 + m.video_.h_count_, v});
		if(a == 0x7e07) { const int lv = m.video_.v_count_; lk_ev.push_back({m.video_.fields_completed, lv * 1024 + m.video_.h_count_, v, ring[(rn - 1) & 4095].pc});
			if(v && lv >= lk_y0 && lv <= lk_y1) { if(!lk_stores++) { char b[96]; std::snprintf(b, sizeof b, " store %02x at %d/%d pc %04x field %d", v, lv, m.video_.h_count_, ring[(rn - 1) & 4095].pc, m.video_.fields_completed); lk_first += b; } } }
		if(int(a) < ww_lo || int(a) >= ww_hi) return;
		const TR &t = ring[(rn - 1) & 4095];
		if(t.pc < wwpc_lo || t.pc > wwpc_hi) return;
		wwl[wwn++ & 63] = {t.pc, a, t.slot, v, m.ram_[a & 0x7fff], m.video_.fields_completed};
		if(ww_stop && !hit) { std::memcpy(snap, m.ram_, 0x8000); hit = true; }
	};
	// timing: per field, the palette line's &FE08 write and the exit's (&FE08 = &FF after it)
	std::map<std::string, long> tim; int last_field = m.video_.fields_completed;
	static int lr_min = 1 << 30, lr_max = -1; static long lr_n = 0, lr_off = 0; static int tm_h = -1, tm_min = 1 << 30, tm_max = -1;
	auto field_done = [&](int oldfield) {
		const auto *c = m.video_.completed; if(!c) return;
		{ std::vector<LK> mine, rest; for(auto &e : lk_ev) (e.field == oldfield ? mine : rest).push_back(e);
		  for(const auto &a : c->io) if(a.write && a.reg == 0x07 && a.v >= lk_y0 && a.v <= lk_y1 && a.h < 640) { const int pos = a.v * 1024 + a.h; uint8_t val = lk_start; uint16_t pc = 0; for(auto &e : mine) if(e.pos <= pos) { val = e.v; pc = e.pc; }
			lk_checked++; if(val) { if(!lk_shown++) { char b[96]; std::snprintf(b, sizeof b, " shown %02x at %d/%d (stored by pc %04x) field %d", val, a.v, a.h, pc, oldfield); lk_first += b; } } }
		  if(!mine.empty()) lk_start = mine.back().v; lk_ev = rest; }
		for(int r = 0; r < 3; r++) { std::vector<LK2> mine, rest; for(auto &e : lk2_ev[r]) (e.field == oldfield ? mine : rest).push_back(e);
		  for(const auto &a : c->io) if(a.write && a.reg == 7 + r && a.v >= 29 && a.v <= 158 && a.h < 640) { const int pos = a.v * 1024 + a.h; uint8_t val = lk2_start[r]; for(auto &e : mine) if(e.pos <= pos) val = e.v;
			lk2_chk[r]++; if(val) { lk2_shown[r]++; char k[48]; std::snprintf(k, sizeof k, "%02x@%s%s", 7 + r, a.v == 158 ? "158" : "win", a.h < 128 ? "L" : a.h >= 576 ? "R" : "M"); lk2_where[k]++;
			  if(lk2_first[r].empty()) { char b[96]; std::snprintf(b, sizeof b, " (first: %02x at %d/%d field %d)", val, a.v, a.h, oldfield); lk2_first[r] = b; } } }
		  if(!mine.empty()) lk2_start[r] = mine.back().v; lk2_ev[r] = rest; }
		int pv = -1, ph = -1, xv = -1, xh = -1, lv = -1, lh = -1;
		// (the lock's marker: the last read of &FE00 before the field's first write to &FE07, the engine's at S + 3 us of the lock's line)
		int mv = -1, mh = -1; for(const auto &a : c->io) { if(a.write && a.reg == 0x07) break; if(!a.write && a.reg == 0x00) { mv = a.v; mh = a.h; } }
		if(mv >= 0 && (mv <= 2 || (mv >= 102 && mv <= 108))) { lv = mv; lh = mh & ~31; }
		if(mv == 0) { lr_min = std::min(lr_min, mh); lr_max = std::max(lr_max, mh); lr_n++; } else lr_off++;
		// (and the last write to &FE07 of the field before, on its last line: line 0's mode, which must be made before line 0 begins)
		if(tm_h >= 0) { tm_min = std::min(tm_min, tm_h); tm_max = std::max(tm_max, tm_h); }
		tm_h = -1; for(const auto &a : c->io) if(a.write && a.reg == 0x07 && a.v >= 300) tm_h = a.h;
		for(const auto &a : c->io) if(a.write && a.reg == 0x08) {
			if(a.value != 0xff && pv < 0) { pv = a.v; ph = a.h; }
			else if(a.value == 0xff && pv >= 0 && xv < 0) { xv = a.v; xh = a.h; }
		}
		char k[80]; std::snprintf(k, sizeof k, "lock %d/%d pal %d/%d exit %d/%d", lv, lh, pv, ph, xv, xh); tim[k]++;
		static std::string io_tail;	// (ELKTIMLATE: a late field's first accesses, after the field before's from the window's exit on)
		if(std::getenv("ELKTIMLATE")) { std::string now_tail, head; int q = 0; for(const auto &a : c->io) { char b[48]; std::snprintf(b, sizeof b, " %d/%d%c%02x=%02x", a.v, a.h, a.write ? 'W' : 'R', a.reg, a.value); if(a.v >= 158) now_tail += b; if(q++ < 16) head += b; }
			if(pv != 29 && pv >= 0) std::fprintf(stderr, "late field %d: %s\n  the field before, from line 158:%s\n  this field's first:%s\n", m.video_.fields_completed, k, io_tail.c_str(), head.c_str());
			io_tail = now_tail; }
		if(std::getenv("ELKTIMLOG") && pv < 0 && lv == 0) { std::fprintf(stderr, "odd field %d: %s; io:", m.video_.fields_completed, k); int q = 0; for(const auto &a : c->io) if(q++ < 24) std::fprintf(stderr, " %c%02x=%02x@%d/%d", a.write ? 'w' : 'r', a.reg, a.value, a.v, a.h); std::fprintf(stderr, " (%zu)\n", c->io.size()); }
	};
	auto run_slice = [&]() {
		m.run_for(Cycles(32));
		if(m.video_.fields_completed != last_field) { const int of = last_field; last_field = m.video_.fields_completed; field_done(of); }
	};

	std::string line;
	while(std::getline(std::cin, line)) {
		std::istringstream in(line); std::string cmd; in >> cmd;
		if(cmd.empty()) continue;
		if(cmd == "boot") { double s; in >> s; const long n = long(s * 2000000); for(long k = 0; k < n; k += 32) run_slice(); std::printf("@ok\n"); }
		else if(cmd == "shiftbreak") { m.shift_restart_counter_ = 1; std::printf("@ok\n"); }
		else if(cmd == "break") { m.set_key_state(Electron::KeyBreak, true); for(int k = 0; k < 200; k++) run_slice(); m.set_key_state(Electron::KeyBreak, false); std::printf("@ok\n"); }
		else if(cmd == "quit") { std::printf("@ok\n"); std::fflush(stdout); break; }
		else if(cmd == "type") { std::string t; std::getline(in, t); if(!t.empty() && t[0] == ' ') t.erase(0, 1); m.type_string(elk::typed(t)); std::printf("@ok\n"); }
		else if(cmd == "ram") { std::string a, f; in >> a >> f; auto d = slurp(f); unsigned ad = std::stoul(a, nullptr, 16); for(size_t k = 0; k < d.size(); k++) m.ram_[(ad + k) & 0x7fff] = d[k]; std::printf("@ok %zu\n", d.size()); }
		else if(cmd == "rom") { int s; std::string o, f; in >> s >> o >> f; auto d = slurp(f); unsigned of = std::stoul(o, nullptr, 16); for(size_t k = 0; k < d.size() && of + k < 0x4000; k++) m.roms_[s][of + k] = d[k]; std::printf("@ok %zu\n", d.size()); }
		else if(cmd == "bp") { std::string a; in >> a >> bp_slot; bp_pc = int(std::stoul(a, nullptr, 16)); std::printf("@ok\n"); }
		else if(cmd == "wild") { std::string a, b2; in >> a >> b2 >> wild_slot; wild_lo = int(std::stoul(a, nullptr, 16)); wild_hi = int(std::stoul(b2, nullptr, 16)); std::printf("@ok\n"); }
		else if(cmd == "put") { std::string a, h; in >> a >> h; std::vector<uint8_t> d; for(size_t k = 0; k + 1 < h.size(); k += 2) d.push_back(uint8_t(std::stoul(h.substr(k, 2), nullptr, 16))); puts.push_back({uint16_t(std::stoul(a, nullptr, 16)), d}); std::printf("@ok\n"); }
		else if(cmd == "run") {
			int maxf; in >> maxf; hit = false; const int f0 = m.video_.fields_completed;
			while(!hit && m.video_.fields_completed - f0 < maxf) run_slice();
			if(hit) std::printf("@hit %d\n", m.video_.fields_completed - f0); else std::printf("@timeout\n");
		}
		else if(cmd == "snap" || cmd == "mem") { std::string a, l; in >> a >> l; unsigned ad = std::stoul(a, nullptr, 16), n = std::stoul(l, nullptr, 16);
			const uint8_t *src = cmd == "snap" ? snap : m.ram_; std::string s; for(unsigned k = 0; k < n; k++) s += hexs(&src[(ad + k) & 0x7fff], 1); std::printf("@m %s\n", s.c_str()); }
		else if(cmd == "plog") { std::string f, x, rs; int sl; in >> f >> sl >> x >> rs; pl_slot = sl; pl_pc = int(std::stoul(x, nullptr, 16)); pl_r.clear();
			for(size_t k = 0; k < rs.size();) { size_t c = rs.find(':', k), e = rs.find(',', k); if(e == std::string::npos) e = rs.size(); pl_r.push_back({int(std::stoul(rs.substr(k, c - k), nullptr, 16)), int(std::stoul(rs.substr(c + 1, e - c - 1), nullptr, 16))}); k = e + 1; }
			if(pl_f) std::fclose(pl_f); pl_f = std::fopen(f.c_str(), "w"); std::printf("@ok\n"); }
		else if(cmd == "plogend") { if(pl_f) std::fclose(pl_f); pl_f = nullptr; std::printf("@ok\n"); }
		else if(cmd == "rput") { int sl; std::string a, h; in >> sl >> a >> h; RP p; p.slot = sl; p.addr = std::stoul(a, nullptr, 16); for(size_t k = 0; k + 1 < h.size(); k += 2) p.d.push_back(uint8_t(std::stoul(h.substr(k, 2), nullptr, 16))); rputs.push_back(p); std::printf("@ok\n"); }
		else if(cmd == "snapr") { std::string a, l; in >> a >> l; unsigned ad = std::stoul(a, nullptr, 16) & 0x3fff, n = std::stoul(l, nullptr, 16); std::printf("@m %s\n", hexs(&snaprom[ad], std::min(n, 0x4000 - ad)).c_str()); }
		else if(cmd == "key") { std::string k; int on; in >> k >> on; m.set_key_state(uint16_t(std::stoul(k, nullptr, 16)), on != 0); std::printf("@ok\n"); }
		else if(cmd == "hits") { if(!hitc) { hitc = new long[16 * 65536]; } for(int k = 0; k < 16 * 65536; k++) hitc[k] = -1; hit_pcs.clear(); std::string z; while(in >> z) { int a = int(std::stoul(z, nullptr, 16)); if((a & 0xffff) < 0x8000) a &= 0xffff; hitc[a] = 0; hit_pcs.push_back(a); } std::printf("@ok\n"); }
		else if(cmd == "hitlog") { std::string o; for(int a : hit_pcs) { char b[40]; std::snprintf(b, sizeof b, " %x:%ld", a, hitc[a]); o += b; } std::printf("@h%s\n", o.c_str()); }
		else if(cmd == "pokeat") { std::string a, b2, hx; int sl; in >> a >> sl >> b2 >> hx; PKA q; q.pc = int(std::stoul(a, nullptr, 16)); q.slot = sl; q.addr = std::stoul(b2, nullptr, 16); for(size_t k = 0; k + 1 < hx.size(); k += 2) q.d.push_back(uint8_t(std::stoul(hx.substr(k, 2), nullptr, 16))); pokeats.push_back(q); std::printf("@ok\n"); }
		else if(cmd == "espan") { es_p.clear(); es_m.clear(); es_log.clear(); es_k = -1; std::string z; bool mk = false; while(in >> z) { if(z == "m") { mk = true; continue; } if(mk) es_m.push_back(int(std::stoul(z, nullptr, 16))); else { size_t c1 = z.find(':'); es_p.push_back({int(std::stoul(z.substr(0, c1), nullptr, 16)), int(std::stoul(z.substr(c1 + 1), nullptr, 16))}); } } std::printf("@ok\n"); }
		else if(cmd == "espanlog") { for(auto &e : es_log) std::printf("@e %s x%ld\n", e.first.c_str(), e.second); std::printf("@ok %zu\n", es_log.size()); }
		else if(cmd == "fork") { std::string p; in >> p; mkfifo((p + ".in").c_str(), 0600); mkfifo((p + ".out").c_str(), 0600); std::fflush(stdout); if(tl_f) std::fflush(tl_f);
			std::signal(SIGCHLD, SIG_IGN);
			pid_t pid = ::fork();
			if(pid == 0) { tl_f = nullptr; if(!std::freopen((p + ".in").c_str(), "r", stdin)) _exit(3); if(!std::freopen((p + ".out").c_str(), "w", stdout)) _exit(4); std::setvbuf(stdout, NULL, _IOLBF, 0); }
			else std::printf("@ok %d\n", int(pid)); }
		else if(cmd == "exit") { std::fflush(stdout); _exit(0); }
		else if(cmd == "kmat") { std::string hx; in >> hx; for(int k = 0; k < 14 && size_t(2 * k + 1) < hx.size(); k++) m.key_states_[k] = uint8_t(std::stoul(hx.substr(2 * k, 2), nullptr, 16)) & 15; std::printf("@ok\n"); }
		else if(cmd == "tlog") { std::string f; in >> f; if(tl_f) std::fclose(tl_f); tl_f = nullptr; tl_pcs.clear(); if(f != "-") { tl_f = std::fopen(f.c_str(), "w"); std::string z; while(in >> z) tl_pcs.push_back(int(std::stoul(z, nullptr, 16))); } std::printf("@ok\n"); }
		else if(cmd == "cnt") { cn_pcs.clear(); cn_n.clear(); std::string z; while(in >> z) { cn_pcs.push_back(int(std::stoul(z, nullptr, 16))); cn_n.push_back(0); } std::printf("@ok\n"); }
		else if(cmd == "cntget") { std::string o; for(auto &q : cn_n) { o += " " + std::to_string(q); q = 0; } std::printf("@c%s\n", o.c_str()); }
		else if(cmd == "now") { std::printf("@n %ld %d %d %d\n", tnow(), int(m.video_.v_count_), int(m.video_.h_count_), int(m.video_.mode_)); }
		else if(cmd == "romm") { int sl; std::string a, l; in >> sl >> a >> l; unsigned ad = std::stoul(a, nullptr, 16) & 0x3fff, n = std::stoul(l, nullptr, 16); std::printf("@m %s\n", hexs(&m.roms_[sl][ad], std::min(n, 0x4000 - ad)).c_str()); }
		else if(cmd == "fields") { int n; in >> n; const int f0 = m.video_.fields_completed; while(m.video_.fields_completed - f0 < n) run_slice(); std::printf("@ok\n"); }
		else if(cmd == "lockr") { std::printf("@lr %d %d %ld %ld %d %d\n", lr_min, lr_max, lr_n, lr_off, tm_min, tm_max); lr_min = tm_min = 1 << 30; lr_max = tm_max = -1; lr_n = lr_off = 0; }   // the marker read before the lock read: its least and greatest h on line 0, fields, fields with it on another line
		else if(cmd == "leak") { std::string a; if(in >> a) { lk_y0 = std::stoi(a); in >> lk_y1; } std::string x2; for(int r = 0; r < 3; r++) { char b[64]; std::snprintf(b, sizeof b, " fe%02x %ld/%ld", 7 + r, lk2_shown[r], lk2_chk[r]); x2 += b + lk2_first[r]; lk2_shown[r] = lk2_chk[r] = 0; lk2_first[r].clear(); }
			std::string w2; for(auto &e : lk2_where) w2 += " " + e.first + "x" + std::to_string(e.second); lk2_where.clear();
			std::printf("@lk shown %ld stores %ld checked %ld%s | lines 29-158, non-zero/writes:%s; where:%s\n", lk_shown, lk_stores, lk_checked, lk_first.c_str(), x2.c_str(), w2.c_str()); lk_shown = lk_stores = lk_checked = 0; lk_first.clear(); }
		else if(cmd == "timing") { std::string s; for(auto &e : tim) s += " [" + e.first + "]x" + std::to_string(e.second); tim.clear(); std::printf("@t%s\n", s.c_str()); }
		else if(cmd == "screen") { std::string f; in >> f; const auto *c = m.video_.completed;
			if(!c) { std::printf("@err nofield\n"); continue; }
			FILE *o = std::fopen(f.c_str(), "wb"); std::fprintf(o, "P6\n1024 313\n255\n");
			for(int y = 0; y < 313; y++) for(int x = 0; x < 1024; x++) { const uint8_t p = c->pix[y][x]; const uint8_t rgb[3] = {uint8_t(p & 1 ? 255 : 0), uint8_t(p & 2 ? 255 : 0), uint8_t(p & 4 ? 255 : 0)}; std::fwrite(rgb, 3, 1, o); }
			std::fclose(o); std::printf("@ok\n"); }
		else if(cmd == "trace") { int n; in >> n; n = std::min(n, 4096); for(int k = n; k >= 1; k--) { const TR &t = ring[(rn - k) & 4095]; std::printf("@tr %04x %d A=%02x X=%02x Y=%02x S=%02x\n", t.pc, t.slot, t.a, t.x, t.y, t.s); } std::printf("@ok\n"); }
		else if(cmd == "irqlog") { for(int k = 16; k >= 1; k--) { const IL &t = irqlog[(irqn - k) & 15]; std::printf("@il prev %04x slot %d f4 %02x now %d S %02x\n", t.pc, t.slot, t.f4, t.now, t.s); } std::printf("@ok\n"); }
		else if(cmd == "ww") { std::string a, b2, c, d; in >> a >> b2 >> c >> d; ww_lo = int(std::stoul(a, nullptr, 16)); ww_hi = int(std::stoul(b2, nullptr, 16));
			wwpc_lo = c.empty() ? 0 : int(std::stoul(c, nullptr, 16)); wwpc_hi = d.empty() ? 0xffff : int(std::stoul(d, nullptr, 16)); wwn = 0; int st = 0; in >> st; ww_stop = st != 0; std::printf("@ok\n"); }
		else if(cmd == "wwlog") { const unsigned n = std::min(wwn, 64u); for(unsigned k = n; k >= 1; k--) { const WW &t = wwl[(wwn - k) & 63]; std::printf("@w pc %04x slot %d [%04x] %02x->%02x field %d\n", t.pc, t.slot, t.a, t.old, t.v, t.field); } std::printf("@ok %u\n", wwn); }
		else if(cmd == "irqpos") { int th; in >> th; std::string s; for(auto &e : irqpos) s += " " + std::to_string(e.first * 64) + ":" + std::to_string(e.second); std::string l; for(auto &e : late) l += " " + e.first + "x" + std::to_string(e.second);
			std::printf("@ip%s | late%s\n", s.c_str(), l.c_str()); if(th) { late_at = 249 * 1024 + th; late.clear(); irqpos.clear(); } }
		else if(cmd == "span") { std::string a, b2, d, t; in >> a >> b2 >> sp_slot >> d >> t; sp_top = int(std::stoul(a, nullptr, 16)); sp_exit = int(std::stoul(b2, nullptr, 16)); sp_d1 = sp_d2 = int(std::stoul(d, nullptr, 16)); sp_t1 = sp_t2 = int(std::stoul(t, nullptr, 16)); sp_log.clear(); sp_last = -1; std::printf("@ok\n"); }
		else if(cmd == "span2") { std::string a, d, t; in >> a >> sp_slot2 >> d >> t; sp_top2 = int(std::stoul(a, nullptr, 16)); sp_d2 = int(std::stoul(d, nullptr, 16)); sp_t2 = int(std::stoul(t, nullptr, 16)); std::printf("@ok\n"); }
		else if(cmd == "romput") { int sl; std::string x, hx; in >> sl >> x >> hx; unsigned ad = std::stoul(x, nullptr, 16) & 0x3fff; for(size_t k = 0; k + 1 < hx.size(); k += 2) m.roms_[sl][(ad + k / 2) & 0x3fff] = uint8_t(std::stoul(hx.substr(k, 2), nullptr, 16)); std::printf("@ok\n"); }   // (sideways RAM, at once)
		else if(cmd == "lspan") { std::string x, y; in >> x >> y; ls_a = int(std::stoul(x, nullptr, 16)); ls_b = int(std::stoul(y, nullptr, 16)); for(int q = 0; q < 16; q++) { std::string z; if(!(in >> z)) break; ls_m[q] = int(std::stoul(z, nullptr, 16)); } ls_log.clear(); std::printf("@ok\n"); }
		else if(cmd == "lspanlog") { for(auto &e : ls_log) std::printf("@l %s x%ld\n", e.first.c_str(), e.second); std::printf("@ok %zu\n", ls_log.size()); }
		else if(cmd == "spanlog") { for(auto &e : sp_log) std::printf("@s %s x%ld\n", e.first.c_str(), e.second); std::printf("@ok %zu\n", sp_log.size()); }
		else if(cmd == "pmark") { std::string n, a; int sl; in >> n >> a >> sl; pmarks.push_back({n, int(std::stoul(a, nullptr, 16)), sl}); std::printf("@ok\n"); }
		else if(cmd == "prof") { int on; in >> on; if(on) { prof_on = true; prof_last = long(m.video_.v_count_) * 1024 + m.video_.h_count_; ptime.clear(); pcount.clear(); pstack.resize(1); }
			std::string r; for(auto &e : ptime) r += " " + e.first + "=" + std::to_string(e.second / 8) + "/" + std::to_string(pcount[e.first]); std::printf("@p%s\n", r.c_str()); }
		else if(cmd == "pcprof") { std::string f; in >> f; if(f.empty() || f == "1") { if(!pcprof) pcprof = new uint64_t[16 * 65536 * 2](); }
			else if(pcprof) { FILE *o = std::fopen(f.c_str(), "wb"); std::fwrite(pcprof, sizeof(uint64_t), 16 * 65536 * 2, o); std::fclose(o); } std::printf("@ok\n"); }
		else if(cmd == "io") { const auto *c = m.video_.completed; std::string s;
			if(c) for(const auto &a : c->io) { char b[48]; std::snprintf(b, sizeof b, " %d/%d%c%02x=%02x", a.v, a.h, a.write ? 'W' : 'R', a.reg, a.value); s += b; }
			std::printf("@io%s\n", s.c_str()); }
		else if(cmd == "regs") { using R = CPU::MOS6502::Register;
			std::printf("@r %04x %02x %02x %02x %02x %02x %d %d %d %d\n", m.m6502_.value_of(R::ProgramCounter), m.m6502_.value_of(R::A), m.m6502_.value_of(R::X), m.m6502_.value_of(R::Y), m.m6502_.value_of(R::StackPointer), m.m6502_.value_of(R::Flags), m.active_rom_, m.video_.fields_completed, int(m.video_.v_count_), int(m.video_.h_count_)); }
		else std::printf("@err %s\n", cmd.c_str());
		std::fflush(stdout);
	}
	return 0;
}
