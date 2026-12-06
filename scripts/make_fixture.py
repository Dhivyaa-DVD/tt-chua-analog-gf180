#!/usr/bin/env python3
"""Export a kept run (sim/runs/<tag>/out.npy) as a small classifier fixture in sim/fixtures/.

The fixture holds V1, V2 and VL relative to vcm over the classification window [t0, t_end],
decimated by an integer factor and stored as int16 with a 50 uV step (range +-1.6 V).
usage: make_fixture.py <out.npy> <fixture name> <t0 seconds> [decimation factor, default 4]"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LSB = 50e-6

src, name, t0 = sys.argv[1], sys.argv[2], float(sys.argv[3])
k = int(sys.argv[4]) if len(sys.argv) > 4 else 4
d = np.load(src, mmap_mode="r")          # columns: t, v1, v2, vl, vcm, ...
t = np.asarray(d[:, 0], dtype=float)
i0 = int(np.searchsorted(t, t0))
w = np.asarray(d[i0::k, :5], dtype=float)
dt = float(np.median(np.diff(w[:, 0])))
q = [np.clip(np.round((w[:, j] - w[:, 4]) / LSB), -32767, 32767).astype(np.int16) for j in (1, 2, 3)]
out = os.path.join(ROOT, "sim", "fixtures", name + ".npz")
np.savez_compressed(out, t_start=w[0, 0], dt=dt, lsb=LSB, v1=q[0], v2=q[1], vl=q[2])
print(f"{out}: {len(w)} samples, dt {dt * 1e9:.0f} ns, {os.path.getsize(out) // 1000} kB")
