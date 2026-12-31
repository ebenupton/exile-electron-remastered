#!/usr/bin/env python3
"""ctxsum.py [ctx.json ...]: prof-cmp.mjs's call-context times as foreground cycles (2 MHz) a loop, by context
(paths with no interrupt in them), with each context's entries a loop; and the interrupt's total."""
import json, sys
for f in sys.argv[1:] or ['build/tools/grind/ctx.json']:
    C = json.load(open(f)); L = C['loops']
    fg = {k: v for k, v in C['ctx'].items() if 'irq' not in k}
    print(f"{f}: {L} loops, {C['fields']} fields ({C['fields'] / L:.3f} a loop)")
    for k, v in sorted(fg.items(), key=lambda kv: -kv[1][0]): print(f"  {v[0] / L:9.0f} {v[1] / L:6.2f}  {k}")
    print(f"  {sum(v[0] for v in fg.values()) / L:9.0f}         foreground total; the interrupt {sum(v[0] for k, v in C['ctx'].items() if 'irq' in k) / L:.0f}")
