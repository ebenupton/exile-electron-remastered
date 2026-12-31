#!/usr/bin/env python3
"""check/links.py: every relative link in the repository's Markdown files ([text](path), ![alt](path), <img src="path">)
names a file or directory that exists. External (http, mailto) links and anchors within a page are not followed.
Usage: python3 check/links.py   (exit 1 and a list if any link is broken)"""
import os, re, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files = subprocess.run(['git', 'ls-files', '*.md'], cwd=R, capture_output=True, text=True, check=True).stdout.split()
LINK = re.compile(r'!?\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)|<img[^>]*\ssrc="([^"]+)"')
bad = []; n = 0
for f in files:
    text = open(os.path.join(R, f), encoding='utf-8', errors='replace').read()
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    for m in LINK.finditer(text):
        t = (m.group(1) or m.group(2)).split('#')[0]
        if not t or re.match(r'^[a-z]+:', t): continue
        n += 1
        p = os.path.normpath(os.path.join(R, os.path.dirname(f), t))
        if not os.path.exists(p): bad.append('%s: %s' % (f, t))
print('%d relative links in %d Markdown files: %s' % (n, len(files), 'all resolve' if not bad else '%d broken' % len(bad)))
for b in bad: print('  ' + b)
sys.exit(1 if bad else 0)
