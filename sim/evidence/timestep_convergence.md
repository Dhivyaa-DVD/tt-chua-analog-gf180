# Time-step convergence, extracted netlist

Merged extracted netlist (`netlist/tt_um_chua_analog_gf180_pex_sim.spice`), 10 ms runs, classified over 3.3 to 10 ms by `scripts/sim_chua.py`. Each cell gives the class and V1 peak-to-peak. The reference is gear integration with a largest time step of 5 ns.

| corner | T [°C] | code | gear 5n | gear 20n | trap 20n | gear 100n |
|---|---|---|---|---|---|---|
| ff | 27 | 96 | double scroll, 0.566 Vpp | double scroll, 0.566 Vpp | double scroll, 0.566 Vpp | double scroll, 0.565 Vpp |
| typical | 27 | 104 | periodic window, period 9, 0.480 Vpp | periodic window, period 9, 0.480 Vpp | periodic window, period 9, 0.480 Vpp | periodic window, period 9, 0.480 Vpp |
| fs | -40 | 112 | double scroll, 0.332 Vpp | double scroll, 0.332 Vpp | double scroll, 0.332 Vpp | double scroll, 0.332 Vpp |
| ff | -40 | 128 | periodic window, period 6, 0.361 Vpp | periodic window, period 6, 0.361 Vpp | periodic window, period 6, 0.361 Vpp | double scroll, 0.361 Vpp **(differs)** |
| fs | -40 | 128 | periodic window, period 7, 0.306 Vpp | periodic window, period 7, 0.306 Vpp | periodic window, period 7, 0.306 Vpp | double scroll, 0.306 Vpp **(differs)** |
| typical | 27 | 128 | double scroll, 0.430 Vpp | double scroll, 0.430 Vpp | double scroll, 0.430 Vpp | double scroll, 0.430 Vpp |
| fs | -40 | 176 | periodic window, period 4, 0.235 Vpp | periodic window, period 4, 0.235 Vpp | periodic window, period 4, 0.235 Vpp | double scroll, 0.237 Vpp **(differs)** |
| sf | 85 | 184 | periodic window, period 2, 0.416 Vpp | periodic window, period 2, 0.416 Vpp | periodic window, period 2, 0.416 Vpp | double scroll, 0.430 Vpp **(differs)** |

Cases with the same class and period as the 5 ns reference: gear 20n: 8 of 8, trap 20n: 8 of 8, gear 100n: 4 of 8.
