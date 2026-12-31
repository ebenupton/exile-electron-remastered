#!/usr/bin/env python3
"""gen.py: writes index.html, the explainer of the Electron Exile rebuild's memory layout (port4).

Everything is read from the snapshot in snap/ (copies of the last build's listings, symbols, logs and the disc image,
taken with snap.sh), never from build/ directly.  The regions of each bank are a data table here (REG): each row is
pinned to a label of the listings, so a rebuild that moves things either moves the row with it or fails the checks.
Run: python3 gen.py   (prints the consistency check, writes index.html and check.txt beside it)"""
import html, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SN = os.path.join(HERE, '..', '..', 'build', 'explainer', 'snap') + '/'
sys.path.insert(0, HERE)
from cov import listing, runs
E = html.escape
def rd(p, enc='latin-1'): return open(SN + p, encoding=enc).read()
def syms(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", rd(p))}
COMMIT = rd('commit.txt').strip()
MAPREPORT = rd('mapreport.txt').strip().split('\n')

# ---------------------------------------------------------------- the snapshot: images, labels, coverage
SSD = open(SN + 'bin/exile-min.ssd', 'rb').read()
CAT = []
for i in range(SSD[0x105] // 8):
    nm = SSD[8 + 8 * i:15 + 8 * i].decode().strip(); b = SSD[0x108 + 8 * i:0x110 + 8 * i]
    CAT.append(dict(name=nm, load=b[0] | b[1] << 8, exe=b[2] | b[3] << 8, len=b[4] | b[5] << 8 | ((b[6] >> 4) & 3) << 16, sec=b[7] | (b[6] & 3) << 8))
def disc(name):
    c = next(c for c in CAT if c['name'] == name); return SSD[c['sec'] * 256:c['sec'] * 256 + c['len']]
IMG = dict(game=disc('GAME'), hot=disc('SP'), tile=disc('PF'), spr=disc('AUX'))
LOWIMG = disc('LOW')
G, S, P, AX = syms('min/symbols.txt'), syms('sp/symbols.txt'), syms('pf/symbols.txt'), syms('pf/aux-symbols.txt')
def ln(path, pat):
    for i, l in enumerate(open(SN + path, encoding='latin-1')):
        if re.match(pat, l): return i
    raise SystemExit(f'{path}: no line matches {pat}')
M = 'min/compile.txt'; SPC = 'sp/compile.txt'
l_game0, l_game1 = ln(M, r'^\.game_start'), ln(M, r"^Saving file 'build/min/e/LOW.bin'")
l_ui0, l_ui1 = ln(M, r"^Saving file 'build/min/e/GAME.bin'"), ln(M, r"^Saving file 'build/min/e/AUXUI.bin'")
l_hot1 = ln(SPC, r"^Saving file 'build/sp/SP.bin'"); l_low1 = ln(SPC, r"^Saving file 'build/sp/SPLOW2.bin'")
def L(*parts):
    """the listing lines' coverage and labels; a label before a SKIP has no line of its own, so the build's symbol dump (tab) gives its address"""
    cov = set(); lab = {}
    for path, lo, hi, tab in parts:
        c, l = listing(SN + path, lo, hi); cov |= c
        for a, n, _ in l: lab.setdefault(n, tab.get(n, a))
    return cov, lab
COV = {}; LAB = {}
COV['game'], LAB['game'] = L((M, l_game0, l_game1, G))
COV['hot'], LAB['hot'] = L((SPC, 0, l_hot1, S))
COV['tile'], LAB['tile'] = L(('pf/compile.txt', 0, 10**9, P))
ELK = []
for l in rd('pf/elk.map').split('\n'):
    m = re.match(r'^(\w+)\s+00([0-9A-F]{4})\s+00([0-9A-F]{4})\s+00([0-9A-F]{4})', l)
    if m: ELK.append((m.group(1), int(m.group(2), 16), int(m.group(3), 16))); COV['tile'] |= set(range(int(m.group(2), 16), int(m.group(3), 16) + 1))
for n, a, z in ELK: LAB['tile']['EK_' + n] = a
COV['spr'], LAB['spr'] = L(('pf/aux.txt', 0, 10**9, AX), (SPC, l_low1, 10**9, S), (M, l_ui0, l_ui1, G))
COV['main'], LAB['main'] = L((M, 0, l_game0, G), (SPC, l_hot1, l_low1, S))
LAB['game'].update({k: v for k, v in G.items() if 0x8000 <= v < 0xC000 and k not in LAB['game']})
IPC = {m.group(1): m.group(2) for m in re.finditer(r'^(\w+)\s*=\s*(&[0-9A-F]+|\w+ [-+] \d+)', open(HERE + '/../../common/ipc.6502').read(), re.M)}
def ipc(n):
    v = IPC[n]
    if v.startswith('&'): return int(v[1:], 16)
    b, op, k = v.split(); return ipc(b) + (int(k) if op == '+' else -int(k))
TH_SPDRAW, TH_PFTARGET, TH_RET, IPCA, GATE6 = ipc('TH_SPDRAW'), ipc('TH_PFTARGET'), ipc('TH_RET'), ipc('IPC'), ipc('GATE6')
TH_AX, TH_PA, TH_MAP, TH_PA_END = ipc('TH_AX'), ipc('TH_PA'), ipc('TH_MAP'), ipc('TH_PA_END')
SPD = {m.group(1): int(m.group(2)) for m in re.finditer(r'^(\w+) = (\d+)', rd('sp/data.txt'), re.M)}
MX_LO, MX_HI, NHOT = SPD['MX_LO'], SPD['MX_HI'], SPD['SP_NHOT']

# ---------------------------------------------------------------- the regions (start, short name, kind, what it is / who uses it)
# kinds: c code, t timed (fixed-time) code, d constant tables, v state and variables (written at run time), i images,
#        e elkgame's own, x thunks and gates, f free, r unused but spoken for (pads, reserved gaps), s stack/OS
def R(bank, rows, end):
    out = []
    for st, name, kind, desc in rows:
        if isinstance(st, str):
            m = re.match(r'^(\w+)([-+]\d+)?$', st); a = LAB[bank].get(m.group(1))
            if a is None: raise SystemExit(f'{bank}: no label {m.group(1)}')
            a += int(m.group(2) or 0)
        else: a = st
        out.append([a, None, name, kind, desc])
    for i, r in enumerate(out):
        r[1] = (out[i + 1][0] if i + 1 < len(out) else end) - 1
        if r[1] < r[0]: raise SystemExit(f'{bank}: region {r[2]} at &{r[0]:04X} is not after the one before (or is empty)')
    return out
REG = {}
REG['game'] = R('game', [
 ('wall_base_y_lookup', 'common: wall tables', 'd', "<code>common</code> pass. <code>wall_base_y_lookup</code> first (its users keep its page and a low byte), then the other page-aligned tables of the pass."),
 ('has_object_been_fired', 'common: small routines', 'c', "Six short routines every part of the game calls: <code>has_object_been_fired</code>, <code>reduce_object_energy_by_one</code>, <code>increment_timers</code> (the random numbers), <code>copy_object_values_from_old</code>, <code>make_negative</code>, <code>make_positive</code>."),
 ('object_times_17', 'common: object_times_17', 'd', "Sixteen multiples of 17 and two bytes of padding to the page."),
 ('sprite_data_align', 'common: sprite tables', 'd', "The game's per-sprite tables, each 125 bytes, at a page's start: <code>sprite_data_align</code>, <code>sprite_height_lookup</code>, <code>sprite_offset_a_lookup</code>, and the first bytes of <code>sprite_offset_b_lookup</code>."),
 ('game_entry', 'entry', 'c', "<code>JMP min_start</code>: where the loader enters the game."),
 ('background_strip_cache_orientation', 'low: strip cache', 'v', "<code>low</code> pass: the original's tables and state in the original's order. Here the background strip cache (orientation, sprite)."),
 ('game_time', 'low: game state', 'v', "The clock, deaths, keys and items collected, teleport stores, the four water levels, pockets, weapon energy. The saved position is this block and the next six rows (&amp;383 bytes from <code>background_strip_cache_sprite</code> to <code>sprite_and</code>)."),
 ('object_stack_type', 'low: object stack', 'v', "The primary object stack: sixteen slots, one array per field (type, sprite, x, y, flags, palette, velocity, target, energy, timer, data pointer, extra)."),
 ('object_stack_hole', 'low: background objects data', 'v', "<code>background_objects_data</code>: one byte of state for each background object (doors, switches, nests)."),
 ('background_objects_type', 'low: background objects type', 'v', "Each background object's type."),
 ('secondary_object_stack_x', 'low: secondary stack', 'v', "Objects that have left the primary stack: 32 slots of x, y, type and energy, with the original's two checksum bytes and its counters."),
 ('sprite_and', 'low: screen offsets', 'v', "<code>sprite_and</code> and the eight <code>screen_offset_*</code> bytes: the last bytes of the saved block."),
 ('sound_max_channels', 'low: sound channel data', 'd', "The original's small sound tables."),
 ('function_table', 'low: function_table', 'd', "The key functions' addresses, low and high bytes. Three entries name routines in the bank directly (<code>move_right</code>, <code>move_left</code>, <code>move_down</code>)."),
 ('increment_game_time_X', 'low: clock and play_sound', 'c', "<code>increment_game_time</code> and the original's <code>play_sound</code>, which writes a sound's envelopes into the channel tables for the driver's tick."),
 ('game_paused', 'low: flags', 'v', "Single bytes: paused, scroll offsets, the man's object number, the water level at him, door and whistle flags."),
 ('get_object_distance_from_screen_centre', 'low: distance from centre', 'c', "<code>get_object_distance_from_screen_centre</code>, two more bytes of state and <code>restore_stack_pointer</code>."),
 ('process_keys', 'keys', 'c', "<code>hot</code> pass starts here. <code>process_keys</code>: the keys the slot read, turned into calls of the key functions; its tables and the jump list <code>p_kf_*</code>."),
 ('background_objects_range_minus_one', 'background object ranges', 'd', "Ten bytes the background-object search reads."),
 ('get_object_velocities', 'stacks: hits and moves', 'c', "<code>has_object_been_hit_by_other</code>, and the moves between the secondary and primary stacks (<code>push_near_objects_*</code>, <code>copy_object_onto_secondary_stack</code>)."),
 ('tp_dry', 'tp_dry', 'c', "The teleporting object's shrunk rectangle worked out without a plot. Brought back from main memory: there it was the warmest cold code."),
 ('p_es_st', 'plot skip memory', 'v', "Twelve arrays of sixteen: each slot's last plot (state, view count, position, sprite, palette, flags), so that an unchanged object's plot can be skipped."),
 ('change_display_mode', 'plot stubs', 'c', "What is left of the original's own plotter in the game: entries that now do nothing or little (<code>change_display_mode</code>, <code>is_object_offscreen</code>, <code>plot_background_square</code>)."),
 ('focus_on_player_maybe', 'camera', 'c', "<code>focus_on_player_maybe</code>, <code>refocus_on_player</code>, <code>elk_soff_done</code>: the scroll target the game publishes."),
 ('dbg_eor', 'background object search', 'c', "The hash search for a background object in a square, with the memo's fast way in."),
 ('determine_background', 'map generator', 'c', "<code>determine_background</code> and <code>calculate_background</code>: what is in a map square, as the original works it out (surface, mushrooms, the mapped area)."),
 ('funny_table_19a7', 'flags', 'v', "Five bytes: a table of three and two flags."),
 ('main_loop', 'main loop', 'c', "<code>main_loop</code> and the dispatch into an object's handler."),
 ('not_player3', 'object update, the rare ways', 'c', "Teleport squares, wind, the handler's call, the acceleration in line (<code>p_acy_*</code>, <code>p_acx_*</code>), explosion, removal."),
 ('process_objects', 'object update, first part', 'c', "<code>process_object</code> for each of the sixteen slots: timers, gravity, movement, the man's own cases, held objects, static objects."),
 ('plot_object', 'plot_object', 'c', "The game's side of a plot: the off-screen reject against the visibility view, the skip of unchanged objects, then <code>JSR TH_SPDRAW</code> into the spr bank."),
 ('get_object_gravity_flags', 'support and reserve', 'c', "<code>stop_supporting_objects</code>, <code>reserve_object</code> and its priorities."),
 ('create_jetpack_thrust', 'jetpack, small entries', 'c', "<code>create_jetpack_thrust</code>, the flash, <code>add_particles</code> (to <code>pq_push</code>), collision tests against bullets."),
 ('get_object_centre', 'angles and centres', 'c', "<code>get_angle_between_objects</code>, <code>calculate_angle</code>, <code>determine_velocities_from_angle</code>, centre deltas."),
 ('get_wall_start_7c_7f', 'get_wall_start', 'c', "Where a square's wall starts, with the memo's kept result."),
 ('is_this_object_damaged', 'energy and damage', 'c', "<code>is_this_object_damaged</code>, <code>gain_one_energy_point</code>, <code>get_sprite_from_velocity</code>, flips. (<code>scream_if_damaged</code> is in main memory.)"),
 ('pe_door_tbl', 'process_events', 'c', "Once a loop: maggots, the earthquake, the water levels (published to &amp;2F08 for the tile bank), stars, Triax, the clawed robots."),
 ('get_random_square_near_player', 'NPC helpers', 'c', "<code>find_a_target_and_fire_at_it</code>, <code>npc_targetting</code>, positions stored to the stack."),
 ('particle_stack', 'collision scratch', 'v', "Collision variables and the <code>object_type_ranges</code> table."),
 ('move_object_in_one_direction_with_given_velocity', 'move, maxes', 'c', "<code>move_object_in_one_direction_with_given_velocity</code>, <code>calculate_object_maxes</code>. (<code>move_object</code> and its siblings are in main memory.)"),
 ('dws_wrap', 'object collision, first part', 'c', "<code>determine_what_supporting</code>: each object against the others."),
 ('sup_c0', 'object collision, second part', 'c', "The support and overlap cases."),
 ('alter_velocity_in_collision', 'collision velocities', 'c', "<code>process_collision_velocities</code>, <code>do_momentum_exchange</code>."),
 ('move_right', 'key moves, whistles, water', 'c', "<code>move_right</code>, <code>move_left</code>, <code>move_down</code>, the booster, the whistles, <code>get_water_level_for_x</code>."),
 ('bullet_types', 'energy lookups', 'c', "Six bytes of bullet types, <code>lookup_and_store_object_energy</code>, <code>convert_object_to_range</code>."),
 ('do_object_wall_collisions', 'wall collisions: scan, widths', 'c', "<code>do_object_wall_collisions</code>: the squares an object touches, and the width loops with their self-modified compares."),
 ('from_do_wall_collision', 'wall collisions: response', 'c', "<code>do_wall_collision</code>."),
 ('retrieve_object_marker', 'move towards target', 'c', "<code>move_towards_target</code>, <code>speed_limit</code>, <code>seven_eights</code>."),
 ('prevent_overflow', 'convert object', 'c', "<code>convert_object_to_another</code>, <code>change_sprite</code>, <code>change_object_size</code>."),
 ('suck_or_blow_all_objects', 'suck, blow, energy', 'c', "<code>suck_or_blow_all_objects</code>, <code>give_minimum_energy</code>."),
 ('player_can_move', 'line of sight', 'c', "<code>is_object_close_enough</code>, <code>line_of_sight_without_obstructions</code>."),
 ('redraw_screen', 'redraw hook', 'c', "<code>redraw_screen</code>'s entry (the work is in main memory) and the end of the original's strip plotting."),
 ('do_player_stuff', 'the man', 'c', "<code>do_player_stuff</code> and the palettes of man-like objects. With it, since P75, what only he uses: <code>find_wall_underneath_y</code>, <code>bob_up_and_down</code>, his palette."),
 ('something_motion_related', 'NPC motion', 'c', "NPC motion helpers, small compares, <code>get_biggest_velocity</code>."),
 ('absorb_object', 'find a target', 'c', "<code>find_target</code>, <code>find_nearest_object</code>."),
 ('target_too_far', 'target and route', 'c', "<code>target_processing</code>, <code>choose_route_to_target</code>."),
 ('handlers_start', 'handlers: background objects', 'c', "Doors, the engine thruster, teleport beams, switches, wind, water, mushrooms; objects pulled in from the tertiary stack."),
 ('handle_cannon', 'handlers: cannon to birds', 'c', "Cannon, grenade, bullets, the imp, the birds and the mushroom ball. (Which handlers are in main memory, and what each costs there: <code>docs/history/byte-budget.md</code>.)"),
 ('bullet_with_particle_trail', 'handlers: bullets to chatter', 'c', "Trails, big fish, sucker, engine fire, red drop, robots, <code>thrust_towards_player</code>, Chatter's inactive case."),
 ('switch_effects', 'handlers: the man', 'c', "<code>switch_effects</code>, <code>handle_player_object</code>."),
 ('handle_door', 'handlers: doors', 'c', "<code>handle_door</code>."),
 ('handle_teleport_beam', 'handlers: beam to explosion', 'c', "The teleport beam, deadly sucker, turret and robots, nest dweller, <code>handle_explosion</code>. The source's hot pass ends here."),
 ('gf_up', 'glue: gfx_sync', 'c', "<code>game/gfx.6502</code>. <code><code>gfx_sync</code>: the top of every loop, the window's target given to the tile bank."),
 ('vw_make', 'glue: vw_make', 'c', "The visibility view at each refocus: the quick way, and the game's part of the long way (<code>main/vwe.6502</code>, in the bank because it runs in a third of the loops and pages nothing). Before it, since fin27, the window's own aim: <code>cm_*</code>, which follows the man (E85, E90)."),
 ('add_particle', 'glue: pq_push', 'c', "<code>game/part.6502</code>: a particle request written to the ring at &amp;2F80 for the spr bank's units."),
 ('snd_tick_g', 'glue: sound tick', 'c', "<code>game/sndg.6502</code>: the sound driver's tick as the tail runs it when the units have no room for it."),
 ('sq_gend', 'glue: the tick handed over', 'c', "What the tail's end and a field with nothing to draw do once they have paged this bank (<code>sq_gend</code>, <code>nx_g</code>); <code>sq_del</code>: the tick handed over to the long slot's units."),
 ('game_end', 'free', 'f', "Free. The interrupt's thunk and the gates are never run with this bank paged, so their place is free here."),
 (TH_SPDRAW, 'thunks', 'x', "The foreground's thunks, the same 37 bytes in the game, tile and hot banks: <code>TH_SPDRAW</code> &amp;BFDB, <code>TH_PFTARGET</code> &amp;BFEA, <code>TH_RET</code> &amp;BFF5."),
], 0xC000)

REG['hot'] = R('hot', [
 ('sp_start', 'entry vectors', 'c', "Four jumps: <code>sp_init</code>, <code>sp_act</code> (show, ensure, a loop's start), <code>sp_exec</code> (the tail's drawing), <code>sp_field</code>."),
 ('w_x', 'window and colour-table slots', 'v', "The window as this bank keeps it (<code>w_x</code>, <code>w_y</code>, <code>w_pa</code>) and <code>ct_a</code>, which sixteen colour tables are made."),
 ('bk_s', 'image pool: which image', 'v', "Which sprite is in each of the pool's four places (the rest of what is known of them: before <code>bf_get</code>)."),
 ('r576l', 'row tables', 'd', "576 times a row, low and high, for rows -6 to 25: a cell row's place in the ring."),
 ('sp_bank', 'bank number', 'v', "<code>sp_bank</code>."),
 ('ln_b', 'line loop: large images, blocks', 't', "<code>hot/ln.6502</code>. Nine blocks, a column each, unrolled, run along each line of a 16 by 32 image that has anything in it; the block after a span's last holds a jump."),
 (0x80CD, 'hot images: room 1', 'i', "Hot images placed in a gap by the generator (<code>hot/mksp.py</code> ROOMS)."),
 (0x80F3, 'stub entry, restart table', 'd', "<code>JMP sp_exec2</code> (the stub's entry in a field with no tail) and <code>sp_rw</code>, the five addresses the stub uses to restart an interrupted screen byte."),
 (0x8100, 'single variables', 'v', "110 bytes of single variables, laid out by <code>hot/mkvars.py</code>."),
 ('sprite_width_lookup', 'sprite size tables', 'd', "Copies of the game's width and height tables, 125 bytes each."),
 ('xs_stg', 'xs_stg, ct_used', 'c', "A sheet span's variables staged to page 1 before the thunk to the spr bank; is a colour table still in use."),
 (0x82C3, 'hot images: room 2', 'i', "More hot images, in the gap before the loops' page."),
 ('qu_y', 'line loops: upright', 'c', "<code>qu_*</code>: one cell row of a hot image exclusive-ored into the ring. All five loops are in one page."),
 ('qd_y', 'line loops: upside down', 'c', "<code>qd_*</code>: the same for an image drawn bottom up."),
 ('qh_nc', 'line loops: next cell row', 'c', "<code>qh_nc</code>, <code>qh_cell</code>: on to the image's next cell row."),
 ('qd_n', 'line loops: first lines', 'c', "<code>qd_n</code>: on to the next cell row, upside down."),
 ('ct_p', 'slot arrays', 'v', "<code>ct_p</code> (each colour table's palette), <code>D_c</code>, <code>D_b</code>, <code>D_lp</code>: one byte a slot."),
 ('jq_n', 'job queue', 'v', "The line-loop jobs: counters, then seven arrays of sixteen (<code>jq_sl</code> to <code>jq_c</code>). The tail queues cell rows here; the long slot's units draw them."),
 ('sp_data', 'hot images: pool', 'i', "The 544-byte pool, from the area's first page boundary, that the game fills with coloured sheet images as it publishes them (<code>hot/bf.6502</code>); and the hot images other than the man's block, each a plain rectangle at both pixel alignments, none crossing a page."),
 (MX_LO, "hot images: the man's block", 'i', "The man's sixteen images in one palette and nothing else. <code>mx_go</code> turns the whole block over to his other palette (&amp;3E and &amp;33) in place."),
 ('sp_sl', 'sheet rectangle table', 'd', "<code>sp_sl</code>, <code>sp_sh</code>: where each of the 125 sprites is in the spr bank's sheet."),
 ('sp_xt', 'hot image tables', 'd', "<code>sp_xt</code>; <code>sp_hx</code> (each sprite's first hot image); <code>sp_hs</code>, <code>sp_hp</code>, <code>sp_hl</code>, <code>sp_hh</code>: each hot image's sprite, palette and two addresses."),
 ('dw_hide', 'records: show and new', 'c', "<code>hot/plot.6502</code>, the blitter's front door. <code>dw_hide</code>, <code>dw_show</code>, <code>dp_new</code>: the rectangle the plot logic left, written as a record in world terms."),
 ('dp_new', 'a new record', 'c', "<code>dp_new</code>: a slot's pending record begun."),
 ('q_locate', 'records: publish', 'c', "<code>q_locate</code> to <code>dw_dn</code>: hot image, pool or sheet; the slot's pending record made, with its cost."),
 ('dw_mark', 'records: ensure', 'c', "<code>dw_mark</code>, <code>dw_ensure</code>: an unchanged object shown if it is not."),
 ('sj_rt', 'jobs: cell rows queued', 'c', "<code>sj_*</code>: an image's cell rows given to the long slot's queue instead of being drawn, a run of columns at a time; <code>qu_n1</code>: a row's own set-up."),
 ('x_span', 'x_span', 'c', "A span of a record."),
 ('cg_hit', 'colour tables', 'c', "<code>ql_cold</code>, <code>ct_get</code>: the colour table for a palette, made if none is kept."),
 ('bk_p', 'image pool: places', 'v', "The pool's places: palette, alignment, address, the sheet's own way for each."),
 ('bg_hit', 'image pool: code', 'c', "<code>hot/bf.6502</code>: <code>bf_get</code> finds an image in the pool or fills a free place a column at a time; <code>bg_fr</code>: is a place free, or may what stands still in it go back to the sheet? If none is free it waits and looks again; since fin35 it notes what was waiting <i>before</i> the look (E96)."),
 ('ln_nx', 'line loop: large images, the rest', 'c', "<code>ln_c</code> the cell rows, <code>ln_go</code> a span's set-up."),
 ('ln_mk', 'line loop: table maker', 'c', "<code>ln_mk</code>: each line's next that has anything, made when the image is filled into the pool."),
 ('sp_iq', 'restart of a screen byte', 'c', "<code>sp_iq</code>: an interrupt that fell between a line loop's read and its store of a screen byte sends it back to the byte's start."),
 ('sp_dr', "a loop's start", 'c', "<code>sp_dr</code>, <code>sp_act</code>: every op published two loops ago is drawn before the loop goes on."),
 ('mx_go', "the man's palette swap", 'c', "<code>mx_go</code>: may the man's block be turned over? The turn itself, which runs twice in a hundred thousand loops, is <code>mx_turn</code> in main memory."),
 ('R_cl', 'records', 'v', "Twelve arrays of 32 (two records a slot: drawn and pending), the queue <code>D_q</code>, <code>D_l</code>, <code>xl_h</code>, each record's cost <code>R_cs</code>."),
 ('sp_exec', 'executor: the queue', 'c', "<code>hot/dx.6502</code>. <code>sp_exec</code>, <code>xe_run</code>, <code>xr_*</code>: the dirty slots drawn in order within the tail's time."),
 ('xe_slot', 'executor: a slot', 'c', "<code>xe_slot</code>: the drawn record off, the pending one on."),
 ('xr_ci', 'executor: costs', 'c', "<code>xr_ci</code>: what a record costs to draw, in units of the tail's time."),
 ('xe_img', 'executor: an image', 'c', "<code>xe_img</code>: a record cut to the window's columns and the ring's rows."),
 ('xv_go', 'executor: visible lines first', 'c', "<code>xv_go</code>: what the window shows of an image drawn before the rest of it (E73)."),
 ('xi_rn', 'executor: runs of columns', 'c', "<code>xi_rn</code>, <code>xn_*</code>: cut by class, a run of columns at a time."),
 ('xe_cut', 'executor: column by column', 'c', "<code>xe_cut</code>."),
 ('xm_st', 'executor: strip tests', 'c', "<code>xm_st</code>, <code>xs_up</code>. (The scroll job's scan is in <code>xe_run</code>.)"),
 ('ss_f', 'sp_field', 'c', "The field's end as the tile bank reports it: the window's step taken into this bank's view."),
 ('xl_mk', 'the L job', 'c', "<code>xl_mk</code>: what a step uncovers of images already drawn."),
 ('sp_fgt', 'particle staging', 'c', "<code>hot/partf.6502</code>: the step and the clip staged to page 1 for the spr bank's particles."),
 ('kp_tbeg', 'timed: keyboard', 't', "Timed code starts (no branch may cross a page: <code>hot/tcheck.py</code>). Slot 7's keyboard way: the old columns copied, the read called in main memory, the summary bytes made."),
 ('eu_row', 'timed: rows for a unit', 't', "<code>eu_*</code>, <code>sr_*</code>: queued rows drawn in a unit's fixed time."),
 ('kb_keys', 'timed: keyboard, second part', 't', "Slot 7's: the columns copied, the summary bytes."),
 ('kb_slot', 'timed: slot dispatch', 't', "<code>ss_mv</code>, <code>ss_lq</code>, <code>ss_lf</code> (the long slot), <code>ss_6</code>, <code>ss_7</code>, <code>ss_8</code>."),
 (TH_AX, 'thunks to spr (TH_AX)', 'x', "<code>TH_SPAN</code>, <code>TH_CT</code>, <code>TH_ACT</code>: the same bytes in the hot and spr banks."),
 ('xl_tc', "scroll job: class test", 'c', "Has a record a byte column of the strip's class? Called by <code>xe_run</code>'s scan; here for the room."),
 (TH_PA, 'thunks to spr (TH_PA)', 'x', "The particles' and sound items' thunks: <code>TH_PO</code>, <code>TH_PFG</code>, <code>TH_PCL</code>, <code>TH_KJ</code>, <code>TH_PU</code>, <code>TH_PI</code>, <code>TH_SQ</code>."),
 ('xl_t2', "scroll job: second strip", 'c', "The same scan's test against the second strip."),
 (GATE6, 'gates', 'x', "The seven gates from the tile bank's slots. This bank's copy holds each gate's <code>JMP</code>; the bytes that only the tile bank's copy runs hold small tables here."),
 (IPCA, 'IPC', 'x', "The interrupt's thunk: <code>JSR ss_f</code>, then the tile bank paged again."),
 (TH_SPDRAW, 'thunks', 'x', "The foreground's thunks (the same 37 bytes as in the game bank)."),
], 0xC000)

REG['tile'] = R('tile', [
 ('EK_ENTRY', 'elkgame: entries', 'e', "elkgame's jump vectors, patched to the playfield's routines: init, frame, seek x, seek y, link."),
 ('EK_LOOP', 'elkgame: frame top', 'e', "The top of the frame: the hand-offs to slots 6, 7 and 8 and the palette writes."),
 ('EK_TABLES4', 'elkgame: small tables', 'e', "<code>GOFS</code>, <code>TOPMODE</code>, <code>W9TAB</code>, <code>W19TAB</code>, and the eight-byte delay loop."),
 ('pf_c8l', 'playfield in gap 2', 'c', "The playfield's code in a gap of the engine: step tables, <code>pf_seekx</code>, <code>pf_seeky</code>, <code>pf_link</code>, <code>pf_frame</code> and its end."),
 (0x80FE, 'lost field: the status', 'v', "<code>LOSTF</code> (E101, since fin39): the last status the engine read before the window's lock. Its clock flag is set only if a whole field went by unnoticed."),
 (0x80FF, 'free', 'f', "Free."),
 ('EK_LOOP2', 'elkgame: window line loops', 'e', "Sixteen 64-byte blocks (<code>bA0</code>-<code>bB7</code>), one for each phase of a window line, and the two line ends <code>gA</code>, <code>gB</code>. The padding between blocks is the engine's."),
 ('EK_TAILS', 'elkgame: raster lock', 'e', "<code>boot_sync</code> and <code>frame_tail</code>."),
 ('cj_dcl', 'playfield in gap 3', 'd', "Column-step tables and <code>pq_g</code>."),
 ('EK_VARIANTS', 'elkgame: line variants', 'e', "The variant line code the frame patches in."),
 ('EK_CODE', 'elkgame: frame code', 'e', "<code>build</code> (the column strip), <code>frame_irq</code>, <code>setup_frame</code>, <code>ula_apply</code>."),
 ('vj_rl', 'playfield in gap 4', 'd', "Vertical-step tables."),
 ('EK_TABLES', 'elkgame: tables', 'e', "<code>WRAPHI</code> (a page) and the by-phase tables; then the block, tail and hook address tables."),
 ('EK_VARS', 'elkgame: variables', 'v', "The engine's 28 bytes of state (window place, mode values, bank)."),
 ('pf_x', 'playfield variables', 'v', "The window <code>pf_x</code>, <code>pf_y</code>, the target, the job, the step's working bytes; with <code>pf_try</code> and other short routines among them."),
 ('pf_g1free', 'free', 'f', "Free."),
 ('pf_target', 'pf_target', 'c', "The game's entry by <code>TH_PFTARGET</code>, at a fixed address."),
 (0x8BFF, 'free', 'f', "Free."),
 ('EK_HBUF', 'elkgame: strip buffer', 'v', "<code>HBUF0</code>: the entering column's bytes for the window lines to store."),
 ('pf_start', 'step tables', 'd', "The playfield proper starts. Small tables and <code>pf_givu</code> (the long slot's time given to the hot bank)."),
 ('eng_tb', 'tiles: blocks', 'd', "<code>eng_tb</code>: each of 52 tiles as four blocks; <code>pf_kp</code>, the palettes; <code>pf_fr2</code>."),
 ('eng_bs0', 'tiles: block columns 0, 1', 'd', "Each block's four columns, 104 a sheet column."),
 ('c3_s', 'hidden-row tables, eq_add', 'c', "Tables for the three rows the window does not show, and small pieces."),
 ('eng_bs2', 'tiles: block columns 2, 3', 'd', "The other two lists of 104."),
 ('pt_bits', 'move tables', 'd', "A move as bits and deltas."),
 ('es_ca', 'tiles: column pixels', 'd', "Every distinct 8-line column of four pixels (256 of them): <code>es_ca</code> its first two pixels, <code>es_cb</code> its last two, a page a line."),
 ('es_pt', 'tiles: palette tables', 'd', "68 tables of 16 bytes."),
 ('vj_ct', 'cell mask, start-up code', 'c', "<code>vj_ct</code>, then routines that are not timed: <code>pf_cprows</code>, <code>pf_want</code>, <code>eq_fresh</code>, <code>pf_hb</code>."),
 ('gr_t', 'the grid', 'v', "<code>gr_t</code>, <code>gr_pl</code>, <code>gr_ph</code>: the map squares around the window, as tile and palette."),
 ('pf_sty', 'square tables, pf_give', 'd', "<code>pf_sty</code>, <code>pf_sfy</code> (a square's tile and mirrors) and <code>pf_give</code>, <code>pf_burn</code>."),
 ('pf_slot', 'the slot', 't', "<code>pf_slot</code>: the move the last tail chose, in fixed time."),
 ('cj_sb', 'column step: kernel', 't', "The column kernel and a cell row of it."),
 ('pf_jcol', 'column step: job', 't', "<code>pf_jcol</code>: the entering column's twenty rows decoded into the strip buffer; the leaving column's cells."),
 ('cz_l', 'column step: zeroing', 't', "The leaving column zeroed; the blank and burn ways of the same length."),
 ('vj_do', 'vertical step: rows', 't', "A vertical step of two lines: half a tile row decoded straight into the ring."),
 ('vj_half', 'vertical step: cells', 't', "The half row's cells and the four gap cells zeroed."),
 ('pf_tail', 'the tail', 'c', "<code>pf_tail</code>: what need not be timed. A new target taken, the next move chosen. Since fin34 the tail that takes a new target makes no vertical step of its own (it has the man's new place to draw), nor does the one after such a step; the slot makes a diagonal's lines instead (E94)."),
 ('pf_sqs', 'tail: squares', 'c', "<code>pf_sqs</code>, <code>pf_trim</code>: which map squares the grid needs."),
 ('pf_fill', 'tail: fill', 'c', "<code>pf_fill</code>: squares into the grid, each by the map lookup in the spr bank (<code>TH_MAP</code>)."),
 ('pf_plot', 'tail: a square', 'c', "<code>pf_plot</code>: the lookup's result into the grid."),
 ('pf_init', 'pf_init', 'c', "The start at a map square: the whole ring drawn."),
 ('pf_lnk', 'link', 'c', "<code>pf_lnk</code>, <code>pf_unl</code>: the hot bank's number written into the gates."),
 ('pf_slw', 'water split: code', 't', "<code>pf_water</code>, <code>pf_haw</code>, <code>pf_hcw</code>: the raster split at the waterline, which changes colour 8 partway down the window."),
 ('pw_reset', 'water, far steps', 'c', "<code>pw_reset</code>: the water's split put back; <code>pt_far</code>: is the window far behind?"),
 ('pw_ola', 'water variables', 'v', "The water's working bytes."),
 ('pw_p8', 'water split: tables', 'd', "Tables made by <code>tile/mkpf.py</code>: palette values, classes, line addresses."),
 (ipc('PF_AFT'), "the stub's work after the window", 'c', "<code>main/lwaft.6502</code>: what the display-end stub does with this bank paged: the window published, the tail or not. In main memory it ran at 1 MHz."),
 (G['pfa_end'], 'free', 'f', "Free."),
 ('pf_ki', 'palette index', 'd', "A palette byte's place in <code>pf_kp</code>, by table."),
 ('pf_tails', 'line tails', 't', "Sixteen 12-byte tails of the engine's window lines, placed here so that the water can patch two of them."),
 ('pf_tails+192', 'dummy tail', 'r', "Twelve bytes a patch goes to when the water does not need it."),
 ('pt_qe', "tail's entry, earthquake", 'c', "<code>pt_qe</code>: the tail's entry, with the earthquake's shake."),
 ('pf_wpage', "water's pages", 'd', "Two pages of step tables for the split, filled by <code>tile/mkpf.py</code>."),
 ('eq_rnd', 'eq_rnd', 'c', "The shake's own random move."),
 (TH_MAP, 'map thunk', 'x', "<code>TH_MAP</code>: pages the spr bank, calls its map lookup, pages this bank again. Its first 14 bytes are the same in both banks."),
 (0xBF3E, 'free', 'f', "Free."),
 ('pf_jcol_r', "slot jobs' entries", 't', "One page of entries, so that the slot's jump needs only a low byte."),
 (GATE6, 'gates', 'x', "The seven gates: this bank's copy holds <code>LDA #hot : STA &amp;FE05</code>; the hot bank's copy goes on."),
 (IPCA, 'IPC', 'x', "The interrupt's thunk: this copy's first store and final <code>RTS</code>."),
 (TH_SPDRAW, 'thunks', 'x', "The foreground's thunks."),
], 0xC000)

REG['spr'] = R('spr', [
 ('aux_map', 'map lookup: entry', 'c', "<code>AUX_MAP</code> at &amp;8000, the tile bank's entry, and its few variables."),
 ('dbg_post', 'map lookup: generator', 'c', "The game's own map code, cut from the source by <code>tile/mkpfmap.py</code>: the background-object search, <code>determine_background</code>, <code>calculate_background</code>."),
 ('setup_background_sprite_values_from_08_09', 'map lookup: sprite values', 'c', "A square's sprite, mirrors and palette."),
 ('background_palette_lookup', 'map lookup: tables', 'd', "Palettes, the background objects' tables, <code>background_lookup</code>, wall palettes."),
 ('map_data', 'the map', 'd', "The map's 1,024 bytes: the one copy. The tile bank's tail reads it through the lookup; the game reads single bytes by <code>rd_map</code> in main memory."),
 ('map_data+1024', 'lookup end', 'd', "Two bytes."),
 ('ax_lo', 'sheet loop: spans, upright', 'c', "<code>spr/ax.6502</code>. A span of a sheet image drawn through a colour table: the slow path for images not in the hot set. The cell set-up and the upright loop <code>u_*</code>."),
 ('ax_c1', 'free', 'f', "Free."),
 ('a_ctp', 'colour tables', 'v', "Sixteen tables of sixteen, interleaved, made on demand by <code>ax_ct</code>."),
 ('ax_data', 'the sheet', 'i', "86 images, one each of the sprites, in the game's own two-bits-a-pixel form."),
 ('ax_dend', 'sheet loop: entry', 'c', "<code>ax_span</code> (from <code>TH_SPAN</code>): a span set up, its direction patched in."),
 ('ax_hi', 'free', 'f', "Free."),
 ('kp_c', 'particles: kept pixels', 'v', "Each particle's screen address and the bits it changed, so it can be taken off."),
 ('kp_s', 'particles: table', 'v', "The particles: velocity, position, life, type."),
 ('pa_rol3', 'particles: byte tables', 'd', "Four pages: two rotations and two flag tables."),
 ('kp_tab', 'particles: kinds', 'd', "The game's particle kinds and three small tables."),
 ('kc_amod+16', 'pad', 'r', "Padding to the page."),
 ('pa_r5l', 'particles: variables', 'v', "A table of 64, then the clip, the request being made, the step's working bytes."),
 ('pa_forget', 'pa_forget', 'c', "The kept pixels in the cells a step takes are forgotten (from the hot bank's <code>sp_field</code> by <code>TH_PFG</code>)."),
 ('kf_cc', 'clip tables', 'v', "Two tables of 257 that the clip's forms fill."),
 ('pa_clpa', 'pa_clpa, pa_init', 'c', "The clip's forms made (<code>TH_PCL</code>); the particles' start."),
 ('kb_new', 'timed unit: new, open', 't', "A new pass; a request opened, second part."),
 ('kb_pads', 'timed unit: idle ways', 't', "The ways that do nothing, padded."),
 ('kb_unit', 'timed unit: step', 't', "A unit: what is due, then a particle's step, every way the same number of cycles."),
 ('kb_make', 'timed unit: make', 't', "A particle made, with its own random numbers."),
 ('kb_out', 'timed unit: take off', 't', "A dead particle's pixel taken off."),
 ('kb_open1', 'timed unit: open', 't', "A request opened, first part."),
 ('pl_start', 'plot logic: views, tables', 'v', "<code>spr/pl.6502</code>. The views <code>P_V*</code>, <code>P_A*</code>, <code>P_L*</code>, the plotter's sixteen bytes <code>pz</code>, limits, and copies of the two sprite size tables."),
 ('spr_po', 'plot logic: entry, views', 'c', "<code>spr_po</code> at &amp;AAB0 (from <code>TH_SPDRAW</code>) and <code>e_view</code>, which works the views out when the game's view count changes."),
 ('plot_sprite', 'plot logic: plot_sprite', 'c', "Exile's <code>plot_sprite</code> cut to what the logic reads: sizes, on or off the view, has the object changed. Ends in <code>TH_ACT</code> into the hot bank."),
 ('sp_eb', 'plot logic: dry plot', 'c', "<code>sp_eb</code>: an object whose old image need not be worked out."),
 ('tpr_loop', 'plot logic: teleport', 'c', "A teleporting object's rectangle shrunk, as the original."),
 ('ps_fast', 'plot logic: fast accept', 'c', "The commonest case decided early."),
 ('ax2_lo', 'sheet loop: up-down', 'c', "<code>spr/ax2.6502</code>: the up-down loop <code>d_*</code>, and <code>aq_2</code>, which puts an interrupted store right."),
 ('ax_bf', 'pool fill', 'c', "<code>ax_bf</code>: one column of a sheet image coloured into page 1 for the hot bank's pool (from <code>TH_CT</code>)."),
 (S['ax2_end'], 'free', 'f', "Free. The Supervisor's overlay uses everything from &amp;8A67 to here while it runs."),
 (0xB000, 'UI: control block', 'v', "<code>AUX_CTL</code>: the position's kind and state, has the game bank run, was the Supervisor entered from the game, the file's name."),
 (0xB020, 'unused', 'r', "Left for the control block."),
 ('aux_f9', 'UI: the way out', 'c', "<code>aux_f9</code>: SHIFT+f9. The position copied out, main memory wiped, the OS reset, <code>*RUN SUPER</code>."),
 ('kd_cn', 'sound items: piece 2', 't', "<code>spr/sndk.6502</code>: the sound tick cut into fixed-time items for the long slot's units. The divider's item."),
 ('sk_bo+4', 'free', 'f', "Free."),
 (0xB200, 'UI: copier', 'c', "<code>AUX_CP</code>: the image of the copier that runs at &amp;7F00."),
 ('sk_item', 'sound items: piece 1', 't', "<code>sk_item</code> at &amp;B25A (from <code>TH_SQ</code>): a channel's item, amplitude half, pitch half and level."),
 ('kc_nq+8', 'free', 'f', "Free."),
 (0xB400, 'saved position: state', 'v', "<code>AUX_P</code>: the game's state block, &amp;383 bytes."),
 (0xB783, 'unused', 'r', "The rest of the position's first kilobyte."),
 (0xB800, 'saved position: zero page', 'v', "Zero page &amp;00-&amp;DF at <code>AUX_P</code> + &amp;400."),
 (0xB8E0, 'unused, six bytes used', 'r', "&amp;B8F9-&amp;B8FE hold six more bytes of the position (the pan and four flags); the rest is unused."),
 ('ax_iq', 'colour-table maker', 'c', "<code>ax_iq</code> (was the sheet loop interrupted), the maker's variables and <code>ax_ct</code>."),
 ('kc_dc', 'sound items: piece 4', 't', "A short way and the items' variables."),
 ('sk_v+2', 'free', 'f', "Free."),
 (0xBA00, 'default position: state', 'v', "<code>AUX_D</code>: the first state of a new game, in the same form."),
 (0xBD83, 'unused', 'r', "As above."),
 (0xBE00, 'default position: zero page', 'v', "Its zero page."),
 (TH_AX, 'thunks to hot (TH_AX)', 'x', "The same bytes as the hot bank's."),
 (0xBF1A, 'free', 'f', "Free."),
 (TH_MAP, 'map thunk', 'x', "<code>TH_MAP</code>: this bank's copy."),
 (TH_PA, 'thunks to hot (TH_PA)', 'x', "The particles' and sound items' thunks, copied from the hot bank's build."),
 (TH_PA_END, "free", "f", "Free."),
 ('kd_ts', 'sound items: piece 3', 't', "The divider's end. In the gates' place, which this bank never runs."),
 ('kd_out+28', 'free', 'f', "Free."),
 (TH_SPDRAW, 'thunks', 'x', "The foreground's thunks. <code>TH_SPDRAW</code> pages this bank."),
], 0xC000)

REG['main'] = R('main', [
 (0x0000, "zero page: the game's", 'v', "&amp;00-&amp;DF is Exile's own zero page, unchanged. See the zero page table below."),
 (0x00E0, 'zero page: sound, tail', 'v', "The sound driver's bytes, <code>strip_axis</code> at &amp;E8, the tail's time left at &amp;FB."),
 (0x00FC, 'zero page: MOS', 's', "The MOS's interrupt entry saves A in &amp;FC."),
 ('snd_b_start', 'page 1: snd_w2', 'c', "<code>pm_nst</code> and <code>snd_w2</code> (the field's second sound write) at the foot of the stack page."),
 (0x0118, 'page 1: staged variables', 'v', "<code>xz_*</code>, <code>x_k</code>, <code>x_ct</code>: a sheet span staged by the hot bank for the spr bank. <code>PA_*</code>: the particles' step and clip, staged the same way."),
 (0x012F, 'stack', 's', "The stack. In some scenes it reaches down to &amp;0150 (<code>gate/glitch/used.sh</code>), so nothing may be put above the staged variables."),
 (0x0200, 'page 2: OS vectors', 's', "The OS's vectors. <code>IRQ1V</code> points at the stub."),
 ('cm_new', 'page 2: camera', 'c', "<code>cm_new</code>: after the game has put its camera on the man afresh (a teleport, a death) the window's aim is that camera; <code>gs_c</code> copies it; <code>cm_h</code>, how far the aim has followed the player's view keys. Six bytes at the end are unused."),
 ('snd_run', 'page 2: sound', 'c', "<code>snd_run</code>, <code>snd_tick</code>: the field's sound tick."),
 ('cm_pw', 'page 2: view keys, jumps', 'c', "<code>cm_pw</code>: once a loop, the window's aim half a square nearer where the view keys ask; <code>gs_jump</code>: the window put somewhere else at once. (<code>min_start</code>, which was here, runs from the loaded image and is not kept.)"),
 ('rd_y', 'page 2: variables', 'v', "<code>redraw</code>'s variables and <code>vw_make</code>'s leads and flags (<code>VM_ML</code> &amp;02D1)."),
 ('rd_b', 'page 2: rd_b', 'c', "A piece of <code>redraw</code>."),
 (0x0300, 'page 3: jumps', 'c', "<code>main/page3.6502</code>. <code>gs_r</code>: the rare ways of <code>gfx_sync</code>. The MOS does not use the page while the game runs; the loader fills it."),
 (0x0330, 'page 3: the aim', 'v', "<code>cm_*</code>: the window's aim, the way from the man to it, how long it still follows him."),
 ('cm_out', 'page 3: near the edge', 'c', "<code>cm_out</code>: the aim put where the man is a square inside the window."),
 ('lk_s', 'page 3: for the tile bank', 'c', "<code>lk_s</code>: the last lines of a scroll at half pace. <code>lk_t</code>: which byte of a column that is coming in would lie at &amp;7E07, to be kept black (a write to the ULA in the fetch shows that byte). Four bytes at the end are unused."),
 ('low_start', 'low: bank numbers', 'v', "<code>lw_gm</code>, <code>cur_bank</code>, <code>lw_pf</code>, <code>lw_sp</code> (<code>TH_HOME</code>, <code>TH_CUR</code>, <code>TH_PFB</code>, <code>TH_SPB</code>), <code>lw_b30</code>, the field count, the window's target <code>lw_tg</code>."),
 ('lw_kbd', 'low: keyboard read', 't', "<code>lw_kbd</code>: the fourteen columns of the matrix read in a fixed time. In main memory because the keyboard, when paged, hides every bank."),
 ('pf_start', 'low: pf_start', 'c', "The hot and tile banks started at a map square and linked."),
 ('splow2', 'low: f9_arm', 'c', "One byte of the hot bank's build, then <code>f9_arm</code> (SHIFT+f9's first piece)."),
 ('pu_tl', "low: particles in the tail", 'c', "<code>pu_tl</code> (E99, since fin38): when four requests or more wait, the field has time left and the game's loop is not long already, five of the particles' units run here, at the tail's end."),
 ('snd_w1', 'low: snd_w1, sq_end', 'c', "The field's sound write at a fixed time, called from the hot bank's slots; <code>sq_end</code>, the tail's end, which pages the game's bank and goes on there."),
 ('sndl_end', 'free', 'f', "Free."),
 ('cold_start', 'cold: sound tables', 'v', "The <code>cold</code> pass starts. The sound driver's envelope tables and channel state, at fixed places so that the spr bank's tick items can name them."),
 ('pk_hc', 'cold: keys, intro', 'c', "<code>pk_hc</code> and <code>intro2</code>."),
 ('object_sprite_lookup', 'cold: object tables', 'd', "Per-type tables: sprite, palette, gravity flags, the handler table (low and high)."),
 ('background_sprite_lookup', 'cold: background tables', 'd', "Background sprite, offset, palette and wall tables; the background objects' x and handler lookups."),
 ('pk_age', 'cold: short routines', 'c', "Rare runs: velocities set, teleport marks, <code>mx_go</code> (pages the hot bank), volume, f9."),
 ('object_handler_hi', 'cold: handler address table', 'd', "<code>object_handler_hi</code>, <code>object_handler_lo</code>."),
 ('not_player4', 'cold: outlined runs', 'c', "Rare runs cut out of hot routines (<code>o_b*</code>, <code>o_y*</code>), <code>accelerate_object</code>, damage and removal marks, <code>in_enemy_fire</code>."),
 ('get_object_x_y_to_tx_ty', 'cold: targets, weapons', 'c', "<code>get_object_x_y_to_tx_ty</code>, collision flag tables, <code>scroll_viewpoint</code>, weapon energy."),
 ('teleport_destinations_x', 'cold: small tables', 'd', "Teleport destinations, NPC and imp lookups."),
 ('toggle_door_locked_state', 'cold: the man\'s actions', 'c', "Doors, pick up, drop, throw, enemy fire, <code>create_child_object</code>, pockets, pause."),
 ('o_y04', 'cold: rare handlers 1', 'c', "Background objects from data, the unused handler, gargoyle, sucker tables."),
 ('o_b14', 'cold: rare handlers 2', 'c', "Maggot machine, slime, yellow ball, fluffy, grenade, capsule, destinator, flask, the teleport noise."),
 ('red_frogman', 'cold: rare handlers 3', 'c', "Frogman, tracer, bird, mushroom ball, crew member, Triax, Chatter."),
 ('switch_effects_table', 'cold: switches, nest', 'c', "<code>switch_effects_table</code>, the nest, the thruster, palette tables, <code>flash_palette_eor</code>, <code>rd_map</code> (pages the spr bank)."),
 ('port_deferred_helpers', 'cold: particles_add', 'd', "The last cold block of the source: what is kept of the original's particle tables."),
 ('rd_go', 'glue: redraw', 'c', "<code>main/redraw.6502</code>: <code>redraw_screen</code>'s squares: the leading strip by the original's rule when the view crossed a square from a low byte of 0 on one axis, else every square that entered (<code>rd_gen</code>, E102, since fin40)."),
 ('vm_fc_c', 'glue: rare gfx', 'c', "<code>main/gfxc.6502</code>: <code>p_es_forget</code>, <code>gs_far_c</code>, <code>pq_init</code>; a piece of <code>vw_make</code>; <code>snd_nr</code>."),
 ('sp_init', "hot bank's start-up", 'c', "<code>sp_init</code>, <code>po_init</code>, <code>kp_init</code>, and two rare executor routines (<code>xl_run</code>, <code>dl_rm</code>): the hot bank's code that need not be fast."),
 ('mx_turn', "the man's palette turn", 'c', "<code>hot/pot.6502</code>: the man's hot block turned over from one of his palettes' colours to the other's, by arithmetic. The hot bank calls it."),
 ('f9_save', 'f9_save, lw_clr, lw_ntx', 'c', "SHIFT+f9's second piece; the display end cleared after the window; the field with no tail."),
 ('lw_pp', 'glue: window published', 'c', "<code>main/wpub.6502</code>: the window's place written to &amp;2F30 at the window's exit."),
 (0x29BD, 'free', 'f', "Free."),
 ('lw_ix', "the interrupt's stub", 'c', "<code>main/low2.6502</code>: the exit, <code>lw_ep</code>, <code>lw_irq</code>, and <code>lw_iq</code>, which finds whether a screen byte was interrupted between its read and its store: the hot bank's <code>sp_iq</code> and the spr bank's <code>ax_iq</code> restart it."),
 ('p_ls_st', "the line of sight's memo", 'c', "<code>main/losmemo.6502</code>: game code in the room between the stub and the memo: the line of sight's start square kept in the operands of the code that uses it."),
 ('p_ls_s9+3', 'a lost field put right', 'c', "<code>main/lost.6502</code> (E101, since fin39). The machine's fields are 312 and 313 lines by turns and the engine keeps count by turning one bit a frame. If interrupts were ever off for a field and more, the bit may be the wrong way round and the window a line out: here one field is measured and the bit put right."),
 ('lo_9+3', 'free', 'f', "Free."),
 ('mm_x', 'square memo', 'v', "Nine tables of 128: the map generator's result for the last square at each of 128 places."),
 (0x2F00, 'shared page', 'v', "One writer a byte. See the table below."),
], 0x3000)

FREE_REPORT = {}   # the free bytes of each bank by tools/mapreport.py's own reckoning: back from each fixed place, over bytes no listing line assembles into
for l in MAPREPORT:
    m = re.match(r'  (game|tile|spr|hot|main): (\d+)', l)
    if m: FREE_REPORT[m[1]] = int(m[2])

# ---------------------------------------------------------------- the checks
CHK = []
def chk(ok, s): CHK.append(('ok  ' if ok else 'FAIL') + ' ' + s); return ok
def free_of(bank, kind='f'): return sum(z - a + 1 for a, z, n, k, d in REG[bank] if k == kind)
ALLOK = True
for bank in ('game', 'tile', 'spr', 'hot', 'main'):
    rs = REG[bank]; lo, hi = (0x8000, 0xC000) if bank != 'main' else (0, 0x3000)
    t = rs[0][0] == lo and rs[-1][1] == hi - 1 and all(rs[i][1] + 1 == rs[i + 1][0] for i in range(len(rs) - 1))
    ALLOK &= chk(t, f'{bank}: {len(rs)} regions tile &{lo:04X}-&{hi - 1:04X} with no gap or overlap')
    bad = []
    for a, z, n, k, d in rs:
        if k != 'f': continue
        if bank == 'main':
            if a < 0x400: continue
            img = LOWIMG[a - 0x400:z + 1 - 0x400]; cv = [x for x in range(a, z + 1) if x in COV[bank]]
            if any(img): bad.append(f'&{a:04X} holds bytes')
            # (main memory's free runs are written as zeros by the layout: listed, so only the image is tested)
        else:
            img = IMG[bank][a - 0x8000:z + 1 - 0x8000]
            if any(img): bad.append(f'&{a:04X} holds bytes')
            if any(x in COV[bank] for x in range(a, z + 1)): bad.append(f'&{a:04X} is assembled to')
    ALLOK &= chk(not bad, f'{bank}: every free row is zeros on the disc and no listing line assembles into it' + (': ' + '; '.join(bad) if bad else ''))
# the free bytes against mapreport.py: two reckonings, the rows named here and its scan back from each fixed place (runs of 4 bytes or more)
def free4(bank): return sum(z - a + 1 for a, z, n, k, d in REG[bank] if k == 'f' and z - a + 1 >= 4)
for bank in ('game', 'tile', 'spr', 'hot', 'main'):
    ALLOK &= chk(free4(bank) == FREE_REPORT[bank], f"{bank}: free rows of 4 bytes or more {free4(bank)}; tools/mapreport.py, by its own scan, {FREE_REPORT[bank]}; all free rows {free_of(bank)}" + (f"; unused but spoken for {free_of(bank, 'r')}" if free_of(bank, 'r') else ''))
PF_TOP = GATE6 - 77; span = [r for r in REG['tile'] if P['pf_end'] <= r[0] < PF_TOP]
# the thunks are the same bytes
t0 = IMG['game'][TH_SPDRAW - 0x8000:]
ALLOK &= chk(all(IMG[b][TH_SPDRAW - 0x8000:] == t0 for b in ('tile', 'hot')), f'thunks &{TH_SPDRAW:04X}-&BFFF: the same {len(t0)} bytes in the game, tile and hot banks')
SPR_TH_SAME = IMG['spr'][TH_SPDRAW - 0x8000:] == t0
ax_same = IMG['hot'][TH_AX - 0x8000:TH_AX - 0x8000 + 58] == IMG['spr'][TH_AX - 0x8000:TH_AX - 0x8000 + 58]
pa_same = IMG['hot'][TH_PA - 0x8000:TH_PA_END - 0x8000] == IMG['spr'][TH_PA - 0x8000:TH_PA_END - 0x8000]
map_same = IMG['tile'][TH_MAP - 0x8000:TH_MAP - 0x8000 + 14] == IMG['spr'][TH_MAP - 0x8000:TH_MAP - 0x8000 + 14]
ALLOK &= chk(map_same, 'TH_MAP: the first 14 bytes are the same in the tile and spr banks')
CHK.append(f"note the spr bank's copy of &BFDB-&BFFF on the disc {'is' if SPR_TH_SAME else 'is not'} the other three banks' (the loader writes the bank numbers into every copy); TH_AX on the disc {'the same' if ax_same else 'differs'} in hot and spr, TH_PA {'the same' if pa_same else 'differs'} (their immediates are the banks' numbers, written at start-up)")
# hot images: where their rectangles are, from the bank's own tables
H = IMG['hot']; hl, hh = LAB['hot']['sp_hl'] - 0x8000, LAB['hot']['sp_hh'] - 0x8000
addrs = [H[hl + i] | H[hh + i] << 8 for i in range(2 * NHOT)]
def within(a, z): return len({x for x in addrs if a <= x <= z})
rooms = [r for r in REG['hot'] if r[2].startswith('hot images')]
HOTWHERE = [(r[2], r[0], r[1], within(r[0], r[1])) for r in rooms]
ALLOK &= chk(sum(w[3] for w in HOTWHERE) == len(set(addrs)), f"hot images: {NHOT} images, {len(set(addrs))} distinct rectangles (two alignments each, equal ones shared), all inside the four image rows: " + ', '.join(f'{w[3]} in {w[0][12:]}' for w in HOTWHERE))
CHK.append(('ALL CHECKS PASS' if ALLOK else 'SOME CHECKS FAIL') + f' (snapshot of the build: {COMMIT})')
open(HERE + '/check.txt', 'w').write('\n'.join(CHK) + '\n')
print('\n'.join(CHK))

# ---------------------------------------------------------------- drawing
def T(x, y, s, size=13, anchor="start", weight=400, fill="currentColor", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{fill}" {extra}>{E(s)}</text>'
def RC(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" {extra}/>'
def LN(x1, y1, x2, y2, extra='stroke="currentColor" stroke-width="1"'):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" {extra}/>'
def svg(w, h, body, label, minw=0):
    st = f' style="min-width:{minw}px"' if minw else ""
    return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{E(label)}"{st}><defs><pattern id="hat" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="var(--m-f)"/><line x1="0" y1="0" x2="0" y2="6" stroke="var(--tail)" stroke-width="2.2"/></pattern></defs>{body}</svg>'
MONO = 'font-family="var(--mono)"'
FILL = dict(c="var(--game)", t="var(--exact)", d="var(--m-u)", v="var(--aux)", i="var(--m-h)", e="var(--win)", x="var(--accent2)", f="url(#hat)", r="var(--m-s)", s="var(--m-z)")
KNAME = dict(c="code", t="fixed-time code", d="constant tables", v="state and variables", i="images", e="elkgame", x="thunks and gates", f="free", r="unused, spoken for", s="stack and OS")
def sw(k):
    if k == 'f': return '<span class="sw fr"></span>'
    return f'<span class="sw" style="background:{FILL[k]}"></span>'
LEGEND = '<p class="legend">' + ' '.join(f'<span class="lg">{sw(k)}{KNAME[k]}</span>' for k in 'ctdviexfrs') + '</p>'

def bar(regs, lo, hi, x, ytop, height, bw=44, lw=330, title=None, minlab=0):
    """One to-scale column, low addresses at the top, labels to the right with leader lines"""
    b = []; sc = height / (hi - lo)
    if title: b.append(T(x, ytop - 10, title, 13, "start", 700))
    labs = []
    for a, z, n, k, d in regs:
        if z < lo or a >= hi: continue
        a2, z2 = max(a, lo), min(z, hi - 1)
        ya = ytop + (a2 - lo) * sc; hh = (z2 + 1 - a2) * sc
        b.append(RC(x, ya, bw, max(hh - 0.5, 0.7), FILL[k]))
        if a >= lo and (z - a + 1) >= minlab: labs.append((ya + hh / 2, a, z, n, k))
        elif a < lo: labs.append((ya + hh / 2, a, z, n + ' (continued)', k))
    labs.sort(); n_ = len(labs); step = 13.2
    ys = [l[0] + 4 for l in labs]
    for i in range(1, n_): ys[i] = max(ys[i], ys[i - 1] + step)
    over = (ys[-1] - (ytop + height + 4)) if ys else 0
    if over > 0:
        ys[-1] -= over
        for i in range(n_ - 2, -1, -1): ys[i] = min(ys[i], ys[i + 1] - step)
    for (yc, a, z, n, k), yy in zip(labs, ys):
        b.append(f'<path d="M{x + bw + 1:.1f},{yc:.1f} L{x + bw + 12:.1f},{yy - 4:.1f} L{x + bw + 17:.1f},{yy - 4:.1f}" fill="none" stroke="var(--muted)" stroke-width="0.8"/>')
        b.append(T(x + bw + 20, yy, f"&{a:04X}", 10.5, "start", 600, "var(--muted)", MONO))
        b.append(T(x + bw + 60, yy, n, 11.5, "start", 600 if k == 'f' else 400, "var(--tail)" if k == 'f' else "currentColor"))
        b.append(T(x + bw + lw, yy, f"{z - a + 1:,}", 10.5, "end", 400, "var(--muted)", MONO))
    b.append(T(x - 5, ytop + 9, f"&{lo:04X}", 10, "end", 400, "var(--muted)", MONO))
    b.append(T(x - 5, ytop + height, f"&{hi - 1:04X}", 10, "end", 400, "var(--muted)", MONO))
    b.append(f'<rect x="{x:.1f}" y="{ytop:.1f}" width="{bw}" height="{height:.1f}" fill="none" stroke="currentColor" stroke-width="0.8"/>')
    return ''.join(b)

def bankfig(bank, title, lo=0x8000, hi=0xC000, cut=None, H=1000):
    regs = REG[bank]; cut = cut or (lo + hi) // 2
    # the bar is split in two columns so that every region's label has room
    n1 = sum(1 for r in regs if r[0] < cut); n2 = len(regs) - n1
    need = max(n1, n2) * 13.2 + 20
    h1 = max(H * (cut - lo) / (hi - lo) * 2, 300); h1 = max(h1, need if n1 >= n2 else 0)
    hh = max(H, need)
    body = bar(regs, lo, cut, 52, 34, hh, title=f'&{lo:04X}-&{cut - 1:04X}') + bar(regs, cut, hi, 532, 34, hh * (hi - cut) / (cut - lo), title=f'&{cut:04X}-&{hi - 1:04X}')
    return svg(960, hh + 50, body, f'{title}: every region to scale, low addresses at the top, in two columns.', 880)

GROUPS = {   # for the overview: coarse groups (first region's name -> label), by bank
 'game': [('common: wall tables', 'common tables'), ('low: strip cache', "low: the original's state and tables"), ('keys', "hot: Exile's hot routines"), ('handlers: background objects', 'hot: object handlers'), ('glue: gfx_sync', 'glue: gfx_sync, vw_make, pq_push, sound tick'), ('free', 'free'), ('thunks', 'thunks &BFDB')],
 'tile': [('elkgame: entries', 'elkgame: frame, raster lock, window lines, slots'), ('step tables', 'tiles'), ('cell mask, start-up code', 'the grid, start-up'), ('the slot', 'slot, column and vertical steps (fixed time)'), ('the tail', 'the tail, init'), ('water split: code', 'water split, line tails'), ('map thunk', "map thunk, slot jobs' entries, gates, thunks")],
 'spr': [('map lookup: entry', 'map lookup and the map'), ('sheet loop: spans, upright', 'sheet loop, colour tables'), ('the sheet', 'the sheet: 86 images'), ('particles: kept pixels', 'particles: tables'), ('timed unit: step', 'particles: timed unit'), ('plot logic: views, tables', "plot logic, vw_make's part"), ('free', 'free'), ('UI: control block', 'UI area: way out, positions, sound items'), ('thunks to hot (TH_AX)', 'thunks')],
 'hot': [('entry vectors', 'vectors, tables, variables'), ('line loops: upright', 'line loops'), ('slot arrays', 'job queue'), ('hot images: pool', 'hot images: pool'), ("hot images: the man's block", "hot images: the man's block"), ('sheet rectangle table', 'image tables'), ('records: show and new', 'record building'), ('records', 'records'), ('executor: the queue', 'executor, sp_field'), ('timed: keyboard', 'timed code'), ('thunks to spr (TH_AX)', 'thunks, gates')],
}
def coarse(bank):
    regs = REG[bank]; names = [r[2] for r in regs]; out = []
    idx = []
    for nm, lab in GROUPS[bank]:
        i = names.index(nm) if nm != 'free' else max((r[1] - r[0], j) for j, r in enumerate(regs) if r[3] == 'f')[1]
        idx.append((i, lab))
    idx.sort()
    for j, (i, lab) in enumerate(idx):
        end = regs[idx[j + 1][0]][0] - 1 if j + 1 < len(idx) else 0xBFFF
        k = regs[i][3]
        out.append((regs[i][0], end, lab, k))
    return out

def overview():
    b = []; W = 1240
    # the 64K as the CPU sees it: 1 px = 100 bytes
    sc = 1 / 100.0; x0, y0, bw = 70, 46, 70
    def Y(a): return y0 + a * sc
    cpu = [(0x0000, 0x0100, 'zero page', 's', 1), (0x0100, 0x0200, 'stack', 's', 1), (0x0200, 0x3000, 'main memory: cold code and data', 'c', 1),
           (0x3000, 0x8000, 'the screen ring', 'e', 1), (0x8000, 0xC000, 'one of four banks', 'i', 2), (0xC000, 0x10000, 'OS ROM (&FExx: the ULA)', 's', 2)]
    b.append(T(x0, y0 - 28, 'What the CPU sees', 14, 'start', 700))
    b.append(T(x0, y0 - 12, '64K, 100 bytes a pixel', 11, 'start', 400, 'var(--muted)'))
    for a, z, n, k, mhz in cpu:
        b.append(RC(x0, Y(a), bw, (z - a) * sc - 0.6, FILL[k]))
        if a not in (0x0100, 0x0200): b.append(T(x0 - 6, Y(a) + 10, f'&{a:04X}', 10, 'end', 400, 'var(--muted)', MONO))
    b.append(T(x0 - 6, Y(0x10000), '&FFFF', 10, 'end', 400, 'var(--muted)', MONO))
    lab = [(0x1800, 'main memory'), (0x5800, 'screen ring'), (0xA000, 'paged bank'), (0xE000, 'OS ROM, ULA')]
    for a, s in lab: b.append(T(x0 + bw + 8, Y(a) + 4, s, 12))
    # speed bracket
    xs = x0 + bw + 104
    def br(a, z, s, col):
        b.append(LN(xs, Y(a) + 1, xs, Y(z) - 2, f'stroke="{col}" stroke-width="3"'))
        b.append(T(xs + 8, Y(a) + (Y(z) - Y(a)) * 0.3 + 4, s, 12, 'start', 700, col))
    br(0, 0x8000, '1 MHz', 'var(--tail)'); br(0x8000, 0x10000, '2 MHz', 'var(--exact)')
    # main memory enlarged: &0000-&2FFF at 1 px = 24 bytes
    mx, msc = 330, 1 / 24.0
    def MY(a): return y0 + a * msc
    b.append(T(mx, y0 - 28, 'Main memory &0000-&2FFF', 14, 'start', 700)); b.append(T(mx, y0 - 12, '24 bytes a pixel', 11, 'start', 400, 'var(--muted)'))
    mg = [(0x0000, 0x0100, 'zero page', 'v'), (0x0100, 0x0200, 'stack; staged variables', 's'), (0x0200, 0x0300, 'OS vectors; camera; sound', 'c'), (0x0300, 0x0400, 'page 3: camera', 'c'),
          (0x0400, 0x0518, 'low: bank numbers, keyboard read', 't'), (0x0518, G['cold_x_end'], "cold: the game's cold pass", 'c'), (G['cold_x_end'], LAB['main']['snd_nr'] + 14, 'cold glue', 'c'),
          (LAB['main']['snd_nr'] + 14, 0x2800, 'free', 'f'), (0x2800, LAB['main']['lw_ix'], "hot bank's start-up, no-tail field", 'c'), (LAB['main']['lw_ix'], 0x2A80, "the interrupt's stub", 't'),
          (0x2A80, 0x2F00, 'square memo', 'v'), (0x2F00, 0x3000, 'shared page', 'v')]
    last = -99
    for a, z, n, k in mg:
        b.append(RC(mx, MY(a), 56, max((z - a) * msc - 0.6, 0.8), FILL[k]))
        yy = max(MY(a) + min((z - a) * msc / 2, 12) + 4, last + 14); last = yy
        b.append(f'<path d="M{mx + 57},{MY(a) + min((z - a) * msc / 2, 8):.1f} L{mx + 66},{yy - 4:.1f}" stroke="var(--muted)" stroke-width="0.8" fill="none"/>')
        b.append(T(mx + 69, yy, f'&{a:04X}', 10.5, 'start', 600, 'var(--muted)', MONO)); b.append(T(mx + 109, yy, n, 12, 'start', 600 if k == 'f' else 400, 'var(--tail)' if k == 'f' else 'currentColor'))
    b.append(f'<path d="M{x0 + bw},{Y(0):.1f} H{xs + 56} L{mx - 4},{MY(0):.1f} M{x0 + bw},{Y(0x3000):.1f} H{xs + 56} L{mx - 4},{MY(0x3000):.1f}" stroke="var(--muted)" stroke-width="0.8" stroke-dasharray="3 3" fill="none"/>')
    # the four banks, side by side, behind &8000-&BFFF: 1 px = 30 bytes
    bx0, bsc, by0 = 330, 1 / 30.0, y0 + 0x3000 * msc + 86
    b.append(T(bx0, by0 - 28, 'Behind &8000-&BFFF: four banks of 16K, one paged at a time', 14, 'start', 700)); b.append(T(bx0, by0 - 12, '30 bytes a pixel; low addresses at the top', 11, 'start', 400, 'var(--muted)'))
    order = [('game', 'game (bank 4)'), ('tile', 'tile (bank 6)'), ('spr', 'spr (bank 7)'), ('hot', 'hot (bank 5)')]
    colw = 226
    for i, (bank, ttl) in enumerate(order):
        cx = bx0 + i * colw
        b.append(T(cx, by0 + 12, ttl, 13, 'start', 700))
        last = -99
        for a, z, n, k in coarse(bank):
            ya = by0 + 22 + (a - 0x8000) * bsc; hh = (z + 1 - a) * bsc
            b.append(RC(cx, ya, 30, max(hh - 0.6, 0.8), FILL[k]))
            words, line, out = n.split(), '', []
            for w_ in words:
                if len(line) + len(w_) > 25 and line: out.append(line); line = w_
                else: line = (line + ' ' + w_).strip()
            out.append(line)
            yy = max(ya + min(hh / 2, 10) + 4, last + 14)
            b.append(f'<path d="M{cx + 31},{ya + min(hh / 2, 8):.1f} L{cx + 38},{yy - 4:.1f}" stroke="var(--muted)" stroke-width="0.8" fill="none"/>')
            for j, o in enumerate(out): b.append(T(cx + 41, yy + j * 13, o, 11.5, 'start', 600 if k == 'f' else 400, 'var(--tail)' if k == 'f' else 'currentColor'))
            last = yy + (len(out) - 1) * 13
        b.append(f'<rect x="{cx}" y="{by0 + 22}" width="30" height="{0x4000 * bsc:.1f}" fill="none" stroke="currentColor" stroke-width="0.8"/>')
    b.append(f'<path d="M{x0 + bw},{Y(0x8000):.1f} H{xs + 56} L{bx0 - 14},{by0 + 22:.1f} M{x0 + bw},{Y(0xC000):.1f} H{xs + 56} L{bx0 - 14},{by0 + 22 + 0x4000 * bsc:.1f}" stroke="var(--muted)" stroke-width="0.8" stroke-dasharray="3 3" fill="none"/>')
    Hh = by0 + 22 + 0x4000 * bsc + 24
    return svg(W, max(Hh, Y(0x10000) + 20), ''.join(b), 'The 64K address space, main memory enlarged, and the four 16K banks drawn side by side behind &8000 to &BFFF.', 1080)

def fieldfig():
    """What is paged in each part of a field (schematic: not to scale)"""
    W = 1000; b = []; x0 = 20
    parts = [('display end', 'stub', 'main', 100), ('long slot', 'step, or units', 'tile, hot, spr', 160), ('slots 6, 7, 8', 'units, keyboard', 'tile, hot, spr', 130),
             ('window', 'line loops', 'tile', 180), ('tail', 'squares, sp_field', 'tile, spr, hot', 120), ('drawing', 'executor', 'hot, spr', 130), ('foreground', "Exile's logic", 'game, spr, hot, tile', 160)]
    x = x0; y = 40
    for n, what, banks, w in parts:
        fg = n in ('foreground',); col = 'var(--game)' if fg else 'var(--tail)' if n in ('tail', 'drawing') else 'var(--win)' if n == 'window' else 'var(--exact)'
        ink = 'var(--winink)' if n == 'window' else 'var(--on)'
        b.append(RC(x, y, w - 2, 46, col)); b.append(T(x + 6, y + 19, n, 13, 'start', 700, ink)); b.append(T(x + 6, y + 36, what, 11.5, 'start', 400, ink))
        b.append(T(x + 6, y + 64, banks, 12, 'start', 600))
        x += w
    b.append(T(x0, y - 12, 'One field, in order (not to scale). Below each part: the banks paged during it, the first named being the one it starts in.', 12, 'start', 400, 'var(--muted)'))
    b.append(LN(x0, y + 76, x0 + 690 - 2, y + 76, 'stroke="var(--exact)" stroke-width="2"')); b.append(T(x0, y + 92, 'interrupts off: plain writes of &FE05', 12, 'start', 400, 'var(--muted)'))
    b.append(LN(x0 + 690, y + 76, x - 2, y + 76, 'stroke="var(--game)" stroke-width="2"')); b.append(T(x0 + 690, y + 92, 'interrupts on: cur_bank written first', 12, 'start', 400, 'var(--muted)'))
    return svg(W, 140, ''.join(b), 'The parts of a field in order and the banks paged during each.', 760)

# ---------------------------------------------------------------- tables
def regtable(bank):
    rows = []
    for a, z, n, k, d in REG[bank]:
        cls = ' class="fr"' if k == 'f' else ' class="un"' if k == 'r' else ''
        rows.append(f'<tr{cls}><td class="a">&amp;{a:04X}</td><td class="a">&amp;{z:04X}</td><td class="n">{z - a + 1:,}</td><td class="nm">{sw(k)}{E(n)}</td><td>{d}</td></tr>')
    return '<div class="scroll"><table class="reg"><thead><tr><th>start</th><th>end</th><th>bytes</th><th>region</th><th>what it is, who uses it</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>'
def table(head, rows, cls=''):
    return f'<div class="scroll"><table class="{cls}"><thead><tr>' + ''.join(f'<th>{h}</th>' for h in head) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td{" class=n" if isinstance(c, int) else ""}>{f"{c:,}" if isinstance(c, int) else c}</td>' for c in r) + '</tr>' for r in rows) + '</tbody></table></div>'
def kindsum(bank):
    t = {}
    for a, z, n, k, d in REG[bank]: t[k] = t.get(k, 0) + z - a + 1
    return t

# areas of the game source
ST = []
for l in rd('min/streams.txt').split('\n'):
    m = re.match(r'\s*(\d+)\s+(\d+)-\s*(\d+)\s+(\w+)\s+(\w+)\s*(falls)?\s*(.*)', l)
    if m: ST.append((m.group(4), m.group(5), bool(m.group(6)), m.group(7).split()))
def nblocks(area): return sum(1 for s in ST if s[0] == area)
A_COMMON = (0x8000, LAB['game']['game_entry']); A_LOW = (LAB['game']['background_strip_cache_orientation'], LAB['game']['process_keys'])
A_HOT = (LAB['game']['process_keys'], LAB['game']['gf_up']); A_GLUE = (LAB['game']['gf_up'], G['game_end']); A_COLD = (G['cold_start'], G['cold_x_end'])
cold = sorted((G[s[3][0]], s[3][0], s[1]) for s in ST if s[0] == 'lowhot' and s[3] and s[3][0] in G and not s[2])
coldsz = sorted(((cold[i + 1][0] if i + 1 < len(cold) else G['cold_x_end']) - a, n, a, k) for i, (a, n, k) in enumerate(cold))[::-1]
COLD_CODE = sum(s for s, n, a, k in coldsz if k == 'code'); COLD_DATA = sum(s for s, n, a, k in coldsz if k == 'data')

ZP = [
 ('&amp;00-&amp;17', "the game's", 'Map square scratch (<code>square_sprite</code>, <code>square_orientation</code>), the held object\'s place, the current object\'s extra, timer, target and energy.', 'game; spr plot logic reads the timers'),
 ('&amp;18-&amp;36', "the game's", 'Wall collision results, water, NPC flags, the stack pointer\'s copy, the flash counter, gun aim.', 'game'),
 ('&amp;37-&amp;56', "the game's", '<code>this_object_*</code>: the object being updated, new and old values side by side (angle, weight, size, velocity, x, y).', 'game writes; spr plot logic and hot record building read'),
 ('&amp;57-&amp;5A', 'visibility view', '<code>VW_XL</code>, <code>VW_X</code>, <code>VW_YL</code>, <code>VW_Y</code>: the view the logic tests objects against. Was the plotter\'s scratch.', 'written only by <code>vw_make</code>; read by <code>plot_object</code>, the particles\' cull, the spr bank\'s <code>e_view</code>'),
 ('&amp;5B-&amp;5F', 'plot logic to hot bank', '<code>SH_FLIP</code>, <code>SH_TW</code>, <code>SH_TH</code>, <code>SH_TA</code>, <code>SH_TB</code>: the new image\'s way round and a teleporting object\'s shrunk rectangle.', 'spr plot logic writes; hot <code>dw_show</code> reads'),
 ('&amp;60', '<code>ev_g</code>', 'The view count when the plot logic last worked out its views.', 'spr plot logic; <code>po_init</code> in main memory makes it stale'),
 ('&amp;61-&amp;76', "the game's", 'The original plotter\'s remaining bytes; <code>skip_sprite_calculation_flags</code>; the object\'s flags, palette and sprite, new and old.', 'game writes; spr plot logic reads and writes the skip flags'),
 ('&amp;77-&amp;A5', "the game's", 'Collision counts, support deltas, centres, <code>screen_address</code>, <code>square_x</code>, <code>square_y</code>, the <code>zp_various_*</code> scratch, <code>map_address</code>.', 'game; the spr bank\'s map lookup uses the same addresses in the tail'),
 ('&amp;AA-&amp;BF', "the game's", '<code>current_object</code>, <code>plotter_x</code>, velocities and angle scratch, the man\'s daze counters, object data pointers.', 'game; spr plot logic leaves <code>plotter_x</code>'),
 ('&amp;C0-&amp;DF', "the game's", 'The loop counters, the scroll target <code>target_square_*</code> and its velocity, timers, <code>object_held</code>, the man\'s angle and facing.', 'game; the target is what the game publishes'),
 ('&amp;E0-&amp;E7', 'sound driver', '<code>snd_susp</code>, <code>snd_sync</code>, <code>snd_n</code> (whether a channel ticked), <code>snd_rnd</code>, <code>snd_used</code>, the choice, the second divider.', 'driver; hot executor reads <code>snd_n</code>'),
 ('&amp;E8', '<code>strip_axis</code>', 'The game\'s: which axis the background strip steps.', 'game'),
 ('&amp;E9-&amp;F3', 'sound driver', 'Noise bit tables, <code>snd_s1</code>, <code>snd_wx</code>, <code>snd_q</code>.', 'driver'),
 ('&amp;F4', 'MOS', 'The MOS\'s copy of the paged ROM number. Left alone.', '-'),
 ('&amp;F5-&amp;F9', 'sound driver', '<code>snd_ls</code> (four bytes, <code>snd_last</code> at &amp;F7), <code>snd_act</code> at &amp;F9 (a channel may be sounding).', 'driver; <code>play_sound</code> sets <code>snd_act</code>'),
 ('&amp;FB', '<code>xb</code>', 'The tail\'s time left, in 64-cycle units. In zero page so that the stub can zero it.', 'hot executor; stub'),
 ('&amp;FC', 'MOS', 'A, saved by the MOS\'s interrupt entry.', 'MOS; stub restores from it'),
]
SH = [
 ('&amp;2F00', '<code>AX_BANK</code>', "the loader's <code>ld_go</code>", "<code>rd_map</code> in main memory", "The spr bank's number."),
 ('&amp;2F01', '<code>LW_WW</code>', "hot bank (its variable <code>W_w</code> lives here)", "the stub's <code>lw_ntx</code>; the game's <code>mx_sync</code>", "Not 0: a slot is dirty. Lets a field or a loop skip the hot bank."),
 ('&amp;2F02', '<code>LW_PRE</code>', "the stub's <code>pm_nst</code>", "measurement", "Display ends that found the tail's drawing under way."),
 ('&amp;2F03', '<code>SQ_N</code>', "<code>sq_end</code> / <code>sq_del</code> set it", "the long slot's units count it down", "Sound tick items owed to the next long slot (0, 1 or 5)."),
 ('&amp;2F04', '<code>LW_XD</code>', "hot <code>sp_field</code> (0 from the stub in a field with no tail)", "the next long slot", "Lines of the vertical step the next long slot makes."),
 ('&amp;2F06', '<code>LW_VS</code>', "the display-end stub counts every field", "the game's <code>vs_wait</code> zeroes it", "Display ends since the game last waited for two: the original's minimum of two fields a loop."),
 ('&amp;2F05', '<code>MX_ST</code>', "hot bank", "the game's <code>mx_sync</code>", "Bit 7: the man's block is in palette &amp;33."),
 ('&amp;2F06', '<code>PQ_PS</code>', "not determined", "not determined", "Named in <code>docs/engine-api.md</code>; its definition was not found in the sources read for this page."),
 ('&amp;2F08-&amp;2F0F', '<code>WL_L</code>, <code>WL_H</code>', "game (<code>process_events</code>)", "tile bank's water split", "The four ranges' water levels, low bytes then high."),
 ('&amp;2F10', '<code>WL_SEQ</code>', "game", "tile bank", "Odd while the game writes a pair."),
 ('&amp;2F11', '<code>FL_W</code>', "game", "the stub, for the tile bank", "The flash for one window."),
 ('&amp;2F12', '<code>QK_EQ</code>', "game, once a loop in the earthquake", "tile bank's tail", "Bit 7: shudder now."),
 ('&amp;2F13', "flash's copy", "-", "-", "Used only by a tile bank built without the colour-8 background."),
 ('&amp;2F20-&amp;2F2D', '<code>KB_PREV</code>', "hot bank's slot 7", "game's <code>process_keys</code>", "The fourteen keyboard columns as read the time before."),
 ('&amp;2F2E', '<code>KB_PKH</code>', "hot bank's slot 7", "game", "Keys held."),
 ('&amp;2F30-&amp;2F33', '<code>WP_X</code>, <code>WP_Y</code>', "the stub's <code>lw_pp</code>, from the tile bank's window", "<code>vw_make</code> (<code>vm_rd</code>)", "The window as last displayed: byte column, line."),
 ('&amp;2F34', '<code>WP_SEQ</code>', "<code>lw_pp</code>", "the same readers", "Counted after each write; the reader reads it before and after."),
 ('&amp;2F36-&amp;2F3A', '<code>VW_D</code>', "debug builds only", "-", "Not written in this build."),
 ('&amp;2F3C-&amp;2F44', '<code>VM_N</code>, <code>VM_M</code>, <code>VM_B</code>', "game bank's <code>vm_rd</code>", "game bank's <code>vw_make</code>", "The two views as worked out, four bytes each, and a flag."),
 ('&amp;2F4A', '<code>P_EP</code>', "-", "-", "Unused."),
 ('&amp;2F50-&amp;2F5D', '<code>KB_BUF</code>', "<code>lw_kbd</code> in main memory", "hot slot 7; game (shifts each key's bit out)", "The fourteen columns as just read."),
 ('&amp;2F5E, &amp;2F5F', '<code>KB_SO</code>, <code>KB_PK</code>', "hot bank's slot 7", "game", "Summaries of the columns."),
 ('&amp;2F60-&amp;2F62', '<code>SP_P</code>', "<code>pf_start</code>", "<code>sp_init</code>", "The window's first square at a start."),
 ('&amp;2F6B', '<code>KB_REQ</code>', "game sets", "slot 7 clears", "The game wants the matrix read."),
 ('&amp;2F6C, &amp;2F6D', '<code>PK_F</code>, <code>PK_FH</code>', "game", "game", "The fire key's history."),
 ('&amp;2F70', '<code>PQ_HEAD</code>', "game", "spr units", "The request ring's head."),
 ('&amp;2F71', '<code>PQ_TAIL</code>', "spr units", "game", "Its tail."),
 ('&amp;2F72-&amp;2F79', '<code>PQ_LOOP</code>, <code>PQ_WSEL</code>, <code>PQ_WL</code>, <code>PQ_DROP</code>', "game", "spr units", "Loops counted, which waterline, the waterline at the window, requests dropped."),
 ('&amp;2F7A, &amp;2F7B', '<code>E_GEN</code>, <code>E_VL</code>', "game", "spr plot logic", "The view's count; did the view move at the last refocus."),
 ('&amp;2F7C-&amp;2F7F', '<code>VW_DV</code>', "game's <code>vw_make</code>", "spr <code>e_view</code>", "The view's motion at the last refocus."),
 ('&amp;2F80-&amp;2FFF', '<code>PQ_Q</code>', "game's <code>pq_push</code>", "spr units", "The ring: eight particle requests of sixteen bytes."),
]

# ---------------------------------------------------------------- the page
CSS = """
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#121417);--ink:light-dark(#15171a,#e9e7e2);--muted:light-dark(#5b6068,#a2a7ae);
--exact:light-dark(#2d4fa1,#5b7fd6);--win:light-dark(#c9d6f0,#2b3956);--win2:light-dark(#dfe7f6,#24304a);--winink:light-dark(#1b2a4d,#dbe5fb);--pic:light-dark(#9fb4df,#3d5383);
--tail:light-dark(#d1342b,#ef5a4d);--game:light-dark(#d79a1e,#c98b17);--idle:light-dark(#b9bcc2,#4b4f56);--on:#ffffff;--accent2:light-dark(#7a4fb3,#9a77d2);--nest:light-dark(#6b3aa0,#8d63c7);
--sp:light-dark(#8a2f6b,#b0548f);--aux:light-dark(#2f7d74,#3c9c90);--m-z:light-dark(#e4e1da,#3a3d42);--m-s:light-dark(#cfcac0,#4a4d53);--m-h:light-dark(#b3266a,#d0498b);--m-f:light-dark(#f3f1ec,#1d2024);--m-u:light-dark(#e9dfc9,#5a5140);
--band:light-dark(#f2f0eb,#1a1d21);--mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 "Source Sans 3",system-ui,sans-serif;overflow-x:clip}
.band{padding-block:clamp(28px,4vw,56px);padding-inline:max(5vw,16px)}
.in{max-width:1240px;margin:0 auto}
.alt{background:var(--band)}
h1{font:800 clamp(34px,5vw,52px)/1.05 "Archivo",system-ui,sans-serif;margin:0 0 14px;letter-spacing:-0.01em}
h2{font:800 clamp(25px,3vw,32px)/1.1 "Archivo",system-ui,sans-serif;margin:0 0 14px}
h3{font:700 19px/1.3 "Archivo",system-ui,sans-serif;margin:26px 0 6px}
p,li{max-width:70ch}
.lede{font-size:19px;max-width:62ch}
figure{margin:22px 0 8px}
figure .scroll{overflow-x:auto}
svg{display:block;width:100%;height:auto;font-family:"Source Sans 3",system-ui,sans-serif}
figcaption{color:var(--muted);font-size:15px;margin-top:8px;max-width:80ch}
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:2px;margin:26px 0 0;background:var(--bg)}
.fig{background:var(--band);padding:16px 18px}
.fig b{display:block;font:800 30px/1.1 "Archivo",system-ui,sans-serif}
.fig span{color:var(--muted);font-size:15px}
code{font-family:var(--mono);font-size:.86em;overflow-wrap:anywhere}
nav.scroll{display:flex;gap:18px;overflow-x:auto;padding:12px max(5vw,16px);border-bottom:1px solid var(--m-s);font-size:15px;white-space:nowrap}
nav a{color:var(--ink);text-decoration:none;flex:none}nav a:hover{text-decoration:underline}
table{border-collapse:collapse;width:100%;font-size:15px;margin:14px 0}td,th{padding:6px 10px;border-bottom:1px solid var(--m-s);text-align:left;vertical-align:top}th{font-weight:700;white-space:nowrap}
td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
td.a{font-family:var(--mono);font-size:13.5px;white-space:nowrap}
td.nm{font-weight:600;min-width:13em}
table.reg{min-width:760px}table.wide{min-width:820px}table.mid{min-width:560px}
tr.fr td{background:color-mix(in srgb,var(--tail) 9%,transparent)}tr.fr td.nm{color:var(--tail)}
tr.un td{color:var(--muted)}
.scroll{overflow-x:auto}
.sw{display:inline-block;width:12px;height:12px;border-radius:2px;vertical-align:-1px;margin-right:6px;flex:none}
.sw.fr{background:repeating-linear-gradient(45deg,var(--tail) 0 2px,var(--m-f) 2px 5px)}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14px;color:var(--muted);max-width:none;margin:10px 0}
.lg{white-space:nowrap}
.note{border-left:3px solid var(--tail);padding:2px 0 2px 14px;margin:16px 0;max-width:72ch}
.x td:first-child,.x th:first-child{font-weight:700;white-space:nowrap}
details{margin:14px 0}summary{cursor:pointer;font-weight:600}
pre{font:13px/1.5 var(--mono);white-space:pre-wrap;overflow-wrap:anywhere;background:var(--band);padding:12px 14px;margin:8px 0}
.alt pre{background:var(--bg)}
html{scroll-padding-top:20px}
"""
def n(x): return f'{x:,}'
def A(x): return f'&amp;{x:04X}'
kg, kt, ks, kh, km = (kindsum(b) for b in ('game', 'tile', 'spr', 'hot', 'main'))
c_of = lambda nm: next(c for c in CAT if c['name'] == nm)
DISC = [('!BOOT', '<code>*RUN EXILE</code>'), ('EXILE', 'The loader\'s first stage. Finds four banks of sideways RAM, loads PF, SP, GAME and AUX into them through the buffer at &amp;1D00, then runs SUPER.'),
        ('SUPER', 'The title and the Supervisor (the options screen, load and save).'), ('TITLE', 'The title picture, loaded straight into screen memory.'),
        ('GO', 'The loader\'s second stage (<code>ld_run</code>, <code>ld_go</code>), loaded by the Supervisor for "Run Game".'),
        ('PF', 'The tile bank.'), ('SP', 'The hot bank.'), ('GAME', 'The game bank: the code, the first game state in its state block, the thunks.'), ('AUX', 'The spr bank, with the UI area and the default position.'),
        ('LOW', f'Main memory &amp;0400-&amp;2EFF ({n(G["cold_end"] - G["low_start"])} bytes), then the first zero page (224), then the sound driver\'s page 2 and page 1 pieces ({G["snd_a_end"] - G["snd_a_start"]} and {G["snd_b_end"] - G["snd_b_start"]}), which <code>ld_go</code> copies down.'),
        ('AUXC', 'The spr bank\'s &amp;8A00-&amp;AFFF again: reloaded after the Supervisor\'s overlay has written over it.'),
        ('SV', 'The Supervisor\'s Status, See position and Score Breakdown screens: the part that runs in main memory.'), ('SVA', 'Their tables and pure code: copied into the spr bank at &amp;8A67.')]
disc_rows = [(f'<code>{nm}</code>', A(c_of(nm)['load']) if nm != '!BOOT' else '-', c_of(nm)['len'], d) for nm, d in DISC]
SVM = re.search(r'sv main&(\w+) -&(\w+)\s+free\s*(\d+)\s+tail to&(\w+)', rd('min/sv-compile.txt')); SVAm = re.search(r'sva&(\w+) -&(\w+)\s+free\s*(\d+)', rd('min/sv-compile.txt'))
LDR = re.search(r'loader&(\w+) -&(\w+)\s+free\s*(\d+)', rd('min/compile.txt')); SUP = re.search(r'super&(\w+) -&(\w+)\s+free\s*(\d+)', rd('min/compile.txt'))
free_rows = []
for bank, nm in (('game', 'game bank'), ('tile', 'tile bank'), ('spr', 'spr bank'), ('hot', 'hot bank'), ('main', 'main memory &amp;0400-&amp;2FFF')):
    fr = [r for r in REG[bank] if r[3] == 'f']; un = [r for r in REG[bank] if r[3] == 'r']
    free_rows.append((nm, sum(r[1] - r[0] + 1 for r in fr), ', '.join(f'{A(r[0])} ({r[1] - r[0] + 1})' for r in sorted(fr, key=lambda r: r[0] - 99999 * (r[1] - r[0]))[:4]) + (f' and {len(fr) - 4} smaller' if len(fr) > 4 else ''),
                      sum(r[1] - r[0] + 1 for r in un) if un else '-', str(FREE_REPORT[bank])))
hotimg_total = sum(r[1] - r[0] + 1 for r in rooms)
MATRIX_HEAD = ['from \\ to', 'game', 'tile', 'spr', 'hot']
MATRIX = [
 ['game (foreground)', '-', '<code>TH_PFTARGET</code>: the scroll target', '<code>TH_SPDRAW</code>: the plot logic; <code>rd_map</code> (in main memory): one map byte', '<code>mx_go</code> (in main memory): a loop\'s start'],
 ['tile (interrupt)', '-', '-', '<code>TH_MAP</code>: the map lookup, from the tail', 'the seven gates: slots 6, 7, 8 and the long slot; <code>IPC</code>: <code>sp_field</code>'],
 ['spr', 'returns by <code>TH_RET</code>', 'returns by <code>TH_MAP</code>', '-', '<code>TH_ACT</code>: show or ensure a slot; <code>TH_PO</code>: a unit\'s end'],
 ['hot', '<code>sq_end</code> (in main memory) pages it for the sound tick', '<code>ipc_back</code>: a slot\'s or <code>sp_field</code>\'s end', '<code>TH_SPAN</code>: a sheet span; <code>TH_CT</code>: a colour table; <code>TH_PFG</code>, <code>TH_PCL</code>: particles\' forget and clip; <code>TH_PU</code>, <code>TH_PI</code>: a particle unit; <code>TH_SQ</code>: a sound item', '-'],
 ['the stub (main memory)', '<code>lw_ep</code>: back to the foreground\'s bank', '<code>PF_FIRQ</code> (the frame), <code>PF_TAIL</code>', '-', '<code>SP_EXEC</code>, <code>SP_EXEC2</code>: the tail\'s drawing'],
]

body = f"""
<header class="band"><div class="in">
<h1>Where every byte lives in Electron Exile</h1>
<p class="lede">The Acorn Electron port of BBC Micro Exile runs in 12K of main memory, a 20K screen and four 16K banks of sideways RAM. This page maps all of it, region by region, from the last build's listings. It describes commit <code>{COMMIT}</code> of the <code>port4</code> tree.</p>
<figure><div class="scroll">{overview()}</div>
<figcaption>Left: the 64K the processor addresses. Middle: main memory below the screen, enlarged. Right: the four banks that take turns at &amp;8000-&amp;BFFF, each to the same scale. Hatched red is free space. Bank numbers are the loader's defaults.</figcaption></figure>
{LEGEND}
<div class="figs">
<div class="fig"><b>{n(G['game_end'] - 0x8000)}</b><span>bytes of the game bank's 16,384 in use before the thunks; {free_of('game')} free</span></div>
<div class="fig"><b>{NHOT}</b><span>hot images in the hot bank, {n(hotimg_total)} bytes with the two rooms</span></div>
<div class="fig"><b>{n(A_COLD[1] - A_COLD[0])}</b><span>bytes of the game's cold pass in main memory, in {nblocks('lowhot')} blocks</span></div>
<div class="fig"><b>{n(free_of('main'))}</b><span>bytes free in main memory</span></div>
</div>
</div></header>
<nav class="scroll"><a href="#space">Address space</a><a href="#game">Game bank</a><a href="#tile">Tile bank</a><a href="#spr">Spr bank</a><a href="#hot">Hot bank</a><a href="#main">Main memory</a><a href="#zp">Zero page</a><a href="#shared">Shared page</a><a href="#passes">Two passes</a><a href="#paging">Bank switching</a><a href="#load">Loading</a><a href="#free">Free space</a><a href="#checks">Checks</a></nav>

<section class="band" id="space"><div class="in">
<h2>Speed decides where things go</h2>
<p>The Electron's processor reads and writes main memory (&amp;0000-&amp;7FFF) at 1 MHz. Code and data in sideways RAM (&amp;8000-&amp;BFFF) run at 2 MHz. So a routine costs roughly twice as many microseconds in main memory as in a bank, except for the cycles it spends in zero page and the stack, which are main memory wherever the code is.</p>
<p>That one fact drives the layout:</p>
<ul>
<li><b>Banks hold what runs often.</b> There are four, named by role: <b>game</b> (Exile's own hot code and state), <b>tile</b> (the scrolling background), <b>hot</b> (the fast sprite blitter and the images it draws most) and <b>spr</b> (the slow sprite path and other support).</li>
<li><b>Main memory holds what runs rarely</b>, and the few things that cannot be in a bank at all: code that changes which bank is paged, the interrupt's first instructions, and the keyboard read (the keyboard, when selected, appears at &amp;8000-&amp;BFFF in place of every bank).</li>
<li><b>Only one bank is visible at a time</b>, so a call from one to another goes through a <b>thunk</b>: a few bytes that page the callee's bank, call it and page the caller's back. Data that two banks both need is either copied into each or kept in main memory.</li>
</ul>
<p>The screen is the 20K from &amp;3000 to &amp;7FFF. The port calls it the <b>ring</b>: the display's start address moves through it as the window scrolls and wraps from &amp;7FFF back to &amp;3000, so nothing is copied when the picture moves. The tile bank, the hot bank and the spr bank's particles write to it; the game never does.</p>
<p>Some terms used throughout. A <b>field</b> is one 20 ms television scan; the display-end interrupt once a field drives everything that is timed. The <b>window</b> is the visible playfield. A <b>slot</b> is a stretch of the interrupt with a fixed number of cycles; the <b>long slot</b> is the one below the picture. A <b>unit</b> is a fixed-time job inside a slot (506 cycles). The <b>tail</b> is the variable-length work after the window. The <b>foreground</b> is Exile's logic, running between interrupts. The <b>man</b> is the player's character.</p>
</div></section>

<section class="band alt" id="game"><div class="in">
<h2>The game bank: Exile's hot code and state</h2>
<p>The game bank is assembled from one source, <code>game/exile.6502</code>, plus four small glue files. The source's <code>common</code> pass comes first (tables that must start on a page boundary), then its <code>low</code> pass (the original's state and tables, in the original's order, so that a saved position has the original's shape), then the <code>hot</code> pass, then the glue the game calls every loop. The bank is full: {free_of('game')} bytes are free below the thunks.</p>
<div class="figs">
<div class="fig"><b>{n(A_COMMON[1] - A_COMMON[0])}</b><span>bytes: the common pass, &amp;8000-{A(A_COMMON[1] - 1)}</span></div>
<div class="fig"><b>{n(A_LOW[1] - A_LOW[0])}</b><span>bytes: the low pass, {A(A_LOW[0])}-{A(A_LOW[1] - 1)}</span></div>
<div class="fig"><b>{n(A_HOT[1] - A_HOT[0])}</b><span>bytes: the hot pass, {A(A_HOT[0])}-{A(A_HOT[1] - 1)}</span></div>
<div class="fig"><b>{n(A_GLUE[1] - A_GLUE[0])}</b><span>bytes: glue, {A(A_GLUE[0])}-{A(A_GLUE[1] - 1)}</span></div>
</div>
<figure><div class="scroll">{bankfig('game', 'The game bank')}</div>
<figcaption>The game bank to scale, in two columns of 8K, low addresses at the top. Each label gives the start address, the region and its size in bytes.</figcaption></figure>
{LEGEND}
{regtable('game')}
<p>The names in the hot pass are the disassembly's own (Tom Seddon's, in <code>game/orig.6502</code>); a few still read <code>something_*</code> because nobody has named them better. A region here is a run of neighbouring routines, not one routine: the bank has about 1,400 labels.</p>
</div></section>

<section class="band" id="tile"><div class="in">
<h2>The tile bank: the scrolling background</h2>
<p>The tile bank draws the playfield and nothing else. Its first 3K is <b>elkgame</b>, a separate display engine that owns the frame: it locks to the raster, runs the window's line loops (which store one byte of the entering column on each line, ahead of the beam) and hands the fixed-time slots to whoever wants them. elkgame is linked at fixed addresses with gaps between its segments; the playfield's own code and variables fill four of those gaps and then run from {A(P['pf_start'])} up.</p>
<p>The playfield keeps a <b>grid</b> of the map squares around the window, decodes one column or half a tile row into the ring each time the window steps, and chooses the next move in its tail. Tiles are stored as 256 distinct eight-line columns; a map square names a tile, its mirrors and a palette table. The map itself is not here: see the spr bank.</p>
<figure><div class="scroll">{bankfig('tile', 'The tile bank')}</div>
<figcaption>The tile bank to scale. Pale blue is elkgame; dark blue is the playfield's fixed-time code.</figcaption></figure>
{LEGEND}
{regtable('tile')}
<div class="note"><p><b>Room.</b> The rows that no listing line or generated table occupies come to {free_of('tile')} bytes in the whole bank. elkgame's line-loop blocks also contain padding (each block is aligned to 64 bytes), which is the engine's and is not counted.</p></div>
</div></section>

<section class="band alt" id="spr"><div class="in">
<h2>The spr bank: the slow sprite path and other support</h2>
<p>The spr bank holds what must be at 2 MHz but is not hot enough for the other three. Five tenants share it:</p>
<ul>
<li><b>The map lookup</b> (&amp;8000-&amp;8A66): Exile's own map generator and the map's 1,024 bytes. It is the tile bank's function, called from the tile bank's tail, but it does not fit there. The game reads the same copy of the map.</li>
<li><b>The sheet</b>: one copy of each of 86 sprite images in the game's compact form, with the loop that draws a span of one through a colour table. This is the <b>slow path</b> for any image that is not in the hot bank's set.</li>
<li><b>The particles</b>: their table, the pixels they have changed, and a fixed-time unit that moves one particle.</li>
<li><b>The plot logic</b>: Exile's <code>plot_sprite</code>, cut down to the decisions the game's logic reads back (is the object on the view, has it changed, how big is it). It draws nothing; it ends by telling the hot bank to show a slot.</li>
<li><b>The UI area</b> (&amp;B000-&amp;BEDF): the Supervisor's control block, the way out of the game on SHIFT+f9, a saved position and the default position. The sound tick's fixed-time <b>items</b> are assembled into four free runs of this area.</li>
</ul>
<figure><div class="scroll">{bankfig('spr', 'The spr bank')}</div>
<figcaption>The spr bank to scale. Grey rows are unused but spoken for: pads, and the gaps inside the two stored positions.</figcaption></figure>
{LEGEND}
{regtable('spr')}
<p>A stored position is the game's state block (&amp;383 bytes) and, &amp;400 bytes further on, zero page &amp;00-&amp;DF. The gap between them is unused; it keeps the two parts at the offsets the save file uses.</p>
</div></section>

<section class="band" id="hot"><div class="in">
<h2>The hot bank: the fast blitter and its images</h2>
<p>The hot bank draws sprites. The game never calls it to draw; the plot logic in the spr bank tells it to <b>show</b> an object's image in a <b>slot</b> (one of sixteen, one for each of the game's object slots), and the bank writes a <b>record</b>: the image's rectangle in world coordinates. Later, in the tail, the <b>executor</b> turns dirty records into pixels, cutting each to the window as it then is. Rows it has no time for are queued as <b>jobs</b> for the long slot's units.</p>
<p>The <b>hot set</b> is the {NHOT} images (a sprite, a palette and a way round) that a recorded playthrough showed to be worth the most cycles. Each is stored as a plain rectangle of screen bytes at both pixel alignments, so drawing one is an exclusive-or loop with no colour lookup. They take {n(hotimg_total)} bytes, over half the bank. Everything else comes from the sheet in the spr bank, at about 700 cycles more a draw (<code>docs/history/repick.md</code>).</p>
<p>A sheet image was also what flickered: too slow to be taken off and put back between two displays. So one of 40 bytes or more is coloured once, by the game, into a <b>pool</b> of 544 bytes among the hot images when it is published, and is a hot image from then on. Each of the pool's two pages holds two medium images, or one of 16 by 32 pixels: the boulder's even alignment in the first page, its odd one in the second and the 32 bytes after it. Smaller images are quick enough from the sheet. The boulder is drawn along its lines, not down its columns, which is what lets a whole old image come off and a new one go on in one tail; an op that needs the whole tail waits for one with nothing in it before.</p>
<p>The images are in four places, read here from the bank's own address tables: {', '.join(f"{w[3]} rectangles in {w[0][12:]} ({A(w[1])}-{A(w[2])})" for w in HOTWHERE)}. The man's sixteen images have a block to themselves so that the whole block can be converted in place when his palette changes.</p>
<figure><div class="scroll">{bankfig('hot', 'The hot bank')}</div>
<figcaption>The hot bank to scale. Pink is image data.</figcaption></figure>
{LEGEND}
{regtable('hot')}
<p>The timed code at {A(S['kp_tbeg'])}-{A(S['kp_tend'] - 1)} is placed by hand: no branch in it may cross a page, because a page-crossing branch takes one more cycle. <code>hot/tcheck.py</code> checks that on every build.</p>
</div></section>

<section class="band alt" id="main"><div class="in">
<h2>Main memory: cold code, stubs and shared bytes</h2>
<p>Main memory below the screen is 12K, and the port uses nearly all of it. From the bottom: zero page and the stack; two pieces of the sound driver in pages 1 and 2; <b>low</b> in page 4 (the bank numbers, the keyboard read, the start); the game's <b>cold pass</b>; cold glue; the hot bank's start-up code; the interrupt's <b>stub</b>; the <b>square memo</b> (a cache of the map generator's results); and one page of bytes that banks share.</p>
<figure><div class="scroll">{bankfig('main', 'Main memory', 0, 0x3000, 0x1800, 760)}</div>
<figcaption>Main memory &amp;0000-&amp;2FFF to scale, in two columns of 6K.</figcaption></figure>
{LEGEND}
{regtable('main')}
</div></section>

<section class="band" id="zp"><div class="in">
<h2>Zero page and pages 1 and 2</h2>
<p>Zero page &amp;00-&amp;DF is Exile's, byte for byte where the original has it: the logic is checked against a BBC Micro reference by comparing state, so the port does not move the game's variables. The port borrows only bytes the original's plotter used as scratch (&amp;57-&amp;60), which no comparison reads. Everything the engine needs in zero page is above &amp;DF.</p>
{table(['bytes', 'owner', 'what', 'who reads and writes'], ZP, 'wide')}
<h3>Page 1: the stack and what sits at its foot</h3>
<p>The stack grows down from &amp;01FF and in some scenes reaches &amp;0150. The foot of the page is used for {G['snd_b_end'] - G['snd_b_start']} bytes of sound code (&amp;0100-&amp;0117) and for <b>staged variables</b>: values one bank copies to main memory so that another bank can read them after a switch.</p>
{table(['bytes', 'name', 'writer', 'reader', 'what'], [
 ('&amp;0118-&amp;011F', '<code>xz_a</code>, <code>xz_cnt</code>, <code>xz_r</code>, <code>xz_ud</code>, <code>xz_cp</code>, <code>xz_nc</code>', 'hot <code>xs_stg</code>', "spr bank's sheet loop", "A sheet span: screen address, line count, row, direction, the image's pointer, columns."),
 ('&amp;0120, &amp;0123', '<code>x_k</code>, <code>x_ct</code>', 'hot executor', "spr bank's sheet loop", "The span's key and the record's colour table."),
 ('&amp;0124-&amp;0128', '<code>PA_IQ</code>, <code>PA_WX</code>, <code>PA_WY</code>', 'hot <code>sp_fgt</code>', "spr <code>pa_forget</code>", "The step about to be made and the window's place."),
 ('&amp;0130-&amp;0155', '<code>BF_ST</code>, <code>BF_K</code>, <code>BF_CP</code>, <code>BF_H</code>, <code>BF_CT</code>, <code>BF_KD</code>', 'hot <code>bf_get</code>, spr <code>ax_bf</code>', 'each other', "A column of an image on its way from the sheet to a buffer (32 bytes), and where in the image it is."),
 ('&amp;0129-&amp;012E', '<code>PA_CX</code>, <code>PA_CW</code>, <code>PA_CR</code>, <code>PA_CN</code>, <code>PA_WP</code>', 'hot <code>sp_clp</code>', "spr <code>pa_clpa</code>", "The clip: column, width, row, rows, the window's first cell."),
], 'wide')}
<h3>Page 2</h3>
<p>&amp;0200-&amp;0235 are the OS's vectors, of which the running game needs only the first six bytes; the port sets <code>IRQ1V</code> to its stub. The rest of the page is the OS's workspace, which the game never asks the OS to use once it is running, so the port takes it: <code>snd_run</code> and <code>snd_tick</code> ({A(G['snd_run'])}), the camera's pieces, <code>gs_jump</code>, then <code>redraw</code>'s variables ({A(G['rd_y'])}-&amp;02D0), <code>vw_make</code>'s block <code>VM_ML</code> (&amp;02D1-&amp;02E7) and a piece of <code>redraw</code> to &amp;02FF. No listing line assembles into page 3.</p>
</div></section>

<section class="band alt" id="shared"><div class="in">
<h2>The shared page, &amp;2F00-&amp;2FFF</h2>
<p>Banks cannot see each other's variables, so the bytes that cross between them live in the last page below the screen. The rule is one writer a byte: a reader in an interrupt can then trust what it reads without locking. Where a value is more than one byte and the writer is the interrupt, a sequence count beside it tells the reader to read again. All of these are defined in <code>common/ipc.6502</code>. Bytes not listed are unassigned.</p>
{table(['bytes', 'name', 'writer', 'reader', 'what'], SH, 'wide')}
<p>Two rows have more than one writer by design: <code>SQ_N</code> is set by the tail's end and counted down by the units, never at the same time; <code>KB_BUF</code> is filled by the keyboard read and then consumed by the game.</p>
</div></section>

<section class="band" id="passes"><div class="in">
<h2>One source, two passes</h2>
<p>The game's source carries placement in comments: a line <code>; Area: hot</code> (or <code>cold</code>, <code>low</code>, <code>common</code>, <code>none</code>) applies to everything up to the next such line. <code>game/streams.py</code> writes the source out once for each area with the other areas' lines blanked, and checks that no branch and no fall-through crosses from one area to another. <code>main/layout.6502</code> then includes each copy at its place. The source has {len(ST):,} blocks.</p>
{table(['area', 'blocks', 'where it goes', 'bytes'], [
 ('<code>common</code>', nblocks('common'), f'game bank, &amp;8000-{A(A_COMMON[1] - 1)}: page-aligned tables and six short routines', A_COMMON[1] - A_COMMON[0]),
 ('<code>low</code>', nblocks('low'), f"game bank, {A(A_LOW[0])}-{A(A_LOW[1] - 1)}: the original's tables and state in its order", A_LOW[1] - A_LOW[0]),
 ('<code>hot</code>', nblocks('hot'), f'game bank, {A(A_HOT[0])}-{A(A_HOT[1] - 1)}', A_HOT[1] - A_HOT[0]),
 ('<code>cold</code>', nblocks('lowhot'), f'main memory, {A(A_COLD[0])}-{A(A_COLD[1] - 1)} ({n(COLD_CODE)} bytes in code blocks, {n(COLD_DATA)} in data blocks)', A_COLD[1] - A_COLD[0]),
 ('<code>none</code>', nblocks('none'), "not assembled: the map's bytes, kept in the source for the build's check against the spr bank's copy", 0),
], 'mid')}
<p>Because the cold pass is in main memory, it is visible whichever bank is paged. A call between hot and cold is a plain <code>JSR</code> with no thunk; the only cost of being cold is running at 1 MHz. That makes the rule simple to state: <b>a block is hot if the cycles it saves at 2 MHz are worth its bytes in a full bank.</b> The choice was made from profiles of a recorded playthrough, weighted to the heaviest loops. Three kinds of block must stay cold whatever they cost: <code>mx_go</code> and <code>rd_map</code> page other banks, and code that pages cannot live in a bank.</p>
<p>The game's cold code ran about 290 cycles a loop in main memory after the last pick (<code>docs/history/repick.md</code>, part 2), against a loop of tens of thousands. Object handlers are hot unless a handler was never seen to run: 27 handler groups that do run somewhere are still cold, because the bank has no room for their 1,957 bytes. Rare runs inside hot routines are cut out to main memory as <code>o_b*</code>, <code>o_c*</code> and <code>o_y*</code> blocks.</p>
<h3>The largest cold blocks</h3>
{table(['block', 'address', 'bytes', 'kind'], [(f'<code>{nm}</code>', A(a), s, k) for s, nm, a, k in coldsz[:14]], 'mid')}
<div class="note"><p><b>A figure in the build log to ignore.</b> <code>build/b-min.log</code> lists <code>particles_add</code> as 3,034 bytes. It is the last cold block, and <code>main/sizes.py</code> measures it to the end of the area (&amp;2F00) across the glue, the stub and the memo. From the symbols it is {next(s for s, nm, a, k in coldsz if nm == 'particles_add')} bytes. The same line's "cold &amp;0518-&amp;2F00: {n(G['cold_end'] - G['cold_start'])} bytes" is the span, not the cold pass.</p></div>
</div></section>

<section class="band alt" id="paging"><div class="in">
<h2>Bank switching</h2>
<p>A bank is paged by writing its number to the ULA's register at <code>&amp;FE05</code>. The loader finds four banks of RAM and uses whichever it finds; the defaults in the source are game 4, hot 5, tile 6, spr 7. Two rules hold everywhere:</p>
<ul>
<li><b>Only a plain bank number is written</b>, with bits 4-7 clear. The same register clears interrupts when those bits are set, and one sideways RAM board (the ElkSD128) ignores the bank in such a write. So the display-end interrupt is cleared by a separate write after the window (<code>lw_clr</code>). The keyboard read writes 8 and then &amp;0C, as the hardware needs.</li>
<li><b>The foreground writes <code>cur_bank</code> (&amp;0401) before it writes &amp;FE05.</b> An interrupt pages <code>cur_bank</code>'s bank when it finishes, so a switch caught between the two stores is redone to the same bank. Interrupt code, which cannot itself be interrupted, writes the register alone.</li>
</ul>
<h3>Thunks are the same bytes at the same address in more than one bank</h3>
<p>When a write to &amp;FE05 changes the bank, the next instruction is fetched from the new bank at the next address. A thunk therefore has to exist, byte for byte, in both banks. There are five sets, and each is a row in the bank tables above:</p>
{table(['address', 'thunks', 'in which banks', 'used by'], [
 (f'{A(TH_SPDRAW)}-&amp;BFFF', '<code>TH_SPDRAW</code>, <code>TH_PFTARGET</code>, <code>TH_RET</code>', 'game, tile, hot, spr', 'the foreground. The bank numbers in them are immediates that the loader writes into every copy, because reading them from main memory would be a 1 MHz access.'),
 (f'{A(IPCA)}-{A(TH_SPDRAW - 1)}', '<code>IPC</code>', 'tile, hot', "the interrupt: the field's end told to the hot bank (<code>sp_field</code>)."),
 (f'{A(GATE6)}-{A(IPCA - 1)}', 'seven gates', 'tile, hot', "the interrupt: each fixed-time slot handed from the tile bank's schedule to the hot bank. The game and spr banks never run these addresses and use them for other things."),
 (f'{A(TH_AX)}-{A(TH_AX + 57)} and {A(TH_PA)}-{A(TH_PA_END - 1)}', '<code>TH_SPAN</code>, <code>TH_CT</code>, <code>TH_ACT</code>; <code>TH_PO</code> to <code>TH_SQ</code>', 'hot, spr', 'the executor (a sheet span), the plot logic (show a slot), the units (a particle, a sound item).'),
 (f'{A(TH_MAP)}', '<code>TH_MAP</code> (the first 14 bytes)', 'tile, spr', "the tile bank's tail: one map square looked up."),
], 'wide')}
<h3>Who calls whom</h3>
{table(MATRIX_HEAD, MATRIX, 'wide x')}
<p>Three switches are made by code in main memory and not by a thunk: <code>mx_go</code> (game to hot), <code>rd_map</code> (game to spr, for one byte) and the stub.</p>
<h3>What is paged during a field</h3>
<figure><div class="scroll">{fieldfig()}</div>
<figcaption>The parts of one field and the banks each part pages. The display-end interrupt enters in main memory, pages the tile bank for the frame, and gives the slots to the hot bank through the gates; units go on into the spr bank for a particle or a sound item.</figcaption></figure>
<ul>
<li><b>Interrupt entry.</b> <code>lw_irq</code> in main memory saves X and Y, pages the tile bank and calls elkgame's frame.</li>
<li><b>Long slot and slots 6, 7, 8.</b> The tile bank runs a scroll step itself. Otherwise a gate pages the hot bank, whose units draw queued jobs, or go on into the spr bank for a particle's step or a sound item. In slot 7, once a game loop, the hot bank calls <code>lw_kbd</code> in main memory, which pages the keyboard, reads fourteen columns and pages the hot bank back.</li>
<li><b>Window.</b> The tile bank, for every line.</li>
<li><b>Tail.</b> In about three fields in four there is no playfield tail (74% of fields, <code>docs/engine-api.md</code>): the stub runs the sound tick and, if no slot is dirty, returns without entering a bank. Otherwise the tile bank's tail runs (paging the spr bank for map squares), then the hot bank's <code>sp_field</code>.</li>
<li><b>Drawing.</b> The hot bank's executor, with interrupts on, paging the spr bank for each sheet span. At its end <code>sq_end</code> pages the game bank to run the sound tick, or leaves the tick to the next long slot's units.</li>
<li><b>Foreground.</b> The game bank, with visits to the spr bank (every plot), the hot bank (from the plot logic, and once a loop) and the tile bank (the scroll target).</li>
</ul>
</div></section>

<section class="band" id="load"><div class="in">
<h2>Loading, and what the Supervisor overwrites</h2>
<p>The disc holds {len(CAT)} files. Every bank is loaded to a buffer at &amp;1D00 in main memory and copied up into its bank, because a filing system cannot load straight into sideways RAM.</p>
{table(['file', 'load address', 'bytes', 'what'], disc_rows, 'wide')}
<p>The loader runs at &amp;{LDR.group(1)}-&amp;{LDR.group(2)} in MODE 6, whose screen leaves memory free up to &amp;5FFF. Its last step, <code>ld_go</code>, asks nothing more of the filing system: it copies LOW down to &amp;0400, sets zero page, writes the four bank numbers into low and into every thunk, pages the game bank and jumps to &amp;827D.</p>
<p>The <b>Supervisor</b> is the original's front end: the options screen, load, save and three screens that show a position. It is an ordinary program at &amp;{SUP.group(1)}-&amp;{SUP.group(2)} with a MODE 2 screen at &amp;3000, so it runs over the top of everything the game keeps in main memory. That is safe because the game is not resident while it runs:</p>
<ul>
<li><b>On the way out</b> (SHIFT+f9), <code>aux_f9</code> in the spr bank copies the position (the state block and zero page) into the spr bank at &amp;B400, using a copier at &amp;7F00 and a buffer at &amp;7000 in what was the ring. It then wipes &amp;0000-&amp;2FFF, resets the OS and runs SUPER.</li>
<li><b>The three position screens</b> are the original's own code, loaded as an overlay: SV to &amp;{SVM.group(1)}-&amp;{SVM.group(2)} in main memory (with a tail to &amp;{SVM.group(4)}), and SVA copied into the spr bank at &amp;{SVAm.group(1)}-&amp;{SVAm.group(2)}, over the sheet loop, the colour tables, the sheet, the particles, the plot logic and <code>vw_make</code>'s part. The map lookup below &amp;8A67 and the UI area from &amp;B000 are left.</li>
<li><b>On the way back</b> ("Run Game"), <code>ld_run</code> loads GAME again if it has run, loads AUXC over &amp;8A00-&amp;AFFF if the overlay was used, loads LOW, puts the position into the game bank's state block and zero page, and enters the game as at first. The tile and hot banks are not reloaded: nothing writes over them.</li>
</ul>
<p>The ring is the game's alone while the game runs. Before that it is the title picture (TITLE loads at &amp;5800), the loader's MODE 6 screen and the Supervisor's MODE 2 screen.</p>
</div></section>

<section class="band alt" id="free"><div class="in">
<h2>Free space, and where the layout is not pure</h2>
<p>Free here means rows that no listing line assembles into and that are zeros in the disc image. "Unused, spoken for" is pads and gaps inside structures, which could be reclaimed only by moving something.</p>
{table(['place', 'free bytes', 'largest free rows', 'unused, spoken for', '<code>mapreport.py</code> says'], free_rows, 'wide')}
<p>The last column is <code>tools/mapreport.py</code>'s own reckoning, a scan back from each fixed place over bytes that nothing assembles into; it leaves out runs under four bytes. The two are made separately and the generator fails if they disagree. There is no real room left anywhere but in the spr bank, whose bytes the game cannot use without a crossing.</p>
<h3>Departures from the roles</h3>
<p>The four roles describe the layout; they no longer constrain it. Since the placement climb (<code>docs/history/byte-budget.md</code>) a block goes where it costs the heavy scenes least. Each exception was measured (<code>docs/memory-map.md</code>, <code>docs/history/evals-1222.md</code>):</p>
<ul>
<li><b>The plot logic is in spr</b>, not with the blitter and not with the game. In the hot bank it would push out hot images worth more than the bank crossings it saves; its commonest paths were tried in the game bank and gave 55 cycles a loop for 355 bytes.</li>
<li><b>The map lookup is in spr</b>, though it is the tile bank's function: its 2,662 bytes do not fit beside the engine.</li>
<li><b>The sound tick's items run in spr</b>, in free runs of the UI area: the game bank had no room for 693 bytes of fixed-time code, and the units page spr for the particles anyway. Its tables are in main memory so that both banks can reach them.</li>
<li><b>The tick's hand-over and <code>vw_make</code>'s long way are in the game bank</b> as glue: they run every field, or in a third of the loops, and page nothing, so 2 MHz pays.</li>
<li><b>Rare runs of hot routines are in main memory</b>, with one table: bytes bought for the bank at under 0.03 executions a loop. Whole handlers are among them (the doors', the coronium's, the worm's, Chatter's): the list with sizes is in <code>docs/history/byte-budget.md</code>.</li>
<li><b>The keyboard's dispatch is in the hot bank's timed code</b>, because it is part of the slot schedule. The read itself is in main memory.</li>
<li><b>Record building is in the hot bank</b>, not with the plot logic that calls it: it writes the records the executor reads at 2 MHz.</li>
<li><b>The hot bank's start-up code is in main memory</b> (&amp;2800): it runs only at a start or a jump.</li>
</ul>
</div></section>

<section class="band" id="checks"><div class="in">
<h2>How this page was made, and what it could not determine</h2>
<p>The page is generated by <code>docs/explainer-memory/gen.py</code> from a snapshot of the build's listings, symbols, logs and disc image (<code>build/explainer/snap</code>, made by <code>make explainer</code>): {COMMIT}. Each row of a bank table is pinned to a label in a listing; ends are the next row's start. The generator checks that the rows tile each bank exactly, that every free row is zeros on the disc and is not assembled into, and that the free totals reconcile with <code>tools/mapreport.py</code>. Its output for this build:</p>
<pre>{E(chr(10).join(CHK))}</pre>
<p>Not determined from the build:</p>
<ul>
<li><b><code>PQ_PS</code> at &amp;2F06</b> is named in <code>docs/engine-api.md</code> but its definition was not found in the sources read.</li>
<li><b>Bank numbers</b> are the source's defaults. The loader uses the four banks it finds on the machine.</li>
<li><b>Region descriptions</b> are from label names and source comments. Where a region's label is the disassembly's placeholder (<code>something_*</code>), the description is of its neighbours and may be loose.</li>
<li><b>Unassigned bytes of the shared page</b> are those with no definition in <code>common/ipc.6502</code>; a debug build may use some.</li>
<li><b>How much of each hot-image room is occupied</b> is given as a count of rectangles, not bytes: image data contains zeros, so the disc image cannot tell empty from black.</li>
</ul>
<details><summary><code>tools/mapreport.py</code> at this snapshot</summary><pre>{E(chr(10).join(MAPREPORT))}</pre></details>
</div></section>
"""
doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Electron Exile memory layout</title>
<meta name="claude:search" content="A granular explainer of the memory layout of a port of the game Exile to the Acorn Electron: the 64K address space, main memory at 1 MHz, the screen ring, and four 16K sideways RAM banks by role (game, tile, spr, hot). Scale diagrams and region-by-region tables with start address, end address and size for every bank, zero page, the shared page, bank switching thunks, disc files and free space.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>{CSS}</style></head><body>{body}</body></html>"""
open(HERE + '/index.html', 'w').write(doc)
txt = re.sub(r"<svg.*?</svg>", " ", doc, flags=re.S); txt = re.sub(r"<style>.*?</style>", " ", txt, flags=re.S)
prose = re.sub(r"<table.*?</table>", " ", txt, flags=re.S); prose = re.sub(r"<pre>.*?</pre>", " ", prose, flags=re.S)
wc = lambda t: len(re.sub(r"<[^>]+>", " ", t).split())
print(f"words: {wc(prose)} of prose, {wc(txt)} with tables; index.html {len(doc):,} bytes")
if not ALLOK: sys.exit(1)
