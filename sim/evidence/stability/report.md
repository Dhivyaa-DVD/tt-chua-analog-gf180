# Stability evidence: schematic netlist with back-annotated node capacitances

Netlist `netlist/tt_um_chua_analog_gf180_cpar.spice` (`scripts/gen_netlist.py`), ngspice, gear, largest time step 20 ns, every transient 20 ms or 20 ms after the last disturbance (rule RL). Stages: `scripts/stability_sims.sh`; this file: `scripts/report_stability.py`.

report_stability.py [--dir sim/evidence/stability]        write <dir>/report.md and <dir>/acceptance.json
  report_stability.py --pick                                write <dir>/persist_pick.json (cases for the
                                                            persist, kick and tstep stages)
## Acceptance summary

| Check | Result |
|---|---|
| Area | PASS: 20550 µm² gate area (legacy 19088 µm², +7.7 %); budget 22022 µm². |
| C1 | PASS: 45 of 45 runs functional at code 128. |
| C2 | PASS: chaotic at code 128 in 15 of 15 corners at 3.3 V (bar 13) and 45 of 45 over the three supplies (bar 39), gear 5 ns confirmed; at gear 20 ns 15 of 15 and 45 of 45. |
| C4 | PASS: smallest margin 48 codes with the edge cells confirmed at gear 5 ns (bar 16 at both edges in every corner); 48 codes from the gear 20 ns classes alone. |
| C5 | PASS: 0 hard-fail results at codes 112..144 over the 15 corners. |
| C3 | PASS: every corner and supply has a chaotic code within 128 +-8. |
| M1 | PASS: 64 of 64 simulated dice pass (bar 58); one-sided 95 % Clopper-Pearson lower bound 95.4 %. Supplementary dice: 16 of 16. Classes at 128 confirmed at gear 5 ns; at gear 20 ns 64 of 64 dice are functional at 128 and 62 chaotic. |
| M2 | PASS: 64 of 64 dice have a chaotic code in 96..176 (supplementary 16 of 16). |
| M3 | PASS: 0 dice with a large cycle, rail or simulation error at a tested code (of 80, supplementary included). |
| M4 | PASS: 63 of 64 chaotic at exactly 128 |
| P1 | PASS: every equilibrium unstable in 45 of 45 conditions and on 80 of 80 dice; equilibria per condition: [3]; transient growth and Jacobian agree within 25 % on every equilibrium in 45 of 45 conditions and 80 of 80 dice. |
| P2 | PASS: basin: 42 of 42 starts end functional, 0 hard fail; power-up without reset: 135 runs, 0 large cycle or rail (gear 5 ns confirmed; gear 20 ns: 42 of 42 functional, 0 large cycle or rail). |
| P3 | PASS: 5 of 5 40 ms runs functional with late V1 peak-to-peak within 5 % of early. Gear 20 ns: 5 of 5 functional. Background run: 100.0 ms reached at typical 27 °C, class D. |
| Excursion and walk | PASS: valid runs (supply current within 10 % of the code-128 run of the corner, lobe switches above 0) and functional after the return to 128 in typical 27 °C, ss -40 °C, ff 85 °C. |
| RB | PASS: xcorner: 10 of 10 pass; ramp: 30 of 30 pass; biaspin: 9 of 9 required cases (10 MOhm, +-100 nA) pass; other cases (limits): stbp_r1M_typical_T27 D, stbp_tone10mV_typical_T27 D, stbp_r1M_ss_T-40 W, stbp_tone10mV_ss_T-40 D, stbp_r1M_ff_T85 D, stbp_tone10mV_ff_T85 D; supply: 6 of 6 pass. |
| Kick | PASS: divergence 660 mV at 128 (bar > 100 mV), 0.026 mV at the periodic control code 48 (bar < 1 mV). |
| Time step | FAIL: same class in 7 of 8 cases. sf -40 °C code 120: gear 20n W, gear 5n D, trap 20n W, gear 2.5n D, trap 5n D. Agreement: gear 20n / gear 5n 7 of 8, gear 20n / trap 20n 8 of 8, gear 5n / trap 20n 7 of 8. |
| confirm5n | PASS: 18 cells rerun at gear 5 ns, 1 changed class |
| DAC | PASS: 64 of 64 seeds monotonic (typical 27 °C); worst DNL -0.881 LSB, worst direct carry step 0.328 LSB. |
| Limiter threshold | PASS: threshold + 0.1006 V (sigma 3.90 mV) against the largest V2 - vcm of the nominal double scroll 0.0876 V: margin 13.0 mV = 3.3 sigma; threshold - 0.1066 V (sigma 4.55 mV) against 0.0889 V: margin 17.7 mV = 3.9 sigma (bar 3 sigma). |
| Simulation errors | PASS: 0 sim-error entries and 0 runs that end before 0.98 tstop in 938 transient runs. |


## Gate area by block (gen_netlist.py --area)

| Block | New core (µm²) | Legacy core (µm²) | Delta (µm²) |
|---|---|---|---|
| caps | 12500.0 | 12800.0 | -300.0 |
| XMID | 2040.0 | 2040.0 | +0.0 |
| XMIDF | 1152.0 | 1024.0 | +128.0 |
| XQ2 | 1136.8 | 0.0 | +1136.8 |
| XGL | 704.0 | 672.0 | +32.0 |
| resistors | 480.0 | 440.0 | +40.0 |
| XR1 | 348.8 | 224.0 | +124.8 |
| XR2 | 348.8 | 224.0 | +124.8 |
| XDA | 320.0 | 104.0 | +216.0 |
| XMREF | 320.0 | 320.0 | +0.0 |
| XGA | 224.0 | 224.0 | +0.0 |
| XB0 | 176.0 | 176.0 | +0.0 |
| XB2 | 176.0 | 176.0 | +0.0 |
| XMPD | 112.0 | 176.0 | -64.0 |
| XB1 | 176.0 | 176.0 | +0.0 |
| XDB | 168.0 | 144.0 | +24.0 |
| XMND | 128.0 | 128.0 | +0.0 |
| XMPO | 16.0 | 16.0 | +0.0 |
| XMSWN | 5.5 | 5.5 | +0.0 |
| XMSWP | 5.5 | 5.5 | +0.0 |
| XMI1P | 2.2 | 2.2 | +0.0 |
| XMCPv | 2.0 | 2.0 | +0.0 |
| XMT_uio_oe | 1.1 | 1.1 | +0.0 |
| XMI1N | 1.1 | 1.1 | +0.0 |
| XMT_uio_out | 1.1 | 1.1 | +0.0 |
| XMT_uo_out | 1.1 | 1.1 | +0.0 |
| XMSWF | 1.0 | 1.0 | +0.0 |
| XMCLv | 1.0 | 1.0 | +0.0 |
| XMCPvl | 1.0 | 1.0 | +0.0 |
| **total** | **20550.5** | **19088.1** | **+1462.4** |

**Area: PASS.** 20550 µm² gate area (legacy 19088 µm², +7.7 %); budget 22022 µm².

## Code 128, 15 corners x VDPWR 3.0 / 3.3 / 3.6 V (C1, C2)

| Corner | Temp (°C) | 3 | 3.3 | 3.6 |
|---|---|---|---|---|
| typical | -40 | D | D | D |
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

Code 128: 45 runs; 45 D.

**C1: PASS.** 45 of 45 runs functional at code 128.

**C2: PASS.** chaotic at code 128 in 15 of 15 corners at 3.3 V (bar 13) and 45 of 45 over the three supplies (bar 39), gear 5 ns confirmed; at gear 20 ns 15 of 15 and 45 of 45.

## Code sweep at 3.3 V, 15 corners (C3, C4, C5)

| Corner | Temp (°C) | 0 | 16 | 32 | 48 | 64 | 72 | 80 | 88 | 96 | 104 | 112 | 116 | 120 | 124 | 128 | 132 | 136 | 140 | 144 | 152 | 160 | 168 | 176 | 184 | 192 | 200 | 208 | 216 | 224 | 232 | 240 | 248 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| typical | -40 | P | P | P | P | D | D | D | D | D | D | D | D | W | D | D | D | D | D | D | D | D | W | W | W | W | W | W | W | W | W | W | W |
| typical | 27 | F | P | P | P | D | D | D | D | D | D | D | D | D | D | D | D | D | D | D | D | W | W | W | W | W | W | W | W | W | W | W | W |
| typical | 85 |  |  |  |  | P | D | D | D | D | D | D | D | D | D | D | D | D | D | W | D | D | W | W | W | W | W | W | W | W | W | W | W |
| ff | -40 | P | P | P | P | D | D | D | D | D | D | D | D | D | D | D | D | D | D | D | W | D | W | W | W | W | W | W | W | W | W | W | W |
| ff | 27 |  |  |  |  | P | D | D | D | D | D | D | D | D | D | D | D | D | W | D | D | D | D | W | W | W | W | W | W | W | W | W | W |
| ff | 85 |  |  |  |  | P | S | D | D | D | D | D | D | D | D | D | D | D | D | D | D | W | D | W | W | W | W | W | W | W | W | W | W |
| ss | -40 | P | P | P | P | D | W | D | D | D | D | D | D | D | D | D | D | D | D | D | D | W | W | W | W | W | W | W | W | W | W | W | W |
| ss | 27 | F | P | P | P | D | D | D | D | D | D | D | W | D | D | D | D | D | D | D | D | D | W | W | W | W | W | W | W | W | W | W | W |
| ss | 85 | F | P | P | P | D | D | W | D | D | D | D | D | D | D | D | D | W | D | D | D | D | W | W | W | W | W | W | W | W | W | W | W |
| fs | -40 | P | P | P | P | D | D | D | D | D | W | D | D | D | D | D | D | D | D | D | W | W | W | W | W | W | W | W | W | W | W | W | W |
| fs | 27 | F | P | P | P | D | W | D | D | D | D | D | D | D | D | D | D | D | D | D | D | W | W | W | W | W | W | W | W | W | W | W | W |
| fs | 85 |  |  |  |  | S | D | D | D | D | D | D | D | D | D | D | D | D | W | W | D | D | W | W | W | W | W | W | W | W | W | W | W |
| sf | -40 | 0 | P | P | P | D | D | D | W | D | D | D | D | W | D | D | D | D | D | D | D | D | W | W | W | W | W | W | W | W | W | W | W |
| sf | 27 | F | P | P | P | D | D | D | D | D | D | D | D | D | D | D | D | D | D | D | D | D | D | W | W | W | W | W | W | W | W | W | W |
| sf | 85 |  |  |  |  | P | D | D | D | D | D | D | D | D | D | D | D | D | D | D | D | D | D | W | W | W | W | W | W | W | W | W | W |

Code sweep (window, edges, code 128): 475 runs; 233 D, 196 W, 38 P, 2 S, 5 F, 1 0.

Codes that are not multiples of 4 (edge bisection) are in the edge table only.

| Corner | Temp (°C) | Low edge | First code below | High edge | First code above | Margin low | Margin high |
|---|---|---|---|---|---|---|---|
| typical | -40 | 64 | 48 (P) | 255 (open) | none simulated | 64 | 127 |
| typical | 27 | 64 | 48 (P) | 255 (open) | none simulated | 64 | 127 |
| typical | 85 | 72 | 64 (P) | 255 (open) | none simulated | 56 | 127 |
| ff | -40 | 64 | 48 (P) | 255 (open) | none simulated | 64 | 127 |
| ff | 27 | 72 | 64 (P) | 255 (open) | none simulated | 56 | 127 |
| ff | 85 | 80 | 72 (S) | 255 (open) | none simulated | 48 | 127 |
| ss | -40 | 64 | 48 (P) | 255 (open) | none simulated | 64 | 127 |
| ss | 27 | 64 | 48 (P) | 255 (open) | none simulated | 64 | 127 |
| ss | 85 | 64 | 48 (P) | 255 (open) | none simulated | 64 | 127 |
| fs | -40 | 64 | 48 (P) | 255 (open) | none simulated | 64 | 127 |
| fs | 27 | 64 | 48 (P) | 255 (open) | none simulated | 64 | 127 |
| fs | 85 | 72 | 64 (S) | 255 (open) | none simulated | 56 | 127 |
| sf | -40 | 64 | 48 (P) | 255 (open) | none simulated | 64 | 127 |
| sf | 27 | 64 | 48 (P) | 255 (open) | none simulated | 64 | 127 |
| sf | 85 | 72 | 64 (P) | 255 (open) | none simulated | 56 | 127 |

**C4: PASS.** smallest margin 48 codes with the edge cells confirmed at gear 5 ns (bar 16 at both edges in every corner); 48 codes from the gear 20 ns classes alone.

**C5: PASS.** 0 hard-fail results at codes 112..144 over the 15 corners.

**C3: PASS.** every corner and supply has a chaotic code within 128 +-8.

## Local mismatch (MM)

Dice: 32 at typical 27 °C, 16 at ss -40 °C, 16 at ff 85 °C (3.3 V) and 16 supplementary dice (fs and sf at 27 °C, 3.0 and 3.6 V), PDK `sw_stat_mismatch` with `par=m` on every m>1 device. Every die that is not double scroll at 128 (single scroll included) is swept over codes 96..176 step 4.

| Set | Dice | Functional at 128 | Chaotic at 128 (M4) | M1 pass | M2 pass | Large cycle or rail |
|---|---|---|---|---|---|---|
| typical 27 °C 3.3 V | 32 | 32 | 32 | 32 | 32 | 0 |
| ss -40 °C 3.3 V | 16 | 16 | 15 | 16 | 16 | 0 |
| ff 85 °C 3.3 V | 16 | 16 | 16 | 16 | 16 | 0 |
| fs 27 °C 3 V | 4 | 4 | 4 | 4 | 4 | 0 |
| fs 27 °C 3.6 V | 4 | 4 | 3 | 4 | 4 | 0 |
| sf 27 °C 3 V | 4 | 4 | 4 | 4 | 4 | 0 |
| sf 27 °C 3.6 V | 4 | 4 | 4 | 4 | 4 | 0 |

Dice that fail M1 or are not chaotic at exactly 128:

| Corner | Temp (°C) | VDPWR (V) | Seed | Class at 128 | Chaotic codes (96..176) | M1 |
|---|---|---|---|---|---|---|
| ss | -40 | 3.3 | 106 | W | 96, 100, 104, 108, 112, 120, 124, 136, 140, 144, 148, 152, 156, 160 | pass |
| fs | 27 | 3.6 | 307 | W | 96, 100, 104, 108, 112, 116, 120, 124, 132, 136, 140, 144, 148, 152, 156, 160, 164, 168, 172 | pass |

**M1: PASS.** 64 of 64 simulated dice pass (bar 58); one-sided 95 % Clopper-Pearson lower bound 95.4 %. Supplementary dice: 16 of 16. Classes at 128 confirmed at gear 5 ns; at gear 20 ns 64 of 64 dice are functional at 128 and 62 chaotic.

**M2: PASS.** 64 of 64 dice have a chaotic code in 96..176 (supplementary 16 of 16).

**M3: PASS.** 0 dice with a large cycle, rail or simulation error at a tested code (of 80, supplementary included).

M4 (reported, no bar): 63 of 64 dice are chaotic at exactly 128 (supplementary 15 of 16).

## Equilibria (P1)

DC sweep of V1 forced against a buffered copy of vcm (V2, VL free): every zero of the source current is an equilibrium. Each one: `.op` with V1 forced at the zero (two Newton steps), AC admittance matrix at 10 kHz with V1, V2, VL held (Jacobian J = C^-1 A, `behav_model.jacobian`), transient (trap, 20 ns, 1 ms) from the equilibrium with V1 + 10 µV. Growth rate = ln 10 over the time from 0.1 mV to 1 mV of |V1 - V1eq|.

| Condition | Equilibria | V1 - vcm (V) | Growth (1/s) | max Re(eig J) (1/s) | All unstable |
|---|---|---|---|---|---|
| typical -40 °C 3 V | 3 | -0.159, +0.003, +0.154 | 8.34e+04, 1.51e+06, 1.09e+05 | 8.05e+04, 1.5e+06, 1.06e+05 | yes |
| typical -40 °C 3.3 V | 3 | -0.172, +0.002, +0.170 | 8.37e+04, 1.74e+06, 1.07e+05 | 8.37e+04, 1.72e+06, 1.09e+05 | yes |
| typical -40 °C 3.6 V | 3 | -0.185, +0.001, +0.184 | 8.92e+04, 1.98e+06, 1.05e+05 | 8.68e+04, 1.94e+06, 1.12e+05 | yes |
| typical 27 °C 3 V | 3 | -0.214, +0.003, +0.209 | 6.16e+04, 1.48e+06, 7.79e+04 | 5.95e+04, 1.46e+06, 7.87e+04 | yes |
| typical 27 °C 3.3 V | 3 | -0.231, +0.002, +0.228 | 6.21e+04, 1.67e+06, 7.74e+04 | 6.18e+04, 1.64e+06, 8.08e+04 | yes |
| typical 27 °C 3.6 V | 3 | -0.246, +0.001, +0.245 | 6.59e+04, 1.86e+06, 8.2e+04 | 6.4e+04, 1.82e+06, 8.3e+04 | yes |
| typical 85 °C 3 V | 3 | -0.263, +0.003, +0.257 | 4.84e+04, 1.42e+06, 5.98e+04 | 4.8e+04, 1.41e+06, 6.35e+04 | yes |
| typical 85 °C 3.3 V | 3 | -0.282, +0.002, +0.278 | 5.17e+04, 1.6e+06, 6.82e+04 | 5e+04, 1.58e+06, 6.54e+04 | yes |
| typical 85 °C 3.6 V | 3 | -0.300, +0.001, +0.298 | 5.19e+04, 1.74e+06, 6.71e+04 | 5.2e+04, 1.73e+06, 6.74e+04 | yes |
| ff -40 °C 3 V | 3 | -0.179, +0.002, +0.177 | 8.36e+04, 1.95e+06, 1.15e+05 | 8.59e+04, 1.91e+06, 1.13e+05 | yes |
| ff -40 °C 3.3 V | 3 | -0.193, +0.001, +0.192 | 8.95e+04, 2.21e+06, 1.13e+05 | 8.93e+04, 2.17e+06, 1.16e+05 | yes |
| ff -40 °C 3.6 V | 3 | -0.207, -0.000, +0.207 | 9.51e+04, 2.5e+06, 1.2e+05 | 9.27e+04, 2.42e+06, 1.19e+05 | yes |
| ff 27 °C 3 V | 3 | -0.240, +0.002, +0.237 | 6.25e+04, 1.83e+06, 8.24e+04 | 6.31e+04, 1.81e+06, 8.29e+04 | yes |
| ff 27 °C 3.3 V | 3 | -0.258, +0.001, +0.256 | 6.66e+04, 2.06e+06, 8.19e+04 | 6.58e+04, 2.02e+06, 8.54e+04 | yes |
| ff 27 °C 3.6 V | 3 | -0.274, +0.000, +0.274 | 7.05e+04, 2.26e+06, 8.66e+04 | 6.84e+04, 2.22e+06, 8.8e+04 | yes |
| ff 85 °C 3 V | 3 | -0.294, +0.002, +0.289 | 4.95e+04, 1.77e+06, 6.77e+04 | 5.06e+04, 1.74e+06, 6.66e+04 | yes |
| ff 85 °C 3.3 V | 3 | -0.314, +0.001, +0.311 | 5.26e+04, 1.95e+06, 7.18e+04 | 5.29e+04, 1.92e+06, 6.9e+04 | yes |
| ff 85 °C 3.6 V | 3 | -0.334, +0.000, +0.333 | 5.57e+04, 2.13e+06, 7.1e+04 | 5.47e+04, 2.1e+06, 7.13e+04 | yes |
| ss -40 °C 3 V | 3 | -0.143, +0.005, +0.137 | 7.37e+04, 1.22e+06, 9.6e+04 | 7.54e+04, 1.2e+06, 1e+05 | yes |
| ss -40 °C 3.3 V | 3 | -0.156, +0.003, +0.152 | 7.96e+04, 1.42e+06, 9.57e+04 | 7.85e+04, 1.41e+06, 1.04e+05 | yes |
| ss -40 °C 3.6 V | 3 | -0.169, +0.002, +0.166 | 7.96e+04, 1.62e+06, 1.11e+05 | 8.14e+04, 1.6e+06, 1.06e+05 | yes |
| ss 27 °C 3 V | 3 | -0.195, +0.005, +0.188 | 5.83e+04, 1.21e+06, 7.51e+04 | 5.61e+04, 1.2e+06, 7.49e+04 | yes |
| ss 27 °C 3.3 V | 3 | -0.211, +0.003, +0.206 | 5.89e+04, 1.39e+06, 8.08e+04 | 5.82e+04, 1.36e+06, 7.68e+04 | yes |
| ss 27 °C 3.6 V | 3 | -0.226, +0.002, +0.223 | 5.91e+04, 1.56e+06, 7.94e+04 | 6.03e+04, 1.53e+06, 7.88e+04 | yes |
| ss 85 °C 3 V | 3 | -0.240, +0.005, +0.233 | 4.58e+04, 1.19e+06, 6.17e+04 | 4.54e+04, 1.18e+06, 6.06e+04 | yes |
| ss 85 °C 3.3 V | 3 | -0.258, +0.003, +0.253 | 4.89e+04, 1.35e+06, 6.12e+04 | 4.72e+04, 1.32e+06, 6.23e+04 | yes |
| ss 85 °C 3.6 V | 3 | -0.276, +0.002, +0.272 | 4.92e+04, 1.48e+06, 6.49e+04 | 4.9e+04, 1.47e+06, 6.4e+04 | yes |
| fs -40 °C 3 V | 3 | -0.159, +0.005, +0.152 | 8.55e+04, 1.56e+06, 1.03e+05 | 8.27e+04, 1.53e+06, 1.11e+05 | yes |
| fs -40 °C 3.3 V | 3 | -0.171, +0.003, +0.167 | 8.56e+04, 1.77e+06, 1.1e+05 | 8.61e+04, 1.75e+06, 1.14e+05 | yes |
| fs -40 °C 3.6 V | 3 | -0.184, +0.002, +0.181 | 9.12e+04, 1.98e+06, 1.17e+05 | 8.94e+04, 1.97e+06, 1.17e+05 | yes |
| fs 27 °C 3 V | 3 | -0.214, +0.005, +0.207 | 6.3e+04, 1.51e+06, 7.97e+04 | 6.09e+04, 1.48e+06, 8.15e+04 | yes |
| fs 27 °C 3.3 V | 3 | -0.230, +0.003, +0.225 | 6.34e+04, 1.69e+06, 8.51e+04 | 6.33e+04, 1.67e+06, 8.37e+04 | yes |
| fs 27 °C 3.6 V | 3 | -0.245, +0.002, +0.241 | 6.72e+04, 1.89e+06, 8.36e+04 | 6.57e+04, 1.84e+06, 8.6e+04 | yes |
| fs 85 °C 3 V | 3 | -0.263, +0.005, +0.255 | 4.94e+04, 1.48e+06, 6.53e+04 | 4.9e+04, 1.44e+06, 6.52e+04 | yes |
| fs 85 °C 3.3 V | 3 | -0.281, +0.004, +0.275 | 5.27e+04, 1.64e+06, 6.49e+04 | 5.11e+04, 1.6e+06, 6.74e+04 | yes |
| fs 85 °C 3.6 V | 3 | -0.298, +0.003, +0.294 | 5.29e+04, 1.77e+06, 6.85e+04 | 5.31e+04, 1.76e+06, 6.94e+04 | yes |
| sf -40 °C 3 V | 3 | -0.159, +0.002, +0.156 | 8.13e+04, 1.5e+06, 9.76e+04 | 7.82e+04, 1.47e+06, 1.02e+05 | yes |
| sf -40 °C 3.3 V | 3 | -0.173, +0.000, +0.172 | 8.18e+04, 1.74e+06, 1.05e+05 | 8.12e+04, 1.7e+06, 1.05e+05 | yes |
| sf -40 °C 3.6 V | 3 | -0.186, -0.000, +0.187 | 8.18e+04, 1.95e+06, 1.12e+05 | 8.41e+04, 1.92e+06, 1.08e+05 | yes |
| sf 27 °C 3 V | 3 | -0.214, +0.002, +0.212 | 6.02e+04, 1.44e+06, 7.08e+04 | 5.8e+04, 1.43e+06, 7.57e+04 | yes |
| sf 27 °C 3.3 V | 3 | -0.232, +0.001, +0.230 | 6.08e+04, 1.64e+06, 8.15e+04 | 6.02e+04, 1.61e+06, 7.79e+04 | yes |
| sf 27 °C 3.6 V | 3 | -0.248, -0.000, +0.248 | 6.45e+04, 1.83e+06, 8.05e+04 | 6.23e+04, 1.79e+06, 8e+04 | yes |
| sf 85 °C 3 V | 3 | -0.263, +0.002, +0.259 | 4.74e+04, 1.4e+06, 6.26e+04 | 4.69e+04, 1.39e+06, 6.14e+04 | yes |
| sf 85 °C 3.3 V | 3 | -0.283, +0.001, +0.281 | 5.06e+04, 1.56e+06, 6.23e+04 | 4.89e+04, 1.55e+06, 6.33e+04 | yes |
| sf 85 °C 3.6 V | 3 | -0.302, -0.000, +0.302 | 5.37e+04, 1.72e+06, 6.6e+04 | 5.08e+04, 1.71e+06, 6.53e+04 | yes |

| Die | Equilibria | V1 - vcm (V) | Growth (1/s) | max Re(eig J) (1/s) | All unstable |
|---|---|---|---|---|---|
| typical 27 °C 3.3 V seed 1 | 3 | -0.233, +0.010, +0.219 | 5.86e+04, 1.64e+06, 8.32e+04 | 6.11e+04, 1.62e+06, 8.47e+04 | yes |
| typical 27 °C 3.3 V seed 2 | 3 | -0.241, +0.018, +0.211 | 5.86e+04, 1.62e+06, 8.3e+04 | 5.83e+04, 1.59e+06, 8.71e+04 | yes |
| typical 27 °C 3.3 V seed 3 | 3 | -0.235, +0.005, +0.227 | 6.2e+04, 1.67e+06, 7.71e+04 | 6.03e+04, 1.65e+06, 8.05e+04 | yes |
| typical 27 °C 3.3 V seed 4 | 3 | -0.237, +0.015, +0.212 | 6.22e+04, 1.6e+06, 9.06e+04 | 6.06e+04, 1.6e+06, 8.87e+04 | yes |
| typical 27 °C 3.3 V seed 5 | 3 | -0.237, +0.013, +0.216 | 5.89e+04, 1.64e+06, 8.35e+04 | 5.95e+04, 1.61e+06, 8.52e+04 | yes |
| typical 27 °C 3.3 V seed 6 | 3 | -0.236, +0.002, +0.229 | 5.88e+04, 1.69e+06, 7.76e+04 | 6.1e+04, 1.67e+06, 8.06e+04 | yes |
| typical 27 °C 3.3 V seed 7 | 3 | -0.228, -0.000, +0.230 | 6.2e+04, 1.67e+06, 7.76e+04 | 6.21e+04, 1.63e+06, 8.04e+04 | yes |
| typical 27 °C 3.3 V seed 8 | 3 | -0.237, +0.011, +0.220 | 5.88e+04, 1.67e+06, 8.34e+04 | 6e+04, 1.63e+06, 8.39e+04 | yes |
| typical 27 °C 3.3 V seed 9 | 3 | -0.221, -0.015, +0.242 | 6.59e+04, 1.64e+06, 7.73e+04 | 6.5e+04, 1.63e+06, 7.49e+04 | yes |
| typical 27 °C 3.3 V seed 10 | 3 | -0.232, -0.001, +0.232 | 5.86e+04, 1.69e+06, 7.72e+04 | 6.07e+04, 1.66e+06, 7.85e+04 | yes |
| typical 27 °C 3.3 V seed 11 | 3 | -0.229, +0.000, +0.232 | 6.21e+04, 1.67e+06, 7.75e+04 | 6.27e+04, 1.64e+06, 8.04e+04 | yes |
| typical 27 °C 3.3 V seed 12 | 3 | -0.229, -0.003, +0.234 | 6.19e+04, 1.67e+06, 7.71e+04 | 6.19e+04, 1.65e+06, 7.79e+04 | yes |
| typical 27 °C 3.3 V seed 13 | 3 | -0.223, -0.005, +0.231 | 6.61e+04, 1.64e+06, 7.75e+04 | 6.39e+04, 1.62e+06, 7.87e+04 | yes |
| typical 27 °C 3.3 V seed 14 | 3 | -0.241, +0.013, +0.221 | 5.84e+04, 1.67e+06, 8.31e+04 | 5.76e+04, 1.64e+06, 8.33e+04 | yes |
| typical 27 °C 3.3 V seed 15 | 3 | -0.229, -0.005, +0.238 | 6.2e+04, 1.67e+06, 7.22e+04 | 6.24e+04, 1.67e+06, 7.74e+04 | yes |
| typical 27 °C 3.3 V seed 16 | 3 | -0.239, +0.012, +0.222 | 6.18e+04, 1.67e+06, 7.73e+04 | 5.86e+04, 1.64e+06, 8.25e+04 | yes |
| typical 27 °C 3.3 V seed 17 | 3 | -0.233, +0.008, +0.225 | 6.21e+04, 1.64e+06, 8.34e+04 | 6.05e+04, 1.64e+06, 8.23e+04 | yes |
| typical 27 °C 3.3 V seed 18 | 3 | -0.231, +0.007, +0.223 | 6.2e+04, 1.64e+06, 7.72e+04 | 6.23e+04, 1.62e+06, 8.33e+04 | yes |
| typical 27 °C 3.3 V seed 19 | 3 | -0.233, +0.003, +0.227 | 6.2e+04, 1.64e+06, 7.72e+04 | 6.16e+04, 1.64e+06, 8.04e+04 | yes |
| typical 27 °C 3.3 V seed 20 | 3 | -0.239, +0.010, +0.221 | 5.86e+04, 1.64e+06, 8.29e+04 | 5.88e+04, 1.63e+06, 8.32e+04 | yes |
| typical 27 °C 3.3 V seed 21 | 3 | -0.222, -0.008, +0.238 | 6.19e+04, 1.64e+06, 7.72e+04 | 6.43e+04, 1.63e+06, 7.68e+04 | yes |
| typical 27 °C 3.3 V seed 22 | 3 | -0.225, -0.008, +0.238 | 6.2e+04, 1.67e+06, 7.73e+04 | 6.33e+04, 1.64e+06, 7.72e+04 | yes |
| typical 27 °C 3.3 V seed 23 | 3 | -0.224, -0.010, +0.232 | 6.58e+04, 1.64e+06, 7.72e+04 | 6.52e+04, 1.62e+06, 7.92e+04 | yes |
| typical 27 °C 3.3 V seed 24 | 3 | -0.219, -0.009, +0.234 | 6.6e+04, 1.64e+06, 7.75e+04 | 6.61e+04, 1.61e+06, 7.92e+04 | yes |
| typical 27 °C 3.3 V seed 25 | 3 | -0.230, +0.006, +0.224 | 6.23e+04, 1.64e+06, 7.79e+04 | 6.22e+04, 1.63e+06, 8.34e+04 | yes |
| typical 27 °C 3.3 V seed 26 | 3 | -0.225, -0.001, +0.223 | 6.58e+04, 1.62e+06, 8.32e+04 | 6.36e+04, 1.6e+06, 8.19e+04 | yes |
| typical 27 °C 3.3 V seed 27 | 3 | -0.238, +0.011, +0.218 | 6.22e+04, 1.64e+06, 8.35e+04 | 6.07e+04, 1.63e+06, 8.47e+04 | yes |
| typical 27 °C 3.3 V seed 28 | 3 | -0.231, +0.001, +0.228 | 6.19e+04, 1.67e+06, 7.74e+04 | 6.16e+04, 1.64e+06, 8e+04 | yes |
| typical 27 °C 3.3 V seed 29 | 3 | -0.234, +0.009, +0.225 | 5.89e+04, 1.64e+06, 8.36e+04 | 6.1e+04, 1.64e+06, 8.26e+04 | yes |
| typical 27 °C 3.3 V seed 30 | 3 | -0.238, +0.011, +0.222 | 5.87e+04, 1.67e+06, 8.33e+04 | 5.98e+04, 1.64e+06, 8.37e+04 | yes |
| typical 27 °C 3.3 V seed 31 | 3 | -0.221, -0.006, +0.234 | 6.59e+04, 1.64e+06, 7.73e+04 | 6.53e+04, 1.62e+06, 7.92e+04 | yes |
| typical 27 °C 3.3 V seed 32 | 3 | -0.226, -0.004, +0.233 | 6.2e+04, 1.67e+06, 7.72e+04 | 6.28e+04, 1.63e+06, 7.82e+04 | yes |
| ss -40 °C 3.3 V seed 101 | 3 | -0.166, +0.016, +0.143 | 7.45e+04, 1.4e+06, 1.03e+05 | 7.47e+04, 1.38e+06, 1.08e+05 | yes |
| ss -40 °C 3.3 V seed 102 | 3 | -0.149, +0.001, +0.151 | 8.55e+04, 1.39e+06, 1.04e+05 | 8.2e+04, 1.37e+06, 1.05e+05 | yes |
| ss -40 °C 3.3 V seed 103 | 3 | -0.159, +0.012, +0.150 | 7.45e+04, 1.4e+06, 1.04e+05 | 7.67e+04, 1.4e+06, 1.06e+05 | yes |
| ss -40 °C 3.3 V seed 104 | 3 | -0.135, -0.017, +0.159 | 9.12e+04, 1.29e+06, 9.62e+04 | 8.56e+04, 1.29e+06, 9.92e+04 | yes |
| ss -40 °C 3.3 V seed 105 | 3 | -0.159, +0.009, +0.150 | 7.46e+04, 1.42e+06, 9.52e+04 | 7.59e+04, 1.4e+06, 1.04e+05 | yes |
| ss -40 °C 3.3 V seed 106 | 3 | -0.161, +0.006, +0.153 | 7.46e+04, 1.44e+06, 1.04e+05 | 7.52e+04, 1.42e+06, 1.02e+05 | yes |
| ss -40 °C 3.3 V seed 107 | 3 | -0.156, +0.008, +0.144 | 8e+04, 1.39e+06, 1.04e+05 | 7.93e+04, 1.36e+06, 1.08e+05 | yes |
| ss -40 °C 3.3 V seed 108 | 3 | -0.150, -0.003, +0.157 | 8.55e+04, 1.42e+06, 9.56e+04 | 8.19e+04, 1.39e+06, 1.02e+05 | yes |
| ss -40 °C 3.3 V seed 109 | 3 | -0.161, +0.008, +0.145 | 7.98e+04, 1.4e+06, 1.04e+05 | 7.7e+04, 1.39e+06, 1.07e+05 | yes |
| ss -40 °C 3.3 V seed 110 | 3 | -0.166, +0.022, +0.136 | 7.48e+04, 1.34e+06, 1.13e+05 | 7.51e+04, 1.32e+06, 1.12e+05 | yes |
| ss -40 °C 3.3 V seed 111 | 3 | -0.153, -0.003, +0.157 | 7.97e+04, 1.42e+06, 9.58e+04 | 8.01e+04, 1.41e+06, 1.01e+05 | yes |
| ss -40 °C 3.3 V seed 112 | 3 | -0.157, +0.002, +0.157 | 7.43e+04, 1.46e+06, 1.04e+05 | 7.76e+04, 1.43e+06, 1.02e+05 | yes |
| ss -40 °C 3.3 V seed 113 | 3 | -0.154, -0.001, +0.156 | 7.95e+04, 1.44e+06, 9.55e+04 | 7.88e+04, 1.41e+06, 1.01e+05 | yes |
| ss -40 °C 3.3 V seed 114 | 3 | -0.156, -0.004, +0.160 | 7.94e+04, 1.46e+06, 9.55e+04 | 7.86e+04, 1.43e+06, 9.88e+04 | yes |
| ss -40 °C 3.3 V seed 115 | 3 | -0.144, -0.013, +0.163 | 8.49e+04, 1.39e+06, 9.58e+04 | 8.28e+04, 1.37e+06, 9.71e+04 | yes |
| ss -40 °C 3.3 V seed 116 | 3 | -0.168, +0.022, +0.141 | 7.48e+04, 1.39e+06, 1.14e+05 | 7.28e+04, 1.36e+06, 1.1e+05 | yes |
| ff 85 °C 3.3 V seed 201 | 3 | -0.302, -0.013, +0.320 | 5.53e+04, 1.92e+06, 6.72e+04 | 5.46e+04, 1.89e+06, 6.65e+04 | yes |
| ff 85 °C 3.3 V seed 202 | 3 | -0.320, +0.011, +0.301 | 5.26e+04, 1.95e+06, 7.19e+04 | 5.18e+04, 1.91e+06, 7.2e+04 | yes |
| ff 85 °C 3.3 V seed 203 | 3 | -0.334, +0.026, +0.289 | 5.01e+04, 1.92e+06, 7.71e+04 | 4.89e+04, 1.89e+06, 7.53e+04 | yes |
| ff 85 °C 3.3 V seed 204 | 3 | -0.324, +0.012, +0.305 | 5.25e+04, 1.92e+06, 7.19e+04 | 5.03e+04, 1.93e+06, 7.13e+04 | yes |
| ff 85 °C 3.3 V seed 205 | 3 | -0.325, +0.012, +0.303 | 5.27e+04, 1.92e+06, 6.76e+04 | 5.07e+04, 1.92e+06, 7.18e+04 | yes |
| ff 85 °C 3.3 V seed 206 | 3 | -0.317, +0.005, +0.306 | 5.27e+04, 1.95e+06, 6.74e+04 | 5.23e+04, 1.92e+06, 7.02e+04 | yes |
| ff 85 °C 3.3 V seed 207 | 3 | -0.310, -0.002, +0.312 | 5.55e+04, 1.92e+06, 6.73e+04 | 5.34e+04, 1.91e+06, 6.88e+04 | yes |
| ff 85 °C 3.3 V seed 208 | 3 | -0.319, +0.004, +0.309 | 5.26e+04, 1.95e+06, 6.74e+04 | 5.18e+04, 1.92e+06, 6.94e+04 | yes |
| ff 85 °C 3.3 V seed 209 | 3 | -0.314, +0.004, +0.305 | 5.26e+04, 1.92e+06, 6.72e+04 | 5.29e+04, 1.9e+06, 7.03e+04 | yes |
| ff 85 °C 3.3 V seed 210 | 3 | -0.310, -0.007, +0.320 | 5.54e+04, 1.95e+06, 6.72e+04 | 5.4e+04, 1.93e+06, 6.67e+04 | yes |
| ff 85 °C 3.3 V seed 211 | 3 | -0.321, +0.010, +0.304 | 5.25e+04, 1.95e+06, 7.18e+04 | 5.09e+04, 1.92e+06, 7.06e+04 | yes |
| ff 85 °C 3.3 V seed 212 | 3 | -0.304, -0.008, +0.318 | 5.54e+04, 1.92e+06, 6.72e+04 | 5.53e+04, 1.91e+06, 6.72e+04 | yes |
| ff 85 °C 3.3 V seed 213 | 3 | -0.317, +0.005, +0.312 | 5.28e+04, 1.95e+06, 6.73e+04 | 5.21e+04, 1.93e+06, 6.86e+04 | yes |
| ff 85 °C 3.3 V seed 214 | 3 | -0.323, +0.007, +0.308 | 5.01e+04, 1.95e+06, 7.16e+04 | 5.08e+04, 1.94e+06, 7.03e+04 | yes |
| ff 85 °C 3.3 V seed 215 | 3 | -0.311, -0.002, +0.313 | 5.55e+04, 1.95e+06, 6.74e+04 | 5.33e+04, 1.92e+06, 6.78e+04 | yes |
| ff 85 °C 3.3 V seed 216 | 3 | -0.312, -0.003, +0.316 | 5.55e+04, 1.95e+06, 6.74e+04 | 5.35e+04, 1.93e+06, 6.85e+04 | yes |
| fs 27 °C 3 V seed 301 | 3 | -0.206, -0.004, +0.208 | 6.32e+04, 1.48e+06, 8.01e+04 | 6.45e+04, 1.46e+06, 8.07e+04 | yes |
| fs 27 °C 3 V seed 302 | 3 | -0.214, +0.002, +0.212 | 6.29e+04, 1.51e+06, 7.97e+04 | 6.07e+04, 1.5e+06, 7.91e+04 | yes |
| fs 27 °C 3 V seed 303 | 3 | -0.212, +0.005, +0.203 | 6.28e+04, 1.48e+06, 7.96e+04 | 6.2e+04, 1.46e+06, 8.32e+04 | yes |
| fs 27 °C 3 V seed 304 | 3 | -0.221, +0.013, +0.203 | 5.93e+04, 1.5e+06, 8.63e+04 | 5.86e+04, 1.48e+06, 8.41e+04 | yes |
| fs 27 °C 3.6 V seed 305 | 3 | -0.237, -0.002, +0.239 | 6.74e+04, 1.83e+06, 9.02e+04 | 6.85e+04, 1.8e+06, 8.69e+04 | yes |
| fs 27 °C 3.6 V seed 306 | 3 | -0.245, +0.001, +0.243 | 6.73e+04, 1.86e+06, 8.37e+04 | 6.57e+04, 1.85e+06, 8.51e+04 | yes |
| fs 27 °C 3.6 V seed 307 | 3 | -0.235, -0.010, +0.251 | 7.13e+04, 1.86e+06, 8.33e+04 | 6.93e+04, 1.83e+06, 8.26e+04 | yes |
| fs 27 °C 3.6 V seed 308 | 3 | -0.247, +0.005, +0.241 | 6.72e+04, 1.86e+06, 8.99e+04 | 6.53e+04, 1.85e+06, 8.65e+04 | yes |
| sf 27 °C 3 V seed 309 | 3 | -0.219, +0.006, +0.208 | 5.67e+04, 1.46e+06, 7.61e+04 | 5.71e+04, 1.43e+06, 7.73e+04 | yes |
| sf 27 °C 3 V seed 310 | 3 | -0.208, -0.009, +0.224 | 6.01e+04, 1.46e+06, 7.07e+04 | 5.96e+04, 1.43e+06, 7.13e+04 | yes |
| sf 27 °C 3 V seed 311 | 3 | -0.208, -0.003, +0.214 | 6.02e+04, 1.44e+06, 7.07e+04 | 6.06e+04, 1.41e+06, 7.59e+04 | yes |
| sf 27 °C 3 V seed 312 | 3 | -0.214, +0.002, +0.211 | 5.68e+04, 1.44e+06, 7.62e+04 | 5.78e+04, 1.43e+06, 7.63e+04 | yes |
| sf 27 °C 3.6 V seed 313 | 3 | -0.256, +0.011, +0.238 | 5.79e+04, 1.8e+06, 8.05e+04 | 6e+04, 1.78e+06, 8.39e+04 | yes |
| sf 27 °C 3.6 V seed 314 | 3 | -0.241, -0.011, +0.257 | 6.44e+04, 1.83e+06, 7.48e+04 | 6.44e+04, 1.78e+06, 7.59e+04 | yes |
| sf 27 °C 3.6 V seed 315 | 3 | -0.238, -0.007, +0.248 | 6.47e+04, 1.77e+06, 8.04e+04 | 6.58e+04, 1.75e+06, 7.95e+04 | yes |
| sf 27 °C 3.6 V seed 316 | 3 | -0.260, +0.019, +0.231 | 5.78e+04, 1.77e+06, 8.62e+04 | 5.84e+04, 1.75e+06, 8.65e+04 | yes |

**P1: PASS.** every equilibrium unstable in 45 of 45 conditions and on 80 of 80 dice; equilibria per condition: [3]; transient growth and Jacobian agree within 25 % on every equilibrium in 45 of 45 conditions and 80 of 80 dice.

## Basin scan (P2)

| Corner | Temp (°C) | Initial offset dV1, dV2, dVL (V) | Class | V1 (Vpp) | V2 (Vpp) |
|---|---|---|---|---|---|
| typical | 27 | 0.01,0,0 | D | 0.664 | 0.177 |
| typical | 27 | -0.01,0,0 | D | 0.664 | 0.177 |
| typical | 27 | 0.9,0.4,-0.6 | D | 0.664 | 0.176 |
| typical | 27 | -0.9,-0.4,0.6 | D | 0.664 | 0.177 |
| typical | 27 | -0.5,0.3,0.6 | D | 0.664 | 0.177 |
| typical | 27 | 0.5,-0.3,-0.6 | D | 0.664 | 0.177 |
| typical | 27 | 0.05,-0.45,0.7 | D | 0.664 | 0.177 |
| typical | 27 | -0.05,0.45,-0.7 | D | 0.664 | 0.177 |
| typical | 27 | 0.5,0.1,0.2 | D | 0.664 | 0.177 |
| typical | 27 | -0.5,-0.1,-0.2 | D | 0.664 | 0.177 |
| typical | 27 | -0.9,-0.4,-0.5 | D | 0.664 | 0.177 |
| typical | 27 | 0.9,0.4,0.5 | D | 0.664 | 0.176 |
| typical | 27 | 0.3,0.3,0.9 | D | 0.664 | 0.177 |
| typical | 27 | -0.3,-0.3,-0.9 | D | 0.664 | 0.177 |
| ss | -40 | 0.01,0,0 | D | 0.439 | 0.106 |
| ss | -40 | -0.01,0,0 | D | 0.439 | 0.106 |
| ss | -40 | 0.9,0.4,-0.6 | D | 0.439 | 0.106 |
| ss | -40 | -0.9,-0.4,0.6 | D | 0.439 | 0.106 |
| ss | -40 | -0.5,0.3,0.6 | D | 0.439 | 0.106 |
| ss | -40 | 0.5,-0.3,-0.6 | D | 0.439 | 0.106 |
| ss | -40 | 0.05,-0.45,0.7 | D | 0.439 | 0.106 |
| ss | -40 | -0.05,0.45,-0.7 | D | 0.439 | 0.106 |
| ss | -40 | 0.5,0.1,0.2 | D | 0.439 | 0.106 |
| ss | -40 | -0.5,-0.1,-0.2 | D | 0.439 | 0.106 |
| ss | -40 | -0.9,-0.4,-0.5 | D | 0.439 | 0.106 |
| ss | -40 | 0.9,0.4,0.5 | D | 0.439 | 0.106 |
| ss | -40 | 0.3,0.3,0.9 | D | 0.439 | 0.106 |
| ss | -40 | -0.3,-0.3,-0.9 | D | 0.439 | 0.106 |
| ff | 85 | 0.01,0,0 | D | 0.922 | 0.260 |
| ff | 85 | -0.01,0,0 | D | 0.922 | 0.260 |
| ff | 85 | 0.9,0.4,-0.6 | D | 0.922 | 0.260 |
| ff | 85 | -0.9,-0.4,0.6 | D | 0.922 | 0.260 |
| ff | 85 | -0.5,0.3,0.6 | D | 0.922 | 0.260 |
| ff | 85 | 0.5,-0.3,-0.6 | D | 0.922 | 0.260 |
| ff | 85 | 0.05,-0.45,0.7 | D | 0.922 | 0.260 |
| ff | 85 | -0.05,0.45,-0.7 | D | 0.922 | 0.260 |
| ff | 85 | 0.5,0.1,0.2 | D | 0.922 | 0.260 |
| ff | 85 | -0.5,-0.1,-0.2 | D | 0.922 | 0.260 |
| ff | 85 | -0.9,-0.4,-0.5 | D | 0.922 | 0.260 |
| ff | 85 | 0.9,0.4,0.5 | D | 0.922 | 0.260 |
| ff | 85 | 0.3,0.3,0.9 | D | 0.922 | 0.260 |
| ff | 85 | -0.3,-0.3,-0.9 | D | 0.922 | 0.260 |

## Power-up without reset, 15 corners (P2)

| Corner | Temp (°C) | 96 | 104 | 112 | 120 | 128 | 136 | 144 | 152 | 160 |
|---|---|---|---|---|---|---|---|---|---|---|
| typical | -40 | D | D | D | D | D | D | D | D | D |
| typical | 27 | D | D | D | D | D | D | D | D | W |
| typical | 85 | D | D | D | D | D | D | D | D | D |
| ff | -40 | D | D | D | D | D | D | D | D | D |
| ff | 27 | D | D | D | D | D | D | D | D | D |
| ff | 85 | D | D | D | D | D | D | D | D | D |
| ss | -40 | D | D | D | D | D | D | D | D | W |
| ss | 27 | D | D | D | D | D | D | D | D | D |
| ss | 85 | D | D | D | D | D | D | D | D | D |
| fs | -40 | D | W | D | D | D | D | D | W | W |
| fs | 27 | D | D | D | D | D | D | D | D | W |
| fs | 85 | D | D | D | D | D | D | D | D | D |
| sf | -40 | D | D | D | W | D | D | D | D | D |
| sf | 27 | D | D | D | D | D | D | D | D | D |
| sf | 85 | D | D | D | D | D | D | D | D | D |

Power-up without reset: 135 runs; 128 D, 7 W.

**P2: PASS.** basin: 42 of 42 starts end functional, 0 hard fail; power-up without reset: 135 runs, 0 large cycle or rail (gear 5 ns confirmed; gear 20 ns: 42 of 42 functional, 0 large cycle or rail).

## Long runs (P3)

| Run | Class | V1 early (Vpp) | V1 late (Vpp) | Late / early |
|---|---|---|---|---|
| stp40_typical_T27 | D | 0.6637 | 0.6636 | 1.000 |
| stp40_ff_T85 | D | 0.9224 | 0.9223 | 1.000 |
| stp40_ff_T27 | D | 0.7513 | 0.7513 | 1.000 |
| stp40_ss_T-40_s106_c128 | W | 0.5001 | 0.5001 | 1.000 |
| stp40_ff_T85_s208_c128 | D | 0.9259 | 0.9260 | 1.000 |

**P3: PASS.** 5 of 5 40 ms runs functional with late V1 peak-to-peak within 5 % of early. Gear 20 ns: 5 of 5 functional. Background run: 100.0 ms reached at typical 27 °C, class D.

## Code excursions and walk (class after the return to 128)

| Run | Class | Lobe switches | Supply current (µA) | Code 128 reference (µA) | Valid |
|---|---|---|---|---|---|
| stexc_typical_T27 | D | 1146 | 310.3 | 310.3 | yes |
| stwalk_typical_T27 | D | 1137 | 310.3 | 310.3 | yes |
| stexc_ss_T-40 | D | 1136 | 230.0 | 230.0 | yes |
| stwalk_ss_T-40 | D | 1143 | 230.0 | 230.0 | yes |
| stexc_ff_T85 | D | 1061 | 423.8 | 423.8 | yes |
| stwalk_ff_T85 | D | 1072 | 423.8 | 423.8 | yes |

**Excursion and walk: PASS.** valid runs (supply current within 10 % of the code-128 run of the corner, lobe switches above 0) and functional after the return to 128 in typical 27 °C, ss -40 °C, ff 85 °C.

## Cross corners (MOS x resistor x temperature) (RB)

| Run | Class | V1 (Vpp) | Pass |
|---|---|---|---|
| stxc_ss_rff_T-40 | D | 0.586 | yes |
| stxc_ss_rff_T85 | D | 0.958 | yes |
| stxc_ss_rss_T-40 | D | 0.439 | yes |
| stxc_ss_rss_T85 | D | 0.741 | yes |
| stxc_ff_rff_T-40 | D | 0.559 | yes |
| stxc_ff_rff_T85 | D | 0.922 | yes |
| stxc_ff_rss_T-40 | D | 0.415 | yes |
| stxc_ff_rss_T85 | D | 0.711 | yes |
| stxc_typical_rff_T27_V3.6 | D | 0.828 | yes |
| stxc_typical_rss_T27_V3 | D | 0.536 | yes |

## Supply ramps, rst_n tied to the supply (RB)

| Run | Class | V1 (Vpp) | Pass |
|---|---|---|---|
| stramp1ms_typical_T-40 | D | 0.490 | yes |
| stramp1ms_typical_T27 | D | 0.664 | yes |
| stramp1ms_typical_T85 | D | 0.818 | yes |
| stramp1ms_ff_T-40 | D | 0.559 | yes |
| stramp1ms_ff_T27 | D | 0.751 | yes |
| stramp1ms_ff_T85 | D | 0.922 | yes |
| stramp1ms_ss_T-40 | D | 0.439 | yes |
| stramp1ms_ss_T27 | D | 0.599 | yes |
| stramp1ms_ss_T85 | D | 0.741 | yes |
| stramp1ms_fs_T-40 | D | 0.485 | yes |
| stramp1ms_fs_T27 | D | 0.658 | yes |
| stramp1ms_fs_T85 | D | 0.812 | yes |
| stramp1ms_sf_T-40 | D | 0.495 | yes |
| stramp1ms_sf_T27 | D | 0.669 | yes |
| stramp1ms_sf_T85 | D | 0.824 | yes |
| stramp10ms_typical_T-40 | D | 0.490 | yes |
| stramp10ms_typical_T27 | D | 0.664 | yes |
| stramp10ms_typical_T85 | D | 0.818 | yes |
| stramp10ms_ff_T-40 | D | 0.559 | yes |
| stramp10ms_ff_T27 | D | 0.751 | yes |
| stramp10ms_ff_T85 | D | 0.922 | yes |
| stramp10ms_ss_T-40 | D | 0.439 | yes |
| stramp10ms_ss_T27 | D | 0.599 | yes |
| stramp10ms_ss_T85 | D | 0.741 | yes |
| stramp10ms_fs_T-40 | D | 0.485 | yes |
| stramp10ms_fs_T27 | D | 0.658 | yes |
| stramp10ms_fs_T85 | D | 0.812 | yes |
| stramp10ms_sf_T-40 | D | 0.495 | yes |
| stramp10ms_sf_T27 | D | 0.669 | yes |
| stramp10ms_sf_T85 | D | 0.824 | yes |

## Bias pin ua[3] loads (RB)

| Run | Class | V1 (Vpp) | Pass |
|---|---|---|---|
| stbp_r10M_typical_T27 | D | 0.660 | yes |
| stbp_r1M_typical_T27 | D | 0.627 | yes |
| stbp_ip100n_typical_T27 | D | 0.668 | yes |
| stbp_in100n_typical_T27 | D | 0.659 | yes |
| stbp_tone10mV_typical_T27 | D | 0.694 | yes |
| stbp_r10M_ss_T-40 | D | 0.434 | yes |
| stbp_r1M_ss_T-40 | W | 0.393 | yes |
| stbp_ip100n_ss_T-40 | D | 0.443 | yes |
| stbp_in100n_ss_T-40 | D | 0.434 | yes |
| stbp_tone10mV_ss_T-40 | D | 0.470 | yes |
| stbp_r10M_ff_T85 | D | 0.919 | yes |
| stbp_r1M_ff_T85 | D | 0.893 | yes |
| stbp_ip100n_ff_T85 | D | 0.927 | yes |
| stbp_in100n_ff_T85 | D | 0.918 | yes |
| stbp_tone10mV_ff_T85 | D | 0.954 | yes |

## Supply steps and ripple (RB)

| Run | Class | V1 (Vpp) | Pass |
|---|---|---|---|
| stsup_up_typical_T27 | D | 0.681 | yes |
| stsup_dn_typical_T27 | D | 0.646 | yes |
| stsup_tone_typical_T27 | D | 0.785 | yes |
| stsup_up_ss_T-40 | D | 0.453 | yes |
| stsup_dn_ss_T-40 | D | 0.424 | yes |
| stsup_tone_ss_T-40 | D | 0.588 | yes |

**RB: PASS.** xcorner: 10 of 10 pass; ramp: 30 of 30 pass; biaspin: 9 of 9 required cases (10 MOhm, +-100 nA) pass; other cases (limits): stbp_r1M_typical_T27 D, stbp_tone10mV_typical_T27 D, stbp_r1M_ss_T-40 W, stbp_tone10mV_ss_T-40 D, stbp_r1M_ff_T85 D, stbp_tone10mV_ff_T85 D; supply: 6 of 6 pass.

## Kick sensitivity (1 nA x 100 ns into v1 at 4 ms)

| Code | Largest V1 difference after the kick (mV) | In the last 1 ms (mV) | Before the kick (mV) |
|---|---|---|---|
| 128 | 659.858 | 659.858 | 0.0000 |
| 48 | 0.026 | 0.022 | 0.0000 |

**Kick: PASS.** divergence 660 mV at 128 (bar > 100 mV), 0.026 mV at the periodic control code 48 (bar < 1 mV).

## Time-step check

| Case | gear 20n | gear 5n | trap 20n | gear 2.5n | trap 5n | Same class (gear 20n, gear 5n, trap 20n) |
|---|---|---|---|---|---|---|
| typical 27 °C code 128 | D | D | D |  |  | yes |
| ff -40 °C code 128 | D | D | D |  |  | yes |
| ss 85 °C code 128 | D | D | D |  |  | yes |
| fs 85 °C code 128 | D | D | D |  |  | yes |
| sf -40 °C code 120 | W | D | W | D | D | no |
| ff 85 °C code 80 | D | D | D |  |  | yes |
| ff 85 °C code 255 | W | W | W |  |  | yes |
| ff 85 °C code 72 | S | S | S |  |  | yes |

Gear 2.5 ns and trap 5 ns agree with gear 5 ns where they were run: the 20 ns step is the cause of the disagreement, with either method.

**Time step: FAIL.** same class in 7 of 8 cases. sf -40 °C code 120: gear 20n W, gear 5n D, trap 20n W, gear 2.5n D, trap 5n D. Agreement: gear 20n / gear 5n 7 of 8, gear 20n / trap 20n 8 of 8, gear 5n / trap 20n 7 of 8.

## Gear 5 ns confirmation

Every non-chaotic cell that counts against acceptance (not double scroll at 128 in corner128 and mismatch, the first non-functional code at each edge of the code sweep, codes 120..136 of a die without a double scroll there, and every non-functional run of basin, noreset, persist, excursion and RB) is run again with a largest step of 5 ns. The 5 ns class replaces the 20 ns class in every table and acceptance line above.

| Run | gear 20 ns | gear 5 ns | Changed |
|---|---|---|---|
| stmm_ss_T-40_s106_c128 | W | W |  |
| stmm_ff_T85_s209_c128 | W | D | yes |
| stmm_fs_T27_V3.6_s307_c128 | W | W |  |
| stwin_typical_T-40_c048 | P | P |  |
| stwin_typical_T27_c048 | P | P |  |
| stwin_typical_T85_c064 | P | P |  |
| stwin_ff_T-40_c048 | P | P |  |
| stwin_ff_T27_c064 | P | P |  |
| stwin_ff_T85_c072 | S | S |  |
| stwin_ss_T-40_c048 | P | P |  |
| stwin_ss_T27_c048 | P | P |  |
| stwin_ss_T85_c048 | P | P |  |
| stwin_fs_T-40_c048 | P | P |  |
| stwin_fs_T27_c048 | P | P |  |
| stwin_fs_T85_c064 | S | S |  |
| stwin_sf_T-40_c048 | P | P |  |
| stwin_sf_T27_c048 | P | P |  |
| stwin_sf_T85_c064 | P | P |  |

Gear 5 ns confirmation: 18 cells rerun, 1 changed class.

**DAC: PASS.** 64 of 64 seeds monotonic (typical 27 °C); worst DNL -0.881 LSB, worst direct carry step 0.328 LSB.

## DC Monte Carlo (typical 27 °C, 3.3 V, code 128)

1000 of 1000 dice. |Ga|, |Gb|: magnitudes of the inner and outer slopes of the Chua diode (negative conductances); E1: breakpoint; G: R OTA at code 128; gA gL: gyrator gm product; limiter threshold: knee of the dead zone (zero of the straight line through the limiter current between 0.5 and 4 µA), on each side.

| Parameter | Mean | Sigma | Sigma / mean |
|---|---|---|---|
| |Ga| (µS) | 21.5 | 0.0764 | 0.00356 |
| |Gb| (µS) | 3.287 | 0.0333 | 0.0101 |
| E1 (V) | 0.1625 | 0.000101 | 0.000623 |
| diode offset (mV) | 0.06434 | 0.933 | 14.5 |
| G at 128 (µS) | 15.44 | 0.0427 | 0.00277 |
| gA gL (µS²) | 361.1 | 1.26 | 0.00348 |
| limiter conductance at 0 (nS) | 0.2067 | 0.0134 | 0.065 |
| limiter threshold + (V) | 0.1006 | 0.0039 | 0.0388 |
| limiter threshold - (V) | -0.1066 | 0.00455 | 0.0427 |

Mapping to edge margins (`dc_stages.py map`): nominal edges at typical 27 °C 64 and 255; d ln G / d code = 0.0017 at 128; edge sensitivities d ln G_edge / d ln p from `behav_model.py` (low edge, high edge): Ga +0.17 / -0.06, Gb +0.00 / +0.00, gAgL +0.38 / +0.55, E1 +0.00 / -0.01.

| Rank | Parameter | Sigma of the low-edge margin (codes) | Sigma of the high-edge margin (codes) | Share low | Share high |
|---|---|---|---|---|---|
| 1 | G128 | 1.63 | 1.63 | 78 % | 67 % |
| 2 | gAgL | 0.79 | 1.13 | 18 % | 32 % |
| 3 | Ga | 0.37 | 0.13 | 4 % | 0 % |
| 4 | E1 | 0.00 | 0.00 | 0 % | 0 % |
| 5 | Gb | 0.00 | 0.00 | 0 % | 0 % |

Predicted margins over the 1000 dice: low edge mean 64.0, sigma 1.63, min 59.5 codes; high edge mean 127.0, sigma 1.72, min 121.3 codes; 0 dice below 16 codes.

**Limiter threshold: PASS.** threshold + 0.1006 V (sigma 3.90 mV) against the largest V2 - vcm of the nominal double scroll 0.0876 V: margin 13.0 mV = 3.3 sigma; threshold - 0.1066 V (sigma 4.55 mV) against 0.0889 V: margin 17.7 mV = 3.9 sigma (bar 3 sigma).

Per die (reported, no bar): smallest margin between a die's own limiter threshold and its own V2 excursion -15.9 mV (ff 85 °C seed 204); 19 of 80 dice reach their limiter knee (margin below 0), 18 of them double scroll at 128.

Limiter threshold (nominal, no mismatch) and the largest V2 excursion of the code-128 run at 3.3 V, per corner:

| Corner | Temp (°C) | Threshold + (V) | Threshold - (V) | V2 max - vcm (V) | V2 min - vcm (V) | Class at 128 |
|---|---|---|---|---|---|---|
| typical | -40 | 0.0766 | -0.0818 | 0.0619 | -0.0626 | D |
| typical | 27 | 0.1009 | -0.1067 | 0.0876 | -0.0889 | D |
| typical | 85 | 0.1217 | -0.1287 | 0.1109 | -0.1125 | D |
| ff | -40 | 0.0839 | -0.0886 | 0.0734 | -0.0758 | D |
| ff | 27 | 0.1096 | -0.1159 | 0.1023 | -0.1051 | D |
| ff | 85 | 0.1276 | -0.1398 | 0.1283 | -0.1312 | D |
| ss | -40 | 0.0713 | -0.0772 | 0.0537 | -0.0524 | D |
| ss | 27 | 0.0939 | -0.1004 | 0.0771 | -0.0766 | D |
| ss | 85 | 0.1137 | -0.1208 | 0.0983 | -0.0982 | D |
| fs | -40 | 0.0768 | -0.0803 | 0.0622 | -0.0610 | D |
| fs | 27 | 0.1010 | -0.1050 | 0.0879 | -0.0870 | D |
| fs | 85 | 0.1222 | -0.1268 | 0.1113 | -0.1104 | D |
| sf | -40 | 0.0764 | -0.0833 | 0.0616 | -0.0642 | D |
| sf | 27 | 0.1005 | -0.1084 | 0.0873 | -0.0906 | D |
| sf | 85 | 0.1207 | -0.1305 | 0.1106 | -0.1144 | D |

**Simulation errors: PASS.** 0 sim-error entries and 0 runs that end before 0.98 tstop in 938 transient runs.

