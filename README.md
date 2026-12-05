# tt_um_chua_analog_gf180: analog Chua oscillator with a static 8-bit DAC-tuned R (GF180MCU, TT GF26e)

<!-- techlint: ste flavored -->

This project puts a transistor-level Chua circuit on chip in gf180mcuD. It uses gm-C operational
transconductance amplifiers (OTAs) and MOS capacitors. An asynchronous 8-bit current-steering
DAC, driven by `ui_in[7:0]`, sets the coupling conductance G = 1/R. Terms and abbreviations are
defined at first use and listed in the [Glossary of terms](#glossary-of-terms).

- **Tile:** 2x2 (711.2 x 325.36 µm).
- **Analog pins:** 4.
- **Supply:** VDPWR (3.3 V) only.
- **Supply current:** 284 µA at typical 27 °C, code 128 (schematic). 218–401 µA at code 128 over 15 corners (extracted netlist).

**No clock is required; the DAC is static.** `clk` and `ena` are not connected.

**The chaotic code window differs from chip to chip.** Local mismatch moves it by several codes
(see [Mismatch](#mismatch)). On each chip, sweep the code to find the double scroll.

![layout](docs/layout.png)

## Status summary

Every value in this README comes from a log or a report in this folder. The section that gives
each value names its source.

| Item | Result | Source |
|---|---|---|
| Magic DRC | 0 errors | `reports/magic_drc.txt` |
| KLayout DRC, antenna, TT precheck | 0 violations, 0 violations, 13 of 13 checks pass | `reports/precheck/` |
| LVS from the GDS | Circuits match uniquely. Every device size and count is identical (823 devices) | `reports/lvs_summary.txt`, `reports/devcheck.txt` |
| GDS against `.mag` XOR | Only the HRES marker (GDS layer 62/0) differs | `reports/xor_gds_vs_mag.txt` |
| Nominal, code 128, typical 27 °C | Double scroll. V1 0.430 Vpp (schematic) and 0.442 Vpp (extracted), about 167 kHz, 284 µA (schematic) and 294 µA (extracted) | `sim/evidence/` |
| Code 128 on the extracted netlist, 15 corners, no mismatch | Double scroll in all 15 corners. 130–220 kHz, V1 0.28–0.63 Vpp, 218–401 µA. With mismatch, not on every chip (see the mismatch row) | `sim/corners_pex.md` |
| Codes chaotic in all 15 corners | 72..88, 104, 120..168 and 192 (12 of 32 codes, step 8) | `sim/corners_pex.md` |
| Local mismatch, code 128 | Chaotic for 8 of 8 seeds at typical 27 °C and for 6 of 8 seeds at ss −40 °C. Every seed has chaotic codes, but no single code is chaotic for all 16 seeds | `sim/mismatch.md` |
| Reset hold | V1, V2 and VL are within 0.19 mV of `vcm` (45 conditions) | `sim/reset_tests.md` |
| Reset pulse width | Hold `rst_n` low for at least 20 µs | `sim/reset_tests.md` |

**Code 128 is not chaotic on every chip.** In simulation with local mismatch, 2 of 8 seeds at ss
−40 °C are on a periodic window at code 128. Sweep the code on each chip.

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
(modeled as 500 Ω). Measured gain from the internal node to the pad at code 128
(`sim/evidence/evidence_ev.json`, `pad_load`):

| Load at the pad | Gain, V1 | Gain, V2 |
|---|---|---|
| 10 MΩ ∥ 15 pF (10× probe) | 0.993 | 0.991 |
| 1 MΩ ∥ 100 pF (1× probe) | 0.918 | 0.833 |
| 10 kΩ ∥ 15 pF | 0.007 | 0.006 |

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

### Behaviour classes

`scripts/sim_chua.py` puts each run in one class. It uses the last two thirds of the run (3.3 ms to 10 ms in a 10 ms run). A
*lobe switch* is a crossing of V1 from one side of `vcm` to the other, with hysteresis.

| Class | Code | Rule |
|---|---|---|
| Fixed point | `.` | V1 is constant |
| Periodic, one lobe | `p` | No lobe switches. The sequence of V1 maxima repeats |
| Single scroll | `s` | No lobe switches. The sequence of V1 maxima does not repeat (chaotic, one lobe) |
| Double scroll | `D` | Lobe switches, and the sequence of V1 maxima does not repeat (chaotic) |
| Periodic window | `w` | Lobe switches, but the sequence of V1 maxima repeats with a period of at most 120 maxima. The tolerance is the larger of 1 % of the amplitude and 1 mV. V1 is less than 0.9 Vpp, and no node is more than 1 V from `vcm` |
| Large cycle | `L` | V1 is more than 0.9 Vpp, or a node is more than 1 V from `vcm`. This is the rail-limited two-lobe limit cycle |
| Other | `?` | 1 to 3 lobe switches in the window |

The periodicity test separates the periodic windows from the double scroll. On the netlist of
the previous review, code 104 gave a sequence of V1 maxima with a period of 12, and the classifier
reports it as `w` (`sim/evidence/classifier_check_code104.json`). On the current netlist, code
104 is a double scroll.

### Nominal operation, code 128

Typical corner, 27 °C, 10 ms run, measured from 1 ms to 10 ms (`sim/evidence/evidence_ev.json`,
`sim/evidence/evidence_pex.json`, `ev_nominal_128.png`, `pex_nominal_128.png`):

| Quantity | Schematic | Extracted |
|---|---|---|
| Class | Double scroll | Double scroll |
| Lobe switches | 378 | 376 |
| V1 around `vcm` | −0.215 to +0.215 V | −0.221 to +0.221 V |
| V2 around `vcm` | −0.053 to +0.052 V | −0.055 to +0.054 V |
| VL around `vcm` | −0.141 to +0.142 V | −0.146 to +0.147 V |
| `ua[0]` at the pad | 1.766 to 2.193 V | 1.760 to 2.199 V |
| Dominant spectral line of V1 | 168 kHz | 166 kHz |
| Supply current, mean | 284 µA | 294 µA |

The V1 amplitude is the same in the first and the second half of the window (0.4297 Vpp and
0.4297 Vpp), so the orbit does not grow or decay.

### Sensitivity to initial conditions

A second run adds 1 nA for 100 ns into V1 at about 31 µs. This changes V1 by about 25 µV. The two
runs then differ by more than 100 mV after 0.132 ms (schematic) and 0.079 ms (extracted). The
largest difference is 0.417 V and 0.430 V, about the full V1 swing (`ev_sensitivity.png`,
`pex_sensitivity.png`).

### Code sweep, typical 27 °C

Schematic netlist, codes 0 to 248 in steps of 8, 10 ms runs (`sim/sweep_typical_27.md`,
`sim/sweep_typical_27.png`):

```
code   0                               248
       ...ppppppsDDDDDDDDDDDDDDDDLLLLLL
```

| Codes | Behaviour |
|---|---|
| 0..16 | Fixed point |
| 24..64 | Periodic, one lobe |
| 72 | Single scroll |
| 80..200 | Double scroll (all 16 codes in the step-8 sweep) |
| 208..248 | Large cycle |

The sweep has a step of 8 codes. Narrow periodic windows between the sampled codes are possible.
The double-scroll runs have V1 0.31–0.54 Vpp and a supply current of 281–289 µA.

### Corners on the extracted netlist

The extracted netlist was simulated at the corners typical, ff, ss, fs and sf, at −40, 27 and
85 °C, for codes 0 to 248 in steps of 8. Each run is 10 ms (480 runs, `sim/corners_pex.md`,
`sim/corners_pex.png`).

- Code 128 is a double scroll in all 15 corners. These runs have no local mismatch. With mismatch,
  code 128 is not chaotic on every chip (see [Local mismatch](#local-mismatch)).
- 12 codes are chaotic in all 15 corners: 72..88, 104, 120..168 and 192.
- Four runs are periodic windows: ff 27 °C at code 96, fs −40 °C at codes 112 and 176, and sf
  85 °C at code 184.
- The double-scroll window moves with the corner. The first double-scroll code is between 72 and
  96. The last is between 192 and 232.

Code 128 over the 15 corners:

| Quantity | Range | Low end | High end |
|---|---|---|---|
| Dominant spectral line of V1 | 130–220 kHz | ss 85 °C | ff −40 °C |
| V1 | 0.28–0.63 Vpp | ss −40 °C | ff 85 °C |
| V2 | 61–169 mVpp | ss −40 °C | ff 85 °C |
| Supply current, mean | 218–401 µA | ss −40 °C | ff 85 °C |

All 240 double-scroll runs in the corner set have V1 0.13–0.79 Vpp and a supply current of
217–407 µA. Over all 480 runs, the mean supply current is 212–411 µA, and the highest
instantaneous value is 491 µA.

The corner runs use two speed-ups. Both were checked against the full extracted netlist
(`sim/evidence/pex_merge_equivalence.txt`):

- Identical parallel MOSFETs (same nets, model, W and L) are merged into one instance with
  m = N. This reduces 812 MOSFETs to 157 instances. At code 40, the merged and the full netlist
  give the same periodic orbit (0.29996 and 0.30002 Vpp), and the waveforms differ by at most
  4.8 mV.
- The largest time step is 100 ns. At code 128, the largest time steps of 20 ns, 50 ns and 100 ns
  give V1 0.4420, 0.4421 and 0.4419 Vpp.

### Local mismatch

The PDK mismatch model (`sw_stat_mismatch = 1`) was used on the schematic netlist. Each device
with m = N is one instance with `par = N`, so it gets the mismatch of N separate unit devices.
Each *seed* (one random-number seed, one simulated chip) was simulated at codes 128, 152 and 176
for 10 ms. If a seed was not chaotic at one of these codes, it was also simulated at codes 96 to
240 in steps of 16 (`sim/mismatch.md`, `sim/mismatch_stage1.md`, `sim/mismatch_trim.md`).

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

Every seed has chaotic codes. No single code is chaotic for all 16 seeds. On the nominal
schematic at typical 27 °C, the large cycle starts at code 208. For seeds 2 and 4, it starts at
code 176 or lower, so mismatch moves the upper end of the window by at least 32 codes. At ss
−40 °C, mismatch also puts periodic windows inside the double-scroll range (seeds 13 and 16).

**Sweep the code on each chip.** Start at code 128 and change the code in steps of 8 between
about 96 and 176. These results do not support the claim that one fixed code is chaotic on
every chip.

### Code changes and glitches

The DAC has no latch, so a code change on `ui_in` takes effect at once. These runs change the code
at 2.5 ms while the circuit is on the double scroll (schematic netlist, typical 27 °C,
`sim/evidence/evidence_ev.json`, `ev_code_change.png`, `ev_code_glitch.png`):

| Change | Result after the change |
|---|---|
| 128 to 160 | Double scroll, V1 0.372 Vpp |
| 128 to 100 | Double scroll, V1 0.488 Vpp |
| 127 to 128 through code 0 for 1 µs (all bits low during a multi-bit change) | Double scroll, V1 0.430 Vpp |
| 128 to 127 through code 255 for 1 µs | Double scroll, V1 0.431 Vpp |
| 127 to 128 through code 0 for 50 ns | Double scroll, V1 0.430 Vpp |
| Bit 0 toggles at 1 MHz (128 and 129) from 2.5 ms | Double scroll, V1 0.429 Vpp |

No run reaches the large cycle. In the 2 µs after a glitch edge, V1 changes by 56–166 mV. Before
the change, V1 changes by up to 215–251 mV in 2 µs during normal operation. A glitch therefore moves
the trajectory, but it does not kick it out of the double scroll.

### Startup

Schematic netlist, typical 27 °C unless a corner is given, code 128 (`sim/evidence/evidence_ev.json`,
`ev_startup.png`):

| Run | Result | Peak supply current |
|---|---|---|
| Supply ramp of 10 µs, `rst_n` low until 30 µs | Double scroll | 0.296 mA |
| Supply ramp of 1 ms, `rst_n` low until 1.2 ms | Double scroll | 0.289 mA |
| No reset, typical 27 °C | Large cycle, V1 1.49 Vpp | 0.329 mA |
| No reset, ss −40 °C | Large cycle, V1 1.41 Vpp | 0.250 mA |
| No reset, ff 85 °C | Large cycle, V1 1.54 Vpp | 0.424 mA |

Without a reset pulse, the circuit can start on the large cycle. The large cycle coexists with the
double scroll. A reset pulse moves the circuit to the double scroll.

### Reset

`scripts/reset_tests.py` writes `sim/reset_tests.md`, `sim/reset_hold.json` and
`sim/reset_pulse.json`.

**Hold.** With `rst_n` held low (operating point, code 128), V1, V2 and VL are within 0.19 mV of
`vcm` at all 45 conditions: 5 corners, −40, 27 and 85 °C, and VDPWR 3.0, 3.3 and 3.6 V. The
previous NMOS-only clamps left an offset of 123 mV at ss −40 °C, 3.3 V, and 195 mV at ss 85 °C,
3.0 V.

**Pulse width.** Each run starts without a reset, so the circuit is on the large cycle. At 2 ms,
`rst_n` goes low for 0.5 to 20 µs. The test covers the 15 corners at 3.3 V, and typical 27 °C,
ss −40 °C, ss 85 °C and ff −40 °C at 3.0 V and 3.6 V (23 conditions).

| Pulse width | Result |
|---|---|
| 2 µs | Not sufficient: typical 27 °C stays on the large cycle |
| 5 µs | Not sufficient at 9 of 23 conditions |
| 10 µs | The circuit leaves the large cycle at all 23 conditions. The residual offset is up to 13.4 mV |
| 20 µs | The circuit leaves the large cycle at all 23 conditions. The residual offset is at most 0.33 mV |

Hold `rst_n` low for at least 20 µs. After the pulse, the circuit goes to the attractor of the
current code. At ss −40 °C, 3.3 V, code 128 on the schematic netlist, this attractor is a periodic
window.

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
6. **Step of 8 codes.** The sweeps and the corners sample every eighth code. Narrow periodic
   windows between the sampled codes are not excluded.
7. **Corner speed-ups.** The corner runs use the merged extracted netlist and a largest time
   step of 100 ns. Both were checked at one or two codes, as given in
   [Corners on the extracted netlist](#corners-on-the-extracted-netlist).
8. **No dedicated supply decoupling.** See [Decoupling](#decoupling).

## Layout

The layout is generated by Python (`scripts/layout/build_top.py`, `lay.py`, `blocks.py`). It
emits a magic Tcl script that starts from the TT 2x2 analog DEF template
(`tt/tech/gf180mcuD/def/analog/tt_analog_2x2.def`). The script `scripts/layout/build.sh` then:

1. Runs magic to write `mag/`, `gds/` and `lef/`.
2. Runs magic DRC (`drc(full)`).
3. Adds the HRES marker (see [Limitations](#limitations-and-open-items), item 2).

### Floorplan

| Region | Location (µm) | Contents |
|---|---|---|
| Top-left | y 286–324, x 20–330 | Digital row, under the `ui_in`, `uo_out` and `uio` pins: output ties, DAC inverters, the `rst_n` inverter, the current-steering switches and the PMOS mirror MPD/MPO |
| Upper-left | y 235–283, x 24–318 | DAC unit array: 383 unit devices in 12 rows of 8 slots (4 units per slot) |
| Left | y 216–222, x 140–288 | MND unit array (16 units) |
| Left | x 30–52, y 139–182 | Bias and `vcm` resistors |
| Left | y 109–118, x 57–241 | MREF unit array (40 units) |
| Bottom | x 202–332, y 7–60 | Output buffers inside a double guard ring |
| Right half | x 366–477 | MOS capacitor array, cap ground trunk at x = 477 |
| Right half | x 504–560 | OTA column with unit-array tails, transmission-gate clamps and the `rstb` inverter on top; core trunks at x 480–496 and 548–554 |
| Right half | x 361–597, y 2.6–257 | p+ guard ring around the analog core |

### Unit devices and LVS

Each unit array has p-tap columns between its slots, so every unit is within about 18 µm of a
substrate tap. The netlist and the layout are device-for-device identical: 823 devices in each,
with the same count for every (model, W, L) (`reports/devcheck.txt`).

Netgen merges parallel devices before it compares, and by default it adds their widths. A W8
finger would then match 8 W1 units. The LVS setup `scripts/lvs/netgen_strict.tcl` makes the MOS
width a critical property, so devices of different widths are not merged. The flow proves that
this check works. It runs a negative test with a reference netlist in which MREF is 4 x W10/L8 (the
old layout). The default gf180mcuD setup accepts that netlist. The strict setup reports "Property
errors were found", and the device count check fails (`reports/lvs_summary.txt`).

### Substrate taps and guard rings

Measured on the GDS by `scripts/pv/taps.py` and `scripts/pv/conn2.py`
(`reports/taps.txt`, `reports/supply_connectivity.txt`):

- Every NCOMP (n+ diffusion outside n-well) is within 20 µm of a p-tap, and every PCOMP (p+
  diffusion in n-well) is within 20 µm of an n-tap.
- Each MOS capacitor row has a p-tap strip under its full length, so every capacitor finger is
  within 12 µm of a tap.
- A closed p+ ring surrounds the analog core (caps, OTA column, clamps). It is tied to the VGND
  stripe at x = 604.
- The three pad-connected output buffers sit inside a closed p+ ring (VGND) and an outer closed
  n-well ring (VDPWR).
- All 70 p-tap islands and 24 n-tap islands connect through metal to a power stripe. The cap
  array and the OTA column connect only to the analog stripes at x = 600 and 604.

There is no deep n-well.

### Digital/analog separation

- The digital signals (`ui_in`, `bn_i`) stay in the digital row (y > 282 µm). The nearest core
  capacitor or OTA is more than 70 µm away.
- The DAC output reaches the core as the analog current `vbr`, routed through the channel at
  y ≈ 211.
- The only digital-level net that enters the core is `rst`. It is static during operation. Its
  metal3 trunk is at x = 480, 6 µm from the V1 trunk at x = 486. The `rstb` inverter is local to
  the clamps.
- The digital row has its own tap strips and its own metal2 rails. They drop to the VDPWR and
  VGND stripes at x = 353 and 357, at the top of the tile. The output buffers also use these
  stripes. The capacitor ground plates, the OTA column and the clamps use only the stripes at
  x = 601 and 605.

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
| LVS negative test | (part of `lvs`) | Wrong MREF geometry rejected: property errors, `DEVCHECK FAIL` | `reports/lvs_negative_test_report.txt` |
| GDS vs .mag XOR | `scripts/run_all.sh pv` | `XOR PASS: only the intended 62/0 HRES shapes differ` | `reports/xor_gds_vs_mag.txt` |
| Tap distance | (part of `pv`) | `NCOMP->ptap all within 20 um`, `PCOMP->ntap all within 20 um` | `reports/taps.txt` |
| Tap connectivity | (part of `pv`) | 0 tap islands without a metal path to a stripe | `reports/supply_connectivity.txt` |
| KLayout gf180mcu DRC | `scripts/run_all.sh precheck` | 0 violations | `reports/precheck/drc_gf180mcuD.xml` |
| Antenna | (part of `precheck`) | 0 violations | `reports/precheck/drc_antenna.xml` |
| TT precheck | `scripts/run_all.sh precheck` | All 13 checks pass | `reports/precheck/results.md` |

The precheck runs in a copy of `tools/build/tt-chua-gf/tt/precheck` in `build/precheck`, so the
shared tree is not touched. The KLayout DRC uses `gf180mcu.drc`, variant gf180mcuD, with
`all,-density,-antenna`. Density is excluded by the precheck itself, because TT adds fill after
the precheck.

## Flow and files

`scripts/run_all.sh [all|netlist|layout|lvs|pv|precheck|sims|reset|mismatch|pex|corners]` runs
everything. It uses only the open-source tools behind `tools/env.sh` (`an`: ngspice, magic,
netgen, KLayout; `pc`: TT precheck).

| Path | Content |
|---|---|
| `scripts/gen_netlist.py` | Sizes and the netlist `netlist/tt_um_chua_analog_gf180.spice` (simulation and LVS reference) |
| `scripts/sim_chua.py` | ngspice runner (`run`, `sweep`, `corners`, `mismatch`; `--op`, `--rstpwl`, `--mm-seed`, `--load`, `--uisrc`, `--code2/--tswitch`, `--kick`, `--no-reset`, `--netlist`) and the behaviour classifier |
| `scripts/evidence_sims.sh`, `scripts/pex_sims.sh`, `scripts/plot_evidence.py` | Evidence runs and plots |
| `scripts/reset_tests.py`, `scripts/mismatch_sims.sh`, `scripts/report_mismatch.py`, `scripts/report_sweep.py` | Reset tests, mismatch runs, sweep and corner tables |
| `sim/stim/` | `ui_in` stimulus files for the glitch and chatter runs |
| `scripts/behav_model.py` | Python behavioural model used for the architecture decisions |
| `scripts/layout/{build_top,lay,blocks}.py`, `build.sh`, `add_hres.py`, `render.py` | Layout generator |
| `scripts/lvs/run_lvs.sh`, `netgen_strict.tcl`, `devcheck.py`, `fix_pex_ports.py`, `merge_parallel.py` | LVS from the GDS, device check, PEX netlists |
| `scripts/pv/run_pv.sh`, `xor.py`, `taps.py`, `conn2.py` | XOR, tap distance and tap connectivity checks (taps.py and conn2.py come from the design review) |
| `gds/`, `lef/`, `mag/` | Layout deliverables |
| `netlist/tt_um_chua_analog_gf180_pex.spice` | Extracted netlist (magic, C to substrate and coupling C) |
| `netlist/tt_um_chua_analog_gf180_pex_sim.spice` | The same with identical parallel MOSFETs merged into m = N (used for the post-layout simulations) |
| `src/project.v` (also copied to `gds/tt_um_chua_analog_gf180.v` for the precheck) | Blackbox |
| `info.yaml`, `docs/info.md` | TT metadata and datasheet |
| `reports/` | DRC, LVS, XOR, tap and precheck reports |
| `sim/` | Sweep, corner, reset and mismatch tables and plots, and `sim/evidence/`. `sim/runs/` holds raw runs (git-ignored) |

`.github/workflows/gds.yaml` uses the TT GDS action tag `ttgf26c`. No `ttgf26e` tag existed when
this design was finished. Change the tag when TT publishes one for the GF26e shuttle.


## Glossary of terms

| Term | Definition | First use |
|---|---|---|
| DAC | Digital-to-analog converter. Here, a current-steering DAC: binary-weighted current sources, each switched by one `ui_in` bit | [Introduction](#tt_um_chua_analog_gf180-analog-chua-oscillator-with-a-static-8-bit-dac-tuned-r-gf180mcu-tt-gf26e) |
| Double scroll | The chaotic Chua attractor with two lobes. V1 spirals around one side of `vcm` and switches to the other side at irregular times | [Behaviour classes](#behaviour-classes) |
| Extracted netlist | The netlist that magic extracts from the GDS, with the capacitance to the substrate and the coupling capacitance. Also called the PEX netlist | [Simulation results](#simulation-results) |
| gm | Transconductance: the change of the output current of an OTA for a change of its differential input voltage | [Sizing table](#sizing-table-from-scriptsgen_netlistpy) |
| Large cycle | The rail-limited two-lobe limit cycle of about 1.4–1.5 Vpp on V1. It coexists with the double scroll | [Behaviour classes](#behaviour-classes) |
| Lobe switch | A crossing of V1 from one side of `vcm` to the other, with hysteresis | [Behaviour classes](#behaviour-classes) |
| LVS | Layout versus schematic: a comparison of the netlist extracted from the layout with the reference netlist | [Status summary](#status-summary) |
| OTA | Operational transconductance amplifier: an amplifier with a differential voltage input and a current output | [Introduction](#tt_um_chua_analog_gf180-analog-chua-oscillator-with-a-static-8-bit-dac-tuned-r-gf180mcu-tt-gf26e) |
| Periodic window | A code at which the circuit switches lobes, but the sequence of V1 maxima repeats exactly. It is not chaotic | [Behaviour classes](#behaviour-classes) |
| PEX | Parasitic extraction. See extracted netlist | [Flow and files](#flow-and-files) |
| Schematic netlist | The reference netlist `netlist/tt_um_chua_analog_gf180.spice`, written by `scripts/gen_netlist.py`, without layout parasitics | [Simulation results](#simulation-results) |
| Seed | The random-number seed of one mismatch run. Each seed is one simulated chip | [Local mismatch](#local-mismatch) |
| Single scroll | A chaotic attractor on one side of `vcm` only, with no lobe switches | [Behaviour classes](#behaviour-classes) |
| Transmission gate | An NMOS and a PMOS transistor in parallel, with complementary gate signals. It conducts at any voltage between the rails | [Architecture](#architecture) |
| Unit device | An NMOS of W1/L8. Every current source except the buffer tails is an array of separate unit devices | [Architecture](#architecture) |
| `vcm` | The on-chip common-mode voltage, 0.6 × VDPWR. All core voltages are referred to it | [Architecture](#architecture) |
| XOR | A layer-by-layer geometric difference of two layouts | [Status summary](#status-summary) |
