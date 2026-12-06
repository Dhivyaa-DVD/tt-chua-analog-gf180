# Classifier check: stopped trajectories

The classifier in `scripts/sim_chua.py` tests the amplitude of the last 10 % of the classification window before the periodicity test. A trajectory at rest has a constant sequence of V1 maxima, which the periodicity test would accept as period 1.

Test input: the extracted netlist as written before the unit correction (`.option scale=5n`), gear integration with a largest time step of 100 ns, 10 ms runs. These settings stop the trajectory on an unstable equilibrium in two corner runs. The old classifier reported both runs as periodic windows with period 1.

| run | class | V1 in the window [Vpp] | V1 in the last 10 % [mVpp] | V1 at rest [mV from vcm] | at rest from [ms] |
|---|---|---|---|---|---|
| fs -40 °C, code 176 | stopped | 0.248 | 0.08 | -88.6 | 8.01 |
| sf 85 °C, code 184 | stopped | 0.443 | 0.38 | -151.4 | 9.22 |

With the corrected netlist and a largest time step of 20 ns, both runs oscillate: see `sim/evidence/timestep_convergence.md`.
