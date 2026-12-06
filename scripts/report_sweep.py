#!/usr/bin/env python3
"""Tabulate and plot a sim_chua.py summary JSON (sweep, corners or mismatch).
usage: report_sweep.py <summary.json> <out_prefix> [title]
writes <out_prefix>.md (one code map per corner / temperature / seed, chaotic ranges) and
<out_prefix>.png (class map).

Classes come from chua_classify.classify():
  .  fixed point            p  periodic, one lobe        s  single scroll (chaotic, one lobe)
  D  double scroll (chaotic, lobe switching)
  w  periodic window: the V1 peak sequence repeats at the end of the run and that orbit switches lobes; small
     (V1 < 0.9 Vpp, no node more than 1 V from vcm)
  L  large rail-limited two-lobe limit cycle (V1 > 0.9 Vpp or a node more than 1 V from vcm)
  x  stopped: V1 moved in the window but is at rest (< 5 mV) in its last 10 %
  ?  1..3 lobe switches in the window       E  simulation error
"""
import collections
import json
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt          # noqa: E402
import matplotlib.patches as mp          # noqa: E402

AB = {"fixed-point": ".", "single-scroll": "s", "double-scroll": "D", "periodic-window": "w",
      "large-cycle": "L", "stopped": "x", "transient/other": "?", "sim-error": "E", "error": "E"}
ORDER = [".", "p", "s", "D", "w", "L", "x", "?", "E"]
NAMES = ["fixed point", "periodic (one lobe)", "single scroll", "double scroll", "periodic window",
         "large rail cycle", "stopped", "other", "sim error"]
COLORS = ["#dddddd", "#8fb3d9", "#f2c14e", "#d1495b", "#7b4fa0", "#555555", "#2a9d8f", "#ffffff", "#000000"]
CHAOS = ("s", "D")


def ab(c):
    return AB.get(c, "p" if str(c).startswith("periodic-") else "?")


def ranges(codes, grid):
    """Runs of neighboring codes of the sampled grid, e.g. "64..96, 112"."""
    idx = {c: i for i, c in enumerate(grid)}
    out, start, prev = [], None, None
    for c in codes:
        if start is None:
            start = prev = c
        elif idx[c] == idx[prev] + 1:
            prev = c
        else:
            out.append((start, prev))
            start = prev = c
    if start is not None:
        out.append((start, prev))
    return ", ".join(f"{a}" if a == b else f"{a}..{b}" for a, b in out) or "-"


def main():
    d = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    title = sys.argv[3] if len(sys.argv) > 3 else "behavior vs DAC code"
    by = collections.defaultdict(dict)
    for r in d:
        key = (r.get("corner", "typical"), r.get("temp", 27), r.get("vdd", 3.3), r.get("seed"))
        by[key][r["code"]] = r
    keys = sorted(by, key=lambda k: (["typical", "ff", "ss", "fs", "sf"].index(k[0])
                                     if k[0] in ["typical", "ff", "ss", "fs", "sf"] else 9, k[1], k[2],
                                     -1 if k[3] is None else k[3]))
    codes = sorted({c for k in keys for c in by[k]})
    step = codes[1] - codes[0] if len(codes) > 1 else 1
    uniform = all(b - a == step for a, b in zip(codes, codes[1:]))
    grid = f"codes {codes[0]}..{codes[-1]} step {step}" if uniform else "codes " + ", ".join(map(str, codes))
    has_vdd = len({k[2] for k in keys}) > 1
    has_seed = any(k[3] is not None for k in keys)
    hdr = "| corner | T [°C] |" + (" VDD |" if has_vdd else "") + (" seed |" if has_seed else "")
    lines = [f"# {title}", "",
             f"One character per code, {grid}.", "",
             "Legend: `.` fixed point, `p` periodic (one lobe), `s` single scroll (chaotic), "
             "`D` double scroll (chaotic), `w` periodic window (lobe switching, exactly periodic, small), "
             "`L` large rail-limited cycle, `x` stopped (at rest in the last 10 % of the window), `?` other, "
             "`E` simulation error.", "",
             hdr + " code map | chaotic codes (s, D) | n chaotic | code 128 |",
             "|" + "---|" * (hdr.count("|") - 1 + 4)]
    img = np.zeros((len(keys), len(codes)))
    chaos_sets = []
    for i, k in enumerate(keys):
        row = by[k]
        m = "".join(ab(row[c]["cls"]) if c in row else " " for c in codes)
        ch = [c for c in codes if c in row and ab(row[c]["cls"]) in CHAOS]
        chaos_sets.append(set(ch))
        c128 = row.get(128, {}).get("cls", "-")
        cells = f"| {k[0]} | {k[1]:g} |" + (f" {k[2]:g} |" if has_vdd else "") + (f" {k[3]} |" if has_seed else "")
        lines.append(f"{cells} `{m}` | {ranges(ch, codes)} | {len(ch)} | {c128} |")
        img[i] = [ORDER.index(ab(row[c]["cls"])) if c in row else ORDER.index("E") for c in codes]
    allc = set.intersection(*chaos_sets) if chaos_sets else set()
    anyc = set.union(*chaos_sets) if chaos_sets else set()
    lines += ["", f"Codes chaotic in every row: {ranges(sorted(allc), codes)} ({len(allc)} code{'' if len(allc) == 1 else 's'}).",
              f"Codes chaotic in at least one row: {ranges(sorted(anyc), codes)}.",
              f"Rows with at least one chaotic code: {sum(1 for s in chaos_sets if s)} of {len(keys)}."]
    cnt = collections.Counter(ab(r["cls"]) for k in keys for r in by[k].values())
    lines.append("Class counts: " + ", ".join(f"`{c}` {cnt[c]}" for c in ORDER if cnt[c]))
    runs = [r for k in keys for r in by[k].values()]
    if all(r.get("tstop") for r in runs):
        rl = collections.Counter(round(r["tstop"] * 1e3, 3) for r in runs)
        lines.append("Run lengths: " + ", ".join(f"{n} runs of {t:g} ms" for t, n in sorted(rl.items())) + ".")
        if len(rl) > 1:
            short = min(rl)
            lines.append("Longer runs: " + ", ".join(
                f"{k[0]} {k[1]:g} °C" + (f" {k[2]:g} V" if has_vdd else "") + (f" seed {k[3]}" if has_seed else "") +
                f" code {c} ({round(r['tstop'] * 1e3, 3):g} ms)"
                for k in keys for c, r in sorted(by[k].items()) if round(r["tstop"] * 1e3, 3) != short) + ".")
    # per-row statistics of the double-scroll runs
    lines += ["", "Double-scroll runs, per row: spiral rate (V1 maxima per second, one maximum per turn), "
              "V1 and V2 peak-to-peak, and supply current (mean over the classification window).", "",
              "| row | spiral rate [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |", "|---|---|---|---|---|"]
    for k in keys:
        rs = [r for r in by[k].values() if ab(r["cls"]) == "D"]
        if not rs:
            continue
        f = [r["fspiral_hz"] / 1e3 for r in rs]
        v1 = [r["v1pp"] for r in rs]
        v2 = [r["v2pp"] * 1e3 for r in rs]
        idd = [r["idd"] * 1e6 for r in rs]
        name = f"{k[0]} {k[1]:g} °C" + (f" {k[2]:g} V" if has_vdd else "") + (f" seed {k[3]}" if has_seed else "")
        lines.append(f"| {name} | {min(f):.0f}–{max(f):.0f} | {min(v1):.2f}–{max(v1):.2f} | "
                     f"{min(v2):.0f}–{max(v2):.0f} | {min(idd):.0f}–{max(idd):.0f} |")
    c128 = [(k, by[k][128]) for k in keys if 128 in by[k] and ab(by[k][128]["cls"]) == "D"]
    if c128:
        lines += ["", "Code 128, double-scroll rows: dominant spectral line of V1 (spiral frequency), V1 and V2 "
                  "peak-to-peak, supply current.", "",
                  "| row | f [kHz] | V1 [Vpp] | V2 [mVpp] | IDD [µA] |", "|---|---|---|---|---|"]
        for k, r in c128:
            name = f"{k[0]} {k[1]:g} °C" + (f" {k[2]:g} V" if has_vdd else "") + (f" seed {k[3]}" if has_seed else "")
            lines.append(f"| {name} | {r['fspec_hz']/1e3:.0f} | {r['v1pp']:.3f} | {r['v2pp']*1e3:.0f} | {r['idd']*1e6:.0f} |")
        fs_ = [r["fspec_hz"] / 1e3 for _, r in c128]
        lines.append(f"| range | {min(fs_):.0f}–{max(fs_):.0f} | {min(r['v1pp'] for _, r in c128):.2f}–"
                     f"{max(r['v1pp'] for _, r in c128):.2f} | {min(r['v2pp'] for _, r in c128)*1e3:.0f}–"
                     f"{max(r['v2pp'] for _, r in c128)*1e3:.0f} | {min(r['idd'] for _, r in c128)*1e6:.0f}–"
                     f"{max(r['idd'] for _, r in c128)*1e6:.0f} |")
    open(out + ".md", "w").write("\n".join(lines) + "\n")

    fig, ax = plt.subplots(figsize=(12, 0.4 * len(keys) + 1.6))
    cmap = matplotlib.colors.ListedColormap(COLORS)
    ext = [codes[0] - step / 2, codes[-1] + step / 2] if uniform else [-0.5, len(codes) - 0.5]
    ax.imshow(img, aspect="auto", cmap=cmap, vmin=-0.5, vmax=len(ORDER) - 0.5, interpolation="nearest",
              extent=ext + [len(keys) - 0.5, -0.5])
    if not uniform:
        ax.set_xticks(range(len(codes)))
        ax.set_xticklabels([str(c) for c in codes])
    ax.set_yticks(range(len(keys)))
    ax.set_yticklabels([f"{k[0]} {k[1]:g}C" + (f" {k[2]:g}V" if has_vdd else "") +
                        (f" s{k[3]}" if has_seed else "") for k in keys], fontsize=8)
    ax.set_xlabel("DAC code (ui_in)")
    used = [i for i, c in enumerate(ORDER) if cnt[c]]
    ax.legend(handles=[mp.Patch(facecolor=COLORS[i], edgecolor="k", lw=0.3, label=NAMES[i]) for i in used],
              loc="upper left", bbox_to_anchor=(1.0, 1.0), fontsize=8)
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(out + ".png", dpi=110)
    print("wrote", out + ".md", out + ".png")


if __name__ == "__main__":
    main()
