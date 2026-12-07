// elkweb.cpp: Clock Signal's Acorn Electron (the elk-headless fork, as port/elkemu's elkx uses) as a WebAssembly
// module for the Exile web page.  A thin C API; the page (web/site/elk.js) does the rest.
//
//   machine     elk_create(kind, fs_slot, ram_slots): kind 1 = the port's machine (Plus 3 1770 controller, ACP 1770 DFS
//               in fs_slot, sideways RAM only in the slots listed, the disc /disc.ssd), kind 0 = the harness's (no disc,
//               sideways RAM in every free slot: elkx without ELKDISC).  ROMs from /roms (os.rom, basic.rom, dfs.rom).
//   running     elk_run(max_cycles, stops): in 32-cycle slices (as elkx runs), until the budget is spent, a field
//               completes (stops & 1) or the breakpoint is hit (stops & 2); returns the reasons (1 field, 2 hit, 4 budget).
//   picture     elk_frame(): the last complete field as RGBA, FRAME_W x FRAME_H, from the ULA capture's (0,0).
//   sound       elk_audio_rate(rate), elk_audio_take(dst, max): mono 16-bit samples made since the last take.
//   keys        elk_key(code, down): CLK's Electron key codes (column * 16 + bit; BREAK = 0xfffd + reset).
//   memory      elk_ram() (32K), elk_rom(slot) (16K), elk_snap_ram() / elk_snap_rom(): copies taken at the breakpoint.
//   injection   elk_bp(pc, slot): the breakpoint (an opcode fetch; slot checked when pc is in &8000-&BFFF); elk_inject():
//               patches (main RAM or a slot) written at the next hit, before its snapshot, as elkx's put / rput;
//               elk_pokeat(): patches written at every fetch of a PC (elkx pokeat), while enabled; elk_mark(): PCs
//               whose fetches are counted (elk_mark_count).
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <string>
#include <vector>
#include <emscripten/emscripten.h>

#define CLK_HEADLESS
#include "Machines/Acorn/Electron/Electron.cpp"
#include "Storage/Disk/DiskImage/Formats/AcornADF.hpp"
#include "Storage/Disk/DiskImage/Formats/SSD.hpp"

namespace {
using ElkMachine = Electron::ConcreteMachine<false>;
std::unique_ptr<ElkMachine> M;

constexpr int FRAME_W = 1024, FRAME_H = 313;
uint32_t frame[FRAME_W * FRAME_H];

std::vector<uint8_t> slurp(const char *p) {
	std::vector<uint8_t> d; FILE *f = std::fopen(p, "rb"); if(!f) return d;
	uint8_t b[16384]; size_t n; while((n = std::fread(b, 1, sizeof b, f)) > 0) d.insert(d.end(), b, b + n);
	std::fclose(f); return d;
}

// sound: the speaker's delegate keeps what it makes
struct Audio: public Outputs::Speaker::Speaker::Delegate {
	std::vector<int16_t> buf;
	void speaker_did_complete_samples(Outputs::Speaker::Speaker &, const std::vector<int16_t> &b) override {
		buf.insert(buf.end(), b.begin(), b.end());
		if(buf.size() > 24000) buf.erase(buf.begin(), buf.begin() + (buf.size() - 24000));	// (the newest half second: nothing stale once playing starts)
	}
} audio;

// breakpoint and injection
int bp_pc = -1, bp_slot = 99; bool hit = false; int hits = 0;
struct Patch { int slot; uint16_t addr; uint8_t v; };	// slot < 0: main RAM
std::vector<Patch> pending;
struct PokeAt { int pc, slot; std::vector<Patch> p; };
std::vector<PokeAt> pokeats; bool pokeat_on = false;
struct Mark { int pc, slot; int count; };
Mark marks[8]; int nmarks = 0;
uint8_t snap_ram[0x8000], snap_rom[0x4000];
bool audio_on = false;	// (the speaker has an output rate)

void apply(const Patch &p) {
	if(p.slot < 0) M->ram_[p.addr & 0x7fff] = p.v;
	else M->roms_[p.slot & 15][p.addr & 0x3fff] = p.v;
}

void on_opcode(uint16_t pc, uint8_t slot, uint8_t) {
	const bool paged = pc >= 0x8000 && pc < 0xc000;
	if(pokeat_on) for(auto &q : pokeats) if(q.pc == pc && (!paged || q.slot == slot)) for(auto &p : q.p) apply(p);
	for(int k = 0; k < nmarks; k++) if(marks[k].pc == pc && (!paged || marks[k].slot == slot || marks[k].slot == 99)) marks[k].count++;
	if(hit || int(pc) != bp_pc) return;
	if(paged && bp_slot != 99 && slot != bp_slot) return;
	for(auto &p : pending) apply(p);
	pending.clear();
	std::memcpy(snap_ram, M->ram_, 0x8000);
	std::memcpy(snap_rom, M->roms_[slot & 15], 0x4000);
	hit = true; hits++;
}
}

extern "C" {

EMSCRIPTEN_KEEPALIVE int elk_create(int kind, int fs_slot, const char *ram_slots) {
	M.reset();
	Analyser::Static::Acorn::ElectronTarget target;
	target.has_sideways_ram = true;
	if(kind == 1) {
		try {
			target.media.disks.push_back(std::make_shared<Storage::Disk::DiskImageHolder<Storage::Disk::SSD>>("/disc.ssd"));
		} catch(...) { return -2; }
		target.has_dfs = true;
	}
	target.loading_command.clear(); target.should_shift_restart = false;
	try {
		M = std::make_unique<ElkMachine>(target, [](const ROM::Request &r) {
			ROM::Map out;
			for(const auto &d : r.all_descriptions()) {
				const char *f = nullptr;
				if(d.name == ROM::Name::AcornElectronMOS100) f = "/roms/os.rom";
				else if(d.name == ROM::Name::AcornBASICII) f = "/roms/basic.rom";
				else if(d.name == ROM::Name::Acorn1770DFS) f = "/roms/dfs.rom";
				if(f) { auto v = slurp(f); if(!v.empty()) out[d.name] = v; }
			}
			return out;
		});
	} catch(...) { return -1; }
	auto opts = M->get_options(); dynamic_cast<Electron::Machine::Options *>(opts.get())->quick_load = kind == 0; M->set_options(opts);
	if(kind == 1) {
		// (elkemu/mkfs.py's make_fs_machine) the DFS in fs_slot, sideways RAM only in the slots listed, the others empty
		M->shift_restart_counter_ = 0;
		static uint8_t dfs[16384]; std::memcpy(dfs, M->roms_[0], 16384);
		const std::string ram = ram_slots ? ram_slots : "0123456";
		for(int sl = 0; sl < 16; sl++) {
			if(sl >= 8 && sl < 12) continue;
			const bool isram = ram.find(char(sl < 10 ? '0' + sl : 'a' + sl - 10)) != std::string::npos;
			std::memset(M->roms_[sl], 0xff, 16384);
			M->rom_inserted_[sl] = isram; M->rom_write_masks_[sl] = isram;
		}
		std::memcpy(M->roms_[fs_slot & 15], dfs, 16384); M->rom_inserted_[fs_slot & 15] = true; M->rom_write_masks_[fs_slot & 15] = false;
	}
	Electron::VideoOutput::real_m5_phase = true;
	M->video_.capture = new Electron::VideoOutput::Capture();
	M->video_.completed = new Electron::VideoOutput::Capture();
	M->opcode_hook = on_opcode;
	bp_pc = -1; hit = false; hits = 0; pending.clear(); pokeats.clear(); pokeat_on = false; nmarks = 0;
	audio.buf.clear();
	M->get_speaker()->set_delegate(&audio);
	M->get_speaker()->set_output_rate(48000.0f, 512, false); audio_on = true;	// (a rate from the start: the page sets its own)
	return 0;
}

EMSCRIPTEN_KEEPALIVE void elk_audio_rate(int rate) {
	if(M) { M->get_speaker()->set_output_rate(float(rate), 512, false); audio_on = true; }
}

EMSCRIPTEN_KEEPALIVE int elk_audio_take(int16_t *dst, int max) {
	if(M && audio_on) M->flush_output(MachineTypes::TimedMachine::Output::Audio);
	const int n = std::min<int>(max, int(audio.buf.size()));
	std::memcpy(dst, audio.buf.data(), size_t(n) * 2);
	audio.buf.erase(audio.buf.begin(), audio.buf.begin() + n);
	return n;
}

// shift held through a power-on reset until the disc is first read (elkx's shiftbreak: the boot)
EMSCRIPTEN_KEEPALIVE void elk_shiftbreak() { if(M) M->shift_restart_counter_ = 1; }

// (plan section 64: the audio queue drained as the machine runs, so no backlog builds up before the page takes samples)
static void drain() { if(M->audio_queue_.size() > 64) { if(audio_on) M->flush_output(MachineTypes::TimedMachine::Output::Audio); else M->audio_queue_.perform(); } }

EMSCRIPTEN_KEEPALIVE int elk_run(int max_cycles, int stops) {
	if(!M) return 0;
	hit = false;
	const int f0 = M->video_.fields_completed;
	for(int done = 0; done < max_cycles; done += 32) {
		M->run_for(Cycles(32));
		int r = 0;
		if((stops & 2) && hit) r |= 2;
		if((stops & 1) && M->video_.fields_completed != f0) r |= 1;
		if(r) { drain(); return r; }
	}
	drain();
	return 4;
}

EMSCRIPTEN_KEEPALIVE int elk_fields() { return M ? M->video_.fields_completed : 0; }

EMSCRIPTEN_KEEPALIVE uint32_t *elk_frame() {
	// (the capture's colour: bit 2 red, bit 1 green, bit 0 blue; RGBA in memory order)
	static const uint32_t pal[8] = {0xff000000, 0xffff0000, 0xff00ff00, 0xffffff00, 0xff0000ff, 0xffff00ff, 0xff00ffff, 0xffffffff};
	if(!M || !M->video_.completed) return frame;
	const auto *c = M->video_.completed;
	for(int y = 0; y < FRAME_H; y++) for(int x = 0; x < FRAME_W; x++) frame[y * FRAME_W + x] = pal[c->pix[y][x] & 7];
	return frame;
}

EMSCRIPTEN_KEEPALIVE void elk_key(int code, int down) { if(M) M->set_key_state(uint16_t(code), down != 0); }
EMSCRIPTEN_KEEPALIVE void elk_clear_keys() { if(M) M->clear_all_keys(); }

EMSCRIPTEN_KEEPALIVE uint8_t *elk_ram() { return M ? const_cast<uint8_t *>(M->ram_) : nullptr; }
EMSCRIPTEN_KEEPALIVE uint8_t *elk_rom(int slot) { return M ? M->roms_[slot & 15] : nullptr; }
EMSCRIPTEN_KEEPALIVE uint8_t *elk_snap_ram() { return snap_ram; }
EMSCRIPTEN_KEEPALIVE uint8_t *elk_snap_rom() { return snap_rom; }
EMSCRIPTEN_KEEPALIVE int elk_paged() { return M ? int(M->active_rom_) : -1; }
EMSCRIPTEN_KEEPALIVE int elk_pc() { return M ? M->m6502_.value_of(CPU::MOS6502::Register::ProgramCounter) : 0; }

EMSCRIPTEN_KEEPALIVE void elk_bp(int pc, int slot) { bp_pc = pc; bp_slot = slot; }
EMSCRIPTEN_KEEPALIVE int elk_hits() { return hits; }
// patches for the next hit: n triples (slot or -1, address, value) as int32s
EMSCRIPTEN_KEEPALIVE void elk_inject(const int32_t *t, int n) {
	pending.clear();
	for(int k = 0; k < n; k++) pending.push_back({t[3 * k], uint16_t(t[3 * k + 1]), uint8_t(t[3 * k + 2])});
}
EMSCRIPTEN_KEEPALIVE int elk_pending() { return int(pending.size()); }
EMSCRIPTEN_KEEPALIVE void elk_pokeat(int pc, int slot, const int32_t *t, int n) {
	PokeAt q{pc, slot, {}}; for(int k = 0; k < n; k++) q.p.push_back({t[3 * k], uint16_t(t[3 * k + 1]), uint8_t(t[3 * k + 2])});
	pokeats.push_back(q);
}
EMSCRIPTEN_KEEPALIVE void elk_pokeat_enable(int on) { pokeat_on = on != 0; }
EMSCRIPTEN_KEEPALIVE void elk_pokeat_clear() { pokeats.clear(); pokeat_on = false; }
EMSCRIPTEN_KEEPALIVE int elk_mark(int pc, int slot) { if(nmarks >= 8) return -1; marks[nmarks] = {pc, slot, 0}; return nmarks++; }
EMSCRIPTEN_KEEPALIVE int elk_mark_count(int k) { return k >= 0 && k < nmarks ? marks[k].count : 0; }

// main RAM or a slot loaded from a file in the module's file system (elkx's ram / rom commands)
EMSCRIPTEN_KEEPALIVE int elk_load_ram(int addr, const char *file) {
	auto d = slurp(file); for(size_t k = 0; k < d.size(); k++) M->ram_[(addr + k) & 0x7fff] = d[k]; return int(d.size());
}
EMSCRIPTEN_KEEPALIVE int elk_load_rom(int slot, int ofs, const char *file) {
	auto d = slurp(file); for(size_t k = 0; k < d.size() && ofs + k < 0x4000; k++) M->roms_[slot & 15][ofs + k] = d[k]; return int(d.size());
}
EMSCRIPTEN_KEEPALIVE void elk_type(const char *s) {
	std::wstring w; for(const char *p = s; *p; p++) w += wchar_t(*p == '\n' ? L'\n' : *p);
	M->type_string(w);
}
// (the disc's written tracks reach /disc.ssd when the drive's motor stops: CLK's flush_tracks, run at once here)
EMSCRIPTEN_KEEPALIVE void elk_destroy() { M.reset(); }

}
