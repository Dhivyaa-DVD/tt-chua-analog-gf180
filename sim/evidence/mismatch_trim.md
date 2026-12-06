# Mismatch trim sweep, codes 96..240 step 16, 10 ms runs, 20 ms for every run that is not in a terminal class after 10 ms

One character per code, codes 96..240 step 16.

Legend: `.` fixed point, `p` periodic (one lobe), `s` single scroll (chaotic), `D` double scroll (chaotic), `w` periodic window (lobe switching, exactly periodic, small), `L` large rail-limited cycle, `x` stopped (at rest in the last 10 % of the window), `?` other, `E` simulation error.

| corner | T [°C] | seed | code map | chaotic codes (s, D) | n chaotic | code 128 |
|---|---|---|---|---|---|---|
| typical | 27 | 2 | `DDDDDLLLLL` | 96..160 | 5 | double-scroll |
| typical | 27 | 4 | `DDDDDLLLLL` | 96..160 | 5 | double-scroll |
| ss | -40 | 12 | `swDDDDLLLL` | 96, 128..176 | 5 | double-scroll |
| ss | -40 | 13 | `pDwDDDwLLL` | 112, 144..176 | 4 | periodic-window |
| ss | -40 | 14 | `DDDDDLLLLL` | 96..160 | 5 | double-scroll |
| ss | -40 | 16 | `DDwwDLLLLL` | 96..112, 160 | 3 | periodic-window |

Codes chaotic in every row: 160 (1 code).
Codes chaotic in at least one row: 96..176.
Rows with at least one chaotic code: 6 of 6.
Class counts: `p` 1, `s` 1, `D` 26, `w` 5, `L` 27

Double-scroll runs, per row: spiral rate (V1 maxima per second, one maximum per turn), V1 and V2 peak-to-peak, and supply current (mean over the classification window).

| row | spiral rate [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |
|---|---|---|---|---|
| typical 27 °C seed 2 | 143–164 | 0.36–0.49 | 103–142 | 281–285 |
| typical 27 °C seed 4 | 145–172 | 0.36–0.48 | 97–136 | 282–286 |
| ss -40 °C seed 12 | 128–149 | 0.20–0.28 | 44–62 | 210–212 |
| ss -40 °C seed 13 | 128–163 | 0.19–0.29 | 42–68 | 210–214 |
| ss -40 °C seed 14 | 145–178 | 0.23–0.24 | 64–91 | 210–213 |
| ss -40 °C seed 16 | 148–179 | 0.22–0.30 | 58–86 | 208–211 |

Code 128, double-scroll rows: dominant spectral line of V1 (spiral frequency), V1 and V2 peak-to-peak, supply current.

| row | f [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |
|---|---|---|---|---|
| typical 27 °C seed 2 | 152 | 0.419 | 119 | 283 |
| typical 27 °C seed 4 | 60 | 0.417 | 113 | 284 |
| ss -40 °C seed 12 | 167 | 0.275 | 62 | 210 |
| ss -40 °C seed 14 | 167 | 0.241 | 75 | 211 |
| range | 60–167 | 0.24–0.42 | 62–119 | 210–284 |
