## How it works

This is a transistor-level Chua circuit, the classic chaotic "double scroll" oscillator. It is built
from operational transconductance amplifiers (OTAs) and MOS gate capacitors. All signals are
voltages around an on-chip common mode `vcm` of 0.6 × VDPWR (1.98 V at 3.3 V).

- **C1, C2:** MOS capacitors of 4 pF and 40 pF.
- **Inductor:** a gyrator made of two OTAs (transconductance 10.6 µS and 32.7 µS) and a 5.2 pF
  capacitor. The capacitor voltage `VL` is proportional to the inductor current.
- **Coupling resistor R:** two cross-connected OTAs. Their conductance G = 1/R is set by the bias
  current, which comes from an 8-bit binary-weighted current DAC driven by `ui_in[7:0]`. The DAC
  adds 128 always-on unit cells, so the bias current is proportional to 128 + code. Every DAC cell
  is built from the same unit transistor, so the bit weights are matched.
- **Chua diode:** two OTAs with positive feedback. One saturates at about 0.24 V and sets the outer
  slope. The other, a weak-inversion pair, makes the inner breakpoint at about 0.12 V.
- **Outputs:** three unity-gain buffers drive V1, V2 and VL to the analog pins.

**No clock is required; the DAC is static.** Each `ui_in` bit drives an NMOS current-steering
pair directly. A static inverter drives the complementary transistor, so the cell current always
flows somewhere. There is no latch and no register. A code change takes effect at once. In
simulation the oscillator keeps running through code changes, including glitchy multi-bit
transitions.

`rst_n` low connects V1, V2 and VL to `vcm` through CMOS transmission gates. When `rst_n` is
released, the circuit starts from the origin and grows into the attractor.

## How to test

The chaotic window depends on the chip. Local transistor mismatch moves it by several codes, so a
fixed code such as 128 is not chaotic on every chip. Sweep the code on each chip to find the
double scroll.

1. Connect `ua[0]` (V1) and `ua[1]` (V2) to an oscilloscope in X-Y mode. Use 10× probes.
2. Set `ui_in` to 128 (0x80).
3. Hold `rst_n` low for at least 20 µs, then release it.
4. Look for the double scroll: two spirals, with V1 about ±0.2 V around 1.98 V. The spiral
   frequency is about 165 kHz at room temperature (130–222 kHz over process and temperature).
5. If you see a single spiral, a small closed loop, or a large square loop, change the code by 8
   and do steps 3 and 4 again. Typical behavior against code at 27 °C:

   | Codes | Behavior |
   |---|---|
   | 0..64 | fixed point or a periodic single-lobe oscillation |
   | 72..200 | double scroll. Some codes can be small periodic windows, depending on the chip and the temperature |
   | 208..255 | large rail-limited limit cycle |

   These ranges come from simulation of the schematic netlist in steps of 8 codes. On a real chip
   they move by 30 codes or more. In simulation with local mismatch, the double scroll was found between codes 96 and 176
   on every simulated chip. None of the three codes run on all 16 chips (128, 152, 176) was
   chaotic on all of them.

6. If the circuit is on the large, nearly square limit cycle (about 1.5 Vpp on V1), pulse
   `rst_n` low. That limit cycle coexists with the double scroll, and the reset restarts the
   circuit from the origin.

Use `ua[2]` (VL) for the inductor-current projection, for example V1 against VL.

### Output load limits

The analog pins are driven by small on-chip followers through the Tiny Tapeout analog multiplexer
(about 500 Ω). They cannot drive a heavy load.

- Use 10× probes (10 MΩ, about 15 pF). The gain to the pad is then 0.99.
- Do not load a pin with less than about 1 MΩ. A 1× probe (1 MΩ, 100 pF) reduces the V2 amplitude
  to about 0.83 of the internal value. A 10 kΩ load collapses the output.
- Keep the cable capacitance low.

### Bias pin ua[3]

`ua[3]` is the bias node `vbn` (about 0.82 V). Leave it open, or observe it with a high-impedance
probe. A current of a few µA into or out of `ua[3]` scales all currents, and with them the
frequency and the breakpoints. Never drive `ua[3]` above VDPWR or below VGND.

## External hardware

An oscilloscope with X-Y mode and 10× probes on `ua[0]` and `ua[1]`. Optionally a third channel
on `ua[2]`.
