#!/usr/bin/env python3
"""20 ms reruns of the chaotic cells of a sim_chua.py summary (corners, sweep or mismatch).
A 10 ms run can end before a trajectory locks onto a periodic orbit, so every cell that is not in a
terminal class after 10 ms (fixed point, stopped, large cycle, one-lobe periodic) is run again for
20 ms (classified over 6.7..20 ms).  Periodic windows, chaotic cells, "other" and simulation errors
are all rerun.  The rerun of the run <prefix>_<rest> has the tag <prefix>20_<rest>.
usage: rerun_20ms.py jobs <summary.json>             print sim_chua.py options, one cell per line
       rerun_20ms.py merge <summary.json> <out.json>  replace each cell by its 20 ms rerun"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(ROOT, "sim", "runs")
FINAL = ("fixed-point", "stopped", "large-cycle")


def tag20(tag):
    pre, rest = tag.split("_", 1)
    return f"{pre}20_{rest}"


d = json.load(open(sys.argv[2]))
if sys.argv[1] == "jobs":
    for r in d:
        terminal = r["cls"] in FINAL or (r["cls"].startswith("periodic-") and r["cls"] != "periodic-window")
        if not terminal:
            seed = f" --mm-seed {r['seed']}" if r.get("seed") is not None else ""
            print(f"--corner {r['corner']} --temp={int(r['temp'])} --vdd {r['vdd']:g} --code {r['code']}{seed} "
                  f"--tag {tag20(r['tag'])}")
else:
    out, n = [], 0
    for r in d:
        p = os.path.join(RUNS, tag20(r["tag"]), "result.json")
        if os.path.exists(p):
            out.append(json.load(open(p)))
            n += 1
        else:
            out.append(r)
    json.dump(out, open(sys.argv[3], "w"), indent=1)
    print(f"rerun_20ms: {len(out)} cells, {n} from 20 ms runs; wrote {sys.argv[3]}")
