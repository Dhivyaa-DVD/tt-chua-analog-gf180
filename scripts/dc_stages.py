#!/usr/bin/env python3
"""DC and small-signal stages of the stability evidence (schematic netlist, ngspice).

  dc_stages.py equil --conds typical:27:3.3,ss:-40:3.0 [--seed N] --out f.json
      P1: equilibria and their stability.  For each condition (corner:temp:vdd[:seed]):
      1. DC sweep of V1 - vcm forced by a source (V2 and VL free): every zero of the source current
         is an equilibrium of the full circuit.
      2. .op with V1 - vcm forced at each zero (two Newton steps on the source current) gives the
         equilibrium (all nodes; residual current in the result).
      3. AC at 10 kHz with V1, V2, VL held at the equilibrium: the 3x3 admittance Y = A - jwC gives
         the Jacobian J = C^-1 A of C dv/dt = F(v) (behav_model.jacobian) and its eigenvalues.
      4. Transient (trap, largest step 20 ns, 1 ms) from the .op solution with V1 offset by 10 uV:
         the growth rate of |V1 - V1eq| (envelope from 0.1 mV to 1 mV) must be above 0.
  dc_stages.py dcmc --seeds 1:1000 --out f.json
      DC Monte Carlo (PDK mismatch, typical 27 C, 3.3 V, code 128): diode slopes Ga, Gb, breakpoint
      E1 and offset; G of the R OTA; gyrator gm product gA*gL; V2 limiter thresholds.  Output
      currents are read through 0 V sources in series with the OTA outputs (a copy of the netlist).
  dc_stages.py params --conds typical:27:3.3,ff:85:3.3 --out f.json
      The same DC parameters without mismatch, per condition.
  dc_stages.py gcode --out f.json
      G of the R OTA against the code (nominal), for the code scale of the dcmc mapping.

Run inside the analog toolchain (`an`, PDK_ROOT set, ngspice on PATH).
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim_chua  # noqa: E402
from behav_model import jacobian  # noqa: E402

ROOT = sim_chua.ROOT
# forcing sources are referred to a buffered copy of vcm: referred to vcm itself, their currents flow
# into the vcm divider (~53 kOhm) and the DC solution can move vcm (down to 0.4 V in one sweep)
VREF = "EVREF vref 0 xdut.vcm 0 1"


def header(corner, temp, vdd, seed=None, code=128, netlist=None, method="gear", workdir="."):
    """Testbench up to (not including) the .control section: DC supply, rst_n high, code on ui_in."""
    args = ["run", "--op", "--corner", corner, f"--temp={temp}", "--vdd", str(vdd), "--code", str(code),
            "--method", method, "--rstpwl", f"0 0 1e-9 {vdd:g}"]
    if seed is not None:
        args += ["--mm-seed", str(seed)]
    if netlist:
        args += ["--netlist", netlist]
    a = sim_chua.make_parser().parse_args(args)
    a.netlist = os.path.abspath(a.netlist)
    tb = sim_chua.make_tb(a, workdir)
    return tb[:tb.index("\n.control")] + "\n"


def ngspice(deck, wd, name):
    p = os.path.join(wd, name + ".sp")
    open(p, "w").write(deck)
    r = subprocess.run(["ngspice", "-b", p], cwd=wd, capture_output=True, text=True)
    open(os.path.join(wd, name + ".log"), "w").write(r.stdout + r.stderr)
    return r.stdout


def grab(out, key):
    """Values printed as 'key = value' by ngspice 'print'."""
    m = re.findall(rf"^{re.escape(key)}\s*=\s*(\S+)", out, re.M | re.I)
    return float(m[-1]) if m else None


# ---------------------------------------------------------------- equil (P1)
def equil(cond, wd):
    corner, temp, vdd = cond["corner"], cond["temp"], cond["vdd"]
    seed = cond.get("seed")
    H = header(corner, temp, vdd, seed, workdir=wd, method="gear")
    res = dict(cond)
    # 1. sweep
    d = H + "\n".join([VREF, "VF1 xdut.v1 vref DC 0", ".control", "set num_threads=1",
                       *halves("VF1", 0.9, 0.002, "i(VF1) v(xdut.v2) v(xdut.vl) v(xdut.vcm)", f"{wd}/sw"),
                       ".endc", ".end"]) + "\n"
    ngspice(d, wd, "sweep")
    try:
        s = load_halves(os.path.join(wd, "sw"))
    except Exception:  # noqa
        return dict(res, error="sweep failed")
    v1, i1, v2, vl, vcm = s[:, 0], s[:, 1], s[:, 3], s[:, 5], s[:, 7]
    zs = []
    for k in np.nonzero(np.sign(i1[1:]) != np.sign(i1[:-1]))[0]:
        f = i1[k] / (i1[k] - i1[k + 1])
        zs.append(dict(dv1=float(v1[k] + f * (v1[k + 1] - v1[k])), v2=float(v2[k] + f * (v2[k + 1] - v2[k])),
                       vl=float(vl[k] + f * (vl[k + 1] - vl[k])), vcm=float(vcm[k]),
                       slope=float((i1[k + 1] - i1[k]) / (v1[k + 1] - v1[k]))))
    res["n_equilibria"] = len(zs)
    res["sweep_range"] = [-0.9, 0.9]
    eqs = []
    for n, z in enumerate(zs):
        e = dict(dv1_sweep=z["dv1"], slope_sweep_S=z["slope"])
        # 2. exact equilibrium: V1 - vcm forced at the zero of the sweep, refined by two Newton steps
        #    on the source current (a free .op with .nodeset can fall into another equilibrium)
        x, q, res_i = z["dv1"], None, None
        for it in range(3):
            d = H + "\n".join([VREF, f"VF1 xdut.v1 vref DC {x:.12f}", ".control", "set num_threads=1", "set numdgt=12", "op",
                               "print v(xdut.v1) v(xdut.v2) v(xdut.vl) v(xdut.vcm) i(VF1)", ".endc", ".end"]) + "\n"
            out = ngspice(d, wd, f"op{n}_{it}")
            q = [grab(out, f"v(xdut.{v})") for v in ("v1", "v2", "vl", "vcm")]
            res_i = grab(out, "i(vf1)")
            if None in q or res_i is None:
                break
            if it < 2:
                x -= res_i / z["slope"]
        if q is None or None in q or res_i is None:
            eqs.append(dict(e, error="op failed")); continue
        e.update(v1=q[0], v2=q[1], vl=q[2], vcm=q[3], dv1=q[0] - q[3], dv2=q[1] - q[3], dvl=q[2] - q[3],
                 residual_A=res_i)
        e["op_matches_sweep"] = bool(abs(e["dv1"] - z["dv1"]) < 0.01)
        # 3. admittance matrix at the equilibrium
        L = [f"VF1 xdut.v1 0 DC {q[0]:.10f} AC 0", f"VF2 xdut.v2 0 DC {q[1]:.10f} AC 0",
             f"VFL xdut.vl 0 DC {q[2]:.10f} AC 0", ".control", "set num_threads=1", "set numdgt=12", "op",
             "print i(VF1) i(VF2) i(VFL)"]
        for j, src in enumerate(("VF1", "VF2", "VFL")):
            for k, s2 in enumerate(("VF1", "VF2", "VFL")):
                L.append(f"alter @{s2.lower()}[acmag] = {1 if k == j else 0}")
            L += ["ac lin 1 10k 10k"] + [f"print real(i({x})) imag(i({x}))" for x in ("VF1", "VF2", "VFL")]
        L += [".endc", ".end"]
        out = ngspice(H + "\n".join(L) + "\n", wd, f"ac{n}")
        vals = re.findall(r"^(real|imag)\(i\((vf1|vf2|vfl)\)\)\s*=\s*(\S+)", out, re.M | re.I)
        if len(vals) != 18:
            eqs.append(dict(e, error="ac failed")); continue
        Y = np.zeros((3, 3), complex)
        for idx in range(9):
            j, i = divmod(idx, 3)        # column j = driven node, row i = measured source
            re_, im_ = float(vals[2 * idx][2]), float(vals[2 * idx + 1][2])
            Y[i, j] = re_ + 1j * im_
        w = 2 * np.pi * 1e4
        A, C = Y.real, -Y.imag / w
        e["dc_residual_A"] = [grab(out, f"i({x})") for x in ("vf1", "vf2", "vfl")]
        e["A_uS"] = (A * 1e6).round(4).tolist()
        e["C_pF"] = (C * 1e12).round(4).tolist()
        J, ev = jacobian(A, C)
        e["eig_per_s"] = [[float(x.real), float(x.imag)] for x in ev]
        e["eig_max_re"] = float(max(x.real for x in ev))
        # 4. transient from the equilibrium + 10 uV on V1
        d = H.replace(".options method=gear", ".options method=trap") + "\n".join([
            f".ic v(xdut.v1)={q[0] + 1e-5:.10f} v(xdut.v2)={q[1]:.10f} v(xdut.vl)={q[2]:.10f}",
            ".control", "set num_threads=1", "save v(xdut.v1)", "tran 20n 1m 0 20n", "linearize",
            f"wrdata {wd}/tr{n}.txt v(xdut.v1)", ".endc", ".end"]) + "\n"
        out = ngspice(d, wd, f"tr{n}")
        try:
            t = np.loadtxt(os.path.join(wd, f"tr{n}.txt"))
            dv = np.abs(t[:, 1] - q[0])
            tt = t[:, 0]
            e["dv1_start_V"] = float(dv[0])
            e["dv1_end_V"] = float(dv[-1])
            env = np.maximum.accumulate(dv)
            t1 = tt[np.argmax(env > 1e-4)] if (env > 1e-4).any() else None
            t2 = tt[np.argmax(env > 1e-3)] if (env > 1e-3).any() else None
            if t1 is not None and t2 is not None and t2 > t1:
                e["growth_per_s"] = float(np.log(10) / (t2 - t1))
                e["growth_method"] = "envelope 0.1 -> 1 mV"
            else:
                # no growth to 1 mV in 1 ms: fit the log of the envelope maxima over the run
                k = max(1, len(dv) // 50)
                mx = np.array([dv[i:i + k].max() for i in range(0, len(dv) - k + 1, k)])
                tm = np.array([tt[i] for i in range(0, len(dv) - k + 1, k)])
                g = np.polyfit(tm[5:], np.log(np.maximum(mx[5:], 1e-12)), 1)[0]
                e["growth_per_s"] = float(g)
                e["growth_method"] = "log-envelope fit over 1 ms"
            e["unstable"] = bool(e["growth_per_s"] > 0)
        except Exception as ex:  # noqa
            e["error"] = f"tran failed: {ex}"
        eqs.append(e)
    res["equilibria"] = eqs
    res["all_unstable"] = bool(eqs) and all(x.get("unstable") for x in eqs)
    return res


# ---------------------------------------------------------------- dcmc
METERED = {"XDA": 3, "XDB": 3, "XR1": 3, "XGA": 3, "XGL": 3}   # instance -> index of the 'out' token


def metered_netlist(src, dst):
    """Copy of the netlist with a 0 V source in series with each metered OTA output and with the
    output of the V2 limiter (new port 'nout' of lim_2)."""
    out = []
    for ln in open(src).read().splitlines():
        t = ln.split()
        if t and t[0] in METERED:
            k = METERED[t[0]]
            node = t[k]
            t[k] = f"{node}_m{t[0]}"
            out.append(" ".join(t))
            out.append(f"VM{t[0]} {node}_m{t[0]} {node} 0")
            continue
        if ln.startswith(".subckt lim_"):
            out.append(ln + " nout"); continue
        if re.match(r"^XMQ[12]O node ", ln):
            out.append(ln.replace(" node ", " nout ", 1)); continue
        if re.match(r"^XQ\w+ ", ln):
            t = ln.split()
            out.append(" ".join(t[:-1] + [f"{t[1]}_mlim", t[-1]]))
            out.append(f"VMLIM {t[1]}_mlim {t[1]} 0")
            continue
        out.append(ln)
    open(dst, "w").write("\n".join(out) + "\n")


def halves(src, hi, step, vecs, path):
    """Two DC sweeps of src that both start at 0 (0 -> +hi, 0 -> -hi), joined in ascending order, so
    that each sweep continues from the operating point at the origin."""
    return [f"dc {src} 0 {hi} {step}", f"wrdata {path}_p.txt {vecs}",
            f"dc {src} 0 {-hi} {-step}", f"wrdata {path}_n.txt {vecs}"]


def load_halves(path):
    p, n = np.loadtxt(path + "_p.txt"), np.loadtxt(path + "_n.txt")
    return np.vstack([n[::-1], p[1:]])


def slope(x, y, lo, hi):
    m = (x >= lo) & (x <= hi)
    return float(np.polyfit(x[m], y[m], 1)[0])


def dcmc_one(seed, a, corner="typical", temp=27.0, vdd=3.3):
    try:
        return _dcmc_one(seed, a, corner, temp, vdd)
    except Exception as ex:  # noqa
        return dict(seed=seed, corner=corner, temp=temp, vdd=vdd, error=f"{type(ex).__name__}: {ex}")


def _dcmc_one(seed, a, corner, temp, vdd):
    wd = tempfile.mkdtemp(dir=a.tmp, prefix=f"dcmc{seed}_")
    nl = os.path.join(wd, "metered.spice")
    metered_netlist(a.netlist, nl)
    H = header(corner, temp, vdd, seed, netlist=nl, workdir=wd)
    br = {k: f"v.xdut.vm{k.lower()}#branch" for k in list(METERED) + ["LIM"]}
    d = H + "\n".join([
        VREF, "VF1 xdut.v1 vref DC 0", "VF2 xdut.v2 vref DC 0", "VFL xdut.vl vref DC 0",
        ".control", "set num_threads=1",
        *halves("VF1", 0.6, 0.005, f"{br['XDA']} {br['XDB']} {br['XR1']}", f"{wd}/s1"),
        *halves("VF2", 0.5, 0.0025, f"{br['LIM']} {br['XGA']}", f"{wd}/s2"),
        *halves("VFL", 0.1, 0.0025, f"{br['XGL']}", f"{wd}/s3"),
        ".endc", ".end"]) + "\n"
    ngspice(d, wd, "dcmc")
    try:
        s1, s2, s3 = (load_halves(os.path.join(wd, f)) for f in ("s1", "s2", "s3"))
    except Exception:  # noqa
        return dict(seed=seed, corner=corner, temp=temp, vdd=vdd, error="ngspice failed")
    # source current = current from the OTA output into the node (+ terminal at the OTA side)
    x = s1[:, 0]
    iD = s1[:, 1] + s1[:, 3]           # Da + Db: the Chua diode (current into v1)
    iR = s1[:, 5]
    r = dict(seed=seed, corner=corner, temp=temp, vdd=vdd)
    # slopes of the current INTO the node: the diode slopes are negative conductances, so Ga_uS and
    # Gb_uS are reported as magnitudes (|Ga|, |Gb|)
    r["Ga_uS"] = 1e6 * slope(x, iD, -0.02, 0.02)
    r["Gb_uS"] = 1e6 * 0.5 * (slope(x, iD, 0.30, 0.45) + slope(x, iD, -0.45, -0.30))
    # breakpoints: intersections of the inner line with the two outer lines
    pi, pp, pn = np.polyfit(x[np.abs(x) <= 0.02], iD[np.abs(x) <= 0.02], 1), \
        np.polyfit(x[(x >= 0.3) & (x <= 0.45)], iD[(x >= 0.3) & (x <= 0.45)], 1), \
        np.polyfit(x[(x <= -0.3) & (x >= -0.45)], iD[(x <= -0.3) & (x >= -0.45)], 1)
    e_p = (pp[1] - pi[1]) / (pi[0] - pp[0])
    e_n = (pn[1] - pi[1]) / (pi[0] - pn[0])
    r["E1p_V"], r["E1n_V"] = float(e_p), float(e_n)
    r["E1_V"] = float(0.5 * (e_p - e_n))
    r["diode_offset_mV"] = float(-1e3 * pi[1] / pi[0])
    r["G_uS"] = -1e6 * slope(x, iR, -0.02, 0.02)          # R OTA: current gm*(v2 - v1) into v1
    v = s2[:, 0]
    il = s2[:, 1]
    r["gA_uS"] = -1e6 * slope(v, s2[:, 3], -0.01, 0.01)   # XGA: gm*(vcm - v2) into vl
    r["gL_uS"] = 1e6 * slope(s3[:, 0], s3[:, 1], -0.01, 0.01)
    r["gAgL_uS2"] = r["gA_uS"] * r["gL_uS"]
    # limiter: conductance at the origin; threshold on each side = knee of the dead zone, the zero
    # of the straight line fitted to the limiter current between 0.5 uA and 4 uA (above the knee the
    # current rises at ~90 uS); slope = that conductance
    r["glim0_nS"] = -1e9 * slope(v, il, -0.01, 0.01)
    thr = {}
    for side, m in (("p", v > 0), ("n", v < 0)):
        sel = m & (np.abs(il) > 0.5e-6) & (np.abs(il) < 4e-6)
        k = np.polyfit(v[sel], il[sel], 1)
        thr[side] = float(-k[1] / k[0])
        r[f"glim_{side}_uS"] = float(-1e6 * k[0])
    tp, tn = thr["p"], thr["n"]
    r["lim_thr_p_V"], r["lim_thr_n_V"] = float(tp), float(tn)
    r["lim_thr_V"] = float(min(tp, -tn))
    r["lim_isat_uA"] = [float(1e6 * il[0]), float(1e6 * il[-1])]
    if not a.keep:
        subprocess.run(["rm", "-rf", wd])
    else:
        r["dir"] = wd
    return r


def gcode(a):
    wd = tempfile.mkdtemp(dir=a.tmp, prefix="gcode_")
    nl = os.path.join(wd, "metered.spice")
    metered_netlist(a.netlist, nl)
    H = header("typical", 27, 3.3, None, netlist=nl, workdir=wd)
    L = [VREF, "VF1 xdut.v1 vref DC 0", "VF2 xdut.v2 vref DC 0", "VFL xdut.vl vref DC 0",
         ".control", "set num_threads=1"]
    codes = list(range(0, 256, 8)) + [255]
    for c in codes:
        for i in range(8):
            L.append(f"alter VUI{i} dc = {((c >> i) & 1) * 3.3}")
        L += ["dc VF1 0 0.01 0.005", f"wrdata {wd}/g{c}.txt v.xdut.vmxr1#branch"]
    L += [".endc", ".end"]
    ngspice(H + "\n".join(L) + "\n", wd, "gcode")
    G = {}
    for c in codes:
        s = np.loadtxt(os.path.join(wd, f"g{c}.txt"))
        G[c] = -1e6 * float(np.polyfit(s[:, 0], s[:, 1], 1)[0])
    return G


# ---------------------------------------------------------------- dcmc -> edge margins
def behav_edges(P, lo=1.0, hi=1.4, n=7):
    """Lower and upper edge (G/G0) of the double-scroll range of the behavioral model (bisection)."""
    import behav_model as bm

    def ds(g):
        t, y = bm.run(P, g, T=2e-3)
        return bm.classify(t, y[0], y[1])[0] == "double-scroll"
    grid = np.arange(lo, hi + 1e-9, 0.02)
    ok = [ds(g) for g in grid]
    if not any(ok):
        return None
    i0 = ok.index(True)
    i1 = len(ok) - 1 - ok[::-1].index(True)
    edges = []
    for out_, in_ in ((grid[max(i0 - 1, 0)], grid[i0]), (grid[min(i1 + 1, len(grid) - 1)], grid[i1])):
        for _ in range(n):
            m = 0.5 * (out_ + in_)
            if ds(m):
                in_ = m
            else:
                out_ = m
        edges.append(0.5 * (out_ + in_))
    return edges


def behav_sensitivity(nom):
    """d ln(G_edge) / d ln(p) of both edges of the behavioral model, p = |Ga|, |Gb|, gA*gL, E1, at
    the nominal transistor-level parameters nom (dcmc means).  Central differences of +-5 %."""
    import behav_model as bm
    G0 = nom["G_uS"] * 1e-6
    base = dict(bm.P, C1=4.6e-12, C2=40.6e-12, CL=4.2e-12, G0=G0, Vov_R=0.55, Vov_b=0.76, Vov_L=0.4, Vov_Lb=0.4)

    def params(Ga, Gb, gAgL, E1):
        p = dict(base, ka=(Ga - Gb) / G0, kb=Gb / G0, Vov_a=E1 / np.sqrt(2))
        gl = np.sqrt(gAgL) * 1e-6
        p["gml"], p["gmlb"] = gl, gl
        return p
    x0 = dict(Ga=nom["Ga_uS"] * 1e-6, Gb=nom["Gb_uS"] * 1e-6, gAgL=nom["gAgL_uS2"], E1=nom["E1_V"])
    e0 = behav_edges(params(**x0))
    sens = {}
    for k in x0:
        xp, xm = dict(x0), dict(x0)
        xp[k] *= 1.05
        xm[k] /= 1.05
        ep, em = behav_edges(params(**xp)), behav_edges(params(**xm))
        sens[k] = [float((np.log(ep[i]) - np.log(em[i])) / (2 * np.log(1.05))) for i in (0, 1)]
    return dict(edges_G_over_G0=e0, sens=sens)


def dcmap(a):
    """Map the DC Monte Carlo onto edge margins (codes) at typical 27 C, 3.3 V.

    Nominal edges c_lo, c_hi: transistor level (window/edges stages).  A die with parameters p_i moves
    both edges in G by d ln G_edge = sum_i s_i d ln p_i (s_i from the behavioral model) and has its own
    G at code 128; with k = d ln G / d code at 128 (gcode), its code-equivalent shift is
    dc = (d ln G128 - sum_i s_i d ln p_i) / k, margins m_lo = (128 - c_lo) + dc, m_hi = (c_hi - 128) - dc."""
    R = [r for r in json.load(open(a.dcmc)) if "error" not in r]
    G = {int(k): v for k, v in json.load(open(a.gcode)).items()}
    k = (np.log(G[136]) - np.log(G[120])) / 16
    keys = {"Ga": "Ga_uS", "Gb": "Gb_uS", "gAgL": "gAgL_uS2", "E1": "E1_V"}
    nom = {v: float(np.mean([r[v] for r in R])) for v in list(keys.values()) + ["G_uS"]}
    bs = behav_sensitivity(nom)
    c_lo, c_hi = a.edges
    out = dict(k_per_code=float(k), G_by_code_uS=G, nominal=nom, behav=bs, c_lo=c_lo, c_hi=c_hi, dice=[])
    contrib = {kk: [] for kk in list(keys) + ["G128"]}
    for r in R:
        d = {kk: np.log(r[v] / nom[v]) for kk, v in keys.items()}
        dG = np.log(r["G_uS"] / nom["G_uS"])
        # the two edges have their own sensitivities: use each for its own margin
        dc_lo = (dG - sum(bs["sens"][kk][0] * d[kk] for kk in keys)) / k
        dc_hi = (dG - sum(bs["sens"][kk][1] * d[kk] for kk in keys)) / k
        out["dice"].append(dict(seed=r["seed"], m_lo=float(128 - c_lo + dc_lo), m_hi=float(c_hi - 128 - dc_hi)))
        for kk in keys:
            contrib[kk].append([bs["sens"][kk][0] * d[kk] / k, bs["sens"][kk][1] * d[kk] / k])
        contrib["G128"].append([dG / k, dG / k])
    rank = []
    for kk, v in contrib.items():
        v = np.array(v)
        rank.append(dict(param=kk, sigma_codes_lo=float(v[:, 0].std(ddof=1)), sigma_codes_hi=float(v[:, 1].std(ddof=1))))
    tot_lo = sum(x["sigma_codes_lo"] ** 2 for x in rank)
    tot_hi = sum(x["sigma_codes_hi"] ** 2 for x in rank)
    for x in rank:
        x["share_lo"] = x["sigma_codes_lo"] ** 2 / tot_lo
        x["share_hi"] = x["sigma_codes_hi"] ** 2 / tot_hi
    out["ranking"] = sorted(rank, key=lambda x: -(x["share_lo"] + x["share_hi"]))
    m = np.array([[x["m_lo"], x["m_hi"]] for x in out["dice"]])
    out["margin_lo"] = dict(mean=float(m[:, 0].mean()), sigma=float(m[:, 0].std(ddof=1)), min=float(m[:, 0].min()))
    out["margin_hi"] = dict(mean=float(m[:, 1].mean()), sigma=float(m[:, 1].std(ddof=1)), min=float(m[:, 1].min()))
    out["dice_below_16"] = int(np.sum(m.min(axis=1) < 16))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["equil", "dcmc", "params", "gcode", "map"])
    ap.add_argument("--dcmc", default=None, help="map: dcmc.json")
    ap.add_argument("--gcode", default=None, help="map: gcode.json")
    ap.add_argument("--edges", default=None, help="map: 'c_lo,c_hi' nominal edge codes at typical 27 C")
    ap.add_argument("--conds", default=None, help="equil: comma list corner:temp:vdd[:seed]")
    ap.add_argument("--seeds", default="1:1000")
    ap.add_argument("--netlist", default=sim_chua.DEF_NETLIST)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--tmp", default=None)
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.mode == "map":
        a.edges = [int(x) for x in a.edges.split(",")]
        r = dcmap(a)
        json.dump(r, open(a.out, "w"), indent=1)
        print(json.dumps({k: r[k] for k in ("k_per_code", "behav", "margin_lo", "margin_hi", "dice_below_16", "ranking")}, indent=1))
        return
    a.netlist = os.path.abspath(a.netlist)
    if a.tmp:
        os.makedirs(a.tmp, exist_ok=True)
    if a.mode == "equil":
        conds = []
        for c in a.conds.split(","):
            t = c.split(":")
            d = dict(corner=t[0], temp=float(t[1]), vdd=float(t[2]))
            if len(t) > 3:
                d["seed"] = int(t[3])
            conds.append(d)

        def work(cd):
            wd = tempfile.mkdtemp(dir=a.tmp, prefix="equil_")
            r = equil(cd, wd)
            if not a.keep:
                subprocess.run(["rm", "-rf", wd])
            return r
        with cf.ThreadPoolExecutor(a.jobs) as ex:
            R = []
            for r in ex.map(work, conds):
                R.append(r)
                print(json.dumps(dict(cond=[r["corner"], r["temp"], r["vdd"], r.get("seed")], n=r.get("n_equilibria"),
                                      unstable=r.get("all_unstable"),
                                      growth=[round(e.get("growth_per_s", 0)) for e in r.get("equilibria", [])],
                                      eig=[round(e.get("eig_max_re", 0)) for e in r.get("equilibria", [])])), flush=True)
        json.dump(R, open(a.out, "w"), indent=1)
    elif a.mode == "dcmc":
        s0, s1 = (int(x) for x in a.seeds.split(":"))
        with cf.ThreadPoolExecutor(a.jobs) as ex:
            R = list(ex.map(lambda s: dcmc_one(s, a), range(s0, s1 + 1)))
        json.dump(R, open(a.out, "w"), indent=1)
        ok = [r for r in R if "error" not in r]
        for k in ("Ga_uS", "Gb_uS", "E1_V", "diode_offset_mV", "G_uS", "gAgL_uS2", "glim0_nS", "lim_thr_V"):
            v = np.array([r[k] for r in ok])
            print(f"{k:16s} mean {v.mean():10.4f}  sigma {v.std(ddof=1) if len(v) > 1 else 0:9.4f}")
        print(f"{len(ok)} of {len(R)} dice without error")
    elif a.mode == "params":
        # nominal (no mismatch) DC parameters per condition corner:temp:vdd
        conds = [c.split(":") for c in a.conds.split(",")]
        with cf.ThreadPoolExecutor(a.jobs) as ex:
            R = list(ex.map(lambda c: dcmc_one(int(c[3]) if len(c) > 3 else None, a, c[0], float(c[1]), float(c[2])),
                            conds))
        json.dump(R, open(a.out, "w"), indent=1)
        for r in R:
            print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()
                              if k in ("corner", "temp", "error", "Ga_uS", "Gb_uS", "E1_V", "G_uS", "gAgL_uS2", "lim_thr_p_V", "lim_thr_n_V")}))
    else:
        json.dump(gcode(a), open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
