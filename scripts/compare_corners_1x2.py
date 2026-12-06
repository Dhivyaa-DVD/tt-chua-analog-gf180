#!/usr/bin/env python3
"""Extracted-netlist corners of the 1x2 layout against the 2x2 layout.

Both sides: the merged extracted netlist (ext2spice scale off), gear, largest time step 20 ns,
10 ms runs classified over 3.3..10 ms with the classifier of scripts/sim_chua.py.
The 1x2 runs are re-classified from their kept waveforms (out.npy), so both sides use the same
classifier version.

usage: compare_corners_1x2.py <1x2 runs dir> <2x2 corners json or runs dir[,...]> <out.md> [out.json]
"""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim_chua as sc  # noqa: E402

AB = {"fixed-point": ".", "stopped": "x", "single-scroll": "s", "double-scroll": "D",
      "periodic-window": "w", "large-cycle": "L", "transient/other": "?"}
CORNERS = ["typical", "ff", "ss", "fs", "sf"]
TEMPS = [-40.0, 27.0, 85.0]


def ab(cls):
    if cls.startswith("periodic-") and cls != "periodic-window":
        return "p"
    return AB.get(cls, "?")


def load_1x2(d):
    out = {}
    for rd in sorted(glob.glob(os.path.join(d, "*", "result.json"))):
        r = json.load(open(rd))
        npy = os.path.join(os.path.dirname(rd), "out.npy")
        if os.path.exists(npy):
            x = np.load(npy).astype(float)
            t, vcm = x[:, 0], x[:, 4]
            c = sc.classify(t, x[:, 1] - vcm, x[:, 2] - vcm, x[:, 3] - vcm, 10e-3 / 3)
            r.update({k: v for k, v in c.items()})
        out[(r["corner"], float(r["temp"]), int(r["code"]))] = r
    return out


def load_2x2(paths):
    """Comma-separated list of corner json files or runs dirs (pexcor_*); a later entry does not
    replace a run that an earlier entry already has."""
    out = {}
    for p in paths.split(","):
        if os.path.isdir(p):
            rs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(p, "pexcor_*", "result.json")))]
        else:
            rs = json.load(open(p))
        for r in rs:
            out.setdefault((r["corner"], float(r["temp"]), int(r["code"])), r)
    return out


def main():
    a, b = load_1x2(sys.argv[1]), load_2x2(sys.argv[2])
    codes = sorted({k[2] for k in a})
    L = ["# Extracted-netlist corners: 1x2 layout against the 2x2 layout", "",
         "Both layouts: merged extracted netlist (`ext2spice scale off`), gear, largest time step 20 ns, "
         "10 ms runs, class over 3.3–10 ms. Each cell: 1x2 / 2x2 (`D` double scroll, `s` single scroll, "
         "`w` periodic window, `p` periodic, `L` large cycle, `x` stopped, `.` fixed point).", "",
         "| corner | T [°C] | " + " | ".join(f"code {c}" for c in codes) + " |",
         "|---|---|" + "---|" * len(codes)]
    same = tot = 0
    diffs = []
    for k in CORNERS:
        for t in TEMPS:
            cells = []
            for c in codes:
                ra, rb = a.get((k, t, c)), b.get((k, t, c))
                ca = ab(ra["cls"]) if ra else "-"
                cb = ab(rb["cls"]) if rb else "-"
                if ra and rb:
                    tot += 1
                    if ca == cb:
                        same += 1
                    else:
                        diffs.append((k, t, c, ra["cls"], rb["cls"]))
                cells.append(f"{ca} / {cb}")
            L.append(f"| {k} | {t:g} | " + " | ".join(cells) + " |")
    L += ["", f"Same class in {same} of {tot} runs."]
    if diffs:
        L += ["", "Runs with a different class:", ""]
        for k, t, c, x, y in diffs:
            L.append(f"- {k} {t:g} °C, code {c}: 1x2 {x}, 2x2 {y}")
    # quantities per code
    L += ["", "## Ranges over the 15 corners", "",
          "| code | layout | chaotic corners | V1 [Vpp] | dominant line of V1 [kHz] | supply current, mean [µA] |",
          "|---|---|---|---|---|---|"]
    summ = {}
    for c in codes:
        for name, src in (("1x2", a), ("2x2", b)):
            rs = [src[(k, t, c)] for k in CORNERS for t in TEMPS if (k, t, c) in src]
            if not rs:
                continue
            ch = [r for r in rs if r["cls"] in sc.CHAOTIC]
            v1 = [r["v1pp"] for r in rs]
            f = [r.get("fspec_hz") or 0 for r in rs]
            i = [r["idd"] * 1e6 for r in rs]
            summ[f"{name}_c{c}"] = dict(chaotic=len(ch), n=len(rs), v1pp=[min(v1), max(v1)],
                                        fspec_khz=[min(f) / 1e3, max(f) / 1e3], idd_uA=[min(i), max(i)])
            L.append(f"| {c} | {name} | {len(ch)} of {len(rs)} | {min(v1):.3f}–{max(v1):.3f} | "
                     f"{min(f)/1e3:.0f}–{max(f)/1e3:.0f} | {min(i):.0f}–{max(i):.0f} |")
    # paired differences on runs that are double scroll in both
    pairs = [(a[k], b[k]) for k in a if k in b and a[k]["cls"] == "double-scroll" and b[k]["cls"] == "double-scroll"]
    if pairs:
        dv = [x["v1pp"] / y["v1pp"] - 1 for x, y in pairs]
        di = [x["idd"] / y["idd"] - 1 for x, y in pairs]
        L += ["", f"Runs that are a double scroll on both layouts: {len(pairs)}. 1x2 relative to 2x2: "
              f"V1 amplitude {100*min(dv):+.2f} % to {100*max(dv):+.2f} %, supply current {100*min(di):+.2f} % to "
              f"{100*max(di):+.2f} %. The dominant line is not compared run by run: in a chaotic spectrum it can "
              "jump between peaks (the 50 kHz values in the ranges table)."]
    open(sys.argv[3], "w").write("\n".join(L) + "\n")
    if len(sys.argv) > 4:
        json.dump(dict(summary=summ, diffs=diffs, same=same, total=tot,
                       runs_1x2=[dict(corner=k[0], temp=k[1], code=k[2], cls=r["cls"], v1pp=r["v1pp"],
                                      fspec_hz=r.get("fspec_hz"), idd=r["idd"], period=r.get("period"))
                                 for k, r in sorted(a.items())]),
                  open(sys.argv[4], "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
