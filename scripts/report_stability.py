#!/usr/bin/env python3
"""Tables for the stability evidence in sim/evidence/stability/ (from scripts/stability_sims.sh).

  report_stability.py [--dir sim/evidence/stability] [--tag new] [--out <dir>/<tag>_report.md]

Class letters: D double scroll, S single scroll, P periodic (period-k or periodic window),
F fixed point, 0 stopped, L large cycle (a node within 0.3 V of a rail, or V2 above 0.4 Vpp),
X simulation error or other.
"""
import argparse
import glob
import json
import os
from collections import defaultdict

CHAOS = ("double-scroll", "single-scroll")
ORDER = ["typical", "ff", "ss", "fs", "sf"]


def letter(c):
    if c == "double-scroll":
        return "D"
    if c == "single-scroll":
        return "S"
    if c.startswith("periodic"):
        return "P"
    return {"fixed-point": "F", "stopped": "0", "large-cycle": "L"}.get(c, "X")


def load(p):
    d = json.load(open(p))
    return d["runs"] if isinstance(d, dict) and "runs" in d else d


def ckey(r):
    return (ORDER.index(r["corner"]) if r["corner"] in ORDER else 9, float(r["temp"]))


def windows(codes, chaotic):
    """Longest run of consecutive sweep codes that are chaotic: (first, last, width in codes)."""
    best, cur = None, []
    for c in codes:
        if chaotic.get(c):
            cur.append(c)
            if best is None or len(cur) > len(best):
                best = list(cur)
        else:
            cur = []
    if not best:
        return None
    step = codes[1] - codes[0] if len(codes) > 1 else 1
    return best[0], best[-1], best[-1] - best[0] + step


def grid(runs, col, title, out):
    cols = sorted({r[col] for r in runs})
    rows = defaultdict(dict)
    for r in runs:
        rows[(r["corner"], r["temp"])][r[col]] = r
    out.append(f"| Corner | Temp (°C) | " + " | ".join(str(c) for c in cols) + " |")
    out.append("|---|---|" + "---|" * len(cols))
    for k in sorted(rows, key=lambda k: ckey(dict(corner=k[0], temp=k[1]))):
        out.append(f"| {k[0]} | {k[1]:g} | " + " | ".join(letter(rows[k][c]["cls"]) if c in rows[k] else "" for c in cols) + " |")
    n = len(runs)
    nd = sum(r["cls"] == "double-scroll" for r in runs)
    nl = sum(r["cls"] == "large-cycle" for r in runs)
    out.append(f"\n{title}: {nd} of {n} runs are double scroll, {nl} are large cycles.\n")
    return rows, cols


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="sim/evidence/stability")
    ap.add_argument("--tag", default="new")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    E, T = a.dir, a.tag
    out = [f"# Stability evidence, tag `{T}`", "", __doc__.split("\n\n")[2].strip(), ""]

    f = f"{E}/{T}_corner128.json"
    if os.path.exists(f):
        runs = load(f)
        out += ["## Code 128, 15 corners, VDPWR 3.0/3.3/3.6 V", ""]
        grid(runs, "vdd", "Code 128", out)

    f = f"{E}/{T}_window.json"
    if os.path.exists(f):
        runs = load(f)
        out += ["## Code sweep, 15 corners at 3.3 V", ""]
        rows, cols = grid(runs, "code", "Sweep", out)
        out += ["| Corner | Temp (°C) | Longest chaotic window | Width (codes) |", "|---|---|---|---|"]
        common = set(cols)
        for k in sorted(rows, key=lambda k: ckey(dict(corner=k[0], temp=k[1]))):
            ch = {c: rows[k][c]["cls"] in CHAOS for c in cols if c in rows[k]}
            common &= {c for c, v in ch.items() if v}
            w = windows(cols, ch)
            out.append(f"| {k[0]} | {k[1]:g} | " + (f"{w[0]}..{w[1]} | {w[2]}" if w else "none | 0") + " |")
        out.append(f"\nCodes chaotic in every corner: {', '.join(map(str, sorted(common))) or 'none'}.\n")

    for f in sorted(glob.glob(f"{E}/{T}_basin_*.json")):
        runs = load(f)
        r0 = runs[0]
        out += [f"## Basin scan, code 128, {r0['corner']} {r0['temp']:g} °C", "",
                "| Initial offset dV1, dV2, dVL (V) | Class | V1 (Vpp) | V2 (Vpp) | VL (Vpp) |", "|---|---|---|---|---|"]
        for r in runs:
            out.append(f"| {r.get('ic')} | {letter(r['cls'])} | {r.get('v1pp', 0):.3f} | {r.get('v2pp', 0):.3f} | {r.get('vlpp', 0):.3f} |")
        out.append(f"\n{sum(r['cls'] == 'double-scroll' for r in runs)} of {len(runs)} starts reach the double scroll; "
                   f"{sum(r['cls'] == 'large-cycle' for r in runs)} reach a large cycle.\n")

    f = f"{E}/{T}_noreset.json"
    if os.path.exists(f):
        out += ["## Power-up without reset, 15 corners", ""]
        grid(load(f), "code", "Power-up without reset", out)

    ex = sorted(glob.glob(f"{E}/{T}_exc_*.json")) + sorted(glob.glob(f"{E}/{T}_walk_*.json"))
    if ex:
        out += ["## Code excursions (class after return to code 128)", "",
                "| Run | Class | V1 (Vpp) | V2 (Vpp) |", "|---|---|---|---|"]
        for f in ex:
            for r in load(f):
                out.append(f"| {os.path.basename(f)[len(T) + 1:-5]} | {letter(r['cls'])} | {r.get('v1pp', 0):.3f} | {r.get('v2pp', 0):.3f} |")
        out.append("")

    mm = sorted(glob.glob(f"{E}/{T}_mm_*.json"))
    base = [f for f in mm if "_trim_" not in f]
    trim = {}
    for f in mm:
        if "_trim_" in f:
            for r in load(f):
                trim.setdefault((r["corner"], r["temp"], r["seed"]), {})[r["code"]] = r["cls"] in CHAOS
    if base:
        out += ["## Local mismatch, code 128", "",
                "| Corner | Temp (°C) | Seeds | Chaotic at 128 | Large cycles | Seeds with no chaotic code |", "|---|---|---|---|---|---|"]
        for f in base:
            runs = load(f)
            r0 = runs[0]
            ch = [r for r in runs if r["cls"] in CHAOS]
            bad = [r["seed"] for r in runs if r["cls"] not in CHAOS
                   and not any(trim.get((r["corner"], r["temp"], r["seed"]), {}).values())]
            out.append(f"| {r0['corner']} | {r0['temp']:g} | {len(runs)} | {len(ch)} ({100 * len(ch) / len(runs):.0f} %) | "
                       f"{sum(r['cls'] == 'large-cycle' for r in runs)} | {', '.join(map(str, bad)) or 'none'} |")
        out.append("")
        if trim:
            out += ["Seeds not chaotic at code 128, swept over codes 96..176:", "",
                    "| Corner | Temp (°C) | Seed | Chaotic codes |", "|---|---|---|---|"]
            for (c, t, s), d in sorted(trim.items(), key=lambda x: (ckey(dict(corner=x[0][0], temp=x[0][1])), x[0][2])):
                out.append(f"| {c} | {t:g} | {s} | {', '.join(str(k) for k in sorted(d) if d[k]) or 'none'} |")
            out.append("")

    pr = [("persist40", "40 ms at code 128"), ("kick_ref", "8 ms reference, code 128"), ("kick", "8 ms, 1 nA kick at 4 ms, code 128"),
          ("pkick_ref", "8 ms reference, periodic code"), ("pkick", "8 ms, 1 nA kick at 4 ms, periodic code")]
    rows = [(d, load(f"{E}/{T}_{k}.json")[0]) for k, d in pr if os.path.exists(f"{E}/{T}_{k}.json")]
    if rows:
        out += ["## Persistence and kick sensitivity", "", "| Run | Class | Switches | V1 (Vpp) |", "|---|---|---|---|"]
        for d, r in rows:
            out.append(f"| {d} | {letter(r['cls'])} | {r.get('switches')} | {r.get('v1pp', 0):.3f} |")
        out.append("")
    if os.path.exists(f"{E}/{T}_kick_divergence.json"):
        kd = json.load(open(f"{E}/{T}_kick_divergence.json"))
        out += ["| Pair | Largest V1 difference after the kick (mV) | Difference at the end (mV) |", "|---|---|---|"]
        for k, v in kd.items():
            out.append(f"| {k} | {1e3 * v['max_dv1']:.1f} | {1e3 * v['end_dv1']:.1f} |")
        out.append("")

    f = f"{E}/{T}_dac_mc.json"
    if os.path.exists(f):
        s = json.load(open(f))["summary"]
        out += ["## DAC under mismatch", "",
                f"{s['monotonic']} of {s['seeds'] - s['errors']} seeds are monotonic ({s['corner']} {s['temp']:g} °C). "
                f"Worst DNL {s['worst_dnl_lsb']:.2f} LSB, worst direct carry step {s['worst_direct_step_lsb']:.2f} LSB, "
                f"worst additivity error {s['worst_additivity_err_lsb']:.2f} LSB.", ""]

    p = a.out or f"{E}/{T}_report.md"
    open(p, "w").write("\n".join(out) + "\n")
    print(p)


if __name__ == "__main__":
    main()
