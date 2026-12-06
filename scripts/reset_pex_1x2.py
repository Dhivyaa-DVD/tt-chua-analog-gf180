#!/usr/bin/env python3
"""Reset tests of the 1x2 layout on the extracted netlist (gear, largest step 20 ns, 1 us rst_n edge).

hold:   operating point with rst_n held low, 5 process corners x -40/27/85 C x 3.0/3.3/3.6 V.
        Reports V1, V2, VL minus vcm.
pulse:  start without reset (rst_n follows the supply): code 128 is then on the large rail-limited
        cycle.  At 2 ms rst_n is pulsed low for W = 5, 10, 20 us.  Reports the largest |V - vcm| at
        the end of the pulse, against the settled vcm (hold result at the same corner, temperature and
        supply), and the class after release (3.0..4.5 ms).  Conditions: the worst reset corners of
        the schematic tests (ss -40 C 3.0 V, ss 85 C 3.0 V, sf -40 C 3.0 V) and typical 27 C 3.3 V.
reclass: re-classify the kept pulse runs (sim/runs/pxrp_*/out.npy) with the current classifier of
        sim_chua.py and update the pulse JSON (no new simulation).
report: sim/evidence/reset_pex_1x2.md
usage: reset_pex_1x2.py hold|pulse|reclass|report   (run through the `an` wrapper; JOBS parallel runs)"""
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
NET = os.path.join(ROOT, "netlist", "tt_um_chua_analog_gf180_pex_sim.spice")
RUNS = os.path.join(ROOT, "sim", "runs")
EV = os.path.join(ROOT, "sim", "evidence")
HOLD = os.path.join(EV, "reset_pex_1x2_hold.json")
PULSE = os.path.join(EV, "reset_pex_1x2_pulse.json")
COMMON = ["--netlist", NET, "--rst-edge", "1e-6", "--method", "gear", "--tmax", "20n"]
CORNERS = ["typical", "ss", "ff", "sf", "fs"]
TEMPS = [-40, 27, 85]
PULSE_COND = [("ss", -40, 3.0), ("ss", 85, 3.0), ("sf", -40, 3.0), ("typical", 27, 3.3)]
WIDTHS = [5e-6, 10e-6, 20e-6]
TP = 2e-3
JOBS = int(os.environ.get("JOBS", "3"))


def hold():
    cmd = [PY, os.path.join(HERE, "sim_chua.py"), "corners", "--op", "--codes", "128", *COMMON,
           "--corners", ",".join(CORNERS), "--temps=" + ",".join(map(str, TEMPS)), "--vdds", "3.0,3.3,3.6",
           "--jobs", str(JOBS), "--tag", "pxhold", "--summary", HOLD]
    subprocess.run(cmd, check=True, capture_output=True)


def tag_of(c, t, v, w):
    return f"pxrp_{c}_T{t}_V{v:g}_w{w*1e6:g}u"


def run_pulse(j, vset):
    c, t, v, w = j
    tag = tag_of(*j)
    pwl = f"0 0 10u {v:g} {TP} {v:g} {TP+10e-9} 0 {TP+w} 0 {TP+w+10e-9} {v:g}"
    cmd = [PY, os.path.join(HERE, "sim_chua.py"), "run", "--code", "128", "--corner", c, "--temp", str(t),
           "--vdd", str(v), "--rstpwl", pwl, "--tstop", "4.5m", "--tsettle", "3.0e-3", "--keep", "--tag", tag,
           *COMMON]
    subprocess.run(cmd, capture_output=True)
    wd = os.path.join(RUNS, tag)
    r = json.load(open(os.path.join(wd, "result.json")))
    d = np.load(os.path.join(wd, "out.npy")).astype(float)
    tt, vcm = d[:, 0], d[:, 4]
    i = np.searchsorted(tt, TP + w)
    vs = vset[(c, float(t), float(v))]
    resid = float(max(abs(d[i, 1] - vs), abs(d[i, 2] - vs), abs(d[i, 3] - vs)))
    m = tt < TP
    before = sc.classify(tt[m], (d[:, 1] - vcm)[m], (d[:, 2] - vcm)[m], (d[:, 3] - vcm)[m], 1.0e-3)["cls"]
    return dict(corner=c, temp=t, vdd=v, width_us=w * 1e6, residual_mV=resid * 1e3, vcm_settled=vs,
                cls_before=before, cls_after=r["cls"], v1pp_after=r.get("v1pp"))


def pulse():
    h = json.load(open(HOLD))
    vset = {(r["corner"], float(r["temp"]), float(r["vdd"])): r["vcm"] for r in h}
    jobs = [(c, t, v, w) for (c, t, v) in PULSE_COND for w in WIDTHS]
    with cf.ThreadPoolExecutor(max_workers=JOBS) as ex:
        res = list(ex.map(lambda j: run_pulse(j, vset), jobs))
    json.dump(res, open(PULSE, "w"), indent=1)


def classes(c, t, v, w):
    """Classes before the pulse (1..2 ms) and after the release (3.0..4.5 ms) from the kept waveform."""
    d = np.load(os.path.join(RUNS, tag_of(c, t, v, w), "out.npy")).astype(float)
    tt, vcm = d[:, 0], d[:, 4]
    x = [d[:, k] - vcm for k in (1, 2, 3)]
    m = tt < TP
    before = sc.classify(tt[m], *(y[m] for y in x), 1.0e-3)
    after = sc.classify(tt, *x, 3.0e-3)
    return before, after


def reclass():
    p = json.load(open(PULSE))
    for r in p:
        before, after = classes(r["corner"], r["temp"], r["vdd"], r["width_us"] * 1e-6)
        r.update(cls_before=before["cls"], cls_after=after["cls"], v1pp_after=after.get("v1pp"),
                 switches_after=after.get("switches"), v1min_after=after.get("v1min"), v1max_after=after.get("v1max"))
    json.dump(p, open(PULSE, "w"), indent=1)


def report():
    L = ["# Reset tests, 1x2 layout, extracted netlist", "",
         "Extracted netlist `netlist/tt_um_chua_analog_gf180_pex_sim.spice` (magic, `ext2spice scale off`), "
         "gear, largest time step 20 ns. Script: `scripts/reset_pex_1x2.py`.", "",
         "## Hold: operating point with `rst_n` low, code 128", "",
         "| corner | T [°C] | VDD [V] | V1 − vcm [mV] | V2 − vcm [mV] | VL − vcm [mV] | vcm [V] |",
         "|---|---|---|---|---|---|---|"]
    h = json.load(open(HOLD))
    worst = 0.0
    for r in sorted(h, key=lambda r: (CORNERS.index(r["corner"]), r["temp"], r["vdd"])):
        worst = max(worst, abs(r["dv1"]), abs(r["dv2"]), abs(r["dvl"]))
        L.append(f"| {r['corner']} | {r['temp']:g} | {r['vdd']:g} | {r['dv1']*1e3:.3f} | {r['dv2']*1e3:.3f} | "
                 f"{r['dvl']*1e3:.3f} | {r['vcm']:.4f} |")
    L += ["", f"Largest |V − vcm| with `rst_n` low: {worst*1e3:.3f} mV over {len(h)} conditions.", ""]
    if os.path.exists(PULSE):
        p = json.load(open(PULSE))
        ab = {"large-cycle": "L", "double-scroll": "D", "periodic-window": "w", "single-scroll": "s",
              "fixed-point": ".", "stopped": "x", "transient/other": "?"}
        L += ["## Pulse: start on the large cycle (no reset at power-up), `rst_n` low at 2 ms for W", "",
              "Each cell: largest |V − vcm| at the end of the pulse, against the settled vcm (hold result at the "
              "same corner, temperature and supply), / class after release (`L` large cycle, `D` double scroll, "
              "`w` periodic window, `p` periodic, `s` single scroll, `x` stopped; class over 3.0–4.5 ms, lobe "
              "switches counted with a fixed ±40 mV hysteresis around vcm).", "",
              "| corner | T [°C] | VDD [V] | before | " + " | ".join(f"{w*1e6:g} µs" for w in WIDTHS) + " |",
              "|---|---|---|---|" + "---|" * len(WIDTHS)]
        rows = {}
        for r in p:
            rows.setdefault((r["corner"], r["temp"], r["vdd"]), []).append(r)
        for k, rs in rows.items():
            rs.sort(key=lambda r: r["width_us"])
            cells = [f"{r['residual_mV']:.2f} mV / {ab.get(r['cls_after'], r['cls_after'][:1])}" for r in rs]
            L.append(f"| {k[0]} | {k[1]:g} | {k[2]:g} | {ab.get(rs[0]['cls_before'], '?')} | " + " | ".join(cells) + " |")
        r20 = [r for r in p if r["width_us"] == 20]
        L += ["", f"At 20 µs: largest residual {max(r['residual_mV'] for r in r20):.2f} mV; every run leaves the "
              f"large cycle: {all(r['cls_after'] != 'large-cycle' for r in r20)}."]
        ss = [r for r in p if r["cls_after"] == "single-scroll"]
        if ss:
            L += ["", "Single scroll after the release (V1 stays on one side of vcm over 3.0–4.5 ms):", ""]
            for r in ss:
                L.append(f"- {r['corner']} {r['temp']:g} °C, {r['vdd']:g} V, {r['width_us']:g} µs: V1 "
                         f"{r['v1min_after']*1e3:+.0f} to {r['v1max_after']*1e3:+.0f} mV around vcm")
    open(os.path.join(EV, "reset_pex_1x2.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"hold": hold, "pulse": pulse, "reclass": reclass, "report": report}[sys.argv[1]]()
