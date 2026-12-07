#!/usr/bin/env python3
"""Time-step check of the non-chaotic corner cells: each cell of a corner summary that is not chaotic
(written by scripts/pex_sims.sh corners, gear 20 ns) against its 20 ms run with gear 5 ns (tag
p5n_<corner>_T<temp>_c<code>, written by scripts/pex_sims.sh step5).
usage: report_step5.py jobs <corners_pex.json>                 print sim_chua.py options, one cell per line
       report_step5.py report <corners_pex.json> <run dir> <out.md>"""
import json
import os
import sys

CHAOTIC = ("double-scroll", "single-scroll")


def tag(r):
    return f"p5n_{r['corner']}_T{int(r['temp'])}_c{r['code']}"


def short(r):
    c = r["cls"]
    if c == "periodic-window":
        return f"periodic window, period {r['period']}"
    if c.startswith("periodic-"):
        return f"periodic, one lobe, period {r['period']}"
    return c.replace("-", " ")


cells = [r for r in json.load(open(sys.argv[2])) if r["cls"] not in CHAOTIC]
if sys.argv[1] == "jobs":
    for r in cells:
        print(f"--corner {r['corner']} --temp={int(r['temp'])} --vdd {r['vdd']:g} --code {r['code']} --tag {tag(r)}")
    sys.exit(0)
L = ["# Time-step check of the non-chaotic corner cells, extracted netlist", "",
     "Each cell of `sim/evidence/corners_pex.json` that is not chaotic (gear, largest step 20 ns) was run "
     "again for 20 ms with gear and a largest step of 5 ns, classified over 6.7 to 20 ms by "
     "`scripts/chua_classify.py`. Each cell gives the class and V1 peak-to-peak.", "",
     "| corner | T [°C] | code | gear 20 ns | gear 5 ns |", "|---|---|---|---|---|"]
same = chaos = 0
missing = []
for r in cells:
    p = os.path.join(sys.argv[3], tag(r), "result.json")
    if not os.path.exists(p):
        missing.append(tag(r))
        continue
    q = json.load(open(p))
    ok = q["cls"] == r["cls"] and q.get("period") == r.get("period")
    same += ok
    chaos += q["cls"] in CHAOTIC
    mark = "" if ok else " **(differs)**"
    L.append(f"| {r['corner']} | {int(r['temp'])} | {r['code']} | {short(r)}, {r['v1pp']:.3f} Vpp | "
             f"{short(q)}, {q['v1pp']:.3f} Vpp{mark} |")
n = len(cells) - len(missing)
L += ["", f"Same class and period at 5 ns: {same} of {n}. Chaotic at 5 ns: {chaos} of {n}."]
if missing:
    L.append(f"Missing 5 ns runs: {', '.join(missing)}.")
open(sys.argv[4], "w").write("\n".join(L) + "\n")
print(f"wrote {sys.argv[4]}")
