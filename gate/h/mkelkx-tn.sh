#!/bin/sh
# mkelkx-tn.sh: a private emulator for the TIMING-NEUTRAL comparison of two builds (docs/minimal-port-plan.md
# section 14) -> build/min/tn/elkx.  It is emu/build/elkx-tn (emu/tn.py): the harness emulator's source on a patched copy of
# Clock Signal's Electron (third_party/CLK is read, never written), with these commands more:
#   tn SEED P256 ARMPC ARMSLOT PC:SLOT:ALWAYS ...
#   tnz PC SLOT ADDR:VAL ...   (at every fetch of PC, main-memory bytes are set: see section 14, play_sound's leftover)
# From the first fetch of ARMPC (the game's min_start), the FOREGROUND TAKES NO TIME: a bus cycle made with the
# processor's I flag clear does not advance the video (or anything else).  Time passes only (a) with I set (the
# interrupt, from its entry to its RTI; and the game's own SEI stretches: the start, a view jump), and (b) in a
# STALL: at a fetch of one of the marked PCs with I clear the emulator, by its own pseudo-random sequence (SEED;
# P256 in 256 a marked fetch, or always), holds the processor at that instruction (it reads JMP-to-itself there)
# until one whole interrupt has been taken and has returned.  So where the fields fall in the game's loop is a
# function of the sequence of marked fetches alone, not of how long the code between them takes: two builds whose
# game logic is the same see the same views at the same points and must leave the same state at every loop.
set -e
cd "$(dirname "$0")/../.."
sh emu/build.sh > /dev/null
T=build/min/tn; mkdir -p $T
cp emu/build/tn/Electron-tn.cpp emu/build/tn/machine.hpp $T/
cp emu/build/tn/elkx-tn.cpp $T/elkx.cpp
cp emu/build/elkx-tn $T/elkx.new
mv $T/elkx.new $T/elkx
echo built $T/elkx
