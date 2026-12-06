#!/usr/bin/env python3
"""Run transistor-level transient simulations of tt_um_chua_analog_gf180 with ngspice and classify.

Examples
  sim_chua.py run --code 128 --corner typical --temp 27 --tstop 3m --tag nominal
  sim_chua.py sweep --codes 0:255:16 --corner typical --temp 27 --jobs 16
  sim_chua.py corners --codes 0:255:8 --jobs 30

The DUT netlist is netlist/tt_um_chua_analog_gf180.spice (pre-layout) unless --netlist is given
(e.g. the extracted post-layout netlist).  Must be run through the `an` wrapper or with PDK_ROOT set
and ngspice on PATH.
"""
import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
DEF_NETLIST = os.path.join(ROOT, "netlist", "tt_um_chua_analog_gf180.spice")
PDK_ROOT = os.environ.get("PDK_ROOT", "")

PORTS = (["VGND", "VDPWR"] + [f"ui_in[{i}]" for i in range(8)] + [f"uo_out[{i}]" for i in range(8)]
         + [f"uio_in[{i}]" for i in range(8)] + [f"uio_out[{i}]" for i in range(8)]
         + [f"uio_oe[{i}]" for i in range(8)] + [f"ua[{i}]" for i in range(8)] + ["ena", "clk", "rst_n"])


def spice_time(s):
    s = str(s)
    mult = {"m": 1e-3, "u": 1e-6, "n": 1e-9}
    return float(s[:-1]) * mult[s[-1]] if s[-1] in mult else float(s)


def mm_netlist(a, workdir):
    """With --mm-seed, copy the netlist with par=m added to every m>1 MOSFET: the PDK draws one
    mismatch sample per instance and scales it by 1/sqrt(par), which is the statistics of m
    independent unit devices."""
    if a.mm_seed is None:
        return a.netlist
    import re
    nl = open(a.netlist).read()
    nl = re.sub(r"(nfet_03v3|pfet_03v3)( .*?) m=(\d+)", r"\1\2 m=\3 par=\3", nl)
    p = os.path.join(workdir, "netlist_mm.spice")
    open(p, "w").write(nl)
    return p


def make_tb(a, workdir):
    code = a.code
    tstop = spice_time(a.tstop)
    corner = a.corner
    rescorner = {"typical": "res_typical", "ff": "res_ff", "ss": "res_ss", "fs": "res_typical", "sf": "res_typical"}[corner]
    mimcorner = {"typical": "mimcap_typical", "ff": "mimcap_ff", "ss": "mimcap_ss", "fs": "mimcap_typical", "sf": "mimcap_typical"}[corner]
    L = [f"* tb code={code} corner={corner} temp={a.temp}",
         f".include {PDK_ROOT}/gf180mcuD/libs.tech/ngspice/design.ngspice",
         f".lib {PDK_ROOT}/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {corner}",
         f".lib {PDK_ROOT}/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {rescorner}",
         f".lib {PDK_ROOT}/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {mimcorner}",
         f".include {mm_netlist(a, workdir)}",
         *([f".param sw_stat_mismatch=1", f".options seed={a.mm_seed}"] if a.mm_seed is not None else []),
         f".temp {a.temp}",
         # no "savecurrents" option: ngspice reads "savecurrents=0" as "savecurrents" and then stores
         # every device current (more than 1000 vectors, several GB in a 20 ms extracted run)
         f".options method={a.method} reltol=1e-4 abstol=1e-13 vntol=1e-7",
         ]
    if a.netlist != DEF_NETLIST:
        # extracted netlists can contain metal islands connected only through coupling caps
        L.append(".options rshunt=1e12")
    vdd = a.vdd
    # supply ramp (start-up from rest), reset release
    L.append(f"VDD VDPWR 0 PWL(0 0 {a.tramp} {vdd})")
    L.append("VSS VGND 0 0")
    trst = a.trst
    if a.rstpwl:
        L.append(f"VRST rst_n 0 PWL({a.rstpwl})")
    elif a.no_reset:
        # rst_n never asserted: it follows the supply ramp (start-up without the reset clamp)
        L.append(f"VRST rst_n 0 PWL(0 0 {a.tramp} {vdd})")
    else:
        L.append(f"VRST rst_n 0 PWL(0 0 {trst} 0 {trst + a.rst_edge} {vdd})")
    usrc = {}
    if a.uisrc:
        for u in open(a.uisrc).read().splitlines():
            if u.strip() and not u.startswith("#"):
                usrc[int(u.split()[0])] = u.split(None, 1)[1].replace("VDD", f"{a.vdd:g}")
    for i in range(8):
        bit = (code >> i) & 1
        if i in usrc:
            L.append(f"VUI{i} ui_in[{i}] 0 {usrc[i]}")
        elif a.code2 is not None and a.tswitch is not None:
            bit2 = (a.code2 >> i) & 1
            ts = a.tswitch
            # digital level follows the supply (ramp) then switches at tswitch
            L.append(f"VUI{i} ui_in[{i}] 0 PWL(0 0 {a.tramp} {bit*vdd} {ts} {bit*vdd} {ts + 2e-9} {bit2*vdd})")
        else:
            L.append(f"VUI{i} ui_in[{i}] 0 PWL(0 0 {a.tramp} {bit*vdd})")
    for i in range(8):
        L.append(f"VUIO{i} uio_in[{i}] 0 0")
    L.append("VENA ena 0 PWL(0 0 {} {})".format(a.tramp, vdd))
    L.append("VCLK clk 0 0")
    # analog pin loads: ~500 ohm mux + 5 pF on-chip, then 10 pF probe / board, 10 Meg scope
    for i in range(3):
        L.append(f"RPIN{i} ua[{i}] pad{i} 500")
        L.append(f"CPINA{i} ua[{i}] 0 2p")
        L.append(f"CPIN{i} pad{i} 0 15p")
        if a.load:
            r, c = a.load.split(",")
            L.append(f"RSCOPE{i} pad{i} 0 {r}")
            L.append(f"CLOADX{i} pad{i} 0 {c}")
        else:
            L.append(f"RSCOPE{i} pad{i} 0 10Meg")
    L.append("CPIN3 ua[3] 0 5p")
    for p in ("ua[4]", "ua[5]", "ua[6]", "ua[7]"):
        L.append(f"R_{p.replace('[','').replace(']','')} {p} 0 1G")
    for bus in ("uo_out", "uio_out", "uio_oe"):
        for i in range(8):
            L.append(f"RL_{bus}{i} {bus}[{i}] 0 1Meg")
    L.append("XDUT " + " ".join(PORTS) + " tt_um_chua_analog_gf180")
    if a.kick or a.tkick is not None:
        # tiny perturbation current into v1 (sensitivity test): at --tkick, or right after reset release.
        # With --tkick and --kick 0 the source is present with zero amplitude, so the reference run has
        # the same time-step breakpoints as the kicked run.
        edge = "1n" if a.netlist == DEF_NETLIST else "20n"   # softer edges for the extracted netlist
        if a.tkick is not None:
            tk = a.tkick
        else:
            tk = trst + 1e-6 if a.netlist == DEF_NETLIST else trst + a.rst_edge + 1e-6
        L.append(f"IKICK 0 XDUT.v1 PULSE(0 {a.kick} {tk} {edge} {edge} 100n 1)")
    L.append(".control")
    L.append("set num_threads=1")
    if a.op:
        L.append("op")
        # the extracted netlist has no net named rstb (magic names it after a device terminal)
        rstb = "v(xdut.rstb)" if a.netlist == DEF_NETLIST else "v(xdut.rst)"
        L.append(f"wrdata {workdir}/op.txt v(xdut.v1) v(xdut.v2) v(xdut.vl) v(xdut.vcm) v(xdut.rst) {rstb} v(ua[3]) i(VDD)")
        if a.netlist == DEF_NETLIST:
            # OTA transconductances at the origin: gm of the input transistor M1 of each 5T OTA
            gms = []
            for x in ("xr1", "xdb", "xda", "xga", "xgl", "xb0"):
                L.append(f"let gm_{x} = @m.xdut.{x}.xm1.m0[gm]")
                gms.append(f"gm_{x}")
            L.append(f"wrdata {workdir}/gm.txt " + " ".join(gms))
    else:
        nodes = "v(xdut.v1) v(xdut.v2) v(xdut.vl) v(xdut.vcm) v(ua[0]) v(ua[1]) v(ua[2]) v(ua[3]) v(xdut.vbr) i(VDD) v(pad0) v(pad1) v(pad2)"
        # store only the written vectors: a 20 ms run of the extracted netlist that keeps every node
        # needs more than 1 GB of memory
        L.append(f"save {nodes}")
        L.append(f"tran {a.tprint} {tstop} 0 {a.tmax}")
        L.append("linearize")
        L.append("set wr_singlescale")
        L.append("set wr_vecnames")
        L.append(f"wrdata {workdir}/out.txt {nodes}")
    L.append(".endc")
    L.append(".end")
    tb = "\n".join(L) + "\n"
    # testbench node names without brackets (ngspice vector syntax); DUT ports keep their names
    import re
    out = []
    if a.op:
        # DC: every ramped source at its final value
        tb = re.sub(r"PWL\(0 0 [^ ]+ ([^ )]+)\)", r"\1", tb)
        tb = tb.replace("PWL(0 0)", "0")
    for ln in tb.splitlines():
        if not ln.startswith(".include") and not ln.startswith(".lib"):
            ln = re.sub(r"(\w+)\[(\d+)\]", r"\1_\2", ln)
        out.append(ln)
    return "\n".join(out) + "\n"


# Classes (short codes used by report_sweep.py):
#   fixed-point      .  V1 peak-to-peak < 5 mV over the whole window
#   stopped          x  V1 moves by 5 mV or more in the window, but by less than 5 mV in the last
#                       10 % of it: the trajectory has come to rest (tested before periodicity)
#   periodic-N       p  the V1 peak sequence repeats with period N at the end of the run (tested on the last
#                       third of the maxima, so a late collapse counts), and that orbit stays in one lobe
#   single-scroll    s  no lobe switch (V1 never passes from above +40 mV to below -40 mV), aperiodic
#   double-scroll    D  lobe switching, aperiodic (chaotic)
#   periodic-window  w  the peak sequence repeats (as for p), and the periodic orbit switches lobes
#   large-cycle      L  rail-limited two-lobe limit cycle (V1 > 0.9 Vpp or any node > 1 V from vcm)
#   transient/other  ?  1..3 lobe switches in the window
CHAOTIC = ("single-scroll", "double-scroll")
PMAX = 120          # longest period (in V1 maxima) that is tested
LOBE_TH = 0.04      # lobe-switch hysteresis: V1 must pass +-40 mV around vcm


def peaks(tu, vu):
    """Local maxima of v1 on a uniform grid, refined by parabolic interpolation."""
    i = np.where((vu[1:-1] > vu[:-2]) & (vu[1:-1] >= vu[2:]))[0] + 1
    y0, y1, y2 = vu[i - 1], vu[i], vu[i + 1]
    den = y0 - 2 * y1 + y2
    with np.errstate(divide="ignore", invalid="ignore"):
        d = np.where(den != 0, 0.5 * (y0 - y2) / den, 0.0)
    return y1 - 0.25 * (y0 - y2) * d, tu[i]


def find_period(pk, amp):
    """Smallest P <= PMAX such that the end of the peak sequence repeats with period P to within
    max(1 % of the V1 amplitude, 1 mV).  The tested part is the last third of the maxima (at least
    max(3 P, 40) of them), so it always reaches the end of the run: a trajectory that collapses onto
    a periodic orbit late in the window counts as periodic.  Returns (P, i0), where i0 is the index
    of the first maximum from which the sequence repeats with period P up to the last maximum, or
    (None, None) if the end of the run is aperiodic."""
    tol = max(0.01 * amp, 1e-3)
    n3 = len(pk) // 3
    for P in range(1, PMAX + 1):
        n = max(n3, 3 * P, 40)
        if n > len(pk):
            break
        q = pk[-n:]
        if np.max(np.abs(q[P:] - q[:-P])) < tol:
            bad = np.nonzero(np.abs(pk[P:] - pk[:-P]) >= tol)[0]
            return P, (int(bad[-1]) + 1 if len(bad) else 0)
    return None, None


def lobe_switches(v1):
    """Number of changes of the hysteretic sign of v1 (threshold LOBE_TH)."""
    state, switches = 0, 0
    for x in v1[:: max(1, len(v1) // 200000)]:
        sg = 1 if x > LOBE_TH else (-1 if x < -LOBE_TH else 0)
        if sg != 0:
            if state != 0 and sg != state:
                switches += 1
            state = sg
    return switches


def classify(t, v1, v2, vl, t0):
    """Classify the trajectory after t0 (signals relative to vcm)."""
    m = t >= t0
    t, v1, v2, vl = t[m], v1[m], v2[m], vl[m]
    if len(t) < 100:
        return dict(cls="error")
    res = {}
    amp = float(np.ptp(v1))
    res["v1pp"] = amp
    res["v2pp"] = float(np.ptp(v2))
    res["vlpp"] = float(np.ptp(vl))
    res["v1min"], res["v1max"] = float(v1.min()), float(v1.max())
    res["rail"] = bool(max(abs(v1).max(), abs(v2).max(), abs(vl).max()) > 1.0)
    if amp < 5e-3:
        res.update(cls="fixed-point", switches=0, period=None)
        return res
    # tail of the window: a trajectory at rest has a constant peak sequence, which the periodicity
    # test would accept as period 1, so test for it first
    tail = t >= t[-1] - 0.1 * (t[-1] - t[0])
    res["v1pp_tail"] = float(np.ptp(v1[tail]))
    res["v1_tail_mean"] = float(v1[tail].mean())
    if res["v1pp_tail"] < 5e-3:
        res.update(cls="stopped", switches=None, period=None)
        return res
    # lobe switching: hysteretic sign of v1, fixed threshold of +-40 mV around vcm.  (A threshold
    # relative to the peak excursion counted the small inner swings of a one-lobe orbit as switches.)
    switches = lobe_switches(v1)
    res["switches"] = switches
    tu = np.linspace(t[0], t[-1], min(len(t), 400000))
    vu = np.interp(tu, t, v1)
    pk, tp = peaks(tu, vu)
    res["npeaks"] = int(len(pk))
    per, i0 = find_period(pk, amp) if len(pk) >= 40 else (None, None)
    res["period"] = per
    if per:
        # time from which the orbit repeats up to the end of the run, and the lobe switches on it
        res["periodic_from_s"] = float(tp[i0])
        res["switches_periodic"] = lobe_switches(v1[t >= tp[i0]])
        k = (len(pk) - i0 - 1) // per
        if k >= 1:
            res["f_orbit_hz"] = float(k / (tp[i0 + k * per] - tp[i0]))
    if amp > 0.9 or res["rail"]:
        res["cls"] = "large-cycle"
    elif per and len(pk) > 3:
        # periodic at the end of the run: one lobe or both, judged on the periodic part only
        res["cls"] = "periodic-window" if res["switches_periodic"] > 0 else "periodic-%d" % per
    elif switches >= 4:
        res["cls"] = "double-scroll"
    elif switches == 0 and len(pk) > 3:
        res["cls"] = "single-scroll"
    else:
        res["cls"] = "transient/other"
    # dominant spectral line of v1 (spiral frequency)
    sp = np.abs(np.fft.rfft((vu - vu.mean()) * np.hanning(len(vu))))
    fr = np.fft.rfftfreq(len(vu), tu[1] - tu[0])
    res["fpeak_hz"] = float(fr[1 + np.argmax(sp[1:])])
    hf = fr > 50e3
    res["fspec_hz"] = float(fr[hf][np.argmax(sp[hf])]) if hf.any() else None   # spiral line
    # mean spiral frequency: V1 maxima per second
    res["fspiral_hz"] = float(len(pk) / (t[-1] - t[0]))
    return res


def run_one(a, tag):
    wd = os.path.join(a.outdir, tag)
    os.makedirs(wd, exist_ok=True)
    tb = make_tb(a, wd)
    with open(os.path.join(wd, "tb.sp"), "w") as f:
        f.write(tb)
    p = subprocess.run(["ngspice", "-b", os.path.join(wd, "tb.sp")], capture_output=True, text=True)
    with open(os.path.join(wd, "ngspice.log"), "w") as f:
        f.write(p.stdout + p.stderr)
    base = dict(tag=tag, code=a.code, corner=a.corner, temp=a.temp, vdd=a.vdd, seed=a.mm_seed,
                method=a.method, tmax=a.tmax)
    if a.op:
        try:
            d = np.loadtxt(os.path.join(wd, "op.txt"))
            d = d.reshape(-1)
        except Exception:  # noqa
            return dict(base, cls="sim-error")
        # wrdata writes (index, value) pairs
        v = d[1::2]
        r = dict(base, dv1=float(v[0] - v[3]), dv2=float(v[1] - v[3]), dvl=float(v[2] - v[3]), vcm=float(v[3]),
                 rst=float(v[4]), rstb=float(v[5]) if a.netlist == DEF_NETLIST else None,
                 vbn=float(v[6]), idd=float(-v[7]))
        gp = os.path.join(wd, "gm.txt")
        if os.path.exists(gp):
            g = np.loadtxt(gp).reshape(-1)[1::2]
            r["gm_uS"] = {k: float(x * 1e6) for k, x in zip(("R", "Db", "Da", "gA", "gL", "buf"), g)}
        with open(os.path.join(wd, "result.json"), "w") as f:
            json.dump(r, f, indent=1)
        return r
    try:
        d = np.loadtxt(os.path.join(wd, "out.txt"), skiprows=1)
    except Exception:  # noqa
        return dict(base, cls="sim-error")
    t = d[:, 0]
    vcm = d[:, 4]
    v1, v2, vl = d[:, 1] - vcm, d[:, 2] - vcm, d[:, 3] - vcm
    t0 = a.tsettle if a.tsettle else spice_time(a.tstop) / 3
    r = classify(t, v1, v2, vl, t0)
    w = t >= t0
    r.update(base, vcm=float(vcm[-1]), vbr=float(d[-1, 9]), vbn=float(d[-1, 8]),
             idd=float(-d[w, 10].mean()), iddmax=float(-d[:, 10].min()),
             pad0pp=float(np.ptp(d[w, 11])), pad1pp=float(np.ptp(d[w, 12])),
             ua0pp=float(np.ptp(d[w, 5])), ua1pp=float(np.ptp(d[w, 6])))
    with open(os.path.join(wd, "result.json"), "w") as f:
        json.dump(r, f, indent=1)
    if a.keep:
        np.save(os.path.join(wd, "out.npy"), d.astype(np.float32))
    os.remove(os.path.join(wd, "out.txt"))
    return r


def parse_codes(s):
    if ":" in s:
        a, b, c = (int(x) for x in s.split(":"))
        return list(range(a, b + 1, c))
    return [int(x) for x in s.split(",")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["run", "sweep", "corners", "mismatch"])
    ap.add_argument("--code", type=int, default=128)
    ap.add_argument("--code2", type=int, default=None)
    ap.add_argument("--tswitch", type=float, default=None)
    ap.add_argument("--codes", default="0:255:16")
    ap.add_argument("--corner", default="typical")
    ap.add_argument("--temp", type=float, default=27)
    ap.add_argument("--corners", default="typical,ff,ss,fs,sf")
    ap.add_argument("--temps", default="-40,27,85")
    ap.add_argument("--vdd", type=float, default=3.3)
    ap.add_argument("--tramp", type=float, default=10e-6)
    ap.add_argument("--trst", type=float, default=30e-6)
    ap.add_argument("--tstop", default="3m")
    ap.add_argument("--tprint", default="100n", help="output step (linearized)")
    ap.add_argument("--tmax", default="20n", help="maximum internal time step (20n for the extracted netlist; see README, Corners on the extracted netlist)")
    ap.add_argument("--rstpwl", default=None, help="PWL body for rst_n (overrides --trst/--no-reset)")
    ap.add_argument("--mm-seed", type=int, default=None, help="enable PDK mismatch with this seed")
    ap.add_argument("--seeds", default=None, help="mode mismatch: comma list of seeds")
    ap.add_argument("--load", default=None, help="'R,C' scope load at each pad instead of 10Meg")
    ap.add_argument("--uisrc", default=None, help="file with lines '<bit> <source spec>' replacing VUI<bit>")
    ap.add_argument("--vdds", default="3.3", help="mode corners: comma list of supplies")
    ap.add_argument("--op", action="store_true", help="operating point only (with rst_n held low)")
    ap.add_argument("--tsettle", type=float, default=None)
    ap.add_argument("--kick", type=float, default=0.0, help="kick current into v1 [A], 100 ns long")
    ap.add_argument("--tkick", type=float, default=None, help="kick start time [s] (default: 1 us after reset)")
    ap.add_argument("--method", default="gear", choices=["gear", "trap"], help="ngspice integration method")
    ap.add_argument("--no-reset", action="store_true")
    ap.add_argument("--rst-edge", type=float, default=1e-8, help="rst_n rise time [s]")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--netlist", default=DEF_NETLIST)
    ap.add_argument("--outdir", default=os.path.join(ROOT, "sim", "runs"))
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--summary", default=None)
    a = ap.parse_args()
    a.netlist = os.path.abspath(a.netlist)

    if a.op and not a.rstpwl:
        a.rstpwl = "0 0"          # rst_n held low
    jobs = []
    codes = parse_codes(a.codes) if a.mode != "run" else [a.code]
    if a.mode == "run":
        jobs = [(a.code, a.corner, a.temp, a.vdd, a.mm_seed)]
    elif a.mode == "sweep":
        jobs = [(c, a.corner, a.temp, a.vdd, a.mm_seed) for c in codes]
    elif a.mode == "corners":
        jobs = [(c, k, float(t), float(v), a.mm_seed) for k in a.corners.split(",") for t in a.temps.split(",")
                for v in a.vdds.split(",") for c in codes]
    else:
        jobs = [(c, k, float(t), a.vdd, int(sd)) for k in a.corners.split(",") for t in a.temps.split(",")
                for sd in a.seeds.split(",") for c in codes]

    def work(j):
        import copy
        b = copy.copy(a)
        b.code, b.corner, b.temp, b.vdd, b.mm_seed = j
        if b.rstpwl:
            b.rstpwl = b.rstpwl.replace("VDD", f"{b.vdd:g}")
        if a.tag and a.mode == "run":
            tag = a.tag
        else:
            tag = f"{a.tag + '_' if a.tag else ''}{b.corner}_T{int(b.temp)}"
            if len(a.vdds.split(",")) > 1 or b.vdd != 3.3:
                tag += f"_V{b.vdd:g}"
            if b.mm_seed is not None:
                tag += f"_s{b.mm_seed}"
            tag += f"_c{b.code:03d}"
        return run_one(b, tag)

    results = []
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for r in ex.map(work, jobs):
            results.append(r)
            print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()
                              if k in ("tag", "cls", "switches", "v1pp", "v2pp", "vlpp", "period", "fspiral_hz", "rail", "vcm", "idd",
                                       "dv1", "dv2", "dvl")}), flush=True)
    if a.summary:
        with open(a.summary, "w") as f:
            json.dump(results, f, indent=1)


if __name__ == "__main__":
    main()
