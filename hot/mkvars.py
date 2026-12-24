#!/usr/bin/env python3
"""mkvars.py: build/sp/vars.6502: the sprite bank's single variables (one to five bytes each, none indexed across
its own length), given addresses in the gaps of the particles' kept-pixel table (kp_c, at &8100: eight bytes a
particle, the first three used).  They start as 0 (the table is SKIPped); what must not be 0 is set by sp_init."""
import os, sys, re
here = os.path.dirname(os.path.abspath(__file__)); KP_C = 0x8100
V = """
fl_seq 1    counts sp_fields
cl_x 1      where sprites and particles may be drawn: byte columns from cl_x (low byte), cl_w of them (what the old
cl_w 1      window and the new both hold, while a step has not shown); cell rows from cl_r (low byte), cl_n of them
cl_r 1      (every row the next window touches)
cl_n 1
cl_rn 1     the window's top line's cell row (w_y / 8, low byte), kept by sf_step and sp_init (section 29)
mv_code 1   the window has stepped, and the step has not yet been shown
iq_x 1      (sp_field's moves)
iq_y 1
q_ks 1      the image last found: sprite, palette, across (0, 1)
q_kp 1
q_ka 1
q_kz 1      (s48: q_locate's key: the sprite + &80 across)
q_hot 1     ... a hot image (1) or the sheet's (0); its rectangle at each pixel alignment; its width (pixels less one, top
q_b 2       four bits), its rows
q_w 1
q_h 1
q_t 2       (scratch)
q_ud 1      below the phase, the phase; 1: every line is in rows that every class holds
q_odd 1     the image's alignment (&10: odd); the image's byte column for the rectangle's first; byte columns to go; the
q_c0 1      sheet's byte column
q_m 1       a cell's lines less one
bf_i 1      (E42, hot/bf.6502) the buffer last filled; scratch: a count, the image's across + alignment
bf_c 1
bf_t 1
bf_g 1      (E43) &80, &84 a large image; a page no job may be reading (a large image's fill), or 0
bf_pg 1
bf_m 1
bf_r 1
bf_y 1
ln_l 1      (E49, hot/ln.6502) the cell row's end, in the image's lines; a line kept
ln_y 1
ln_s 1      its first line drawn
ln_pg 1     (E74) the page the blocks' image is in (0: none yet); what the JMP stands on
ln_jl 1
ln_jh 1
ln_j 1      the block a JMP stands in
ct_n 1      colour tables: the next to be made anew
sl_n 1      (pt) the long slot's units still to run
lq_r 1      (rq) ... with images queued: its quanta of 20 cycles left (hot/part.6502 sr_1): low, high
lq_h 1
kb_p 1      (slot 7's keyboard way, kp_kbd: scratch)
q_wr 1      (s48: hot/dx.6502's single variables, here from its area) the queue: the foreground's end, the executor's
q_rd 1
W_own 1   the slot the foreground owns (&FF: none)
W_w @&2F01  (T1: main memory, so that the stub can test it) (ret) not 0: a slot dirty, work for the tail (the foreground sets it, the tail clears it when none is)
q_ri 1      (the set-up's) the pending record's entry
q_ctv 1     (the sheet's colour table, as ct_get finds it)
cu_n 1      (ct_get's tries)
xe_k 1      the executor's: the slot in hand, its drawn entry, the image's entry
xe_d 1
xe_i 1
xe_t 2
x_ol 1      the origin of x_l0 (13 bits)
x_oh 1
x_lb1 1     the classes' bounds now and before the step
x_ph1 1
x_lb2 1
x_ph2 1
x_as 1      the rows every class holds both before and after
x_ae 1
x_cbb 2     cl_x's byte in the window's first cell row
x_sk 1      the image's columns before cl_x
x_wc 1      its first drawn column, from cl_x
x_tbx 1     (xe_cut's)
x_te 1
x_r0x 1
x_nx 1
x_clw 1
xn_t 2      (E72) the two squares' first lines and ends, what both hold; the square
xn_b 2
xn_ls 1
xn_le 1
xn_y 1
x_vf 1      (E73) a pair's visible lines first: 1, then 2: the hidden ones; 0: an image whole
x_v0 1      the window's first line, its end
x_v1 1
x_vc 1      bit 7: the image was cut
x_kd @&0122
x_hot 1     (x_span's own)
x_ud 1      (T2: the span's variables the hot path uses are the bank's again, 2 MHz; a sheet span's are staged: xm_*)
x_l0 1
x_cb 2
x_cnt 1
x_r 1
x_nc 1
x_cp 2
x_h @&0121
x_k @&0120
x_ka 1
x_m 1
x_a 2
xz_a @&0118 (T2: main memory, the stack page's foot: what AUX's sheet loop reads, staged by xs_stg for a sheet span)
xz_cnt @&011A
xz_r @&011B
xz_ud @&011C
xz_cp @&011D
xz_nc @&011F
x_n8 1
x_q 1       (rq, sj_put) the cost of what is to be queued (0: to be looked at again); the cell rows to draw first (0: none is queued)
x_kr 1
q_rm 1      (rq) the queue's room not yet promised to the op whose bound is worked out (xr_ci)
x_ct @&0123  (o5) the sheet record's colour table (main memory: AUX's sheet loop reads it)
D_ln 1      (s47) the drawn list's length; the L job
xl_f 1
xl_m 1
xl_cd 1
xl_c 1
xl_k1 1
xl_s1 1
xl_k2 1
xl_s2 1
xl_w1 1
xl_w2 1
xl_px 1
xl_i 1
xl_hn 1
q_puts =q_t   (s48: no longer counted; the name for the harnesses)
q_cl =q_t   (s48: gone; the name for the harnesses)
q_lb =q_t   (s48: gone; the name for the harnesses)
q_in =q_t   (s48: gone; the name for the harnesses)
q_tb =q_t   (s48: gone; the name for the harnesses)
q_hc =q_t   (s48: gone; the name for the harnesses)
q_n =q_t   (s48: gone; the name for the harnesses)
q_cb =q_t   (s48: gone; the name for the harnesses)
q_cnt =q_t   (s48: gone; the name for the harnesses)
q_cp =q_t   (s48: gone; the name for the harnesses)
q_k =q_t   (s48: gone; the name for the harnesses)
q_l0 =q_t   (s48: gone; the name for the harnesses)
q_nc =q_t   (s48: gone; the name for the harnesses)
q_r =q_t   (s48: gone; the name for the harnesses)
fc_r =q_t   (s48: gone; the name for the harnesses)
fc_n =q_t   (s48: gone; the name for the harnesses)
"""
if len(sys.argv) > 1 and sys.argv[1] == 'merge':       # (after the assembly: the variables into its symbols file, for the harnesses)
    f = f'{here}/../build/sp/symbols.txt'; t = open(f).read().rstrip(); assert t.endswith('}]')
    v = ','.join(f"'{m.group(1)}':{int(m.group(2), 16)}L" for m in re.finditer(r'^(\w+) = &(\w+)', open(f'{here}/../build/sp/vars.6502').read(), re.M))
    open(f, 'w').write(t[:-2] + ',' + v + '}]\n'); sys.exit(0)
free = [[KP_C, 256]]        # (pa: one after another from &8100: the kept pixels, whose gaps they were in, are AUX's)
out = ['\\ generated by hot/mkvars.py: the single variables, in the gaps of kp_c (eight bytes a particle, three used)', f'KP_C = &{KP_C:04X}']
n = 0; at = {}; alias = []
for l in V.strip().split('\n'):
    name, size, *c = l.split(None, 2)
    if size.startswith('='): alias.append((name, size[1:], c)); continue      # (NAME =OTHER: the same byte as OTHER)
    if size.startswith('@'): out.append(f'{name} = {size[1:]}'.ljust(24) + ('\\ (o5: main memory, shared with AUX) ' + c[0].strip() if c else '')); continue
    size = int(size)
    g = next(g for g in free if g[1] >= size); at[name] = g[0]
    out.append(f'{name} = &{g[0]:04X}'.ljust(24) + ('\\ ' + c[0].strip() if c else '')); g[0] += size; g[1] -= size; n += size
for name, other, c in alias: out.append(f'{name} = &{at[other]:04X}'.ljust(24) + f'\\ (= {other}) ' + (c[0].strip() if c else ''))
os.makedirs(f'{here}/../build/sp', exist_ok=True)
out.append(f'VARS_END = &{free[0][0]:04X}')
open(f'{here}/../build/sp/vars.6502', 'w').write('\n'.join(out) + '\n')
print(f'mkvars: {n} bytes of variables from &{KP_C:04X}')
