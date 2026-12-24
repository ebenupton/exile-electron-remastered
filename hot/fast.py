"""fast.py: hot/bus6502.c in place of bus6502.C: the same registers and times (fast.py itself, run: checked against it, step by step)"""
import ctypes, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); L = H + '/../build/stage/bus6502.dylib'
os.makedirs(os.path.dirname(L), exist_ok=True)
if not os.path.exists(L) or os.path.getmtime(L) < os.path.getmtime(H + '/bus6502.c'): subprocess.check_call(['cc', '-O2', '-shared', '-o', L, H + '/bus6502.c'])
class S(ctypes.Structure): _fields_ = [('ram', ctypes.c_void_p), ('bank', ctypes.c_void_p * 16), ('cur', ctypes.c_int)] + [(n, ctypes.c_int) for n in 'a x y s n z c v pc'.split()] + [('t', ctypes.c_int64)]
D = ctypes.CDLL(L); D.run.argtypes = [ctypes.POINTER(S), ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_int64]
class F:
    """over a Mem (hot/rqtest.py): its ram and banks are shared, not copied"""
    def __init__(s, m):
        s.m = m; s.k = []; s.q = S(); f = lambda b: (s.k.append((ctypes.c_uint8 * len(b)).from_buffer(b)), ctypes.addressof(s.k[-1]))[1]
        s.q.ram = f(m.ram)
        for i, b in m.b.items(): s.q.bank[i] = f(b)
        s.q.cur = m.cur; s.q.s = 0xF0
    def go(s, stops, mx=10 ** 6):
        a = (ctypes.c_int * len(stops))(*stops); r = D.run(ctypes.byref(s.q), a, len(stops), mx); assert r >= 0, ('does not end' if r == -1 else 'opcode', hex(s.q.pc)); return r
    def call(s, pc, mx=10 ** 6): q = s.q; q.s = 0xF0; s.m.ram[0x1F1] = 0xEF; s.m.ram[0x1F2] = 0xBF; q.pc = pc; t = q.t; s.go((0xBFF0,), mx); return q.t - t
if __name__ == '__main__':      # the same whole ops on both, every register and the time after every instruction, all of memory at the end
    sys.path.insert(0, H); n = int(sys.argv[1]) if len(sys.argv) > 1 else 40; sys.argv = ['x']; import random, singles as X; from singles import *
    X.rng = r = random.Random(5); st = 0
    for t in range(n):
        m = fresh(); (a, p), (b, q) = r.choice([((0x39, 0x0C), (0x39, 0x0C)), ((0x47, 0x52), (0x47, 0x62)), ((0x17, 0x12), (0x17, 0x12)), ((0x4A, 0x6B), (0x4A, 0x6B))]); x, y = 2 * r.randrange(8, 44) + r.randrange(2), r.randrange(0, 220) + 0x100
        X.publish(m, a, p, 0, 0, x, y, 0); X.publish(m, b, q, 0, 0, x + r.randrange(-3, 4) * (a != 0x47), y + r.randrange(-6, 7), 1); X.bands(m, 0x100 + 48 + 2 * r.randrange(8), 0); m.b[5][Y['D_b'] + 4 - 0x8000] = 1; m.b[5][Y['D_c'] + 4 - 0x8000] = 1; P(m, 'W_own', 255); P(m, 'jq_n', 0); P(m, 'jq_g', 145); m.ram[0xFB] = 192
        import copy; m2 = copy.deepcopy(m); f = F(m2); c = C(m); c.t = 1; c.s = 0xE0; c.x = 4; c.pc = Y['xr_g0']; q = f.q; q.t = 1; q.s = 0xE0; q.x = 4; q.pc = c.pc
        while c.pc not in (Y['xr_7'], Y['xr_wt']):
            c.step(); f.go((c.pc,), 40); st += 1; assert (q.a, q.x, q.y, q.s, q.n, q.z, q.c, q.v, q.t) == (c.a, c.x, c.y, c.s, c.n, c.z, c.c, c.v, c.t), (hex(c.pc), st)
        assert m.ram == m2.ram and all(m.b[k] == m2.b[k] for k in m.b)
    print(f'fast: {n} ops, {st} instructions, the same')
