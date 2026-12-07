# Verifier audit of 5 random runs

Five runs drawn at random (Python `random.Random(20261207)`) from the job lists of every
transient stage except tstep, kick, long and confirm. An independent verifier ran them again with
`sim_chua.py jobs` (same netlist and options) and judged each class from its own plots (V1 over
the window, V1-V2 phase portrait, return map of successive V1 maxima) and its own numbers, not
from the classifier.

| Run | Recorded class | Rerun classifier | Verifier (waveforms) | Lobe switches | V1 (Vpp) | V2 (Vpp) | Maxima |
|---|---|---|---|---|---|---|---|
| stmm_typical_T27_s15_c128 | double scroll | double scroll | double scroll | 801 | 0.677 | 0.182 | 174 distinct, spread return map |
| stwin_typical_T-40_c184 | periodic window | periodic window (period 1) | periodic window, period 2 | 5266 | 0.542 | 0.233 | alternate 259.7 / 258.1 mV |
| stexc_typical_T27 (window from 6.5 ms) | double scroll | double scroll | double scroll | 1188 | 0.664 | 0.177 | 180 distinct, spread return map |
| stwin_ss_T-40_c255 | periodic window | periodic window (period 1) | periodic window, period 1 | 4942 | 0.478 | 0.206 | one value, T = 5.395 µs |
| stmm_ss_T-40_s112_c128 | double scroll | double scroll | double scroll | 862 | 0.447 | 0.109 | 126 distinct, spread return map |

Lobe switches are counted by the verifier with a ±20 mV hysteresis (the classifier uses ±40 mV).
Every rerun gives the recorded class, and the waveforms agree with every class. The supply
current of each rerun equals the recorded value. Classifier self-test: 7 of 7 fixtures.

Finding: the classifier reports period 1 for stwin_typical_T-40_c184. The two maxima of the
period-2 orbit differ by 1.7 mV, which is inside the periodicity tolerance (1 % of V1 peak-to-peak,
5.4 mV). The class (periodic window) is correct. The period numbers of near-symmetric windows can
be too small.
