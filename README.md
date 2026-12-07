# tt_um_chua_analog_gf180: analog Chua oscillator with a static 8-bit DAC-tuned R (GF180MCU)

<!-- techlint: ste flavored -->

This project puts a transistor-level Chua circuit on chip in gf180mcuD. It uses gm-C operational
transconductance amplifiers (OTAs) and MOS capacitors. An asynchronous 8-bit current-steering
DAC, driven by `ui_in[7:0]`, sets the coupling conductance G = 1/R. Terms and abbreviations are
defined at first use and listed in the [Glossary of terms](#glossary-of-terms).

- **Tile:** 1x2 (346.64 x 325.36 µm). On branch `stability` the layout holds the stability core (frozen `CFG` in `scripts/gen_netlist.py`). The legacy circuit, the same as in the signed-off 2x2 design (commit 20b6483), is tag `legacy-1x2-r1`.
- **Analog pins:** 4.
- **Supply:** VDPWR (3.3 V) only.
- **Supply current:** 284 µA at typical 27 °C, code 128 (schematic and extracted netlist). 211–388 µA at code 128 over 15 corners (extracted netlist of the 1x2 layout).

**No clock is required; the DAC is static.** `clk` and `ena` are not connected.

**The chaotic code window differs from chip to chip.** Local mismatch moves it by several codes
(see [Local mismatch](#local-mismatch)). On each chip, sweep the code to find the double scroll.

![layout](docs/layout.png)

## Status summary

**Branch `stability`: schematic signoff of a redesigned core.** A V2 current limiter removes the
large cycle, and every G3 check passes on the schematic with back-annotated node capacitances,
except the time-step check (7 of 8 cases). See
[Stability redesign](#stability-redesign-schematic-branch-stability).

**Branch `stability`: layout of the stability core (roadmap step G4b).** The 1x2 layout now holds
the stability core, with the V2 limiter. It passes magic DRC, LVS (993 of 993 devices), the
matching check and the Tiny Tapeout precheck. The rows "Magic DRC", "KLayout DRC", "LVS",
"GDS against `.mag` XOR" and "Free area" in the table below are for this layout. The simulation
rows below ("Nominal" to "Output load") are still the evidence of the legacy core and of the
extracted legacy layout (tag `legacy-1x2-r1`). The simulations of the extracted stability layout
are roadmap step G5.

**Legacy core (tag `legacy-1x2-r1`): physical signoff (1x2).** The legacy layout passed DRC, LVS
and the Tiny Tapeout precheck. Its circuit is the core of the signed-off 2x2 design without
changes. Known limits of the legacy core:

- A large rail cycle coexists with the double scroll. Pulse `rst_n` low for at least 20 µs after
  power-up.
- Code 128 is a periodic window at ss −40 °C on the extracted 1x2 netlist.
- The mismatch evidence is at schematic level only, with 16 simulated dice (8 seeds at typical
  27 °C and 8 at ss −40 °C).
- The corner grid on the extracted netlist has five codes (112, 128, 144, 152, 176), and the
  sweeps have a step of 8 codes (see [Corners on the extracted netlist](#corners-on-the-extracted-netlist)).

Every value in this README comes from a log or a report in this folder. The section that gives
each value names its source.

| Item | Result | Source |
|---|---|---|
| Magic DRC | 0 errors | `reports/magic_drc.txt` |
| KLayout DRC, antenna, TT precheck | 0 violations, 0 violations, 13 of 13 checks pass | `reports/precheck/` |
| LVS from the GDS | Circuits match uniquely. Every device size and count is identical (993 devices). Negative test 1 (size error) is rejected by `devcheck.py`, negative test 2 (two swapped nets) by netgen | `reports/lvs_summary.txt`, `reports/devcheck.txt` |
| Classifier self-test | 7 of 7 fixtures get the expected class | `sim/fixtures/expected.json` |
| GDS against `.mag` XOR | Only the HRES marker (GDS layer 62/0) differs | `reports/xor_gds_vs_mag.txt` |
| Nominal, code 128, typical 27 °C | Double scroll. V1 0.430 Vpp, 284 µA (schematic and extracted 1x2). Dominant line 167 kHz (schematic) and 165 kHz (extracted 1x2) | `sim/evidence/evidence_ev.json`, `sim/evidence/evidence_px.json` |
| Sensitivity, extracted 1x2 | A kick of 1 nA for 100 ns (13 µV measured on V1) at 4 ms gives a 100 mV difference about 0.08 ms after the kick at code 128 (schematic: about 0.15 ms). The same kick at code 40 (periodic) gives at most 0.11 mV | `sim/evidence/evidence_px.json` |
| Corners, extracted 1x2, codes 112–176, no mismatch | Chaotic in 66 of 75 runs (gear 20 ns), all double scroll. The others are 8 periodic windows and 1 one-lobe orbit of period 3 (ss −40 °C, code 176). Four of these nine are a double scroll with a 5 ns step (70 of 75 chaotic); `sim/evidence/corners_pex_step5.md`. Code 128: double scroll in 14 of 15 corners, 130–222 kHz, V1 0.27–0.61 Vpp, 211–388 µA. All 75 runs are 20 ms long | `sim/evidence/corners_pex.md`, `sim/evidence/corners_pex.json` |
| Local mismatch, code 128 | Chaotic for 8 of 8 seeds at typical 27 °C and for 6 of 8 seeds at ss −40 °C. Every seed has chaotic codes. None of the three codes run on all 16 seeds (128, 152, 176) is chaotic for all of them; code 160 is chaotic for the six seeds of the trim sweep and was not run on the other ten | `sim/evidence/mismatch.md` |
| Reset hold | V1, V2 and VL are within 0.19 mV of `vcm` (45 conditions, schematic and extracted 1x2) | `sim/evidence/reset_tests.md`, `sim/evidence/reset_pex.md` |
| Reset pulse width | Hold `rst_n` low for at least 20 µs. Schematic, 23 conditions: residual at most 1.17 mV after 20 µs. Extracted 1x2 at ss −40 °C, ss 85 °C and sf −40 °C, 3.0 V, and typical 27 °C: residual at most 0.33 mV after 20 µs. Every run leaves the large cycle. After the release, ss −40 °C, 3.0 V is a single scroll on the extracted netlist | `sim/evidence/reset_tests.md`, `sim/evidence/reset_pex.md` |
| Output load, extracted 1x2 | Gain to the pad 0.993 (V1) and 0.990 (V2) with a 10× probe | `sim/evidence/evidence_px.json` |
| Matching check | 0 violations in 150 checks (unit sizes, orientation, dummies, arrangement, end balance) | `reports/match_check.txt` |
| Free area | 10623 µm² in usable pockets inside the core guard ring, 9.4 % of the tile | `reports/free_area.txt` |

**Code 128 is not chaotic on every chip.** In simulation with local mismatch, 2 of 8 seeds at ss
−40 °C are on a periodic window at code 128. On the extracted 1x2 netlist without mismatch, code
128 is a periodic window at ss −40 °C. Sweep the code on each chip.

## Stability redesign (schematic, branch `stability`)

This section describes the changes to the schematic that make the double scroll the only
attractor found at the nominal codes. The [Layout](#layout) section describes the layout of this
core (roadmap step G4b). The simulation sections after this one still describe the legacy circuit
and its extracted layout.

The configuration is frozen in `scripts/gen_netlist.py` (`CFG`). The simulation netlist
`netlist/tt_um_chua_analog_gf180_cpar.spice` adds lumped node capacitances taken from the
extracted netlist of the 1x2 layout (`CFG["parasitics"]`: v1 94.4 fF, v2 473.7 fF, vl 73.6 fF,
vcm 78.3 fF, vbr 197.3 fF to ground, and the coupling capacitances between these nodes). The LVS
reference netlist does not contain them. The evidence is in `sim/evidence/stability/`
(`report.md`, `acceptance.json`), made by `scripts/stability_sims.sh` and
`scripts/report_stability.py`.

The wiring capacitances of the stability layout (`scripts/pv/node_caps.py`,
`reports/node_caps.txt`) compare with the assumed values as follows (fF, to ground):

| Net | Extracted | Assumed | Change | Total with coupling |
|---|---|---|---|---|
| v1 | 97.2 | 94.4 | +3.0 % | 126.8 |
| v2 | 588.6 | 473.7 | +24.3 % | 639.7 |
| vl | 62.8 | 73.6 | −14.7 % | 91.7 |
| vcm | 100.2 | 78.3 | +27.9 % | 132.6 |
| vbr | 183.9 | 197.3 | −6.8 % | 190.3 |

The largest coupling change is v2–vcm, 15.4 fF (assumed 9.3 fF). Each change is less than 1 % of
the node capacitor (C2 = 40 pF on v2, CVCM = 2 pF on `vcm`). The junction capacitances of the
MOS drains are in the device models, not in this table.

### Why the legacy circuit had a large cycle

A five-segment Chua circuit has a second attractor, the large cycle, in addition to the double
scroll. In it, V1 jumps between the two outer branches of the Chua diode characteristic, like a
hysteretic relay. The C2 and gyrator tank on V2 rings between the jumps and keeps the cycle
going. A steeper outer slope of the diode does not remove this cycle, because the relay
threshold and the tank losses do not depend on it. The cycle needs a large V2 swing (1.1 Vpp in
the legacy circuit, against 0.2 Vpp on the double scroll). A loss that acts only on large V2
swings therefore removes it and leaves the double scroll unchanged.

### V2 current limiter

The *V2 current limiter* (`lim_2`, instance `XQ2`) is a conductance from V2 to `vcm` that is
almost zero for |V2 − `vcm`| below a threshold and large above it:

- An NMOS pair (W 2.4 µm, L 16 µm) senses V2 against `vcm`. A PMOS mirror makes two copies of
  the drain current on the `vcm` side.
- One copy is compared with a sink of N + d unit devices, the other with a sink of N − d units
  (N = 10, d = 2). At rest both copies carry N units, so one sink takes all of its copy and the
  other is starved. Almost no current flows to V2.
- When V2 moves far enough to unbalance the pair by d units, one comparison changes sign. A
  diode and a mirror then return the difference to V2 with a gain of 48, against the movement.

The threshold is a fixed fraction of the overdrive voltage of the sensing pair, so it tracks
the amplitude of the double scroll across corners. Nominal thresholds: +0.071 V to +0.128 V and
−0.077 V to −0.140 V over the 15 corners (typical 27 °C: +0.101 V and −0.107 V). The
conductance at the origin is at most 163 nS (ff 85 °C), against 12.8 µS for G0. The DC Monte
Carlo (1000 dice, typical 27 °C) gives a threshold sigma of 3.9 mV (+) and 4.6 mV (−), which is
3.3 and 3.9 sigma from the largest V2 excursion of the nominal double scroll.

**Some dice reach their limiter knee on the double scroll.** On 19 of 80 mismatch dice the
largest V2 excursion of the die is above its own threshold (worst by 15.9 mV, ff 85 °C), and at
nominal ff 85 °C the V2 maximum (0.128 V) equals the threshold. 18 of these 19 dice are double scroll at
code 128, and all 80 dice have a double-scroll code within 128 ± 8. In this range the limiter
clips only the largest spirals.

Design iteration 1 changed the limiter of the first stability core (pair W 2/L 8, gain 16)
because its threshold (+0.077 V, −0.083 V at typical 27 °C) was below the V2 excursion of the
double scroll (±0.088 V). In the exploration, a higher threshold without more gain gave a period-1 two-lobe relay
orbit at −40 °C. The frozen version adds the balanced diode load (`bal`) and the sense mirror
size `pmm` [4, 8].

### Headroom of the R OTAs

The R OTAs run at a large overdrive (about 0.55 V) for linearity, so their input common-mode
range is narrow. At fs 85 °C and 3.0 V, the input transistor of the legacy load (PMOS W4/L8) had
a saturation margin of 0.075 V at rest, and the double scroll did not start at any code. The
PMOS loads of the R OTAs are now W12/L8, which lowers their source-gate voltage.

### Results (schematic with node capacitances, every run 20 ms)

| Check | Result |
|---|---|
| Code 128, 15 corners × 3.0 / 3.3 / 3.6 V | 45 of 45 double scroll; 230–424 µA at 3.3 V (310 µA typical 27 °C) |
| Code window, 3.3 V | Functional from code 64–80 to 255 in every corner; smallest margin from 128: 48 codes (ff 85 °C, low edge) |
| Local mismatch, code 128 | 63 of 64 dice double scroll, 64 of 64 functional with a double scroll within 128 ± 8; supplementary fs/sf dice at 3.0 / 3.6 V: 15 of 16 and 16 of 16 |
| Equilibria | 3 per condition, all unstable in 45 conditions and on 80 dice; transient growth agrees with the Jacobian |
| Basin and power-up | 42 of 42 initial states and 135 power-ups without reset end functional; no large cycle |
| Code walk 0→255→128, excursion 0/255 | Double scroll after the return to 128 (typical 27 °C, ss −40 °C, ff 85 °C) |
| Cross corners, supply ramps, bias pin, supply steps | All pass |
| Gate area | 20550 µm² (legacy 19088 µm², +7.7 %; limiter 1137 µm²) |

**A 20 ns time step can turn a double scroll into a periodic window.** Every non-chaotic run that
counts against acceptance was run again with a largest step of 5 ns, and the 5 ns class is
used (one mismatch die changed from periodic window to double scroll). In the time-step check,
gear 20 ns and gear 5 ns agree in 7 of 8 cases. In the eighth (sf −40 °C, code 120), gear and
trap at 20 ns give a periodic window, and gear 5 ns, gear 2.5 ns and trap 5 ns give a double
scroll.

An independent verifier ran 5 random runs again and checked their classes on the waveforms: all
5 agree (`sim/evidence/stability/audit.md`).

Scheduled code changes (`--codesched`) use B sources: PWL voltage sources stopped the 256-step
walk with "timestep too small" at a code change.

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

Every transient run on the extracted netlist uses gear integration with a largest time step of
20 ns. Two checks compare this step with 5 ns on the extracted 1x2 netlist:

- *Convergence check* (`scripts/pex_sims.sh conv`, `sim/evidence/timestep_convergence.md`): 11 runs
  of 10 ms with gear 5 ns, gear 20 ns, trap 20 ns and gear 100 ns. In the 8 cases that are a double
  scroll at 5 ns (codes 96 to 184), gear 20 ns and trap 20 ns give the same class, with V1 within
  1 mV; gear 100 ns gives a periodic window at fs −40 °C, code 128. The other 3 cases are periodic
  cells of the corner table, and gear 20 ns differs from 5 ns in all three: typical 85 °C, code 176
  and ss −40 °C, code 176 are a double scroll at 5 ns, and ss −40 °C, code 128 is a periodic window
  with a period of 7 instead of 14 maxima. In total, gear 20 ns agrees with 5 ns in 8 of 11 cases,
  trap 20 ns and gear 100 ns in 10 of 11.
- *Step check of the non-chaotic corner cells* (`scripts/pex_sims.sh step5`,
  `sim/evidence/corners_pex_step5.md`): the 9 non-chaotic cells of the corner table, again for 20 ms
  with gear 5 ns. Four keep the same class and period (typical −40 °C/112, ss 85 °C/176, fs 27 °C/144,
  sf 27 °C/112). ss −40 °C/128 stays a periodic window, with a period of 7. Four are a double scroll
  at 5 ns: typical 85 °C/176, ff 27 °C/152, ss −40 °C/176 and sf 85 °C/144.

So the 20 ns step is accurate on the double scroll, but the class of a cell at the edge of a
periodic window depends on the integration setting (limitation 14). The tables below are the
gear 20 ns results; the 66 chaotic cells were not repeated at 5 ns.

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
run therefore counts as periodic. If the window has fewer than 360 maxima (the reset runs and the
short runs of `scripts/evidence_sims.sh`), the whole window is tested, so a late lock in those runs
is not detected. For a periodic run, the classifier also gives the time from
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

The classifier has no simulator code. Seven *fixtures* (decimated V1, V2 and VL waveforms from real
runs) are in `sim/fixtures/`, and `sim/fixtures/expected.json` gives the expected class of each.
`python3 scripts/sim_chua.py selftest` classifies them and needs only Python and NumPy. The first six
fixtures come from runs of the 2x2 layout of the same circuit (tag `legacy-2x2-r1`), and
`late_one_lobe` comes from the extracted 1x2 netlist. They test the classifier, not the layout.

| Fixture | Source run | Expected class |
|---|---|---|
| `double_scroll` | Extracted netlist, typical 27 °C, code 128, 10 ms | Double scroll |
| `late_collapse` | Extracted netlist, typical 27 °C, 20 ms. Code 128 (double scroll) until 14 ms, then code 104 (period-9 window) | Periodic window. The first half of the window is a double scroll |
| `stopped` | Earlier extraction, 100 ns step, fs −40 °C, code 176 | Stopped |
| `periodic_window` | Extracted netlist, typical 27 °C, code 104, 20 ms | Periodic window |
| `large_cycle` | Extracted netlist, typical 27 °C, code 248, 10 ms | Large cycle |
| `rail` | Schematic netlist, typical 27 °C, code 128, power-up without reset | Large cycle, with a node more than 1 V from `vcm` |
| `late_one_lobe` | Extracted 1x2 netlist, ss −40 °C, code 176, 10 ms | Periodic with a period of 3 maxima (one lobe). The first half of the window is a double scroll |

*Run-length rule.* A run that is not in a *terminal class* after 10 ms is run again for 20 ms, and
the 20 ms result replaces it (`scripts/rerun_20ms.py`). The terminal classes are fixed point,
stopped, large cycle and periodic with one lobe. The schematic sweep, the mismatch runs and the
corner runs on the extracted 1x2 netlist follow this rule, so every count of chaotic runs in this
README comes from runs of 20 ms.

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
point with `rst_n` low (operating point, `op128` in `sim/evidence/evidence_px.json`) is `vbn` = 0.819 V, `vcm` = 1.980 V and a supply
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

At code 128, the difference reaches 100 mV about 0.08 ms after the kick (schematic: about
0.15 ms), and the two runs are then uncorrelated. At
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
integration and a largest time step of 20 ns (`scripts/run_all.sh corners`, which runs
`scripts/pex_sims.sh corners` with the codes in `CODES`; table by `scripts/report_sweep.py`:
`sim/evidence/corners_pex.md`, `sim/evidence/corners_pex.png`, `sim/evidence/corners_pex.json`).

**Run lengths.** The runs follow the run-length rule. The 10 ms runs were classified with
`scripts/chua_classify.py`; every cell that was not in a terminal class then ran again for 20 ms
(`scripts/rerun_20ms.py`). The cell ss −40 °C, code 176 was already a one-lobe periodic orbit
after 10 ms, and a 20 ms run of it was made by hand. Thus all 75 classes in the table come from 20 ms runs,
classified over 6.7–20 ms. No run has a simulation error. The 20 ms runs give the same class and
period as the 10 ms runs in all 75 cells.

*Provenance.* The 10 ms runs were made in the `tile-1x2` checkout (byte-identical netlist) with an
earlier `scripts/sim_chua.py`, and were classified again with `scripts/reclassify_kept.py`. Of the
20 ms runs, 74 were made with the scripts and the netlist of this checkout. Typical 85 °C, code 176
was made in the `tile-1x2` checkout (same netlist, earlier `scripts/sim_chua.py`); the time-step
check repeats it with the current script and gets the same class, period and V1. The 20 ms run of
the terminal cell ss −40 °C, code 176 was started by hand. `scripts/run_all.sh corners` repeats
the flow, but leaves that terminal cell as a 10 ms result (74 of 75 cells from 20 ms runs).

Classes (`D` double scroll, `w` periodic window, `p` periodic in one lobe):

| Corner | T (°C) | Code 112 | Code 128 | Code 144 | Code 152 | Code 176 |
|---|---|---|---|---|---|---|
| typical | −40 | w | D | D | D | D |
| typical | 27 | D | D | D | D | D |
| typical | 85 | D | D | D | D | w |
| ff | −40 | D | D | D | D | D |
| ff | 27 | D | D | D | w | D |
| ff | 85 | D | D | D | D | D |
| ss | −40 | D | w | D | D | p |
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
  The ninth, ss −40 °C at code 176, is a one-lobe orbit with a period of 3 maxima (V1 0.117 Vpp on
  the orbit). It is a double scroll until 6.7 ms and then collapses onto this orbit, in the 10 ms
  run (fixture `late_one_lobe`, made from that run) and in the 20 ms run. The 20 ms run is
  classified from 6.67 ms, so its V1 over the whole window (0.192 Vpp) includes the last 18 µs of
  the double scroll. No run reaches the large cycle, stops, or goes to a fixed point.
- Typical 85 °C, code 176 is a periodic window of period 2. An earlier independent review got a
  double scroll in a 10 ms run at this point, with the same netlist in a different element order,
  and gear 5 ns also gives a double scroll. This point is at the edge of a window, and a very small
  numerical change moves it.
- With a 5 ns step, four of the nine non-chaotic cells are a double scroll (typical 85 °C/176,
  ff 27 °C/152, ss −40 °C/176, sf 85 °C/144), and ss −40 °C/128 has a period of 7
  (`sim/evidence/corners_pex_step5.md`). With these 5 ns results the 1x2 is chaotic in 70 of 75
  runs, and code 152 is chaotic in all 15 corners.
- Code 128 is a double scroll in 14 of 15 corners. ss −40 °C is a periodic window with a period of
  14 maxima (V1 0.269 Vpp); with a 5 ns step it is a periodic window with a period of 7.
- Code 176 is chaotic in 12 of 15 corners. At gear 20 ns, none of the five codes is chaotic in all
  15 corners.

The periodic windows are narrow features of the bifurcation structure, and small changes of the
wiring capacitance move them from one sampled point to another. Local mismatch moves the window
structure much more (see [Local mismatch](#local-mismatch)), so the code must be swept on each
chip in any case. The extracted corners of the 2x2 layout of the same circuit are in the tag
`legacy-2x2-r1`.

Code 128 over the 15 corners, 1x2 layout (`sim/evidence/corners_pex.json`):

| Quantity | Range | Low end | High end |
|---|---|---|---|
| Dominant spectral line of V1 | 130–222 kHz | ss 85 °C | ff −40 °C |
| V1 | 0.27–0.61 Vpp | ss −40 °C | ff 85 °C |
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

The 32 terminal mismatch cells (31 large cycle, one periodic-4) are 10 ms runs from an earlier
`scripts/sim_chua.py` that did not record `tstop`, `tmax` and `method` in `result.json`, so the
mismatch tables print no run-length line for them. Their test benches use the same transient
(`tran 100n 0.01 0 20n`, gear). The letters `s`/`D` and `w`/`p` can depend on the offset of the
orbit (limitation 10); the chaotic counts do not.

Every seed has chaotic codes. None of the three codes run on all 16 seeds (128, 152, 176) is
chaotic for all of them. Code 160 is chaotic for the six seeds of the trim sweep, but it was not
run on the other ten seeds. On the nominal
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
3.0 V).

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

**Pulse width, extracted 1x2.** The same test at three conditions where the schematic netlist
test needed long pulses (ss −40 °C and ss 85 °C, both at 3.0 V), at sf −40 °C, 3.0 V (not in the
schematic test), and at typical 27 °C, 3.3 V:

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
9. **Short classification windows.** The reset pulse runs are classified over only 1.5 ms after
   the release (3.0–4.5 ms). The code-change and glitch runs use 2.6–5 ms, the startup runs 1–3 ms
   (2–4 ms for the 1 ms supply ramp), and the output-load runs 1–3 ms. These runs show which
   attractor the circuit reaches, not whether it stays there for 20 ms.
10. **Lobe threshold is fixed at ±40 mV around `vcm`.** The classifier does not correct for an
    offset of the trajectory. With local mismatch, some orbits are offset by tens of mV, so the
    labels double scroll / single scroll and periodic window / one-lobe periodic in the mismatch
    tables can be wrong. The count of chaotic runs does not depend on this, because both scroll
    classes count as chaotic. The 66 double scrolls of the 1x2 corner runs are symmetric.
11. **Slow drift is not detected.** The periodicity test compares maxima one period apart, so an
    orbit whose amplitude grows or decays slowly over the window can be reported as periodic. A
    one-lobe periodic class is terminal and is not run again for 20 ms. In the evidence files,
    every periodic run that records both values has the same V1 amplitude in the last 10 % of the
    window as in the whole window, within 0.1 mV, except the corner cell ss −40 °C, code 176, whose
    window includes 18 µs of double scroll before the lock (see
    [Corners on the extracted netlist](#corners-on-the-extracted-netlist)). One mismatch run
    (periodic-4), the two code-40 control runs and two reset runs (ss −40 °C, 3.3 V, 10 and 20 µs)
    do not record them.
12. **Classifier corner cases.** A node latched at a rail is reported as fixed point or stopped
    (with the rail flag set), not as a separate class. `fspec_hz` (strongest spectral line) can pick
    a 50–60 kHz line instead of the spiral frequency in some cells; the README quotes it only where
    it is the spiral frequency. No evidence run has a rail latch.
13. **The layout and lvs steps rewrite frozen files.** `scripts/run_all.sh layout` rewrites `gds/`,
    `mag/` and `lef/`, and `scripts/run_all.sh lvs` rewrites both extracted netlists in `netlist/`
    (magic changes only time stamps and the capacitor order). Restore them with `git checkout`
    after these steps. The `pv` step needs `build/layout/blocks.json` from a layout build.
14. **The class at the edge of a periodic window depends on the time step.** With gear 5 ns
    instead of 20 ns, four of the nine non-chaotic corner cells are a double scroll and one changes
    its period (`sim/evidence/corners_pex_step5.md`). Trap 20 ns and gear 100 ns also differ from
    gear 20 ns at some of these cells (`sim/evidence/timestep_convergence.md`). The windows exist,
    because four cells keep the same period at both steps, but the simulation does not settle which
    cells at the edge of a window are periodic. The 66 chaotic cells were not repeated at 5 ns; in
    the convergence check, 8 of 8 double-scroll cases keep their class at 20 ns.

## Layout

The layout is generated by Python (`scripts/layout/build_top.py`, `lay.py`, `blocks.py`). It
emits a magic Tcl script that starts from the TT 1x2 analog DEF template
(`tt/tech/gf180mcuD/def/analog/tt_analog_1x2.def`). The pin positions of this template are the
same as in the 2x2 template. The script `scripts/layout/build.sh` then:

1. Runs magic to write `mag/`, `gds/` and `lef/`.
2. Runs magic DRC (`drc(full)`).
3. Adds the HRES marker (see [Limitations](#limitations-and-open-items), item 2).

On branch `stability` the layout holds the stability core of `CFG`. The legacy layout (the
circuit of the 2x2 signoff, commit 20b6483) is tag `legacy-1x2-r1`, and
`scripts/cfg/legacy_core.json` reproduces it.

### Modular generator

All device sizes come from one table: `build_top.py` imports `CFG` from `scripts/gen_netlist.py`,
and the functions in `blocks.py` take the sizes as parameters. The layout and the LVS reference are
therefore drawn from the same numbers. `build.sh --cfg <file.json>` merges a JSON file into `CFG`
(as `gen_netlist.py --cfg` does). `scripts/cfg/legacy_core.json` holds the configuration of the
legacy core and is the regression input of the generator: with it, the generator reproduced the
netlist of tag `legacy-1x2-r1` (equal apart from comments) and its GDS (XOR 0 on all 18 layers,
identical bytes apart from the GDS timestamps; magic DRC 0; LVS 823 of 823 devices).

Each block is one function in `build_top.py`, with its own local wiring. The function takes its
origin from the `FLOORPLAN` table and returns its connection points:

| Block | Function | Contents |
|---|---|---|
| Digital row | `digital_row` | Output ties, DAC inverters, the `rst_n` inverter and the current-steering switches |
| DAC | `dac_block` | DAC unit array (399 units: 255 binary and 144 fixed, in 12 rows) and row 0 (the 16 MND units in the middle, 16 fixed units in the outer slots). The rows are placed symmetrically about the centre row (bits 0–4), in the order b5, b6, b7, fixed. The 7:1 PMOS mirror MPD/MPO is three islands [MPD×3][MPO][MPD×4] with end dummies, on the VDPWR stripe at x = 255 µm |
| Bias | `bias_block` | 12 horizontal ppolyf_u_1k resistors at a pitch of 2 µm (bias and the 2:4 `vcm` divider) and the MREF unit array (40 units) |
| V2 limiter | `limiter_block` | Limiter `lim_2` (`XQ2`) in the pocket above the capacitor array: point-symmetric sink array (MT, MS1, MS2), MQ2 and MR1 rows, the input pair, a 2×2 common-centroid PMOS mirror and MQ1 |
| Output buffers | `buffers_block` | XB0..2 inside a p+ ring and an n-well ring |
| Capacitor array | `cap_array` | C2, C1, CL and CVCM rows, right-aligned |
| Gyrator | `ota_stack` | XGL and XGA (OTA column 1) |
| Reset clamps | `reset_clamps` | Three transmission gates and the `rstb` inverter |
| R pair | `ota_stack` | XR2 and XR1 (OTA column 2, lower half) |
| Chua diode | `ota_stack` | XDB and XDA (OTA column 2, upper half) |

A *core router* joins the blocks through vertical metal3 trunk channels and short metal2 bridges.
The *trunk channels* are TR (x 181.5–193.5 µm: V1, V2, VL, `vcm`, `vbn`, `rst`), TMa and TMb
(x 264–277 µm) between the two OTA columns, and TRR (x 320.5–324.5 µm) on the right. To move a
block, change its `FLOORPLAN` entry and run `scripts/run_all.sh layout`. A new block needs a new
`FLOORPLAN` entry, and new nets need new trunk positions. The generator writes the bounding box of each
block to `build/layout/blocks.json`, and the `pv` step (`scripts/pv/run_pv.sh`) copies it to
`reports/floorplan_blocks.json`.

### Floorplan

Block bounding boxes, including the power drops of each block (`reports/free_area.txt`):

| Block | x (µm) | y (µm) | Area (µm²) |
|---|---|---|---|
| Digital row | 1.1–343.9 | 301.4–325.4 | 8213 |
| DAC with row 0 and mirror | 4.1–343.9 | 231.7–318.3 | 29427 |
| Bias resistors and MREF | 1.1–166.5 | 0.4–24.0 | 3904 |
| Output buffers | 189.3–343.9 | 0.0–60.6 | 9369 |
| Capacitor array | 15.4–187.7 | 31.4–163.0 | 22664 |
| V2 limiter, with its buses | 8.3–260.5 | 159.6–226.0 | 16746 |
| Gyrator (XGL, XGA) | 185.3–268.2 | 71.3–177.7 | 8821 |
| Reset clamps and `rstb` inverter | 181.3–260.5 | 179.0–194.1 | 1196 |
| R pair (XR2, XR1) | 270.8–331.7 | 71.3–146.2 | 4562 |
| Chua diode (XDB, XDA) | 270.8–331.7 | 148.1–205.2 | 3478 |
| Core guard ring (polygon) | 7.5–334.6 | 25.4–228.0 | 60496 inside |

The core guard ring is a polygon. It encloses the capacitor array, both OTA columns and the
clamps and the limiter. Its lower-right notch (x > 200 µm, y < 62 µm) leaves the output buffers outside the ring.
The bias block sits below the ring, and the DAC sits above it.

Metal4 power stripes, 2 µm wide, from y 5 µm to y 320.4 µm:

| Stripe pair (VDPWR, VGND), left edge x (µm) | Supplies |
|---|---|
| 1.0, 4.0 | DAC unit array, row 0 (MND), MREF, bias resistors, output ties |
| 255.0, 258.6 | Capacitor ground plates, OTA column 1, reset clamps, V2 limiter, DAC PMOS mirror (VDPWR only), core guard ring |
| 326.6, 329.8 | OTA column 2 |
| 338.0, 342.0 | Digital row, output buffers |

The four VDPWR stripes and the four VGND stripes are not joined in the layout. Tiny Tapeout
connects each stripe to the supply pins.

### Free area for later changes

`scripts/pv/free_area.py` measures the area inside the core guard ring that has no device and no
metal1–3 within 1 µm. A *usable pocket* is a free region that is at least 10 µm wide.

| Quantity | Area (µm²) | Part of the tile |
|---|---|---|
| Tile | 112783 | 100 % |
| Inside the core guard ring | 60496 | 53.6 % |
| Free, no device or metal1–3 within 1 µm | 16165 | 14.3 % |
| Free, in usable pockets | 10623 | 9.4 % |
| Free of devices, in pockets of at least 10 µm (metal1–3 can cross) | 23428 | 20.8 % |

The three largest usable pockets are 3185 µm² (x 15–93 µm, y 111–165 µm, left of the short
capacitor rows), 2701 µm² (x 195–274 µm, y 186–226 µm, above OTA column 1) and 1146 µm²
(x 276–333 µm, y 206–226 µm, above OTA column 2).

### Unit devices and LVS

Each unit array has p-tap columns between its slots, so every unit is within about 18 µm of a
substrate tap. The netlist and the layout are device-for-device identical: 993 devices in each,
with the same count for every (model, W, L) (`reports/devcheck.txt`).

The OTA input pairs and loads, the output buffer pairs, the DAC mirror and the limiter devices
have poly end dummies (floating poly lines at gate length, no diffusion), so netgen sees no extra
devices. `scripts/layout/lay.py` records every drawn device, and `scripts/pv/match_check.py`
checks each ratioed group against `CFG` (`reports/match_check.txt`): unit size and count, one
orientation and device type, end dummies, the arrangement (shared source in the middle and
mirror symmetry for pairs, common centroid for the limiter PMOS mirror, centroid of each DAC bit
near the array centre) and the end balance of unit arrays. The unit arrays (MREF, tails, DAC,
limiter sinks) have no dummies; the end-balance rule replaces them (the same fraction of end
fingers for each net). The script header states each rule and its tolerance.

Netgen merges parallel devices before it compares, and by default it adds their widths. A W8
finger would then match 8 W1 units. The LVS setup `scripts/lvs/netgen_strict.tcl` makes the MOS
width a critical property, so devices of different widths are not merged. Two negative
tests show that the checks reject a wrong reference (`reports/lvs_summary.txt`). Test 1 uses a
reference in which the limiter sink MS1 is 1 x W12/L8 instead of 12 x W1/L8. Netgen reports a property error but
still prints "Circuits match uniquely", so this test is rejected by the device count check
`scripts/lvs/devcheck.py` (`reports/lvs_negative_test_devcheck.txt`). Test 2 swaps the node and
reference inputs of the V2 limiter `XQ2` (v2 and `vcm`). The device sizes and counts do not change, so the device count check passes, and
netgen rejects it ("Netlists do not match", `reports/lvs_negative_test2_report.txt`). The summary
reports a test as REJECTED only when it finds this positive evidence.

### Substrate taps and guard rings

Measured on the GDS by `scripts/pv/taps.py` and `scripts/pv/conn2.py`
(`reports/taps.txt`, `reports/supply_connectivity.txt`):

- Every NCOMP (n+ diffusion outside n-well) is within 20 µm of a p-tap, and every PCOMP (p+
  diffusion in n-well) is within 20 µm of an n-tap.
- Each MOS capacitor row has a p-tap strip under its full length.
- A closed p+ ring surrounds the analog core (capacitors, limiter, both OTA columns, clamps). It is tied to
  the VGND stripe at x = 258.6 µm.
- The three pad-connected output buffers sit inside a closed p+ ring (VGND) and an outer closed
  n-well ring (VDPWR).
- All 62 p-tap islands and 35 n-tap islands connect through metal to a power stripe.
- The capacitor ground plates connect only to the VGND stripe at x = 258.6 µm.

There is no deep n-well.

### Digital/analog separation

- The digital signals (`ui_in`, `bn_i`) stay in the digital row (y > 301 µm). The nearest core
  capacitor or OTA is more than 100 µm away.
- The DAC output reaches the core as the analog current `vbr`. It enters the core on metal2 at
  y = 229 µm, then runs down the TMb trunk.
- The only digital-level net that enters the core is `rst`. It is static during operation. Its
  metal3 trunk is at x = 193.5 µm, at the right edge of TR, next to `vbn` (4 µm) and 12 µm from
  the V1 trunk at x = 181.5 µm. The `rstb` inverter is local to the clamps.
- Extracted coupling of `rst`: 3.75 fF to `vbr`, 0.84 fF to V1, 0.13 fF to V2 and VL
  (`netlist/tt_um_chua_analog_gf180_pex.spice`). This is harmless, because `rst` is static while
  the oscillator runs.
- The digital row and the output buffers use the stripes at x = 338 and 342 µm. The capacitor
  ground plates, the OTA columns, the clamps, the limiter and the DAC PMOS mirror use only the
  stripes at x = 255–259.6 µm and 326.6–331.8 µm (`reports/supply_connectivity.txt`).

### Decoupling

There is no dedicated supply decoupling capacitor. `vcm` has CVCM = 2 pF, and the large C1, C2
and CL sit between the core nodes and the analog VGND. The digital row draws current only when
`ui_in` or `rst_n` changes, because the DAC is static.

## Signoff and verification commands

| Check | Command | Result | Report |
|---|---|---|---|
| Magic DRC | `scripts/run_all.sh layout` | `magic DRC (drc(full)) total: 0` | `reports/magic_drc.txt` |
| LVS from the GDS | `scripts/run_all.sh lvs` | `Final result: Circuits match uniquely.`, no property errors with the strict width setup, nfet 887, pfet 94, ppolyf_u_1k 12 on each side | `reports/lvs_report.txt`, `reports/lvs_summary.txt` |
| Device size check | (part of `lvs`) | `DEVCHECK PASS: identical device sizes and counts` (993 devices) | `reports/devcheck.txt` |
| LVS negative test 1 | (part of `lvs`) | Size error (limiter sink MS1 as 1 x W12/L8) rejected by `devcheck.py`: `DEVCHECK FAIL` | `reports/lvs_negative_test_report.txt`, `reports/lvs_summary.txt` |
| LVS negative test 2 | (part of `lvs`) | Two swapped nets (node and reference of the limiter `XQ2`, v2 and `vcm`) rejected by netgen: netlists do not match | `reports/lvs_negative_test2_report.txt`, `reports/lvs_summary.txt` |
| Classifier self-test | `python3 scripts/sim_chua.py selftest` | 7 of 7 fixtures classified as expected | `sim/fixtures/expected.json` |
| GDS vs .mag XOR | `scripts/run_all.sh pv` | `XOR PASS: only the intended 62/0 HRES shapes differ` | `reports/xor_gds_vs_mag.txt` |
| Tap distance | (part of `pv`) | `NCOMP->ptap all within 20 um`, `PCOMP->ntap all within 20 um` | `reports/taps.txt` |
| Tap connectivity | (part of `pv`) | 0 tap islands without a metal path to a stripe | `reports/supply_connectivity.txt` |
| Matching check | (part of `pv`) | `MATCH_CHECK PASS: 0 violations` | `reports/match_check.txt` |
| Node capacitances | (part of `pv`) | Wiring capacitance of v1, v2, vl, `vcm`, `vbr` against `CFG["parasitics"]` | `reports/node_caps.txt` |
| Free area and block boxes | (part of `pv`) | 10623 µm² in usable pockets inside the core guard ring (9.4 % of the tile) | `reports/free_area.txt`, `reports/floorplan_blocks.json` |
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
| `scripts/pex_sims.sh` | Extracted-netlist runs: evidence, corners, 5 ns check of the non-chaotic corner cells (`step5`), merge equivalence, time-step convergence |
| `scripts/rerun_20ms.py`, `scripts/reclassify_kept.py` | Run-length rule (20 ms reruns), and classification of kept runs without a new simulation |
| `scripts/reset_tests.py`, `scripts/mismatch_sims.sh`, `scripts/report_mismatch.py`, `scripts/report_sweep.py`, `scripts/report_convergence.py`, `scripts/report_step5.py` | Reset tests, mismatch runs, sweep, corner and convergence tables |
| `sim/stim/` | `ui_in` stimulus files for the glitch and chatter runs |
| `scripts/behav_model.py` | Python behavioral model used for the architecture decisions |
| `scripts/layout/{build_top,lay,blocks}.py`, `build.sh`, `add_hres.py`, `render.py` | Layout generator |
| `scripts/lvs/run_lvs.sh`, `netgen_strict.tcl`, `devcheck.py`, `fix_pex_ports.py`, `merge_parallel.py` | LVS from the GDS, device check, both negative tests, PEX netlists. Both magic extractions use `ext2spice scale off` |
| `scripts/pv/run_pv.sh`, `xor.py`, `taps.py`, `conn2.py`, `free_area.py`, `match_check.py`, `node_caps.py` | XOR, tap distance and tap connectivity checks, free area inside the core guard ring, matching check, extracted node capacitances |
| `gds/`, `lef/`, `mag/` | Layout deliverables |
| `netlist/tt_um_chua_analog_gf180_pex.spice` | Extracted netlist (magic, C to substrate and coupling C) |
| `netlist/tt_um_chua_analog_gf180_pex_sim.spice` | The same with identical parallel MOSFETs merged into m = N (used for the post-layout simulations) |
| `src/project.v` (also copied to `gds/tt_um_chua_analog_gf180.v` for the precheck) | Blackbox |
| `info.yaml`, `docs/info.md` | TT metadata and datasheet |
| `reports/` | DRC, LVS, XOR, tap and precheck reports |
| `sim/evidence/` | Curated tables (JSON and Markdown), plots and nominal waveforms. The working copies in `sim/` and the raw runs in `sim/runs/` are git-ignored |

`.github/workflows/gds.yaml` uses the TT GDS action tag `ttgf26c`. No `ttgf26e` tag existed when
this design was finished. Change the tag when TT publishes one for the GF26e shuttle.


## Findings register

An independent review of this repository (tooling, evidence and README; no simulation) reported
findings R1–R29. A second pass by the same reviewer checked the fixes and reported S1–S7. *Status*: **fixed** (changed and verified again), **documented** (the
behavior stays and is described in this README), **accepted** (no effect on any result).

| ID | Finding | Severity | Status | Fix | Verified by |
|---|---|---|---|---|---|
| R1 | "No single code is chaotic for all 16 seeds" was not supported: only codes 128, 152 and 176 were run on all 16 seeds | High | fixed | Statement limited to these three codes; code 160 noted (README, `docs/info.md`) | `sim/evidence/mismatch.md`, `sim/evidence/mismatch_trim.md` |
| R2 | Sensitivity summary said 0.1–0.2 ms; the evidence gives 0.079 ms (extracted), 0.153 ms (schematic). A 0.157 ms value had no source | High | fixed | Numbers corrected, unsourced value removed | `sim/evidence/evidence_px.json`, `sim/evidence/evidence_ev.json` |
| R3 | `scripts/rerun_20ms.py` reused any existing 20 ms result, and a failed 20 ms run left the 10 ms class in the summary | High | fixed | Resume only with `RESUME=1`; `merge` requires a valid 20 ms result (same corner, temperature, VDPWR, code, seed, `tstop` 20 ms, no simulation error) for every non-terminal cell, else it stops; for a terminal cell it uses a 20 ms result only if it is newer than the 10 ms result (S2); `scripts/sim_chua.py` writes `sim-error` results | Merge of the 1x2 corners: 75 of 75 cells from 20 ms runs; with the old run directory `sim/runs`, the stale 20 ms run of ss −40 °C/176 is ignored |
| R4 | An empty job list made `xargs` run the command once and stop the flow | Medium | fixed | `xargs -r` in all sim scripts | `bash -n`; code reading |
| R5 | One corner cell (ss −40 °C, code 176) and the merge-equivalence file came from a reordered copy of the netlist | Medium | fixed | Both simulated again from the netlist in this repository; provenance of the corner runs stated | `sim/evidence/corners_pex.json`, `sim/evidence/pex_merge_equivalence.txt` |
| R6 | `RUNS_DIR` was used only by `scripts/rerun_20ms.py` | Medium | fixed | `scripts/pex_sims.sh` and `scripts/mismatch_sims.sh` pass `--outdir "$RUNS_DIR"` | The 1x2 corner and convergence runs used separate run directories |
| R7 | LVS negative test 2 printed REJECTED when the netgen report was missing | Medium | fixed | `scripts/lvs/run_lvs.sh` requires positive evidence and prints NOT RUN otherwise | `reports/lvs_summary.txt` |
| R8 | The extracted reset tests were described with 1 µs `rst_n` edges; the PWL source has 10 ns edges | Medium | fixed | Text of `scripts/reset_tests.py` and `sim/evidence/reset_pex.md` corrected | `sim/evidence/reset_pex.md` |
| R9 | "Three of the slowest conditions of the schematic test" included sf −40 °C, 3.0 V, which is not in the schematic test | Medium | fixed | Reworded | [Reset](#reset) |
| R10 | The ±40 mV lobe threshold does not follow an offset of the orbit, so some mismatch labels (`s`/`D`, `w`/`p`) are doubtful | Medium | documented | Limitation 10; chaotic counts not affected | `sim/evidence/mm_stage1.json`, `sim/evidence/mm_trim.json` |
| R11 | A slowly growing or decaying spiral can be classified periodic-1, a terminal class | Medium | documented | Limitation 11 and `find_period` docstring; no evidence run is affected | Check of `v1pp_tail` against `v1pp` in all evidence files |
| R12 | The time-step check had no periodic cell of the 1x2 | Medium | fixed (check extended; result negative, see S1) | Three periodic cells added (typical 85 °C/176, ss −40 °C/128, ss −40 °C/176); gear 20 ns differs from 5 ns at all three | `sim/evidence/timestep_convergence.md` |
| R13 | Some README values cited untracked runs or no file | Medium | fixed | `op128` and the spectral frequency added to `sim/evidence/evidence_px.json`; unsourced values removed or sourced | `sim/evidence/evidence_px.json` |
| R14 | `sim/evidence/timestep_convergence.md` was not tracked; `--tmax` help pointed to the wrong place | Low | fixed | File tracked; help text points to it | `git ls-files` |
| R15 | `reset_tests.md` and `sweep_typical_27.md` did not match the output of the current scripts | Low | fixed | Regenerated from the JSON files | `sim/evidence/reset_tests.md`, `sim/evidence/sweep_typical_27.md` |
| R16 | 32 terminal mismatch cells record no `tstop`, `tmax` or `method` | Low | documented | [Local mismatch](#local-mismatch); their test benches use `tran 100n 0.01 0 20n`, gear | `sim/runs/mm*/tb.sp` (not tracked) |
| R17 | `scripts/sim_chua.py selftest` is not executable as written | Low | fixed | Command given as `python3 scripts/sim_chua.py selftest` | Self-test: 7 of 7 |
| R18 | No fixture for a one-lobe periodic orbit, single scroll, fixed point or "other", or for the case where the classifier differs from the 2x2 version | Low | partly fixed | Fixture `late_one_lobe` added (one-lobe periodic, and the case where the 2x2 classifier differs); `expected.json` says which fixtures come from the 2x2. Single scroll, fixed point and "other" still have no fixture | Self-test: 7 of 7 |
| R19 | With fewer than 360 maxima the whole window is the tail, so a late lock is not found in short runs | Low | documented | `find_period` docstring and [Behavior classes](#behavior-classes) | Code reading |
| R20 | `fspec_hz` can pick a 50–60 kHz line instead of the spiral frequency | Low | documented | Limitation 12 | `sim/evidence/corners_pex.json` |
| R21 | A node latched at a rail is classified fixed point or stopped | Low | documented | Limitation 12; no evidence run has a rail latch | Code reading |
| R22 | `scripts/plot_evidence.py` counted lobe switches at ±60 mV | Low | fixed | Uses `LOBE_TH` (±40 mV) from the classifier; evidence regenerated | `sim/evidence/evidence_ev.json`, `sim/evidence/evidence_px.json` |
| R23 | `scripts/reclassify_kept.py` docstring and stale fields after a class change | Low | fixed | Docstring corrected; stale fields removed | Code reading |
| R24 | `scripts/make_fixture.py` takes dt from float32 data (0.12 % time stretch) | Low | accepted | None; no class changes | Self-test: 7 of 7 |
| R25 | Stale or contradicting text in scripts, README and report titles | Low | fixed | Texts corrected (layout script header, rerun docstring, LVS negative tests, block boxes, corner report title) | `sim/evidence/corners_pex.md`, [Unit devices and LVS](#unit-devices-and-lvs) |
| R26 | The layout and lvs steps rewrite the frozen layout and netlists | Low | documented | Limitation 13 and the header of `scripts/run_all.sh` | GDS md5 `87c4a9cdf371b39b5612c8d4ac81f4ec` unchanged |
| R27 | System `python3` in two places, hidden copy failures, `wait` without status, unknown steps ignored | Low | fixed | TOOLS_ROOT venv Python; explicit copies; `wait` on each job; unknown step exits 2 | `bash -n`; `scripts/run_all.sh foo` exits 2 |
| R28 | Code-change, startup and load classes come from 2–2.4 ms windows; only the reset runs were named | Low | documented | Limitation 9 | [Limitations and open items](#limitations-and-open-items) |
| R29 | The device count table of negative test 1 was not in `reports/` | Low | fixed | `scripts/run_all.sh lvs` copies it | `reports/lvs_negative_test_devcheck.txt` |
| S1 | The extended convergence check shows that gear 20 ns does not agree with 5 ns at the three added periodic cells; README and register did not say so | High | documented | Convergence paragraph rewritten; all 9 non-chaotic corner cells run again for 20 ms at gear 5 ns (new `step5` stage): 4 same, 1 other period, 4 double scroll; corner summary, bullets and limitation 14 state it | `sim/evidence/corners_pex_step5.md`, `sim/evidence/timestep_convergence.md` |
| S2 | `merge` still took a stale 20 ms result for a terminal cell | Medium | fixed | A terminal cell uses a 20 ms result only if it is newer than its 10 ms result; README states that the 20 ms run of ss −40 °C/176 was made by hand | Merge with `build/rl`: 75 of 75; with the stale `sim/runs`: the old run is ignored |
| S3 | R9 text still put sf −40 °C, 3.0 V in the schematic test | Medium | fixed | Reworded | [Reset](#reset) |
| S4 | Limitation 11 named the wrong tail length and missed one exception and two runs | Medium | fixed | "Last 10 %", the ss −40 °C/176 exception and the two reset runs named | Evidence JSON files |
| S5 | Provenance of typical 85 °C/176 (earlier `scripts/sim_chua.py`) not stated | Low | fixed | Stated; the convergence run with the current script gives the same class, period and V1 | `sim/evidence/timestep_convergence.md` |
| S6 | Three cited files were not tracked | Low | fixed | Added to git | `git ls-files` |
| S7 | R18 marked fixed although three classes have no fixture | Low | fixed | R18 status is "partly fixed" | This register |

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
