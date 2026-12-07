# Time-step convergence, extracted netlist

Merged extracted netlist (`netlist/tt_um_chua_analog_gf180_pex_sim.spice`), 10 ms runs, classified over 3.3 to 10 ms by `scripts/chua_classify.py`. Each cell gives the class and V1 peak-to-peak. The reference is gear integration with a largest time step of 5 ns.

| corner | T [°C] | code | gear 5n | gear 20n | trap 20n | gear 100n |
|---|---|---|---|---|---|---|
| ff | 27 | 96 | double scroll, 0.565 Vpp | double scroll, 0.565 Vpp | double scroll, 0.565 Vpp | double scroll, 0.565 Vpp |
| typical | 27 | 104 | double scroll, 0.479 Vpp | double scroll, 0.479 Vpp | double scroll, 0.479 Vpp | double scroll, 0.479 Vpp |
| fs | -40 | 112 | double scroll, 0.332 Vpp | double scroll, 0.332 Vpp | double scroll, 0.332 Vpp | double scroll, 0.331 Vpp |
| ff | -40 | 128 | double scroll, 0.361 Vpp | double scroll, 0.361 Vpp | double scroll, 0.361 Vpp | double scroll, 0.361 Vpp |
| fs | -40 | 128 | double scroll, 0.306 Vpp | double scroll, 0.306 Vpp | double scroll, 0.306 Vpp | periodic window, period 8, 0.305 Vpp **(differs)** |
| ss | -40 | 128 | periodic window, period 7, 0.268 Vpp | periodic window, period 14, 0.269 Vpp **(differs)** | periodic window, period 14, 0.269 Vpp **(differs)** | periodic window, period 7, 0.268 Vpp |
| typical | 27 | 128 | double scroll, 0.430 Vpp | double scroll, 0.430 Vpp | double scroll, 0.430 Vpp | double scroll, 0.429 Vpp |
| fs | -40 | 176 | double scroll, 0.237 Vpp | double scroll, 0.237 Vpp | double scroll, 0.237 Vpp | double scroll, 0.237 Vpp |
| ss | -40 | 176 | double scroll, 0.197 Vpp | periodic, one lobe, period 3, 0.197 Vpp **(differs)** | double scroll, 0.197 Vpp | double scroll, 0.198 Vpp |
| typical | 85 | 176 | double scroll, 0.440 Vpp | periodic window, period 2, 0.408 Vpp **(differs)** | double scroll, 0.440 Vpp | double scroll, 0.440 Vpp |
| sf | 85 | 184 | double scroll, 0.429 Vpp | double scroll, 0.429 Vpp | double scroll, 0.429 Vpp | double scroll, 0.429 Vpp |

Cases with the same class and period as the 5 ns reference: gear 20n: 8 of 11, trap 20n: 10 of 11, gear 100n: 10 of 11.
