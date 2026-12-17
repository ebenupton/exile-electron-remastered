#!/usr/bin/env python3
"""fix92.py ROOT [PARTS]: plan section 92's fidelity fixes (both builds: the Electron's and the oracle's, shared code).

PARTS (default all): frz, oht, nfz, grav, disp
 frz   port_orig_3962_code: the genuine standard Model B bytes (B.MAIN &3985-&3A61), not ExileMC's (11 of 221 differed)
 oht   object_handler_table / _h: the genuine 242 bytes (read as data past object_gravity_flags and by p_explode +20,Y)
 nfz   the gargoyle and sucker tables together, then the genuine bytes their +&80 reads reach (+129..+174)
 grav  ogf_hot (a copy of object_gravity_flags) gone; gravity_flags_hi / _18 computed from object_gravity_flags, whose
       reads past its end (stray types) land on the genuine handler-table bytes
 disp  object_handler_lo/_hi: 256 entries in type order (type + &14 as the original's ADC #&14 wraps), every stray index
       at the port's code for the original's target where one exists (p_sx_ labels), else at an RTS
The genuine bytes are read from B.MAIN (exile_disassembly's reassembly, byte-identical to disc/Exile.ssd's and to the
genuine game's memory at run time in these places).
"""
import re
import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = sys.argv[1]
PARTS = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else {'frz', 'oht', 'nfz', 'grav', 'disp'}
_g = HERE
while not os.path.isdir(os.path.join(_g, 'exile_disassembly')):
    _g = os.path.dirname(_g)
GD = os.path.join(_g, 'exile_disassembly')     # the genuine game: B.MAIN and its listing (tmp/exileb.lst, make)
O = open(GD + '/B.MAIN', 'rb').read()
gb = lambda a, n=1: O[a - 0x100:a - 0x100 + n]
LST = open(GD + '/tmp/exileb.lst').read()
def gaddr(lab):
    return int(re.search(r'\n\.' + lab + r'\n\s+([0-9A-F]{4})', LST).group(1), 16)

P = os.environ.get('FIX92_FILE') or ROOT + '/min/exile.6502'
STDB = bool(os.environ.get('FIX92_FILE'))
src = open(P).read()

def rep(old, new, n=1):
    global src
    c = src.count(old)
    if c != n:
        sys.exit('fix92: %d (not %d) of:\n%s' % (c, n, old[:400]))
    src = src.replace(old, new)

def equbs(bs, per=16, ind='    '):
    return ''.join(ind + 'equb ' + ','.join('$%02X' % b for b in bs[i:i + per]) + '\n' for i in range(0, len(bs), per))

# ---------------------------------------------------------------------------------------------------------------- frz
def frz(text, path):
    lines = text.split('\n')
    st = [i for i, l in enumerate(lines) if l.startswith('.port_orig_3962_code')]
    assert len(st) == 1, path
    i = st[0]
    lines[i + 1] = lines[i + 1].replace("the", "the", 1)
    j = i + 1
    while lines[j].strip().startswith(';'):
        j += 1
    k = j
    while lines[k].strip().lower().startswith('equb'):
        k += 1
    nb = sum(len(l.split('equb', 1)[1].split(';')[0].split(',')) for l in lines[j:k])
    assert nb == 221, (path, nb)
    G = gb(0x3985, 221)
    lines[i + 1:k] = ['                                ; the original\'s code, whose bytes hold its own addresses: these are its',
                      '                                ; bytes, &3985-&3A61 of the standard Model B game (B.MAIN: plan section 92;',
                      '                                ; until then ExileMC\'s, 11 of the 221 different, X = &FE among them)'] + \
        equbs(G, 13).rstrip('\n').split('\n')
    return '\n'.join(lines)

if 'frz' in PARTS:
    src = frz(src, P)

# ---------------------------------------------------------------------------------------------------------------- oht
OHT, OHH = gb(0x3B9, 121), gb(0x432, 121)
if 'oht' in PARTS:
    lines = src.split('\n')
    i0 = lines.index('.object_handler_table')
    i1 = lines.index('.object_handler_table_h')
    j = i1 + 1
    while lines[j].strip().startswith(';') or lines[j].strip().lower().startswith('equb'):
        j += 1
    b0 = [l for l in lines[i0 + 1:i1] if l.strip().lower().startswith('equb')]
    b1 = [l for l in lines[i1 + 1:j] if l.strip().lower().startswith('equb')]
    assert len(b0) == 121 and len(b1) == 121
    lines[i1 + 1:j] = ['    ; (plan section 92) the original\'s bytes: HI(handler - handlers_start) OR the flags.  This port dispatches through',
                       '    ; object_handler_lo/_hi and reads only the flags here (bits 4-7 of 0-&F: BIT background_processing_flag; bits',
                       '    ; 6-7: p_explode\'s AND #$C0); the rest is read as data, past object_gravity_flags (stray types) and by',
                       '    ; p_explode\'s +20,Y (a stray type).  (Before section 92 the Electron build held the flags alone here.)'] + \
        equbs(OHH).rstrip('\n').split('\n')
    lines[i0 + 1:i1] = ['    ; (plan section 92) the original\'s bytes (LO(handler - handlers_start)): never an address in this port; read as',
                        '    ; data past object_gravity_flags by a stray type (and by object_palette_lookup,Y\'s Y to &FF)'] + \
        equbs(OHT).rstrip('\n').split('\n') + \
        ['    ASSERT object_handler_table = object_gravity_flags + 101   ; (section 92: the reads past object_gravity_flags\'s end)']
    src = '\n'.join(lines)
    src = src.replace('IF MIN:handler_address_mask=0:ELSE:handler_address_mask=255:ENDIF   ; (object_handler_table_h: see there)\n', '')
    assert STDB or 'handler_address_mask' not in src
    rep('.object_handler_table_h\n', '.object_handler_table_h\n    ASSERT object_handler_table_h = object_handler_table + 121\n')

# ---------------------------------------------------------------------------------------------------------------- nfz
if 'nfz' in PARTS:
    FG, SG = gaddr('gargoyle_frequency_lookup'), gaddr('sucker_attracted_lookup')
    assert gb(FG, 20) == bytes([0x0F, 7, 7, 7, 3, 0x11, 0x7F, 0x7F, 0x7F, 1, 0xC0, 0x0C, 4, 0xF9, 0x9A, 0x32, 0x19, 0x19, 0x19, 0x32])
    SUCK = gb(SG, 27)
    LIT = gb(FG + 129, 19) + gb(SG + 128, 27)   # gargoyle +129..+147, sucker +128..+154 (here at +148..+174)
    rep(""".gargoyle_y_velocity_lookup
    equb $C0,$0C,$04,$F9,$9A
    equb $32,$19,$19,$19,$32; gargoyle_bullet_lookup                                    ; &32 = plasma, &19 = lightning
""", """.gargoyle_y_velocity_lookup
    equb $C0,$0C,$04,$F9,$9A
    equb $32,$19,$19,$19,$32; gargoyle_bullet_lookup                                    ; &32 = plasma, &19 = lightning
                                ; (plan section 92, elk's NFZ) the readers index with X = the background object's data
                                ; (gargoyle 1, 3, 4; sucker 0-8) and data + &80 while it is marked offscreen: the original
                                ; then reads its code 128-154 bytes past these tables.  Here the sucker's tables follow the
                                ; gargoyle's, and those offsets read p_nfz_lit, the original's bytes (B.MAIN)
.sucker_attracted_lookup
equb $FF,$3E,$11,$55,$10,$FF,$55,$10,$0F ; &3e = door, &10 = pirahna, &55 = coronium, &11 = wasp, &0f = worm, &ff = nothing
.sucker_sucking_distances
    equb $50,$30,$7F,$40,$50,$7F,$7F,$50,$40
.sucker_palettes
    equb $5F,$AC,$BF,$3D,$F9,$58,$A2,$D8,$4B
@@FILLER@@    SKIP gargoyle_frequency_lookup + 129 - P%   ; (no reachable read lands in this gap: rare outlined code above, then zeros)
.p_nfz_lit                      ; the original's bytes at gargoyle_frequency_lookup +129..+147 and sucker_attracted_lookup +128..+154
""" + equbs(LIT) + """.p_gfh4t                        ; (section 92) funny_table_19a7's three bytes at stride 4, for static_object's X = 4 * ((flags >> 4) AND 3)
    equb $01,0,0,0,$0C,0,0,0,$04
    ASSERT gargoyle_x_velocity_lookup = gargoyle_frequency_lookup + 5
    ASSERT gargoyle_y_velocity_lookup = gargoyle_frequency_lookup + 10
    ASSERT sucker_attracted_lookup = gargoyle_frequency_lookup + 20
    ASSERT sucker_sucking_distances = sucker_attracted_lookup + 9
    ASSERT sucker_palettes = sucker_attracted_lookup + 18
    ASSERT p_nfz_lit = gargoyle_frequency_lookup + 129
    ASSERT p_nfz_lit + 19 = sucker_attracted_lookup + 128
""")
    assert SUCK == bytes([0xFF, 0x3E, 0x11, 0x55, 0x10, 0xFF, 0x55, 0x10, 0x0F, 0x50, 0x30, 0x7F, 0x40, 0x50, 0x7F, 0x7F, 0x50, 0x40,
                          0x5F, 0xAC, 0xBF, 0x3D, 0xF9, 0x58, 0xA2, 0xD8, 0x4B])
    rep("""; Area: lowhot
.sucker_attracted_lookup
equb $FF,$3E,$11,$55,$10,$FF,$55,$10,$0F ; &3e = door, &10 = pirahna, &55 = coronium, &11 = wasp, &0f = worm, &ff = nothing
; Area: hot
; Area: lowhot
.sucker_sucking_distances
    equb $50,$30,$7F,$40,$50,$7F,$7F,$50,$40
; Area: hot
; Area: lowhot
.sucker_palettes
    equb $5F,$AC,$BF,$3D,$F9,$58,$A2,$D8,$4B
; Area: hot
""", """; (the sucker's tables: after the gargoyle's, plan section 92)
""")
    # the gargoyle tables' block in one area: lowhot from gargoyle_frequency_lookup on
    rep("""    JMP L353A ; gain_energy_or_flash_if_damaged
.gargoyle_frequency_lookup
""", """    JMP L353A ; gain_energy_or_flash_if_damaged
; Area: lowhot
.gargoyle_frequency_lookup
""")
    # the gap's filler: three rare outlined blocks (each entered by a JMP, left by JMPs), moved here from their places
    fill = ''
    for blk in ('o_b14', 'o_c20a', 'o_c20b'):
        m = re.search(r'\n(\.' + blk + r'\b[^\n]*\nIF MIN\n(?:[^\n]*\n)*?ENDIF\n)', src)
        if STDB and not m: continue
        assert m, blk
        fill += m.group(1)
        src = src[:m.start()] + '\n' + src[m.end():]
    rep('@@FILLER@@', fill)
    rep(""".bullet_particle_colour_table
    equb $02,$04,$08,$08
""", """.bullet_particle_colour_table
    equb $02,$04,$08,$08
    ASSERT handle_crew_member = bullet_particle_colour_table + 4   ; (section 92: type &17 reads +4, the original's JSR there: &20)
""")

# ---------------------------------------------------------------------------------------------------------------- grav
if 'grav' in PARTS:
    rep("""    AND ogf_hot,X
""", """    AND object_gravity_flags,X
""")
    rep("""    LDA ogf_hot,Y                   ; hot-bank copy of object_gravity_flags (no main-RAM read)
    STA number_particles_OR_this_object_gravity_flags
    AND #$7F                        ; offscreen byte = flags with bit 7 clear (what ASL A / ROR with C=0 left); the JSR path ORs its carry in below
    STA this_object_offscreen
    LDX gravity_flags_hi,Y
""", """    LDA object_gravity_flags,Y      ; (section 92: no copies by type, so a stray type reads past it as the original)
    STA number_particles_OR_this_object_gravity_flags
    AND #$7F                        ; offscreen byte = flags with bit 7 clear (what ASL A / ROR with C=0 left); the JSR path ORs its carry in below
    STA this_object_offscreen
    AND #$30                        ; (section 92) X = 4 * ((flags >> 4) AND 3): 0, 4, 8, 12; C = 0 (the bits shifted out are 0)
    LSR A
    LSR A
    TAX
""")
    rep("""    CPX #$02
    BNE L1BDB
""", """    CPX #$08                        ; (section 92: X = 4 * the original's)
    BNE L1BDB
""")
    m = re.search(r'\n\.L1BDB\n', src); assert m
    k0 = src.rfind('CPX #$08', 0, m.start())
    seg = src[k0:m.start() + 1]
    assert seg.count('\n    INX\n') == 2, seg.count('\n    INX\n')
    seg = seg.replace('\n    INX\n', '\n    LDX #$0C                        ; (section 92: X = 4 * 3, for the original\'s INX from 2)\n')
    src = src[:k0] + seg + src[m.start() + 1:]
    rep(""".L1BDB
    LDY L19A6,X ; # actually funny_table_19a7
""", """.L1BDB
    LDY p_gfh4t-4,X                 ; (section 92: funny_table_19a7's bytes at X = 4, 8, 12)
""")
    rep("""    LDA gravity_flags_18,Y              ; (g AND $18 per type, hot-bank table: no main-RAM read, no AND)
""", """    LDA object_gravity_flags,Y          ; (section 92: no copy by type)
    AND #$18
""")
    for lab in ('gravity_flags_hi', 'gravity_flags_18', 'ogf_hot'):
        m = re.search(r'\n\.' + lab + r'\b[^\n]*\n((?:\s+equb[^\n]*\n)+)', src)
        assert m, lab
        src = src[:m.start()] + '\n' + src[m.end():]
        assert not re.search(r'\b' + lab + r'\b', src), lab

# ---------------------------------------------------------------------------------------------------------------- disp
# the stray indices (type + &14 = &79..&FF): the original's target, and the line of this source where its code is
# (checked by hand: the same instruction, and the same code from there to the routine's end; plan section 92)
STRAY = {   # index: (genuine label, instruction text that starts the target in this source, occurrence)
}
if 'disp' in PARTS:
    exec(open(os.path.join(HERE, os.path.basename(__file__).replace('.py', 'disp.py'))).read())

open(P, 'w').write(src)

# ---------------------------------------------------------------------------------------------------------------- the analyser
MC = ROOT + '/min/grind/min_config.py'
if 'disp' in PARTS and os.path.exists(MC) and not STDB:
    t = open(MC).read()
    o1 = "#   hco_typed_jsr                an object's handler by its type: the table from entry &14 on (object_handler_lo+$14,X)"
    n1 = "#   hco_typed_jsr                an object's handler by its type: any entry (the tables are by type since plan section 92)"
    o2 = "PATCHED_TARGETS = {'dispatch_jmp': HANDLERS, 'hco_typed_jsr': HANDLERS[0x14:],"
    n2 = "PATCHED_TARGETS = {'dispatch_jmp': HANDLERS[0xEC:], 'hco_typed_jsr': HANDLERS,"
    assert t.count(o1) == 1 and t.count(o2) == 1
    open(MC, 'w').write(t.replace(o1, n1).replace(o2, n2))
# ---------------------------------------------------------------------------------------------------------------- strict
SP = ROOT + '/min/strict/exile.6502'
if 'frz' in PARTS and os.path.exists(SP) and not STDB:
    t = open(SP).read()
    open(SP, 'w').write(frz(t, SP))
print('fix92: applied', ','.join(sorted(PARTS)), 'to', ROOT)
