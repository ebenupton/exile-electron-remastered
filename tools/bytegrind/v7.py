import sys
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
p=ROOT + '/game/exile.6502'; s=open(p,encoding='latin-1').read(); which=sys.argv[1]
def rep(a,b):
    global s
    assert s.count(a)==1,a[:40]; s=s.replace(a,b)
if 'r' in which: rep("""    equb $00,$00,$00,$00,$00,$00,$00,$00,$4C
    equb                                     $DF
    equb                                         $14 ; + &79 # (unused)
""","")
if 's' in which: rep("    STA particle_colour_table+particles_icer ; set the particle colour to match bullet\n","")
if 'c' in which:
    rep(""".allow_screen_redrawing
    equb $FF                    ; apparently constant
""","")
    rep(""".scroll_screen_address_offsets
    equb $00,$1E,$1C,$1A
""","")
if 'p' in which:
    rep("""    LSR wall_collision_top_or_bottom    ; (the ROR with C = 0)
    JMP cwld_join
""","""    LSR wall_collision_top_or_bottom    ; (the ROR with C = 0)
    BPL cwld_join               ; (BY: always: the LSR leaves N = 0)
""")
    rep("""    BCC p_lg_cwo_cnt
    JMP p_lg_cwo_next
""","""    BCC p_lg_cwo_cnt
    BCS p_lg_cwo_next           ; (BY: always)
""")
open(p,'w',encoding='latin-1').write(s)
