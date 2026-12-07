# Extracted netlist of the 1x2 layout, 15 corners, 10 ms runs, 20 ms for every cell that is not a fixed point, stopped, a large cycle or one-lobe periodic after 10 ms

One character per code, codes 112, 128, 144, 152, 176.

Legend: `.` fixed point, `p` periodic (one lobe), `s` single scroll (chaotic), `D` double scroll (chaotic), `w` periodic window (lobe switching, exactly periodic, small), `L` large rail-limited cycle, `x` stopped (at rest in the last 10 % of the window), `?` other, `E` simulation error.

| corner | T [°C] | code map | chaotic codes (s, D) | n chaotic | code 128 |
|---|---|---|---|---|---|
| typical | -40 | `wDDDD` | 128..176 | 4 | double-scroll |
| typical | 27 | `DDDDD` | 112..176 | 5 | double-scroll |
| typical | 85 | `DDDDw` | 112..152 | 4 | double-scroll |
| ff | -40 | `DDDDD` | 112..176 | 5 | double-scroll |
| ff | 27 | `DDDwD` | 112..144, 176 | 4 | double-scroll |
| ff | 85 | `DDDDD` | 112..176 | 5 | double-scroll |
| ss | -40 | `DwDDp` | 112, 144..152 | 3 | periodic-window |
| ss | 27 | `DDDDD` | 112..176 | 5 | double-scroll |
| ss | 85 | `DDDDw` | 112..152 | 4 | double-scroll |
| fs | -40 | `DDDDD` | 112..176 | 5 | double-scroll |
| fs | 27 | `DDwDD` | 112..128, 152..176 | 4 | double-scroll |
| fs | 85 | `DDDDD` | 112..176 | 5 | double-scroll |
| sf | -40 | `DDDDD` | 112..176 | 5 | double-scroll |
| sf | 27 | `wDDDD` | 128..176 | 4 | double-scroll |
| sf | 85 | `DDwDD` | 112..128, 152..176 | 4 | double-scroll |

Codes chaotic in every row: - (0 codes).
Codes chaotic in at least one row: 112..176.
Rows with at least one chaotic code: 15 of 15.
Class counts: `p` 1, `D` 66, `w` 8
Run lengths: 75 runs of 20 ms.

Double-scroll runs, per row: spiral rate (V1 maxima per second, one maximum per turn), V1 and V2 peak-to-peak, and supply current (mean over the classification window).

| row | spiral rate [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |
|---|---|---|---|---|
| typical -40 °C | 153–176 | 0.24–0.31 | 50–71 | 263–266 |
| typical 27 °C | 134–156 | 0.35–0.46 | 80–116 | 283–287 |
| typical 85 °C | 130–143 | 0.49–0.58 | 119–148 | 298–301 |
| ff -40 °C | 185–212 | 0.29–0.39 | 68–98 | 340–345 |
| ff 27 °C | 161–184 | 0.41–0.53 | 102–140 | 367–373 |
| ff 85 °C | 146–163 | 0.51–0.65 | 132–177 | 386–392 |
| ss -40 °C | 147–166 | 0.23–0.30 | 46–65 | 210–212 |
| ss 27 °C | 120–136 | 0.30–0.41 | 62–98 | 227–230 |
| ss 85 °C | 116–122 | 0.43–0.52 | 99–127 | 239–241 |
| fs -40 °C | 157–193 | 0.24–0.33 | 49–79 | 271–275 |
| fs 27 °C | 137–161 | 0.34–0.46 | 79–115 | 292–296 |
| fs 85 °C | 129–151 | 0.44–0.57 | 105–147 | 307–312 |
| sf -40 °C | 154–169 | 0.24–0.34 | 51–81 | 254–258 |
| sf 27 °C | 136–149 | 0.35–0.43 | 80–106 | 275–278 |
| sf 85 °C | 123–135 | 0.44–0.58 | 107–149 | 289–294 |

Code 128, double-scroll rows: dominant spectral line of V1 (spiral frequency), V1 and V2 peak-to-peak, supply current.

| row | f [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |
|---|---|---|---|---|
| typical -40 °C | 190 | 0.309 | 71 | 263 |
| typical 27 °C | 165 | 0.430 | 105 | 284 |
| typical 85 °C | 146 | 0.538 | 135 | 299 |
| ff -40 °C | 222 | 0.361 | 89 | 341 |
| ff 27 °C | 188 | 0.495 | 129 | 368 |
| ff 85 °C | 168 | 0.615 | 163 | 388 |
| ss 27 °C | 147 | 0.380 | 87 | 228 |
| ss 85 °C | 130 | 0.479 | 115 | 240 |
| fs -40 °C | 195 | 0.306 | 70 | 272 |
| fs 27 °C | 163 | 0.425 | 104 | 293 |
| fs 85 °C | 149 | 0.533 | 134 | 309 |
| sf -40 °C | 184 | 0.313 | 72 | 255 |
| sf 27 °C | 161 | 0.434 | 106 | 275 |
| sf 85 °C | 146 | 0.542 | 137 | 290 |
| range | 130–222 | 0.31–0.61 | 70–163 | 228–388 |
