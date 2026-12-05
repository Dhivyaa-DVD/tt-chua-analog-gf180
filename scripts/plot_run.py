#!/usr/bin/env python3
"""Plot a sim_chua.py run (needs --keep): time series, V1-V2 / V1-VL attractor projections.

usage: plot_run.py <rundir> [out.png] [t0_seconds]
"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rd = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else rd + "/plot.png"
d = np.loadtxt(rd + "/out.txt", skiprows=1)
t = d[:, 0]
t0 = float(sys.argv[3]) if len(sys.argv) > 3 else t[-1] / 3
vcm = d[:, 4]
v1, v2, vl = d[:, 1] - vcm, d[:, 2] - vcm, d[:, 3] - vcm
fig, ax = plt.subplots(2, 2, figsize=(13, 8))
ax[0, 0].plot(t * 1e3, d[:, 1], lw=0.5, label="V1")
ax[0, 0].plot(t * 1e3, d[:, 2], lw=0.5, label="V2")
ax[0, 0].plot(t * 1e3, d[:, 3], lw=0.5, label="VL (iL proxy)")
ax[0, 0].plot(t * 1e3, vcm, lw=0.8, label="vcm")
ax[0, 0].set_xlabel("t [ms]"); ax[0, 0].set_ylabel("V"); ax[0, 0].legend(fontsize=7); ax[0, 0].set_title("internal nodes")
ax[0, 1].plot(t * 1e3, d[:, 5], lw=0.5, label="ua[0] (V1 buf)")
ax[0, 1].plot(t * 1e3, d[:, 6], lw=0.5, label="ua[1] (V2 buf)")
ax[0, 1].plot(t * 1e3, d[:, 7], lw=0.5, label="ua[2] (VL buf)")
ax[0, 1].set_xlabel("t [ms]"); ax[0, 1].legend(fontsize=7); ax[0, 1].set_title("analog pins")
m = t >= t0
ax[1, 0].plot(v1[m], v2[m], lw=0.3)
ax[1, 0].set_xlabel("V1-vcm [V]"); ax[1, 0].set_ylabel("V2-vcm [V]"); ax[1, 0].set_title("attractor V1-V2")
ax[1, 1].plot(v1[m], vl[m], lw=0.3)
ax[1, 1].set_xlabel("V1-vcm [V]"); ax[1, 1].set_ylabel("VL-vcm [V]"); ax[1, 1].set_title("attractor V1-VL")
fig.suptitle(rd.rstrip("/").split("/")[-1])
fig.tight_layout()
fig.savefig(out, dpi=110)
print("wrote", out)
