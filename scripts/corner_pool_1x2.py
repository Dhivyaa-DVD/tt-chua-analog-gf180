#!/usr/bin/env python3
"""Extracted-netlist corners of the 1x2 layout: 5 process corners x -40/27/85 C x the codes in $CODES
(default 112,128,144,152,176; CODES=all gives 0..248 in steps of 8), 10 ms runs, gear, largest time step 20 ns, waveforms kept (build/cor1x2/<tag>/).
A small job pool: JOBS parallel runs (default 4); 6 once the file named by $WIDEN exists.
The code 128 row and codes 112, 144, 152, 176 run first.
usage: corner_pool_1x2.py      (from the design root; uses the `an` launcher of tools/env.sh)"""
import os
import subprocess
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
PY = os.path.join(ROOT, "..", "tools", "venv-gf180-analog", "bin", "python")
N0 = int(os.environ.get("JOBS", "4"))
WIDEN = os.environ.get("WIDEN", "")
_c = os.environ.get("CODES", "112,128,144,152,176")
CODES = list(range(0, 256, 8)) if _c == "all" else [int(c) for c in _c.split(",")]
jobs = [(k, t, c) for k in ("typical", "ff", "ss", "fs", "sf") for t in (-40, 27, 85) for c in CODES]
pri = {128: 0, 112: 1, 144: 1, 152: 1, 176: 1}
jobs.sort(key=lambda j: pri.get(j[2], 2))
lock = threading.Lock()
running = [0]


def limit():
    return 6 if WIDEN and os.path.exists(WIDEN) and "ALLDONE" in open(WIDEN).read() else N0


def run(j):
    k, t, c = j
    tag = f"pexcor_{k}_T{t}_c{c:03d}"
    if not os.path.exists(os.path.join("build", "cor1x2", tag, "result.json")):
        cmd = (f"source ../tools/env.sh; an {PY} scripts/sim_chua.py run "
               "--netlist netlist/tt_um_chua_analog_gf180_pex_sim.spice --rst-edge 1e-6 --method gear --tmax 20n "
               f"--corner {k} --temp={t} --code {c} --tstop 10m --keep --outdir build/cor1x2 --tag {tag}")
        subprocess.run(["bash", "-c", cmd], capture_output=True)
    with lock:
        running[0] -= 1
    print("done", tag, flush=True)


ths = []
for j in jobs:
    while True:
        with lock:
            if running[0] < limit():
                running[0] += 1
                break
        time.sleep(5)
    th = threading.Thread(target=run, args=(j,))
    th.start()
    ths.append(th)
for th in ths:
    th.join()
print("CORNERS_DONE", flush=True)
