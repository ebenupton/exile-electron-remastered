#!/usr/bin/env python3
"""mkdrv.py: build the edge-thrash test's driver and its private copies of the installed images.
In: the installed build (build/min/e: GAME.rom, PF.bin, SP.bin, LOWIMG, LOADER.bin, symbols.txt), build/sp/symbols.txt
(must be SP.bin's: checked by md5), gate/oracle/exile.6502 (zero-page equates).  Out (build/min/edgetest/): gsyms.6502,
DRIVER.bin (at the memo's tables, mm_x: section 38), LOWIMG-et (LOWIMG with the driver in the memo's place), GAME-et.rom (the game bank with two changes: game_entry's JMP min_start -> JMP dr_init, and pon_cpx an RTS), syms.json
(every address the runner and the emulator need).  Nothing installed is written."""
import hashlib, json, os, re, subprocess, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); E = f'{ROOT}/build/min/e'; O = f'{ROOT}/build/min/edgetest'
os.makedirs(O, exist_ok=True)
symf = lambda f: {m[0]: int(m[1]) for m in re.findall(r"'(\w+)':(\d+)", open(f).read())}
G = symf(f'{E}/symbols.txt'); S = symf(f'{ROOT}/build/sp/symbols.txt')
md5 = lambda f: hashlib.md5(open(f, 'rb').read()).hexdigest()
assert md5(f'{E}/SP.bin') == md5(f'{ROOT}/build/sp/SP.bin'), 'build/sp/symbols.txt is not the installed SP.bin\'s'
zp = {}
for l in open(f'{ROOT}/gate/oracle/exile.6502'):
    m = re.match(r'^(\w+)=&([0-9A-Fa-f]+)', l)
    if m: zp[m[1]] = int(m[2], 16)
banks = {m[1]: int(m[2], 16) for m in re.finditer(r'^(\w+) = &(\w+)', open(f'{E}/banks.6502').read(), re.M)}
eng = {m[1]: int(m[2], 16) for m in re.finditer(r'^(\w+) = &(\w+)', open(f'{ROOT}/build/pf/engine.6502').read(), re.M)}
need_g = ['lw_gm', 'cur_bank', 'lw_pf', 'lw_b30', 'lw_irq', 'lw_iq', 'gf_up', 'pq_init', 'p_es_forget', 'object_stack_flags', 'gfx_sync', 'vw_make', 'vm_ec',
          'plot_object', 'pq_push', 'game_entry', 'min_start', 'pf_start', 'sprite_width_lookup', 'sprite_height_lookup', 'gs_jump',
          'p_es_st', 'gf_jumps', 'gf_loops', 'particle_tables', 'mm_x', 'cold_end', 'low_start']
need_zp = ['current_object', 'skip_sprite_calculation_flags', 'this_object_flags', 'this_object_flags_old', 'this_object_flipping_flags',
           'this_object_flipping_flags_old', 'this_object_x', 'this_object_x_old', 'this_object_x_low', 'this_object_x_low_old', 'this_object_y',
           'this_object_y_old', 'this_object_y_low', 'this_object_y_low_old', 'this_object_sprite', 'this_object_sprite_old', 'this_object_palette',
           'this_object_palette_old', 'this_object_timer', 'this_object_timer_old', 'target_square_x', 'target_square_x_low',
           'target_square_y', 'target_square_y_low', 'angle', 'acceleration_x', 'acceleration_y', 'this_object_vel_x', 'this_object_vel_y',
           'this_object_angle', 'this_object_flags_lefted', 'this_object_width', 'this_object_height']
with open(f'{O}/gsyms.6502', 'w') as f:
    for n in need_g: f.write(f'{n} = &{G[n]:04X}\n')
    for n in need_zp: f.write(f'{n} = &{zp[n]:02X}\n')
    f.write('KB_BUF = &2F50\nKB_PREV = &2F20\nKB_REQ = &2F6B\nE_GEN = &2F7A\n')
ASM = subprocess.run(['sh', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'beebasm-path.sh')], capture_output=True, text=True, check=True).stdout.strip()
r = subprocess.run([ASM, '-i', f'{ROOT}/gate/edgetest/driver.6502', '-v'], cwd=ROOT, capture_output=True, text=True)
if r.returncode: print(r.stdout[-3000:], r.stderr[-3000:]); sys.exit(1)
d = subprocess.run([ASM, '-i', f'{ROOT}/gate/edgetest/driver.6502', '-d'], cwd=ROOT, capture_output=True, text=True).stdout
D = {m[0]: int(m[1]) for m in re.findall(r"'(\w+)':(\d+)", d)}
# the game bank's private copy: game_entry's JMP min_start -> JMP dr_init
g = bytearray(open(f'{E}/GAME.rom', 'rb').read()); a = G['game_entry'] - 0x8000
assert g[a] == 0x4C and g[a + 1] | g[a + 2] << 8 == G['min_start'], 'game_entry is not JMP min_start'
g[a + 1] = D['dr_init'] & 255; g[a + 2] = D['dr_init'] >> 8
# (section 27, worklist item 33: plot_object is entered by JMP from its one caller and leaves by JMP pon_cpx, the caller's next
# instruction.  The driver calls it by JSR: in the private copy pon_cpx is an RTS, so every way out of it returns to the driver)
if 'pon_cpx' in G:
    b = G['pon_cpx'] - 0x8000; assert g[b] == 0xE0, 'pon_cpx is not CPX #'
    g[b] = 0x60
open(f'{O}/GAME-et.rom', 'wb').write(g)
# (section 38) the driver in the memo's tables: the private LOWIMG (low_start on, as the loader copies it down)
drv = open(f'{O}/DRIVER.bin', 'rb').read(); low = bytearray(open(f'{E}/LOWIMG', 'rb').read()); o = D['dr_init'] - G['low_start']
assert D['dr_init'] == G['mm_x'] and D['dr_end_code'] <= G['cold_end'] and len(drv) == D['dr_end_code'] - D['dr_init'], 'the driver does not fit the memo'
low[o:o + len(drv)] = drv; open(f'{O}/LOWIMG-et', 'wb').write(low)
out = {'G': {n: G[n] for n in need_g + ['ld_go', 'ld_start', 'ld_bank']}, 'ZP': {n: zp[n] for n in need_zp}, 'D': D,
       'S': {n: S.get(n, 0xBFF0) for n in ['sr_u', 'lq_r', 'lq_h', 'spr_po', 'plot_sprite', 'ir_s', 'sp_field', 'q_all', 'w_x', 'cl_x', 'mv_code', 'fl_seq', 'kp_c', 'kp_n', 'pa_lo', 'P_VL', 'P_SY', 'sf_step',
                               'q_puts', 'gfx_view', 'sp_slot', 'qu_ld', 'qd_ld', 'q_st', 'q_eor', 'q_cd', 'do_the_plotting', 'kp_tbeg', 'sp_hs', 'sp_hp', 'sp_hx']
             + [n for n in ['q_ks', 'q_kp', 'q_ka', 'q_hot', 'q_n', 'q_hc', 'q_ud', 'q_in', 'q_tb', 'q_lb', 'q_cl', 'q_wx', 'q_c0', 'q_odd', 'q_w', 'q_h']] if n in S},
       'PF_X': banks['PF_X'], 'ENG_PA0': eng['ENG_PA0'],
       'md5': {n: md5(f'{E}/{n}') for n in ['GAME.rom', 'PF.bin', 'SP.bin', 'LOWIMG', 'LOADER.bin']}}
json.dump(out, open(f'{O}/syms.json', 'w'), indent=1)
print('driver', hex(D['dr_init']), '-', hex(D['dr_end_code']), '; game entry ->', hex(D['dr_init']))
