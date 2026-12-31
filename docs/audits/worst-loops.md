# Did the worst loops get slower in round seven?  (the user's question, 2026-12-23)

The figure: the windows' own worst 0.1% (16 loops) 12.188 fields at the capped build (c1), 12.500 at l3. **They did not. No step of the round added work to them; the count of display ends moved.**

`bench/worst.py` follows the same loops through every build, all four timing twins; `bench/wsplit.sh` and `.py` trace them instruction by instruction and split each by what ran.

## Where they are
Nearly all in four scenes: 69594 (loops 99-107), 72209 (258-262), 71192 (106-112), 72643 (68-71). Those 25 loops, traced (real time, one twin):

| cycles | fin10 | fin12 | c1 (cap) | c4 | l1 | l3 |
|---|---|---|---|---|---|---|
| game logic | 2,406,286 | 2,449,233 | 2,447,443 | 2,446,397 | 2,447,829 | 2,447,572 |
| waits | 9,019 | 0 | 8,388 | 1,000 | 1,000 | 1,000 |
| sprite drawing | 808,059 | 772,785 | 775,938 | 762,954 | 770,036 | 776,338 |
| sound tick | 110,287 | 115,126 | 113,605 | 113,907 | 111,652 | 112,665 |
| the frame and its slots | 7,863,640 | 7,861,095 | 7,893,609 | 7,836,733 | 7,867,628 | 7,864,158 |
| **all, in fields** | 279.93 | 279.96 | 280.97 | 279.02 | 279.95 | 280.04 |

c1 to l3: logic +129 cycles over 25 loops, drawing +400, waits -7,388.

## Why the same loop reads 13.85, then 13.14, then 13.88
Each display end takes 27,700 cycles of frame and slots, 0.7 of a field, from whatever loop it falls in. A loop that finishes a few hundred cycles before one is 0.7 of a field shorter than one that finishes a few hundred
after. A loop of 12 fields crosses about 12 of them, and any change to the build moves where they fall. So one build's 16 worst loops are a draw: over the four twins c1 reads 12.188 to 12.438 (mean 12.312) and l3 12.375 to
12.500 (mean 12.453); in cycles 12.181 and 12.199. The 12.188 -> 12.500 set c1's luckiest draw against l3's unluckiest.

**Use the twins' mean, and the cycles, for the 0.1% figure; a single run of it is good to about 2%.**

## Against fin10
fin11 and later: logic +1.8% in these loops, drawing -4%, all +0.1% or less. The logic is the pool's fills (round five): five in these loops, four of them explosions changing colour, 7,700 cycles each of the game's time, where
fin10 drew the same images from the sheet twice each in the tail. In the worst loops the trade is even; it is what stopped the explosions flickering.

## The suspects, one by one
A big op held for the next tail: none of these loops has one. Waits on a held op: fewer than before. The two-field wait: 40 cycles a loop (the count read and zeroed), never a wait. The line tables: no boulder here. Displaced hot
images: the same sheet draws (38) in c1 and l3. `sp_iq`: inside the frame's figure, unchanged. The scroll step: not held by any step kept.
