#!/usr/bin/env python3
"""posfile.py FILE.ssd NAME | FILE.bin: a saved position (the Supervisor's file: &400 bytes the original's, &100 this port's)
decrypted as the BBC Micro's Supervisor decrypts it (decrypt_temporary_copy_of_game_state: an NMOS 6502's decimal ADC), its
tests (the fallback teleport &99,&3C; the first checksum, seeded &DC), and this port's &100 (signature, sum)."""
import sys
def adc_d(a, b, c):                      # the NMOS 6502's ADC in decimal mode: (result, carry)
    lo = (a & 15) + (b & 15) + c
    if lo > 9: lo += 6
    hi = (a >> 4) + (b >> 4) + (lo > 15)
    if hi > 9: hi += 6
    return ((hi << 4) | (lo & 15)) & 255, int(hi > 15)
def decrypt(c, n=0x37E):
    p = bytearray(c); k = 0x6E; a = 0x92; cy = 1
    for i in range(n):
        a, cy = adc_d(a, k, cy); a, cy = adc_d(a, 0x15, cy); k = a
        p[i] = c[i] ^ k; a = c[i]
    return p
def encrypt(p, n=0x400):                 # SHIFT+f9's: the checksums at &35A and &37D worked in place
    c = bytearray(n); k = 0x6E; a = 0x92; cy = 1; x1 = y2 = 0
    for i in range(n):
        a, cy = adc_d(a, k, cy); a, cy = adc_d(a, 0x15, cy); k = a
        q = p[i] if i < len(p) else 0
        if i == 0x35A: q ^= x1
        if i == 0x37D: q ^= y2
        x1 ^= q; c[i] = q ^ k; y2 ^= c[i]; a = c[i]
    return c
def from_ssd(img, name):
    n = img[0x105] // 8
    for i in range(n):
        e = 8 + 8 * i
        if img[e:e + 7].decode('latin1').strip() == name:
            b = img[0x100 + e:0x108 + e]; ln = b[4] | b[5] << 8 | ((b[6] >> 4) & 3) << 16; st = b[7] | (b[6] & 3) << 8
            return img[st * 256:st * 256 + ln]
    raise SystemExit('no ' + name)
def check(f):
    p = decrypt(f); ok = p[0x2F] == 0x99 and p[0x34] == 0x3C
    cs = 0xDC
    for v in p[:0x35A]: cs ^= v
    r = {'teleport': ok, 'checksum': cs == p[0x35A], 'len': len(f)}
    if len(f) == 0x500:
        e = f[0x400:]; s = 0
        for v in e[:0xFF]: s ^= v
        r['port'] = e[0xF0:0xF8] == b'ELKEXILE' and s == e[0xFF]
    return p, r
if __name__ == '__main__':
    f = from_ssd(open(sys.argv[1], 'rb').read(), sys.argv[2]) if len(sys.argv) > 2 else open(sys.argv[1], 'rb').read()
    p, r = check(f); print(r)
