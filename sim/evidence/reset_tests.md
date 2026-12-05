# Reset tests (transmission-gate clamps)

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

Worst case over all 45 conditions: 0.19 mV.

## Pulse width: start on the large cycle, pulse rst_n low at 2 ms

Each cell: largest |V − vcm| at the end of the pulse / class after release (`L` large cycle, `D` double scroll, `w` periodic window, `p` periodic, `s` single scroll).

| corner | T [°C] | VDD | before | 0.5 µs | 1 µs | 2 µs | 5 µs | 10 µs | 20 µs | leaves large cycle from | residual < 10 mV from |
|---|---|---|---|---|---|---|---|---|---|---|---|
| typical | -40 | 3.3 | L | 101.1 / L | 13.0 / L | 9.4 / L | 20.3 / D | 2.3 / D | 0.0 / D | 5 µs | 10 µs |
| typical | 27 | 3.3 | L | 68.0 / L | 8.6 / L | 6.1 / L | 14.2 / D | 3.6 / D | 0.0 / D | 5 µs | 10 µs |
| typical | 85 | 3.3 | L | 89.7 / L | 12.3 / L | 8.6 / L | 17.2 / D | 3.9 / D | 0.0 / D | 5 µs | 10 µs |
| ss | -40 | 3.3 | L | 88.7 / L | 15.4 / L | 11.8 / L | 24.0 / L | 6.9 / w | 0.1 / w | 10 µs | 10 µs |
| ss | 27 | 3.3 | L | 178.3 / L | 28.8 / L | 22.4 / L | 44.5 / L | 10.6 / D | 0.2 / D | 10 µs | 20 µs |
| ss | 85 | 3.3 | L | 39.1 / L | 8.2 / D | 6.0 / D | 7.6 / D | 0.2 / D | 0.1 / D | 1 µs | 1 µs |
| ff | -40 | 3.3 | L | 125.0 / L | 12.2 / L | 7.8 / L | 18.9 / D | 1.6 / D | 0.0 / D | 5 µs | 10 µs |
| ff | 27 | 3.3 | L | 91.9 / L | 9.9 / L | 6.2 / L | 11.6 / D | 0.8 / D | 0.0 / D | 5 µs | 10 µs |
| ff | 85 | 3.3 | L | 128.3 / L | 13.4 / L | 8.6 / L | 17.3 / D | 2.8 / D | 0.0 / D | 5 µs | 10 µs |
| sf | -40 | 3.3 | L | 240.7 / L | 23.9 / L | 18.1 / L | 51.3 / L | 9.5 / D | 0.0 / D | 10 µs | 10 µs |
| sf | 27 | 3.3 | L | 180.0 / L | 22.9 / L | 16.7 / L | 33.0 / L | 4.2 / D | 0.1 / D | 10 µs | 10 µs |
| sf | 85 | 3.3 | L | 182.2 / L | 24.2 / L | 16.9 / L | 32.0 / D | 5.5 / D | 0.0 / D | 5 µs | 10 µs |
| fs | -40 | 3.3 | L | 46.4 / L | 4.8 / L | 3.5 / L | 11.7 / D | 3.9 / D | 0.1 / D | 5 µs | 10 µs |
| fs | 27 | 3.3 | L | 103.4 / L | 12.1 / L | 8.7 / L | 22.1 / D | 5.4 / D | 0.1 / D | 5 µs | 10 µs |
| fs | 85 | 3.3 | L | 93.3 / L | 14.7 / L | 9.8 / L | 15.2 / D | 0.7 / D | 0.1 / D | 5 µs | 10 µs |
| typical | 27 | 3 | L | 244.7 / L | 34.0 / L | 25.4 / L | 48.8 / L | 9.4 / D | 0.1 / D | 10 µs | 10 µs |
| typical | 27 | 3.6 | L | 129.6 / L | 12.7 / L | 9.0 / L | 25.5 / D | 5.0 / D | 0.0 / D | 5 µs | 10 µs |
| ss | -40 | 3 | L | 190.6 / L | 42.4 / L | 36.9 / L | 53.4 / L | 13.4 / D | 0.3 / D | 10 µs | 20 µs |
| ss | -40 | 3.6 | L | 176.7 / L | 19.2 / L | 15.2 / L | 47.4 / L | 11.8 / D | 0.1 / D | 10 µs | 20 µs |
| ss | 85 | 3 | L | 197.0 / L | 38.4 / L | 30.4 / L | 45.9 / L | 7.6 / D | 0.1 / D | 10 µs | 10 µs |
| ss | 85 | 3.6 | L | 232.6 / L | 31.3 / L | 23.3 / L | 52.4 / L | 11.2 / D | 0.1 / D | 10 µs | 20 µs |
| ff | -40 | 3 | L | 31.8 / L | 3.7 / D | 2.5 / D | 3.8 / D | 0.7 / D | 0.0 / D | 1 µs | 1 µs |
| ff | -40 | 3.6 | L | 123.7 / L | 9.6 / L | 6.1 / L | 18.7 / D | 1.9 / D | 0.1 / D | 5 µs | 10 µs |

Every row leaves the large cycle for all pulses of 10 µs or longer.
Every row has a residual below 10 mV for all pulses of 20 µs or longer.
The largest residual at 20 µs is 0.33 mV.
