# Local mismatch (PDK sw_stat_mismatch = 1)

Schematic netlist; every m = N device is one instance with par = N, so its mismatch is that of N independent unit devices.  10 ms runs, classified over 3.3..10 ms.  Every run that is not in a terminal class after 10 ms (fixed point, stopped, large cycle, one-lobe periodic) was run again for 20 ms (classified over 6.7..20 ms), and the 20 ms result is used.

## typical, 27 °C: 8 seeds

- Code 128: chaotic for 8 of 8 seeds.
- Code 152: chaotic for 8 of 8 seeds.
- Code 176: chaotic for 6 of 8 seeds (seed 2: large-cycle, seed 4: large-cycle).
- Seeds with at least one non-chaotic code of the three: 2 of 8 (2, 4).
  - Seed 2: chaotic codes found in the trim sweep 96..240 step 16 and the three codes: 96, 112, 128, 144, 152, 160.
  - Seed 4: chaotic codes found in the trim sweep 96..240 step 16 and the three codes: 96, 112, 128, 144, 152, 160.

## ss, -40 °C: 8 seeds

- Code 128: chaotic for 6 of 8 seeds (seed 13: periodic-window, seed 16: periodic-window).
- Code 152: chaotic for 6 of 8 seeds (seed 12: periodic-window, seed 14: periodic-window).
- Code 176: chaotic for 6 of 8 seeds (seed 14: large-cycle, seed 16: large-cycle).
- Seeds with at least one non-chaotic code of the three: 4 of 8 (12, 13, 14, 16).
  - Seed 12: chaotic codes found in the trim sweep 96..240 step 16 and the three codes: 96, 128, 144, 160, 176.
  - Seed 13: chaotic codes found in the trim sweep 96..240 step 16 and the three codes: 112, 144, 152, 160, 176.
  - Seed 14: chaotic codes found in the trim sweep 96..240 step 16 and the three codes: 96, 112, 128, 144, 160.
  - Seed 16: chaotic codes found in the trim sweep 96..240 step 16 and the three codes: 96, 112, 152, 160.

Code maps: `sim/evidence/mismatch_stage1.md`, `sim/evidence/mismatch_trim.md`.
