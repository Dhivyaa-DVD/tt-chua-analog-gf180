#!/usr/bin/env python3
"""Reset tests for the transmission-gate clamps.

hold:  operating point with rst_n held low, 5 process corners x -40/27/85 C x 3.0/3.3/3.6 V.
       Reports V1, V2, VL minus vcm.
pulse: the circuit starts without reset (rst_n follows the supply), which puts it on the large
       rail-limited cycle at code 128.  At 2 ms rst_n is pulsed low for W.  Reports the largest
       |V1|, |V2|, |VL| - vcm at the end of the pulse and the behaviour after release
       (classified over 3.0..4.5 ms).  The residual rings while the clamps settle, so it is not
       monotonic in W.  The minimum width is the smallest W from which every longer pulse leaves
       the large cycle; a second column gives the smallest W from which every residual < 10 mV.
usage: reset_tests.py hold|pulse|report   (run through the `an` wrapper)"""
import concurrent.futures as cf
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sim_chua as sc  # noqa: E402

PY = sys.executable
RUNS = os.path.join(ROOT, "sim", "runs")
OUT = os.path.join(ROOT, "sim")
CORNERS = ["typical", "ss", "ff", "sf", "fs"]
TEMPS = [-40, 27, 85]
WIDTHS = [0.5e-6, 1e-6, 2e-6, 5e-6, 10e-6, 20e-6]
TP = 2e-3


def hold():
    cmd = [PY, os.path.join(HERE, "sim_chua.py"), "corners", "--op", "--codes", "128",
           "--corners", ",".join(CORNERS), "--temps=" + ",".join(map(str, TEMPS)), "--vdds", "3.0,3.3,3.6",
           "--jobs", os.environ.get("JOBS", "16"), "--tag", "hold", "--summary", os.path.join(OUT, "reset_hold.json")]
    subprocess.run(cmd, check=True, capture_output=True)


def pulse_jobs():
    jobs = [(c, t, 3.3) for c in CORNERS for t in TEMPS]
    jobs += [(c, t, v) for (c, t) in (("typical", 27), ("ss", -40), ("ss", 85), ("ff", -40)) for v in (3.0, 3.6)]
    return [(c, t, v, w) for (c, t, v) in jobs for w in WIDTHS]


def tag_of(c, t, v, w):
    return f"rp_{c}_T{t}_V{v:g}_w{w*1e6:g}u"


def run_pulse(j):
    c, t, v, w = j
    tag = tag_of(*j)
    pwl = f"0 0 10u {v:g} {TP} {v:g} {TP+10e-9} 0 {TP+w} 0 {TP+w+10e-9} {v:g}"
    cmd = [PY, os.path.join(HERE, "sim_chua.py"), "run", "--code", "128", "--corner", c, "--temp", str(t),
           "--vdd", str(v), "--rstpwl", pwl, "--tstop", "4.5m", "--tsettle", "3.0e-3", "--keep", "--tag", tag]
    subprocess.run(cmd, capture_output=True)
    wd = os.path.join(RUNS, tag)
    try:
        r = json.load(open(os.path.join(wd, "result.json")))
        d = np.load(os.path.join(wd, "out.npy")).astype(float)
    except Exception:  # noqa
        return dict(corner=c, temp=t, vdd=v, width_us=w * 1e6, cls_after="sim-error")
    tt = d[:, 0]
    vcm = d[:, 4]
    i = np.searchsorted(tt, TP + w)
    resid = float(max(abs(d[i, 1] - vcm[i]), abs(d[i, 2] - vcm[i]), abs(d[i, 3] - vcm[i])))
    pre = sc.classify(tt, d[:, 1] - vcm, d[:, 2] - vcm, d[:, 3] - vcm, 1.0e-3)
    m = tt < TP
    pre_cls = sc.classify(tt[m], (d[:, 1] - vcm)[m], (d[:, 2] - vcm)[m], (d[:, 3] - vcm)[m], 1.0e-3)["cls"]
    os.remove(os.path.join(wd, "out.npy"))
    del pre
    return dict(corner=c, temp=t, vdd=v, width_us=w * 1e6, residual_mV=resid * 1e3, cls_before=pre_cls,
                cls_after=r["cls"], v1pp_after=r.get("v1pp"))


def pulse():
    with cf.ThreadPoolExecutor(max_workers=int(os.environ.get("JOBS", "16"))) as ex:
        res = list(ex.map(run_pulse, pulse_jobs()))
    json.dump(res, open(os.path.join(OUT, "reset_pulse.json"), "w"), indent=1)


def report():
    L = ["# Reset tests (transmission-gate clamps)", ""]
    h = json.load(open(os.path.join(OUT, "reset_hold.json")))
    L += ["## Hold: rst_n low, operating point, code 128", "",
          "Largest |V − vcm| of V1, V2 and VL with `rst_n` held low.", "",
          "| corner | T [°C] | 3.0 V | 3.3 V | 3.6 V |", "|---|---|---|---|---|"]
    by = {(r["corner"], r["temp"], r["vdd"]): r for r in h}
    worst = 0.0
    for c in CORNERS:
        for t in TEMPS:
            cells = []
            for v in (3.0, 3.3, 3.6):
                r = by[(c, float(t), v)]
                e = max(abs(r["dv1"]), abs(r["dv2"]), abs(r["dvl"])) * 1e3
                worst = max(worst, e)
                cells.append(f"{e:.2f} mV")
            L.append(f"| {c} | {t} | " + " | ".join(cells) + " |")
    L += ["", f"Worst case over all 45 conditions: {worst:.2f} mV.", ""]
    if os.path.exists(os.path.join(OUT, "reset_pulse.json")):
        p = json.load(open(os.path.join(OUT, "reset_pulse.json")))
        L += ["## Pulse width: start on the large cycle, pulse rst_n low at 2 ms", "",
              "Each cell: largest |V − vcm| at the end of the pulse / class after release "
              "(`L` large cycle, `D` double scroll, `w` periodic window, `p` periodic, `s` single scroll).", "",
              "| corner | T [°C] | VDD | before | " + " | ".join(f"{w*1e6:g} µs" for w in WIDTHS) +
              " | leaves large cycle from | residual < 10 mV from |", "|---|---|---|---|" + "---|" * (len(WIDTHS) + 2)]
        rows = {}
        for r in p:
            rows.setdefault((r["corner"], r["temp"], r["vdd"]), []).append(r)
        sab = {"large-cycle": "L", "double-scroll": "D", "periodic-window": "w", "single-scroll": "s",
               "fixed-point": "."}

        def from_w(rs, ok):
            best = None
            for r in reversed(rs):
                if not ok(r):
                    break
                best = r["width_us"]
            return best

        worst_l = worst_r = 0.0
        for k, rs in rows.items():
            rs.sort(key=lambda r: r["width_us"])
            wl = from_w(rs, lambda r: r["cls_after"] != "large-cycle")
            wr = from_w(rs, lambda r: r.get("residual_mV", 1e9) < 10)
            worst_l = max(worst_l, wl if wl else 1e9)
            worst_r = max(worst_r, wr if wr else 1e9)
            cells = [f"{r.get('residual_mV', float('nan')):.1f} / {sab.get(r['cls_after'], r['cls_after'][:1])}" for r in rs]
            fmt = lambda w: f"{w:g} µs" if w else "> 20 µs"
            L.append(f"| {k[0]} | {k[1]} | {k[2]:g} | {sab.get(rs[0].get('cls_before'), '?')} | " + " | ".join(cells) +
                     f" | {fmt(wl)} | {fmt(wr)} |")
        L += ["", f"Every row leaves the large cycle for all pulses of {worst_l:g} µs or longer.",
              f"Every row has a residual below 10 mV for all pulses of {worst_r:g} µs or longer.",
              f"The largest residual at 20 µs is {max(r['residual_mV'] for r in p if r['width_us'] == 20):.2f} mV."]
    open(os.path.join(OUT, "reset_tests.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"hold": hold, "pulse": pulse, "report": report}[sys.argv[1]]()
