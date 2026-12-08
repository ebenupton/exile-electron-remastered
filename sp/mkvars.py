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
q_b 4       four bits), its rows
q_w 1
q_h 1
q_t 2       (scratch)
q_ud 1      below the phase, the phase; 1: every line is in rows that every class holds
q_odd 1     the image's alignment (&10: odd); the image's byte column for the rectangle's first; byte columns to go; the
q_c0 1      sheet's byte column
q_m 1       a cell's lines less one
d_w 1       (clip) the whole image's width, height, first pixel, first row (dp_new); a teleporting object's, as its resize
d_h 1       leaves them (d_t*)
d_a 1
d_b 1
d_tw 1
d_th 1
d_ta 1
d_tb 1
ev_g 1      (clip) E_GEN when plot_object last worked out the views (sp/po.6502 e_view)
q_pal 4     (ct_get: colours of the palette)
ct_n 1      colour tables: the next to be made anew
p_hold 1    (always 0: sp_draw no longer holds the particles' slots off; their unit still tests it)
kp_n 1      the last particle (&FF: none)
kp_left 1   the particles of this pass still to step (the next: kp_left - 1)
kp_seen 1   the game's loop count at the last pass's start
kp_wl 2     the waterline (the game's units), as that pass found it
cl_pa 2     the clip's first cell (sp_field: kp_clpa); its low byte / 8; cl_x - 1; 4 x cl_r (the step's forms)
cl_c 1
cl_xm 1
cl_r4 1
cr_n 1      particles still to make of the request opened
cr_ph 1     1: the request at the tail is half opened
cr_ty 1     its kind, the kind's flags
cr_fl 1
cr_p 4      where: x low, y low, x, y
cr_vx 1     how fast, from the angle
cr_vy 1
cr_ovx 1    the object's own velocity, for the kinds that take it
cr_ovy 1
cr_mx 1     (the opening's scratch)
cr_my 1
cr_s 1
cr_d 1
cr_an 1
cr_t 1
cr_m 1
cr_m2 1
cr_w 1
sl_n 1      (pt) the long slot's units still to run
cr_rng 4    the particles' own random numbers (pt: not 0 at the start: sp/sp.6502's kp_c gives them)
st_ty 1     (the step's scratch)
st_col 1
st_e 1
st_al 1
st_b 1
kb_p 1      (slot 7's keyboard way, kp_kbd: scratch)
eb_s 1      (sp_eb, sp/po.6502: the dry plot's sum)
q_wr 1      (s48: sp/dx.6502's single variables, here from its area) the queue: the foreground's end, the executor's
q_rd 1
W_own 1   the slot the foreground owns (&FF: none)
W_w 1       (ret) not 0: a slot dirty, work for the tail (the foreground sets it, the tail clears it when none is)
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
x_kd 1
x_hot 1     (x_span's own)
x_ud 1
x_l0 1
x_cb 2
x_cnt 1
x_r 1
x_nc 1
x_cp 2
x_h 1
x_k 1
x_ka 1
x_m 1
x_a 2
x_n8 1
x_cc 1
x_kw 1
x_cw 2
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
kj_u 1      (fj) the job's way up: &FF upright, 0 up-down (sp/part.6502 kj_go)
jq_g0 1     (fj) jq_g as the tail began (sp/dx.6502 xe_run)
jd_t 1      (fj) jd_rec's scratch
jw_n 1      (fj) the tails running that left an op for the jobs' room; jw_f: this one did
jw_f 1
q_puts =q_t   (s48: no longer counted; the name for the harnesses)
gf_g =ev_g   (clip: gone; the name for the harnesses)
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
free = [[KP_C + 8 * g + 3, 5] for g in range(32)]        # (each gap: its next free address, bytes left)
out = ['\\ generated by sp/mkvars.py: the single variables, in the gaps of kp_c (eight bytes a particle, three used)', f'KP_C = &{KP_C:04X}']
n = 0; at = {}; alias = []
for l in V.strip().split('\n'):
    name, size, *c = l.split(None, 2)
    if size.startswith('='): alias.append((name, size[1:], c)); continue      # (NAME =OTHER: the same byte as OTHER)
    size = int(size)
    g = next(g for g in free if g[1] >= size); at[name] = g[0]
    out.append(f'{name} = &{g[0]:04X}'.ljust(24) + ('\\ ' + c[0].strip() if c else '')); g[0] += size; g[1] -= size; n += size
for name, other, c in alias: out.append(f'{name} = &{at[other]:04X}'.ljust(24) + f'\\ (= {other}) ' + (c[0].strip() if c else ''))
os.makedirs(f'{here}/../build/sp', exist_ok=True)
open(f'{here}/../build/sp/vars.6502', 'w').write('\n'.join(out) + '\n')
print(f'mkvars: {n} bytes of variables in the gaps ({sum(g[1] for g in free)} left)')
