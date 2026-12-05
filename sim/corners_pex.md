# Extracted netlist, 15 corners, 10 ms runs

One character per code, codes 0..248 step 8.

Legend: `.` fixed point, `p` periodic (one lobe), `s` single scroll (chaotic), `D` double scroll (chaotic), `w` periodic window (lobe switching, exactly periodic, small), `L` large rail-limited cycle, `?` other, `E` simulation error.

| corner | T [°C] | code map | chaotic codes (s, D) | n chaotic | code 128 |
|---|---|---|---|---|---|
| typical | -40 | `..ppppppssDDDDDDDDDDDDDDDDDDLLLL` | 64..216 | 20 | double-scroll |
| typical | 27 | `...ppppsssDDDDDDDDDDDDDDDDLLLLLL` | 56..200 | 19 | double-scroll |
| typical | 85 | `...pppppsDDDDDDDDDDDDDDDDDLLLLLL` | 64..200 | 18 | double-scroll |
| ff | -40 | `ppppsspssDDDDDDDDDDDDDDDDLLLLLLL` | 32..40, 56..192 | 20 | double-scroll |
| ff | 27 | `pppppspssDDDwDDDDDDDDDDDDLLLLLLL` | 40, 56..88, 104..192 | 18 | double-scroll |
| ff | 85 | `.ppppspssDDDDDDDDDDDDDDDDLLLLLLL` | 40, 56..192 | 19 | double-scroll |
| ss | -40 | `..pppppppsssDDDDDDDDDDDDDDDDDDLL` | 72..232 | 21 | double-scroll |
| ss | 27 | `...pppppsssDDDDDDDDDDDDDDDDLLLLL` | 64..208 | 19 | double-scroll |
| ss | 85 | `...pppppssDDDDDDDDDDDDDDDDLLLLLL` | 64..200 | 18 | double-scroll |
| fs | -40 | `..pppppsssDDDDwDDDDDDDwDDDDLLLLL` | 56..104, 120..168, 184..208 | 18 | double-scroll |
| fs | 27 | `..pppppssDDDDDDDDDDDDDDDDLLLLLLL` | 56..192 | 18 | double-scroll |
| fs | 85 | `...pppppsDDDDDDDDDDDDDDDDLLLLLLL` | 64..192 | 17 | double-scroll |
| sf | -40 | `pppppsspssDDDDDDDDDDDDDDDDLLLLLL` | 40..48, 64..200 | 20 | double-scroll |
| sf | 27 | `pppppsspssDDDDDDDDDDDDDDDLLLLLLL` | 40..48, 64..192 | 19 | double-scroll |
| sf | 85 | `.ppppsspssDDDDDDDDDDDDDwDLLLLLLL` | 40..48, 64..176, 192 | 18 | double-scroll |

Codes chaotic in every row: 72..88, 104, 120..168, 192 (12 codes).
Codes chaotic in at least one row: 32..232.
Rows with at least one chaotic code: 15 of 15.
Class counts: `.` 25, `p` 80, `s` 42, `D` 240, `w` 4, `L` 89

Double-scroll runs, per row: spiral rate (V1 maxima per second, one maximum per turn), V1 and V2 peak-to-peak, and supply current (mean over the classification window).

| row | spiral rate [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |
|---|---|---|---|---|
| typical -40 °C | 134–204 | 0.20–0.41 | 40–106 | 270–279 |
| typical 27 °C | 128–173 | 0.32–0.55 | 74–149 | 290–299 |
| typical 85 °C | 117–154 | 0.41–0.70 | 100–198 | 305–315 |
| ff -40 °C | 182–235 | 0.28–0.48 | 67–134 | 350–360 |
| ff 27 °C | 156–200 | 0.40–0.64 | 102–185 | 376–387 |
| ff 85 °C | 142–176 | 0.50–0.79 | 131–230 | 396–407 |
| ss -40 °C | 94–170 | 0.13–0.33 | 23–79 | 217–224 |
| ss 27 °C | 106–149 | 0.26–0.48 | 55–122 | 233–240 |
| ss 85 °C | 102–135 | 0.35–0.62 | 79–165 | 245–252 |
| fs -40 °C | 140–207 | 0.21–0.40 | 43–105 | 278–287 |
| fs 27 °C | 134–176 | 0.33–0.57 | 77–157 | 299–308 |
| fs 85 °C | 124–157 | 0.42–0.70 | 102–197 | 314–324 |
| sf -40 °C | 142–195 | 0.22–0.41 | 48–108 | 261–269 |
| sf 27 °C | 132–171 | 0.34–0.56 | 80–151 | 281–289 |
| sf 85 °C | 119–146 | 0.43–0.68 | 105–189 | 296–304 |

Code 128, double-scroll rows: dominant spectral line of V1 (spiral frequency), V1 and V2 peak-to-peak, supply current.

| row | f [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |
|---|---|---|---|---|
| typical -40 °C | 194 | 0.320 | 75 | 273 |
| typical 27 °C | 166 | 0.442 | 110 | 294 |
| typical 85 °C | 148 | 0.551 | 141 | 309 |
| ff -40 °C | 220 | 0.373 | 93 | 355 |
| ff 27 °C | 190 | 0.508 | 134 | 381 |
| ff 85 °C | 168 | 0.630 | 169 | 401 |
| ss -40 °C | 169 | 0.279 | 61 | 218 |
| ss 27 °C | 148 | 0.392 | 92 | 235 |
| ss 85 °C | 130 | 0.492 | 120 | 248 |
| fs -40 °C | 196 | 0.316 | 74 | 282 |
| fs 27 °C | 172 | 0.438 | 109 | 303 |
| fs 85 °C | 152 | 0.547 | 140 | 319 |
| sf -40 °C | 188 | 0.323 | 76 | 264 |
| sf 27 °C | 163 | 0.446 | 111 | 285 |
| sf 85 °C | 145 | 0.556 | 142 | 300 |
| range | 130–220 | 0.28–0.63 | 61–169 | 218–401 |
