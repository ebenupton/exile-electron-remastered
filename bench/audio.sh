#!/bin/bash
# audio.sh NAME...: every write of the sound divider (&FE06) and every sound tick, in real time, on tree-NAMEv (the same game in every build) over B2's 112 positions (gate/glitch/mk.sh, alog) -> build/stage/bench/au-NAME; bench/audio.py
. "$(dirname "$0")/env.sh"; cd $R; X=$R/build/stage/glitch/elkx-a; [ -x $X ] || BIN=elkx-a gate/glitch/mk.sh || exit 1
one() { n=$1; l=$2; T=$BS/tree-${n}v; V=$BS/au-$n/$l; [ -f $V/ok ] && return; mkdir -p $V; python3 - $T $V > $V/cmds.txt <<'P'
import sys, re
T, O = sys.argv[1:]; sy = lambda f: {a: int(b) for a, b in re.findall(r"'(\w+)':(\d+)L?", open(T + f).read())}; G = sy('/build/min/e/symbols.txt'); I = {m[1]: int(m[2], 16) for m in re.finditer(r'^(SND_W1|SQ_END)\s*=\s*&(\w+)', open('/Users/ebenupton/exile/port4/common/ipc.6502', encoding='latin-1').read(), re.M)}
g = open(T + '/build/min/e/GAME.rom', 'rb').read(); a = G['play_sound2'] - 0x8000; e = a + 0x140; p = [i for i in range(a, e) if g[i:i + 2] == b'\x84\xf9']; assert len(p) == 2, p      # (STY snd_act: a sound written to its channel)
print(f"alog {O}/a.txt 4:{p[1] + 0x8000:x}:9 7:{G['sk_item']:x}:10 4:{G['snd_tick_g']:x}:1 4:{G['so_x']:x}:2 4:{G['sd_1']:x}:3 7:{G['kd_out']:x}:4 0:{I['SND_W1']:x}:5 0:{G['snd_w2']:x}:6 0:{I['SQ_END']:x}:7 4:{G['gfx_sync']:x}:8")
P
python3 bench/mkpos.py $T/build/min/e bench/pos-b2/$l.pos $V/img || return; env ELKLATCH=1023 ELKCMDS=$V/cmds.txt KEYS=$R/bench/p20-full.keys.bin KEYOFF=$((l+1)) BUILD=$V/img SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$X PIC=0 MAXBAD=0 PICTMP=$V FIELDSOUT=$V/fields.bin node bench/h/elkrun.mjs $3 > $V/log 2> $V/err; rm -f $V/img/*; rmdir $V/img; [ -s $V/a.txt ] && touch $V/ok; }
for n in "$@"; do for e in $(tr ' ' '\n' < bench/gate-list.txt | grep : | if [ -n "$SCENES" ]; then grep -E "^($SCENES):"; else cat; fi); do while [ $(jobs -rp | wc -l) -ge 4 ] || [ "$(emu 1)" = 0 ]; do sleep 0.3; done; one $n ${e%%:*} ${e##*:} & done; done; wait; echo "audio $* done"
