#!/usr/bin/env python3
"""symcheck.py: symbols of the untouched build (tree-by0) that are gone from the current build and are named anywhere in the tools/harness/glue"""
import re,glob,os,subprocess
R='/Users/ebenupton/exile/port4/build/stage/gt-by/'
def sy(p): return set(m.group(1) for m in re.finditer(r"'(\w+)':(\d+)L?",open(p).read()))
gone=sy(R+'build/stage/bench/tree-by0/build/min/e/symbols.txt')-sy(R+'build/min/e/symbols.txt')
files=[]
for d in ('min','min/h','bench','bench/h','gate','tools','harness','pf','sp','min/grind','min/sv','min/ui','min/stim','min/v','min/edgetest','world','gate/snd'):
    for f in glob.glob(R+d+'/*'):
        if os.path.isfile(f) and not f.endswith(('.bin','.ssd','.rom','.npy','.pos','.png')) and os.path.getsize(f)<3e6 and not f.endswith('min/exile.6502'): files.append(f)
txt={}
for f in files:
    try: txt[f]=open(f,encoding='latin-1').read()
    except Exception: pass
for g in sorted(gone):
    hits=[f[len(R):] for f,t in txt.items() if re.search(r'\b%s\b'%re.escape(g),t)]
    print(g, '<-', ' '.join(hits[:8]) if hits else '-')
