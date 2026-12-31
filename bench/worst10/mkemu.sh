#!/bin/sh
# mkemu.sh: the worst-ten bench's two emulators -> build/stage/an-worst/emu/{elkx-w10,elkx-w10tn}
#   elkx-w10   = the real-time emulator the benches use (elkx-o4: port/build/min/stage/o4-drawn/emu/elkx-o4.cpp) on a private copy of
#                Clock Signal's Electron with bus counters, plus three commands (below);
#   elkx-w10tn = the timing-neutral emulator the benches use (port/build/min/stage/s43/tn: Electron-tn.cpp, elkx.cpp) with the same.
# Nothing outside build/stage/an-worst is written; emu/ and third_party/CLK are read.
# The commands (each answers "@ok"; all work on opcode fetches, so they can be given by ELKCMDS before the run):
#   itr FILE SLOT HEXPC N1 N2   one text line per executed instruction from the N1-th fetch of HEXPC (SLOT paged; counted from 0 from
#                               when the command is given) to the N2-th (not included).  Line:
#                                 CYCLE PC BYTES A X Y S P B=bank I=depth c=cycles b=buscycles s=slow
#                               CYCLE: 2 MHz cycles since power-on at the instruction's fetch; registers before it; B: the last write to
#                               &FE05 (low four bits); I: interrupt nest depth (0 foreground); c: 2 MHz cycles the instruction took,
#                               1 MHz stretches included; b: its bus cycles (the 6502's own count: c - b is what the 1 MHz clock cost);
#                               s: how many of its bus cycles were 1 MHz ones (main memory, &FCxx-&FExx).
#                               An interrupt's entry (7 bus cycles) is its own line ("IRQ" for the bytes, with the raster place v/h);
#                               "# field N" lines mark the emulator's field counter changing (the display's line 0).
#   cb FILE MAPFILE SLOT HEXPC [HEXPC:SLOT ...]   cycles by bucket: MAPFILE is 16 x 65536 bytes (a bucket number for each slot and
#                               address; addresses below &8000 and from &C000 read slot 0's row).  At every fetch of HEXPC a record
#                               is written and the counts zeroed: u32 fields, u64 cycle, u16 n, then n x (u8 context, u8 bucket,
#                               u32 cycles, u32 instructions).  Context 0 foreground, 1 interrupt, 2 interrupt after one of the
#                               marked HEXPC:SLOT (the tail's entry) was fetched at that depth, 3 a TN stall's spin (TN build).
#                               In the TN build "cycles" are nominal: bus cycles + 1 for each 1 MHz one.
#   imark TAG SLOT HEXPC ITEMS  while the trace is on: at every fetch of HEXPC a line "# m TAG CYCLE HEX ..." with memory as it is then
#                               (ITEMS as blog's: S:HEXADDR:HEXLEN,... S a slot in hex, or r for main memory)
#   mdump FILE SLOT HEXPC N     at the N-th fetch of HEXPC: main memory (32K) and sideways slots 4-7 (64K) written to FILE, then
#                               A X Y S P slot depth (7 bytes), u32 fields, u64 cycle
set -e; REPO=$(cd "$(dirname "$0")/../.." && pwd); . "$REPO/emu/env.sh"
R=/Users/ebenupton/exile/port4; O=$R/build/stage/an-worst/emu; PS=/Users/ebenupton/exile/port/build/min/stage
mkdir -p $O/rt $O/tn
python3 - "$O" "$EMU_DIR" "$PS" <<'P'
import sys
O, E, PS = sys.argv[1:4]
def rep(s, a, b, n=1):
    assert s.count(a) == n, (a, s.count(a)); return s.replace(a, b)
CNT = ("\t\t{ const int wc_ = cycles.template as<int>(); w_cyc += wc_; ++w_bus; const bool wr_ = address < 0x8000, wi_ = !wr_ && ((address >= 0xfc00 && address < 0xff00) || (address < 0xc000 && keyboard_is_active_));\n"
       "\t\t  w_ram += wr_; w_io += wi_; w_last[w_li & 7] = uint8_t(wc_ | ((wr_ || wi_) ? 0x80 : 0)); ++w_li; }\n")
MEM = "\tlong w_cyc = 0, w_bus = 0, w_ram = 0, w_io = 0; uint8_t w_last[8] = {0, 0, 0, 0, 0, 0, 0, 0}; unsigned w_li = 0;\n"
D = "\tstd::function<void(uint16_t, uint8_t, uint8_t)> opcode_hook;"
# ---- the machine: real time
s = open(E + '/../third_party/CLK/Machines/Acorn/Electron/Electron.cpp').read()
s = rep(s, "\t\treturn cycles;\n\t}\n\n\tvoid flush_output(int outputs) final {", CNT + "\t\treturn cycles;\n\t}\n\n\tvoid flush_output(int outputs) final {")
s = rep(s, D, MEM + D)
open(O + '/rt/Electron-w10.cpp', 'w').write(s)
# ---- the machine: timing-neutral (s43's patched copy)
s = open(PS + '/s43/tn/Electron-tn.cpp').read()
s = rep(s, "\t\treturn tn_free ? Cycles(1) : cycles;\n", CNT + "\t\treturn tn_free ? Cycles(1) : cycles;\n")
s = rep(s, D, MEM + D)
open(O + '/tn/Electron-w10.cpp', 'w').write(s)
m = open(E + '/machine.hpp').read()
m = rep(m, '#include "Machines/Acorn/Electron/Electron.cpp"', '#include "Electron-w10.cpp"')
for d in ('rt', 'tn'): open(f'{O}/{d}/machine.hpp', 'w').write(m)
# ---- the harness emulator
LEN = [1,2,1,2,2,2,2,2,1,2,1,2,3,3,3,3, 2,2,1,2,2,2,2,2,1,3,1,3,3,3,3,3, 3,2,1,2,2,2,2,2,1,2,1,2,3,3,3,3, 2,2,1,2,2,2,2,2,1,3,1,3,3,3,3,3,
       1,2,1,2,2,2,2,2,1,2,1,2,3,3,3,3, 2,2,1,2,2,2,2,2,1,3,1,3,3,3,3,3, 1,2,1,2,2,2,2,2,1,2,1,2,3,3,3,3, 2,2,1,2,2,2,2,2,1,3,1,3,3,3,3,3,
       2,2,2,2,2,2,2,2,1,2,1,2,3,3,3,3, 2,2,1,2,2,2,2,2,1,3,1,3,3,3,3,3, 2,2,2,2,2,2,2,2,1,2,1,2,3,3,3,3, 2,2,1,2,2,2,2,2,1,3,1,3,3,3,3,3,
       2,2,2,2,2,2,2,2,1,2,1,2,3,3,3,3, 2,2,1,2,2,2,2,2,1,3,1,3,3,3,3,3, 2,2,2,2,2,2,2,2,1,2,1,2,3,3,3,3, 2,2,1,2,2,2,2,2,1,3,1,3,3,3,3,3]
assert len(LEN) == 256
STATE = r'''
	// ---- worst10 (bench/worst10/mkemu.sh): the per-instruction trace, cycles by bucket, the memory dump
	static const uint8_t w_len[256] = {%s};
	static long w_pcyc = 0, w_pbus = 0, w_pslow = 0; static int w_depth = 0, w_pdepth = 0, w_ph[32], w_pph = 0; static uint8_t w_ent[32]; static bool w_have = false, w_pstall = false;
	static uint16_t w_ppc = 0; static uint8_t w_pslot = 0, w_pa = 0, w_px = 0, w_py = 0, w_ps = 0, w_pp = 0, w_pop[3] = {0, 0, 0};
	static FILE *itr_f = nullptr; static int itr_pc = -1, itr_slot = 0; static long itr_n = 0, itr_a = 0, itr_b = 0; static bool itr_on = false; static int itr_fld = -1;
	static FILE *cb_f = nullptr; static uint8_t *cb_map = nullptr; static int cb_pc = -1, cb_slot = 0; static uint32_t cb_c[4][256], cb_i[4][256]; static std::vector<std::pair<int,int>> cb_mk;
	struct MD { std::string f; int pc, slot; long n, seen; }; static std::vector<MD> mds;
	struct IM { std::string tag; int pc, slot; std::vector<std::array<int,3>> it; }; static std::vector<IM> ims;
''' % ",".join(map(str, LEN))
HOOK = r'''
		{ using RW = CPU::MOS6502::Register;
		  const uint16_t irqv = uint16_t(m.os_[0x3ffe] | (m.os_[0x3fff] << 8)); const bool ent = pc == irqv;
		  long dc = m.w_cyc - w_pcyc, db = m.w_bus - w_pbus, ds = (m.w_ram + m.w_io) - w_pslow; long ec = 0, es = 0;
		  if(ent) { for(unsigned k = 1; k <= 7; k++) { const uint8_t q = m.w_last[(m.w_li - k) & 7]; ec += q & 0x7f; es += q >> 7; } dc -= ec; ds -= es; db -= 7; }
		  const bool tnst = W10_STALLED;
		  if(w_have) {
			if(itr_on && itr_f) { char bs[12]; const int n = w_len[w_pop[0]]; if(n == 1) std::snprintf(bs, sizeof bs, "%%02X", w_pop[0]); else if(n == 2) std::snprintf(bs, sizeof bs, "%%02X %%02X", w_pop[0], w_pop[1]); else std::snprintf(bs, sizeof bs, "%%02X %%02X %%02X", w_pop[0], w_pop[1], w_pop[2]);
				std::fprintf(itr_f, "%%ld %%04X %%-8s A=%%02X X=%%02X Y=%%02X S=%%02X P=%%02X B=%%X I=%%d c=%%ld b=%%ld s=%%ld\n", w_pcyc, w_ppc, bs, w_pa, w_px, w_py, w_ps, w_pp, w_pslot, w_pdepth, W10_CYC, db, ds); }
			if(cb_f) { const int cx = (tnst && w_pdepth == 0) ? 3 : w_pdepth == 0 ? 0 : w_pph; const int bk = cb_map[(size_t((w_ppc >= 0x8000 && w_ppc < 0xc000) ? (w_pslot & 15) : 0) << 16) | w_ppc]; cb_c[cx][bk] += uint32_t(W10_CYC); cb_i[cx][bk]++; }
		  }
		  while(w_depth > 0 && (ent ? int(sp) > int(w_ent[w_depth - 1]) - 3 : int(sp) >= int(w_ent[w_depth - 1]) + 3)) w_depth--;   // (an interrupt's context ends when S is back above its three pushed bytes; the OS's entry pulls and pushes the flags)
		  if(ent) { if(w_depth < 31) { w_ent[w_depth] = sp; w_ph[w_depth] = 1; w_depth++; }
			if(itr_on && itr_f) std::fprintf(itr_f, "%%ld FFFE IRQ      v=%%d h=%%d B=%%X I=%%d c=%%ld b=7 s=%%ld\n", m.w_cyc - ec, int(m.video_.v_count_), int(m.video_.h_count_), slot, w_depth, W10_ECYC, es);
			if(cb_f) { cb_c[1][255] += uint32_t(W10_ECYC); cb_i[1][255]++; } }
		  if(w_depth > 0) for(auto &q : cb_mk) if(q.first == int(pc) && (pc < 0x8000 || pc >= 0xc000 || q.second == slot)) w_ph[w_depth - 1] = 2;
		  if(itr_pc == int(pc) && (pc < 0x8000 || pc >= 0xc000 || slot == itr_slot)) { if(itr_n == itr_a) itr_on = true; if(itr_n == itr_b) { itr_on = false; if(itr_f) { std::fclose(itr_f); itr_f = nullptr; } } itr_n++; }
		  if(itr_on && itr_f && int(m.video_.fields_completed) != itr_fld) { itr_fld = int(m.video_.fields_completed); std::fflush(itr_f); std::fprintf(itr_f, "# field %%d at cycle %%ld\n", itr_fld, m.w_cyc); }
		  if(itr_on && itr_f) for(auto &q : ims) if(q.pc == int(pc) && (pc < 0x8000 || pc >= 0xc000 || slot == q.slot)) { std::fprintf(itr_f, "# m %%s %%ld", q.tag.c_str(), m.w_cyc); for(auto &t : q.it) { std::fputc(' ', itr_f); for(int k = 0; k < t[2]; k++) std::fprintf(itr_f, "%%02x", t[0] < 0 ? m.ram_[(t[1] + k) & 0x7fff] : m.roms_[t[0] & 15][(t[1] + k) & 0x3fff]); } std::fputc('\n', itr_f); }
		  if(cb_f && cb_pc == int(pc) && (pc < 0x8000 || pc >= 0xc000 || slot == cb_slot)) { uint32_t fc = uint32_t(m.video_.fields_completed); uint64_t cy = uint64_t(m.w_cyc); uint16_t n = 0; for(int a = 0; a < 4; a++) for(int b = 0; b < 256; b++) if(cb_i[a][b]) n++;
			std::fwrite(&fc, 4, 1, cb_f); std::fwrite(&cy, 8, 1, cb_f); std::fwrite(&n, 2, 1, cb_f);
			for(int a = 0; a < 4; a++) for(int b = 0; b < 256; b++) if(cb_i[a][b]) { uint8_t h2[2] = {uint8_t(a), uint8_t(b)}; std::fwrite(h2, 1, 2, cb_f); std::fwrite(&cb_c[a][b], 4, 1, cb_f); std::fwrite(&cb_i[a][b], 4, 1, cb_f); cb_c[a][b] = cb_i[a][b] = 0; } std::fflush(cb_f); }
		  for(auto &q : mds) if(q.pc == int(pc) && (pc < 0x8000 || pc >= 0xc000 || slot == q.slot)) { if(q.seen++ == q.n) { FILE *o = std::fopen(q.f.c_str(), "wb"); if(o) { std::fwrite(m.ram_, 1, 0x8000, o); for(int k = 4; k < 8; k++) std::fwrite(m.roms_[k], 1, 0x4000, o);
			uint8_t r7[7] = {uint8_t(m.m6502_.value_of(RW::A)), uint8_t(m.m6502_.value_of(RW::X)), uint8_t(m.m6502_.value_of(RW::Y)), sp, uint8_t(m.m6502_.value_of(RW::Flags)), slot, uint8_t(w_depth)}; std::fwrite(r7, 1, 7, o); uint32_t fc = uint32_t(m.video_.fields_completed); uint64_t cy = uint64_t(m.w_cyc); std::fwrite(&fc, 4, 1, o); std::fwrite(&cy, 8, 1, o); std::fclose(o); } } }
		  w_have = true; w_pcyc = m.w_cyc; w_pbus = m.w_bus; w_pslow = m.w_ram + m.w_io; w_ppc = pc; w_pslot = slot; w_pdepth = w_depth; w_pph = w_depth ? w_ph[w_depth - 1] : 0;
		  w_pa = uint8_t(m.m6502_.value_of(RW::A)); w_px = uint8_t(m.m6502_.value_of(RW::X)); w_py = uint8_t(m.m6502_.value_of(RW::Y)); w_ps = sp; w_pp = uint8_t(m.m6502_.value_of(RW::Flags));
		  for(int k = 0; k < 3; k++) { const uint16_t a = uint16_t(pc + k); w_pop[k] = a < 0x8000 ? m.ram_[a] : a < 0xc000 ? m.roms_[slot & 15][a & 0x3fff] : m.os_[a & 0x3fff]; }
		  w_pstall = W10_STALLNOW; }
'''
CMDS = r'''		else if(cmd == "itr") { std::string f, a; in >> f >> itr_slot >> a >> itr_a >> itr_b; itr_pc = int(std::stoul(a, nullptr, 16)); itr_n = 0; itr_on = false; if(itr_f) std::fclose(itr_f); itr_f = std::fopen(f.c_str(), "w"); if(itr_f) std::setvbuf(itr_f, nullptr, _IOFBF, 1 << 20); itr_fld = -1; std::printf(itr_f ? "@ok\n" : "@err itr\n"); }
		else if(cmd == "cb") { std::string f, mf, a, z; in >> f >> mf >> cb_slot >> a; cb_pc = int(std::stoul(a, nullptr, 16)); cb_mk.clear(); while(in >> z) { size_t c1 = z.find(':'); cb_mk.push_back({int(std::stoul(z.substr(0, c1), nullptr, 16)), std::stoi(z.substr(c1 + 1))}); }
			auto d = slurp(mf); if(!cb_map) cb_map = new uint8_t[16 * 65536]; std::memset(cb_map, 0, 16 * 65536); std::memcpy(cb_map, d.data(), std::min(d.size(), size_t(16 * 65536))); std::memset(cb_c, 0, sizeof cb_c); std::memset(cb_i, 0, sizeof cb_i);
			if(cb_f) std::fclose(cb_f); cb_f = std::fopen(f.c_str(), "wb"); std::printf(cb_f && d.size() == 16 * 65536 ? "@ok\n" : "@err cb\n"); }
		else if(cmd == "cbend") { if(cb_f) std::fclose(cb_f); cb_f = nullptr; if(itr_f) std::fflush(itr_f); std::printf("@ok\n"); }
		else if(cmd == "imark") { IM q; std::string a, sp; in >> q.tag >> q.slot >> a >> sp; q.pc = int(std::stoul(a, nullptr, 16));
			for(size_t p = 0; p < sp.size();) { size_t e2 = sp.find(',', p); if(e2 == std::string::npos) e2 = sp.size(); std::string t = sp.substr(p, e2 - p); size_t c1 = t.find(':'), c2 = t.find(':', c1 + 1); std::string s0 = t.substr(0, c1);
				q.it.push_back({s0 == "r" ? -1 : std::stoi(s0, nullptr, 16), int(std::stoul(t.substr(c1 + 1, c2 - c1 - 1), nullptr, 16)), int(std::stoul(t.substr(c2 + 1), nullptr, 16))}); p = e2 + 1; }
			ims.push_back(q); std::printf("@ok\n"); }
		else if(cmd == "mdump") { MD q; std::string a; in >> q.f >> q.slot >> a >> q.n; q.pc = int(std::stoul(a, nullptr, 16)); q.seen = 0; mds.push_back(q); std::printf("@ok\n"); }
'''
H = "\tm.opcode_hook = [&](uint16_t pc, uint8_t slot, uint8_t sp) {\n"
C = '\t\telse if(cmd == "romm")'
for d, src, defs in (('rt', PS + '/o4-drawn/emu/elkx-o4.cpp', "#include <array>\n#define W10_STALLED false\n#define W10_STALLNOW false\n#define W10_CYC dc\n#define W10_ECYC ec\n"),
                     ('tn', PS + '/s43/tn/elkx.cpp', "#include <array>\n#define W10_STALLED (m.tn_stall_pc >= 0)\n#define W10_STALLNOW false\n#define W10_CYC (db + ds)\n#define W10_ECYC (7 + es)\n")):
    x = open(src).read()
    if d == 'tn':   # (s43's source names a switch of the video core that the core of 7 Dec no longer has: always on there)
        x = rep(x, "\tElectron::VideoOutput::real_m5_phase = true;\n", "")
        x = rep(x, 'Electron::VideoOutput::real_m5_phase = v != 0; ', '')
    x = rep(x, H, STATE.replace('%%', '%') + H + HOOK.replace('%%', '%'))
    x = rep(x, C, CMDS + C)
    x = defs + x
    open(f'{O}/{d}/elkx-w10.cpp', 'w').write(x)
P
for d in rt tn; do
  c++ -O3 -DNDEBUG $EMU_ARCH -std=c++20 -DCLK_HEADLESS -Wno-everything -I$O/$d -I$EMU_CLK/Machines/Acorn/Electron -I$EMU_DIR -I$EMU_CLK -I$R/gate/elkemu $O/$d/elkx-w10.cpp -o $O/$d/elkx.new \
    $EMU_LIB $EMU_SYSLIBS
done
mv $O/rt/elkx.new $O/elkx-w10; mv $O/tn/elkx.new $O/elkx-w10tn
echo built $O/elkx-w10 $O/elkx-w10tn
