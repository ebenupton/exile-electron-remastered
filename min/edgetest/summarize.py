#!/usr/bin/env python3
"""summarize.py RUNDIR...: one line a run (fields, loops, checked, wrong bytes by region, episodes, by-design bytes, border light,
interrupts in plots, rewinds) and the classes over all of them (etclass.py)."""
import json, sys, os, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etclass as C
print(f'{"run":16} {"fields":>8} {"loops":>7} {"checked":>8} {"W":>7} {"H":>7} {"G":>7} {"g":>6} {"episodes":>8} {"tear":>8} {"by-design":>9} {"border fields":>13} {"irq in plot":>11} {"in line loop":>12} {"rewinds":>7} {"jumps":>5}')
for d in sys.argv[1:]:
    s = json.load(open(f'{d}/summary.json')); rb = s.get('regbad', {})
    print(f'{os.path.basename(d):16} {s.get("fields", 0):8} {s.get("loops", 0):7} {s.get("checked", 0):8} {rb.get("W", 0):7} {rb.get("H", 0):7} {rb.get("G", 0):7} {rb.get("g", 0):6} {s.get("episodes", 0):8} '
          f'{s.get("tear_bytes", 0):8} {s.get("ideal_only_bytes", 0) - s.get("tear_bytes", 0):9} {s.get("border_lit_fields", 0):13} {s.get("irq_in_plot", 0):11} {s.get("irq_in_lineloop", 0):12} {s.get("rewinds", 0):7} {s.get("jumps", 0):5}')
