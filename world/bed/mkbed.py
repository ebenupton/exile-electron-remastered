#!/usr/bin/env python3
"""mkbed.py: build the sprite test bed's driver and its private copies of an image set (from min/edgetest/mkdrv.py).
  python3 world/bed/mkbed.py [--img DIR] [--spsym FILE] [--pfeng FILE] [--draw fg|irq] [--tag TAG]
In: an image set (default the installed build/min/e: GAME.rom, PF.bin, SP.bin, LOWIMG, LOADER.bin, symbols.txt, banks.6502), the
sprite bank's symbols (default build/sp/symbols.txt: must be the set's SP.bin's, checked by md5), the playfield engine's labels
(default build/pf/engine.6502), min/exile.6502 (zero-page equates).  --draw: fg (BEDDRAW=0: today's foreground drawing, the
driver reports each request done when plot_object returns) or irq (BEDDRAW=1: the drawing system reports, world/bed/README.md).
Out (build/min/stage/w1/bed/TAG/, TAG default the --draw value): DRIVER.bin, LOWIMG-bed (LOWIMG with the driver in the square
memo's tables), GAME-bed.rom (game_entry -> dr_init; pon_cpx an RTS), copies of PF.bin, SP.bin, LOADER.bin, syms.json.
Nothing installed is written."""
import argparse, hashlib, json, os, re, shutil, subprocess, sys
ROOT = '/Users/ebenupton/exile/port4'; W1 = f'{ROOT}/build/min/stage/w1/bed'
SRC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # (cam: the sources this script is in: a tree's own exile.6502 and driver)
ap = argparse.ArgumentParser()
ap.add_argument('--img', default=f'{ROOT}/build/min/e'); ap.add_argument('--spsym', default=f'{ROOT}/build/sp/symbols.txt')
ap.add_argument('--pfeng', default=f'{ROOT}/build/pf/engine.6502'); ap.add_argument('--draw', default='fg', choices=['fg', 'irq']); ap.add_argument('--tag', default=None)
ap.add_argument('--post', default=None, help='(s46) a sprite-bank routine the driver calls after every plot_object, the sprite bank paged, X = the slot: the drawing system settles a plot that drew nothing')
ap.add_argument('--mm', action='store_true', help='(s47) the request contract in main memory (bd_k, bd_q, bd_r): no call into the sprite bank after each plot')
ap.add_argument('--loopend', default=None, help='a game-bank (or sprite-bank, via the thunks) routine the driver calls at each loop\'s end, as the game would')
a = ap.parse_args(); E = a.img; O = f'{W1}/{a.tag or a.draw}'; os.makedirs(O, exist_ok=True)
symf = lambda f: {m[0]: int(m[1]) for m in re.findall(r"'(\w+)':(\d+)", open(f).read())}
G = symf(f'{E}/symbols.txt'); S = symf(a.spsym)
md5 = lambda f: hashlib.md5(open(f, 'rb').read()).hexdigest()
spbin = os.path.join(os.path.dirname(a.spsym), 'SP.bin')
if os.path.exists(spbin): assert md5(f'{E}/SP.bin') == md5(spbin), f'{a.spsym} is not the image set\'s SP.bin\'s'
zp = {}
for l in open(f'{SRC}/min/exile.6502'):
    m = re.match(r'^(\w+)=&([0-9A-Fa-f]+)', l)
    if m: zp[m[1]] = int(m[2], 16)
banks = {m[1]: int(m[2], 16) for m in re.finditer(r'^(\w+) = &(\w+)', open(f'{E}/banks.6502').read(), re.M)}
eng = {m[1]: int(m[2], 16) for m in re.finditer(r'^(\w+) = &(\w+)', open(a.pfeng).read(), re.M)}
need_g = ['lw_gm', 'lw_sp', 'cur_bank', 'lw_pf', 'lw_b30', 'lw_irq', 'lw_bk', 'lw_iq', 'gf_up', 'pq_init', 'p_es_forget', 'object_stack_flags', 'gfx_sync', 'vw_make', 'vm_ec',
          'plot_object', 'pq_push', 'pq_tick', 'game_entry', 'min_start', 'pf_start', 'sprite_width_lookup', 'sprite_height_lookup', 'gs_jump',
          'p_es_st', 'gf_jumps', 'gf_loops', 'particle_tables', 'mm_x', 'cold_end', 'low_start']
need_zp = ['current_object', 'skip_sprite_calculation_flags', 'this_object_flags', 'this_object_flags_old', 'this_object_flipping_flags',
           'this_object_flipping_flags_old', 'this_object_x', 'this_object_x_old', 'this_object_x_low', 'this_object_x_low_old', 'this_object_y',
           'this_object_y_old', 'this_object_y_low', 'this_object_y_low_old', 'this_object_sprite', 'this_object_sprite_old', 'this_object_palette',
           'this_object_palette_old', 'this_object_timer', 'this_object_timer_old', 'target_square_x', 'target_square_x_low',
           'target_square_y', 'target_square_y_low', 'angle', 'acceleration_x', 'acceleration_y', 'this_object_vel_x', 'this_object_vel_y',
           'this_object_angle', 'this_object_flags_lefted', 'this_object_width', 'this_object_height']
with open(f'{W1}/gsyms.6502', 'w') as f:
    for n in need_g: f.write(f'{n} = &{G[n]:04X}\n')
    for n in need_zp: f.write(f'{n} = &{zp[n]:02X}\n')
    f.write('KB_BUF = &2F50\nKB_PREV = &2F20\nKB_REQ = &2F6B\nE_GEN = &2F7A\n')
    f.write(f'BEDDRAW = {1 if a.draw == "irq" else 0}\n')
    f.write(f'BEDLOOPEND = &{G[a.loopend]:04X}\n' if a.loopend else 'BEDLOOPEND = 0\n')
    f.write(f'BEDPOST = &{S[a.post]:04X}\n' if a.post else 'BEDPOST = 0\n')
    f.write(f'BEDMM = {1 if a.mm else 0}\n')
r = subprocess.run([f'{ROOT}/tools/beebasm', '-i', f'{SRC}/world/bed/driver.6502', '-v'], cwd=ROOT, capture_output=True, text=True)
if r.returncode: print(r.stdout[-3000:], r.stderr[-3000:]); sys.exit(1)
d = subprocess.run([f'{ROOT}/tools/beebasm', '-i', f'{SRC}/world/bed/driver.6502', '-d'], cwd=ROOT, capture_output=True, text=True).stdout
D = {m[0]: int(m[1]) for m in re.findall(r"'(\w+)':(\d+)", d)}
D['bd_cur'] = G['cold_end'] - 17; D['bd_done'] = G['cold_end'] - 16
shutil.move(f'{W1}/DRIVER.bin', f'{O}/DRIVER.bin')
g = bytearray(open(f'{E}/GAME.rom', 'rb').read()); ga = G['game_entry'] - 0x8000
assert g[ga] == 0x4C and g[ga + 1] | g[ga + 2] << 8 == G['min_start'], 'game_entry is not JMP min_start'
g[ga + 1] = D['dr_init'] & 255; g[ga + 2] = D['dr_init'] >> 8
if 'pon_cpx' in G:   # (plot_object leaves by JMP pon_cpx, its one caller's next instruction: an RTS here, as min/edgetest/mkdrv.py)
    b = G['pon_cpx'] - 0x8000; assert g[b] == 0xE0, 'pon_cpx is not CPX #'
    g[b] = 0x60
open(f'{O}/GAME-bed.rom', 'wb').write(g)
drv = open(f'{O}/DRIVER.bin', 'rb').read(); low = bytearray(open(f'{E}/LOWIMG', 'rb').read()); o = D['dr_init'] - G['low_start']
assert D["dr_init"] == G["mm_x"] and D["dr_end_code"] <= G["cold_end"] - 17 and len(drv) == D['dr_end_code'] - D['dr_init'], 'the driver does not fit the memo'
low[o:o + len(drv)] = drv; open(f'{O}/LOWIMG-bed', 'wb').write(low)
for n in ['PF.bin', 'SP.bin', 'LOADER.bin']: shutil.copy(f'{E}/{n}', f'{O}/{n}')
if os.path.exists(f'{E}/AUX.bin'): shutil.copy(f'{E}/AUX.bin', f'{O}/AUX.bin')   # (wa: the fourth bank, the playfield's map lookup)
sneed = ['sp_po', 'plot_sprite', 'sp_field', 'q_all', 'w_x', 'cl_x', 'mv_code', 'fl_seq', 'kp_c', 'kp_n', 'P_VL', 'P_SY', 'sf_step', 'q_puts', 'gfx_view', 'sp_slot',
         'qu_ld', 'qd_ld', 'q_st', 'q_eor', 'q_cd', 'do_the_plotting', 'kp_tbeg', 'sp_hs', 'sp_hp', 'sp_hx'] + [n for n in ('pa_lo',) if n in S]   # (o5: the particles in AUX)
out = {'G': {n: G[n] for n in need_g + ['ld_go', 'ld_start', 'ld_bank']}, 'ZP': {n: zp[n] for n in need_zp}, 'D': D,
       'S': {n: S[n] for n in sneed + ['q_ks', 'q_kp', 'q_ka', 'q_hot', 'q_n', 'q_hc', 'q_ud', 'q_in', 'q_tb', 'q_lb', 'q_cl', 'q_wx', 'q_c0', 'q_odd', 'q_w', 'q_h'] if n in S},
       'PF_X': banks['PF_X'], **({'PF_HOLD': banks['PF_HOLD']} if 'PF_HOLD' in banks else {}), 'ENG_PA0': eng['ENG_PA0'], 'draw': a.draw, 'img': E,
       'md5': {n: md5(f'{E}/{n}') for n in ['GAME.rom', 'PF.bin', 'SP.bin', 'LOWIMG', 'LOADER.bin']},
       'bg8': 'ENG_TAILB' in eng}   # (port section 50: the engine built for the background colour 8, WBG8: the window's bytes are the map's EOR &C0)
json.dump(out, open(f'{O}/syms.json', 'w'), indent=1)
print(f'mkbed: {a.draw} ({O}): driver {D["dr_init"]:#x}-{D["dr_end_code"]:#x} ({D["dr_end_code"] - D["dr_init"]} bytes of {G["cold_end"] - G["mm_x"]}); bd_done {D["bd_done"]:#x}, bd_cur {D["bd_cur"]:#x}; images from {E}')
