# Reset tests, 1x2 layout, extracted netlist

Extracted netlist `netlist/tt_um_chua_analog_gf180_pex_sim.spice` (magic, `ext2spice scale off`), gear, largest time step 20 ns. Script: `scripts/reset_pex_1x2.py`.

## Hold: operating point with `rst_n` low, code 128

| corner | T [°C] | VDD [V] | V1 − vcm [mV] | V2 − vcm [mV] | VL − vcm [mV] | vcm [V] |
|---|---|---|---|---|---|---|
| typical | -40 | 3 | -0.055 | -0.066 | -0.003 | 1.7994 |
| typical | -40 | 3.3 | -0.000 | -0.005 | 0.003 | 1.9800 |
| typical | -40 | 3.6 | 0.030 | 0.032 | 0.008 | 2.1607 |
| typical | 27 | 3 | -0.066 | -0.082 | -0.005 | 1.7993 |
| typical | 27 | 3.3 | -0.014 | -0.021 | 0.001 | 1.9798 |
| typical | 27 | 3.6 | 0.018 | 0.019 | 0.007 | 2.1604 |
| typical | 85 | 3 | -0.074 | -0.094 | -0.007 | 1.7992 |
| typical | 85 | 3.3 | -0.024 | -0.033 | 0.000 | 1.9797 |
| typical | 85 | 3.6 | 0.009 | 0.009 | 0.006 | 2.1602 |
| ss | -40 | 3 | -0.151 | -0.165 | -0.006 | 1.7987 |
| ss | -40 | 3.3 | -0.056 | -0.067 | -0.003 | 1.9793 |
| ss | -40 | 3.6 | 0.001 | -0.003 | 0.003 | 2.1600 |
| ss | 27 | 3 | -0.164 | -0.185 | -0.009 | 1.7988 |
| ss | 27 | 3.3 | -0.068 | -0.083 | -0.004 | 1.9793 |
| ss | 27 | 3.6 | -0.012 | -0.019 | 0.002 | 2.1598 |
| ss | 85 | 3 | -0.164 | -0.192 | -0.011 | 1.7988 |
| ss | 85 | 3.3 | -0.075 | -0.093 | -0.006 | 1.9792 |
| ss | 85 | 3.6 | -0.021 | -0.030 | 0.001 | 2.1597 |
| ff | -40 | 3 | -0.005 | -0.010 | 0.002 | 1.7999 |
| ff | -40 | 3.3 | 0.025 | 0.026 | 0.007 | 1.9805 |
| ff | -40 | 3.6 | 0.045 | 0.051 | 0.011 | 2.1612 |
| ff | 27 | 3 | -0.020 | -0.029 | 0.000 | 1.7997 |
| ff | 27 | 3.3 | 0.012 | 0.012 | 0.006 | 1.9802 |
| ff | 27 | 3.6 | 0.036 | 0.042 | 0.011 | 2.1608 |
| ff | 85 | 3 | -0.033 | -0.045 | -0.001 | 1.7996 |
| ff | 85 | 3.3 | 0.001 | -0.001 | 0.005 | 1.9800 |
| ff | 85 | 3.6 | 0.027 | 0.032 | 0.010 | 2.1605 |
| sf | -40 | 3 | 0.010 | 0.008 | 0.004 | 1.8001 |
| sf | -40 | 3.3 | 0.045 | 0.050 | 0.010 | 1.9808 |
| sf | -40 | 3.6 | 0.067 | 0.077 | 0.014 | 2.1615 |
| sf | 27 | 3 | -0.000 | -0.004 | 0.004 | 1.8000 |
| sf | 27 | 3.3 | 0.035 | 0.039 | 0.009 | 1.9805 |
| sf | 27 | 3.6 | 0.058 | 0.069 | 0.014 | 2.1611 |
| sf | 85 | 3 | -0.008 | -0.013 | 0.003 | 1.7999 |
| sf | 85 | 3.3 | 0.027 | 0.031 | 0.009 | 1.9804 |
| sf | 85 | 3.6 | 0.052 | 0.063 | 0.014 | 2.1609 |
| fs | -40 | 3 | -0.126 | -0.147 | -0.010 | 1.7985 |
| fs | -40 | 3.3 | -0.047 | -0.060 | -0.005 | 1.9791 |
| fs | -40 | 3.6 | -0.007 | -0.012 | 0.001 | 2.1598 |
| fs | 27 | 3 | -0.132 | -0.161 | -0.014 | 1.7985 |
| fs | 27 | 3.3 | -0.062 | -0.080 | -0.007 | 1.9790 |
| fs | 27 | 3.6 | -0.021 | -0.030 | -0.001 | 2.1595 |
| fs | 85 | 3 | -0.141 | -0.177 | -0.017 | 1.7984 |
| fs | 85 | 3.3 | -0.076 | -0.099 | -0.009 | 1.9789 |
| fs | 85 | 3.6 | -0.034 | -0.047 | -0.003 | 2.1594 |

Largest |V − vcm| with `rst_n` low: 0.192 mV over 45 conditions.

## Pulse: start on the large cycle (no reset at power-up), `rst_n` low at 2 ms for W

Each cell: largest |V − vcm| at the end of the pulse, against the settled vcm (hold result at the same corner, temperature and supply), / class after release (`L` large cycle, `D` double scroll, `w` periodic window, `p` periodic, `s` single scroll, `x` stopped; class over 3.0–4.5 ms, lobe switches counted with a fixed ±40 mV hysteresis around vcm).

| corner | T [°C] | VDD [V] | before | 5 µs | 10 µs | 20 µs |
|---|---|---|---|---|---|---|
| ss | -40 | 3 | L | 31.88 mV / L | 7.24 mV / s | 0.33 mV / s |
| ss | 85 | 3 | L | 49.29 mV / D | 9.93 mV / D | 0.33 mV / D |
| sf | -40 | 3 | L | 58.91 mV / L | 10.40 mV / D | 0.33 mV / D |
| typical | 27 | 3.3 | L | 81.62 mV / L | 13.16 mV / D | 0.32 mV / D |

At 20 µs: largest residual 0.33 mV; every run leaves the large cycle: True.

Single scroll after the release (V1 stays on one side of vcm over 3.0–4.5 ms):

- ss -40 °C, 3 V, 10 µs: V1 -121 to +31 mV around vcm
- ss -40 °C, 3 V, 20 µs: V1 -121 to +31 mV around vcm
