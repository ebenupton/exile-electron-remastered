# min/grind's game config: the minimal port's Electron build (the beebgame dataflow tools' gamecfg.py format).
GAME_DIR = 'game'
# The interrupt: the display-end stub in main/low.6502 (IRQ1V; the OS has saved A in &FC).  It pages the playfield
# bank and calls PF_FRAME (which runs the slot, the window and the tail, and calls the sprite bank's field itself:
# neither bank touches game memory, zero page, or main RAM but the stack and the screen), keeps its result in
# lw_arr, counts the field in lw_fld, and pages cur_bank back.  The analysis works out from the code what it reads
# and writes (summary.md states it): reads lw_b30, cur_bank, lw_fld, &FC; writes lw_arr, lw_fld, &FC.
ISR_ROOTS = ('lw_irq', 'lw_nst', 'lw_dx', 'lw_iq')      # (port4: the stub goes on in the tile bank and comes back at these: main/lwaft.6502)
ISR_EXITS = ()
ISR_EXTRA_WRITES = (0xFC,)
ISR_DATA_POINTERS = ()
SCREEN_POINTERS = ()
CROSS_CALLS = {}
CROSS_SCRATCH = ()
DECIMAL_ASSUME_CLEAR = True
OBJECTS = None
MOS_LO = 0xC000            # (the game makes no OS calls: anything found here is reported)
MOS_WRITES = ()
# calls out of the game: into the playfield and sprite banks from low (PF_INIT, PF_FRAME, PF_LINK, SP_INIT) and
# through the thunks at the bank's top (pf/ipc.6502: TH_SPDRAW, TH_PFTARGET: LDA the callee's bank : STA TH_CUR :
# STA ROMSEL : JSR callee : LDA TH_HOME : STA TH_CUR : STA ROMSEL : RTS).  A callee may change every register and
# flag and touches no game memory; sp_draw READS its parameters from zero page &57-&5D (SP_P: gf_put's stores to
# them are not dead), pf_target reads lw_tg; the thunks read lw_gm, lw_pf, lw_sp and write cur_bank
EXT_READS = ('lw_gm', 'lw_pf', 'lw_sp', 'lw_tg')
EXT_WRITES = ('cur_bank',)
# (port4) not so any more: the plot logic (spr/pl.6502) and the record's publishing (hot/plot.6502), reached by TH_SPDRAW, read and write the game's zero page and tables.
# A call out of the bank is taken to read everything and perhaps to write anything
EXT_ALL = True
# play_sound / play_sound2: 4 bytes of sound data follow the JSR; A X Y preserved, C = 1
INLINE_HELPERS = {'play_sound': ('iiii', 'AXY'), 'play_sound2': ('iiii', 'AXY')}
HELPER_OPAQUE = ('play_sound', 'play_sound2')
# ---- self-modifying code (game/exile.6502).  Operand patches (an immediate, a zero-page address) need no entry:
# the analysis finds the stores and takes the operand as unknown.  What it cannot find for itself:
# patched calls, jumps and branch displacements: the label of the instruction -> the labels it can reach.
#   dispatch_jmp                 the handler dispatch (background and object): any address in object_handler_lo/_hi
#   hco_typed_jsr                an object's handler by its type: any entry (the tables are by type since plan section 92)
#   cf_jmp                       a key's function: any address in function_table
#   tpr_br                       BCC with displacement 0..7 into the chain of seven LSRs before L0D1B
# The tables are read from the source being analysed, so a handler added or renamed is picked up.
import os, re
def _table(src, label):
    # (every entry, in order, duplicates kept: the caller slices by index)
    out, on = [], False
    for l in src:
        if l.startswith('.' + label) and not l[len(label) + 1:len(label) + 2].strip('; \t\r\n'):
            on = True; continue
        if on:
            m = re.match(r'\s*equb\s+LO\((\w+)\)', l, re.I)
            if m:
                out.append(m.group(1))
            elif l.startswith('.') or re.match(r'\s*[A-Za-z]{3}\b', l) and not re.match(r'\s*equ', l, re.I):
                break
    return tuple(out)
_SRC = open(os.path.join(os.environ.get('GRIND_TREE', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')),
                         'game', 'exile.6502'), encoding='latin-1').read().split('\n')
HANDLERS = _table(_SRC, 'object_handler_lo')
KEYFUNCS = _table(_SRC, 'function_table')
assert len(HANDLERS) > 40 and len(KEYFUNCS) > 10, (len(HANDLERS), len(KEYFUNCS))
PATCHED_TARGETS = {'dispatch_jmp': HANDLERS[0xEC:], 'hco_typed_jsr': HANDLERS, 'cf_jmp': KEYFUNCS,
                   'tpr_br': ('tpr_br+2', 'tpr_br+3', 'tpr_br+4', 'tpr_br+5', 'tpr_br+6', 'tpr_br+7', 'tpr_br+8', 'L0D1B')}
# patched opcodes that toggle between two instructions of one shape (the label of the instruction -> what it can
# be): plot_sprite's INX/DEX and the line-of-sight walk's direction (set from the velocity's signs)
OPCODE_VARIANTS = {'L0FB8': ('INX', 'DEX'), 'L3634': ('BCS', 'BCC'), 'L3636': ('INC', 'DEC'),
                   'L3642': ('BCS', 'BCC'), 'L3644': ('INC', 'DEC'), 'L3670': ('BCS', 'BCC')}
# Left as barriers (everything live, the value analysis stops): the particles' L2122 (SEC <-> RTS) and L215A
# (RTS <-> JMP), which this build never runs (NOPART), and L161C's three BRKs, which are data.
VOLATILE_AS_WRITTEN_FILES = ()
SMC_SCREEN_FILES = ()
SMC_NOMEM_LABELS = ('kb_o',)       # (the keyboard's read: an address in the keyboard's ROM slot)
# ---- the gate (min/h/elkrun.mjs): at every entry to process_keys, zero page &00-&DF and the state block (the
# oracle's &0803-&0B78: here game_time + 4 .. game_time + &379, in the bank) must equal the oracle's.  The analysis
# takes those bytes as read there.  Not compared (elkrun.mjs IGN): &26 copy_of_stack_pointer, &6A
# copy_of_stack_pointer_6a, &6B bytes_per_line_on_screen, &67 something_plot_var, &68 some_other_plot_var, &8F/&90
# screen_address, &9B/&9C zp_various_9b/9c.  (&7D, &81, &A5 are compared less a constant page offset: gated.)
GATE_AT = 'process_keys'
GATE_RANGES = ((0x00, 0, 0xE0), ('game_time', 4, 0x379 - 3))
# Since plot_object's skip of unchanged objects (p_es_*): plot_sprite's own variables too, &4C-&4E and &57-&66
# (written before read in every plot; a skipped plot leaves the last plot's: min/h/elkrun.mjs).
GATE_EXCEPT = (0x26, 0x6A, 0x6B, 0x67, 0x68, 0x8F, 0x90, 0x9B, 0x9C, 0x4C, 0x4D, 0x4E) + tuple(range(0x57, 0x67)) + tuple(int(x, 16) for x in os.environ.get('GRIND_GATE_EXCEPT', '').split(',') if x)
