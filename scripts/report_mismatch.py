#!/usr/bin/env python3
"""Summarize the mismatch runs (scripts/mismatch_sims.sh) into sim/mismatch.md (+ code maps); run_all.sh copies them to sim/evidence/."""
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "sim")
CH = ("double-scroll", "single-scroll")
stage1 = []
for f in ("mm_tt27.json", "mm_ssm40.json"):
    p = os.path.join(S, f)
    if os.path.exists(p):
        stage1 += json.load(open(p))
json.dump(stage1, open(os.path.join(S, "mm_stage1.json"), "w"), indent=1)
rep = os.path.join(ROOT, "scripts", "report_sweep.py")
subprocess.run([sys.executable, rep, os.path.join(S, "mm_stage1.json"), os.path.join(S, "mismatch_stage1"),
                "Mismatch: codes 128, 152, 176, schematic netlist, 10 ms runs, 20 ms for every run that is not in a terminal class after 10 ms"], check=True)
trim = []
for p in sorted(glob.glob(os.path.join(S, "mm_trim_*.json"))):
    trim += json.load(open(p))
L = ["# Local mismatch (PDK sw_stat_mismatch = 1)", "",
     "Schematic netlist; every m = N device is one instance with par = N, so its mismatch is that of "
     "N independent unit devices.  10 ms runs, classified over 3.3..10 ms.  Every run that is not in a terminal class after 10 ms (fixed point, stopped, large cycle, one-lobe periodic) was run again for 20 ms (classified over 6.7..20 ms), and the 20 ms result is used.", ""]
for corner, temp in (("typical", 27), ("ss", -40)):
    rs = [r for r in stage1 if r["corner"] == corner and r["temp"] == temp]
    if not rs:
        continue
    seeds = sorted({r["seed"] for r in rs})
    L.append(f"## {corner}, {temp} °C: {len(seeds)} seeds")
    L.append("")
    for code in sorted({r["code"] for r in rs}):
        c = [r for r in rs if r["code"] == code]
        n = sum(r["cls"] in CH for r in c)
        other = ", ".join(f"seed {r['seed']}: {r['cls']}" for r in c if r["cls"] not in CH)
        L.append(f"- Code {code}: chaotic for {n} of {len(c)} seeds" + (f" ({other})." if other else "."))
    bad = sorted({r["seed"] for r in rs if r["cls"] not in CH})
    L.append(f"- Seeds with at least one non-chaotic code of the three: {len(bad)} of {len(seeds)}"
             + (f" ({', '.join(map(str, bad))})." if bad else "."))
    if bad:
        for sd in bad:
            t = [r for r in trim if r["seed"] == sd and r["corner"] == corner and r["temp"] == temp]
            ch = sorted(r["code"] for r in t if r["cls"] in CH)
            ch += sorted(r["code"] for r in rs if r["seed"] == sd and r["cls"] in CH)
            L.append(f"  - Seed {sd}: chaotic codes found in the trim sweep 96..240 step 16 and the three "
                     f"codes: {', '.join(map(str, sorted(set(ch)))) or 'none'}.")
    L.append("")
L.append("Code maps: `sim/evidence/mismatch_stage1.md`" + (", `sim/evidence/mismatch_trim.md`." if trim else "."))
if trim:
    json.dump(trim, open(os.path.join(S, "mm_trim.json"), "w"), indent=1)
    subprocess.run([sys.executable, rep, os.path.join(S, "mm_trim.json"), os.path.join(S, "mismatch_trim"),
                    "Mismatch trim sweep, codes 96..240 step 16, 10 ms runs, 20 ms for every run that is not in a terminal class after 10 ms"], check=True)
open(os.path.join(S, "mismatch.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
