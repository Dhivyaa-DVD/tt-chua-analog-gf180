#!/usr/bin/env python3
"""Apply the current classifier (chua_classify.py) to kept runs (<runs>/<tag>/out.npy) without
simulating again, and update the class fields of their result.json.  The classification window
starts at the t0 of the run (stored in result.json).  Older runs have no t0: give --t0, or the
default is t_end / 3, which is wrong for a run made with --tsettle.
Runs written before result.json carried tstop and t_end get them from tb.sp and out.npy; a run
that ended before 0.98 tstop is reported as sim-error, as in sim_chua.py.
usage: reclassify_kept.py [--runs DIR] [--t0 SECONDS] [--summary OUT.json] <tag> [<tag> ...]
  --runs     run directory (default sim/runs)
  --summary  also write the updated results, in the order of the tags, as a summary list
             (the format of sim_chua.py --summary)"""
import argparse
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chua_classify as sc  # noqa: E402

SCALE = {"f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "": 1.0}


def tstop_from_tb(wd):
    """tstop of the .tran line in tb.sp, or None."""
    p = os.path.join(wd, "tb.sp")
    if not os.path.exists(p):
        return None
    m = re.search(r"^\s*tran\s+\S+\s+([0-9.eE+-]+)([fpnum]?)", open(p).read(), re.M)
    return float(m.group(1)) * SCALE[m.group(2)] if m else None


ap = argparse.ArgumentParser()
ap.add_argument("--runs", default=os.path.join(os.path.dirname(HERE), "sim", "runs"))
ap.add_argument("--t0", type=float, default=None)
ap.add_argument("--summary", default=None)
ap.add_argument("tags", nargs="+")
a = ap.parse_args()
out = []
for tag in a.tags:
    wd = os.path.join(a.runs, tag)
    d = np.load(os.path.join(wd, "out.npy")).astype(float)
    r = json.load(open(os.path.join(wd, "result.json")))
    t0 = a.t0 if a.t0 is not None else r.get("t0", d[-1, 0] / 3)
    vcm = d[:, 4]
    new = sc.classify(d[:, 0], d[:, 1] - vcm, d[:, 2] - vcm, d[:, 3] - vcm, t0)
    old = r.get("cls")
    for k in ("switches", "period", "f_orbit_hz", "v1pp_tail", "v1_tail_mean", "periodic_from_s",
              "switches_periodic", "npeaks", "fpeak_hz", "fspec_hz", "fspiral_hz"):
        r.pop(k, None)
    r.update(new, t0=t0)
    r.setdefault("t_end", float(d[-1, 0]))
    if "tstop" not in r and tstop_from_tb(wd):
        r["tstop"] = tstop_from_tb(wd)
    if r.get("tstop") and r["t_end"] < 0.98 * r["tstop"]:
        r["cls"] = "sim-error"
    json.dump(r, open(os.path.join(wd, "result.json"), "w"), indent=1)
    out.append(r)
    print(f"{tag}: {old} -> {r['cls']}")
if a.summary:
    json.dump(out, open(a.summary, "w"), indent=1)
    print(f"{len(out)} results written to {a.summary}")
