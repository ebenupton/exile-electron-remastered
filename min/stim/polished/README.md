# Polished stimulus (second agent)

Objective (from the user, revised): minimise thrust first, then total loops. Thrust = a loop with P (up), L (down) or the
booster held. Walking/pushing with Q and W on the ground, and falling, are not thrust. Among equally frugal solutions,
take the fewest loops. Each polished segment must reach the original's end state (position, standing or hovering,
energy >= original, pockets, held object, remembered position, world changes).

Per segment, segments.json records: original loops and thrust loops, polished loops and thrust loops, the replay check.

Files: seg/pNN_*.mjs (one script per polished segment), run.keys.bin (polished route so far), segments.json, run.marks.json.
Library: ../ctl.mjs (read only). Exploration scripts seg/explore.mjs, seg/p01_*.mjs are scratch.
