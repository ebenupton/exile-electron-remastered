#!/usr/bin/env python3
"""flmoves.py NAME: how many of the trial's moves of the man (hot/rm.6502) bench/flick.py's sets hold, and the displays that fell inside one"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import flick as F
for k in ('w-%s', 'b2-%s-log', 'b4-%s-log', 'fb1-%s', 'pc-%s'):
    F.MOVES.clear(); S = F.B + k % sys.argv[1]; D = [S] if os.path.exists(S + '/s.bin') else [f'{S}/{l}' for l in os.listdir(S) if os.path.isdir(f'{S}/{l}')]; [F.one(d) for d in D if os.path.exists(d + '/fields.bin')]; print(f"moves in {k % sys.argv[1]}: {sum(q for q, _ in F.MOVES)}, displays inside one {sum(v for _, v in F.MOVES)}")
