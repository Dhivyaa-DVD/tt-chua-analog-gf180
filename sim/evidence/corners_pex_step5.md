# Time-step check of the non-chaotic corner cells, extracted netlist

Each cell of `sim/evidence/corners_pex.json` that is not chaotic (gear, largest step 20 ns) was run again for 20 ms with gear and a largest step of 5 ns, classified over 6.7 to 20 ms by `scripts/chua_classify.py`. Each cell gives the class and V1 peak-to-peak.

| corner | T [°C] | code | gear 20 ns | gear 5 ns |
|---|---|---|---|---|
| typical | -40 | 112 | periodic window, period 7, 0.334 Vpp | periodic window, period 7, 0.335 Vpp |
| typical | 85 | 176 | periodic window, period 2, 0.408 Vpp | double scroll, 0.440 Vpp **(differs)** |
| ff | 27 | 152 | periodic window, period 7, 0.437 Vpp | double scroll, 0.450 Vpp **(differs)** |
| ss | -40 | 128 | periodic window, period 14, 0.269 Vpp | periodic window, period 7, 0.268 Vpp **(differs)** |
| ss | -40 | 176 | periodic, one lobe, period 3, 0.192 Vpp | double scroll, 0.197 Vpp **(differs)** |
| ss | 85 | 176 | periodic window, period 3, 0.382 Vpp | periodic window, period 3, 0.382 Vpp |
| fs | 27 | 144 | periodic window, period 10, 0.396 Vpp | periodic window, period 10, 0.396 Vpp |
| sf | 27 | 112 | periodic window, period 10, 0.462 Vpp | periodic window, period 10, 0.462 Vpp |
| sf | 85 | 144 | periodic window, period 6, 0.501 Vpp | double scroll, 0.507 Vpp **(differs)** |

Same class and period at 5 ns: 4 of 9. Chaotic at 5 ns: 4 of 9.
