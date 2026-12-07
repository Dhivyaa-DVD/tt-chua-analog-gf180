# Reset tests, extracted netlist (gear, largest time step 20 ns)

Extracted netlist `netlist/tt_um_chua_analog_gf180_pex_sim.spice` (magic, `ext2spice scale off`), gear, largest time step 20 ns; `rst_n` pulse edges 10 ns. Script: `scripts/reset_tests.py --netlist pex`.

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

Worst case over all 45 conditions: 0.19 mV (0.192 mV, V2 at ss 85 °C, 3.0 V).

## Pulse width: start on the large cycle, pulse rst_n low at 2 ms

Each cell: largest |V − vcm| at the end of the pulse, against the settled vcm (the operating point with `rst_n` low at the same corner, temperature and supply), / class after release (`L` large cycle, `D` double scroll, `w` periodic window, `p` periodic, `s` single scroll, `x` stopped; class over 3.0–4.5 ms).

| corner | T [°C] | VDD | before | 5 µs | 10 µs | 20 µs | leaves large cycle from | residual < 10 mV from |
|---|---|---|---|---|---|---|---|---|
| ss | -40 | 3 | L | 31.88 / L | 7.24 / s | 0.33 / s | 10 µs | 10 µs |
| ss | 85 | 3 | L | 49.29 / D | 9.93 / D | 0.33 / D | 5 µs | 10 µs |
| sf | -40 | 3 | L | 58.91 / L | 10.40 / D | 0.33 / D | 10 µs | 20 µs |
| typical | 27 | 3.3 | L | 81.62 / L | 13.16 / D | 0.32 / D | 10 µs | 20 µs |

Every row leaves the large cycle for all pulses of 10 µs or longer.
Every row has a residual below 10 mV for all pulses of 20 µs or longer.
The largest residual at 20 µs is 0.33 mV against the settled vcm (0.14 mV against the instantaneous vcm).

Single scroll after the release (V1 never passes −40 mV and +40 mV around vcm in turn, 3.0–4.5 ms):

- ss -40 °C, 3.0 V, 10 µs: V1 -121 to +31 mV around vcm
- ss -40 °C, 3.0 V, 20 µs: V1 -121 to +31 mV around vcm
