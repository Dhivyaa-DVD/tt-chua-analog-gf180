#!/usr/bin/env python3
"""Job lists for scripts/stability_sims.sh (JSON lines for `sim_chua.py jobs`).

  stability_jobs.py <stage> [--evidence sim/evidence/stability] [--netlist N] [--prefix st]

Every transient is gear with a largest step of 20 ns (sim_chua.py defaults) and runs 20 ms, or 20 ms
after the last disturbance, so the run-length rule RL holds without extensions and every class named
"chaotic" comes from a run of 20 ms or more.  Stages that depend on earlier results (edges, c3,
mmsweep, persist, kick, tstep) read the earlier JSON files in the evidence directory.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
CORNERS = [(c, t) for c in ("typical", "ff", "ss", "fs", "sf") for t in (-40, 27, 85)]
VN, VL, VH = 3.3, 3.0, 3.6
D = 128
T20 = "20m"
FUNCTIONAL = ("double-scroll", "periodic-window")
# offsets (V) from vcm of V1, V2, VL for the basin scan: near both outer equilibria (V1 = +-0.23 V),
# at the origin, large states towards both rails, and mixed signs
ICS = ["0.01,0,0", "-0.01,0,0", "0.9,0.4,-0.6", "-0.9,-0.4,0.6", "-0.5,0.3,0.6", "0.5,-0.3,-0.6",
       "0.05,-0.45,0.7", "-0.05,0.45,-0.7", "0.5,0.1,0.2", "-0.5,-0.1,-0.2", "-0.9,-0.4,-0.5", "0.9,0.4,0.5",
       "0.3,0.3,0.9", "-0.3,-0.3,-0.9"]
MM_SETS = [("typical", 27, VN, range(1, 33)), ("ss", -40, VN, range(101, 117)), ("ff", 85, VN, range(201, 217))]
MM_SUPP = [("fs", 27, VL, range(301, 305)), ("fs", 27, VH, range(305, 309)),
           ("sf", 27, VL, range(309, 313)), ("sf", 27, VH, range(313, 317))]


def tagc(p, c, t, v=VN, code=D, seed=None, extra=""):
    s = f"{p}_{c}_T{t}"
    if v != VN:
        s += f"_V{v:g}"
    if seed is not None:
        s += f"_s{seed}"
    return s + f"_c{code:03d}" + extra


G5 = "_g5n"   # tag suffix of the gear 5 ns confirmation runs (stage confirm, confirm5n.json)


def confirm_map(E):
    """Gear 5 ns reruns by the tag of the 20 ns run they confirm."""
    p = os.path.join(E, "confirm5n.json")
    if not os.path.exists(p):
        return {}
    return {r["tag"][:-len(G5)]: r for r in json.load(open(p)) if r.get("tag", "").endswith(G5)}


def apply_confirm(runs, cm):
    """A run with a gear 5 ns rerun takes the class of the rerun (cls); cls20 keeps the 20 ns class.
    A rerun that ends in a simulation error does not replace the class."""
    out = []
    for r in runs:
        c = cm.get(r.get("tag")) if isinstance(r, dict) else None
        if c is not None and c["cls"] != "sim-error":
            r = dict(r, cls20=r["cls"], cls5=c["cls"], cls=c["cls"])
        out.append(r)
    return out


def load(E, name):
    d = json.load(open(os.path.join(E, name)))
    if isinstance(d, list) and name != "confirm5n.json":
        d = apply_confirm(d, confirm_map(E))
    return d


def first_out_cells(runs, c, t):
    """Tags of the first non-functional code on each side of the contiguous functional range around D
    (the cells that set the C4 edges)."""
    by = {r["code"]: r for r in runs if r["corner"] == c and r["temp"] == t}
    tags = []
    for side in (-1, 1):
        for x in sorted((x for x in by if (x - D) * side > 0), key=lambda x: abs(x - D)):
            if by[x]["cls"] not in FUNCTIONAL:
                tags.append(by[x]["tag"])
                break
    return tags


def confirm_tags(E):
    """Tags of the 20 ns runs whose class counts against acceptance and is not the required class:
    not double scroll at 128 (C2, corner128; M1/M4, mismatch), the first non-functional code at each
    edge of the code sweep (C4, C5), codes 120..136 of a die without a double scroll there (M1), and
    every non-functional run of basin, noreset, persist, excursion, xcorner, ramp, biaspin, supply
    (P2, P3, excursion, RB)."""
    def ld(n):
        return load(E, n) if os.path.exists(os.path.join(E, n)) else []
    T = []
    for n in ("corner128.json", "mismatch.json"):
        T += [r["tag"] for r in ld(n) if r["cls"] not in ("double-scroll", "sim-error")]
    sweep = {}
    for r in ld("window.json") + ld("edges.json") + [r for r in ld("corner128.json") if r["vdd"] == VN]:
        sweep[(r["corner"], r["temp"], r["code"])] = r
    if ld("window.json"):
        for c, t in CORNERS:
            T += first_out_cells(list(sweep.values()), c, t)
    mm = {(r["corner"], r["temp"], r["vdd"], r["seed"]): r for r in ld("mismatch.json")}
    near = {}
    for r in ld("mmsweep.json"):
        if abs(r["code"] - D) <= 8:
            near.setdefault((r["corner"], r["temp"], r["vdd"], r["seed"]), []).append(r)
    for k, rs in near.items():
        allr = rs + ([mm[k]] if k in mm else [])
        if not any(r["cls"] == "double-scroll" for r in allr):
            T += [r["tag"] for r in rs if r["cls"] != "sim-error"]
    for n in ("basin", "noreset", "persist", "excursion", "xcorner", "ramp", "biaspin", "supply"):
        T += [r["tag"] for r in ld(n + ".json") if r["cls"] not in FUNCTIONAL and r["cls"] != "sim-error"]
    done = set(confirm_map(E)) | {r["tag"][:-len(G5)] for r in ld("confirm5n.json")}
    return [x for x in dict.fromkeys(T) if x not in done]


def job(tag, **kw):
    kw.setdefault("tstop", T20)
    return dict(tag=tag, **kw)


def edge_codes(E):
    """Next bisection codes per corner from window.json (+ corner128.json and edges.json): for each
    side, the last functional code on a contiguous functional run from D and the first code outside;
    returns the midpoints still to simulate (step 1 resolution, for edges within 40 codes of D)."""
    runs = [r for r in load(E, "window.json")]
    runs += [r for r in load(E, "corner128.json") if r["vdd"] == VN]
    if os.path.exists(os.path.join(E, "edges.json")):
        runs += load(E, "edges.json")
    jobs = []
    for c, t in CORNERS:
        cls = {r["code"]: r["cls"] for r in runs if r["corner"] == c and r["temp"] == t}
        for side in (-1, 1):
            k, last = D, D
            codes = sorted(cls, reverse=(side < 0))
            codes = [x for x in codes if (x - D) * side > 0]
            first_out = None
            for x in codes:
                if cls[x] in FUNCTIONAL:
                    last = x
                else:
                    first_out = x
                    break
            # refine to one code only where the margin matters (edge within 40 codes of D); farther
            # edges keep the resolution of the sweep (8 codes, 16 below 64)
            if first_out is None or abs(first_out - last) <= 1 or abs(last - D) >= 40:
                continue
            mid = (first_out + last) // 2
            if mid not in cls:
                jobs.append((c, t, mid))
    return jobs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage")
    ap.add_argument("--evidence", default=os.path.join(ROOT, "sim", "evidence", "stability"))
    ap.add_argument("--netlist", default=None)
    ap.add_argument("--prefix", default="st")
    ap.add_argument("--runs", default=os.path.join(ROOT, "sim", "runs"), help="directory of the jobs_<stage>.jsonl files")
    ap.add_argument("--walk", default=os.path.join(ROOT, "sim", "stim", "walk_0_255_then_128.txt"))
    a = ap.parse_args()
    E, P, st = a.evidence, a.prefix, a.stage
    J = []
    if st == "corner128":
        J = [job(tagc(P + "c128", c, t, v), corner=c, temp=t, vdd=v) for c, t in CORNERS for v in (VL, VN, VH)]
    elif st == "window":
        # codes 64..224 step 8 and step 4 in D +- 16; code D at VN comes from corner128
        codes = sorted((set(range(64, 225, 8)) | set(range(D - 16, D + 17, 4))) - {D})
        J = [job(tagc(P + "win", c, t, code=k), corner=c, temp=t, code=k) for c, t in CORNERS for k in codes]
    elif st == "edges":
        J = [job(tagc(P + "edge", c, t, code=k), corner=c, temp=t, code=k) for c, t, k in edge_codes(E)]
    elif st == "windowx":
        # extension of the sweep beyond 64..224 where a corner is still functional at the end codes
        runs = load(E, "window.json")
        for c, t in CORNERS:
            cls = {r["code"]: r["cls"] for r in runs if r["corner"] == c and r["temp"] == t}
            if cls.get(64) in FUNCTIONAL:
                J += [job(tagc(P + "win", c, t, code=k), corner=c, temp=t, code=k) for k in (0, 16, 32, 48)]
            if cls.get(224) in FUNCTIONAL:
                J += [job(tagc(P + "win", c, t, code=k), corner=c, temp=t, code=k) for k in (232, 240, 248, 255)]
    elif st == "c3":
        # C3 at VL and VH: corners not chaotic at D get the codes D-8..D+8 (step 4)
        for r in load(E, "corner128.json"):
            if r["vdd"] != VN and r["cls"] != "double-scroll":
                J += [job(tagc(P + "c3", r["corner"], r["temp"], r["vdd"], k), corner=r["corner"], temp=r["temp"],
                          vdd=r["vdd"], code=k) for k in (D - 8, D - 4, D + 4, D + 8)]
    elif st == "basin":
        for c, t in (("typical", 27), ("ss", -40), ("ff", 85)):
            J += [job(tagc(P + "bas", c, t, extra="_ic" + ic.replace(",", "_").replace("-", "m")),
                      corner=c, temp=t, ic=ic) for ic in ICS]
    elif st == "noreset":
        J = [job(tagc(P + "nr", c, t, code=k), corner=c, temp=t, code=k, no_reset=True)
             for c, t in CORNERS for k in range(96, 161, 8)]
    elif st == "excursion":
        W = open(a.walk).read().strip()
        tw = max(float(x.split(":")[0]) for x in W.split(","))
        for c, t in (("typical", 27), ("ss", -40), ("ff", 85)):
            # 128 -> 0 -> 255 -> 128, then 20 ms at 128 (classified from 0.5 ms after the return)
            J.append(job(f"{P}exc_{c}_T{t}", corner=c, temp=t, codesched="2m:0,4m:255,6m:128", tstop="26.5m",
                         tsettle=6.5e-3))
            J.append(job(f"{P}walk_{c}_T{t}", corner=c, temp=t, codesched=W, tstop=f"{(tw + 20.5e-3) * 1e3:.2f}m",
                         tsettle=tw + 0.5e-3))
    elif st == "mismatch":
        for c, t, v, seeds in MM_SETS + MM_SUPP:
            J += [job(tagc(P + "mm", c, t, v, seed=s), corner=c, temp=t, vdd=v, mm_seed=s) for s in seeds]
    elif st == "mmsweep":
        # every die that is not double scroll at D (single scroll included): codes D-32..D+48 step 4
        for r in load(E, "mismatch.json"):
            if r["cls"] != "double-scroll":
                J += [job(tagc(P + "mms", r["corner"], r["temp"], r["vdd"], k, r["seed"]), corner=r["corner"],
                          temp=r["temp"], vdd=r["vdd"], mm_seed=r["seed"], code=k)
                      for k in range(D - 32, D + 49, 4) if k != D]
    elif st == "confirm":
        # gear 5 ns reruns (same job, largest step 5 ns) of every non-chaotic cell that counts against
        # acceptance; run the stage again after edges or other stages change the set
        byt = {}
        for fn in sorted(os.listdir(a.runs)):
            if fn.startswith("jobs_") and fn.endswith(".jsonl") and fn != "jobs_confirm.jsonl":
                for ln in open(os.path.join(a.runs, fn)):
                    if ln.strip():
                        j = json.loads(ln)
                        byt[j["tag"]] = j
        for tg in confirm_tags(E):
            if tg not in byt:
                print(f"confirm: no job for {tg}", file=sys.stderr)
                continue
            J.append(dict(byt[tg], tag=tg + G5, tmax="5n"))
    elif st == "persist":
        # P3: 40 ms at typical 27, at the 2 corners and the 2 dice nearest a window edge (persist_pick.json,
        # written by report_stability.py --pick)
        pk = load(E, "persist_pick.json")
        J.append(job(f"{P}p40_typical_T27", tstop="40m", tsettle=1e-3, keep=True))
        for c, t in pk["corners"]:
            J.append(job(f"{P}p40_{c}_T{t}", corner=c, temp=t, tstop="40m", tsettle=1e-3, keep=True))
        for c, t, v, s in pk["dice"]:
            J.append(job(tagc(P + "p40", c, t, v, seed=s), corner=c, temp=t, vdd=v, mm_seed=s, tstop="40m",
                         tsettle=1e-3, keep=True))
    elif st == "long":
        J = [job(f"{P}long_typical_T27", tstop="100m", tsettle=1e-3, tprint="1u")]
    elif st == "kick":
        pc = load(E, "persist_pick.json")["periodic_control_code"]
        for code in (D, pc):
            # reference runs carry the kick source with zero amplitude (same time-step breakpoints)
            J.append(job(f"{P}kref_c{code:03d}", code=code, tkick=4e-3, keep=True))
            J.append(job(f"{P}kick_c{code:03d}", code=code, tkick=4e-3, kick=1e-9, keep=True))
    elif st == "tstep":
        pk = load(E, "persist_pick.json")
        for i, (c, t, code) in enumerate(pk["tstep_cases"]):
            for meth, tmax in (("gear", "20n"), ("gear", "5n"), ("trap", "20n")):
                J.append(job(f"{P}ts_{meth}{tmax}_{c}_T{t}_c{code:03d}", corner=c, temp=t, code=code,
                             method=meth, tmax=tmax))
    elif st == "xcorner":
        for m in ("ss", "ff"):
            for rc in ("ff", "ss"):
                for t in (-40, 85):
                    J.append(job(f"{P}xc_{m}_r{rc}_T{t}", corner=m, temp=t, rescorner=rc))
        J.append(job(f"{P}xc_typical_rff_T27_V{VH:g}", vdd=VH, rescorner="ff"))
        J.append(job(f"{P}xc_typical_rss_T27_V{VL:g}", vdd=VL, rescorner="ss"))
    elif st == "ramp":
        # supply ramps with rst_n tied to the supply (it follows the ramp): 20 ms after the ramp
        for tr in (1e-3, 10e-3):
            J += [job(f"{P}ramp{tr * 1e3:g}ms_{c}_T{t}", corner=c, temp=t, tramp=tr, no_reset=True,
                      tstop=f"{(tr + 20e-3) * 1e3:g}m", tsettle=tr + 0.5e-3) for c, t in CORNERS]
    elif st == "biaspin":
        cases = {"r10M": "RBP ua[3] 0 10Meg", "r1M": "RBP ua[3] 0 1Meg", "ip100n": "IBP 0 ua[3] DC 100n",
                 "in100n": "IBP ua[3] 0 DC 100n", "tone10mV": "VBPT bpt 0 SIN(0 10m 100k); CBPT bpt ua[3] 1n"}
        for c, t in (("typical", 27), ("ss", -40), ("ff", 85)):
            J += [job(f"{P}bp_{k}_{c}_T{t}", corner=c, temp=t, extra=x) for k, x in cases.items()]
    elif st == "supply":
        for c, t in (("typical", 27), ("ss", -40)):
            J.append(job(f"{P}sup_up_{c}_T{t}", corner=c, temp=t, vddstep="5e-3,0.1", tstop="25m", tsettle=5.5e-3))
            J.append(job(f"{P}sup_dn_{c}_T{t}", corner=c, temp=t, vddstep="5e-3,-0.1", tstop="25m", tsettle=5.5e-3))
            J.append(job(f"{P}sup_tone_{c}_T{t}", corner=c, temp=t, vddtone="0.05,100e3"))
    else:
        sys.exit(f"unknown stage {st}")
    if a.netlist:
        for j in J:
            j["netlist"] = a.netlist
    for j in J:
        print(json.dumps(j))


if __name__ == "__main__":
    main()
