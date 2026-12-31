"""gate/enter/blog.py TREE OUT: the loggers: every redraw (rd_go: S, its motion, the path, the pan), every strip (L3767: its square, axis, length, the handlers flag), every loop (process_keys: the target, the pan, QK_EQ)"""
import sys, re
T, O = sys.argv[1:3]; G = {n: int(v) for n, v in re.findall(r"'(\w+)':(\d+)", open(T + '/build/min/e/symbols.txt').read())}
print(f"blog 0 {O}/r.bin 99 {G['rd_go']:x} 4:{G['screen_offset_x_low']:x}:8,4:{G['vm_ds']:x}:4,r:{G['vm_fz']:x}:1,r:{G['VW_F']:x}:1,4:{G['scroll_offset_x']:x}:1")
print(f"blog 1 {O}/s.bin 4 {G['L3767']:x} r:95:1,r:97:1,r:{0xe8:x}:1,y:0:1,r:{G['rd_flag']:x}:1")
print(f"blog 2 {O}/g.bin 4 {G['process_keys']:x} r:c7:4,4:{G['scroll_offset_x']:x}:1,r:2f12:1")
