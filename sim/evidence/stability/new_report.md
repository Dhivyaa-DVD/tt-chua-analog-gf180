# Stability evidence, tag `new`

Class letters: D double scroll, S single scroll, P periodic (period-k or periodic window),
F fixed point, 0 stopped, L large cycle (a node within 0.3 V of a rail, or V2 above 0.4 Vpp),
X simulation error or other.

## Code 128, 15 corners, VDPWR 3.0/3.3/3.6 V

| Corner | Temp (°C) | 3.0 | 3.3 | 3.6 |
|---|---|---|---|---|
| typical | -40 | P | D | D |
| typical | 27 | D | D | D |
| typical | 85 | D | D | D |
| ff | -40 | D | D | D |
| ff | 27 | D | D | D |
| ff | 85 | D | D | D |
| ss | -40 | D | D | D |
| ss | 27 | D | D | D |
| ss | 85 | D | D | D |
| fs | -40 | D | D | D |
| fs | 27 | D | D | D |
| fs | 85 | D | D | D |
| sf | -40 | D | D | D |
| sf | 27 | D | D | D |
| sf | 85 | D | D | D |

Code 128: 44 of 45 runs are double scroll, 0 are large cycles.

## Power-up without reset, 15 corners

| Corner | Temp (°C) | 96 | 104 | 112 | 120 | 128 | 136 | 144 | 152 | 160 |
|---|---|---|---|---|---|---|---|---|---|---|
| typical | -40 | D | D | D | D | D | D | D | D | P |
| typical | 27 | D | D | D | P | D | D | D | D | D |
| typical | 85 | S | D | D | D | D | D | D | D | D |
| ff | -40 | D | D | D | D | D | D | D | D | D |
| ff | 27 | P | D | D | D | D | D | D | D | D |
| ff | 85 | P | P | D | P | D | D | D | D | D |
| ss | -40 | D | D | D | D | D | D | D | P | P |
| ss | 27 | D | D | D | D | D | D | D | D | P |
| ss | 85 | D | D | D | D | D | D | P | D | D |
| fs | -40 | D | D | D | D | D | D | D | D | P |
| fs | 27 | D | D | D | D | D | D | D | D | D |
| fs | 85 | S | D | P | D | D | D | D | D | D |
| sf | -40 | D | D | D | D | D | D | D | D | P |
| sf | 27 | D | D | D | D | D | D | D | D | D |
| sf | 85 | S | D | D | D | D | D | D | D | D |

Power-up without reset: 119 of 135 runs are double scroll, 0 are large cycles.

## Code excursions (class after return to code 128)

| Run | Class | V1 (Vpp) | V2 (Vpp) |
|---|---|---|---|
| exc_0_255_128_ff_85 | D | 0.920 | 0.249 |
| exc_0_255_128_ss_-40 | D | 0.438 | 0.105 |
| exc_0_255_128_typical_27 | D | 0.663 | 0.175 |
| walk_ff_85 | L | 0.317 | 0.000 |
| walk_ss_-40 | L | 0.129 | 0.021 |
| walk_typical_27 | L | 0.220 | 0.011 |

## Local mismatch, code 128

| Corner | Temp (°C) | Seeds | Chaotic at 128 | Large cycles | Seeds with no chaotic code |
|---|---|---|---|---|---|
| ff | 85 | 16 | 16 (100 %) | 0 | none |
| ss | -40 | 16 | 15 (94 %) | 0 | none |
| typical | 27 | 32 | 31 (97 %) | 0 | none |

Seeds not chaotic at code 128, swept over codes 96..176:

| Corner | Temp (°C) | Seed | Chaotic codes |
|---|---|---|---|
| typical | 27 | 21 | 112, 144, 160 |
| ss | -40 | 105 | 96, 112, 144 |

