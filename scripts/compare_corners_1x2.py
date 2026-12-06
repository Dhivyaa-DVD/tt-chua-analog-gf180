#!/usr/bin/env python3
"""Extracted-netlist corners of the 1x2 layout against the 2x2 layout.

Both sides: the merged extracted netlist (ext2spice scale off), gear, largest time step 20 ns,
10 ms runs unless a longer run is given, classified over the last two thirds of the run with the
classifier of scripts/sim_chua.py. Runs are re-classified from their kept waveforms (out.npy), so
both sides use the same classifier version.

usage:
  compare_corners_1x2.py ref <2x2 runs dir>[,<dir>...] <out.json>
      Re-classify the 2x2 reference runs (pexcor_<corner>_T<t>_c<ccc>/out.npy) and write the small
      table that the comparison reads (committed as sim/evidence/corners_pex_2x2_ref.json).
      For a point in more than one dir, the first dir wins.
  compare_corners_1x2.py cmp <1x2 runs dir> <1x2 extended runs dir> <2x2 ref json> <out.md> [out.json]
      Compare. A run in the extended dir (pexcor_<corner>_T<t>_c<ccc>_<len>, any length) replaces
      the 10 ms run of the same point.
"""
import glob
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim_chua as sc  # noqa: E402

AB = {"fixed-point": ".", "stopped": "x", "single-scroll": "s", "double-scroll": "D",
      "periodic-window": "w", "large-cycle": "L", "transient/other": "?"}
CORNERS = ["typical", "ff", "ss", "fs", "sf"]
TEMPS = [-40.0, 27.0, 85.0]
KEYS = ("cls", "period", "periodic_from_s", "switches", "v1pp", "fspec_hz")


def ab(cls):
    if cls.startswith("periodic-") and cls != "periodic-window":
        return "p"
    return AB.get(cls, "?")


def reclassify(rd):
    """Point key and re-classified result of one run dir (None without a kept waveform)."""
    npy = os.path.join(rd, "out.npy")
    if not os.path.exists(npy):
        return None, None
    r = json.load(open(os.path.join(rd, "result.json")))
    x = np.load(npy).astype(float)
    t, vcm = x[:, 0], x[:, 4]
    c = sc.classify(t, x[:, 1] - vcm, x[:, 2] - vcm, x[:, 3] - vcm, t[-1] / 3)
    out = dict(corner=r["corner"], temp=float(r["temp"]), code=int(r["code"]), tstop_ms=round(t[-1] * 1e3, 3),
               idd=float(-x[t >= t[-1] / 3, 10].mean()))
    out.update({k: c.get(k) for k in KEYS})
    return (out["corner"], out["temp"], out["code"]), out


def load_runs(d, pattern):
    out = {}
    for rd in sorted(glob.glob(os.path.join(d, pattern))):
        k, r = reclassify(rd)
        if k:
            out[k] = r
    return out


def make_ref(dirs, path):
    out = {}
    for d in dirs.split(","):
        for k, r in load_runs(d, "pexcor_*").items():
            out.setdefault(k, r)
    rows = [out[k] for k in sorted(out)]
    json.dump(dict(description="2x2 reference for scripts/compare_corners_1x2.py: extracted netlist of the 2x2 "
                               "layout (commit 20b6483, ext2spice scale off, merged), gear, largest time step "
                               "20 ns, re-classified from the kept waveforms with scripts/sim_chua.py",
                   runs=rows), open(path, "w"), indent=1)
    print(f"{len(rows)} runs written to {path}")


def compare(d1, dext, refp, mdp, jsp=None):
    a = load_runs(d1, "pexcor_*")
    ext = load_runs(dext, "pexcor_*_*ms") if dext and os.path.isdir(dext) else {}
    a.update(ext)
    b = {(r["corner"], float(r["temp"]), int(r["code"])): r for r in json.load(open(refp))["runs"]}
    codes = sorted({k[2] for k in a})
    lens = sorted({r["tstop_ms"] for r in a.values()})
    L = ["# Extracted-netlist corners: 1x2 layout against the 2x2 layout", "",
         "Both layouts: merged extracted netlist (`ext2spice scale off`), gear, largest time step 20 ns. "
         "Run length 10 ms unless a cell is marked `*`; each run is classified over the last two thirds of the "
         "run. Each cell: 1x2 / 2x2 (`D` double scroll, `s` single scroll, `w` periodic window, `p` periodic, "
         "one lobe, `L` large cycle, `x` stopped, `.` fixed point).", "",
         f"Script: `scripts/compare_corners_1x2.py`. 2x2 values: `sim/evidence/corners_pex_2x2_ref.json`. "
         f"1x2 run lengths: {', '.join(f'{x:g} ms' for x in lens)}.", "",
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
                mark = "*" if ra and (k, t, c) in ext else ""
                if ra and rb:
                    tot += 1
                    if ca == cb:
                        same += 1
                    else:
                        diffs.append((k, t, c, ra["cls"], rb["cls"]))
                cells.append(f"{ca}{mark} / {cb}")
            L.append(f"| {k} | {t:g} | " + " | ".join(cells) + " |")
    if ext:
        L += ["", "`*` 1x2 runs extended to a longer run: " + " and ".join(
            f"{k[0]} {k[1]:g} °C, code {k[2]}, {r['tstop_ms']:g} ms" for k, r in sorted(ext.items()))
            + ". Every other 1x2 run and every 2x2 run is 10 ms long."]
    ch_a = sum(r["cls"] in sc.CHAOTIC for r in a.values())
    ch_b = sum(r["cls"] in sc.CHAOTIC for r in b.values() if (r["corner"], r["temp"], r["code"]) in a)
    dd = sum(1 for k in a if k in b and a[k]["cls"] == "double-scroll" and b[k]["cls"] == "double-scroll")
    L += ["", f"Chaotic: 1x2 {ch_a} of {len(a)}, 2x2 {ch_b} of {tot}. Same class in {same} of {tot} runs. "
              f"Double scroll on both layouts: {dd}."]
    nond = [(k, r) for k, r in sorted(a.items()) if r["cls"] != "double-scroll"]
    if nond:
        L += ["", "1x2 runs that are not a double scroll:", ""]
        for k, r in nond:
            fr = r.get("periodic_from_s")
            L.append(f"- {k[0]} {k[1]:g} °C, code {k[2]} ({r['tstop_ms']:g} ms): {r['cls']}, period {r['period']} "
                     f"maxima, periodic from {fr * 1e3:.2f} ms to the end, V1 {r['v1pp']:.3f} Vpp" if fr else
                     f"- {k[0]} {k[1]:g} °C, code {k[2]} ({r['tstop_ms']:g} ms): {r['cls']}")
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
    open(mdp, "w").write("\n".join(L) + "\n")
    if jsp:
        json.dump(dict(summary=summ, diffs=diffs, same=same, total=tot, chaotic_1x2=ch_a, chaotic_2x2=ch_b,
                       double_scroll_both=dd, runs_1x2=[a[k] for k in sorted(a)]), open(jsp, "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "ref":
        make_ref(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 6 and sys.argv[1] == "cmp":
        compare(*sys.argv[2:7])
    else:
        sys.exit(__doc__)
