#!/usr/bin/env python3
"""2x2 reference runs for the 1x2 corner comparison: the 2x2 extracted netlist (commit 20b6483 GDS,
re-extracted with "ext2spice scale off", merged; build/ref2x2/pex_sim.spice), the same settings as
scripts/corner_pool_1x2.py (gear, largest time step 20 ns, 10 ms, 1 us rst_n edge).
Runs only the (corner, temperature, code) points that the corrected 2x2 corner set in
../analog-chua-gf180/sim/runs/pexcor_* does not have yet. Output: build/ref2x2/runs/pexcor_<k>_T<t>_c<ccc>.
Shares the ngspice budget with corner_pool_1x2.py: at most 6 runs together.
usage: corner_pool_ref2x2.py      (from the design root)"""
import glob
import os
import subprocess
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
PY = os.path.join(ROOT, "..", "tools", "venv-gf180-analog", "bin", "python")
MAIN = os.path.join(ROOT, "..", "analog-chua-gf180", "sim", "runs")
CODES = [int(c) for c in os.environ.get("CODES", "112,128,144,152,176").split(",")]
lock = threading.Lock()
running = [0]


def others():
    r = subprocess.run(["pgrep", "-fc", "ngspice -b build/cor1x2"], capture_output=True, text=True)
    return int(r.stdout.strip() or 0)


def run(tag, k, t, c):
    cmd = (f"source ../tools/env.sh; an {PY} scripts/sim_chua.py run "
           "--netlist build/ref2x2/pex_sim.spice --rst-edge 1e-6 --method gear --tmax 20n "
           f"--corner {k} --temp={t} --code {c} --tstop 10m --keep --outdir build/ref2x2/runs --tag {tag}")
    subprocess.run(["bash", "-c", cmd], capture_output=True)
    with lock:
        running[0] -= 1
    print("done", tag, flush=True)


ths = []
for c in CODES:
    for k in ("typical", "ff", "ss", "fs", "sf"):
        for t in (-40, 27, 85):
            tag = f"pexcor_{k}_T{t}_c{c:03d}"
            if os.path.exists(os.path.join(MAIN, tag, "result.json")) or \
               os.path.exists(os.path.join("build", "ref2x2", "runs", tag, "result.json")):
                continue
            while True:
                with lock:
                    if running[0] + others() < 6:
                        running[0] += 1
                        break
                time.sleep(10)
            th = threading.Thread(target=run, args=(tag, k, t, c))
            th.start()
            ths.append(th)
            time.sleep(3)
for th in ths:
    th.join()
print("REF_DONE", flush=True)
