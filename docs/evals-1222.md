# Evaluations of 2026-12-22 (the user's rulings: fidelity bar, twelve units, job padding, thunks, the plot logic's place)

## 1. The particle fidelity bar in the worst scenes

**What the check measures** (`min/h/pfid.mjs`, run alone by `gate/pfid.sh`): in two scenes of the recording, how often
a particle is stepped per game loop (the BBC original: 0.94 and 0.98), with other statistics of life, speed and
spread. The particles' pass steps every particle once for a loop; a loop that begins before the pass is done has no
pass of its own.

**Which scenes are the worst for particles.** Not the heavy loops: a loop of many fields has many units and its pass
finishes. The worst is a *light* loop in a *scrolling* field with *many* particles: the long slot steps the window
instead of running its eleven units, five or six units a field remain, and thirteen particles with a new one a loop
need about seventeen. The wind scene (loops 4,800-5,100: the man walks into the surface wind) is that case; the
thrust scene (loops 0-400: the jetpack, six particles) is the ordinary one.

**The rule now.** Ordinary scene (thrust): the bar is unchanged, 0.90 steps a loop. Worst scene (wind): the floor is
0.70 (it was 0.85); every other statistic of both scenes keeps its tolerance. A safety net stays in the game: a new
loop waits only while 20 or more particles of the pass in hand are still to step (`PQ_WT`, E19's wait; it was 10).

| build | thrust steps a loop | wind steps a loop | windows mean random / worst |
|---|---|---|---|
| P19 (before the tick moved to units) | 0.97 | 0.85+ (passed; not recorded) | 3.216 / 5.100 |
| E17 (tick in units) | 0.97 | 0.81 | 3.161 / 4.963 |
| P27 without any wait | 0.97 | 0.80 | 3.140 / 4.959 |
| P27 + E19, `PQ_WT` 10 (the first final build) | 0.98 | 0.89 | 3.149 / 4.958 |
| **E20: `PQ_WT` 20, wind's floor 0.70** | **0.97** | **0.83** | **3.132 / 4.936** |

Speed bought: -0.54% mean random, -0.45% worst windows (own worst 1% +0.34%, 0.1% +1.40%: 16 loops, two fields).
E18's guard (the tick not handed over when the pass is behind) stays removed: it cost 0.4-0.7% for 0.06 of a step.
The check is noisy by about 0.03; the floor leaves room for the speed still to come (each 1% of game speed costs
about 0.01 of a step in that scene), and evaluation 2 (more units) raises it again.
