"""render_ula.py SNDLOG OUT.wav [FIRST_FIELD [LAST_FIELD]]: the Electron's sound output from elkx's sndlog (each &FE06
write and each change of &FE07's sound bits, with its field and raster position), by the ULA model the user's
measurements give (~/electron-audio README): a counter ticking every 16 us, locked to the video; the flip-flop toggles
every (S + 1) ticks, S the divider; out of sound mode (bits 1-2 not 01) the output is held low.  The square wave is made
on the 16 us grid (62.5 kHz, where every edge falls), low-passed at 7 kHz (a stand-in for the speaker and its driver),
resampled to 48 kHz, its DC taken off.  16-bit mono."""
import sys, numpy as np, wave
from scipy.signal import resample_poly, butter, sosfilt

FIELD_US = 312.5 * 64.0
def load(path):
    ev = []
    for l in open(path):
        p = l.split()
        if len(p) < 5: continue
        f, v, h, r, x = map(int, p[:5])
        ev.append(((f * 312.5 + v) * 64.0 + h / 16.0, r, x))
    ev.sort()
    return ev
def render(ev, t0_us, t1_us, s0=0, on0=1):
    """the waveform (+1/-1) on the 16 us grid from t0_us to t1_us: segments between writes, each made whole by numpy"""
    n = int((t1_us - t0_us) / 16.0)
    out = np.empty(n, dtype=np.float32)
    S, on, cnt, ff = s0, on0, 0, 1.0
    k = 0
    while k < len(ev) and ev[k][0] < t0_us:
        _, r, x = ev[k]
        if r == 6: S = x
        else: on = 1 if x == 1 else 0
        k += 1
    i = 0
    while i < n:
        # the next write's tick (a write applies from the first tick at or after it)
        j = n if k >= len(ev) else min(n, max(i, int(np.ceil((ev[k][0] - t0_us) / 16.0))))
        m = j - i
        if m > 0:
            c0 = min(cnt, S); tot = c0 + np.arange(1, m + 1)
            q = tot // (S + 1)
            seg = ff * np.where(q & 1, -1.0, 1.0)
            out[i:j] = seg if on else -1.0
            ff = float(seg[-1]); cnt = int(tot[-1] % (S + 1)); i = j
        if k < len(ev) and j < n or (k < len(ev) and m == 0):
            _, r, x = ev[k]
            if r == 6: S = x
            else: on = 1 if x == 1 else 0
            k += 1
    return out
def to_wav(x62, path, gain=0.45):
    sos = butter(4, 7000, fs=62500, output='sos')
    y = sosfilt(sos, x62)
    y = resample_poly(y, 96, 125)      # 62.5 kHz -> 48 kHz
    y = y - np.convolve(y, np.ones(4801) / 4801, mode='same')   # DC off (a 0.1 s running mean)
    y = np.clip(y * gain, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
        w.writeframes((y * 32767).astype(np.int16).tobytes())
    return y
if __name__ == '__main__':
    ev = load(sys.argv[1])
    f0 = int(sys.argv[3]) if len(sys.argv) > 3 else int(ev[0][0] // FIELD_US)
    f1 = int(sys.argv[4]) if len(sys.argv) > 4 else int(ev[-1][0] // FIELD_US) + 50
    x = render(ev, f0 * FIELD_US, f1 * FIELD_US)
    to_wav(x, sys.argv[2])
    print(f'render_ula: fields {f0}-{f1} ({(f1 - f0) * FIELD_US / 1e6:.1f} s) -> {sys.argv[2]}')
