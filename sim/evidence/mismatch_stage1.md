# Mismatch: codes 128, 152, 176, schematic netlist, 10 ms runs, 20 ms for every run that is not in a terminal class after 10 ms

One character per code, codes 128..176 step 24.

Legend: `.` fixed point, `p` periodic (one lobe), `s` single scroll (chaotic), `D` double scroll (chaotic), `w` periodic window (lobe switching, exactly periodic, small), `L` large rail-limited cycle, `x` stopped (at rest in the last 10 % of the window), `?` other, `E` simulation error.

| corner | T [°C] | seed | code map | chaotic codes (s, D) | n chaotic | code 128 |
|---|---|---|---|---|---|---|
| typical | 27 | 1 | `DDD` | 128..176 | 3 | double-scroll |
| typical | 27 | 2 | `DDL` | 128..152 | 2 | double-scroll |
| typical | 27 | 3 | `DDD` | 128..176 | 3 | double-scroll |
| typical | 27 | 4 | `DDL` | 128..152 | 2 | double-scroll |
| typical | 27 | 5 | `DDD` | 128..176 | 3 | double-scroll |
| typical | 27 | 6 | `DDD` | 128..176 | 3 | double-scroll |
| typical | 27 | 7 | `DDD` | 128..176 | 3 | double-scroll |
| typical | 27 | 8 | `DDD` | 128..176 | 3 | double-scroll |
| ss | -40 | 11 | `DDD` | 128..176 | 3 | double-scroll |
| ss | -40 | 12 | `DwD` | 128, 176 | 2 | double-scroll |
| ss | -40 | 13 | `wDD` | 152..176 | 2 | periodic-window |
| ss | -40 | 14 | `DwL` | 128 | 1 | double-scroll |
| ss | -40 | 15 | `DDD` | 128..176 | 3 | double-scroll |
| ss | -40 | 16 | `wDL` | 152 | 1 | periodic-window |
| ss | -40 | 17 | `DDD` | 128..176 | 3 | double-scroll |
| ss | -40 | 18 | `DDD` | 128..176 | 3 | double-scroll |

Codes chaotic in every row: - (0 codes).
Codes chaotic in at least one row: 128..176.
Rows with at least one chaotic code: 16 of 16.
Class counts: `D` 40, `w` 4, `L` 4

Double-scroll runs, per row: spiral rate (V1 maxima per second, one maximum per turn), V1 and V2 peak-to-peak, and supply current (mean over the classification window).

| row | spiral rate [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |
|---|---|---|---|---|
| typical 27 °C seed 1 | 139–156 | 0.34–0.42 | 85–106 | 283–286 |
| typical 27 °C seed 2 | 147–161 | 0.37–0.42 | 107–119 | 283–284 |
| typical 27 °C seed 3 | 140–157 | 0.35–0.43 | 81–106 | 283–286 |
| typical 27 °C seed 4 | 150–158 | 0.37–0.42 | 101–113 | 284–286 |
| typical 27 °C seed 5 | 139–163 | 0.34–0.42 | 92–112 | 284–287 |
| typical 27 °C seed 6 | 143–158 | 0.36–0.44 | 83–108 | 285–288 |
| typical 27 °C seed 7 | 138–156 | 0.35–0.43 | 81–104 | 283–286 |
| typical 27 °C seed 8 | 138–162 | 0.34–0.42 | 90–110 | 285–288 |
| ss -40 °C seed 11 | 136–147 | 0.20–0.27 | 38–58 | 211–214 |
| ss -40 °C seed 12 | 128–149 | 0.20–0.28 | 44–62 | 210–212 |
| ss -40 °C seed 13 | 128–135 | 0.19–0.22 | 42–50 | 212–214 |
| ss -40 °C seed 14 | 167–167 | 0.24–0.24 | 75–75 | 211–211 |
| ss -40 °C seed 15 | 129–150 | 0.21–0.28 | 49–66 | 211–214 |
| ss -40 °C seed 16 | 154–154 | 0.23–0.23 | 61–61 | 211–211 |
| ss -40 °C seed 17 | 136–150 | 0.20–0.27 | 47–63 | 211–213 |
| ss -40 °C seed 18 | 132–149 | 0.20–0.26 | 45–60 | 211–214 |

Code 128, double-scroll rows: dominant spectral line of V1 (spiral frequency), V1 and V2 peak-to-peak, supply current.

| row | f [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |
|---|---|---|---|---|
| typical 27 °C seed 1 | 168 | 0.420 | 106 | 283 |
| typical 27 °C seed 2 | 152 | 0.419 | 119 | 283 |
| typical 27 °C seed 3 | 166 | 0.433 | 106 | 283 |
| typical 27 °C seed 4 | 60 | 0.417 | 113 | 284 |
| typical 27 °C seed 5 | 168 | 0.423 | 112 | 284 |
| typical 27 °C seed 6 | 166 | 0.439 | 108 | 285 |
| typical 27 °C seed 7 | 166 | 0.428 | 104 | 283 |
| typical 27 °C seed 8 | 169 | 0.425 | 110 | 285 |
| ss -40 °C seed 11 | 169 | 0.274 | 58 | 211 |
| ss -40 °C seed 12 | 167 | 0.275 | 62 | 210 |
| ss -40 °C seed 14 | 167 | 0.241 | 75 | 211 |
| ss -40 °C seed 15 | 170 | 0.282 | 66 | 211 |
| ss -40 °C seed 17 | 166 | 0.266 | 63 | 211 |
| ss -40 °C seed 18 | 166 | 0.261 | 60 | 211 |
| range | 60–170 | 0.24–0.44 | 58–119 | 210–285 |
