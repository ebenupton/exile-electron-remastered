# disp92.py: exec'd by fix92.py (globals: src, rep, gb, O, LST, HERE).  The handler dispatch for every index.
#
# The original: handle_current_object(A = index) with index = type + &14 (ADC #&14: it wraps), jumps to
# handlers_start + LO + 256 * (HI AND &3F), LO/HI read from object_handler_table(_h) + index, whatever is there: past
# the 121 entries (indices &79-&FF, types &65-&EB) the bytes after the tables.  Here object_handler_lo/_hi are indexed
# by the type (256 entries: entry t is index (t + &14) AND &FF's handler); handle_current_object's indices 0-&13
# (background objects, explosions) are types &EC-&FF's entries (+&EC).  A stray index goes to this source's copy of the
# original's target instruction (a p_sx_XXXX label, XXXX the original's address) where the original lands on one of
# its instructions in code this source carries; else (data, screen memory, the middle of an instruction, or code this
# port rewrote) to p_stray_rts: there is no equivalent to run.
import re as _re

_ins, _seq, _cur = {}, {}, None
for _l in LST.split('\n'):
    _m = _re.match(r'^\.([A-Za-z_0-9]+)$', _l)
    if _m:
        _cur = _m.group(1); _seq.setdefault(_cur, []); continue
    _mm = _re.match(r'^\s+([0-9A-F]{4})\s+((?:[0-9A-F]{2} ?)+)\s*(.*)$', _l)
    if _mm:
        _a = int(_mm.group(1), 16); _ins[_a] = (_cur, _mm.group(3).strip())
        if _cur: _seq[_cur].append((_a, _mm.group(3).strip()))

def _mn(s):
    s = s.split(';')[0].strip()
    return s.split()[0].upper() if s else ''

# targets whose code this port rewrote, found by hand (genuine address -> [(anchor label, text of the line)...]; both
# IF branches where the code is in one): the same instruction and the same code from there to the routine's way out
_HAND = {
    0x46E9: [('create_bullet_particle_trail', 'JMP add_particle')],              # (the colour read rewritten above it)
    0x4E23: [('o_b14', 'CMP #$50'), ('L4E0B', 'CMP #$50')],                      # (MIN: outlined to o_b14)
    0x4328: [('o_c20a', 'JSR is_it_supporting_anything_collidable'), ('handle_cannonball', 'JSR is_it_supporting_anything_collidable')],
}
# targets with no equivalent: &4CCB (L4CA8+35: the door's stack use, here self-modified code), &604C (L603B: screen
# memory at run time in the original)
_NONE = {0x4CCB, 0x604C}

_lines = src.split('\n')
_ins_at = {}     # line index -> label to insert before it
_target = {}     # index -> label
_report = []
for _X in range(0x79, 0x100):
    _t = (0x3E1B + gb(0x3B9 + _X)[0] + ((gb(0x432 + _X)[0] & 0x3F) << 8)) & 0xFFFF
    _lab = 'p_sx_%04X' % _t
    if _t in _NONE or _t not in _ins or not _ins[_t][1] or _t >= 0x5000:
        _target[_X] = 'p_stray_rts'; _report.append((_X, _t, 'none')); continue
    if _t in _HAND:
        for _anc, _txt in _HAND[_t]:
            _i = [k for k, l in enumerate(_lines) if _re.match(r'^\.' + _anc + r'(\s|;|$)', l)]
            if not _i and STDB: continue
            assert len(_i) == 1, _anc
            _k = _i[0] + 1
            while _lines[_k].split(';')[0].strip() != _txt:
                _k += 1
                assert _k - _i[0] < 40, (_anc, _txt)
            _ins_at[_k] = _lab
        _target[_X] = _lab; _report.append((_X, _t, 'hand')); continue
    _name = _ins[_t][0]
    _k0 = [a for a, _ in _seq[_name]].index(_t)
    _li = [k for k, l in enumerate(_lines) if _re.match(r'^\.' + _name + r'(\s|;|$)', l)]
    assert len(_li) == 1, _name
    _i, _n = _li[0] + 1, 0
    while True:
        _s = _lines[_i].split(';')[0].strip()
        assert not _re.match(r'^(IF|ELSE|ENDIF)\b', _s), ('conditional before the target', _name, hex(_t))
        if _s and not _s.startswith('.') and not _s.lower().startswith('equb'):
            if _n == _k0: break
            _n += 1
        elif _s.lower().startswith('equb'):
            _n += len(_s[4:].split(','))
            assert _n <= _k0, ('target in data', _name)
        _i += 1
    # the same instructions from the target to the routine's next label (mnemonic and operand's label name)
    assert _mn(_lines[_i]) == _seq[_name][_k0][1].split()[0], (_name, hex(_t), _lines[_i])
    _ins_at[_i] = _lab
    _target[_X] = _lab; _report.append((_X, _t, _name))

for _k in sorted(_ins_at, reverse=True):
    if not _lines[_k - 1].startswith('.' + _ins_at[_k]):
        _lines.insert(_k, '.%s                    ; (section 92: a stray object type\'s handler index lands here, as in the original)' % _ins_at[_k])
src = '\n'.join(_lines)

# p_stray_rts: the RTS at L4166 (shared code)
rep(""".L4166
    RTS
""", """.L4166
.p_stray_rts                    ; (section 92: a stray type's handler index whose original target has no equivalent here)
    RTS
""")

# the tables, in type order
def _entries(label, fn):
    m = _re.search(r'\n\.' + label + r'\n((?:\s+equb ' + fn + r'\([^\n]*\n)+)', src)
    assert m, label
    ent = _re.findall(r'equb ' + fn + r'\((\w+)\)', m.group(1))
    assert len(ent) == 121, (label, len(ent))
    return m, ent
_mh, _hi = _entries('object_handler_hi', 'HI')
_ml, _lo = _entries('object_handler_lo', 'LO')
assert _hi == _lo
_typed = []
for _t in range(256):
    _x = (_t + 0x14) & 0xFF
    _typed.append(_lo[_x] if _x < 121 else _target[_x])
_hdr = '    ; (section 92) by type: entry t is handler index (t + &14) AND &FF\'s (types &EC-&FF: indices 0-&13)\n'
src = src[:_mh.start()] + '\n.object_handler_hi\n' + _hdr + ''.join('    equb HI(%s)\n' % e for e in _typed) + src[_mh.end():]
_ml, _ = _entries('object_handler_lo', 'LO') if False else (None, None)
_m = _re.search(r'\n\.object_handler_lo\n((?:\s+equb LO\([^\n]*\n)+)', src)
src = src[:_m.start()] + '\n.object_handler_lo\n' + _hdr + ''.join('    equb LO(%s)\n' % e for e in _typed) + src[_m.end():]

rep("""    LDA object_handler_lo,X     ; Port: the handler's address""", """    LDA object_handler_lo+$EC,X ; (section 92: the tables are by type; index X < &14 is type X + &EC's) Port: the handler's address""")
rep("""    LDA object_handler_hi,X     ; hot-bank table""", """    LDA object_handler_hi+$EC,X ; hot-bank table""")
rep("""    LDY object_handler_lo+$14,X """, """    LDY object_handler_lo,X     """)
rep("""    LDY object_handler_hi+$14,X
""", """    LDY object_handler_hi,X     ; (section 92: by type, all 256)
""")

_STRAY_REPORT = _report
