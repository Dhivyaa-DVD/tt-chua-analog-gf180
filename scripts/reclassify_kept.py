#!/usr/bin/env python3
"""Apply the current classifier (chua_classify.py) to kept runs (sim/runs/<tag>/out.npy) without
simulating again, and update the class fields of their result.json.  The classification window
starts at the t0 of the run (stored in result.json; for older runs: --t0, default tstop / 3).
usage: reclassify_kept.py [--t0 SECONDS] <tag> [<tag> ...]"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chua_classify as sc  # noqa: E402

RUNS = os.path.join(os.path.dirname(HERE), "sim", "runs")
args = sys.argv[1:]
t0_arg = None
if args and args[0] == "--t0":
    t0_arg = float(args[1])
    args = args[2:]
for tag in args:
    wd = os.path.join(RUNS, tag)
    d = np.load(os.path.join(wd, "out.npy")).astype(float)
    r = json.load(open(os.path.join(wd, "result.json")))
    t0 = t0_arg if t0_arg is not None else r.get("t0", d[-1, 0] / 3)
    vcm = d[:, 4]
    new = sc.classify(d[:, 0], d[:, 1] - vcm, d[:, 2] - vcm, d[:, 3] - vcm, t0)
    old = r.get("cls")
    for k in ("switches", "period", "f_orbit_hz", "v1pp_tail", "v1_tail_mean"):
        r.pop(k, None)
    r.update(new, t0=t0)
    json.dump(r, open(os.path.join(wd, "result.json"), "w"), indent=1)
    print(f"{tag}: {old} -> {r['cls']}")
