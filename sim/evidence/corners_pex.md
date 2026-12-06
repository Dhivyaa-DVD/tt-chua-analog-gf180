# Extracted netlist, 15 corners, 10 ms runs, 20 ms for every cell that is not a fixed point, stopped, a large cycle or one-lobe periodic after 10 ms

One character per code, codes 0..248 step 8.

Legend: `.` fixed point, `p` periodic (one lobe), `s` single scroll (chaotic), `D` double scroll (chaotic), `w` periodic window (lobe switching, exactly periodic, small), `L` large rail-limited cycle, `x` stopped (at rest in the last 10 % of the window), `?` other, `E` simulation error.

| corner | T [°C] | code map | chaotic codes (s, D) | n chaotic | code 128 |
|---|---|---|---|---|---|
| typical | -40 | `..ppppppsssDDDDDDDDDDDDDDDDDDDLL` | 64..232 | 22 | double-scroll |
| typical | 27 | `...pppppsDDDDwDDDDDDDDDDDDLLLLLL` | 64..96, 112..200 | 17 | double-scroll |
| typical | 85 | `...pppppsDDDwDDDDDDwDDDDDDLLLLLL` | 64..88, 104..144, 160..200 | 16 | double-scroll |
| ff | -40 | `ppppsspssDDwDwDDwDDDDDDDDLLLLLLL` | 32..40, 56..80, 96, 112..120, 136..192 | 17 | periodic-window |
| ff | 27 | `pppppDpsDDDDDDDDDDDDwDDDDLLLLLLL` | 40, 56..152, 168..192 | 18 | double-scroll |
| ff | 85 | `.ppppDpsDDDDDDDDDDDDDDDDwLLLLLLL` | 40, 56..184 | 18 | double-scroll |
| ss | -40 | `..pppppppssssDDDDDDDDDDDDDDDDDDp` | 72..240 | 22 | double-scroll |
| ss | 27 | `...ppppppssDDDDDDDDwDDDDDDDLLLLL` | 72..144, 160..208 | 17 | double-scroll |
| ss | 85 | `...ppppppsDDDDDDDDDDDDDDDDDLLLLL` | 72..208 | 18 | double-scroll |
| fs | -40 | `.pppppppssDDDDDDwDDDDDwDDDDDLLLL` | 64..120, 136..168, 184..216 | 18 | periodic-window |
| fs | 27 | `...pppppsDDDDDDDDDDDDDDDDDLLLLLL` | 64..200 | 18 | double-scroll |
| fs | 85 | `...pppppsDDDDDDDDDDDDDDDDDLLLLLL` | 64..200 | 18 | double-scroll |
| sf | -40 | `pppppssDsssDDDDDDDDDDDDDDDDLLLLL` | 40..208 | 22 | double-scroll |
| sf | 27 | `xppppsDpssDDDDwDDwDDDDDDDDLLLLLL` | 40..48, 64..104, 120..128, 144..200 | 18 | double-scroll |
| sf | 85 | `.xpppsDppDDwDDDDDDDDDDDwDLLLLLLL` | 40..48, 72..80, 96..176, 192 | 16 | double-scroll |

Codes chaotic in every row: 72..80, 120, 144, 168 (5 codes).
Codes chaotic in at least one row: 32..240.
Rows with at least one chaotic code: 15 of 15.
Class counts: `.` 25, `p` 84, `s` 31, `D` 244, `w` 15, `L` 79, `x` 2

Double-scroll runs, per row: spiral rate (V1 maxima per second, one maximum per turn), V1 and V2 peak-to-peak, and supply current (mean over the classification window).

| row | spiral rate [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |
|---|---|---|---|---|
| typical -40 °C | 118–196 | 0.17–0.38 | 30–97 | 261–270 |
| typical 27 °C | 127–170 | 0.31–0.54 | 70–151 | 280–289 |
| typical 85 °C | 116–152 | 0.40–0.66 | 95–191 | 295–305 |
| ff -40 °C | 175–235 | 0.27–0.47 | 64–131 | 337–346 |
| ff 27 °C | 155–197 | 0.38–0.63 | 98–234 | 361–374 |
| ff 85 °C | 145–174 | 0.46–0.77 | 129–288 | 380–393 |
| ss -40 °C | 96–166 | 0.11–0.31 | 17–71 | 210–216 |
| ss 27 °C | 103–149 | 0.25–0.47 | 49–118 | 225–232 |
| ss 85 °C | 95–134 | 0.33–0.58 | 73–158 | 237–245 |
| fs -40 °C | 132–203 | 0.18–0.38 | 38–100 | 268–277 |
| fs 27 °C | 128–173 | 0.31–0.53 | 70–151 | 289–298 |
| fs 85 °C | 117–156 | 0.40–0.66 | 96–191 | 304–314 |
| sf -40 °C | 132–195 | 0.20–0.38 | 43–128 | 250–260 |
| sf 27 °C | 126–169 | 0.31–0.54 | 74–190 | 270–280 |
| sf 85 °C | 118–150 | 0.40–0.67 | 101–236 | 285–295 |

Code 128, double-scroll rows: dominant spectral line of V1 (spiral frequency), V1 and V2 peak-to-peak, supply current.

| row | f [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |
|---|---|---|---|---|
| typical -40 °C | 194 | 0.310 | 72 | 263 |
| typical 27 °C | 163 | 0.430 | 106 | 284 |
| typical 85 °C | 145 | 0.538 | 137 | 299 |
| ff 27 °C | 190 | 0.496 | 130 | 368 |
| ff 85 °C | 169 | 0.616 | 165 | 388 |
| ss -40 °C | 52 | 0.270 | 58 | 211 |
| ss 27 °C | 145 | 0.381 | 88 | 228 |
| ss 85 °C | 129 | 0.480 | 116 | 240 |
| fs 27 °C | 166 | 0.426 | 105 | 293 |
| fs 85 °C | 150 | 0.534 | 136 | 309 |
| sf -40 °C | 187 | 0.313 | 73 | 255 |
| sf 27 °C | 159 | 0.434 | 107 | 275 |
| sf 85 °C | 143 | 0.543 | 138 | 290 |
| range | 52–194 | 0.27–0.62 | 58–165 | 211–388 |
