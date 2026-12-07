# Schematic netlist, typical 27 °C, 20 ms runs

One character per code, codes 0..248 step 8.

Legend: `.` fixed point, `p` periodic (one lobe), `s` single scroll (chaotic), `D` double scroll (chaotic), `w` periodic window (lobe switching, exactly periodic, small), `L` large rail-limited cycle, `x` stopped (at rest in the last 10 % of the window), `?` other, `E` simulation error.

| corner | T [°C] | code map | chaotic codes (s, D) | n chaotic | code 128 |
|---|---|---|---|---|---|
| typical | 27 | `....pppppDDDDDDDDDDDDDDDDDLLLLLL` | 72..200 | 17 | double-scroll |

Codes chaotic in every row: 72..200 (17 codes).
Codes chaotic in at least one row: 72..200.
Rows with at least one chaotic code: 1 of 1.
Class counts: `.` 4, `p` 5, `D` 17, `L` 6
Run lengths: 32 runs of 20 ms.

Double-scroll runs, per row: spiral rate (V1 maxima per second, one maximum per turn), V1 and V2 peak-to-peak, and supply current (mean over the classification window).

| row | spiral rate [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |
|---|---|---|---|---|
| typical 27 °C | 126–174 | 0.31–0.54 | 70–148 | 280–289 |

Code 128, double-scroll rows: dominant spectral line of V1 (spiral frequency), V1 and V2 peak-to-peak, supply current.

| row | f [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |
|---|---|---|---|---|
| typical 27 °C | 167 | 0.430 | 104 | 284 |
| range | 167–167 | 0.43–0.43 | 104–104 | 284–284 |
