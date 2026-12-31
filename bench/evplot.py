#!/usr/bin/env python3
"""evplot.py OUT.png BEFORE AFTER: bench/evset.sh's sets: a long fall, a long flight up, a long run across, each from the same saved place: the window's speed as an eye follows it (five fields' mean), and the man's place on the screen"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import judder as J
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
O, A, B = sys.argv[1:4]; C = (('#eb6834', A), ('#2a78d6', B)); P1, P2, G = '#0b0b0b', '#52514e', '#e4e3df'; S = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/ev-'
plt.rcParams.update({'font.family': 'Helvetica Neue', 'font.size': 11, 'axes.edgecolor': G, 'text.color': P1, 'axes.labelcolor': P2, 'xtick.color': P2, 'ytick.color': P2})
fig, ax = plt.subplots(3, 2, figsize=(14, 10), facecolor='#fcfcfb'); N = 400
def run(t, l, axis, a):
    r = J.load(f'{S}{t}/{l}'); w = r['W'][:, axis] * (1 if axis else 2); v = np.diff(w).astype(float); v[np.abs(v) > 8] = 0; v = np.convolve(v, np.ones(5) / 5, 'same')[a:a + N]; s = (r['sy'] if axis else r['sx']).astype(float); s[~r['ok']] = np.nan; s[(s < -20) | (s > (150 if axis else 130))] = np.nan; return np.arange(len(v)) / 50, v, s[a:a + N]
for i, (l, axis, a, name) in enumerate((("3000", 1, 150, "A long fall"), ("66139", 1, 100, "A long flight up"), ("68087", 0, 330, "A run across"))):
    for c, t in C:
        x, v, s = run(t, l, axis, a); ax[i, 0].plot(x, v, color=c, lw=2 if t == B else 1.5, label=t); ax[i, 1].plot(x, s, color=c, lw=2 if t == B else 1.5, label=t)
    un = 'lines' if axis else 'pixels'; ax[i, 0].set_title(f'{name}: how fast the picture scrolls ({un} a field)', loc='left', fontsize=12, color=P1); ax[i, 1].set_title(f'{name}: where the man is on the screen ({un} from the {"top" if axis else "left"})', loc='left', fontsize=12, color=P1)
    if axis: ax[i, 1].invert_yaxis()
    for q in ax[i]:
        q.set_facecolor('#fcfcfb'); q.grid(axis='y', color=G, lw=.8); q.set_axisbelow(True); [q.spines[z].set_visible(False) for z in ('top', 'right', 'left')]; q.tick_params(length=0)
for q in ax[2]: q.set_xlabel('seconds')
h, _ = ax[0, 0].get_legend_handles_labels(); fig.legend(h, sys.argv[4:6] or [A, B], loc='upper left', ncol=2, frameon=False, bbox_to_anchor=(.045, .965), fontsize=12)
fig.suptitle('Scrolling before and after: the same scenes from the same saved places', x=.05, y=.985, ha='left', fontsize=15, color=P1); fig.tight_layout(rect=(.03, 0, 1, .93)); fig.savefig(O, dpi=110)
