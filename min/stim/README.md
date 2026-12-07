# Standard-build stimulus (minimal Electron port): s01-s33 on the 23 Nov build, view at 0 between segments (loop 13,595: small craft opened, robot blown up, pistol collected and selected, west of the fire pot; see session 14 at the end). The old build's run (s01-s22) is in old-build/

## Status (2,579 loops, from loop 0)
- s01 to s04 as before: switch and lower deck (201), Pericles (615), grenade pocketed (2095), teleport back (2157).
- s05 bridge roof door: grenade taken from the pocket (G), dropped on the door (M) at loop 2315; door object gone at 2413.
  The ship must leave the door's place before the blast: idling below it, or flying straight up, throws the ship up the shaft
  (energy 255 to about 5-13); flying up-left to (2400,2350) keeps energy 255. Ends at loop 2433, outside the bridge's west wall.
- s06 drop into the bridge: climb back above the hole (2446,2400), descend through the door's place: inside the box at 2579.
Not built: the enhanced marks after the bridge (bridge grenades, out to the landing gear, airlock and cannon, hull grenade, teleport back).
`run.keys.bin` (2,579 loops) replays from loop 0 to the s06 end (verified). `run.marks.json` gives each event's loop.
`segments.json` gives each segment's script, parent, route, goal and sensitivity, and lists the hand-tuned constants.

## What failed (and was not used)
- s03: the first approach to the grenade from above (flyTo the grenade's place) never got the pick-up; the hover at its side did.
- s05: idling below the door, and flying straight up after the drop, both lost most of the energy to the blast knock-back.
- s06 first try: from outside the wall, the descent steered into the wall; climbing back above the hole first worked.

## Files
- `ctl.mjs`: the controller library. `Game.create()` boots as elkrun does (loop 0 = the first process_keys);
  `step(names)`, `stepRec(rec)`, `steps`, `until`, `replay(buf)`, `keyBuf()`, `state()` (player px, py = x*16+xl/16,
  y*32+yl/8; x, xl, y, yl, vx, vy, energy, flags, held, heldType, pockets_used, the 16 object slots with type,
  position, velocity, flags, energy). `flyTo(g, tx, ty, opts)`: reactive control toward a point.
- `play.mjs`: the first harness (replay and print state at marks). Superseded by `ctl.mjs`; kept.
- `seg/sNN_*.mjs`: one script per segment. Each replays its parent's keys, then controls; it writes its own keys
  (`seg/sNN_*.keys.bin`, from the parent's end) and `seg/sNN_*.end.json`. Run them in order, each from its parent.
- `enhanced-route-ends.json`: the enhanced segments' ends (for comparison only: the enhanced key log does not drive this build along the enhanced route; see below).

## How to regenerate
    cd port/min/stim && node seg/s01_switch.mjs && node seg/s02_pericles.mjs && node seg/s03_grenade.mjs && node seg/s04_teleport.mjs
Then concatenate the keys (as `run.keys.bin` was made) and verify with a replay of 2157 loops (end px 2549, py 2282, pockets_used 1).
s02 and s03 read reference data from outside this directory: `video2/w0.reg.json` (video track, frames 1505-1575) and
`stimulus/run.golden.json` (enhanced positions, samples 325-675). Those files must stay as they are.

## Method (what worked)
- Physics measured by probes: W and Q accelerate the ship east and west (about 2 velocity units a loop); P thrusts up
  (about -2 a loop, gravity +1), L thrusts down (+2); idle falls. Displacement is about velocity / 8 pixels a loop.
- `flyTo`: target velocity = 0.8 x distance (capped 20), thrust W/Q and P/L to hold it. Good in open air.
- Waypoints from the enhanced golden positions (samples 325-675) and the video track led the ship through the
  same passages as the enhanced route. The enhanced route's first 75 samples match this build exactly
  (the switch is touched at loop 84-94, enhanced sample 85).
- Pick-up: the grenade is picked up from hover just beside it (ship about 6 px west, 5 px above), with COMMA
  pressed on each loop, combined with W, Q, L, P in turn. Holding W+COMMA while flying past did not pick it up.

## Game facts learned (this build)
- Keys: W east, Q west, P up, L down, COMMA pick-up, S pocket, R remember, T teleport, SPACE fire, arrows are
  the view, SEMICOLON the booster. Indices in min/h/keys.mjs GAME.
- The switch is object type 66 (&42). Its flags go 0 to 128 when touched (loop 84-94), and read 64 later.
- The Pericles floor (landing) is at about (2556,2282); the type-70 object at (2564,2344) is not the landing point.
- Teleport lands about 7 px from where R was pressed (2556,2282 -> 2549,2282).
- The grenade (type 80) is at (3073,2523) on a ledge; the ship must be beside it at about its height.

## Why the enhanced key log does not give the route here
The enhanced key log (`port/build/min/loopkeys.bin`) replayed on this build diverges from the enhanced route at
about sample 100 (the first switch touch is at 85; positions differ by 5 px in y at sample 100, and energies differ
by loop 1222). So the route had to be built from loop 0 on this build, as done here.

## Not done / next
- Bridge roof door: the enhanced route flies to (2440,2400) with the grenade (enhanced sample 942), retrieves
  and drops it on the door (990-996), and drops into the bridge (about 1000-1223). Not attempted.
- Flying the grenade to the bridge roof needs the teleport destination and a controlled descent; the reactive
  controller has not been tried there.

## Session 2: fork, segments 7-9 (loop 3,275)
- **fork works.** `port/build/min/stim/elkx` (source `elkx.cpp` beside it; the `mkelkx.sh` line plus `fork`, `exit`, and SIGCHLD ignored so children do not linger as zombies). `Game.fork()` in ctl.mjs returns a child controller on two FIFOs (`fin`/`fout`, opened synchronously then used as non-blocking sockets: async `createReadStream` on FIFOs exhausted Node's thread pool with 20 children). `close()` sends `exit`. Test: `node test_fork.mjs`: identical state after 60 loops in parent and child; 20 children with distinct key runs (20 distinct, 60 loops each in 0.8 s). Forks run concurrently, so `searchFork` and `greedy` in seg/lib.mjs search candidates from one state.
- **Replay tool:** use ctl.mjs (`loadTo` in seg/lib.mjs) for replay checks. `min/h/elkrun.mjs` starts its key file at a different loop (after the first process_keys) so `KEYS=run.keys.bin node min/h/elkrun.mjs` replays misaligned. `min/h/video.mjs` with `KEYS=` now starts at the first process_keys, as ctl.mjs does. The check at loop 3,275 (seg 9 end) matched exactly.
- **Helper:** seg/lib.mjs: `loadTo(loops)`, `commit(name, g, parentLoops, {...})` (appends the segment's keys to run.keys.bin, writes seg/NAME.keys/end, and updates segments.json and run.marks.json), `searchFork`, `greedy`, `rng`, `checkpoint`.
- **s07 bridge grenades** (loop 2,667): Q with COMMA onto the two grenades in the bridge (slots 1, 7), S each; pockets 2.
- **s08 out of the bridge** (loop 3,139): flyTo up through the roof hole (the first waypoint 2446,2400 stalled: the ship first needs to get under the hole at 2450,2448), up to 2448,2405, 2454,2383, 2475,2274, 2646,2274, landed at 2651,2504.
- **s09 landing gear** (loop 3,275): flyTo 2566,2506, R. The airlock/hull part was tried and dropped (below).

## What failed (session 2)
- **Airlock and hull grenade (enhanced 1868-1941).** A plain P climb stalls at py about 2496 near x 2556-2565 (vy about -1); the enhanced key sequence 1756-1900 replayed here stalls the same way. W-heavy climbs (P+W on 60% of loops, fork-searched, 24 candidates) clear py 2342 but at x 2700-2850, and from the top (2626,2331 or 2739,2337) the hull point 2532,2328 was not reachable: flyTo stalls at x about 2624, and a greedy fork search (16 candidates x 20 loops, 150 stages) ends at 2603,2355 without entering. The walkthrough says a bird must be led to the cannon to push the ship up through. Not reproduced. The hull grenade is skipped, so the run keeps 2 grenades.
- **Green door (enhanced 2164-2304).** Retrieve (G), drop (M) at the hole bottom (2449,2658), walk and climb away. The armed grenade (type 18) lands at about 2455,2683; the door is object 12, type 60 at 2432,2688 (flags 128). Results: with the enhanced keys after M, the ship was hit to 0-9 energy and near-death teleported to the spot. With the drop and a climb back to 2448,2552, the energy fell from 255 to 0 during the first 60 loops after M: flying objects of types 68 and 24 appear at the drop (1-2 each, speeds 15-60) and hit the ship; the blast (at the 96-loop fuse) did not destroy door 12. A 40-loop trial with a single DOWN (or UP) press just before M kept energy at 255, but the fuse had not run. Not finished: the blast effect on door 60 and on the ship is unresolved. The objects of types 68 and 24 at the drop are not understood (hovering balls or shots from the turret; enhanced pans the view up after the door to avoid balls).

## Hand-tuned in session 2
- s08: waypoints 2450,2448 / 2448,2400 / 2454,2380 / 2475,2270 / 2650,2270 / 2650,2470 (enhanced s2b track, with the first moved under the hole).
- s09: spot 2566,2506 (enhanced sample 1750).

## Session 3: segments 10-13 (loop 4,644): hull grenade, green door, long shaft
- **s10 hull** (3,452): the airlock is a shaft 3-4 px wide. A P climb passes only with px held at 2563-2566 (the cannon's x,
  read from the object list: type 70 = &46 sits over the shaft); at any other x it stalls under the hull at py 2496, which is
  what stopped session 2. The ship then lifts the cannon; a seeded greedy fork search (30 candidates x 24 loops a stage,
  3 stages) pushes it west and puts the ship in the hull beside the grenade; W/Q with COMMA picks it up; S; T. Pockets 3.
  No booster is involved (the enhanced script pressed only P, P+Q, P+W; "boosted" was a word).
- **s11 green door** (3,743): R again at the gear, DOWN x2, G, walk west and fall down the hole, M on landing, T at once,
  wait at the gear for the blast (63 loops), R. Energy 255, door gone (checked: explosion at its place, then passed through).
- **s12 through the door** (4,103): Q to the hole, flyTo down through the door's place and round to 2403,2816.
- **s13 shaft** (4,644): UP x3, flyTo up the diagonal to 2312,2640, fall down the shaft at x 2308 (px held +-3), R at the
  foot (2306,4202; the enhanced route's foot is 2308,4202). Energy dips to 215 in the fall and is 255 at the end.
- Replay of run.keys.bin from loop 0 with ctl.mjs: loop 4,644, px 2306, py 4202, energy 255, pockets 2 (matches s13's end).

## Game facts (session 3)
- The type numbers in the earlier sections are decimal. In hex, as the disassembly names them: &12 armed grenade, &18 pistol
  bullet, &44 explosion, &50 grenade, &46 cannon, &3c door, &1f the turret over the hole (2440,2496), &42 switch.
  Session 2's "flying objects of types 68 and 24" were explosions and the turret's bullets, fired straight down the hole.
- **A teleport uses up the remembered position.** The next T, and the teleport at death, go to the start of the game
  (2454,1930). Press R again after every T (the walkthrough says "teleport and remember again").
- Turret bullets: a ship standing at the hole's foot goes 255 to 115 in 150 loops. Do not wait there.
- Grenade blast at the green door: a ship on the floor of the west alcove (2385,2653, the enhanced retreat) loses 96; a ship
  hovering in the alcove (2387,2636) dies; a ship teleported to the gear loses nothing, and the door still goes
  (objects near the grenade stay live while the ship is away for 60 loops).
- The fuse runs from the grenade leaving the pocket (G), not from the drop: G at the gear, drop 150 loops later, blast 63 after M.
- Energy comes back by itself, about 4 in 10 loops.
- Object slots can read as position 0,0 for a loop; match objects by type and place with a radius, over several loops.
- `flyTo` with `still: 6` (accept a moving arrival) follows the enhanced golden track's points through passages well.

## For the next agent
1. Next goal is enhanced s4a (`stimulus/derivation/src/7bfaae2bb6e1.mjs`): from the shaft foot, pan the view LEFT (the second
   turret stays off screen), pick up the grenade beside the second turret, S (3 held), T back to the shaft foot, then R
   AGAIN (see above). Then s4b (`063f08643147.mjs`): up the shaft to the cavern at 2292,3392.
2. Method that worked every time here: print the enhanced golden positions for the sample range
   (`stimulus/run.golden.json`, every 25 samples), use them as flyTo waypoints (tol 4-6, still 6), and read the object
   list with hex types before deciding anything. When a climb or passage stalls, sweep the held px (or py) in 3 px steps in
   forks before concluding it is blocked. When an object must be pushed, use the greedy fork search of s10 with a score
   that rewards the object's displacement.
3. Before any risky step make sure a remembered position is fresh (R), since death teleports to the last one, or to the start.
4. Scripts take `DRY=1` (s10-s13) to run without committing.

## Hand-tuned in session 3
- s10: hull floor = cannon rest y - 6; the point beside the grenade = grenade - (8,12); search seed 7, 30 x 24, move set.
- s11: fall and landing detection (py 40 / 100 below the walking level, |vy| <= 4); 2 loops between M and T; two DOWN pans.
- s12, s13: the ten waypoints (enhanced golden track); shaft x 2308 +- 3; three UP pans (not shown to be needed here).

## Session 5 (Fable escalation): s19 replaced (loop 6,305): flask and ship out of the bee room
- **s19_throw** (6,184 -> 6,305) replaces s19_dash and s20_catch (their files are kept in seg/ but are not in segments.json
  or run.keys.bin). End: px 2068, py 3985 (the ledge at the mouth of the diagonal passage, below and east of the door),
  energy 253, flask held, 3 grenades. Replay of run.keys.bin from loop 0 with ctl.mjs gives exactly this.
- **Why s21 failed before:** s19/s20 never got out. An invisible switch in the tile west of the door (tile &7f,&77:
  x 2032..2047, y 3808..3839; background object &ae, triggered by type &4c only) closes the stone door (&80,&77; 16 loops,
  2 px a loop) when the FLASK enters it (flask x about 2030). The old run ended with ship and flask shut in; the wasps
  then kill the ship. The door's data byte is background_objects_data+&a7: &f1 shut, &f3/&77 open (it is opened when the
  ship passes the alcove by the yellow platform, loop 5,523), &75 closing.
- **Key names:** the throw key is `FULLSTOP` (not `PERIOD`: an unknown name in step() is silently ignored, so the old
  "throw" never happened). `S` does not pocket the flask; `T` does nothing while an object is held.
- **What worked:** W x21 from the room's west wall (it is at px 1987: no longer run-up exists) holding py near 3830,
  FULLSTOP x2 (flask leaves at about 60), keep W until px >= 2062, then chase with COMMA. The flask lands on the ledge
  at about 2055..2080, 3980 (it does not always: thrown at 69 from 17 W loops it falls down the shaft at x 2075 past
  y 4400 and its slot is freed; do not use that). Of W loops 21/26/27/28 x height 3828/3830 only 21 caught it.
- Facing: the held flask sits 13 px ahead of the ship facing east, 4 px behind facing west; a turn takes about 5 loops.
- **Next agent, first:** s21 = carry from 2068,3985 along 2069,3972 / 2098,3973 / 2124,3972 / 2138,3942 / 2152,3908 /
  2165,3872 and up through the platform. `seg/s21_carry.mjs` (parent now s19_throw, 6,305; uncommitted) is safe here (no
  wasps, energy 253, flask kept for 700 loops) but its random 10-loop search dithers: it passed 2069,3972 and 2098,3973
  and stalled at about 2100,3975 short of 2124,3972. Try flyTo (tol 4-6, still 6, vmax about 10 so contact is gentle)
  with the win tested on heldType 76 after each waypoint, re-picking with COMMA if dropped; check the facing (the flask
  ahead of the ship may be what catches in the low passage: fly it facing west, or tap Q to turn). The horizontal stone
  door at (&83,&77) (2096,3832) was closed by the same switch; it is not on this route.

## Session 6 (Fable escalation): s11-s13 regenerated on the build of 22 Nov 23:00 (loop 4,448)
- **s11_greendoor** 3,452 -> 3,599 (old build 3,743), **s12_throughdoor** -> 3,876 (old 4,103), **s13_shaft** -> 4,448 (old 4,644);
  each ends with energy 255, 2 grenades. `run.keys.bin` replayed from loop 0 with ctl.mjs matches every segment's end.json.
- **Why the turret hit the ship here.** The turret over the hole (&1f at 2440,2496) is not kept off by the pan in either
  build: it enters the object list when the ship is about 90 px away (px 2476-2491; on the old build too, checked on a copy
  of it). Once there it fires at random: `find_a_target_and_fire_at_it` fires on a loop when energy/8+2 >= timer_2 (a random
  byte), about 7% of loops, 80 energy a hit. The old route's walk (150 loops, about 100 in the turret's sight) was clean by
  chance of phase: on the OLD build the same walk with no DOWN pan or one is clean, with three it takes 4 hits. On this
  build DOWN x2 takes 2 hits and no pan takes none: any change of timing or view re-deals the shots. It is not line of
  sight, a firing timer, or a strict on/off-screen rule.
- **The fix:** less time in sight, and the phase chosen from state. s11 and s12 fly (flyTo, speed up to 60) to the hole's edge
  2446,2540 and dive with L; 24 candidates (idle 0..16 x speed 60/40/30) are run in forks to the segment's goal and the
  soonest with energy 255 is played (about half the candidates are clean). No pans, no energy wait.
  **These two searches depend on the exact parent state: if anything earlier changes, re-run s11 then s12 (they re-pick).**
- **The grenade's fuse runs from G** (about 115 loops: G at 3,465, door gone at 3,581, 12 loops after the drop), so a
  fast trip leaves almost no wait at the gear.
- **What the pan does now.** LEFT/RIGHT move the view half a square a press, to +-2 (one square); UP/DOWN to +-1 half
  square (16 lines): further presses do nothing (old build: a whole square a press, to +-4 vertically). A vertical pan
  no longer takes an object's square off the view, so it cannot be used to keep turrets, balls or wasps from coming into
  play: wherever the old route panned to avoid something (s13's UP x3, s4a's LEFT for the second turret), expect the
  thing to be live and plan for it (speed, a phase search by fork, or another line). A pan still changes the game's
  timing (the random phase), so it is one more thing a search can vary, nothing more.
- **s13:** UP x3 kept (it is one half square now). The uncapped fall (speed 64) struck the shaft's sides at py 3189 and
  3852 (72 and 32 energy; no objects near): the fall is now held to 52 with P (one 24 strike, 255 at the foot, and 40
  loops sooner). At 44 the ship comes to rest on a ledge at 2315,3850: the foot is now tested by py >= 4190.
- A copy of the old build, for comparisons (`BUILD=dir node seg/...`; ctl.mjs reads BUILD), was in the session scratchpad
  (`scratchpad/base/e`); it will not last. `old-build/run.keys.bin` replays on it exactly.
- **Next:** s14_grenade2 from 4,448 (2306,4202): the script as it is, parent loop changed; it pans LEFT for the second turret,
  which will now be live: use the fly-fast and fork-search pattern of s11/s12 there if it takes hits.

## Session 7 (Fable escalation): s14 and s15 on the build of 22 Nov 23:00 (loop 4,922)
- **s14_grenade2** 4,448 -> 4,720 and **s15_cavern** -> 4,922 (2292,3406); energy 255 throughout, 3 grenades, R pressed at
  the shaft foot after the teleport. `run.keys.bin` replayed from loop 0 with ctl.mjs matches all 15 end.json files.
- **Why the second turret nearly killed every try.** It (&1f at 2464,4096) fires ICER bullets (type &13), not pistol
  bullets: 160 energy a hit (255 -> 95) with a knock-back of 40, and a second hit kills (the ship then reappears at the
  shaft foot). The firing rule is the same random one (fires when energy/8+2 >= a random byte; its energy is 129 when it
  enters the object list, about 64 px from the ship, and rises 1 every 4 loops to 192: 7-10% of loops; it never fires
  below 128). The rate does not depend on the ship's energy or distance. What matters is the line of fire: the bullets fly
  level from the turret, so a ship above the ledge's lip is exposed, and a ship below the lip on the west side
  (2408,4106) is sheltered (60 loops hovering there, no shot at all). A slow search above the lip (12-loop greedy
  stages, an energy term in the score) cannot work: a stage cannot see the shot coming, and one hit is already a failure.
- **What worked:** no pans; flyTo the shelter 2408,4106; one dash over the lip (climb to py 4080, then steer onto the
  grenade + (4,-14) at speed 16 with COMMA down every loop: the pick-up comes on the move at about 2427,4075, 65 loops);
  S on the first loop held; T as soon as pockets_used is 3. 64 dash variants (wait 0/3/6/9 in the shelter, lip height,
  aim, speed) are run in forks to the teleport; 4 were clean; the soonest is played. **The pick depends on the exact
  parent state: if anything earlier changes, just re-run s14 (it re-picks).** The lip blocks a direct line: aim points
  lower or further west than about (0,-14) from the grenade stall on the slope at 2414,4083.
- s15: the RIGHT x2 pans are gone (s14 no longer pans LEFT); the rest as before.
- **s15-s18, s19_throw, s21-s23 now read their parent's end from segments.json** (`segEnd("name")` in lib.mjs), so they
  can be run in order as they are: `node seg/s16_terrace.mjs`, s17_platform, s18_flask, s19_throw, s21_carry, s22_pool,
  s23_remember (`DRY=1` first). Their waypoints and seeds are the old build's: where one takes a hit or stalls, use the
  shelter-then-fork-pick pattern of s11/s12/s14 (fork candidates to the segment's goal, play the soonest clean one).
  `pool(items, fn, 8)` in lib.mjs keeps at most 8 forks live.

## Session 8 (23 Nov build, port/build/min/e): s01-s25 regenerated; stopped at s26 (green key)
- The previous build's outputs are in `prev-build/` (run.keys.bin, run.marks.json, segments.json, seg/*.keys.bin and *.end.json).
  `run.keys.bin` and `segments.json` were started again; every segment is written by `commit()` (lib.mjs; `regenerated` and
  `extra` fields added). `node` replay from loop 0 with ctl.mjs matched every segment's end.json after s15, s17, s23, s25.
- What the build changes (sections 15-16): pans are whole squares again (UP x3 in s13 is the enhanced route's, and it worked).
  Vertical catch-up is faster. Ends on this build (old build's in brackets):
  s01 201 (201); s02 615 (615); s03 2095 (2095); s04 2157 (2157); s05 2433 (2433); s06 2579 (2579); s07 2667 (2667);
  s08 3139 (3139); s09 3275 (3275); s10 3452 (3452, 3 pockets); s11 3599 (3599); s12 3876 (3876); s13 4448 (4448, UP x3 kept);
  s14 4719 (4720: one loop less, same state: 2309,4202 energy 255, 3 grenades); s15 4943 (4922: the cavern point 2291,3406);
  s16 5411 (5190: terrace 2219,3830, energy 253); s17 6588 (5636: the platform by flyTo, see below; the bee-room door 2070,3830);
  s18 6896 (5806: flask held); s19 6975 (5900: flask caught, ship 2068,3957, flask still held); s21 7354 (6812: alcove, flask held);
  s22 8037 (7517: flask dropped in the pool, full); s23 8073 (7529: remembered above the pool, 1944,3638).
  s24 8656 (new: enhanced 5061-5497, fire and floating island, 12 idle loops by the fire at 2072,3448); s25 9038 (new: enhanced 5497-5675
  to the pit bottom 2161,2844; energy 253).
- **s17 changed**: the greedy fork search (s10's pattern) wandered off to 2165,3965. A plain flyTo to 2168,3820 (tol 3, max 400)
  reaches the platform from the s16 end in every variant tried (fork tests: tol 3, tol 6, vmax 10, still 6, via 2190,3822 or
  2200,3822): the flyTo is used now, the greedy is a fallback only.
- **s24/s25 choices**: s25's approach to the pit has a flying object (type &11, object 8) moving at about 2157,2837 near the pit.
  Direct approaches to 2164,2842 lost most of the energy in forks (the 0-loop and 16/24/36/48-loop waits: energy 0-60). The clean
  ones (energy 253) were 4, 8, 16, 20, 28, 32, 40, 44, 52, 56 loops of waiting at 2152,2800 before the flyTo to 2164,2842 (no via
  point). s25 uses 32 loops (fork-picked from 21 waits, 0-80 in steps of 4, with and without a 2156,2822 via point).

## Stopped at s26 (green key, enhanced 5675-5772), after more than 15 minutes
- Goal: pick up the green key (object type &53, object 6, at 2160,2866 on the s25 end, 22 px below the ship; it falls slowly) with COMMA,
  pocket it (S), and teleport back (T) to the remembered place above the pool (the enhanced route: grab, S, T, settle 100).
- Tried, all failed: (1) flyTo to 25 hover points around the key (dx -8..8 by 4, dy -14..0 by 4, flyTo tol 3, then COMMA with thrust
  combinations for 60 loops): only the points 0,-14 / 4,-14 / 8,-14 were reached, none picked the key up, and most approaches lost
  energy to the flying object (its velocity is about 24 px a loop near the shaft). (2) A seeded random fork search (48 candidates of 60
  loops, moves of L, W, Q, P with and without COMMA): no pick-up in any; many runs ended with energy 0 (the ship falls down the shaft
  or is hit).
- Not tried: hovering in the shaft above the pit (the object is faster there), waiting for the object to move off (the state changes
  with the wait, so a fork scan over longer waits, 100-300, and the object's motion should be read first), and the enhanced route's
  own grab helper (`g.grab`, type 0x53, max 60) with its mpc approach (its source: stimulus/derivation/src/fce7abc54a5c.mjs; it
  started from the enhanced state at s7b, which is the same pit).
- Where to resume: from segments.json's s25_greenkey end (9038). The probes are in the scratchpad (k26.mjs, pk26.mjs, rs26.mjs).
  The enhanced route's remaining segments after the green key: 5772-6043 (flask carried down into the fire chamber), 6043-6399 (fire
  door), 6399-6915 (RCD), 6915-7296 (small craft), and so on to the end at 115,548 samples.

## Session 9 (Fable escalation): s26_key (9,197): green key collected, back at the pool, remembered
- **s26_key** 9,038 -> 9,197: L+COMMA at the pit bottom (12 loops), T x2, rest at the pool (1941,3706, in the water beside the
  full flask), R x2. Energy 254. `run.keys.bin` replayed from loop 0 with ctl.mjs matches all 25 segments' end.json files.
- **Why session 8 saw no pick-up: it was looking for the wrong sign.** A key is a COLLECTABLE (`handle_collectable`: types
  &51-&57 keys, &59 booster, &5a pistol, &5b icer, &5c discharge device, &5d plasma gun, &5e suit, &5f-&63 immunities and
  whistles). The loop after COMMA picks it up it is COLLECTED: its byte goes 0 -> &ff (`keys_collected` + type - &51; the green
  key is `keys_collected+2`), a sound plays and the object is removed. It is never seen as `heldType`, `pockets_used` does not
  change, and S is not needed. Test `(await g.hex("snapr " + P.keys_collected.toString(16) + " 8"))[type - 0x51]`, as s26 does.
  Session 8's probes very likely collected the key and went on pressing keys until the wasps killed the ship.
- **What a pick-up needs** (`pick_up_object`, `can_we_pick_up_object` in port/min/exile.6502), all four on the loop COMMA is down:
  1. the ship is TOUCHING the object: `this_object_supporting` (the player's) is the object's slot. It is a collision, not a
     distance: hovering near does nothing; press the ship onto the thing (L onto something below, Q/W into something beside);
  2. the ship faces it (angle between them against the ship's facing): Q+COMMA for a thing to the west, W+COMMA to the east;
  3. the object is pickable (its palette byte's bit 7); 4. the hands are empty (`object_held` >= &80: drop with M first).
  No placeholder to touch first, no flag to release. A held thing other than a collectable then shows as `heldType`.
  The enhanced route's helper (`Game.grab` in harness/bjplay.mjs) is this in fork form: COMMA with each of nothing, Q, W,
  CONTROL, L, CONTROL+W, CONTROL+Q held, then two-phase lists; s27 has it for ctl.mjs (`seqs`, `run`).
- **The &11 objects are wasps** (six about the pit, energy 10, speeds to 48). They did not touch the ship in any of 8 waits
  tried (0..20 loops before the pick-up); the pick-up takes 12 loops, so no pan and no shelter was needed. s26 still
  fork-picks the wait, in case a changed parent re-deals them.
- A teleport lands in the remembered SQUARE's stored place: here the ship comes to rest in the pool's water at 1941,3706.

## s27 (full flask down into the fire chamber, enhanced 5772-6043): COMMITTED 9,197 -> 10,196 (see the session 9 note below)
- Works (DRY=1 node seg/s27_water.mjs, about 60 s): the pick-up in the pool (Q+COMMA, 7 loops: 53 of the 128 grab lists
  work), and the carry 1942,3632 / 1990,3624 / 2040,3624 / 2078,3662 / 2101,3688 with the water kept (loop 9,839).
- **What spills a full flask** (`handle_flask_full`): when it touches nothing, its larger velocity component >= 10; or a wall
  collision of 20 or more. Then its timer is set (16) and it empties: test `slots[held].timer` as well as type &4d (s27's
  `okf`). A turn (W after Q or the reverse) swings the flask across the ship and adds to its speed: stock flyTo at vmax 10
  and 7 spilt it on the first turn, vmax 5 kept it but took 850 loops. s27's `carry` (gain 0.5, vmax 7, dead band 1,
  one-loop key lag) kept it; the flask's peak was 11 while touching the ship.
- **The hole at 2101,3695 is the open problem.** Without the flask the ship drops through it by gravity alone at px 2102-2103
  facing east (flags bit 7 clear; facing west the same place reads about 2 px more), from 3695 to 3726 and on down a wider
  shaft to the chamber floor (3806); either side is floor at py 3695-3701. With the flask: facing east the flask is 13 px
  ahead and rests on the east floor; facing west it is 4 px behind and 2 below, and the ship came to rest at 2101,3695 and at
  2103,3697 (not through), then after 50-250 loops at rest the pinched flask is thrown (v -36) and spills. Tried and failed:
  flyTo straight down; a hold-x sweep 2092..2110 by 3 in both facings (one, x 2101 facing east, reached 3710 and then spilt
  in the fall: the fall must be braked with P below the lip); a random greedy and a two-move greedy by fork (stuck at 3701).
  The enhanced route wriggled here for 100 samples (5925-6010 at 2100-2103,3691-3694) before dropping, flask in hand.
- Next to try, in order: (1) from that x 2101 facing-east case, find the 1-px band: sweep px 2099..2106 by 1 in each facing
  with the ship set down at vy <= 3 and P braking as soon as py > 3703 (env X0, XH, CREEP, VD in s27 are that last stage);
  (2) drop the flask (M) so that it falls down the hole by itself (as s22 dropped it down the pool's shaft), at under 10,
  then follow and re-pick it in the chamber: check in a fork that it lands full (a wall hit of 20 empties it);
  (3) the other way into the chamber, if there is one (s22 came up a shaft at x 2188, 3812 -> 3700).
- The greedy stages there cost 150 forks each: keep candidate lists short (at most 8 forks live, `pool`).

## Session 9 (continued): s27_water COMMITTED (10,196); stopped at s28 (fire door)
- **s27_water** 9,197 -> 10,196: full flask picked up in the pool (fork-picked grab, 7 loops), carried to 2101,3688, then the
  x 2188 shaft (s22's route reversed): carry 2114,3686 (vmax 5), carry 2188,3700 (vmax 7), carry 2186,3812 (vmax 6). Flask held
  (slot 6, type &4d, timer 0) at 2186,3808 in the fire chamber's EAST part; energy 254. Replay from loop 0 matches end.json.
- **The hole at 2101 is not the way** (dead end for the full flask, both tried in this session):
  - M over the hole (x 2098-2108 by fork, 1 px): the flask lands on the ledge beside the hole (2096-2110 at py 3697) or
    falls through only when the ship is at 2108 facing west; dropped from the lip it falls 110 px and lands on the chamber
    floor at speed 43: it spills (timer 16, empty by 17 loops). Free fall spills: any drop deeper than about 24 px spills.
  - Carry down the hole (1-px sweep 2099-2106 each facing, P braking below 3703): every run spilled (2100, 2102), pinned at
    2099/2101/2103 py 3695, or bounced east (2104-2106). Same as s27's notes.
- **The fire chamber's west part (2100,3810, the fire door) is NOT reachable from the east part along the floor.** Probe
  (seg/s28_fire.mjs, not committed): mpcTo (fork MPC, the enhanced route's rule plus a spill penalty) from 2186,3808 to
  2100,3810 went west along py 3807-3810 and the flask spilled at about 2139,3808 (cost jumped to 528).
- **The way back up to the pool side with the flask also spills**: carry 2188,3700 at vmax 7 spilled at the top of the shaft
  (2182,3703, v -35: the P ascent overshoots); at vmax 4 it stalled at 2147,3787 with the flask pinned against a wall at
  2158,3791 (W+P forever); mpcTo to 2188,3700 reached the pool side at 2109,3673 and spilled there (timer 15).
- **What to try next (not done)**: (a) the enhanced route's own s8a path, not ours: it carried the flask DOWN the 2101 hole with
  `mpc` (horizon 10, moves [], L, L+Q, L+W, Q, W, P, cost = distance + 4 x energy lost) from 2101,3688 to 2101,3808 in 120
  steps, so the hole is passable with an MPC whose cost includes the flask (the probe's mpc did not include the hole run:
  it started at the pool side, after a spill). Retry: s27's X0 leg to 2114,3686 on a fresh carry, then mpcTo(2101,3808)
  with a spill penalty, and only then the fire door. (b) Re-pick the flask: if it spills, the empty flask lies at the spill
  place and can be refilled in the pool (s22 filled one by dropping it down the pool's shaft), but that is a long detour.
  (c) Slow the x 2188 ascent (P thrust gain lower; the stall at 2147,3787 is a W-press against a wall: a carry target inside
  a wall is the likely cause). Probe scripts: seg/s28_fire.mjs (its legs print traces; LOGM=1 logs the MPC).
- The enhanced route's s8b (6043-6399) starts from 2100,3810 holding the flask: TAB (turn: not a key in this harness; W/Q
  turn the ship by their taps), mpc to 2103,3810, M, R, up the hole (no flask), 2186,3700 -> 2183,3812 -> 2140,3816 (alcove),
  wait for the fire door: that part is the rest of s28 once the flask is at 2100,3810.
- Replay check after s27: `loadTo(10196)` from loop 0 matches seg/s27_water.end.json (px 2186, py 3808, energy 254, held 6, heldType 77).

## Session 10 (Fable escalation): s27 REPLACED (9,919, down the hole at 2101); s28 NOT done: the fire is not live when the door opens
- **s27_water replaced** 9,197 -> 9,919 (was 10,196 by the x 2188 shaft; that script is kept as `seg/s27_water_shaft2188.mjs`, not in
  the manifest). Same pick-up and carry to 2101,3688 (loop 9,839), then `mpcTo(2101,3808)` with the enhanced move set
  (none, L, L+Q, L+W, Q, W, P), 2 loops a step, and the HORIZON fork-picked: 6, 12 and 14 pass the hole with the water
  (14 is soonest, used); 7, 8, 9 and 10 do not (10, the enhanced value, dithers on the lip at 2101,3701 for ever: that is what stopped
  session 9). End: 2100,3804 on the fire door, flask full (timer 0), energy 254, the fire (&37 at 2098,3853) live below.
  Why replaced: the east part is the wrong side of the door for the water; the enhanced route is down this hole, and it works.
- **Replay check:** `node check_replay.mjs` replays run.keys.bin from loop 0 and compares every segment's end.json:
  26 segments (s01..s27), 9,919 loops, 0 mismatches.
- **s28 (seg/s28_fire.mjs, NOT committed; it was committed once, found false, and taken out again).** All of this works
  as the enhanced route does it, first try: MPC on the door, M (flask at rest at 2105,3817 on the door's east half), R, P up the hole
  (top at 9,995), flyTo 2186,3700 / 2183,3812 / 2140,3816; the door (&3e, 2096 -> 2081) starts to open when the ship passes
  x 2176, and the flask falls 25 loops later. **But the fire is not put out**: the flask ends empty (&4c) on the floor and a teleport
  back shows the fire still there (the ship then falls through the open door onto it: 160 energy, then death, back to the pool).
- **Why (from the code and traces).** `handle_flask_full` kills the fireball only if the flask is TOUCHING the fire object
  (`this_object_supporting` = a &37) while its timer runs. The fire object leaves the object list when the ship climbs the hole
  (gone by loop 10,000) and is NOT back when the ship reaches the alcove: the flask falls through an empty square, hits the
  RCD/floor at speed 23 and spills there. The object list is FULL (16 of 16) all through this trip: RCD, 2 wasps, 3 x &49,
  &2e, &42, &3d, &40, &41, a far fire (&37 at 2114,3470), the door, the flask, and one slot (11) that rotates. Nothing leaves in
  300 idle loops at the shaft foot. In the alcove, LEFT x2 pressed AFTER arrival brings the fire back about 32 loops later
  (three runs: 10,314..10,332), which is 7+ loops too late; pressed before or during the approach it did not come at all
  (16 timings x speeds in `seg/s28_probe_pan.mjs`: none put the fire out; two got the fire back after the spill).
  East of the trigger (x >= 2177) no pan (LEFT x2..6, with DOWN) made it live in 80 loops.
- **A correction to the spill rule above (session 9):** read `handle_flask_full` again: the speed test (>= 10) applies when the
  flask IS touching something; free fall alone does not spill (seen here: the flask fell at up to 25 with timer 0 and spilt on
  landing: wall collision >= 20, or touching the RCD at >= 10). How a held flask at 11 survived is not explained; treat 10 as the limit.

### For the next agent (s28)
1. The whole question is: fire object live (near 2098,3853 in `slots`) BEFORE the flask reaches y 3846, about 25 loops after the
   ship crosses x 2176. Test every idea with the true sign: the &37 near 2098,3853 present before, gone after, with the view on it
   (s28_fire.mjs has `fire()`, and dies rather than commit). "Flask is &4c" is NOT the sign: it also means spilt on the floor.
2. Not tried, in the order I would try them: (a) free object slots before the trip, so the fire can come back by itself: find what
   holds the far objects (&42/&41/&49/&3d at y 3640, &37 at 3470, wasps) in the list and whether a different way round (or a wait
   elsewhere, or a view pan during the climb) lets them go; read the demotion rule (exile.6502 about line 6995, `this_object_offscreen`,
   `gravity_flags_18`) and `pull_objects_in_from_tertiary_stack` (a square's object comes in only with a free slot);
   (b) delay the fall: is the door's opening tied to the ship staying in the alcove? If leaving shuts it and the flask can be kept
   off the opening the first time (e.g. dropped at the hole's foot but beside the door, if there is floor beside it), open the door,
   pan LEFT x2, wait for the fire, and only then let the flask on; (c) open the door FIRST (alcove trip before the water, from
   the pool: is the door still open 300 loops later?), then bring the water down the hole and drop it (M) from a hover above the
   open door with the fire live under the ship: the hole descent's last 100 px would need braking (it lands at speed 14-59 now);
   (d) compare with the enhanced build's object list at the same moment (its view is wider): if the fire is simply on screen there,
   this is a consequence of the port's window and worth telling the user.
3. s29 (seg/s29_rcd.mjs, not committed): T x2, rest, fork-picked grab of the RCD (&4e at 2096,3861, under the door), S, R. It
   refuses to go on if a fire is near after the teleport. The RCD is not a collectable (&4e < &51): it is held, then pocketed.
4. Loading to 9,919 takes about 40 s: put several experiments in one script and run them in forks from one load (`pool`, 8).

## Session 11: s28_fire COMMITTED (9,919 -> 10,417): the fire is out. The cause was the stimulus's own view pan, not the port
- **Cause.** s13 pressed UP three times (loops 3,876-3,885) and s16 twice (4,943-4,948), copied from the enhanced route, and nothing
  undid them: `scroll_offset_y` was -4 (its limit) from 4,943 on. On this build (view 4 squares high, as Model B's) that puts the view's
  top 5.5 squares above the ship: the view was rows 113.2-117.2 with the ship at 119.3 (THE SHIP IS BELOW THE VIEW, off the picture,
  from s13 to s27) and the fire at row 120.4. The fire stayed in the list only while it was within the removal radius; the climb
  took the view to row 108 and it was removed, and its row could never enter the view again. (s13's note "the pan is limited to one
  half square" is wrong: each UP is one whole square, reached slowly.)
- **Fix in s28:** DOWN x4 at the start (offset back to 0, 30 idle loops). Then session 10's route unchanged and WITHOUT any LEFT pan: the
  fire stays in the object list all the way round (checked at the shaft foot), the door opens, the flask empties at 2105,3838 in the
  fall (loop 10,304) and the &37 at 2098,3853 is gone and stays gone for 110 loops with its square in view. End 2145,3818, energy 254.
- **Replay check:** `node check_replay.mjs`: 27 segments (s01..s28), 10,417 loops, 0 mismatches.
- **Port difference (small, not the cause).** Objects come into the list when their square is on a strip ENTERING the view (the column
  at `screen_start_square_x` or at +VW-1, the row likewise) and leave by `is_object_offscreen` (view rectangle + radius). The port
  keeps the player 3 squares from the left edge (`VW DIV 2`, VW = 7; Model B: 4) with the same 4 to the right, and pans x -2..+1
  (Model B -2..+2): so to the WEST everything enters and leaves one square nearer the player than on Model B; east, up and down are the
  same. `get_object_distance_from_screen_centre` (x - 4 - start) only sets sound volume and which object `reserve_objects` evicts.
  With the pan at -4 Model B would have lost this fire too.
- **For the next agent:** the view's pan is now 0: keep it there (do not copy the enhanced route's UP/DOWN/LEFT/RIGHT pans: its view
  is 8 squares high). s13..s27 were recorded with the ship off the picture; they replay correctly, but if the run is to be WATCHED they
  should be regenerated without the UP pans (s13 and s16 first; everything after depends on them). Next: s29 (seg/s29_rcd.mjs, not
  committed: T x2 to the fire door, grab the RCD under it).

## Session 12: pan fix, s13..s25 re-run with view 0 (run ends at 9,893; s26..s28 STALE)
- **Rule now in force:** a view pan is used only for a written reason (an enemy's square kept out of view so that it does not
  trigger), is recorded in the segment's script and marks, and is undone (DOWN for each UP) as soon as the reason has passed,
  at the latest by the segment's end. Every committed segment now records `pan_offsets_at_end` in its `.end.json` and in its
  `segments.json` entry (`pans()` in seg/lib.mjs reads `scroll_offset_x` 0x8e51 / `scroll_offset_y` 0x8e53). All are 0 at 4612..9893.
- **Before:** `pre-panfix/` holds run.keys.bin, run.marks.json, segments.json and every seg/*.keys.bin and *.end.json of the old run
  (s13 UP x3, s16 UP x2: the view sat at -3/-4 from loop 3,886 to 9,921).
- **s13** (end 4,612, was 4,448): UP x3 removed; the same waypoints; the fall is longer (the foot at py 4202).
- **s14** (end 4,862): unchanged route (no pans); dash re-picked by fork (wait 6, lip 4080, aim 0,-14, vmax 16; 7 of 64 clean).
- **s15** (end 5,086): unchanged. **s16** (end 6,386): UP x2 removed; greedy with STAGES=80 (env; default 40 stalled at speed 14
  at 2223,3834). It wandered for about 1,300 loops (energy 255 throughout); it could be shortened.
- **s17** (end 7,580, was 6,588): UP x2 added for a reason: birds (type &29 at about 2170..2176,3813..3827) hit the ship from
  255 to 68 on the platform approach at view 0. With UP x2 the approach has no hits. DOWN x2 once through the platform (py >= 3868).
- **s18** (end 7,808): flask picked up by seeded fork search, as before. **s19_throw** (end 7,878): unchanged route.
- **s21_carry** (end 8,275), **s22_pool** (end 8,984), **s23_remember** (end 9,005), **s24_fire** (end 9,439): unchanged routes
  at view 0; all committed without retries (s24 was run twice from the same parent: identical result).
- **s25_greenkey** (end 9,893): UP x2 at the shaft top (reason: a flying object by the pit, type &11 at about 2159,2830, hit
  the ship on the approach at view 0: energy 255 to 77 in the first try); DOWN x2 at the pit bottom. The pit bottom is now
  2166,2850 (not 2164,2842): the check tolerance is 10 px.
- **check_replay.mjs:** 24 segments (s01..s25), 9,893 loops, 0 mismatches.

### STOPPED at s26_key (the green key) after more than 15 minutes; s27 and s28 are stale
- s26 cannot collect the key from the pit bottom at view 0. The key (type &53) lies at 2160,2864 (ship at 2166,2850, 14 px away).
  L+COMMA for 80 loops: no pick-up in any of 8 waits (wait 0..20). In s26 the wait-then-L+COMMA variant failed for all waits.
- Tried: (a) flyTo 2160,2858 (tol 4, still 6) then L+COMMA: the flight arrived with energy 66 in one run (a hit on the way, not
  identified: the wasps &11 near the pit at 2148,2789 and 2175,2965 are candidates) and picked up a wasp (held type &11) in
  another; (b) the same with UP x2 first (view -2): no arrival (stuck at 2161,2844 at speed 3), and a wasp was picked up.
  The probe from the same parent is NOT deterministic across pooled forks (the same flyTo gave energy 66 in a pool, 254 alone): check
  for an RNG or timing state that is not in the fork before trusting any fork result here.
- Next to try: find the object that hits at the approach (trace hits with objects within 40 px, as probe26d does) and treat its
  reason as for s17/s25 (a pan with a reason); or shelter (wait at 2152,2800 as s25 does) and then approach straight down the
  key's column (x 2160), not diagonally; check the key stays where it is.
- The segments.json entries of s26_key, s27_water and s28_fire were REMOVED from `segments` and kept under `stale_pre_panfix`
  (their old files are in `pre-panfix/`). Their scripts (seg/s26..s28) have the pan records added but have NOT been run on this
  line. Re-run each in order from s25's end (9,893) and commit. s28's view-0 end is the test: the fire must go out.
- s29 (seg/s29_rcd.mjs), the enhanced route to victory: not started.

## Session 13 (Fable escalation): s26-s29 on the view-0 line (run ends at 11,556); no pans needed
- **s26_key** 9,893 -> 10,045. Two separate things stopped session 12:
  1. *No pick-up:* on this line the ship rests on the pit's EAST LEDGE (2166,2850) facing west, the key 6 px west and 14 px below
     (2160,2864). L presses the ship onto the ledge, never onto the key (`object_stack_supporting[player]` stays &81 = nothing: session 9's
     rule 1, touching). Q slides it west onto the key (supporting = 5, the key's slot); L+Q+COMMA collects it at loop 9,898.
  2. *What hits the ship:* wasp slot 6 (type &11, energy 10). It circles at 2140..2156,2765..2800 and dives onto the ship 35 loops after
     s25's end: touch at 9,928 (energy 254 -> 62), dead at 9,941 if the ship stays. With COMMA down at that moment the wasp is what gets
     picked up (session 12's "held type &11"). Handled by being gone: key at 9,898, T at once. No pan, no shelter.
  The Q lead (0..10 loops) is fork-picked; all 8 were clean (energy 255). Forks agreed with the main line (no nondeterminism seen).
- **s27_water** 10,045 -> 10,765: script unchanged. Grab Q+COMMA (3 loops), same carry; hole horizons 7, 12, 14 pass (7 soonest, used);
  6 drops the flask, 8/9/10 dither on the lip. End 2102,3810 on the fire door, flask full, energy 255.
- **s28_fire** 10,765 -> 11,474: session 11's DOWN x4 removed (the pan is 0 already; checked at start and end). On this line the door is
  open and the water is on the fire while the ship is still at the x 2188 shaft's foot, so the old "fire live at the shaft foot" check was
  replaced by a per-loop watch: the &37 at 2098,3853 leaves the list at loop 11,223 with the flask at 2098,3842, timer 15 (spilling, 11 px
  above it), and does not come back (recorded as `fire_out_loop`, `flask_at_fire_out`). The script dies unless that is what happened.
- **s29_rcd** 11,474 -> 11,556: T x2 lands at 2101,3835 (in the open doorway, where the fire was: energy stays 255, a second proof the
  fire is out); grab Q x8 then CONTROL+COMMA (13 loops, 27 of 128 lists work); S; R. RCD pocketed (pockets 4), remembered at 2106,3835.
- **check_replay.mjs:** 28 segments (s01..s29), 11,556 loops, 0 mismatches. All `pan_offsets_at_end` 0. `stale_pre_panfix` removed from
  segments.json (the old entries are in pre-panfix/segments.json).

### For the next agent
- Next is s30: the enhanced route's 6915-7296 (small craft); read its source in stimulus/derivation (segments.json there names it), start
  from s29's end (11,556: ship 2106,3835 under the fire door, RCD in pocket 4, remembered there, energy 255).
- Before trying a pick-up, print `object_stack_supporting[player]` (P.object_stack_supporting + player): if it is not the thing's slot,
  no COMMA will work; move until it is. Before blaming "something" for hits, trace energy and objects within 90 px per loop in ONE fork.
- Two wasps (&11) are about the fire chamber (2070,3840..3950) at s29's end; they did not touch the ship there.
- Keep the pan at 0; a pan needs a written reason and its undo in the same segment.

## Session 14 (Fable escalation): s30-s33 (run ends at 13,595): small craft, robot, pistol, shaft, fire pot; no pans
- **s30_small** 11,556 -> 12,688 (seg/s30_small.mjs: the Haiku agent's s30_grenade.mjs cut at "robot gone"; its route was right and
  only its pistol tail failed). Up the x 2101 hole, to the alcove 2140,3816 (R), G until the RCD is in hand, aim point 2160,3655,
  SPACE (door &3d at 2188 slides up 3649 -> 3618, robot &21 wakes at 2201,3663), G until a grenade, hover, SPACE (arm), 72 loops, M, T,
  140 idle, fly back: robot gone, energy 255. Grenade grid 16 candidates, 2 clean (hover 2160,3655, 12 idle, drop delay 74 or 82).
- **s31_pistol** 12,688 -> 12,868: flyTo 2166,3660 / 2200,3655, MPC with COMMA to the pistol, then grab list [P x4, then W] + COMMA:
  collected at 12,848 (`keys_collected+9` = &ff). 2 of 168 grab lists work.
- **s32_shaft** 12,868 -> 13,449: the enhanced waypoints with plain flyTo, P up the x 2066..2071 shaft to py 2960 (speed -64), flyTo
  2070,2700 to rest. Nothing touched the ship.
- **s33_firepot** 13,449 -> 13,595: R; flyTo 2072,2694; fork-picked crossing (Y 2694, wait 0) to 2012; key 1 (pistol selected).
- **check_replay.mjs:** 32 segments (s01..s33), 13,595 loops, 0 mismatches. All `pan_offsets_at_end` 0.
- Left in seg/, not segments: s30_probe0..5, s30_grenade.mjs, s30_pistol_probe.mjs (Haiku's), s33_probe.mjs, s34_probe.mjs.

### For the next agent
- **Pocket cycling.** G (one loop, then 5 idle) brings the next pocket's thing to the hand; with something in the hand it goes back to
  the pockets and the next comes out. Loop `G` until `heldType` is what you want (&4e RCD, &50 grenade): at most 4 presses here.
  `pockets_used` counts pockets only (4 with all pocketed, 3 with one in hand). A hit that takes the energy to 0 SPILLS a pocket
  (a grenade fell out at the fire pot in a probe): treat any energy loss as a failed candidate.
- **RCD.** In hand, SPACE once from 2160,3655 (west of the craft, level with the door): the door is open 12 loops later (test: the &3d at
  x 2188 has py < 3645). No facing or aim keys were needed. The RCD stays in the hand; G then swaps it for a grenade.
- **Grenade in hand.** SPACE with a grenade in hand ARMS it (the fuse runs from that SPACE); M drops it; T on the next loop. Drop
  delays of 88+ loops after arming kill the ship (energy 0 in every such candidate); 74/82 after a 12-loop wait are clean.
- **The robot (&21)** wakes when the door opens, at 2201,3663 inside the craft, and comes out after the ship: with a bad drop it was
  found alive at 2112,3697, 2099,3851 and 2282,3857 (it roams far). It did no damage in the 86 loops between door and drop at the
  hover point 2160,3655; from 2146,3662 every candidate lost energy. After the blast it is gone from the list and stays gone.
- **Collectables need the FACING too.** The pistol is a &49 placeholder at 2208,3642 until the ship is within a few px, then &5a.
  The ship was touching it (`object_stack_supporting[player]` = its slot) with COMMA down and nothing happened while it faced west
  (flags bit 7): W+COMMA collects it. A removed object's slot can keep its type with x,y = 0: test by place, not by type alone.
- **Fire pot** (corridor at the shaft top): a fireball &37 comes up to 2050,2699..2705, on the flight line, at intervals; it is listed
  only when close, so MPC does not see it coming. One touch 255 -> 95, the next kills. Fork-pick the wait (7 of 16 clean here).
- **Death** in the probes put the ship in the fire chamber (2099,3837), not at the place remembered last: do not rely on R as a net.
- **Next: s34, the white birds** (enhanced 8016-8360 after "ready", source 9ec0f3c5df18.mjs: fire macros picked by search, its
  s10d.json; golden track 1972..2016,2689..2700). From s33's end (2014,2698, pistol selected, facing EAST) a creep west to 1972 over
  190 loops met no bird: only a &40 at 1908,2696 is listed. SPACE fires a &18 bullet the way the ship faces (east there, speed 64).
  Find the birds first (further west, or they come on a trigger), find the turn key (the enhanced TAB; none of that name in
  h/keys.mjs GAME: flying Q turns the ship west), then search fire macros by fork with score = birds' energy + 4 x energy lost.

## Session 15 (Fable escalation, Haiku agent): s34 white birds NOT found; stopped after the 15-minute limit
- No new segment: segments.json still ends at s33_firepot (13,595). check_replay: 32 segments, 0 mismatches.
- **seg/s34_probe2.mjs** (from s33's end, enhanced track 1990,2698 -> 1972,2698 -> 1980,2700 -> 2000,2694 -> 2016,2696, 25 loops
  each, scanning all object slots within 400 px): no type &2f (the enhanced beam's bird type) at any point. Objects seen: &11 x5 at
  about 2100..2166, 2950..3019 (energy 7..10, fast-moving, 250+ px south of the corridor; the 'flock below'?), &05 at 2096,2944,
  &50 at 2112,3064 (energy 127, static). Nothing spawned in the corridor between x 1972 and 2016.
- **seg/s34_probe3.mjs** (same start, 24 seeded random macros of 40 loops from SPACE/W/Q/P/UP/DOWN/K/O, by fork, score = energy of
  the &11/&2f objects within 330 px + 4 x ship energy lost): every candidate left the &11 birds at 7..10 energy; best scores ~17-20
  only from the ship's own motion. Ship energy stayed 255 in all 24. No candidate damaged a bird.
- Resolved in session 16 (below): the birds exist and were 7 px beyond where these probes stopped (x 1972; they come out at x <= 1965).
  The &11 group to the south are wasps round a nest (&05), not the birds. (No emulator but the project's own harness is used on this project.)


## Session 16 (Fable escalation): s34-s38 (run ends at 15,343): white birds shot, corridor, cavern, gap, RED KEY collected
- **What the birds are.** Background object &04 of the standard game (exile.6502, "Background objects" table): square (&77,&54) =
  px 1904..1919, py 2688..2719, handler &09 `handle_background_object_emerging`, type &2f, data &88 = "bush not listed, 2 birds".
  They live in the BUSH (&40 at 1908,2696). The handler runs (a) when the square is on a strip ENTERING the view (flag &80) and (b) for
  the one random square near the player each loop (flag &10): either pulls the bush in and, because this square is h-flipped
  (orientation bit 7; the bush's flags are &81), lets a bird out at once at 1910,2715 (energy 125); (c) with flag &20 (an object's wall
  check in the square) a bird comes out 9 times in 256. So the trigger is the VIEW: the bush's column (119) enters when the ship is at
  px <= 1965 (the view's left edge is 3 squares west of the ship); the second bird follows within a loop or two. Sessions 14/15 stopped
  at x 1972, 7 px short. The enhanced build's wider view let them out at 2012. Left alone they do 24..48 a touch and kill the ship in
  60 loops (seg/s34_probe4.mjs). The five &11 to the south are WASPS round a nest (&05 at 2096,2944), nothing to do with this.
- **s34_birds** 13,595 -> 13,979: creep west until a &2f is listed (13,807), then 6-loop macros picked by seeded fork search (24
  candidates of 3 macros a stage, the best one's first played; score = damage to the birds, kills, 4 x energy lost, station 1972..2030):
  both dead after 22 macros (13,939), ship energy 255 throughout. A pistol bullet takes 10 (bird 125: 13 hits each); bullets fly 4 px a
  loop and drop. **FUNC turns the ship** (`player_facing`, zp &df bit 7); thrusting W/Q also sets the facing, so "retreat east then fire
  west" is W..., FUNC, SPACE (macros eastT/brakeW). COPY must not be pressed (the loop never returns: pause).
- **s35_corridor** 13,979 -> 14,419: I (aim recentred: firing_angle &7d -> &81), flyTo west through the bush square to 1600,2694.
- **s36_cavern** 14,419 -> 14,880: 1548,2699, out of the west end (1398), up to 1384,2552, west to 1300,2580. The enhanced RIGHT x2 /
  LEFT x2 pans are not copied: nothing touched the ship.
- **s37_gap** 14,880 -> 15,230: 1300,2670 / 1200,2678 / 1120,2640 / 1060,2585 / 1031,2572. **No pan.** The flock (background object
  &bd: 5 white birds at square (&47,&59), row 89) comes out only if its square enters the view; this view is 4 rows high and its
  bottom edge never passed row 85.75 on this leg (`view_rows` in the end.json; the scripts die if any &2f is listed). The enhanced
  build's 8-row view reached it: hence its UP x2. A pan here would hide nothing that is in view now.
- **s38_redkey** 15,230 -> 15,343: P up the gap (x 1027..1033) to py 2519; the wind (above row &4f, py < 2528) throws the ship east
  at up to 126; MPC with COMMA toward the placeholder (&49 at 1104,2522): it turns into the key (&52) at 15,282 and the key is COLLECTED
  at 15,283 (`keys_collected+1` = &ff): no chase at all. Then a survival MPC (horizon 30): ONE knock of 128 at 1154,2508 (15,290), after
  which Q or L+Q on the ground holds the ship against the wind. End: at rest at 1228,2507, energy 139, pockets 3, pan 0.
- **check_replay.mjs:** 37 segments (s01..s38), 15,343 loops, 0 mismatches. All `pan_offsets_at_end` 0.
- Left in seg/, not segments: s34_probe4.mjs (the bush trigger), s34_probe5.mjs (turn key, plain fight), s35_probe.mjs (waypoint runner
  with object and energy log: `FROM=<segment> WPS='[[x,y,tol],...]' node seg/s35_probe.mjs`).

### For the next agent
- **Next: enhanced 9711-10583** (source 71ed0e13419a.mjs): east along the surface in the wind to the Pericles. On the enhanced route this
  leg ended with the ship shot by the turret at the landing gear and a near-death teleport to the Perseus, then a 1,250-loop rest
  (10583-11831): decide first whether that is wanted here, or a controlled arrival.
- **The wind is the danger, not objects.** Idle in it the ship reaches 126 east and each bump of the surface costs 128 (two = dead; at 0 a
  pocket spills). What works: stay ON the ground and hold Q (or L+Q): the speed stays under 35 and falls to 0. So go east in short
  releases (let go of Q for a few loops, then Q again), fork-picked with a horizon of 30+ loops (12 was too short to see a knock coming)
  and cost 4 x energy lost. Energy comes back at about 4 every 16 loops: a rest at 1228,2507 holding Q to 255 costs about 460 loops (try it
  in a fork first: check that Q alone keeps the ship still for that long).
- The knock at 1154,2508 might be avoided by reaching the placeholder slower (the reach MPC arrives at v 111): add a speed term to the reach
  cost in s38 and re-run it (s38 is the last segment, so nothing depends on it yet).
- Enemy squares come in by the VIEW's edge columns/rows: before blaming a pan or an RNG, compute where the ship must be for the square to
  enter (left edge = ship's column - 3, right = +3; rows as `view_rows`) and probe to THAT point, not to the enhanced route's point.

## Session 17 (Fable escalation, Haiku agent): s38 speed term kept; s39_surface COMMITTED (15,431 -> 16,327); stopped before 11,831
- **s38_redkey re-run with a speed term** (env SPD, default now 3; the reach/chase MPC cost adds SPD x (|vx|+|vy|)). Dry runs from s37's end:
  SPD 0: end 15,343 energy 139, at rest (the old result). SPD 1: energy 255 but still moving 96 east at 1502. SPD 3: end 15,431 at
  1211,2507, energy 255, v 18,6 (the reach arrives slower, the knock of 128 is avoided). Kept SPD 3 (committed; the old end is in
  nothing now: segments.json's s38 end is 15,431).
- **s39_surface** 15,431 -> 16,327 (seg/s39_surface.mjs; env WPS = "x,y;x,y"; survival MPC by fork, 9 constant moves held 30 loops each,
  2 loops played; cost = distance + 4 x energy lost + speed). Waypoints 2000,2506 / 2400,2507 / 2556,2282 (the Pericles floor): ship
  arrives at 2552,2284 with energy 255, no knock, no turret contact. Mistake to avoid: a first waypoint at 1600 sent the ship back
  west into a wall at 1733 (the ship had been blown past it); the goal is east.
- check_replay.mjs: 38 segments (s01..s39), 16,327 loops, 0 mismatches. All pan offsets 0.
- Not done: enhanced 10583-11831 is a rest to full energy (the ship is already at 255: skipped). Next is enhanced 11831-12107 (toggle
  the switch and reopen the Perseus floor doors; source s12c, stimulus/derivation/segments.json), then 12107-12801 (land east of the
  Pericles, down the hole past the turret), 12801-13010 (RCD in hand), 13010-13345 (shaft bottom beside the red door). Not attempted in
  this session: the enhanced route runs to about 91,923 samples (stimulus/README.md "run.*"); the minimal build is at loop 16,327
  against enhanced sample 10,583, so most of the route is still ahead.

### Session 17 (continued): s40_perseus 16,327 -> 16,523 and s41_switch 16,523 -> 16,629 COMMITTED; STOPPED at s42 (the Perseus floor's second door)
- **s40_perseus** (seg/s40_perseus.mjs; env SH=20 SPW=0.05): north from the Pericles floor (2552,2284) to 2505,1901 (enhanced 11831 was at
  2502,1898), energy 255. Lesson: with speed weight 0.5 and horizon 10 the MPC sat on the floor (P's gain cost as much as its speed).
- **s41_switch** (seg/s41_switch.mjs): the enhanced s12c keys (W to x 2514, 3 idle, Q to x 2503) then a survival MPC down to py 1953 (the
  plain idle fall overshot to x 2481 and stuck on the floor). Switch &42 at 2521,1912 flags f80 -> f2 -> f0 (toggled); door &3c at
  2496,1920 slid from x 2485 to 2496 (open). Ship at 2493,1954, energy 255. Replay: 40 segments, 16,629 loops, 0 mismatches.
- **STOPPED at s42 (after more than 15 minutes):** the ship cannot get below py 1954 at x 2493..2503. A second &3c door sits at
  2496,1976 (flags f0, static, timer 0); the ship rests on it. Tried (all in forks or probes, none passes): the enhanced's L pulses
  (20 L, 20 idle, 4 rounds); MPC with L moves (horizon 12); Q 1-3 loops or W 1-3 loops before the pulses (x 2496..2503); idling 200 loops
  (the door does not open with time); one W touch of the switch from x 2516 (no effect on the door). Enhanced's s12c start state
  matches ours (both doors at 2496,1920 and 2496,1976), so the difference is probably in a flag or timer not visible in the object list.
  Next to try: read the door's tile/flags in memory (the enhanced's 12107 start: stimulus/derivation/src/caaae9ffa967.mjs loads out/s12c.bin),
  or find what opens door 2 (the enhanced passed it at 12107 with the L pulses, so check the enhanced's switch timing in s12c).
- Probe files left in seg/: s40_probe.mjs, s41_probe.mjs, s42_probe.mjs (read-only).

## Session 18 (Fable escalation): the Perseus floor doors explained; s41_switch REPLACED by s41_doors (16,523 -> 16,637)
- **How the doors work** (port/min/exile.6502: `handle_door`, `handle_switch`, `switch_effects`, `switch_effects_table`). A door's
  state is one byte, `background_objects_data[object_stack_data_pointer]` (upper door &3c at 2496,1920: pointer &0f; lower door at
  2496,1976: pointer &29; the switch &42 at 2521,1912: pointer &15). Bit 0 = LOCKED, bit 1 = opening/open, bit 2 = moving, bits 4-5
  the door's kind. These two are kind 0, AUTOMATIC: an unlocked door opens when an object heavy enough (`can_object_trigger_switch`)
  rests on it and the shared `door_timer` is 0; the timer is then set to 60 and counts down; the door shuts when it passes 20; nothing
  reopens it until the timer is 0 again. No switch is needed to pass an unlocked door: stand on it.
- The switch does not "open" anything: each touch EORs its own data bit 0 and EORs bit 0 (locked) of every door in its list (both floor
  doors). A touch counts when a heavy object is in contact and the switch was not touched in the last 7 loops (`this_object_tx` is a shift
  register of contacts), so a ship lingering at x >= 2512 toggles it again and again.
- **What was wrong.** On this run the doors were never locked (data 0 at loop 90 and at 16,523; switch data &0b): the enhanced run's
  "reopened" does not apply. s41_switch touched the switch THREE times (16,537 lock, 16,545 unlock, 16,607 lock): the ship slipped
  through the upper door as it locked, and the lower door stayed locked (data 1) for good. Idling could not help, and the single W
  touch tried in s42_probe unlocked it only while door_timer was not the issue: the probe did not then stand on the door.
- **s41_doors** (seg/s41_doors.mjs) 16,523 -> 16,637: hold x in 2498..2503, no thrust up, switch not touched (x max 2506); upper door
  passed at 16,592, lower at 16,637 (py 2002, energy 255). Checks in the script: switch data &0b, both doors' bit 0 clear, pan 0.
  The old s41_switch keys and end.json are in seg/superseded/ (its script is kept as a record; it is not in segments.json).
- seg/s42_probe2.mjs (read-only): prints the doors' and switch's data, tx, supporting and door_timer over loop ranges
  (`R=90-201:6,16523-16629:6 node seg/s42_probe2.mjs`): use it before blaming a door.
- **s42_hole** (seg/s42_hole.mjs, SH=20 SPW=0.05 now the defaults) 16,637 -> 16,993: enhanced 12107-12801. Waypoints 2520,2100 /
  2600,2250 / 2650,2380 / 2655,2465 (east of the Pericles) / 2590,2485 / 2500,2530 / 2384,2650 (bottom of the hole). Energy 255
  throughout, nothing touched the ship, no pan (the enhanced's "view still panned down" not copied: nothing needed hiding in this view).
  The runner now DIES when a waypoint is not reached in 800 loops (before, it fell through and printed "reached": the first list lost
  1,500 loops that way). The script's header and defaults were tidied after the run (the keys are the committed run's).
- check_replay.mjs: 41 segments (s01_switch..s42_hole), 16,993 loops, 0 mismatches. Pan offsets 0.

### For the next agent
- **Next: enhanced 12801-13010** (source stimulus/derivation/src/b4b41376f6cc.mjs): from 2384,2650 by 2425,2650 / 2436,2700 / 2437,2740 to
  2488,2754 (beside the red door, &3d near 2512), settle, face LEFT (FUNC turns; `player_facing` zp &df bit 7), take the RCD (&4e) out
  of the pockets (the enhanced tapped G up to 8 times until the held type was &4e: see s29_rcd.mjs for this build's pocket keys), turn
  to face the door, fire (SPACE): the RCD beam toggles the door's lock IF the right key is held (`toggle_door_locked_state` reads
  `keys_collected`; the red key was collected in s38). Then 13010-13345 (shaft bottom beside the red door).
- A door is one data byte (above). Read it (`seg/s42_probe2.mjs`, or `background_objects_data + data_pointer`) before and after the
  shot: bit 0 must go from 1 to 0. Kinds other than 0 do not use door_timer; check bits 4-5 of the red door's byte in `handle_door`.
- Do not copy an enhanced segment's KEYS when its reason does not hold here (s41: the enhanced doors were locked, ours were not). Copy
  its end state.

## Session 19 (Fable escalation): s43_red COMMITTED (16,993 -> 17,632): the RED DOOR is unlocked; the END STATE IS POOR (hover balls on the ship)
- **Which door.** The red door is the &3d at 2464,2945 (shaft bottom; data &11 = locked, key 1 = the red/yellow/green key of s38), NOT the
  &3d at 2512,2753 in the passage (data &71: `toggle_door_locked_state` asks for `keys_collected+7`, an unused slot: no key opens it by
  RCD). The enhanced 12801-13010 only took the RCD out beside the passage door; its shot that counted is 13345-13427. Session 18's note and
  the Haiku s43 (seg/superseded/s43_red_haiku.mjs: fire points beside 2512,2753, a keys_collected+7 poke) aimed at the wrong door.
- **s43_red** (seg/s43_red.mjs): survival MPC 2425,2650 / 2437,2700 / 2440,2740 (the turret &1f at 2440,2496 fires &18 bullets down the
  x 2437 shaft: plain flyTo lost 150 energy there; loose tolerances of 6 keep the MPC from dithering under fire) to the ledge 2487,2778
  under the passage roof; G x3: RCD in hand; down the hole (with the RCD held on the east side the ship passes only at x <= ~2466: waypoint
  2463,2800) to 2454,2889; dive (flyTo 2446,2940 for 20 loops), SPACE at 2445,2939 facing east, 2 idle, S: door data &11 -> &16
  (unlocked, opening), RCD pocketed (pockets 3), energy 255; MPC back up to the ledge. End 17,632: 2494,2774, energy 211.
- **The hover balls.** Background object (&97,&5c): a pipe of 4 hover balls (&1a, energy 4) at 2420,2952, the shaft bottom's row. The first is
  listed when the ship reaches py 2917 and they chase: on the shaft floor they take 255 energy in 30 loops; they FOLLOWED the ship up to the
  ledge (three within 12 px at the end, energy 211 and falling). Pans (UP/DOWN x1..4 made at py 2891) did not keep the first ball in
  (seg/s43_probe4.mjs); the enhanced UP x4 was made earlier and its view is taller.
- Without S straight after the shot the RCD was LOST from the hand in the climb (held -1, pockets 2): pocket before moving fast.
- check_replay.mjs: 42 segments (s01_switch..s43_red), 17,632 loops, 0 mismatches. Pan 0.
- Probes left in seg/: s43_probe.mjs (flyTo waypoints + doors' data), s43_probe2.mjs (where the hole is), s43_probe3.mjs (objects from a
  scratch checkpoint), s43_probe4.mjs (pans vs the first ball), s43_keys.mjs (Haiku's).

### For the next agent
- **First: redo s43's tail or deal with the balls.** The committed end has three balls on the ship. Either re-run s43 with a different
  ending (cut at the shot and fight), or start s44 with the fight: pistol (key 1 selects it; a bullet does 10, a ball has 4), macro search
  by fork as s34_birds.mjs (score = balls killed, 4 x energy lost); all 4 must die (the pipe's data counts them: &10, &0c, &08, &04, 0).
  If s44 cannot hold the energy from 17,632, re-run s43 with WPS3 changed (the escape) and judge by energy at +100 loops, not at the end.
- s43_red.mjs: RESUME=<scratch keys> WI=<n> skips the flight when the scratch checkpoints exist (they are session-local; without them the
  whole flight is about 4 minutes of MPC).
- Then enhanced 13427-13777: R at the shaft bottom, grenade in hand, step to 2484,2960 through the red door (a magenta robot &1c wakes;
  a red robot &1d was listed at 2440,3020), back to 2442,2962, arm (SPACE), 60 loops, throw, 150 idle: robot gone. The door (data &16
  after the shot, &10 at the end: unlocked, shut) is kind 1: see what opens it again (`handle_door`, X = kind) before flying at it.

## Session 20 (Haiku agent): s44_balls COMMITTED (17,632 -> 17,712): the hover balls are dead; enhanced 13427-13777 NOT started
- **s44_balls** (seg/s44_balls.mjs, K=40, STAGES=80, seed 1): seeded fork macro search with the pistol (selected). Three balls (&1a) gone
  (left the list from energy 4) by loop 17,672; none listed for 40 idle loops. Ship energy: min 211, end 231, pan 0, pockets 3.
  The pipe's data counts FOUR balls; only three were listed, so the fourth is unseen: it may still come out of the pipe at 2420,2952 when the
  ship is near it. Check this before relying on the shaft as clear.
- An earlier search (cost with a running-min energy bug) failed at energy 108; the fix was to charge energy lost from the stage start.
- check_replay.mjs: 43 segments (s01_switch..s44_balls), 17,712 loops, 0 mismatches.
- Not done: enhanced 13427-13777 (Remember; grenade; red door robot; see the session 19 "For the next agent"). The remaining derivation runs
  to 115,548 (about 98k loops); this is far from victory in one session.

## Session 21 (Fable escalation): s45_robot, s46_alcove, s47_piano, s48_bowl COMMITTED (17,712 -> 19,001): fourth ball, red door, robot, piano, soft floor
- **What reopens the red door** (&3d at 2464,2945, data &10: kind 1, unlocked). `handle_door`, X = kind (data bits 4-5): only kind 0 uses
  `door_timer`. A kind-1 door TOGGLES open/shut when a heavy object (`can_object_trigger_switch`: the ship counts) TOUCHES it while it is
  at either end of its travel and unlocked: touch it shut and it opens (data &16, y 2945 -> 2914 in about 15 loops) and STAYS open; touch
  it open (flying through it) and it shuts behind the ship. No timer, no resting. So: W into it from 2442,2962 until bit 1 is set
  (the ship bounces back at x about 2452), and do not touch it again.
- **The fourth hover ball** comes out of the pipe (2420,2952) about 60 loops after the ship reaches the shaft bottom (energy 4, it hugs
  the ship; an MPC that only dodges never settles). s45 shoots it with s44's macro search (6 macros, loop 17,964). A kill is counted only
  when the ball leaves the list with a bullet within 24 px in its history (a ball also leaves the list unshot).
- **Why every throw failed before** (Haiku's s45, now seg/superseded/s45_robot_haiku.mjs): (1) the ball was alive (energy 252 -> 176 in the
  G stage); (2) coming back west through the door SHUT it, so the grenade bounced off the door (vx 37 -> -13 at x 2461) and went off at
  the ship's feet; (3) M + T at the place just remembered teleports the ship onto its own grenade.
- **s45_robot** (seg/s45_robot.mjs) 17,712 -> 18,386: MPC down; ball shot; R at 2442,2962; G until &50; MPC to 2484,2960 until the magenta
  robot &1c is listed (it wakes at 2512,2988 and only patrols 2503..2541 at y 2988: it never came at the ship); back; W until the door
  opens again, 30 loops back to 2442,2962 facing east; SPACE (arms: the type becomes &12, its timer counts, it goes off at 96);
  hold d loops; FULLSTOP x2 (leaves at vx 37, lands 2495..2540 by 2985..3003). 72 candidates (d 30..80 x K 0/1/2 x hold/up x W 0/2):
  every d <= 60 kills the robot with no damage; d >= 70 goes off in the doorway and kills the ship. Chosen d 30. End: energy 253, hands
  empty, pockets 2 (RCD + 1 grenade), door open. No teleport used. Stage checkpoints (scratch) and RESUME=a|b|c for reruns.
- **s46_alcove** (seg/s46_alcove.mjs) 18,386 -> 18,592: enhanced 13777-13857 with NO pan: MPC 2474,2955 / 2505,2972 / 2562,2984 /
  2606,2975; nothing came out (no ball pipe was listed), energy 253. The ship rests ON the piano (&43 at 2605,2995).
- **s47_piano** (seg/s47_piano.mjs) 18,592 -> 18,734: fork macro search (K 40, seed 1, 17 macros): piano x 2605 -> 2574.9, energy 253.
  Firing level EAST from the corner bounces the bullets into the ship (253 -> 97 in three shots: seg/s47_probe.mjs).
  West of the alcove (x < 2585) a pit drops to the red robot's corridor (y 3020..3051, energy lost): keep x >= 2588.
- **s48_bowl** (seg/s48_bowl.mjs) 18,734 -> 19,001: enhanced 14001-14141. L+W for 39 loops sinks the ship through the soft floor in the
  alcove's right corner (py 3031; plain L, W or CONTROL do not); MPC by 2655,3040 / 2648,2990 / 2648,2925 to the two-transporter room,
  at rest at 2611,2922, energy 253. Two first lists failed: the bowl's floor is at py 3071 (a hover point 2650,3056 tol 6 was never
  held) and the column is at x 2647 (2655 +- 6 is in the wall).
- seg/s45_probe.mjs (the descent with the door's data a loop), seg/s45_trace.mjs (plays SEQ from a scratch checkpoint, objects per loop),
  seg/s47_probe.mjs (constant-key tries in forks from a segment's end: `PAR=s47_piano TRIES='L+W*90|W*90' node seg/s47_probe.mjs`).

### For the next agent
- **Next: enhanced 14141-14263** (stimulus/derivation/src/58f8f2aab85a.mjs): R in the room (the ship is at 2611,2922), then 2560,2918 /
  2530,2914 / 2502,2880 / 2502,2838 (the perch at the room's top-left, above the left machine), settle 40. Copy seg/s48_bowl.mjs
  (a waypoint runner: change PAR, WPS, the name and texts; drop the L+W line). When a waypoint is "not reached", read the last line:
  the ship at rest a few px off means the point is in a wall or in the air here: move the point, do not raise the loop limit.
- Then 14263-14381 (4f9d065cef36.mjs): from the perch, aim up (O x n, swept 2..20) and shoot the icer's placeholder on the ledge (it
  becomes &5b), then macro shots (s47_piano.mjs is the pattern: cost on the icer's place) knock it off the ledge to roll between the two
  beams; 14381-14641 a level shot knocks it into the right-hand transporter beam.
- State at 19,001: energy 253, hands empty, pistol selected, pockets 2 (RCD and ONE grenade), remembered place = the shaft bottom
  2442,2962, red door open, piano at 2575,2995, magenta robot dead, red robot &1d alive in the corridor at y 3020 (x 2400..2443), pan 0.
- A thrown grenade: SPACE arms it in hand (type &50 -> &12), it goes off when its timer reaches 96; FULLSTOP x2 throws at vx 37 the way
  the ship faces. Check that nothing (a door) is in its way; do not teleport to a place within 40 px of it.
