// et_block.cpp -- the edge-thrash test's instrumentation for elkx (gate/edgetest/mkelkx-et.sh inserts it before main()).
// Configured by the `et KEY=HEX ...` command; `etrun N` runs N fields (or until the scenario ends).
// Output (binary, little-endian) to ET_OUT: one FIELD record per field, made at the first opcode fetched on line
// SNAPLINE (158: the window's exit; the foreground cannot run between the window's first line and this point, so
// the ring's window cells are exactly what was displayed), holding everything since the previous FIELD record:
//   u32 magic 'ETF1', u32 payload length, then the payload:
//   i64 t; i32 field; i32 loopctr;  vars[64]; kp_c[256];
//   u32 n_delta, n_pfw, n_st, n_ev; i32 bord_field, bord_lit, disp_field, disp_bad, disp_checked, bord_first; (6 x i32)
//   delta[n_delta]  { u16 addr; u8 val; u8 pad; }                 ring bytes changed since the last snapshot
//   pfw[n_pfw]      { i64 t; u16 addr; u8 val; u8 old; u16 pc; u16 pad; }   screen stores by the playfield bank (slot PFSLOT)
//   st[n_st]        { i64 t; u16 addr; u8 val; u8 old; u16 pc; u8 slot; u8 pad; }  other screen stores (sprite bank, main memory)
//   ev[n_ev]        { i64 t; u8 type; u8 slot; u16 pc; u8 a, x, y, s; u8 d[40]; }  events (types below)
// t = fields * 400000 + line * 1024 + h (h in 1/16 us units of a 64 us line).
#include <cstring>
namespace et {
enum { EV_LOOP = 1, EV_PRE, EV_POST, EV_SPPO, EV_PS, EV_IMG, EV_SPF, EV_IRQ, EV_RW, EV_JUMP, EV_SYNCED, EV_PQ, EV_BORDER };
struct Ev { int64_t t; uint8_t type, slot; uint16_t pc; uint8_t a, x, y, s; uint8_t d[40]; };
struct Pfw { int64_t t; uint16_t addr; uint8_t val, old; uint16_t pc, pad; };
struct St { int64_t t; uint16_t addr; uint8_t val, old; uint16_t pc; uint8_t slot, pad; };
static bool on = false, done = false, crashed = false;
static FILE *out = nullptr, *scen = nullptr;
static int DR_TOP = -1, DR_PRE = -1, DR_POST = -1, DR_SYNCED = -1, MBOX = -1, MBLEN = 0, DR_LOOP = -1;
static int SR_U = -1, LQ_R = 0, LQ_H = 0, RQ0 = 290; static int lose_f = -1, lose_q = 0;      // (E101) LOSE=field_fields (hex): in that field's slot the ledger is given that many fields of quanta too many: so long with interrupts off
static long led_n = 0, led_over = 0; static int led_field = -1;      // (E100) the long slot's ledger after its images and after each unit: never under 0
static int SP_PO = -1, PLOT_SPRITE = -1, Q_ALL = -1, SP_FIELD = -1, LW_IRQ = -1, LW_BK = -1, PF_START = -1, PQ_PUSH = -1, GMSLOT = 4;
static int KPSLOT = 5;   // (pa: the particles' bank: 7, AUX, when they are there)
static int PLSLOT = -1;   /* (port4) the slot of the plot logic (SP_PO, PLOT_SPRITE, P_VL): the spr bank's; -1: the sprite bank's */
static int SPSLOT = 5, PFSLOT = 6, W_X = -1, CL_X = -1, MV_CODE = -1, FL_SEQ = -1, KP_C = -1, KP_N = -1, P_VL = -1, PF_X = -1, ENG_PA0 = -1;
static int Q_VARS[16]; static int nqv = 0;
static int SNAPLINE = 158, STFROM = 0, STTO = 0x7fffffff;   // (screen stores other than the playfield's are kept for fields STFROM..STTO)
static int64_t fields_left = 0;
struct Poke { int field; uint16_t addr; uint8_t xorv; bool done; }; static std::vector<Poke> pokes;   // (the oracle's mutation check: a byte of the screen exclusive-ored at a field's start)
static uint8_t snap[0x5000], prevsnap[0x5000]; static bool havesnap = false;
static int lastsnap_field = -1;
static std::vector<Ev> evs; static std::vector<Pfw> pfws; static std::vector<St> sts;
static int bord_field = -1, bord_lit = 0, disp_field = -1, disp_bad = 0, disp_checked = 0, bord_first = -1, pal_line = -1, pal_h = -1, exit_line = -1;
// the window as snapshotted (for the displayed-frame check at the field's end)
static int sn_field = -1, sn_x = 0, sn_y = 0, sn_pa = 0; static uint8_t sn_ring[0x5000];
static uint32_t loops = 0;
static int64_t tnow(elk::Machine &m) { return int64_t(m.video_.fields_completed) * 400000 + int64_t(m.video_.v_count_) * 1024 + m.video_.h_count_; }
static void ev(elk::Machine &m, int type, uint16_t pc, uint8_t slot, const uint8_t *d = nullptr, int n = 0) {
	using R = CPU::MOS6502::Register; Ev e; std::memset(&e, 0, sizeof e);
	e.t = tnow(m); e.type = uint8_t(type); e.slot = slot; e.pc = pc;
	e.a = uint8_t(m.m6502_.value_of(R::A)); e.x = uint8_t(m.m6502_.value_of(R::X)); e.y = uint8_t(m.m6502_.value_of(R::Y)); e.s = uint8_t(m.m6502_.value_of(R::StackPointer));
	if(d) std::memcpy(e.d, d, std::min(n, 40)); evs.push_back(e);
}
static void w32(int32_t v) { std::fwrite(&v, 4, 1, out); }
static void snapshot(elk::Machine &m) {
	std::memcpy(snap, &m.ram_[0x3000], 0x5000);
	struct D { uint16_t a; uint8_t v, pad; }; std::vector<D> dl;
	for(int k = 0; k < 0x5000; k++) if(!havesnap || snap[k] != prevsnap[k]) dl.push_back({uint16_t(0x3000 + k), snap[k], 0});
	std::memcpy(prevsnap, snap, 0x5000); havesnap = true;
	uint8_t vars[64]; std::memset(vars, 0, 64);
	const uint8_t *sp = m.roms_[SPSLOT], *pf = m.roms_[PFSLOT];
	for(int k = 0; k < 6; k++) vars[k] = sp[(W_X + k) & 0x3fff];            // w_x, w_y, w_pa
	vars[6] = sp[CL_X & 0x3fff]; vars[7] = sp[(CL_X + 1) & 0x3fff];          // cl_x, cl_w
	vars[8] = sp[MV_CODE & 0x3fff]; vars[9] = sp[FL_SEQ & 0x3fff];
	for(int k = 0; k < 6; k++) vars[10 + k] = m.ram_[0x2f7a + k];            // SP_GEN, SP_VX, SP_VXL, SP_VY, SP_VYL, SP_VF
	for(int k = 0; k < 4; k++) vars[16 + k] = m.ram_[0x0407 + k];            // lw_tg
	vars[20] = m.ram_[0x0406];                                              // lw_arr
	for(int k = 0; k < 4; k++) vars[21 + k] = pf[(PF_X + k) & 0x3fff];       // pf_x, pf_y
	vars[25] = pf[ENG_PA0 & 0x3fff]; vars[26] = pf[(ENG_PA0 + 1) & 0x3fff];
	vars[27] = m.roms_[KPSLOT][KP_N & 0x3fff]; vars[28] = m.ram_[0x0401];                 // kp_n, cur_bank
	vars[29] = m.ram_[0x2f70]; vars[30] = m.ram_[0x2f71];                    // PQ_HEAD, PQ_TAIL
	vars[31] = m.ram_[0x2f78]; vars[32] = m.ram_[0x2f79];                    // PQ_DROP
	if(DR_LOOP >= 0) { vars[33] = m.ram_[DR_LOOP]; vars[34] = m.ram_[DR_LOOP + 1]; }
	uint8_t kpc[256]; for(int k = 0; k < 256; k++) kpc[k] = m.roms_[KPSLOT][(KP_C + k) & 0x3fff];
	const uint32_t magic = 0x32465445; std::fwrite(&magic, 4, 1, out);
	const uint32_t len = 8 + 4 + 4 + 64 + 256 + 16 + 36 + dl.size() * 4 + pfws.size() * sizeof(Pfw) + sts.size() * sizeof(St) + evs.size() * sizeof(Ev);
	std::fwrite(&len, 4, 1, out);
	const int64_t t = tnow(m); std::fwrite(&t, 8, 1, out); w32(m.video_.fields_completed); w32(int32_t(loops));
	std::fwrite(vars, 64, 1, out); std::fwrite(kpc, 256, 1, out);
	w32(int32_t(dl.size())); w32(int32_t(pfws.size())); w32(int32_t(sts.size())); w32(int32_t(evs.size()));
	w32(bord_field); w32(bord_lit); w32(disp_field); w32(disp_bad); w32(disp_checked); w32(bord_first); w32(pal_line); w32(pal_h); w32(exit_line);
	if(!dl.empty()) std::fwrite(dl.data(), 4, dl.size(), out);
	if(!pfws.empty()) std::fwrite(pfws.data(), sizeof(Pfw), pfws.size(), out);
	if(!sts.empty()) std::fwrite(sts.data(), sizeof(St), sts.size(), out);
	if(!evs.empty()) std::fwrite(evs.data(), sizeof(Ev), evs.size(), out);
	pfws.clear(); sts.clear(); evs.clear();
	// for the displayed-frame check
	sn_field = m.video_.fields_completed; sn_x = vars[21] | vars[22] << 8; sn_y = vars[23] | vars[24] << 8; sn_pa = vars[25] | vars[26] << 8; std::memcpy(sn_ring, snap, 0x5000);
	if(--fields_left <= 0) done = true;
}
static void rewound(elk::Machine &m, uint16_t pc, uint8_t slot) { using R = CPU::MOS6502::Register; const int X = m.m6502_.value_of(R::X); uint8_t d[2] = {m.ram_[0x102 + X], m.ram_[0x103 + X]};   /* (section 27: the stub keeps X and Y in immediates: the return address is under P only) */ ev(m, EV_RW, pc, slot, d, 2); }
static void op(elk::Machine &m, uint16_t pc, uint8_t slot, uint8_t s) {
	const bool paged = pc >= 0x8000 && pc < 0xc000;
	if(m.video_.v_count_ >= SNAPLINE && m.video_.v_count_ < SNAPLINE + 40 && lastsnap_field != m.video_.fields_completed) { lastsnap_field = m.video_.fields_completed; snapshot(m); }
	if(!pokes.empty() && m.video_.v_count_ >= 200) for(auto &q : pokes) if(!q.done && q.field <= m.video_.fields_completed) { q.done = true; m.ram_[q.addr & 0x7fff] ^= q.xorv; }
	if(!paged) {
		if(loops > 0 && pc >= 0x2f70 && pc < 0x8000 && !crashed) { crashed = true; done = true; std::fprintf(stderr, "et: the processor at %04x (slot %d) in field %d\n", pc, slot, m.video_.fields_completed); }
		if(pc == DR_TOP) {
			if(scen) { std::vector<uint8_t> b(MBLEN); if(std::fread(b.data(), 1, MBLEN, scen) != size_t(MBLEN)) { done = true; b.assign(MBLEN, 0); }
				for(int k = 0; k < MBLEN; k++) m.ram_[(MBOX + k) & 0x7fff] = b[k]; }
			loops++; uint8_t d[4]; std::memcpy(d, &loops, 4); ev(m, EV_LOOP, pc, slot, d, 4);
		}
		else if(pc == DR_PRE) ev(m, EV_PRE, pc, slot);
		else if(pc == DR_POST) ev(m, EV_POST, pc, slot);
		else if(pc == DR_SYNCED) ev(m, EV_SYNCED, pc, slot);
		else if(pc == LW_IRQ) { const int S = s; uint8_t d[4] = {m.ram_[0x100 + ((S + 2) & 255)], m.ram_[0x100 + ((S + 3) & 255)], m.ram_[0x100 + ((S + 1) & 255)], uint8_t(m.ram_[0x0401])}; ev(m, EV_IRQ, pc, slot, d, 4); }
		else if(pc == LW_BK) rewound(m, pc, slot);
		else if(pc == PF_START) ev(m, EV_JUMP, pc, slot);
		return;
	}
	if(slot == SPSLOT && pc == LW_BK) rewound(m, pc, slot);		/* (E49: the restart is the hot bank's sp_iq, hot/ln.6502 ir_s: X and the stack as they were at lw_bk) */
	if(slot == (PLSLOT < 0 ? SPSLOT : PLSLOT)) {
		if(pc == SP_PO) ev(m, EV_SPPO, pc, slot);
		else if(pc == PLOT_SPRITE) { uint8_t d[40]; const uint8_t *sp = m.roms_[PLSLOT < 0 ? SPSLOT : PLSLOT]; for(int k = 0; k < 26; k++) d[k] = sp[(P_VL + k) & 0x3fff];
			d[26] = m.ram_[0x6e]; d[27] = m.ram_[0x6f]; d[28] = m.ram_[0x70]; for(int k = 0; k < 8; k++) d[29 + k] = m.ram_[0x4f + k]; d[37] = m.ram_[0xaa]; d[38] = m.ram_[0x75]; d[39] = m.ram_[0x73]; ev(m, EV_PS, pc, slot, d, 40); }
	}
	if(slot == SPSLOT && pc == SR_U) { const int v = m.roms_[SPSLOT][LQ_R & 0x3fff] | m.roms_[SPSLOT][LQ_H & 0x3fff] << 8; led_n++; if(lose_f >= 0 && m.video_.fields_completed >= lose_f) { const int q = v + lose_q; m.roms_[SPSLOT][LQ_R & 0x3fff] = uint8_t(q); m.roms_[SPSLOT][LQ_H & 0x3fff] = uint8_t(q >> 8); lose_f = -1; } else if(v > RQ0) { if(!led_over) led_field = m.video_.fields_completed; led_over++; } }
	if(slot == SPSLOT) {
		if(pc == Q_ALL) { uint8_t d[40]; std::memset(d, 0, 40); const uint8_t *sp = m.roms_[SPSLOT]; for(int k = 0; k < nqv; k++) d[k] = sp[Q_VARS[k] & 0x3fff]; ev(m, EV_IMG, pc, slot, d, 40); }
		else if(pc == SP_FIELD) ev(m, EV_SPF, pc, slot);
	} else if(slot == GMSLOT) {
		if(pc == PQ_PUSH) ev(m, EV_PQ, pc, slot);
	}
}
static uint16_t cur_pc = 0; static uint8_t cur_slot = 0;
static void wr(elk::Machine &m, uint16_t a, uint8_t v) {
	if(cur_slot == PFSLOT && cur_pc >= 0x8000 && cur_pc < 0xc000) { pfws.push_back({tnow(m), a, v, m.ram_[a], cur_pc, 0}); return; }
	const int f = m.video_.fields_completed; if(f < STFROM || f > STTO) return;
	sts.push_back({tnow(m), a, v, m.ram_[a], cur_pc, uint8_t(cur_pc >= 0x8000 && cur_pc < 0xc000 ? cur_slot : 0xff), 0});
}
static int physc(uint8_t b, int right) { return right ? (((b >> 4) & 1) << 2 | ((b >> 2) & 1) << 1 | (b & 1)) : (((b >> 5) & 1) << 2 | ((b >> 3) & 1) << 1 | ((b >> 1) & 1)); }
// the frame just completed: light outside the window (every other line, every other h unit), and the window's pixels against the ring
// as snapshotted at its exit in the same field
static void fd(elk::Machine &m, int oldfield) {
	const auto *c = m.video_.completed; if(!c) return;
	int lit = 0, first = -1;
	for(int Y = 0; Y < 313; Y += 1) for(int X = 0; X < 1024; X += 2) { if(Y >= 30 && Y < 158 && X >= 127 && X < 127 + 448) continue; if(c->pix[Y][X] & 7) { if(first < 0) first = Y * 1024 + X; lit++; } }
	bord_field = oldfield; bord_lit = lit; bord_first = first;
	pal_line = pal_h = exit_line = -1;   // (the palette line's first &FE08 write, and the exit's: &FE08 = &FF after it: 29/712 and 158/8 when locked)
	for(const auto &a : c->io) if(a.write && a.reg == 0x08) { if(a.value != 0xff && pal_line < 0) { pal_line = a.v; pal_h = a.h; } else if(a.value == 0xff && pal_line >= 0 && exit_line < 0) exit_line = a.v; }
	disp_bad = 0; disp_checked = 0; disp_field = -1;
	if(sn_field == oldfield) { disp_field = oldfield;
		for(int L = 0; L < 128; L++) { const int Ly = sn_y + L, dr = (Ly >> 3) - (sn_y >> 3);
			for(int dc = 0; dc < 56; dc++) { int ra = ((sn_pa - 0x3000 + 8 * dc + 576 * dr) % 0x5000 + 0x5000) % 0x5000 + (Ly & 7); if(ra >= 0x5000) ra -= 0x5000;
				if(0x3000 + ra == 0x7e07) continue; const uint8_t b = sn_ring[ra];
				for(int p = 0; p < 2; p++) { const int X = 127 + dc * 8 + p * 4; disp_checked++; { const int q = c->pix[30 + L][X + 1]; if((((q & 1) << 2) | (q & 2) | ((q >> 2) & 1)) != physc(b, p)) disp_bad++; } } } } }
}
}   // namespace et
