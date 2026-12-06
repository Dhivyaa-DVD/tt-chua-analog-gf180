# Extracted-netlist corners: 1x2 layout against the 2x2 layout

Both layouts: merged extracted netlist (`ext2spice scale off`), gear, largest time step 20 ns. Run length 10 ms unless a cell is marked `*`; each run is classified over the last two thirds of the run. Each cell: 1x2 / 2x2 (`D` double scroll, `s` single scroll, `w` periodic window, `p` periodic, one lobe, `L` large cycle, `x` stopped, `.` fixed point).

Script: `scripts/compare_corners_1x2.py`. 2x2 values: `sim/evidence/corners_pex_2x2_ref.json`. 1x2 run lengths: 10 ms, 20 ms.

| corner | T [°C] | code 112 | code 128 | code 144 | code 152 | code 176 |
|---|---|---|---|---|---|---|
| typical | -40 | w / D | D / D | D / D | D / D | D / D |
| typical | 27 | D / D | D / D | D / D | D / D | D / D |
| typical | 85 | D / D | D / D | D / D | D / w | w* / D |
| ff | -40 | D / D | D / w | D / D | D / D | D / D |
| ff | 27 | D / D | D / D | D / D | w / D | D / D |
| ff | 85 | D / D | D / D | D / D | D / D | D / D |
| ss | -40 | D / D | w / D | D / D | D / D | p* / D |
| ss | 27 | D / D | D / D | D / D | D / w | D / D |
| ss | 85 | D / D | D / D | D / D | D / D | w / D |
| fs | -40 | D / D | D / w | D / D | D / D | D / w |
| fs | 27 | D / D | D / D | w / D | D / D | D / D |
| fs | 85 | D / D | D / D | D / D | D / D | D / D |
| sf | -40 | D / D | D / D | D / D | D / D | D / D |
| sf | 27 | w / w | D / D | D / D | D / D | D / D |
| sf | 85 | D / D | D / D | w / D | D / D | D / D |

`*` 1x2 runs extended to a longer run: ss -40 °C, code 176, 20 ms and typical 85 °C, code 176, 20 ms. Every other 1x2 run and every 2x2 run is 10 ms long.

Chaotic: 1x2 66 of 75, 2x2 69 of 75. Same class in 62 of 75 runs. Double scroll on both layouts: 61.

1x2 runs that are not a double scroll:

- ff 27 °C, code 152 (10 ms): periodic-window, period 7 maxima, periodic from 3.33 ms to the end, V1 0.437 Vpp
- fs 27 °C, code 144 (10 ms): periodic-window, period 10 maxima, periodic from 3.34 ms to the end, V1 0.396 Vpp
- sf 27 °C, code 112 (10 ms): periodic-window, period 10 maxima, periodic from 3.34 ms to the end, V1 0.462 Vpp
- sf 85 °C, code 144 (10 ms): periodic-window, period 6 maxima, periodic from 3.34 ms to the end, V1 0.501 Vpp
- ss -40 °C, code 128 (10 ms): periodic-window, period 14 maxima, periodic from 3.34 ms to the end, V1 0.269 Vpp
- ss -40 °C, code 176 (20 ms): periodic-3, period 3 maxima, periodic from 6.67 ms to the end, V1 0.117 Vpp
- ss 85 °C, code 176 (10 ms): periodic-window, period 3 maxima, periodic from 3.34 ms to the end, V1 0.382 Vpp
- typical -40 °C, code 112 (10 ms): periodic-window, period 7 maxima, periodic from 3.34 ms to the end, V1 0.334 Vpp
- typical 85 °C, code 176 (20 ms): periodic-window, period 2 maxima, periodic from 6.67 ms to the end, V1 0.408 Vpp

Runs with a different class:

- typical -40 °C, code 112: 1x2 periodic-window, 2x2 double-scroll
- typical 85 °C, code 152: 1x2 double-scroll, 2x2 periodic-window
- typical 85 °C, code 176: 1x2 periodic-window, 2x2 double-scroll
- ff -40 °C, code 128: 1x2 double-scroll, 2x2 periodic-window
- ff 27 °C, code 152: 1x2 periodic-window, 2x2 double-scroll
- ss -40 °C, code 128: 1x2 periodic-window, 2x2 double-scroll
- ss -40 °C, code 176: 1x2 periodic-3, 2x2 double-scroll
- ss 27 °C, code 152: 1x2 double-scroll, 2x2 periodic-window
- ss 85 °C, code 176: 1x2 periodic-window, 2x2 double-scroll
- fs -40 °C, code 128: 1x2 double-scroll, 2x2 periodic-window
- fs -40 °C, code 176: 1x2 double-scroll, 2x2 periodic-window
- fs 27 °C, code 144: 1x2 periodic-window, 2x2 double-scroll
- sf 85 °C, code 144: 1x2 periodic-window, 2x2 double-scroll

## Ranges over the 15 corners

| code | layout | chaotic corners | V1 [Vpp] | dominant line of V1 [kHz] | supply current, mean [µA] |
|---|---|---|---|---|---|
| 112 | 1x2 | 13 of 15 | 0.295–0.654 | 50–226 | 210–386 |
| 112 | 2x2 | 14 of 15 | 0.296–0.654 | 55–224 | 210–386 |
| 128 | 1x2 | 14 of 15 | 0.269–0.615 | 130–223 | 211–388 |
| 128 | 2x2 | 13 of 15 | 0.270–0.616 | 129–214 | 211–388 |
| 144 | 1x2 | 13 of 15 | 0.244–0.579 | 52–216 | 212–389 |
| 144 | 2x2 | 15 of 15 | 0.245–0.580 | 51–213 | 212–389 |
| 152 | 1x2 | 14 of 15 | 0.232–0.562 | 50–184 | 212–390 |
| 152 | 2x2 | 13 of 15 | 0.233–0.563 | 50–184 | 212–390 |
| 176 | 1x2 | 12 of 15 | 0.117–0.515 | 54–170 | 213–392 |
| 176 | 2x2 | 14 of 15 | 0.198–0.516 | 51–166 | 213–392 |

Runs that are a double scroll on both layouts: 61. 1x2 relative to 2x2: V1 amplitude -0.20 % to -0.11 %, supply current -0.00 % to +0.00 %. The dominant line is not compared run by run: in a chaotic spectrum it can jump between peaks (the 50 kHz values in the ranges table).
