#!/usr/bin/env python3
"""check/manifest.py [--write]: every binary file in the repository is listed in MANIFEST.md with what it is, where it
comes from, how to regenerate or verify it, and its sha256; and every listed file has that sha256.
  python3 check/manifest.py           check (exit 1 on a file missing from the manifest, a stale entry or a wrong sha256)
  python3 check/manifest.py --write   rewrite MANIFEST.md's hashes and sizes from the files (the descriptions are kept)
A file is binary when it is not valid UTF-8 text or holds a NUL byte. The descriptions are the table in MANIFEST.md:
| path or glob | what it is | origin | regenerate or verify |."""
import fnmatch, hashlib, os, re, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(R, 'MANIFEST.md')
def binary(p):
    b = open(p, 'rb').read()
    if b'\0' in b: return True
    try: b.decode('utf-8'); return False
    except UnicodeDecodeError: return True
files = [f for f in subprocess.run(['git', 'ls-files'], cwd=R, capture_output=True, text=True, check=True).stdout.split()
         if os.path.isfile(os.path.join(R, f)) and binary(os.path.join(R, f))]
text = open(M).read()
rows = re.findall(r'^\| `([^`]+)` \| ([^|]*) \| ([^|]*) \| ([^|]*) \|$', text, re.M)
desc = {g: (w, o, v) for g, w, o, v in rows}
def owner(f):
    for g in desc:
        if f == g or fnmatch.fnmatch(f, g): return g
unlisted = [f for f in files if not owner(f)]
stale = [g for g in desc if not any(f == g or fnmatch.fnmatch(f, g) for f in files)]
sums = {f: hashlib.sha256(open(os.path.join(R, f), 'rb').read()).hexdigest() for f in files}
listed = dict(re.findall(r'^- `([^`]+)`: \d+ bytes, sha256 ([0-9a-f]{64})$', text, re.M))
if '--write' in sys.argv:
    head = text.split('\n## Hashes')[0].rstrip('\n')
    out = head + '\n\n## Hashes\n\n' + ''.join('- `%s`: %d bytes, sha256 %s\n' % (f, os.path.getsize(os.path.join(R, f)), sums[f]) for f in sorted(files))
    open(M, 'w').write(out); print('MANIFEST.md: %d binary files hashed' % len(files)); sys.exit(0)
wrong = [f for f in files if listed.get(f) != sums[f]]
print('%d binary files; %d unlisted, %d stale entries, %d hashes wrong or missing' % (len(files), len(unlisted), len(stale), len(wrong)))
for f in unlisted: print('  not in the manifest: ' + f)
for g in stale: print('  listed but absent: ' + g)
for f in wrong: print('  hash differs: ' + f)
sys.exit(1 if unlisted or stale or wrong else 0)
