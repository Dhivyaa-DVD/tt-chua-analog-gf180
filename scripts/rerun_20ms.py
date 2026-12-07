#!/usr/bin/env python3
"""20 ms reruns of the non-terminal cells of a sim_chua.py summary (corners, sweep or mismatch).
A 10 ms run can end before a trajectory locks onto a periodic orbit, so every cell that is not in a
terminal class after 10 ms (fixed point, stopped, large cycle, one-lobe periodic) is run again for
20 ms (classified over 6.7..20 ms).  Periodic windows, chaotic cells, "other" and simulation errors
are all rerun.  The rerun of the run <prefix>_<rest> has the tag <prefix>20_<rest>.
usage: rerun_20ms.py jobs <summary.json>             print sim_chua.py options, one cell per line
       rerun_20ms.py merge <summary.json> <out.json>  replace each cell by its 20 ms rerun
jobs lists every non-terminal cell, so a new rerun overwrites an old one.  With RESUME=1 it skips the
cells whose 20 ms rerun already has a result.json (only for the same netlist and settings).
merge fails (exit 1) if a non-terminal cell has no 20 ms result for the same corner, temperature,
supply, code and seed, or if that result is a simulation error.  jobs never lists a terminal cell;
merge uses a 20 ms result for it only if that result is newer than the 10 ms result (a 20 ms run
made by hand after the 10 ms run), so an old 20 ms run in the run directory is ignored.
The run directory is sim/runs, or $RUNS_DIR if set (pass the same directory to sim_chua.py --outdir)."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.environ.get("RUNS_DIR") or os.path.join(ROOT, "sim", "runs")
FINAL = ("fixed-point", "stopped", "large-cycle")


def tag20(tag):
    pre, rest = tag.split("_", 1)
    return f"{pre}20_{rest}"


def terminal(r):
    return r["cls"] in FINAL or (r["cls"].startswith("periodic-") and r["cls"] != "periodic-window")


def same_cell(a, b):
    return (a["corner"] == b["corner"] and float(a["temp"]) == float(b["temp"]) and
            float(a["vdd"]) == float(b["vdd"]) and int(a["code"]) == int(b["code"]) and a.get("seed") == b.get("seed"))


d = json.load(open(sys.argv[2]))
if sys.argv[1] == "jobs":
    resume = os.environ.get("RESUME") == "1"
    for r in d:
        done = os.path.exists(os.path.join(RUNS, tag20(r["tag"]), "result.json"))
        if not terminal(r) and not (resume and done):
            seed = f" --mm-seed {r['seed']}" if r.get("seed") is not None else ""
            print(f"--corner {r['corner']} --temp={int(r['temp'])} --vdd {r['vdd']:g} --code {r['code']}{seed} "
                  f"--tag {tag20(r['tag'])}")
else:
    out, n, bad = [], 0, []
    for r in d:
        p = os.path.join(RUNS, tag20(r["tag"]), "result.json")
        r20 = json.load(open(p)) if os.path.exists(p) else None
        ok = (r20 is not None and same_cell(r, r20) and r20.get("cls") not in ("sim-error", "error") and
              abs(float(r20.get("tstop", 0)) - 20e-3) < 1e-9)
        if ok and terminal(r):
            p10 = os.path.join(RUNS, r["tag"], "result.json")
            ok = os.path.exists(p10) and os.path.getmtime(p) > os.path.getmtime(p10)
        if ok:
            out.append(r20)
            n += 1
        elif terminal(r):
            out.append(r)
        else:
            bad.append(tag20(r["tag"]))
            out.append(r)
    if bad:
        print(f"rerun_20ms: {len(bad)} non-terminal cells have no valid 20 ms result: {' '.join(bad)}", file=sys.stderr)
        sys.exit(1)
    json.dump(out, open(sys.argv[3], "w"), indent=1)
    print(f"rerun_20ms: {len(out)} cells, {n} from 20 ms runs; wrote {sys.argv[3]}")
