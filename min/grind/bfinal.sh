#!/bin/sh
# bfinal.sh TREE [options]: the byte grind's final gate (whole recording timing-neutral against section 78's reference, and the
# 112 underground positions against the installed build), bisecting and dropping culprits on failure: see bfinal.py.
# Typically: sh min/grind/bfinal.sh build/min/grind/bytes2/apply/final/port   (any path: made absolute)
exec python3 "$(cd "$(dirname "$0")" && pwd)/bfinal.py" "$@"
