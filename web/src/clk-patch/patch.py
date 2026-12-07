#!/usr/bin/env python3
"""patch.py CLKDIR: port/web's changes to its copy of Clock Signal (build.sh runs it after copying).
1. Concurrency/AsyncTaskQueue.hpp: the original moved to AsyncTaskQueue.native.hpp; this directory's version (no threads
   under Emscripten) in its place.
2. Storage/Disk/Track/PCMTrack.cpp add_segment: Time's 32-bit length times data.size(), and a bit's index times the
   target width, overflowed where size_t is 32 bits
   (wasm32), so a written sector landed in the wrong place on the track and the disc read back as faults ("Disc fault 18");
   done in 64 bits.  (Native 64-bit builds are unaffected.)"""
import os, shutil, sys
D = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__))
q = os.path.join(D, "Concurrency", "AsyncTaskQueue.hpp")
if not os.path.exists(q.replace(".hpp", ".native.hpp")): os.rename(q, q.replace(".hpp", ".native.hpp"))
shutil.copy(os.path.join(HERE, "AsyncTaskQueue.hpp"), q)
p = os.path.join(D, "Storage", "Disk", "Track", "PCMTrack.cpp"); s = open(p).read()
for v in ("start_time", "end_time"):
    a = f"const size_t {'start' if v == 'start_time' else 'end'}_bit = {v}.length * destination.data.size() / {v}.clock_rate;"
    b = f"const size_t {'start' if v == 'start_time' else 'end'}_bit = size_t(uint64_t({v}.length) * uint64_t(destination.data.size()) / uint64_t({v}.clock_rate));"
    if a in s: s = s.replace(a, b)
    elif b not in s: sys.exit(f"patch.py: PCMTrack.cpp's {v} line not found")
for a, b in (("(bit * target_width) / segment.data.size()", "size_t(uint64_t(bit) * uint64_t(target_width) / uint64_t(segment.data.size()))"),
             ("(size_t(bit) * target_width) / segment.data.size()", "size_t(uint64_t(bit) * uint64_t(target_width) / uint64_t(segment.data.size()))")):
    if a in s: s = s.replace(a, b)
    elif b not in s: sys.exit("patch.py: PCMTrack.cpp's output_bit line not found")
open(p, "w").write(s)
print("patch.py: applied")
