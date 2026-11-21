# tools/grind's game config for Exile on the Electron (the beebgame dataflow tools' gamecfg.py format)
GAME_DIR = 'src'
# the interrupt: the game's irq_routine (main RAM) jumps to elk_irq (src/elk.6502); the engine
# (elkgame, bank 6, not assembled here) calls the host slots elk_slot (the kernel queue's), elk_top
# (the keyboard), elk_slot_a / elk_slot_c (the particles) inside it
ISR_ROOTS = ('irq_routine', 'elk_irq', 'elk_slot', 'elk_top', 'elk_slot_a', 'elk_slot_c')
ISR_EXITS = ()
ISR_EXTRA_WRITES = (0xFC,)
ISR_DATA_POINTERS = ()
INLINE_HELPERS = {}
SCREEN_POINTERS = ()
CROSS_CALLS = {}
CROSS_SCRATCH = ()
DECIMAL_ASSUME_CLEAR = True
OBJECTS = None
MOS_LO = 0xC000            # (no OS calls in the game; the engine's ENG_* calls are unresolved: everything)
MOS_WRITES = ()
# play_sound / play_sound2 (main RAM): 4 bytes of sound data follow the JSR; A X Y preserved, C = 1
INLINE_HELPERS = {'play_sound': ('iiii', 'AXY'), 'play_sound2': ('iiii', 'AXY')}
HELPER_OPAQUE = ('play_sound', 'play_sound2')
# patched calls and jumps: the label of the instruction -> the labels it can reach
PATCHED_TARGETS = {'kqs_jsr': ('kq_line', 'kq_cstep'), 'kqf_jsr': ('kq_line', 'kq_cstep'),
                   'kp_jsr': ('kp_u1', 'kp_u2', 'kp_open', 'kp_make'), 'kp_djmp': ('kp_dladder',),
                   'kql_go': ('kq_done', 'kqa_h1', 'kqa_h2', 'kqo_bc', 'kqo_da'),
                   'fr_go': ('fr_al', 'fr_od'), 'fl_go': ('f_done', 'fa_h1', 'fa_h2', 'fo_bc', 'fo_da')}
# the kernels' opcode toggles (LDA <-> JMP to a label the code reaches anyway): analysed as written
VOLATILE_AS_WRITTEN_FILES = ('src/kqk.6502', 'src/kq.6502', 'src/fused.6502')
# ASSUMPTION: in the plotters and kernels, patched absolute operands and pointer accesses reach only
# the screen, the sprite sheets, the dummy page and read-only tables (never a variable)
SMC_SCREEN_FILES = ('src/kqk.6502', 'src/kq.6502', 'src/fused.6502')
SMC_NOMEM_LABELS = ('ei_rd',)      # (the keyboard's read: an address in the keyboard's ROM slot)
