#!/usr/bin/env python3
"""mkfs.py IN OUT: elkx with a filing system (ui stage).  Without ELKDISC in the environment the emulator is the input's, byte for
byte in behaviour (the machine is made by the same call).  With ELKDISC=FILE.ssd: an Acorn Plus 3's 1770 controller (Clock Signal's
Floppy1770 at &FCC0) with Acorn's 1770 DFS 2.20 in the slot ELKFS (default 7: where the ElkSD128 keeps its filing system ROM), and
sideways RAM only in the slots ELKRAM lists (default 0123456: the ElkSD128's seven banks); the other slots empty.  The disc image is
written back when elkx quits (`quit`, or end of input).
New commands: `shiftbreak` (SHIFT held through a power-on reset, let go when the disc is first read: the boot), `break` (BREAK
pressed and let go: a soft reset), `quit`."""
import sys
s = open(sys.argv[1]).read()
a = '\ttry { mp = elk::make_machine(romdir, "", "elkx"); }'
assert s.count(a) == 1
s = s.replace(a, '\tconst char *ed = std::getenv("ELKDISC");\n\ttry { mp = ed ? make_fs_machine(romdir, ed) : elk::make_machine(romdir, "", "elkx"); }')
b = 'int main(int argc, char **argv) {'
assert s.count(b) == 1
s = s.replace(b, r'''// (ui stage) a machine with a disc: Plus 3 hardware, the DFS in slot ELKFS, sideways RAM only in ELKRAM's slots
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

int main(int argc, char **argv) {''')
c = '\t\telse if(cmd == "type")'
assert s.count(c) == 1
s = s.replace(c, '\t\telse if(cmd == "shiftbreak") { m.shift_restart_counter_ = 1; std::printf("@ok\\n"); }\n'
  '\t\telse if(cmd == "break") { m.set_key_state(Electron::KeyBreak, true); for(int k = 0; k < 200; k++) run_slice(); m.set_key_state(Electron::KeyBreak, false); std::printf("@ok\\n"); }\n'
  '\t\telse if(cmd == "quit") { std::printf("@ok\\n"); std::fflush(stdout); break; }\n' + c)
if '#include <cstring>' not in s: s = s.replace('#include <cstdio>', '#include <cstdio>\n#include <cstring>\n#include <cstdlib>', 1)
open(sys.argv[2], 'w').write(s)
