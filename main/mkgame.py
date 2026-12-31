#!/usr/bin/env python3
"""mkgame.py BUILD: the game bank's image as it is loaded: BUILD/GAME.bin padded to 16K, with the game's first
state (main/init.bin, from the oracle: gate/h/initstate.mjs) over its state block (background_strip_cache_sprite
to sprite_and, which the original's loader and intro leave decrypted) -> BUILD/GAME.rom; and BUILD/ZP.bin, the first
zero page (&00-&DF)."""
import re, sys, os
B = sys.argv[1]
sym = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(B + '/symbols.txt').read())}
g = bytearray(open(B + '/GAME.bin', 'rb').read()); glen = len(g)
g += bytes(0x4000 - len(g))
th = open(B + '/THUNKS.bin', 'rb').read(); T0 = 0x4000 - len(th)      # the foreground's thunks (common/ipc.6502): the same bytes at the top of all three banks
assert glen <= T0, 'the game runs into the thunks'
for n in ('PF.bin', 'SP.bin'): assert open(B + '/' + n, 'rb').read()[T0:] == th, n + ': its thunks are not the game bank\'s'
g[T0:] = th
# (AF) the tile bank's part of the display-end stub (main/lwaft.6502, assembled with main memory): laid into PF.bin at PF_AFT, which must be free there
_aft = open(B + '/PFAFT.bin', 'rb').read(); _pa = int(re.search(r'^PF_AFT\s*=\s*&(\w+)', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'ipc.6502')).read(), re.M).group(1), 16) - 0x8000
_pf = bytearray(open(B + '/PF.bin', 'rb').read()); assert not any(_pf[_pa:_pa + 0x93]) or bytes(_pf[_pa:_pa + len(_aft)]) == _aft, 'PF.bin is not free at PF_AFT'
_pf[_pa:_pa + len(_aft)] = _aft; open(B + '/PF.bin', 'wb').write(_pf)
init = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'init.bin'), 'rb').read(); assert len(init) == 0xE0 + 0x383
a = sym['background_strip_cache_sprite'] - 0x8000; assert sym['sprite_and'] + 1 - sym['background_strip_cache_sprite'] == 0x383
g[a:a + 0x383] = init[0xE0:]
open(B + '/GAME.rom', 'wb').write(g); open(B + '/ZP.bin', 'wb').write(init[:0xE0])
# LOW: low and cold (from &0400), then the first zero page: what the loader's last file is
low = open(B + '/LOW.bin', 'rb').read(); assert len(low) == sym['cold_end'] - sym['low_start']
snd = b''                       # (sfx: the sound driver, page 2 and page 1: copied down by ld_go; a layout without it, min/strict's, has none)
if 'snd_a_start' in sym:
    snd = open(B + '/SND.bin', 'rb').read() + open(B + '/SND1.bin', 'rb').read()
    assert len(snd) == sym['snd_a_end'] - sym['snd_a_start'] + sym['snd_b_end'] - sym['snd_b_start']
snd += open(B + '/P3.bin', 'rb').read()      # (E86: page 3's)
snd += open(B + '/START.bin', 'rb').read()   # (E92: min_start, run where it lies)
open(B + '/LOWIMG', 'wb').write(low + init[:0xE0] + snd)
# the disc: !BOOT, EXILE (the loader), PF, SP, GAME, LOW
# (wa: the disc carries AUX, the fourth bank, too)
def ssd(files, title='EXILE'):
    sectors = 800; img = bytearray(sectors * 256); sec = 2; placed = []
    for name, body, load, exe in files:
        img[sec * 256: sec * 256 + len(body)] = body; placed.append((name, body, load, exe, sec)); sec += (len(body) + 255) // 256
    assert sec <= sectors
    t = title.ljust(12)[:12].encode(); img[0:8] = t[:8]; img[256:260] = t[8:12]
    img[256 + 5] = len(placed) * 8; img[256 + 6] = (3 << 4) | ((sectors >> 8) & 3); img[256 + 7] = sectors & 255
    for i, (name, body, load, exe, start) in enumerate(sorted(placed, key=lambda p: -p[4])):
        e = 8 + 8 * i; img[e:e + 7] = name.ljust(7).encode(); img[e + 7] = ord('$'); ln = len(body)
        img[256 + e:256 + e + 6] = bytes([load & 255, load >> 8 & 255, exe & 255, exe >> 8 & 255, ln & 255, ln >> 8 & 255])
        img[256 + e + 6] = ((start >> 8) & 3) | (3 << 2) | (((ln >> 16) & 3) << 4) | (3 << 6); img[256 + e + 7] = start & 255
    return bytes(img)
ld = open(B + '/LOADER.bin', 'rb').read(); LO, BUF = sym['ld_start'], 0x1D00
if 'bt_start' in sym:                       # (ui, section 52: EXILE the loader's first stage, GO its second, from the Supervisor)
    files = [('!BOOT', b'*RUN EXILE\r', 0, 0), ('EXILE', open(B + '/BOOT.bin', 'rb').read(), sym['bt_start'], sym['bt_start']), ('GO', ld, LO, sym['ld_run'])]
else:
    files = [('!BOOT', b'*RUN EXILE\r', 0, 0), ('EXILE', ld, LO, LO)]
# (ui, section 52: the title and the Supervisor, and the disc's AUX with the AUX bank's share: main/ui.6502)
if 'super_start' in sym:
    files += [('SUPER', open(B + '/SUPER.bin', 'rb').read(), sym['super_start'], sym['super_start']),
              ('TITLE', open('main/ui/title.bin', 'rb').read(), 0x5800, 0x5800)]
files += [('PF', open(B + '/PF.bin', 'rb').read(), BUF, BUF), ('SP', open(B + '/SP.bin', 'rb').read(), BUF, BUF), ('GAME', bytes(g), BUF, BUF),
          ('LOW', low + init[:0xE0] + snd, BUF, BUF)]
if os.path.exists(B + '/AUX.bin'):          # (wa: the fourth bank; a layout without it, min/strict's, has none)
    aux = bytearray(open(B + '/AUX.bin', 'rb').read()); aux += bytes(0x4000 - len(aux))
    if 'super_start' in sym:
        sym.update({m.group(1): int(m.group(2), 16) for m in re.finditer(r'^(AUX_\w+)\s*=\s*&([0-9A-F]+)', open('main/ui.6502').read(), re.M)})   # (its constants)
        ui = open(B + '/AUXUI.bin', 'rb').read(); a = sym['AUX_CTL'] - 0x8000
        assert not any(aux[a:a + len(ui)]) and not any(aux[sym['AUX_P'] - 0x8000:0x3900]) and not any(aux[0x3A00:0x3EE0]), 'AUX: the ui area is not free'   # (o5: &B900-&B9FF and &BEE0-&BF12 the sprite bank's, spr/ax.6502)
        aux[a:a + len(ui)] = ui
        for q in (sym['AUX_P'], sym['AUX_D']):  # the default position: the block, and zero page at +&400
            aux[q - 0x8000:q - 0x8000 + 0x383] = init[0xE0:]; aux[q - 0x8000 + 0x400:q - 0x8000 + 0x4E0] = init[:0xE0]
        open(B + '/AUXD.bin', 'wb').write(aux)
    if 'sk3_lo' in sym:                     # (TK: the sound tick's items, spr/sndk.6502: pieces 1 and 2 are in AUXUI.bin; piece 3 after the thunks; all three into AUX.bin
        ax0 = bytearray(open(B + '/AUX.bin', 'rb').read()); ax0 += bytes(0x4000 - len(ax0)); ui = open(B + '/AUXUI.bin', 'rb').read(); u0 = 0xB000   # too, which the harnesses load)
        for lo, data in ((sym['sk1_lo'], ui[sym['sk1_lo'] - u0:sym['sk1_hi'] - u0]), (sym['sk2_lo'], ui[sym['sk2_lo'] - u0:sym['sk2_hi'] - u0]), (sym['sk3_lo'], open(B + '/SK3.bin', 'rb').read()), (sym['sk4_lo'], open(B + '/SK4.bin', 'rb').read())):
            for im in (ax0, aux):
                assert bytes(im[lo - 0x8000:lo - 0x8000 + len(data)]) in (bytes(len(data)), bytes(data)), 'AUX at &%04X is not free for the sound items' % lo
                im[lo - 0x8000:lo - 0x8000 + len(data)] = data
        open(B + '/AUX.bin', 'wb').write(ax0)
        if 'super_start' in sym: open(B + '/AUXD.bin', 'wb').write(aux)
    files += [('AUX', bytes(aux), BUF, BUF)]
    if any(aux[0x0A67:0x1800]): files += [('AUXC', bytes(aux[0x0A00:0x3000]), BUF, BUF)]   # (o5: AUX's cold area, which ld_run loads again after SVA: main/loader.6502; pa: and the particles, &9800-&AFFF)
if os.path.exists(B + '/SV.bin'):          # (sv, plan section 56: the Supervisor's F1, F2, F6 overlay, at the disc's end: SV run at &1D00,
    files += [('SV', open(B + '/SV.bin', 'rb').read(), 0x1D00, 0x1D00),        # SVA loaded through the screen into AUX)
              ('SVA', open(B + '/SVA.bin', 'rb').read(), 0x3000, 0x3000)]
open(B + '/exile-min.ssd', 'wb').write(ssd(files))
print(f"disc: {B}/exile-min.ssd (loader {len(ld)} bytes at &{LO:04X}; LOW {len(low) + 0xE0} bytes)")
