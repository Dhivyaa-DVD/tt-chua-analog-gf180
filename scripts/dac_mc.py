#!/usr/bin/env python3
"""DAC monotonicity under local mismatch (PDK sw_stat_mismatch, par=m on every m>1 device).

For each seed, one ngspice run holds the mismatch draw fixed and steps the code with 'alter'.  It
measures the R-OTA bias current (drain current of MND, the vbr diode) at the codes needed to get
every bit weight: code 0 and each single bit, plus a direct check at all major carries.  The
current is additive per bit (current steering), so I(code) = I(0) + sum of the bit currents; the
direct runs check that the additivity holds to well below one LSB.

  dac_mc.py --netlist N --seeds 1:64 --corner typical --temp 27 --out sim/evidence/stability/dac_mc.json
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
PDK = os.environ.get("PDK_ROOT", "")
PORTS = (["VGND", "VDPWR"] + [f"ui_in[{i}]" for i in range(8)] + [f"uo_out[{i}]" for i in range(8)]
         + [f"uio_in[{i}]" for i in range(8)] + [f"uio_out[{i}]" for i in range(8)]
         + [f"uio_oe[{i}]" for i in range(8)] + [f"ua[{i}]" for i in range(8)] + ["ena", "clk", "rst_n"])
CARRIES = [(2 ** k - 1, 2 ** k) for k in range(1, 8)] + [(191, 192), (63, 64) , (127, 128), (254, 255)]


def deck(a, seed, workdir):
    nl = open(a.netlist).read()
    nl = re.sub(r"(nfet_03v3|pfet_03v3)( .*?) m=(\d+)", r"\1\2 m=\3 par=\3", nl)
    p = os.path.join(workdir, "nl.sp"); open(p, "w").write(nl)
    res = {"typical": "res_typical", "ff": "res_ff", "ss": "res_ss", "fs": "res_typical", "sf": "res_typical"}[a.corner]
    L = ["* dac mc", f".include {PDK}/gf180mcuD/libs.tech/ngspice/design.ngspice",
         f".lib {PDK}/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {a.corner}",
         f".lib {PDK}/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {res}",
         f".include {p}", ".param sw_stat_mismatch=1", f".options seed={seed}", f".temp {a.temp}",
         f"VDD VDPWR 0 {a.vdd}", "VSS VGND 0 0", "VRST rst_n 0 0", "VENA ena 0 0", "VCLK clk 0 0", "CPIN3 ua_3 0 5p"]
    for i in range(8):
        L.append(f"VUI{i} ui_in_{i} 0 0")
        L.append(f"VUIO{i} uio_in_{i} 0 0")
    for i in range(3):
        L.append(f"RS{i} ua_{i} 0 10Meg")
    for i in range(4, 8):
        L.append(f"R_ua{i} ua_{i} 0 1G")
    for bus in ("uo_out", "uio_out", "uio_oe"):
        for i in range(8):
            L.append(f"RL_{bus}{i} {bus}_{i} 0 1Meg")
    L.append("XDUT " + " ".join(re.sub(r"(\w+)\[(\d+)\]", r"\1_\2", x) for x in PORTS) + " tt_um_chua_analog_gf180")
    codes = [0] + [1 << i for i in range(8)] + sorted({c for pr in CARRIES for c in pr})
    L += [".control", "set num_threads=1"]
    for c in codes:
        for i in range(8):
            L.append(f"alter VUI{i} dc = {((c >> i) & 1) * a.vdd}")
        L.append("op")
        L.append("let imnd = @m.xdut.xmnd.m0[id]")
        L.append(f"echo CODE {c} $&imnd")
    L += [".endc", ".end"]
    return "\n".join(L) + "\n", codes


def one(a, seed):
    wd = tempfile.mkdtemp(dir=a.tmp)
    txt, codes = deck(a, seed, wd)
    open(os.path.join(wd, "tb.sp"), "w").write(txt)
    p = subprocess.run(["ngspice", "-b", "tb.sp"], cwd=wd, capture_output=True, text=True)
    I = {}
    for ln in p.stdout.splitlines():
        m = re.match(r"CODE (\d+) (\S+)", ln.strip())
        if m:
            I[int(m.group(1))] = float(m.group(2))
    if len(I) < len(set(codes)):
        return dict(seed=seed, error=p.stdout[-2000:] + p.stderr[-2000:])
    i0 = I[0]
    bits = [I[1 << i] - i0 for i in range(8)]
    lsb = sum(bits) / 255.0
    full = np.array([i0 + sum(b for i, b in enumerate(bits) if (c >> i) & 1) for c in range(256)])
    dnl = np.diff(full) / lsb - 1.0
    direct = {f"{x}->{y}": (I[y] - I[x]) / lsb for x, y in CARRIES}
    add_err = max(abs(I[c] - full[c]) / lsb for c in I)
    return dict(seed=seed, i0=i0, lsb=lsb, bits_lsb=[b / lsb for b in bits], dnl_min=float(dnl.min()),
                dnl_argmin=int(np.argmin(dnl)), monotonic=bool(dnl.min() > -1.0), direct_steps_lsb=direct,
                additivity_err_lsb=float(add_err), direct_monotonic=bool(min(direct.values()) > 0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--netlist", default=os.path.join(ROOT, "netlist", "tt_um_chua_analog_gf180.spice"))
    ap.add_argument("--seeds", default="1:64")
    ap.add_argument("--corner", default="typical")
    ap.add_argument("--temp", type=float, default=27)
    ap.add_argument("--vdd", type=float, default=3.3)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tmp", default=None)
    a = ap.parse_args()
    a.netlist = os.path.abspath(a.netlist)
    s0, s1 = (int(x) for x in a.seeds.split(":"))
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        R = list(ex.map(lambda s: one(a, s), range(s0, s1 + 1)))
    ok = [r for r in R if "error" not in r]
    summ = dict(netlist=os.path.relpath(a.netlist, ROOT), corner=a.corner, temp=a.temp, vdd=a.vdd, seeds=len(R),
                errors=len(R) - len(ok), monotonic=sum(r["monotonic"] for r in ok),
                worst_dnl_lsb=min(r["dnl_min"] for r in ok) if ok else None,
                worst_direct_step_lsb=min(min(r["direct_steps_lsb"].values()) for r in ok) if ok else None,
                worst_additivity_err_lsb=max(r["additivity_err_lsb"] for r in ok) if ok else None)
    json.dump(dict(summary=summ, runs=R), open(a.out, "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
