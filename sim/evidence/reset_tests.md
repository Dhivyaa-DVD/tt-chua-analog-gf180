# Reset tests (transmission-gate clamps), schematic netlist

## Hold: rst_n low, operating point, code 128

Largest |V − vcm| of V1, V2 and VL with `rst_n` held low.

| corner | T [°C] | 3.0 V | 3.3 V | 3.6 V |
|---|---|---|---|---|
| typical | -40 | 0.07 mV | 0.00 mV | 0.03 mV |
| typical | 27 | 0.08 mV | 0.02 mV | 0.02 mV |
| typical | 85 | 0.09 mV | 0.03 mV | 0.01 mV |
| ss | -40 | 0.17 mV | 0.07 mV | 0.00 mV |
| ss | 27 | 0.18 mV | 0.08 mV | 0.02 mV |
| ss | 85 | 0.19 mV | 0.09 mV | 0.03 mV |
| ff | -40 | 0.01 mV | 0.03 mV | 0.05 mV |
| ff | 27 | 0.03 mV | 0.01 mV | 0.04 mV |
| ff | 85 | 0.05 mV | 0.00 mV | 0.03 mV |
| sf | -40 | 0.01 mV | 0.05 mV | 0.08 mV |
| sf | 27 | 0.00 mV | 0.04 mV | 0.07 mV |
| sf | 85 | 0.01 mV | 0.03 mV | 0.06 mV |
| fs | -40 | 0.15 mV | 0.06 mV | 0.01 mV |
| fs | 27 | 0.16 mV | 0.08 mV | 0.03 mV |
| fs | 85 | 0.18 mV | 0.10 mV | 0.05 mV |

Worst case over all 45 conditions: 0.19 mV (0.193 mV, V2 at ss 85 °C, 3.0 V).

## Pulse width: start on the large cycle, pulse rst_n low at 2 ms

Each cell: largest |V − vcm| at the end of the pulse, against the settled vcm (the operating point with `rst_n` low at the same corner, temperature and supply), / class after release (`L` large cycle, `D` double scroll, `w` periodic window, `p` periodic, `s` single scroll, `x` stopped; class over 3.0–4.5 ms).

| corner | T [°C] | VDD | before | 0.5 µs | 1 µs | 2 µs | 5 µs | 10 µs | 20 µs | leaves large cycle from | residual < 10 mV from |
|---|---|---|---|---|---|---|---|---|---|---|---|
| typical | -40 | 3.3 | L | 169.7 / L | 137.5 / L | 97.1 / L | 35.6 / D | 6.1 / D | 0.2 / D | 5 µs | 10 µs |
| typical | 27 | 3.3 | L | 105.4 / L | 85.1 / L | 58.7 / L | 20.0 / D | 3.3 / D | 0.1 / D | 5 µs | 10 µs |
| typical | 85 | 3.3 | L | 136.5 / L | 111.3 / L | 75.7 / L | 24.2 / D | 3.7 / D | 0.1 / D | 5 µs | 10 µs |
| ss | -40 | 3.3 | L | 151.5 / L | 128.1 / L | 95.0 / L | 39.2 / L | 9.0 / w | 0.5 / w | 10 µs | 10 µs |
| ss | 27 | 3.3 | L | 301.5 / L | 254.7 / L | 185.1 / L | 72.0 / L | 14.8 / D | 0.7 / D | 10 µs | 20 µs |
| ss | 85 | 3.3 | L | 68.7 / L | 57.1 / D | 41.1 / D | 15.3 / D | 3.0 / D | 0.1 / D | 1 µs | 10 µs |
| ff | -40 | 3.3 | L | 187.6 / L | 141.9 / L | 93.5 / L | 29.2 / D | 3.6 / D | 0.1 / D | 5 µs | 10 µs |
| ff | 27 | 3.3 | L | 133.2 / L | 100.7 / L | 64.6 / L | 18.1 / D | 2.4 / D | 0.0 / D | 5 µs | 10 µs |
| ff | 85 | 3.3 | L | 178.6 / L | 136.0 / L | 85.6 / L | 22.6 / D | 2.4 / D | 0.0 / D | 5 µs | 10 µs |
| sf | -40 | 3.3 | L | 399.0 / L | 327.7 / L | 229.4 / L | 82.2 / L | 13.9 / D | 0.3 / D | 10 µs | 20 µs |
| sf | 27 | 3.3 | L | 289.4 / L | 236.6 / L | 162.2 / L | 53.6 / L | 8.2 / D | 0.2 / D | 10 µs | 10 µs |
| sf | 85 | 3.3 | L | 277.5 / L | 225.3 / L | 152.0 / L | 47.2 / D | 6.6 / D | 0.1 / D | 5 µs | 10 µs |
| fs | -40 | 3.3 | L | 73.9 / L | 58.8 / L | 41.7 / L | 16.2 / D | 3.4 / D | 0.1 / D | 5 µs | 10 µs |
| fs | 27 | 3.3 | L | 162.6 / L | 131.7 / L | 91.5 / L | 32.1 / D | 5.6 / D | 0.2 / D | 5 µs | 10 µs |
| fs | 85 | 3.3 | L | 146.9 / L | 120.0 / L | 82.3 / L | 26.6 / D | 4.0 / D | 0.1 / D | 5 µs | 10 µs |
| typical | 27 | 3 | L | 383.8 / L | 315.5 / L | 218.6 / L | 74.1 / L | 12.2 / D | 0.4 / D | 10 µs | 20 µs |
| typical | 27 | 3.6 | L | 204.4 / L | 163.3 / L | 112.2 / L | 38.3 / D | 5.9 / D | 0.1 / D | 5 µs | 10 µs |
| ss | -40 | 3 | L | 322.6 / L | 275.3 / L | 206.4 / L | 86.5 / L | 19.8 / D | 1.2 / D | 10 µs | 20 µs |
| ss | -40 | 3.6 | L | 319.4 / L | 269.1 / L | 198.3 / L | 82.1 / L | 18.1 / D | 0.8 / D | 10 µs | 20 µs |
| ss | 85 | 3 | L | 329.3 / L | 277.9 / L | 200.6 / L | 76.3 / L | 15.1 / D | 0.5 / D | 10 µs | 20 µs |
| ss | 85 | 3.6 | L | 386.5 / L | 323.1 / L | 230.4 / L | 84.6 / L | 15.8 / D | 0.6 / D | 10 µs | 20 µs |
| ff | -40 | 3 | L | 48.8 / L | 37.2 / D | 24.6 / D | 7.4 / D | 1.5 / D | 0.0 / D | 1 µs | 5 µs |
| ff | -40 | 3.6 | L | 184.5 / L | 136.3 / L | 89.5 / L | 28.4 / D | 3.6 / D | 0.1 / D | 5 µs | 10 µs |

Every row leaves the large cycle for all pulses of 10 µs or longer.
Every row has a residual below 10 mV for all pulses of 20 µs or longer.
The largest residual at 20 µs is 1.17 mV against the settled vcm (0.33 mV against the instantaneous vcm).
