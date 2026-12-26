#!/bin/sh
# mkelkx-et.sh: the edge-thrash test's private emulator -> build/min/edgetest/elkx-et
# = gate/h/mkelkx.sh's emulator (written to build/min/edgetest/elkx0.cpp; build/min/elkx is not touched) with
# gate/edgetest/et_block.cpp inserted and hooked: commands `et KEY=HEX...`, `etscen FILE`, `etout FILE`, `etrun N`.
set -e
cd "$(dirname "$0")/../.."
O=build/min/edgetest; mkdir -p $O
ELKXCPP=$O/elkx0.cpp ELKXOUT=$O/elkx0 sh gate/h/mkelkx.sh > /dev/null
python3 - <<'P'
O = 'build/min/edgetest'
s = open(O + '/elkx0.cpp').read()
blk = open('gate/edgetest/et_block.cpp').read()
a = "int main(int argc, char **argv) {"
assert s.count(a) == 1
s = s.replace(a, blk + "\n" + a)
b = "\tm.opcode_hook = [&](uint16_t pc, uint8_t slot, uint8_t sp) {\n"
assert s.count(b) == 1
s = s.replace(b, b + "\t\tet::cur_pc = pc; et::cur_slot = slot; if(et::on) et::op(m, pc, slot, sp);\n")
c = "\tm.ram_write_hook = [&](uint16_t a, uint8_t v) {\n"
assert s.count(c) == 1
s = s.replace(c, c + "\t\tif(et::on && a >= 0x3000) et::wr(m, a, v);\n")
d = "\tauto field_done = [&](int oldfield) {\n\t\tconst auto *c = m.video_.completed; if(!c) return;\n"
assert s.count(d) == 1
s = s.replace(d, d + "\t\tif(et::on) et::fd(m, oldfield);\n")
e = '\t\telse if(cmd == "romm")'
assert s.count(e) == 1
cmds = r'''		else if(cmd == "et") { std::string kv; while(in >> kv) { auto q = kv.find('='); std::string k = kv.substr(0, q); int v = int(std::stoul(kv.substr(q + 1), nullptr, 16));
			if(k == "DR_TOP") et::DR_TOP = v; else if(k == "DR_PRE") et::DR_PRE = v; else if(k == "DR_POST") et::DR_POST = v; else if(k == "DR_SYNCED") et::DR_SYNCED = v; else if(k == "DR_LOOP") et::DR_LOOP = v;
			else if(k == "MBOX") et::MBOX = v; else if(k == "MBLEN") et::MBLEN = v; else if(k == "SP_PO") et::SP_PO = v; else if(k == "PLOT_SPRITE") et::PLOT_SPRITE = v; else if(k == "Q_ALL") et::Q_ALL = v;
			else if(k == "SP_FIELD") et::SP_FIELD = v; else if(k == "LW_IRQ") et::LW_IRQ = v; else if(k == "LW_BK") et::LW_BK = v; else if(k == "PF_START") et::PF_START = v; else if(k == "PQ_PUSH") et::PQ_PUSH = v;
			else if(k == "LOSE") { std::string q = kv.substr(kv.find('=') + 1); auto u = q.find('_'); et::lose_f = int(std::stoul(q.substr(0, u), nullptr, 16)); et::lose_q = int(std::stoul(q.substr(u + 1), nullptr, 16)); } else if(k == "SR_U") et::SR_U = v; else if(k == "LQ_R") et::LQ_R = v; else if(k == "LQ_H") et::LQ_H = v; else if(k == "W_X") et::W_X = v; else if(k == "CL_X") et::CL_X = v; else if(k == "MV_CODE") et::MV_CODE = v; else if(k == "FL_SEQ") et::FL_SEQ = v; else if(k == "KP_C") et::KP_C = v; else if(k == "KP_N") et::KP_N = v; else if(k == "KPSLOT") et::KPSLOT = v; else if(k == "PLSLOT") et::PLSLOT = v;
			else if(k == "P_VL") et::P_VL = v; else if(k == "PF_X") et::PF_X = v; else if(k == "ENG_PA0") et::ENG_PA0 = v; else if(k == "SNAPLINE") et::SNAPLINE = v; else if(k == "STFROM") et::STFROM = v; else if(k == "STTO") et::STTO = v;
			else if(k == "QV" && et::nqv < 16) et::Q_VARS[et::nqv++] = v; else if(k == "POKE") { std::string q = kv.substr(kv.find('=') + 1); auto u1 = q.find('_'), u2 = q.rfind('_'); et::pokes.push_back({int(std::stoul(q.substr(0, u1), nullptr, 16)), uint16_t(std::stoul(q.substr(u1 + 1, u2 - u1 - 1), nullptr, 16)), uint8_t(std::stoul(q.substr(u2 + 1), nullptr, 16)), false}); } else if(k == "ON") et::on = v != 0; } std::printf("@ok\n"); }
		else if(cmd == "etscen") { std::string f; in >> f; if(et::scen) std::fclose(et::scen); et::scen = std::fopen(f.c_str(), "rb"); std::printf(et::scen ? "@ok\n" : "@err noscen\n"); }
		else if(cmd == "etout") { std::string f; in >> f; if(et::out) std::fclose(et::out); et::out = std::fopen(f.c_str(), "wb"); static char buf[1 << 20]; if(et::out) setvbuf(et::out, buf, _IOFBF, sizeof buf); std::printf(et::out ? "@ok\n" : "@err noout\n"); }
		else if(cmd == "etrun") { long n; in >> n; hit = false; et::fields_left = n; et::done = false; while(!et::done) { run_slice(); if(!hit && wild_lo >= 0) {} if(hit) break; } if(et::out) std::fflush(et::out); std::printf(hit ? "@wild %d\n" : "@ok %d\n", m.video_.fields_completed); }
		else if(cmd == "etclose") { if(et::out) std::fclose(et::out); et::out = nullptr; std::printf("@ok ledger %ld over %ld first %d\n", et::led_n, et::led_over, et::led_field); }
'''
s = s.replace(e, cmds + e)
open(O + '/elkx-et.cpp', 'w').write(s)
P
E=$HOME/elkgame
c++ -O3 -DNDEBUG -arch arm64 -std=c++20 -DCLK_HEADLESS -Wno-everything -I$E/emu -I$E/emu/clk -Igate/elkemu $O/elkx-et.cpp -o ${ETOUT:-$O/elkx-et} \
  $E/build-emu/libclkcore.a -lz -framework Accelerate
echo built ${ETOUT:-$O/elkx-et}
