#!/usr/bin/env python3
"""etclass.py RUNDIR [RUNDIR...]: classify the oracle's mismatch episodes (episodes.jsonl: one per ring byte, from the field it
went wrong to the field it was right again) by what wrote the byte last and when, against the plots and the steps:

  H1   a plot clipped to a 56-column view (no step in hand when it began); one column step shown during it; the playfield
       rewrote (zeroed or redrew) the byte after the plot began, then the plot wrote it.        (hole 1)
  H3   as H1 with two or more column steps shown during the plot (counted from the plot's reading of its view: a 55-column
       view's step in hand shown before plot_sprite was entered counts).                         (hole 3)
  H4d  as H1, the byte rewritten by a vertical step during the plot (a row re-rendered mid-plot).  (hole 4)
  H2   the playfield rewrote the byte between two plots of one object (after the earlier ended, before the later began);
       the later plot's unplot (exclusive-or) then hit the fresh bytes: a ghost or a hole.  Column steps between the plots. (hole 2)
  H4b  as H2, the byte rewritten by a vertical step (a row re-rendered between the plots).          (hole 4)
  H4m  as H2m, the byte rewritten by a vertical step.                                             (hole 4)
  P5   a particle wrote the byte last.                                                            (hole 5)
  H2m  a missing image: the design expects an object's image here; the playfield rewrote the byte between that object's last
       two plots and the last did not draw it (an unchanged object's uncovered-strip plot trusts the old view's columns; or its
       unplot and plot both went over the fresh bytes).                                            (hole 2, missing column)
  Mx   a missing image the design expects, the byte rewritten before the plot before the object's last.
  N1   in a field displayed late (the interrupt before overran its field: the raster lock slipped; the strip's last stores came
       after the snapshot line): see the report's new finding.
  M    the byte lacks an image the design expects (the playfield rewrote it before the object's last plot began, and that plot
       did not draw it), or no store explains it: traced by hand.
An event is the episodes born in one field from one plot (or one cause); persistence is the event's longest episode."""
import json, sys, collections, os
TPF = 400000

def rkind(pc):
    """what kind of playfield code rewrote a byte: the strip (engine, &84xx-&85xx) and the column step's slot and tail code
    (pf_jcol .. cj_zero's end: the entering column, the off-window rows, the hidden rows' copy, the leaving column's zero) are
    'c'; the vertical step's (pf_jdn .. the tail: the half tile's cells, blank cells, gap cells) 'v'"""
    if 0x8400 <= pc < 0x8600 or 0xA7A3 <= pc < 0xAC7E: return 'c'
    if 0xAC7E <= pc < 0xB09D: return 'v'
    return 'o'

def classify(e):
    c = e['ctx']; p = c.get('plot'); tp, ts, tq = c['pf_t'], c['sp_t'], c['pt_t']
    NEG = -(1 << 61)
    # (a particle's store is the last change only when nothing else explains the byte: a particle that drew and erased a pixel
    # over a byte already wrong is not its cause.  Traced: main-s102 120418, an H2m with a particle's pair of stores after it)
    if ts > tp and ts > NEG and p:
        k = rkind(c['pf_pc'])
        # column steps shown during the plot before the store (a column step's strip and slot stores come before the snapshot
        # of the window that shows it, where it is timed); when the episode was born long after the store (a stray in a ring
        # area not then checked, found when it came into the checked rows) the recent-steps list does not reach back to the
        # plot: then the oracle's own count, from its longer history (bound one field later: good to one step)
        st = c.get('steps_recent', [])
        if st and st[0][0] <= p['t0']: cs = sum(1 for (t, kk, d) in st if kk == 'c' and p['t0'] < t <= ts)
        else: cs = c.get('csteps_in_plot', 0); c['cs_from_oracle'] = True
        c['cs'] = cs
        if p['t0'] < tp:
            if k == 'v': return 'H4d'
            # (a 55-column view had a step in hand when it was read; if plot_sprite was entered only after the interrupt that showed
            # that step, the step is not counted from t0 but was during the plot: two steps from the view's reading.  Traced: main-s101 22870)
            if cs >= 2 or (cs == 1 and p['clip'][1] == 55): return 'H3'
            if cs == 1: return 'H1'
            return 'N-during'
        if p.get('prev_end') is not None and p['prev_end'] <= tp:
            return 'H4b' if k == 'v' else 'H2'
        return 'N-stale'
    # a missing image: the design expects an object here; the playfield rewrote the byte between that object's last
    # two plots and the last did not draw it (an unchanged object's strip plot, or its unplot and plot both exclusive-or)
    for cv in c.get('cover', []):
        if cv['expected'] and cv.get('prev_end') is not None and cv['prev_end'] <= tp <= (cv['last_t0'] or 0): return 'H4m' if rkind(c['pf_pc']) == 'v' else 'H2m'
        if cv['expected'] and cv.get('t0') is not None and tp < cv['t0']: return 'Mx'
    if tq > max(ts, tp) and tq > NEG: return 'P5'
    return 'M'

def load(d, gap=3, cascade=64):
    eps = [json.loads(l) for l in open(f'{d}/episodes.jsonl')]
    try: late = {q[0] for q in (json.load(open(f'{d}/summary.json')).get('late') or [])}
    except Exception: late = set()
    if not late and os.path.exists(f'{d}/fields.csv'):     # (runs before the emulator recorded raster lines: the fields whose displayed
        import csv                                        # window differed from the ring, reported in the record of the field after)
        late = {int(r['field']) - 1 for r in csv.DictReader(open(f'{d}/fields.csv')) if int(r['disp_bad']) > 0}
    for e in eps:
        e['cls'] = classify(e); e['run'] = os.path.basename(d.rstrip('/'))
        if e['cls'] in ('M', 'Mx') and (e['first'] in late or e['first'] - 1 in late): e['cls'] = 'N1'   # (a late field: the window's strip ran past the snapshot)
    # an episode that starts within GAP fields of the end of one at the same byte (the byte right for a moment: a plot under way at a
    # snapshot) continues it: the first one's class and birth, the persistence of both
    eps.sort(key=lambda e: (e['addr'], e['first'])); out = []; last = {}
    for e in eps:
        q = last.get(e['addr'])
        if q is not None and q.get('cleared') is not None and e['first'] - q['cleared'] <= gap:
            q['last'] = e['last']; q['cleared'] = e.get('cleared'); q['persist'] = q['last'] - q['first'] + 1; q['n'] += e['n']; q['regs'] = ''.join(sorted(set(q['regs']) | set(e['regs']))); q['reborn'] = q.get('reborn', 0) + 1
            continue
        # a byte that goes wrong again, unexplained by a store of its own (N-stale, M), within CASCADE fields of an earlier episode
        # there: the earlier damage carried on by later plots (an exclusive-or over a byte already wrong): the earlier one's class
        if q is not None and e['cls'] in ('N-stale', 'M', 'Mx') and q.get('cleared') is not None and e['first'] - q['cleared'] <= cascade:
            q['last'] = max(q['last'], e['last']); q['cleared'] = e.get('cleared'); q['persist'] = q['last'] - q['first'] + 1; q['n'] += e['n']; q['cascade'] = q.get('cascade', 0) + 1
            continue
        last[e['addr']] = e; out.append(e)
    out.sort(key=lambda e: (e['first'], e['addr']))
    return out

def events(eps):
    ev = collections.OrderedDict()
    for e in eps:
        p = e['ctx'].get('plot')
        key = (e['run'], e['first'], e['cls'], p['slot'] if p else None, p['t0'] if p else None)
        ev.setdefault(key, []).append(e)
    return ev

def main():
    dirs = sys.argv[1:]
    eps = [e for d in dirs for e in load(d)]
    ev = events(eps)
    by = collections.defaultdict(list)
    for k, es in ev.items(): by[k[2]].append(es)
    print(f'{len(eps)} wrong-byte episodes in {len(ev)} events, runs: {", ".join(dirs)}')
    print(f'{"class":8} {"events":>7} {"bytes":>7} {"W":>6} {"H":>6} {"G":>6} {"g":>6} {"persist med/max":>16} {"left at end":>11}  first (run field)')
    for cls in sorted(by):
        es = by[cls]; nb = sum(len(q) for q in es); reg = collections.Counter(x['reg0'] for q in es for x in q)
        pers = sorted(max(x['persist'] for x in q) for q in es); never = sum(1 for q in es if any(x.get('cleared') is None for x in q))
        first = min(es, key=lambda q: (q[0]['run'], q[0]['first']))[0]
        print(f'{cls:8} {len(es):7} {nb:7} {reg["W"]:6} {reg["H"]:6} {reg["G"]:6} {reg["g"]:6} {pers[len(pers) // 2]:>7}/{pers[-1]:<8} {never:11}  {first["run"]} {first["first"]}')
    json.dump({cls: [dict(run=q[0]['run'], field=q[0]['first'], loop=q[0]['loop'], bytes=len(q), regs=''.join(sorted({x['reg0'] for x in q})), persist=max(x['persist'] for x in q),
                          never=any(x.get('cleared') is None for x in q), slot=(q[0]['ctx'].get('plot') or {}).get('slot')) for q in es] for cls, es in by.items()},
              open(f'{dirs[0]}/events.json', 'w'), indent=0)

if __name__ == '__main__': main()
