#!/usr/bin/env python3
"""Time-step convergence table for the extracted-netlist corner runs.
Reads sim/runs/conv/conv_<corner>_T<temp>_c<code>_<method>_<tmax>/result.json (written by
scripts/pex_sims.sh conv) and writes sim/evidence/timestep_convergence.md.
usage: report_convergence.py [run dir, default sim/runs/conv]"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETS = [("gear", "5n"), ("gear", "20n"), ("trap", "20n"), ("gear", "100n")]
REF = ("gear", "5n")


def short(r):
    c = r["cls"]
    if c == "periodic-window":
        return f"periodic window, period {r['period']}"
    if c.startswith("periodic-"):
        return f"periodic, one lobe, period {r['period']}"
    if c == "stopped":
        return f"stopped at {r['v1_tail_mean']*1e3:+.1f} mV"
    return c.replace("-", " ")


runs = {}
CONV = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "sim", "runs", "conv")
for f in glob.glob(os.path.join(CONV, "*", "result.json")):
    r = json.load(open(f))
    m = re.match(r"conv_(\w+?)_T(-?\d+)_c(\d+)_(gear|trap)_(\w+)$", r["tag"])
    runs[(m.group(1), int(m.group(2)), int(m.group(3)), m.group(4), m.group(5))] = r
cases = sorted({k[:3] for k in runs}, key=lambda k: (k[2], k[0], k[1]))
L = ["# Time-step convergence, extracted netlist", "",
     "Merged extracted netlist (`netlist/tt_um_chua_analog_gf180_pex_sim.spice`), 10 ms runs, classified "
     "over 3.3 to 10 ms by `scripts/chua_classify.py`. Each cell gives the class and V1 peak-to-peak. "
     "The reference is gear integration with a largest time step of 5 ns.", "",
     "| corner | T [°C] | code | " + " | ".join(f"{m} {t}" for m, t in SETS) + " |",
     "|---|---|---|" + "---|" * len(SETS)]
agree = {s: 0 for s in SETS}
n = 0
for k in cases:
    ref = runs.get(k + REF)
    cells = []
    for s in SETS:
        r = runs.get(k + s)
        if r is None:
            cells.append("-")
            continue
        same = ref is not None and r["cls"] == ref["cls"] and r.get("period") == ref.get("period")
        if ref is not None:
            agree[s] += same
        cells.append(f"{short(r)}, {r['v1pp']:.3f} Vpp" + ("" if same or s == REF or ref is None else " **(differs)**"))
    n += ref is not None
    L.append(f"| {k[0]} | {k[1]} | {k[2]} | " + " | ".join(cells) + " |")
L += ["", "Cases with the same class and period as the 5 ns reference: " +
      ", ".join(f"{m} {t}: {agree[(m, t)]} of {n}" for m, t in SETS if (m, t) != REF) + "."]
out = os.path.join(ROOT, "sim", "evidence", "timestep_convergence.md")
open(out, "w").write("\n".join(L) + "\n")
print("\n".join(L))
