/* bus6502.c: hot/bus6502.py's bus-exact 6502 in C (hot/enum.py): main memory and &FC00 up on the 1 MHz edge, 2 or 3 cycles; the sideways banks 1.  Dummy accesses are made as the chip makes them. */
#include <stdint.h>
#include <string.h>
typedef struct { uint8_t *ram, *bank[16]; int cur; int a, x, y, s, n, z, c, v, pc; int64_t t; } S;
static uint8_t hi[0x4000];
#define B(A) do { int q_ = (A) & 0xFFFF; if (q_ < 0x8000 || q_ >= 0xFC00) s->t += (s->t & 1) ? 3 : 2; else s->t++; } while (0)
static inline uint8_t R(S *s, int a) { a &= 0xFFFF; B(a); return a < 0x8000 ? s->ram[a] : a < 0xC000 ? s->bank[s->cur][a - 0x8000] : hi[a - 0xC000]; }
static inline void W(S *s, int a, int v) { a &= 0xFFFF; B(a); if (a < 0x8000) s->ram[a] = v; else if (a < 0xC000) s->bank[s->cur][a - 0x8000] = v; else { hi[a - 0xC000] = v; if (a == 0xFE05 && !(v & 0xF0)) s->cur = v & 15; } }
#define NZ(V) (s->n = ((V) >> 7) & 1, s->z = !((V) & 255), (V) & 255)
static void adc(S *s, int v) { int q = s->a + v + s->c; s->v = (~(s->a ^ v) & (s->a ^ q) & 128) != 0; s->c = q >> 8; s->a = NZ(q); }
static void cmp(S *s, int r, int v) { s->c = r >= v; NZ((r - v) & 255); }
static int rmw(S *s, int k, int v) { int c = s->c; switch (k) { case 0: s->c = v >> 7; v = v << 1 & 255; break; case 1: s->c = v >> 7; v = (v << 1 & 255) | c; break; case 2: s->c = v & 1; v >>= 1; break; case 3: s->c = v & 1; v = v >> 1 | c << 7; break; case 6: v = (v - 1) & 255; break; default: v = (v + 1) & 255; } return NZ(v); }
static int bad;
static void step(S *s) {
    int p = s->pc, o = R(s, p), a, b, w, v, q;
#define PUSH(V) (W(s, 0x100 + s->s, V), s->s = (s->s - 1) & 255)
#define PULL (s->s = (s->s + 1) & 255, R(s, 0x100 + s->s))
    switch (o) {      /* one byte */
#define ONE(E) B(p + 1); E; s->pc = p + 1; return
    case 0x48: ONE(PUSH(s->a)); case 0x08: ONE(PUSH(s->n << 7 | s->v << 6 | 0x30 | s->z << 1 | s->c));
    case 0x68: ONE(B(0x100); v = PULL; s->a = NZ(v)); case 0x28: ONE(B(0x100); v = PULL; s->n = v >> 7; s->v = v >> 6 & 1; s->z = v >> 1 & 1; s->c = v & 1);
    case 0x60: B(p + 1); B(0x100); v = PULL; w = PULL; q = w << 8 | v; B(q); s->pc = (q + 1) & 0xFFFF; return;
    case 0x18: ONE(s->c = 0); case 0x38: ONE(s->c = 1); case 0x58: case 0x78: case 0xD8: case 0xEA: ONE(;); case 0xB8: ONE(s->v = 0);
    case 0xAA: ONE(s->x = NZ(s->a)); case 0x8A: ONE(s->a = NZ(s->x)); case 0xA8: ONE(s->y = NZ(s->a)); case 0x98: ONE(s->a = NZ(s->y)); case 0xBA: ONE(s->x = NZ(s->s)); case 0x9A: ONE(s->s = s->x);
    case 0xE8: ONE(s->x = NZ(s->x + 1)); case 0xC8: ONE(s->y = NZ(s->y + 1)); case 0xCA: ONE(s->x = NZ(s->x + 255)); case 0x88: ONE(s->y = NZ(s->y + 255));
    case 0x0A: ONE(s->a = rmw(s, 0, s->a)); case 0x2A: ONE(s->a = rmw(s, 1, s->a)); case 0x4A: ONE(s->a = rmw(s, 2, s->a)); case 0x6A: ONE(s->a = rmw(s, 3, s->a));
    case 0x20: a = R(s, p + 1); B(0x100); q = p + 2; PUSH(q >> 8); PUSH(q & 255); s->pc = a | R(s, p + 2) << 8; return;
    case 0x4C: a = R(s, p + 1); s->pc = a | R(s, p + 2) << 8; return;
    case 0x6C: a = R(s, p + 1); a |= R(s, p + 2) << 8; v = R(s, a); s->pc = v | R(s, (a & 0xFF00) | ((a + 1) & 255)) << 8; return;
    }
    if ((o & 0x1F) == 0x10) {
        int f[4] = {s->n, s->v, s->c, s->z}, t = f[o >> 6] == (o >> 5 & 1);
        v = R(s, p + 1); q = p + 2; if (t) { B(q); a = q + (int8_t)v; if (a >> 8 != q >> 8) B((a & 255) | (q & 0xFF00)); q = a; } s->pc = q & 0xFFFF; return;
    }
    int cc = o & 3, m = o >> 2 & 7, k = o >> 5, st, rm, yi, n = 2;
    if (cc == 3) { bad = o; s->pc = p + 1; return; }
    st = k == 4 && !(cc == 1 && m == 2) && !(cc != 1 && m == 0); rm = cc == 2 && (k < 4 || k > 5);
    if (cc == 1 ? m == 2 : m == 0) { a = p + 1; goto op; }      /* immediate */
    switch (m) {
    case 1: a = R(s, p + 1); break;
    case 5: a = R(s, p + 1); B(a); yi = cc == 2 && (k == 4 || k == 5); a = (a + (yi ? s->y : s->x)) & 255; break;
    case 3: a = R(s, p + 1); a |= R(s, p + 2) << 8; n = 3; break;
    case 6: case 7: a = R(s, p + 1); a |= R(s, p + 2) << 8; n = 3; yi = m == 6 || (cc == 2 && k == 5); b = a + (yi ? s->y : s->x); w = (a & 0xFF00) | (b & 255); if (w != b || st || rm) B(w); a = b & 0xFFFF; break;
    case 4: v = R(s, p + 1); a = R(s, v); a |= R(s, (v + 1) & 255) << 8; b = a + s->y; w = (a & 0xFF00) | (b & 255); if (w != b || st) B(w); a = b & 0xFFFF; break;
    default: bad = o; s->pc = p + 1; return;
    }
op: s->pc = p + n;
    if (st) { W(s, a, cc == 1 ? s->a : cc == 2 ? s->x : s->y); return; }
    if (rm) { v = R(s, a); B(a); W(s, a, rmw(s, k, v)); return; }
    v = R(s, a);
    if (cc == 1) switch (k) { case 0: s->a = NZ(s->a | v); break; case 1: s->a = NZ(s->a & v); break; case 2: s->a = NZ(s->a ^ v); break; case 3: adc(s, v); break; case 5: s->a = NZ(v); break; case 6: cmp(s, s->a, v); break; case 7: adc(s, v ^ 255); }
    else if (cc == 2) s->x = NZ(v);
    else switch (k) { case 1: s->n = v >> 7; s->v = v >> 6 & 1; s->z = !(s->a & v); break; case 5: s->y = NZ(v); break; case 6: cmp(s, s->y, v); break; case 7: cmp(s, s->x, v); break; default: bad = o; }
}
/* run from s->pc to any of the nq stops (its index; -1: not in mx cycles; -2: an opcode not known) */
int run(S *s, const int *stop, int nq, int64_t mx) {
    int64_t e = s->t + mx; bad = 0;
    for (;;) { for (int i = 0; i < nq; i++) if (s->pc == stop[i]) return i; if (s->t > e) return -1; step(s); if (bad) return -2; }
}
