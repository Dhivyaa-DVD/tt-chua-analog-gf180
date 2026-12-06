# tt_um_chua_analog_gf180: analog Chua oscillator with a static 8-bit DAC-tuned R (GF180MCU)

<!-- techlint: ste flavored -->

This project puts a transistor-level Chua circuit on chip in gf180mcuD. It uses gm-C operational
transconductance amplifiers (OTAs) and MOS capacitors. An asynchronous 8-bit current-steering
DAC, driven by `ui_in[7:0]`, sets the coupling conductance G = 1/R. Terms and abbreviations are
defined at first use and listed in the [Glossary of terms](#glossary-of-terms).

- **Tile:** 1x2 (346.64 x 325.36 µm). The circuit is the same as in the signed-off 2x2 design (commit 20b6483).
- **Analog pins:** 4.
- **Supply:** VDPWR (3.3 V) only.
- **Supply current:** 284 µA at typical 27 °C, code 128 (schematic and extracted netlist). 211–388 µA at code 128 over 15 corners (extracted netlist of the 1x2 layout).

**No clock is required; the DAC is static.** `clk` and `ena` are not connected.

**The chaotic code window differs from chip to chip.** Local mismatch moves it by several codes
(see [Local mismatch](#local-mismatch)). On each chip, sweep the code to find the double scroll.

![layout](docs/layout.png)

## Status summary

**Status: physical signoff (1x2), legacy core.** The layout passes DRC, LVS and the Tiny Tapeout
precheck. The circuit is the core of the signed-off 2x2 design without changes. Known limits:

- A large rail cycle coexists with the double scroll. Pulse `rst_n` low for at least 20 µs after
  power-up.
- Code 128 is a periodic window at ss −40 °C on the extracted 1x2 netlist.
- The mismatch evidence is at schematic level only, with 16 simulated dice (8 seeds at typical
  27 °C and 8 at ss −40 °C).
- The corner classification uses 10 ms runs, except for the two cells that were extended to 20 ms
  (see [Corners on the extracted netlist](#corners-on-the-extracted-netlist)).

Every value in this README comes from a log or a report in this folder. The section that gives
each value names its source.

| Item | Result | Source |
|---|---|---|
| Magic DRC | 0 errors | `reports/magic_drc.txt` |
| KLayout DRC, antenna, TT precheck | 0 violations, 0 violations, 13 of 13 checks pass | `reports/precheck/` |
| LVS from the GDS | Circuits match uniquely. Every device size and count is identical (823 devices). Negative test 1 (size error) is rejected by `devcheck.py`, negative test 2 (two swapped nets) by netgen | `reports/lvs_summary.txt`, `reports/devcheck.txt` |
| Classifier self-test | 6 of 6 fixtures get the expected class | `sim/fixtures/expected.json` |
| GDS against `.mag` XOR | Only the HRES marker (GDS layer 62/0) differs | `reports/xor_gds_vs_mag.txt` |
| Nominal, code 128, typical 27 °C | Double scroll. V1 0.430 Vpp, 284 µA (schematic and extracted 1x2). Dominant line 167 kHz (schematic) and 165 kHz (extracted 1x2) | `sim/evidence/evidence_ev.json`, `sim/evidence/evidence_px.json` |
| Sensitivity, extracted 1x2 | A kick of 1 nA for 100 ns (13 µV measured on V1) at 4 ms gives a 100 mV difference about 0.1–0.2 ms after the kick at code 128. The same kick at code 40 (periodic) gives at most 0.11 mV | `sim/evidence/evidence_px.json` |
| Corners, extracted 1x2, codes 112–176, no mismatch | Chaotic in 66 of 75 runs, all double scroll. The others are 8 periodic windows and 1 one-lobe orbit of period 3 (ss −40 °C, code 176). Code 128: double scroll in 14 of 15 corners, 130–223 kHz, V1 0.27–0.62 Vpp, 211–388 µA. 10 ms runs, 20 ms at ss −40 °C and typical 85 °C, code 176 | `sim/evidence/corners_pex.md`, `sim/evidence/corners_pex.json` |
| Local mismatch, code 128 | Chaotic for 8 of 8 seeds at typical 27 °C and for 6 of 8 seeds at ss −40 °C. Every seed has chaotic codes, but no single code is chaotic for all 16 seeds | `sim/evidence/mismatch.md` |
| Reset hold | V1, V2 and VL are within 0.19 mV of `vcm` (45 conditions, schematic and extracted 1x2) | `sim/evidence/reset_tests.md`, `sim/evidence/reset_pex.md` |
| Reset pulse width | Hold `rst_n` low for at least 20 µs. Schematic, 23 conditions: residual at most 1.17 mV after 20 µs. Extracted 1x2 at ss −40 °C, ss 85 °C and sf −40 °C, 3.0 V, and typical 27 °C: residual at most 0.33 mV after 20 µs. Every run leaves the large cycle. After the release, ss −40 °C, 3.0 V is a single scroll on the extracted netlist | `sim/evidence/reset_tests.md`, `sim/evidence/reset_pex.md` |
| Output load, extracted 1x2 | Gain to the pad 0.993 (V1) and 0.990 (V2) with a 10× probe | `sim/evidence/evidence_px.json` |
| Free area | 22022 µm² in usable pockets inside the core guard ring, 19.5 % of the tile | `reports/free_area.txt` |

**Code 128 is not chaotic on every chip.** In simulation with local mismatch, 2 of 8 seeds at ss
−40 °C are on a periodic window at code 128. On the extracted 1x2 netlist without mismatch, code
128 is a periodic window at ss −40 °C. Sweep the code on each chip.

## Architecture

All core voltages are referred to `vcm` = 0.6 × VDPWR (1.98 V at 3.3 V). A 2-over-3 ppolyf_u_1k
divider sets `vcm`, and CVCM (2 pF) decouples it.

| Block | Implementation |
|---|---|
| R (coupling G) | Two 5-transistor OTAs, XR1 and XR2, cross-coupled between V1 and V2. Each OTA drives its own inverting input. Their tails come from the DAC through an 11:1 PMOS mirror (MPD/MPO) and a 16-unit NMOS diode (MND) |
| Chua diode | XDB: a positive-feedback OTA (W3.5/L8 pair, 7-unit tail) that saturates at about 0.24 V and gives the outer slope. XDA: a weak-inversion pair (W16/L2, 3-unit tail) that gives the inner breakpoint at about 0.12 V |
| Inductor | Gyrator XGA (V2 to VL) plus XGL (VL to V2), with CL = 5.2 pF. L = CL/(gA·gL) ≈ 15 mH. VL is the inductor-current proxy |
| C1, C2 | MOS gate capacitors (nfet W10/L10 units, about 4.0 fF/µm², flat within 0.3 % over 1.7–2.3 V): C1 = 4 pF and C2 = 40 pF. MIM was not used: on gf180mcuD it is an M4/M5 device, and Metal5 is a forbidden layer in Tiny Tapeout |
| Bias | 6 x 40 kΩ ppolyf_u_1k into a 40-unit NMOS diode (MREF) gives about 10 µA and `vbn` ≈ 0.82 V. One unit carries about 0.25 µA. `vbn` is wired to `ua[3]` |
| DAC | 8 binary-weighted NMOS sources (1 to 128 units at `vbn`) plus 128 always-on units (DAC_FIXED). Each bit has an NMOS current-steering pair. MSWP (gate `ui_in[i]`) steers the bit current to `idac`. MSWN (gate `bn_i`, from a static CMOS inverter) dumps it to VDPWR. The cell current never stops, so a starved source cannot inject glitch charge. There is no clock, latch or register. I(idac) = (128 + code) × 0.25 µA, and the R-OTA tail current is I(idac)/11 |
| Reset | `rst_n` drives an inverter to `rst`. A second static inverter next to the clamps makes `rstb`. Three CMOS transmission gates (NMOS W1/L0.5, gate `rst`; PMOS W2/L0.5, gate `rstb`) connect V1, V2 and VL to `vcm` while `rst_n` = 0 |
| Buffers | Three unity-gain 5T OTAs (pair W8/L1, load W20/L2, tail 8 x W5/L2, about 40 µA each) drive V1, V2 and VL to `ua[0..2]` |
| Unused outputs | `uo_out`, `uio_out` and `uio_oe` are each pulled to VGND by an always-on NMOS (W0.5/L0.28, gate at VDPWR). They are not metal ties |

The *unit device* is an NMOS of W1/L8. Every current source in the design (DAC bits, DAC_FIXED,
MREF, MND and all OTA tails except the buffers) is a parallel array of separate unit devices, in
the netlist and in the layout. The bit weights are therefore matched. The narrow-width effect,
which makes one W8 device carry more current than 8 W1 devices, does not change the ratios.

The DAC floor of 128 units is deliberate. The R-OTA saturation current must be larger than the
saturation current of the diode OTAs, or V1 latches to a rail.

### Pin map

| Pin | Function |
|---|---|
| `ui_in[7:0]` | DAC code (static, asynchronous). 128 = nominal |
| `rst_n` | Low: connect V1, V2 and VL to `vcm`. Release to start from the origin. Hold low for at least 20 µs |
| `ua[0]` | V1, buffered (about 1.98 V ± 0.21 V at code 128) |
| `ua[1]` | V2, buffered (about ± 0.05 V) |
| `ua[2]` | VL (inductor-current proxy), buffered (about ± 0.14 V) |
| `ua[3]` | Bias node `vbn` (about 0.82 V). Observe it with a high-impedance probe. A current of a few µA into or out of the pin scales every current: a frequency and breakpoint trim. Never drive it above VDPWR or below VGND |
| `uo_out`, `uio_out`, `uio_oe` | Pulled low by NMOS ties |
| `clk`, `ena`, `uio_in` | Unused |

### Output load limits

The analog pins are driven by 5T OTA followers through the Tiny Tapeout analog multiplexer
(modeled as 500 Ω). Measured gain from the internal node to the pad at code 128, typical 27 °C
(`pad_load` in `sim/evidence/evidence_ev.json` and `sim/evidence/evidence_px.json`):

| Load at the pad | Gain V1, schematic | Gain V2, schematic | Gain V1, extracted 1x2 | Gain V2, extracted 1x2 |
|---|---|---|---|---|
| 10 MΩ ∥ 15 pF (10× probe) | 0.993 | 0.991 | 0.993 | 0.990 |
| 1 MΩ ∥ 100 pF (1× probe) | 0.918 | 0.833 | 0.919 | 0.835 |
| 10 kΩ ∥ 15 pF | 0.007 | 0.006 | 0.007 | 0.007 |

Use 10× probes only. Do not load a pin with less than about 1 MΩ, and keep the capacitance low.
The followers were not made stronger.

### Sizing table (from `scripts/gen_netlist.py`)

| Instance | Pair W/L (µm) | PMOS load W/L | Tail |
|---|---|---|---|
| XR1, XR2 (ota_r) | 2 / 8 | 4 / 8 | 16 units at `vbr` (DAC) |
| XDB (ota_gb) | 3.5 / 8 | 2 / 8 | 7 units |
| XDA (ota_da) | 16 / 2 | 1 / 8 | 3 units |
| XGA (ota_ga) | 2 / 8 | 4 / 8 | 16 units |
| XGL (ota_gl) | 6 / 8 | 12 / 8 | 48 units |
| XB0..2 (ota_buf) | 8 / 1 | 20 / 2 | 8 x W5/L2 |
| C1 / C2 / CL / CVCM | nfet W10/L10 x 10 / 100 / 13 / 5 | | 4 / 40 / 5.2 / 2 pF |
| DAC sources MID0..7, MIDF | 2^i units, and 128 units | | |
| DAC switches MSWP / MSWN | W1/L0.5 (bits 0–4), W2/L0.5 (bits 5–7, MSWF) | | |
| DAC inverters | P W1/L0.28, N W0.5/L0.28 | | |
| Mirror MPD / MPO / MND | P W4/L4 x 11 / P W4/L4 x 1 / 16 units | | |
| Bias | RB 6 x ppolyf_u_1k W1/L40; MREF 40 units | | |
| vcm divider | 2 (top) + 3 (bottom) x ppolyf_u_1k W1/L40 | | |
| Reset | inverters P W1/L0.28, N W0.5/L0.28; transmission gates N W1/L0.5 + P W2/L0.5 | | |

Transconductances at the origin, typical 27 °C, code 128 (operating point, gm of the input
transistor of each OTA, `sim/char/op_gm_typical_27.json`): G0 (R-OTA) 12.80 µS, Gb (XDB) 8.73 µS,
Da (XDA) 8.83 µS, gA (XGA) 10.58 µS, gL (XGL) 32.66 µS.

## Simulation results

All simulations use ngspice with the gf180mcuD models. The supply is 3.3 V unless a VDPWR value
is given. In each run, VDPWR ramps up in 10 µs, and `rst_n` is low until 30 µs, unless the
text says otherwise. The *schematic netlist* is `netlist/tt_um_chua_analog_gf180.spice`. The *extracted
netlist* is the magic extraction from the GDS, with the capacitance to the substrate and the
coupling capacitance (`netlist/tt_um_chua_analog_gf180_pex_sim.spice`).

### Behavior classes

`scripts/chua_classify.py` puts each run in one class. `scripts/sim_chua.py`, `scripts/reset_tests.py`
and `scripts/reclassify_kept.py` use it. It uses the last two thirds of the run (3.3 ms to 10 ms in
a 10 ms run, 6.7 ms to 20 ms in a 20 ms run). A *lobe switch* is a passage of V1 from more than
40 mV above `vcm` to more than 40 mV below it, or the reverse. The fixed ±40 mV hysteresis replaces
a threshold of 25 % of the peak excursion, which counted the small inner swings of a one-lobe orbit
as lobe switches.

The *periodicity test* looks at the end of the run: the last quarter of the V1 maxima, and at
least the last 360 maxima. It tests periods of 1 to 120 maxima, with a tolerance of the larger of
1 % of the V1 amplitude and 1 mV. A trajectory that collapses onto a periodic orbit late in the
run therefore counts as periodic. For a periodic run, the classifier also gives the time from
which the orbit repeats up to the end of the run, and it counts the lobe switches from that time
only.

| Class | Code | Rule |
|---|---|---|
| Fixed point | `.` | V1 is constant (less than 5 mV peak to peak in the window) |
| Stopped | `x` | V1 moves by 5 mV or more in the window, but by less than 5 mV in the last 10 % of it. This test comes before the periodicity test |
| Periodic, one lobe | `p` | The periodicity test passes, and the periodic orbit has no lobe switch |
| Single scroll | `s` | No lobe switches. The periodicity test fails (chaotic, one lobe) |
| Double scroll | `D` | 4 or more lobe switches. The periodicity test fails (chaotic) |
| Periodic window | `w` | The periodicity test passes, and the periodic orbit switches lobes. V1 is less than 0.9 Vpp, and no node is more than 1 V from `vcm` |
| Large cycle | `L` | V1 is more than 0.9 Vpp, or a node is more than 1 V from `vcm`. This is the rail-limited two-lobe limit cycle |
| Other | `?` | 1 to 3 lobe switches in the window, and the periodicity test fails |

A trajectory at rest has a constant sequence of V1 maxima. Without the stopped test, the
periodicity test would report it as periodic with a period of 1.

The classifier has no simulator code. Six *fixtures* (decimated V1, V2 and VL waveforms from real
runs) are in `sim/fixtures/`, and `sim/fixtures/expected.json` gives the expected class of each.
`scripts/sim_chua.py selftest` classifies them and needs only Python and NumPy. The fixtures come
from runs of the 2x2 layout of the same circuit (tag `legacy-2x2-r1`); they test the classifier,
not the layout.

| Fixture | Source run | Expected class |
|---|---|---|
| `double_scroll` | Extracted netlist, typical 27 °C, code 128, 10 ms | Double scroll |
| `late_collapse` | Extracted netlist, typical 27 °C, 20 ms. Code 128 (double scroll) until 14 ms, then code 104 (period-9 window) | Periodic window. The first half of the window is a double scroll |
| `stopped` | Earlier extraction, 100 ns step, fs −40 °C, code 176 | Stopped |
| `periodic_window` | Extracted netlist, typical 27 °C, code 104, 20 ms | Periodic window |
| `large_cycle` | Extracted netlist, typical 27 °C, code 248, 10 ms | Large cycle |
| `rail` | Schematic netlist, typical 27 °C, code 128, power-up without reset | Large cycle, with a node more than 1 V from `vcm` |

*Run-length rule.* A run that is not in a *terminal class* after 10 ms is run again for 20 ms, and
the 20 ms result replaces it (`scripts/rerun_20ms.py`). The terminal classes are fixed point,
stopped, large cycle and periodic with one lobe. The schematic sweep and the mismatch runs follow
this rule. The corner runs on the extracted 1x2 netlist do not follow it yet: only two of them are
20 ms runs (see [Corners on the extracted netlist](#corners-on-the-extracted-netlist)).

### Nominal operation, code 128

Typical corner, 27 °C, 10 ms run, measured from 1 ms to 10 ms. The extracted column is the 1x2
layout, simulated with gear integration and a largest time step of 20 ns
(`sim/evidence/evidence_ev.json`, `sim/evidence/evidence_px.json`, `ev_nominal_128.png`,
`px_nominal_128.png`):

| Quantity | Schematic | Extracted, 1x2 layout |
|---|---|---|
| Class | Double scroll | Double scroll |
| Lobe switches | 377 | 342 |
| V1 around `vcm` | −0.215 to +0.215 V | −0.215 to +0.215 V |
| V2 around `vcm` | −0.053 to +0.052 V | −0.053 to +0.052 V |
| VL around `vcm` | −0.141 to +0.142 V | −0.142 to +0.142 V |
| `ua[0]` at the pad | 1.766 to 2.193 V | 1.766 to 2.193 V |
| Dominant spectral line of V1 | 167 kHz | 165 kHz |
| Supply current, mean | 284 µA | 284 µA |

The V1 amplitude is the same in the first and the second half of the window (schematic 0.4297
and 0.4297 Vpp, extracted 0.4297 and 0.4296 Vpp), so the orbit does not grow or decay. The bias
point with `rst_n` low (operating point, `sim/runs/px_op128`) is `vbn` = 0.819 V, `vcm` = 1.980 V and a supply
current of 284 µA.

### Sensitivity to initial conditions

Two runs at code 128 are identical up to 4 ms, when the trajectory is on the attractor. At 4 ms,
the second run adds 1 nA for 100 ns into V1 (a charge of 0.1 fC, or 25 µV on C1 = 4 pF). The
first run has the same current source with zero amplitude, so both runs have the same time steps
before the kick. A periodic control run at code 40 (one lobe) gets the same kick
(`sim/evidence/evidence_ev.json`, `sim/evidence/evidence_px.json`, `ev_sensitivity.png`,
`px_sensitivity.png`):

| Quantity | Schematic | Extracted, 1x2 layout |
|---|---|---|
| Difference before the kick | 0 | 0 |
| Measured change of V1 2–20 µs after the kick (median) | 6 µV | 13 µV |
| First difference of more than 100 mV in V1, after the kick | 0.153 ms | 0.079 ms |
| Largest V1 difference, 0 to 2 ms after the kick | 0.423 V | 0.424 V |
| Correlation of V1 between the runs, 1 to 2 ms after the kick | −0.10 | 0.15 |
| Control, code 40: largest V1 difference after the kick | 0.02 mV | 0.11 mV |
| Control, code 40: correlation, 1 to 2 ms after the kick | 1.000 | 1.000 |

At code 128, the kick grows to the full V1 swing in about 0.1–0.2 ms (0.157 ms in a repeat run of
the extracted netlist in the independent review), and the two runs are then uncorrelated. At
code 40 the kick does not grow, and the runs stay together.

### Code sweep, typical 27 °C

Schematic netlist, codes 0 to 248 in steps of 8, 20 ms runs (`sim/evidence/sweep_typical_27.md`,
`sim/evidence/sweep_typical_27.png`, `sim/evidence/sweep_typical_27.json`):

```
code   0                               248
       ....pppppDDDDDDDDDDDDDDDDDLLLLLL
```

| Codes | Behavior |
|---|---|
| 0..24 | Fixed point |
| 32..64 | Periodic, one lobe |
| 72..200 | Double scroll (all 17 codes in the step-8 sweep) |
| 208..248 | Large cycle |

The sweep has a step of 8 codes. Narrow periodic windows between the sampled codes are possible.
The double-scroll runs have V1 0.31–0.54 Vpp and a supply current of 280–289 µA.

### Corners on the extracted netlist

The extracted netlist of the 1x2 layout was simulated at the corners typical, ff, ss, fs and sf,
at −40, 27 and 85 °C, for codes 112, 128, 144, 152 and 176 (75 runs). All runs use gear
integration and a largest time step of 20 ns. The classes come from the kept waveforms, classified
again with `scripts/chua_classify.py` (`scripts/reclassify_kept.py`), and the table is written by
`scripts/report_sweep.py` (`sim/evidence/corners_pex.md`, `sim/evidence/corners_pex.png`,
`sim/evidence/corners_pex.json`). `scripts/run_all.sh corners` runs the same grid
(`scripts/pex_sims.sh corners`, codes in `CODES`) and then applies the run-length rule.

**Run lengths.** Each run is 10 ms long, except two runs that were extended to 20 ms: ss −40 °C
and typical 85 °C, both at code 176. The class comes from the last two thirds of each run (3.3–10 ms
or 6.7–20 ms). A chaotic transient that collapses onto a periodic orbit after the end of a 10 ms run
is not detected.

Classes (`D` double scroll, `w` periodic window, `p` periodic in one lobe, `*` run of 20 ms):

| Corner | T (°C) | Code 112 | Code 128 | Code 144 | Code 152 | Code 176 |
|---|---|---|---|---|---|---|
| typical | −40 | w | D | D | D | D |
| typical | 27 | D | D | D | D | D |
| typical | 85 | D | D | D | D | w* |
| ff | −40 | D | D | D | D | D |
| ff | 27 | D | D | D | w | D |
| ff | 85 | D | D | D | D | D |
| ss | −40 | D | w | D | D | p* |
| ss | 27 | D | D | D | D | D |
| ss | 85 | D | D | D | D | w |
| fs | −40 | D | D | D | D | D |
| fs | 27 | D | D | w | D | D |
| fs | 85 | D | D | D | D | D |
| sf | −40 | D | D | D | D | D |
| sf | 27 | w | D | D | D | D |
| sf | 85 | D | D | w | D | D |

- The 1x2 layout is chaotic in 66 of 75 runs. All 66 chaotic runs are a double scroll.
- The 9 other runs are periodic. Eight are periodic windows with a period of 2 to 14 maxima.
  The ninth, ss −40 °C at code 176, is a one-lobe orbit with a period of 3 maxima (V1 0.117 Vpp in
  the 20 ms run). In the 10 ms run, it is a double scroll until about 6.7 ms and then collapses
  onto this orbit. No run reaches the large cycle, stops, or goes to a fixed point.
- The 20 ms run at typical 85 °C, code 176 confirms the periodic window of period 2 of the 10 ms
  run. The independent review got a double scroll in a 10 ms run at this point, with the same
  netlist in a different element order. This point is at the edge of a window, and a very small
  numerical change moves it.
- Code 128 is a double scroll in 14 of 15 corners. ss −40 °C is a periodic window with a period of
  14 maxima (V1 0.269 Vpp).
- Code 176 is chaotic in 12 of 15 corners. None of the five codes is chaotic in all 15 corners.

The periodic windows are narrow features of the bifurcation structure, and small changes of the
wiring capacitance move them from one sampled point to another. Local mismatch moves the window
structure much more (see [Local mismatch](#local-mismatch)), so the code must be swept on each
chip in any case. The extracted corners of the 2x2 layout of the same circuit are in the tag
`legacy-2x2-r1`.

Code 128 over the 15 corners, 1x2 layout (`sim/evidence/corners_pex.json`):

| Quantity | Range | Low end | High end |
|---|---|---|---|
| Dominant spectral line of V1 | 130–223 kHz | ss 85 °C | ff −40 °C |
| V1 | 0.27–0.62 Vpp | ss −40 °C | ff 85 °C |
| Supply current, mean | 211–388 µA | ss −40 °C | ff 85 °C |

The extracted-netlist runs use one speed-up. Identical parallel MOSFETs (same nets, model, W and
L) are merged into one instance with m = N. This reduces 812 MOSFETs to 157 instances. On the 1x2
layout at code 40, typical 27 °C, the merged and the full netlist give the same periodic orbit
(V1 0.2886 Vpp), and the waveforms differ by at most 0.0002 mV over 1 ms, with gear integration and
a largest time step of 20 ns (`sim/evidence/pex_merge_equivalence.txt`).

### Local mismatch

The PDK mismatch model (`sw_stat_mismatch = 1`) was used on the schematic netlist. Each device
with m = N is one instance with `par = N`, so it gets the mismatch of N separate unit devices.
Each *seed* (one random-number seed, one simulated chip) was simulated at codes 128, 152 and 176
with the run-length rule. If a seed was not chaotic at one of these codes, it was also simulated
at codes 96 to 240 in steps of 16, with the same rule (`sim/evidence/mismatch.md`,
`sim/evidence/mismatch_stage1.md`, `sim/evidence/mismatch_trim.md`). The mismatch evidence is
these 16 simulated chips.

| Corner | Code 128 | Code 152 | Code 176 |
|---|---|---|---|
| Typical 27 °C, seeds 1–8 | Chaotic for 8 of 8 | Chaotic for 8 of 8 | Chaotic for 6 of 8. Seeds 2 and 4: large cycle |
| ss −40 °C, seeds 11–18 | Chaotic for 6 of 8. Seeds 13 and 16: periodic window | Chaotic for 6 of 8. Seeds 12 and 14: periodic window | Chaotic for 6 of 8. Seeds 14 and 16: large cycle |

Trim sweep of the six seeds with a non-chaotic code (`w` periodic window, `p` periodic, `s`
single scroll, `D` double scroll, `L` large cycle):

| Corner | Seed | Codes 96, 112, ..., 240 | Chaotic codes |
|---|---|---|---|
| Typical 27 °C | 2 | `DDDDDLLLLL` | 96..160 |
| Typical 27 °C | 4 | `DDDDDLLLLL` | 96..160 |
| ss −40 °C | 12 | `swDDDDLLLL` | 96, 128..176 |
| ss −40 °C | 13 | `pDwDDDwLLL` | 112, 144..176 |
| ss −40 °C | 14 | `DDDDDLLLLL` | 96..160 |
| ss −40 °C | 16 | `DDwwDLLLLL` | 96, 112, 160 |

All nine periodic-window cells in these tables are 20 ms runs, and each repeats exactly to the end
of the run, with a period of 2 to 11 V1 maxima.

Every seed has chaotic codes. No single code is chaotic for all 16 seeds. On the nominal
schematic at typical 27 °C, the large cycle starts at code 208. For seeds 2 and 4, it starts at
code 176 or lower, so mismatch moves the upper end of the window by at least 32 codes. At ss
−40 °C, mismatch also puts periodic windows inside the double-scroll range (seeds 13 and 16).

**Sweep the code on each chip.** Start at code 128 and change the code in steps of 8 between
about 96 and 176. These results do not support the claim that one fixed code is chaotic on
every chip.

### Code changes and glitches

The DAC has no latch, so a code change on `ui_in` takes effect at once. These runs change the code
at 2.5 ms while the circuit is on the double scroll (typical 27 °C, `sim/evidence/evidence_ev.json`,
`sim/evidence/evidence_px.json`, `ev_code_change.png`, `ev_code_glitch.png`, `px_code_change.png`,
`px_code_glitch.png`):

| Change | After the change, schematic | After the change, extracted 1x2 |
|---|---|---|
| 128 to 160 | Double scroll, V1 0.372 Vpp | Double scroll, V1 0.372 Vpp |
| 128 to 100 | Double scroll, V1 0.488 Vpp | Double scroll, V1 0.488 Vpp |
| 127 to 128 through code 0 for 1 µs (all bits low during a multi-bit change) | Double scroll, V1 0.430 Vpp | Double scroll, V1 0.430 Vpp |
| 128 to 127 through code 255 for 1 µs | Double scroll, V1 0.431 Vpp | Double scroll, V1 0.431 Vpp |
| 127 to 128 through code 0 for 50 ns | Double scroll, V1 0.430 Vpp | Double scroll, V1 0.430 Vpp |
| Bit 0 toggles at 1 MHz (128 and 129) from 2.5 ms | Double scroll, V1 0.429 Vpp | Double scroll, V1 0.429 Vpp |

No run reaches the large cycle. In the 2 µs after a glitch edge, V1 changes by 56–166 mV
(schematic) and 56–173 mV (extracted). Before the change, V1 changes by up to 215–251 mV
(schematic) and 236–244 mV (extracted) in 2 µs during normal operation. A glitch therefore moves
the trajectory, but it does not kick it out of the double scroll.

### Startup

Code 128, typical 27 °C unless a corner is given (`sim/evidence/evidence_ev.json`,
`sim/evidence/evidence_px.json`, `ev_startup.png`, `px_startup.png`):

| Run | Schematic | Extracted 1x2 | Peak supply current, extracted 1x2 |
|---|---|---|---|
| Supply ramp of 10 µs, `rst_n` low until 30 µs | Double scroll | Double scroll | 0.340 mA |
| Supply ramp of 1 ms, `rst_n` low until 1.2 ms | Double scroll | Double scroll | 0.340 mA |
| No reset, typical 27 °C | Large cycle, V1 1.49 Vpp | Large cycle, V1 1.49 Vpp | 0.328 mA |
| No reset, ss −40 °C | Large cycle, V1 1.41 Vpp | Large cycle, V1 1.41 Vpp | 0.250 mA |
| No reset, ff 85 °C | Large cycle, V1 1.54 Vpp | Large cycle, V1 1.54 Vpp | 0.424 mA |

Without a reset pulse, the circuit can start on the large cycle. The large cycle coexists with the
double scroll. A reset pulse moves the circuit to the attractor of the current code.

### Reset

`scripts/reset_tests.py` writes `sim/reset_tests.md`, `sim/reset_hold.json` and
`sim/reset_pulse.json` (schematic netlist), and with `--netlist pex` `sim/reset_pex.md`,
`sim/reset_pex_hold.json` and `sim/reset_pex_pulse.json` (extracted netlist of the 1x2 layout).
`scripts/run_all.sh reset` copies them to `sim/evidence/`.

**Hold.** With `rst_n` held low (operating point, code 128), V1, V2 and VL are within 0.19 mV of
`vcm` at all 45 conditions: 5 corners, −40, 27 and 85 °C, and VDPWR 3.0, 3.3 and 3.6 V. This is
true for the schematic and for the extracted 1x2 netlist (largest offset 0.192 mV, V2 at ss 85 °C,
3.0 V). The previous NMOS-only clamps left an offset of 123 mV at ss −40 °C, 3.3 V, and 195 mV at
ss 85 °C, 3.0 V.

**Pulse width, schematic.** Each run starts without a reset, so the circuit is on the large cycle.
At 2 ms, `rst_n` goes low for 0.5 to 20 µs. The test covers the 15 corners at 3.3 V, and typical
27 °C, ss −40 °C, ss 85 °C and ff −40 °C at 3.0 V and 3.6 V (23 conditions). The *residual* is
the largest distance of V1, V2 or VL from the settled `vcm` at the end of the pulse. The settled
`vcm` is the operating-point value with `rst_n` low at the same corner, temperature and supply.
`vcm` itself is still disturbed at the end of the pulse: against the instantaneous `vcm`, the
residual at 20 µs is at most 0.33 mV.

| Pulse width | Result |
|---|---|
| 2 µs | Not sufficient: typical 27 °C stays on the large cycle |
| 5 µs | Not sufficient at 9 of 23 conditions |
| 10 µs | The circuit leaves the large cycle at all 23 conditions. The residual is up to 19.8 mV |
| 20 µs | The circuit leaves the large cycle at all 23 conditions. The residual is at most 1.17 mV (ss −40 °C, 3.0 V) |

At ss −40 °C, 3.3 V, the schematic netlist goes to a periodic window at code 128 after the 10 µs
and 20 µs pulses.

**Pulse width, extracted 1x2.** The same test at three of the slowest conditions of the schematic
test, and at typical 27 °C, 3.3 V:

| Condition | 5 µs | 10 µs | 20 µs |
|---|---|---|---|
| ss −40 °C, 3.0 V | 31.9 mV, stays on the large cycle | 7.2 mV, single scroll | 0.33 mV, single scroll |
| ss 85 °C, 3.0 V | 49.3 mV, double scroll | 9.9 mV, double scroll | 0.33 mV, double scroll |
| sf −40 °C, 3.0 V | 58.9 mV, stays on the large cycle | 10.4 mV, double scroll | 0.33 mV, double scroll |
| typical 27 °C, 3.3 V | 81.6 mV, stays on the large cycle | 13.2 mV, double scroll | 0.32 mV, double scroll |

The class after the release is taken from 3.0 ms to 4.5 ms (`scripts/reset_tests.py
pulse-analyze --netlist pex` classifies the kept runs again). At ss −40 °C, 3.0 V, V1 stays from
−121 mV to +31 mV around `vcm` after the 10 µs and 20 µs pulses. It never passes −40 mV and +40 mV in turn, so these runs are a single scroll, not a
double scroll.

Hold `rst_n` low for at least 20 µs. After the pulse, the circuit goes to an attractor of the
current code. At some corners this attractor is a periodic orbit or a single scroll (see
[Corners on the extracted netlist](#corners-on-the-extracted-netlist)).

### Output load

See [Output load limits](#output-load-limits).

## Limitations and open items

1. **The chaotic window differs from chip to chip.** Local mismatch moves the upper end of the
   window by at least 32 codes, and it can put a periodic window on code 128. Sweep the code on
   each chip (see [Local mismatch](#local-mismatch)).
2. **HRES marker.** magic 8.3 writes no HRES (GDS 62/0) shapes for the ppolyf_u_1k resistors.
   `scripts/layout/add_hres.py` adds the marker to the GDS after magic writes it. The `.mag` files
   do not have it. This is the only difference in the GDS against `.mag` XOR.
3. **The large cycle coexists with the double scroll.** Without a reset, the circuit can start on
   the large cycle. Pulse `rst_n` low for at least 20 µs to leave it.
4. **The extracted netlist has capacitance only.** It has no wire resistance. The wires carry
   only small signal currents, so the resistance is expected to have a small effect, but this is
   not simulated.
5. **Mismatch on the schematic netlist only.** The mismatch runs use the schematic netlist,
   without the extracted capacitance.
6. **Step of 8 codes.** The schematic sweep samples every eighth code. The 1x2 corner runs cover
   only codes 112, 128, 144, 152 and 176. Narrow periodic windows between the sampled codes are not
   excluded.
7. **Merged netlist.** The extracted-netlist runs use the merged extracted netlist (identical
   parallel MOSFETs as one instance with m = N), with gear integration and a largest time step of
   20 ns. The merge was checked at one code, as given in
   [Corners on the extracted netlist](#corners-on-the-extracted-netlist).
8. **No dedicated supply decoupling.** See [Decoupling](#decoupling).
9. **Corner run length.** The corner classification uses 10 ms runs, except ss −40 °C and typical
   85 °C at code 176 (20 ms). A run that collapses onto a periodic orbit after 10 ms is reported
   as chaotic. The reset pulse runs are classified over only 1.5 ms after the release.
10. **Time step.** The largest time step of 20 ns (gear) was checked against 5 ns on the extracted
    netlist of the 2x2 layout (tag `legacy-2x2-r1`). The check (`scripts/pex_sims.sh conv`) was
    not run again on the 1x2 layout.

## Layout

The layout is generated by Python (`scripts/layout/build_top.py`, `lay.py`, `blocks.py`). It
emits a magic Tcl script that starts from the TT 1x2 analog DEF template
(`tt/tech/gf180mcuD/def/analog/tt_analog_1x2.def`). The pin positions of this template are the
same as in the 2x2 template. The script `scripts/layout/build.sh` then:

1. Runs magic to write `mag/`, `gds/` and `lef/`.
2. Runs magic DRC (`drc(full)`).
3. Adds the HRES marker (see [Limitations](#limitations-and-open-items), item 2).

The circuit is the same as in the 2x2 version (the 2x2 signoff is commit 20b6483). Only the
placement and the routing changed. The capacitors keep their full size.

### Modular generator

Each block is one function in `build_top.py`, with its own local wiring. The function takes its
origin from the `FLOORPLAN` table and returns its connection points:

| Block | Function | Contents |
|---|---|---|
| Digital row | `digital_row` | Output ties, DAC inverters, the `rst_n` inverter and the current-steering switches |
| DAC | `dac_block` | DAC unit array (383 units in 12 rows), the MND row (16 units, bottom row of the array) and the PMOS mirror MPD/MPO |
| Bias | `bias_block` | 11 horizontal ppolyf_u_1k resistors (bias and `vcm` divider) and the MREF unit array (40 units) |
| Output buffers | `buffers_block` | XB0..2 inside a p+ ring and an n-well ring |
| Capacitor array | `cap_array` | C2, C1, CL and CVCM rows, right-aligned |
| Gyrator | `ota_stack` | XGL and XGA (OTA column 1) |
| Reset clamps | `reset_clamps` | Three transmission gates and the `rstb` inverter |
| R pair | `ota_stack` | XR2 and XR1 (OTA column 2, lower half) |
| Chua diode | `ota_stack` | XDB and XDA (OTA column 2, upper half) |

A *core router* joins the blocks through vertical metal3 trunk channels and short metal2 bridges.
The *trunk channels* are TR (x 179.5–193.5 µm: `rst`, V1, V2, VL, `vcm`, `vbn`), TMa and TMb
(x 264–277 µm) between the two OTA columns, and TRR (x 320.5–324.5 µm) on the right. To move a
block, change its `FLOORPLAN` entry and run `scripts/run_all.sh layout`. A new block needs a new
`FLOORPLAN` entry, and new nets need new trunk positions. The generator writes the bounding box of
each block to `reports/floorplan_blocks.json`.

### Floorplan

Block bounding boxes, including the power drops of each block (`reports/free_area.txt`):

| Block | x (µm) | y (µm) | Area (µm²) |
|---|---|---|---|
| Digital row | 1.1–343.9 | 301.4–325.4 | 8213 |
| DAC with MND row and mirror | 4.1–343.9 | 231.7–318.3 | 29427 |
| Bias resistors and MREF | 1.1–166.5 | 0.8–24.0 | 3838 |
| Output buffers | 193.3–343.9 | 0.0–60.6 | 9126 |
| Capacitor array | 15.4–191.7 | 31.4–163.0 | 23191 |
| Gyrator (XGL, XGA) | 189.3–268.2 | 71.3–173.8 | 8088 |
| Reset clamps and `rstb` inverter | 179.3–260.5 | 175.1–190.2 | 1226 |
| R pair (XR2, XR1) | 270.8–331.7 | 71.3–130.6 | 3612 |
| Chua diode (XDB, XDA) | 270.8–331.7 | 132.5–182.8 | 3064 |
| Core guard ring (polygon) | 7.5–334.6 | 25.4–228.0 | 60496 inside |

The core guard ring is a polygon. It encloses the capacitor array, both OTA columns and the
clamps. Its lower-right notch (x > 200 µm, y < 62 µm) leaves the output buffers outside the ring.
The bias block sits below the ring, and the DAC sits above it.

Metal4 power stripes, 2 µm wide, from y 5 µm to y 320.4 µm:

| Stripe pair (VDPWR, VGND), left edge x (µm) | Supplies |
|---|---|
| 1.0, 4.0 | DAC unit array, MND row, MREF, bias resistors, output ties |
| 255.0, 258.6 | Capacitor ground plates, OTA column 1, reset clamps, core guard ring |
| 326.6, 329.8 | OTA column 2 |
| 338.0, 342.0 | Digital row, PMOS mirror, output buffers |

The four VDPWR stripes and the four VGND stripes are not joined in the layout. Tiny Tapeout
connects each stripe to the supply pins.

### Free area for later changes

`scripts/pv/free_area.py` measures the area inside the core guard ring that has no device and no
metal1–3 within 1 µm. A *usable pocket* is a free region that is at least 10 µm wide.

| Quantity | Area (µm²) | Part of the tile |
|---|---|---|
| Tile | 112783 | 100 % |
| Inside the core guard ring | 60496 | 53.6 % |
| Free, no device or metal1–3 within 1 µm | 27348 | 24.2 % |
| Free, in usable pockets | 22022 | 19.5 % |
| Free of devices, in pockets of at least 10 µm (metal1–3 can cross) | 33086 | 29.3 % |

The three largest usable pockets are 13282 µm² (x 15–184 µm, y 111–226 µm, above the capacitor
array), 3989 µm² (x 181–274 µm, y 178–226 µm, above OTA column 1) and 2419 µm² (x 276–333 µm,
y 184–226 µm, above OTA column 2). This area is for later stability changes, for example an outer
bounding segment of the Chua diode, a constant-gm bias, larger mirror and reference devices, or a
trim DAC on `uio_in`.

### Unit devices and LVS

Each unit array has p-tap columns between its slots, so every unit is within about 18 µm of a
substrate tap. The netlist and the layout are device-for-device identical: 823 devices in each,
with the same count for every (model, W, L) (`reports/devcheck.txt`).

Netgen merges parallel devices before it compares, and by default it adds their widths. A W8
finger would then match 8 W1 units. The LVS setup `scripts/lvs/netgen_strict.tcl` makes the MOS
width a critical property, so devices of different widths are not merged. The flow proves that
this check works. It runs a negative test with a reference netlist in which MREF is 4 x W10/L8 (an
old layout). The default gf180mcuD setup accepts that netlist. The strict setup reports a property
error, and the device count check fails (`reports/lvs_summary.txt`).

### Substrate taps and guard rings

Measured on the GDS by `scripts/pv/taps.py` and `scripts/pv/conn2.py`
(`reports/taps.txt`, `reports/supply_connectivity.txt`):

- Every NCOMP (n+ diffusion outside n-well) is within 20 µm of a p-tap, and every PCOMP (p+
  diffusion in n-well) is within 20 µm of an n-tap.
- Each MOS capacitor row has a p-tap strip under its full length.
- A closed p+ ring surrounds the analog core (capacitors, both OTA columns, clamps). It is tied to
  the VGND stripe at x = 258.6 µm.
- The three pad-connected output buffers sit inside a closed p+ ring (VGND) and an outer closed
  n-well ring (VDPWR).
- All 55 p-tap islands and 24 n-tap islands connect through metal to a power stripe.
- The capacitor ground plates connect only to the VGND stripe at x = 258.6 µm.

There is no deep n-well.

### Digital/analog separation

- The digital signals (`ui_in`, `bn_i`) stay in the digital row (y > 301 µm). The nearest core
  capacitor or OTA is more than 100 µm away.
- The DAC output reaches the core as the analog current `vbr`. It enters the core on metal2 at
  y = 229 µm, then runs down the TMb trunk.
- The only digital-level net that enters the core is `rst`. It is static during operation. Its
  metal3 trunk is at x = 179.5 µm, 6 µm from the V1 trunk at x = 185.5 µm. It is not next to the
  V1 or V2 trunks of TMb or TRR. The `rstb` inverter is local to the clamps.
- On metal2, `rst` runs beside `vbr` (the DAC bias of the R-OTAs) for 68.6 µm at a spacing of less
  than 1 µm. The coupling capacitance is 3.21 fF. This is harmless, because `rst` is static while
  the oscillator runs.
- The digital row and the output buffers use the stripes at x = 338 and 342 µm. The capacitor
  ground plates, the OTA columns and the clamps use only the stripes at x = 255–259.6 µm and
  326.6–331.8 µm.

### Decoupling

There is no dedicated supply decoupling capacitor. `vcm` has CVCM = 2 pF, and the large C1, C2
and CL sit between the core nodes and the analog VGND. The digital row draws current only when
`ui_in` or `rst_n` changes, because the DAC is static.

## Signoff and verification commands

| Check | Command | Result | Report |
|---|---|---|---|
| Magic DRC | `scripts/run_all.sh layout` | `magic DRC (drc(full)) total: 0` | `reports/magic_drc.txt` |
| LVS from the GDS | `scripts/run_all.sh lvs` | `Final result: Circuits match uniquely.`, no property errors with the strict width setup, nfet 769, pfet 43, ppolyf_u_1k 11 on each side | `reports/lvs_report.txt`, `reports/lvs_summary.txt` |
| Device size check | (part of `lvs`) | `DEVCHECK PASS: identical device sizes and counts` (823 devices) | `reports/devcheck.txt` |
| LVS negative test 1 | (part of `lvs`) | Size error (MREF drawn as 4 x W10/L8) rejected by `devcheck.py`: `DEVCHECK FAIL` | `reports/lvs_negative_test_report.txt`, `reports/lvs_summary.txt` |
| LVS negative test 2 | (part of `lvs`) | Two swapped nets (XR1 tail bias on `ua[3]`, XDB tail bias on `vbr`) rejected by netgen: netlists do not match | `reports/lvs_negative_test2_report.txt`, `reports/lvs_summary.txt` |
| Classifier self-test | `scripts/sim_chua.py selftest` | 6 of 6 fixtures classified as expected | `sim/fixtures/expected.json` |
| GDS vs .mag XOR | `scripts/run_all.sh pv` | `XOR PASS: only the intended 62/0 HRES shapes differ` | `reports/xor_gds_vs_mag.txt` |
| Tap distance | (part of `pv`) | `NCOMP->ptap all within 20 um`, `PCOMP->ntap all within 20 um` | `reports/taps.txt` |
| Tap connectivity | (part of `pv`) | 0 tap islands without a metal path to a stripe | `reports/supply_connectivity.txt` |
| Free area and block boxes | (part of `pv`) | 22022 µm² in usable pockets inside the core guard ring (19.5 % of the tile) | `reports/free_area.txt`, `reports/floorplan_blocks.json` |
| KLayout gf180mcu DRC | `scripts/run_all.sh precheck` | 0 violations | `reports/precheck/drc_gf180mcuD.xml` |
| Antenna | (part of `precheck`) | 0 violations | `reports/precheck/drc_antenna.xml` |
| TT precheck | `scripts/run_all.sh precheck` | All 13 checks pass | `reports/precheck/results.md` |

The precheck runs in a copy of `tools/build/tt-chua-gf/tt/precheck` in `build/precheck`, so the
shared tree is not touched. The KLayout DRC uses `gf180mcu.drc`, variant gf180mcuD, with
`all,-density,-antenna`. Density is excluded by the precheck itself, because TT adds fill after
the precheck.

## Flow and files

`scripts/run_all.sh [all|netlist|layout|lvs|pv|precheck|sims|reset|mismatch|pex|corners|conv] [--netlist sch|pex]`
runs everything. `--netlist` selects the netlist of the `sims` and `reset` steps; without it, `all`
runs both. The steps `pex`, `corners` and `conv` use the extracted netlist. The flow uses only the
open-source tools behind `tools/env.sh` (`an`: ngspice, magic, netgen, KLayout; `pc`: TT precheck).
Every flow script reads the toolchain location from `TOOLS_ROOT` (default `../tools`, the umbrella
repository). A bare clone can run the classifier self-test, read the evidence and build the
documents; the simulations and the physical checks need the toolchain.

| Path | Content |
|---|---|
| `scripts/gen_netlist.py` | Sizes and the netlist `netlist/tt_um_chua_analog_gf180.spice` (simulation and LVS reference) |
| `scripts/sim_chua.py` | ngspice runner (`run`, `sweep`, `corners`, `mismatch`, `selftest`; `--op`, `--rstpwl`, `--mm-seed`, `--load`, `--uisrc`, `--code2/--tswitch`, `--kick/--tkick`, `--method`, `--no-reset`, `--netlist`) |
| `scripts/chua_classify.py` | Behavior classifier (no simulator code), used by `sim_chua.py`, `reset_tests.py` and `reclassify_kept.py` |
| `sim/fixtures/`, `scripts/make_fixture.py` | Classifier fixtures with their expected classes, and the script that exports a kept run as a fixture |
| `scripts/evidence_sims.sh`, `scripts/plot_evidence.py` | Evidence runs (`--netlist sch|pex`) and plots |
| `scripts/pex_sims.sh` | Extracted-netlist runs: evidence, corners, merge equivalence, time-step convergence |
| `scripts/rerun_20ms.py`, `scripts/reclassify_kept.py` | Run-length rule (20 ms reruns), and classification of kept runs without a new simulation |
| `scripts/reset_tests.py`, `scripts/mismatch_sims.sh`, `scripts/report_mismatch.py`, `scripts/report_sweep.py`, `scripts/report_convergence.py` | Reset tests, mismatch runs, sweep, corner and convergence tables |
| `sim/stim/` | `ui_in` stimulus files for the glitch and chatter runs |
| `scripts/behav_model.py` | Python behavioral model used for the architecture decisions |
| `scripts/layout/{build_top,lay,blocks}.py`, `build.sh`, `add_hres.py`, `render.py` | Layout generator |
| `scripts/lvs/run_lvs.sh`, `netgen_strict.tcl`, `devcheck.py`, `fix_pex_ports.py`, `merge_parallel.py` | LVS from the GDS, device check, both negative tests, PEX netlists. Both magic extractions use `ext2spice scale off` |
| `scripts/pv/run_pv.sh`, `xor.py`, `taps.py`, `conn2.py`, `free_area.py` | XOR, tap distance and tap connectivity checks, free area inside the core guard ring |
| `gds/`, `lef/`, `mag/` | Layout deliverables |
| `netlist/tt_um_chua_analog_gf180_pex.spice` | Extracted netlist (magic, C to substrate and coupling C) |
| `netlist/tt_um_chua_analog_gf180_pex_sim.spice` | The same with identical parallel MOSFETs merged into m = N (used for the post-layout simulations) |
| `src/project.v` (also copied to `gds/tt_um_chua_analog_gf180.v` for the precheck) | Blackbox |
| `info.yaml`, `docs/info.md` | TT metadata and datasheet |
| `reports/` | DRC, LVS, XOR, tap and precheck reports |
| `sim/evidence/` | Curated tables (JSON and Markdown), plots and nominal waveforms. The working copies in `sim/` and the raw runs in `sim/runs/` are git-ignored |

`.github/workflows/gds.yaml` uses the TT GDS action tag `ttgf26c`. No `ttgf26e` tag existed when
this design was finished. Change the tag when TT publishes one for the GF26e shuttle.


## Glossary of terms

| Term | Definition | First use |
|---|---|---|
| Core router | The part of `build_top.py` that joins the blocks through the trunk channels and short metal2 bridges | [Modular generator](#modular-generator) |
| DAC | Digital-to-analog converter. Here, a current-steering DAC: binary-weighted current sources, each switched by one `ui_in` bit | [Introduction](#tt_um_chua_analog_gf180-analog-chua-oscillator-with-a-static-8-bit-dac-tuned-r-gf180mcu) |
| Double scroll | The chaotic Chua attractor with two lobes. V1 spirals around one side of `vcm` and switches to the other side at irregular times | [Behavior classes](#behavior-classes) |
| Extracted netlist | The netlist that magic extracts from the GDS, with the capacitance to the substrate and the coupling capacitance. Also called the PEX netlist | [Simulation results](#simulation-results) |
| gm | Transconductance: the change of the output current of an OTA for a change of its differential input voltage | [Sizing table](#sizing-table-from-scriptsgen_netlistpy) |
| Large cycle | The rail-limited two-lobe limit cycle of about 1.4–1.5 Vpp on V1. It coexists with the double scroll | [Behavior classes](#behavior-classes) |
| Lobe switch | A passage of V1 from more than 40 mV above `vcm` to more than 40 mV below it, or the reverse | [Behavior classes](#behavior-classes) |
| LVS | Layout versus schematic: a comparison of the netlist extracted from the layout with the reference netlist | [Status summary](#status-summary) |
| OTA | Operational transconductance amplifier: an amplifier with a differential voltage input and a current output | [Introduction](#tt_um_chua_analog_gf180-analog-chua-oscillator-with-a-static-8-bit-dac-tuned-r-gf180mcu) |
| Periodic window | A periodic orbit that switches lobes: the sequence of V1 maxima repeats at the end of the run. It is not chaotic | [Behavior classes](#behavior-classes) |
| PEX | Parasitic extraction. See extracted netlist | [Flow and files](#flow-and-files) |
| Residual | After a reset pulse, the largest distance of V1, V2 or VL from the settled `vcm` at the end of the pulse | [Reset](#reset) |
| Schematic netlist | The reference netlist `netlist/tt_um_chua_analog_gf180.spice`, written by `scripts/gen_netlist.py`, without layout parasitics | [Simulation results](#simulation-results) |
| Seed | The random-number seed of one mismatch run. Each seed is one simulated chip | [Local mismatch](#local-mismatch) |
| Single scroll | A chaotic attractor on one side of `vcm` only, with no lobe switches | [Behavior classes](#behavior-classes) |
| Transmission gate | An NMOS and a PMOS transistor in parallel, with complementary gate signals. It conducts at any voltage between the rails | [Architecture](#architecture) |
| Trunk channel | A group of vertical metal3 wires (TR, TMa, TMb, TRR) that carry the core nets between the blocks | [Modular generator](#modular-generator) |
| Unit device | An NMOS of W1/L8. Every current source except the buffer tails is an array of separate unit devices | [Architecture](#architecture) |
| Usable pocket | A free region inside the core guard ring, at least 10 µm wide, with no device and no metal1–3 within 1 µm | [Free area for later changes](#free-area-for-later-changes) |
| `vcm` | The on-chip common-mode voltage, 0.6 × VDPWR. All core voltages are referred to it | [Architecture](#architecture) |
| XOR | A layer-by-layer geometric difference of two layouts | [Status summary](#status-summary) |
