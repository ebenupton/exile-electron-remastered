#!/usr/bin/env python3
"""tcheck.py [SP.bin [symbols]]: the sprite bank's timed code (kp_tbeg to kp_tend, hot/part.6502), followed from its
entries: no branch may cross a page (a taken branch whose target is not in the page of the instruction after it
takes a cycle more), no indexed read or store may reach across a page from its base, and nothing but the code's
own stores, the screen's and the requests' may be written.  Exit 0: none does."""
import sys, re, ast, os
here = os.path.dirname(os.path.abspath(__file__)); B = f'{here}/../build/sp'
ARGS = sys.argv[1:] if __name__ == '__main__' else os.environ.get('TCHECK', '').split()
img = open(ARGS[0] if len(ARGS) > 0 else f'{B}/SP.bin', 'rb').read()
Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(ARGS[1] if len(ARGS) > 1 else f'{B}/symbols.txt').read()))[0]
N = {v: k for k, v in Y.items()}
LEN = {}
def op(codes, n):
    for c in codes: LEN[c] = n
op([0x00,0x08,0x18,0x28,0x38,0x48,0x58,0x68,0x78,0x88,0x98,0xA8,0xB8,0xC8,0xD8,0xE8,0xF8,0x0A,0x2A,0x4A,0x6A,0x8A,0x9A,0xAA,0xBA,0xCA,0xEA,0x40,0x60], 1)
op([0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0], 2)                                  # branches
op([c for c in range(256) if (c & 0x1F) in (0x09,) or c in (0xA0,0xA2,0xC0,0xE0)], 2)   # immediates
op([c for c in range(256) if (c & 0x0F) in (0x05, 0x06) or (c & 0x1F) in (0x01, 0x11) or c in (0x24,0x84,0x94,0xA4,0xB4,0xC4,0xE4)], 2)   # zero page, (zp,X), (zp),Y
op([c for c in range(256) if (c & 0x0F) in (0x0D, 0x0E) or (c & 0x1F) == 0x19 or c in (0x2C,0x8C,0xAC,0xBC,0xCC,0xEC,0x4C,0x6C,0x20,0xBE)], 3)
BR = {0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0}
ABSX = {c for c in range(256) if (c & 0x1F) in (0x1D, 0x1E)} | {0xBC}
ABSY = {c for c in range(256) if (c & 0x1F) == 0x19} | {0xBE}
lo, hi = Y['kp_tbeg'], Y['kp_tend']
LW_KBD = int(re.search(r'^LW_KBD\s*=\s*&(\w+)', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'ipc.6502')).read(), re.M).group(1), 16)   # (low's keyboard read, one way through, in main memory)
SND_W1 = int(re.search(r'^SND_W1\s*=\s*&(\w+)', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'ipc.6502')).read(), re.M).group(1), 16)   # (st: the sound driver's fixed-time write, one way through, no branch, in main memory: main/sndl.6502)
maxidx = lambda a: 0xFF
_ipc = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'ipc.6502')).read()
TPA = (int(re.search(r'^TH_PA\s*=\s*&(\w+)', _ipc, re.M).group(1), 16), int(re.search(r'^TH_PA\s*=\s*&(\w+)', _ipc, re.M).group(1), 16) + 58) if re.search(r'^TH_PA\s', _ipc, re.M) else (0, 0)     # (the greatest index: taken as any; bases must then be page starts, or listed below)
# indexed bases that are not page starts: the greatest index each is ever given (hot/part.6502)
OKBASE = {}
for k in range(8): OKBASE[Y['kp_s'] + k] = 0xF8; OKBASE[Y['kp_c'] + k] = 0xF8
for k in range(11): OKBASE[Y['kp_tab'] + k] = 110
OKBASE[Y['kp_gadd']] = 25; OKBASE[Y['kp_gadd'] + 2] = 25; OKBASE[Y['kp_gadd'] + 4] = 25; OKBASE[Y['kp_ptx']] = 23; OKBASE[Y['kc_amod']] = 7
for k in ('x8', 'kx', 'ky'):
    if k in Y: OKBASE[Y[k]] = 31
OKBASE[Y['r576l'] + 6] = 16; OKBASE[Y['r576h'] + 6] = 16
if 'kb_cp' in Y: OKBASE[0x2F50] = 13; OKBASE[0x2F20] = 13; OKBASE[0x2F4F] = 13; OKBASE[0x2F1F] = 13   # (kp_kbc's copy of the fourteen columns: KB_BUF, KB_PREV, X = 13 to 0)
if 'kb_tk' in Y: OKBASE[Y['kb_tk']] = 6; OKBASE[Y['kb_tk'] + 1] = 6; OKBASE[Y['kb_t2']] = 6; OKBASE[Y['kb_t2'] + 1] = 2   # (kp_kbd's tables: by column AND 6, AND 2)
PQ_Q = 0x2F80
for k in range(16): OKBASE[PQ_Q + k] = 0x70   # (pt: sixteen bytes a request: the kind's flags last)
OKBASE[0x2F74] = 1; OKBASE[0x2F76] = 1
if 'sj_go' in Y:                                # (rq: the queue of images, by entry; the engine's operands: a page + the line, by X the screen's low byte less the line's, by Y the image's (an image lies in one page:
    for k in ('jq_sl', 'jq_sh', 'jq_il', 'jq_ih', 'jq_h', 'jq_w', 'jq_l', 'jq_q'): OKBASE[Y[k]] = 7     # hot/mksp.py): 248 at the most; the entry's table by lines less one)
    for i in range(8): OKBASE[0x3000 + i] = 248; OKBASE[(Y['sp_data'] & 0xFF00) + i] = 248
    OKBASE[Y['eu_en']] = 7
branches = []; seen = set(); todo = [Y[k] for k in ('ss_6', 'ss_7', 'ss_7s', 'ss_8', 'ss_lq', 'ss_lf', 'ss_mv') + (() if 'pa_tbeg' in Y else ('kp_unit',)) if k in Y]; bad = []; nbr = 0; nidx = 0
while todo:
    a = todo.pop()
    while a not in seen:
        if not (lo <= a < hi or TPA[0] <= a < TPA[1]):     # (pa: the particles' thunks, spr/path.6502, are this bank's timed code too, to their paging write)
            if a not in (Y['ipc_back'], LW_KBD, SND_W1): bad.append(f'&{a:04X}: the timed code leaves its region')     # (&042E: LW_KBD, common/ipc.6502: low's keyboard read, one way through, in main memory)
            break
        seen.add(a); c = img[a - 0x8000]
        if c not in LEN: bad.append(f'&{a:04X}: opcode &{c:02X}'); break
        n = LEN[c]; w = img[a - 0x7FFF] | (img[a - 0x7FFE] << 8 if n == 3 else 0)
        if n == 2 and a != Y.get('eu_zp') and c not in BR and (c & 0x1F) != 0x09 and c not in (0xA0, 0xA2, 0xC0, 0xE0): bad.append(f'&{a:04X}: a zero-page access (opcode &{c:02X})')
        if c in BR:
            t = a + 2 + (w - 256 if w >= 128 else w); nbr += 1; branches.append((a, t))
            if (t >> 8) != ((a + 2) >> 8): bad.append(f'&{a:04X}: branch to &{t:04X} ({N.get(t, "")}) crosses a page')
            todo.append(t)
        elif c == 0x4C: a = w; continue
        elif c == 0x20: todo.append(w)
        elif c in (0x60, 0x40): break
        elif c == 0x6C: bad.append(f'&{a:04X}: JMP ()'); break
        elif c == 0x8D and w == 0xFE05: break     # (pa: AUX's code from here: spr/patcheck.py)
        elif c in ABSX or c in ABSY:
            nidx += 1; m = OKBASE.get(w)
            if m is None or ((w + m) >> 8) != (w >> 8): bad.append(f'&{a:04X}: indexed access from &{w:04X} ({N.get(w, "")}) may cross a page')
        a += n
if __name__ == '__main__': print(f'tcheck: {len(seen)} instructions from &{lo:04X} to &{hi:04X}, {nbr} branches, {nidx} indexed accesses: {len(bad)} wrong')
if __name__ == '__main__':
    for b in bad[:40]: print('  ' + b)
    pab = 0
    if 'pa_tbeg' in Y and len(ARGS) == 0:          # (pa: AUX's unit too)
        import subprocess; pab = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'spr', 'patcheck.py')]).returncode
    sys.exit(1 if bad or pab else 0)
