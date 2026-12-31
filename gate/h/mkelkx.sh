#!/bin/sh
# mkelkx.sh: the minimal port's own copy of the Electron harness emulator (gate/elkemu/elkx.cpp), with two commands more,
# for a game whose state is in sideways RAM: `rput SLOT ADDR HEX` (queued, like put: written into the slot at the
# breakpoint) and `snapr ADDR LEN` (the breakpoint's slot as it was at the hit, like snap), and `key HEX 0|1` (a key of
# the Electron's matrix held or let go) -> build/min/elkx (ELKXCPP, ELKXOUT: other places for the source and the binary)
set -e
cd "$(dirname "$0")/../.."
python3 - <<'P'
import os
s = open('gate/elkemu/elkx.cpp').read()
a = "\tstatic uint8_t snap[0x8000];\n"
assert s.count(a) == 1
s = s.replace(a, a + "\tstatic uint8_t snaprom[0x4000]; struct RP { int slot; unsigned addr; std::vector<uint8_t> d; }; static std::vector<RP> rputs;\n")
b = "\t\tputs.clear();\n\t\tstd::memcpy(snap, m.ram_, 0x8000);\n\t\thit = true;\n"
assert s.count(b) == 1
s = s.replace(b, "\t\tputs.clear();\n\t\tfor(auto &p : rputs) for(size_t k = 0; k < p.d.size(); k++) m.roms_[p.slot][(p.addr + k) & 0x3fff] = p.d[k];\n\t\trputs.clear();\n\t\tstd::memcpy(snap, m.ram_, 0x8000);\n\t\tstd::memcpy(snaprom, m.roms_[slot & 15], 0x4000);\n\t\thit = true;\n")
c = '\t\telse if(cmd == "romm")'
assert s.count(c) == 1
s = s.replace(c, '\t\telse if(cmd == "rput") { int sl; std::string a, h; in >> sl >> a >> h; RP p; p.slot = sl; p.addr = std::stoul(a, nullptr, 16); for(size_t k = 0; k + 1 < h.size(); k += 2) p.d.push_back(uint8_t(std::stoul(h.substr(k, 2), nullptr, 16))); rputs.push_back(p); std::printf("@ok\\n"); }\n'
              '\t\telse if(cmd == "snapr") { std::string a, l; in >> a >> l; unsigned ad = std::stoul(a, nullptr, 16) & 0x3fff, n = std::stoul(l, nullptr, 16); std::printf("@m %s\\n", hexs(&snaprom[ad], std::min(n, 0x4000 - ad)).c_str()); }\n' + c)
# `key HEX 0|1`: an Electron key held down or let go, by its matrix code (column * 16 + bit: Electron::Key), for gate/h/kbtest.mjs
s = s.replace(c, '\t\telse if(cmd == "key") { std::string k; int on; in >> k >> on; m.set_key_state(uint16_t(std::stoul(k, nullptr, 16)), on != 0); std::printf("@ok\\n"); }\n' + c, 1)
# lspan with sixteen marked PCs (the particles' ways: gate/h/pslot_t.mjs), and `hits SPC...` / `hitlog`: how often each PC is reached (SPC: hex, slot * &10000 + PC; below &8000 any slot) (the particles' service counts: gate/h/elkrun.mjs)
d = "ls_m[6] = {-1, -1, -1, -1, -1, -1}"
assert s.count(d) == 1 and s.count("q < 6") == 2
s = s.replace(d, "ls_m[16] = {-1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1}").replace("q < 6", "q < 16")
e = "\tm.opcode_hook = [&](uint16_t pc, uint8_t slot, uint8_t sp) {\n"
assert s.count(e) == 1
s = s.replace(e, "\tstatic long *hitc = nullptr; static std::vector<int> hit_pcs;\n" + e + "\t\tif(hitc) { long &hq = hitc[pc < 0x8000 ? pc : ((slot & 15) << 16) | pc]; if(hq >= 0) hq++; }\n")
s = s.replace(c, '\t\telse if(cmd == "hits") { if(!hitc) { hitc = new long[16 * 65536]; } for(int k = 0; k < 16 * 65536; k++) hitc[k] = -1; hit_pcs.clear(); std::string z; while(in >> z) { int a = int(std::stoul(z, nullptr, 16)); if((a & 0xffff) < 0x8000) a &= 0xffff; hitc[a] = 0; hit_pcs.push_back(a); } std::printf("@ok\\n"); }\n'
              '\t\telse if(cmd == "hitlog") { std::string o; for(int a : hit_pcs) { char b[40]; std::snprintf(b, sizeof b, " %x:%ld", a, hitc[a]); o += b; } std::printf("@h%s\\n", o.c_str()); }\n' + c, 1)
# `pokeat HEXPC SLOT HEXADDR HEX`: at every opcode fetch of HEXPC (with SLOT paged, if it is in &8000-&BFFF), the bytes are written to main memory at
# HEXADDR, before the instruction reads anything (gate/h/keys.mjs: the recorded keys of a build whose keys' history is by column)
e2 = "\tm.opcode_hook = [&](uint16_t pc, uint8_t slot, uint8_t sp) {\n"
assert s.count(e2) == 1
s = s.replace(e2, "\tstruct PKA { int pc, slot; unsigned addr; std::vector<uint8_t> d; }; static std::vector<PKA> pokeats;\n" + e2 + "\t\tfor(auto &q : pokeats) if(q.pc == int(pc) && (pc < 0x8000 || q.slot == slot)) for(size_t k = 0; k < q.d.size(); k++) m.ram_[(q.addr + k) & 0x7fff] = q.d[k];\n")
s = s.replace(c, '\t\telse if(cmd == "pokeat") { std::string a, b2, hx; int sl; in >> a >> sl >> b2 >> hx; PKA q; q.pc = int(std::stoul(a, nullptr, 16)); q.slot = sl; q.addr = std::stoul(b2, nullptr, 16); for(size_t k = 0; k + 1 < hx.size(); k += 2) q.d.push_back(uint8_t(std::stoul(hx.substr(k, 2), nullptr, 16))); pokeats.push_back(q); std::printf("@ok\\n"); }\n' + c, 1)
# `espan S:E ... [m MARK ...]` / `espanlog` (section 32): a second set of spans, for the engine's own view of its slots: from each start PC S (any
# slot paged) to its end PC E, in 2 MHz cycles, counted by start and by which of up to sixteen marked PCs came between: "@e span K marks M: LEN xN"
e3 = "\tm.opcode_hook = [&](uint16_t pc, uint8_t slot, uint8_t sp) {\n"
assert s.count(e3) == 1
s = s.replace(e3, "\tstatic std::vector<std::pair<int,int>> es_p; static std::vector<int> es_m; static long es_t0 = -1; static int es_k = -1, es_seen = 0; static std::map<std::string, long> es_log;\n" + e3 +
    "\t\tif(!es_p.empty()) { static long es_acc = 0; static int es_f = -1, es_v = 0; if(int(m.video_.fields_completed) != es_f) { if(es_f >= 0) es_acc += 1024L * (es_v + 1); es_f = int(m.video_.fields_completed); } es_v = int(m.video_.v_count_);\n"
    "\t\t\tconst long enow = es_acc + long(m.video_.v_count_) * 1024 + m.video_.h_count_;   // (continuous across fields: a field is as many lines as it was seen to have)\n"
    "\t\t\tif(es_k >= 0 && int(pc) == es_p[es_k].second) { char k[64]; std::snprintf(k, sizeof k, \"span %d marks %x: %ld\", es_k, es_seen, (enow - es_t0) / 8); es_log[k]++; es_k = -1; }\n"
    "\t\t\tif(es_k >= 0) { for(size_t q = 0; q < es_m.size(); q++) if(int(pc) == es_m[q]) es_seen |= 1 << q; }\n"
    "\t\t\tfor(size_t q = 0; q < es_p.size(); q++) if(int(pc) == es_p[q].first) { es_k = int(q); es_t0 = enow; es_seen = 0; } }\n")
s = s.replace(c, '\t\telse if(cmd == "espan") { es_p.clear(); es_m.clear(); es_log.clear(); es_k = -1; std::string z; bool mk = false; while(in >> z) { if(z == "m") { mk = true; continue; } if(mk) es_m.push_back(int(std::stoul(z, nullptr, 16))); else { size_t c1 = z.find(\':\'); es_p.push_back({int(std::stoul(z.substr(0, c1), nullptr, 16)), int(std::stoul(z.substr(c1 + 1), nullptr, 16))}); } } std::printf("@ok\\n"); }\n'
              '\t\telse if(cmd == "espanlog") { for(auto &e : es_log) std::printf("@e %s x%ld\\n", e.first.c_str(), e.second); std::printf("@ok %zu\\n", es_log.size()); }\n' + c, 1)
open(os.environ.get('ELKXCPP', 'build/min/elkx.cpp'), 'w').write(s)
P
E=$HOME/elkgame
c++ -O3 -DNDEBUG -arch arm64 -std=c++20 -DCLK_HEADLESS -Wno-everything -I$E/emu -I$E/emu/clk -Igate/elkemu ${ELKXCPP:-build/min/elkx.cpp} -o ${ELKXOUT:-build/min/elkx} \
  $E/build-emu/libclkcore.a -lz -framework Accelerate
echo built ${ELKXOUT:-build/min/elkx}
