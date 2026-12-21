#!/usr/bin/env python3
"""objbank.py: would an "object bank" fit?  Each block of src/exile.6502 (build/xrefs0.json), with
its size in the Electron build (build/elk-symbols.txt), classed by what it touches:
  T  the object tables (object_stack_*, secondary_object_stack_*, background_objects_*)
  W  the current object's working copy (this_object_*) but not the tables
  -  neither
and whether it is on the render side (the plotter, particles, the scroll's redraw, the ring)."""
import json, re, ast, collections
B = '/Users/ebenupton/exile/port4/'
x = json.load(open(B + 'build/xrefs0.json')); L = open(B + 'src/exile.6502').read().split('\n')
P = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(B + 'build/elk-symbols.txt').read()))[0]
addr = lambda n, area: P.get(n + '_C') if area == 'cold' and n + '_C' in P else P.get(n)
blocks = []
for b in x['blocks']:
    if b['area'] in ('none',): continue
    a = next((addr(n, b['area']) for n in b['names'] if addr(n, b['area']) is not None), None)
    if a is None: continue
    text = '\n'.join(re.sub(r';.*', '', l) for l in L[b['start']:b['end']])
    blocks.append(dict(name=b['names'][0], area=b['area'], addr=a, code=b['code'],
        T=bool(re.search(r'\b(object_stack_|secondary_object_stack_|background_objects_|secondary_stack_)', text)),
        W=bool(re.search(r'\bthis_object_', text)), text=text))
for area in ('low', 'common', 'hot', 'cold'):
    bs = sorted([b for b in blocks if b['area'] == area], key=lambda b: b['addr'])
    end = {'low': P['LOW_END'], 'common': P['COMMON_END'], 'hot': P['HOT_END'], 'cold': P['COLD_END']}[area]
    for i, b in enumerate(bs): b['size'] = (bs[i + 1]['addr'] if i + 1 < len(bs) else end) - b['addr']
RENDER = re.compile(r'^(plot_|do_the_plotting|dont_swap|line_loop|plotting_done|change_display_mode|object_redrawing|redraw_|particle|add_particle|p_add_particles|elk_(page|row9|clear|screen_offset|mod320|cold|u64)|narrow_|scroll_screen|set_screen_start|determine_background|calculate_background|setup_background|sprite_|pixel_table|palette_value|consider_whether_object_has_changed|is_object_offscreen|refocus|focus_on|do_someting_in_one|ship_not_moving|water_level_loop|get_water)')
tot = collections.Counter(); rows = []
for b in blocks:
    side = 'render' if RENDER.match(b['name']) else 'object'
    cls = 'T' if b['T'] else 'W' if b['W'] else '-'
    b['side'], b['cls'] = side, cls
    tot[(b['area'], side, cls)] += b.get('size', 0)
print('bytes by area / side / class (T tables, W working copy only, - neither):')
for area in ('low', 'common', 'hot', 'cold'):
    print(f'  {area:7s}', '  '.join(f'{side[0]}{cls}:{tot[(area, side, cls)]:5d}' for side in ('object', 'render') for cls in 'TW-'))
obj = sum(v for (a, s, c), v in tot.items() if a in ('hot', 'cold', 'common') and s == 'object')
ren = sum(v for (a, s, c), v in tot.items() if a in ('hot', 'cold', 'common') and s == 'render')
print(f'\nbanked code and data today: object side {obj}, render side {ren} (a bank holds {0x4000 - 0x100} after the overrun page)')
print('render-side blocks that touch the object tables (a problem):')
for b in blocks:
    if b['side'] == 'render' and b['cls'] == 'T': print(f"  {b['name']} ({b['area']}, {b.get('size')})")
names = collections.Counter()
for b in blocks:
    if b['side'] == 'render':
        for n in set(re.findall(r'\bthis_(?:object|sprite)_\w+', b['text'])): names[n] += 1
print(f'\nworking-copy names the render side uses ({len(names)}):', ' '.join(sorted(names)))
big = sorted([b for b in blocks if b['area'] in ('hot', 'cold', 'common') and b['side'] == 'object' and b['cls'] == '-'], key=lambda b: -b.get('size', 0))[:14]
print('\nlargest object-side blocks touching neither (could sit on either side):')
for b in big: print(f"  {b['name'][:40]:40s} {b['area']:6s} {b.get('size')}")
