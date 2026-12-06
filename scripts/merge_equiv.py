#!/usr/bin/env python3
"""Compare two kept runs (full vs merged extracted netlist): waveform difference and results.
usage: merge_equiv.py <run_dir_full> <run_dir_merged>"""
import json
import os
import sys
import numpy as np

a, b = (np.load(os.path.join(d, "out.npy")).astype(float) for d in sys.argv[1:3])
n = min(len(a), len(b))
print(f"full: {sys.argv[1]}  merged: {sys.argv[2]}")
for i, nm in ((1, "V1"), (2, "V2"), (3, "VL")):
    d = np.abs((a[:n, i] - a[:n, 4]) - (b[:n, i] - b[:n, 4]))
    pp = np.ptp(a[n // 2:n, i] - a[n // 2:n, 4])
    print(f"{nm}-vcm: max |full - merged| over the run = {d.max()*1e3:.4f} mV (signal {pp*1e3:.0f} mVpp)")
for d in sys.argv[1:3]:
    r = json.load(open(os.path.join(d, "result.json")))
    print(os.path.basename(d), {k: r.get(k) for k in ("cls", "period", "v1pp", "v2pp", "fspec_hz", "idd", "vbn", "vcm")})
