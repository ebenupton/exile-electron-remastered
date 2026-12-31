#!/bin/bash
# pdrops.sh NAME [v]: every particle request the game makes in REAL time over B2's 112 positions, taken or refused at a full ring, with its kind, its place and the view (bench/pdrops.py): tree-NAME, the product, as played; or v: tree-NAMEv, the measuring build, whose game is the same loop for loop in every build -> build/stage/bench/pd-NAME[v]
REPO=$(cd "$(dirname "$0")/.." && pwd); . "$REPO/emu/env.sh"
. "$(dirname "$0")/env.sh"; cd $R; N=$1$2; T=$BS/tree-$N; S=$BS/pd-$N${TAG:+-$TAG}; X=$R/build/stage/jank/${EY:-elkx-y}; mkdir -p $S; echo $T > $S/tree
if [ ! -x $X ]; then W=$R/build/stage/an-worst/emu/rt; mkdir -p $R/build/stage/jank; python3 - $W/elkx-w10.cpp $X.cpp <<'P'
import sys
s = open(sys.argv[1]).read(); a = 'b.it.push_back({s0 == "r" ? -1 : '; assert s.count(a) == 1; s = s.replace(a, 'b.it.push_back({s0 == "r" ? -1 : s0 == "y" ? -2 : ')      # (y:0:1: the Y register)
a = 'for(auto &q : b.it) { if(q[0] < 0) {'; assert s.count(a) == 1; s = s.replace(a, 'for(auto &q : b.it) { if(q[0] == -2) std::fputc(int(m.m6502_.value_of(CPU::MOS6502::Register::Y)) & 255, b.f); else if(q[0] < 0) {'); # (policy N S LEFT N_ NEW O2 SQEND, 2026-12-25: a policy tried in the emulator, for no time at all, before it is written: at the tail's end (sq_end), with N requests or more waiting, the pass of steps in hand is put by, taken up where it was by the next pass; with S or more, the sound tick is run there and not in the slots)
# (sndskip N ITEM LV: at the sound item's entry in AUX, up to N resting channels passed over in the same unit)
a = '\t\telse if(cmd == "romm")'; assert s.count(a) == 1; s = s.replace(a, '\t\telse if(cmd == "sndskip") { in >> std::hex >> sk_n >> sk_i >> sk_l >> std::dec; std::printf("@ok\\n"); }\n' + a)
a = '\t\telse if(cmd == "romm")'; assert s.count(a) == 1; s = s.replace(a, '\t\telse if(cmd == "policy") { in >> std::hex >> po_n >> po_s >> po_l >> po_k >> po_new >> po_o2 >> po_e >> std::dec; std::printf("@ok\\n"); }\n' + a)
H = "\tm.opcode_hook = [&](uint16_t pc, uint8_t slot, uint8_t sp) {\n"; assert s.count(H) == 1
s = s.replace(H, "\tstatic int po_n = -1, po_s = 99, po_l = 0, po_k = 0, po_new = 0, po_o2 = 0, po_e = 0; static uint8_t po_sv = 0; static int sk_n = -1, sk_i = 0, sk_l = 0;\n" + H + """		if(sk_n >= 0 && slot == 7 && int(pc) == sk_i) { int x = m.m6502_.value_of(CPU::MOS6502::Register::X) & 255; for(int q = 0; q < sk_n && x > 2 && !m.ram_[0x608 + x - 2] && m.ram_[0x5e8 + x - 2] < 2; q++) { m.roms_[7][(sk_l + x - 2) & 0x3fff] = 0; m.ram_[0x2f03]--; x--; } m.m6502_.set_value_of(CPU::MOS6502::Register::X, x); }
		if(po_n >= 0) { const int oc = ((m.ram_[0x2f70] - m.ram_[0x2f71]) & 0x7f) / 16; uint8_t &L = m.roms_[7][po_l & 0x3fff]; const uint8_t K = uint8_t(m.roms_[7][po_k & 0x3fff] + 1);
			if(int(pc) == po_e) { if(oc >= po_n && L) { po_sv = L; L = 0; } if(oc >= po_s) m.m6502_.set_value_of(CPU::MOS6502::Register::X, 0); }
			if(slot == 7 && (int(pc) == po_new || int(pc) == po_o2) && po_sv && L && L == K) { L = std::min(po_sv, K); po_sv = 0; } }
""")
open(sys.argv[2], 'w').write(s)
P
c++ -O3 -DNDEBUG $EMU_ARCH -std=c++20 -DCLK_HEADLESS -Wno-everything -I$W -I$EMU_CLK/Machines/Acorn/Electron -I$EMU_DIR -I$EMU_CLK -I$R/gate/elkemu $X.cpp -o $X $EMU_LIB $EMU_SYSLIBS || exit 1; fi
C=$(python3 - $T <<'P'
import sys, re
S = {a: int(b) for a, b in re.findall(r"'(\w+)':(\d+)L?", open(sys.argv[1] + '/build/min/e/symbols.txt').read())}
print(f"blog 0 @/g.bin 4 {S['gfx_sync']:x} r:2f06:1;blog 1 @/r.bin 4 {S['pq_push']:x} y:0:1,r:aa:1,r:53:1,r:55:1,r:8b:1,r:8d:1,r:58:1,r:5a:1,r:2f70:2;blog 2 @/f.bin 4 {S['pqp_full']:x} y:0:1")
P
)
one() { V=$S/$1; [ -f $V/ok ] && return; mkdir -p $V; echo "$C" | tr ';' '\n' | sed "s#@#$V#" > $V/cmds.txt; [ -n "$POL" ] && python3 - $T "$POL" "$NOO2" >> $V/cmds.txt <<'P'
import sys, re
T, P, Q = sys.argv[1:]; sy = lambda f: {a: int(b) for a, b in re.findall(r"'(\w+)':(\d+)L?", open(T + f).read())}; S = sy("/build/sp/symbols.txt"); n, s = P.split(",")[:2]; K = P.split(",")[2:]; K and print(f"sndskip {K[0]} {S['sk_item'] if 'sk_item' in S else 0xb25a:x} b9ee"); print(f"policy {int(n):x} {int(s):x} {S['kp_left']:x} {S['kp_n']:x} {S['kt_new']:x} {0 if Q else S['kt_o2']:x} 4f8")
P
   python3 bench/mkpos.py $T/build/min/e bench/pos-b2/$1.pos $V/img || return
  env ELKCMDS=$V/cmds.txt KEYS=$R/bench/p20-full.keys.bin KEYOFF=$(($1+1)) BUILD=$V/img SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$X PIC=0 MAXBAD=0 PICTMP=$V FIELDSOUT=$V/fields.bin node bench/h/elkrun.mjs $2 > $V/log 2> $V/err; rm -f $V/img/*; rmdir $V/img; [ -s $V/g.bin ] && touch $V/ok; }
for e in $(tr ' ' '\n' < bench/gate-list.txt | grep : | if [ -n "$SCENES" ]; then grep -E "^($SCENES):"; else cat; fi); do while [ $(jobs -rp | wc -l) -ge 4 ] || [ "$(emu 1)" = 0 ]; do sleep 0.3; done; one ${e%%:*} ${e##*:} & done; wait; echo "pdrops $N done"
