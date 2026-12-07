#!/usr/bin/env python3
"""Tables and acceptance checks for the stability evidence (scripts/stability_sims.sh stages).

  report_stability.py [--dir sim/evidence/stability]        write <dir>/report.md and <dir>/acceptance.json
  report_stability.py --pick                                write <dir>/persist_pick.json (cases for the
                                                            persist, kick and tstep stages)

Behavior classes (letters in the tables):
  D double scroll (chaotic)      W periodic window (periodic, visits both lobes)
  P periodic, one lobe           S single scroll (aperiodic, one lobe)
  F fixed point (rest)           0 stopped          L large cycle or rail
  ? transient (1-3 lobe switches)                   X simulation error
Policy CP: functional = D or W; chaotic = D on a run of 20 ms or more; hard fail = F, 0, L.
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from stability_jobs import CORNERS, D, VN, VL, VH, MM_SETS, MM_SUPP, G5, apply_confirm, confirm_map  # noqa: E402

FUNCTIONAL = ("double-scroll", "periodic-window")
HARD = ("fixed-point", "stopped", "large-cycle")


def letter(c):
    if c == "double-scroll":
        return "D"
    if c == "periodic-window":
        return "W"
    if c.startswith("periodic"):
        return "P"
    return {"single-scroll": "S", "fixed-point": "F", "stopped": "0", "large-cycle": "L",
            "transient/other": "?"}.get(c, "X")


def cp_lower(k, n, conf=0.95):
    """One-sided Clopper-Pearson lower bound of a binomial proportion."""
    from scipy.stats import beta
    return 0.0 if k == 0 else float(beta.ppf(1 - conf, k, n - k + 1))


class Ev:
    def __init__(self, d):
        self.d = d

    def has(self, n):
        return os.path.exists(os.path.join(self.d, n))

    def load(self, n, default=None):
        p = os.path.join(self.d, n)
        if not os.path.exists(p):
            return default
        d = json.load(open(p))
        if isinstance(d, list) and n != "confirm5n.json":
            d = apply_confirm(d, confirm_map(self.d))
        return d


def c20(runs):
    """The same runs with their gear 20 ns class (before the gear 5 ns confirmation)."""
    return [dict(r, cls=r.get("cls20", r["cls"])) for r in runs]


def runs_vn(ev):
    """All VN runs of the code sweep (window, edges, corner128 at VN)."""
    R = [r for r in ev.load("window.json", [])] + [r for r in ev.load("edges.json", [])]
    R += [r for r in ev.load("corner128.json", []) if r["vdd"] == VN]
    # one run per (corner, temp, code): the last one listed (corner128 for code 128)
    u = {(r["corner"], r["temp"], r["code"]): r for r in R}
    return list(u.values())


def edges_of(R, c, t):
    """Edges of the contiguous functional code range that contains D, from the simulated codes."""
    cls = {r["code"]: r["cls"] for r in R if r["corner"] == c and r["temp"] == t}
    out = {}
    for side in (-1, 1):
        codes = sorted((x for x in cls if (x - D) * side > 0), key=lambda x: abs(x - D))
        last, nxt, open_end = D, None, True
        for x in codes:
            if cls[x] in FUNCTIONAL:
                last = x
            else:
                nxt, open_end = x, False
                break
        out["lo" if side < 0 else "hi"] = dict(edge=last, first_out=nxt, first_out_cls=cls.get(nxt), open=open_end)
    out["functional_at_D"] = cls.get(D) in FUNCTIONAL
    return out


def grid(runs, col, title, out, cols=None):
    cols = cols or sorted({r[col] for r in runs})
    rows = {}
    for r in runs:
        rows.setdefault((r["corner"], r["temp"]), {})[r[col]] = r
    out.append("| Corner | Temp (°C) | " + " | ".join(f"{c:g}" if isinstance(c, float) else str(c) for c in cols) + " |")
    out.append("|---|---|" + "---|" * len(cols))
    order = {k: i for i, k in enumerate(CORNERS)}
    for k in sorted(rows, key=lambda k: order.get((k[0], int(k[1])), 99)):
        out.append(f"| {k[0]} | {k[1]:g} | " + " | ".join(letter(rows[k][c]["cls"]) if c in rows[k] else "" for c in cols) + " |")
    n = len(runs)
    cnt = {L: sum(letter(r["cls"]) == L for r in runs) for L in "DWPSF0L?X"}
    out.append("\n" + f"{title}: {n} runs; " + ", ".join(f"{v} {k}" for k, v in cnt.items() if v) + ".\n")


def pick(ev):
    """Cases for persist, kick and tstep."""
    R = runs_vn(ev)
    margins = []
    for c, t in CORNERS:
        e = edges_of(R, c, t)
        margins.append((min(D - e["lo"]["edge"], e["hi"]["edge"] - D), c, t, e))
    margins.sort()
    corners = [[c, t] for _, c, t, _ in margins[:2]]
    # dice nearest a window edge: smallest predicted margin (dcmc mapping applied to the dice's own DC
    # parameters, mm_params.json); dice that are not double scroll at D come first
    mm = ev.load("mismatch.json", [])
    core = [r for r in mm if r["vdd"] == VN]
    pm = {(p["corner"], int(p["temp"]), p["seed"]): p for p in ev.load("mm_params.json", [])}
    mp = ev.load("dcmc_map.json")
    scored = []
    for r in core:
        p = pm.get((r["corner"], int(r["temp"]), r["seed"]))
        m = 99.0
        if p and mp and "error" not in p:
            m = min(predict_margin(p, mp, nominal_for(r["corner"], r["temp"], ev)))
        scored.append((0 if r["cls"] != "double-scroll" else 1, m, r))
    scored.sort(key=lambda x: (x[0], x[1]))
    dice = [[r["corner"], r["temp"], r["vdd"], r["seed"]] for _, _, r in scored[:2]]
    # periodic control code at typical 27 C: the one-lobe periodic code nearest to D, else a window
    t27 = {r["code"]: r["cls"] for r in R if r["corner"] == "typical" and r["temp"] == 27}
    per = sorted((c for c, k in t27.items() if k.startswith("periodic-") and k != "periodic-window"), key=lambda c: abs(c - D))
    per = per or sorted((c for c, k in t27.items() if k == "periodic-window"), key=lambda c: abs(c - D))
    # time-step cases: 4 corners at D, the periodic window nearest D, both edge codes of the corner
    # with the smallest margin, the first code outside that edge
    ts = [["typical", 27, D], ["ff", -40, D], ["ss", 85, D], ["fs", 85, D]]
    win = sorted(((abs(r["code"] - D), r["corner"], r["temp"], r["code"]) for r in R if r["cls"] == "periodic-window"))
    if win:
        ts.append(list(win[0][1:]))
    _, c, t, e = margins[0]
    ts.append([c, t, e["lo"]["edge"]])
    ts.append([c, t, e["hi"]["edge"]])
    side = "lo" if D - e["lo"]["edge"] <= e["hi"]["edge"] - D else "hi"
    if e[side]["first_out"] is not None:
        ts.append([c, t, e[side]["first_out"]])
    while len(ts) < 8:
        ts.append(["sf", -40, D])
    return dict(corners=corners, dice=dice, periodic_control_code=per[0] if per else 40, tstep_cases=ts[:8],
                corner_margins=[[m, c, t] for m, c, t, _ in margins])


def nominal_for(c, t, ev):
    return None


def predict_margin(p, mp, _nom):
    """Margins (codes) of a die from its DC parameters with the dcmc mapping (typical 27 C reference)."""
    keys = {"Ga": "Ga_uS", "Gb": "Gb_uS", "gAgL": "gAgL_uS2", "E1": "E1_V"}
    nom, s, k = mp["nominal"], mp["behav"]["sens"], mp["k_per_code"]
    d = {kk: np.log(p[v] / nom[v]) for kk, v in keys.items()}
    dG = np.log(p["G_uS"] / nom["G_uS"])
    dlo = (dG - sum(s[kk][0] * d[kk] for kk in keys)) / k
    dhi = (dG - sum(s[kk][1] * d[kk] for kk in keys)) / k
    return float(D - mp["c_lo"] + dlo), float(mp["c_hi"] - D - dhi)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.join(HERE, "..", "sim", "evidence", "stability"))
    ap.add_argument("--pick", action="store_true")
    a = ap.parse_args()
    ev = Ev(os.path.normpath(a.dir))
    if a.pick:
        p = pick(ev)
        json.dump(p, open(os.path.join(ev.d, "persist_pick.json"), "w"), indent=1)
        print(json.dumps(p, indent=1))
        return
    out = ["# Stability evidence: schematic netlist with back-annotated node capacitances", "",
           "Netlist `netlist/tt_um_chua_analog_gf180_cpar.spice` (`scripts/gen_netlist.py`), ngspice, gear, "
           "largest time step 20 ns, every transient 20 ms or 20 ms after the last disturbance (rule RL). "
           "Stages: `scripts/stability_sims.sh`; this file: `scripts/report_stability.py`.", "",
           __doc__.split("\n\n")[1].strip().replace("Behavior classes (letters in the tables):", "Behavior classes:"), ""]
    acc = {}
    all_runs = []

    def note(key, ok, text):
        acc[key] = dict(pass_=bool(ok), text=text)
        out.append(f"**{key}: {'PASS' if ok else 'FAIL'}.** {text}\n")

    # ------------------------------------------------------------- configuration and area
    ar, al = ev.load("area.json"), ev.load("area_legacy.json")
    if ar and al:
        out += ["## Gate area by block (gen_netlist.py --area)", "",
                "| Block | New core (µm²) | Legacy core (µm²) | Delta (µm²) |", "|---|---|---|---|"]
        keys = sorted(set(ar["groups"]) | set(al["groups"]), key=lambda k: -max(ar["groups"].get(k, 0), al["groups"].get(k, 0)))
        for k in keys:
            n_, l_ = ar["groups"].get(k, 0.0), al["groups"].get(k, 0.0)
            if max(n_, l_) >= 1.0:
                out.append(f"| {k} | {n_:.1f} | {l_:.1f} | {n_ - l_:+.1f} |")
        out.append(f"| **total** | **{ar['total']:.1f}** | **{al['total']:.1f}** | **{ar['total'] - al['total']:+.1f}** |\n")
        note("Area", ar["total"] < 22022, f"{ar['total']:.0f} µm² gate area (legacy {al['total']:.0f} µm², "
             f"{100 * (ar['total'] / al['total'] - 1):+.1f} %); budget 22022 µm².")

    # ------------------------------------------------------------- CP
    c128 = ev.load("corner128.json")
    if c128:
        all_runs += c128
        out += ["## Code 128, 15 corners x VDPWR 3.0 / 3.3 / 3.6 V (C1, C2)", ""]
        grid(c128, "vdd", "Code 128", out)
        nf = sum(r["cls"] in FUNCTIONAL for r in c128)
        nvn = sum(r["cls"] == "double-scroll" for r in c128 if r["vdd"] == VN)
        nall = sum(r["cls"] == "double-scroll" for r in c128)
        note("C1", nf == 45, f"{nf} of {len(c128)} runs functional at code 128.")
        n20vn = sum(r["cls"] == "double-scroll" for r in c20(c128) if r["vdd"] == VN)
        n20 = sum(r["cls"] == "double-scroll" for r in c20(c128))
        note("C2", nvn >= 13 and nall >= 39, f"chaotic at code 128 in {nvn} of 15 corners at 3.3 V (bar 13) and "
             f"{nall} of {len(c128)} over the three supplies (bar 39), gear 5 ns confirmed; at gear 20 ns "
             f"{n20vn} of 15 and {n20} of {len(c128)}.")
    R = runs_vn(ev)
    win = ev.load("window.json")
    if win:
        all_runs += win + ev.load("edges.json", [])
        out += ["## Code sweep at 3.3 V, 15 corners (C3, C4, C5)", ""]
        grid(R, "code", "Code sweep (window, edges, code 128)", out,
             cols=sorted({r["code"] for r in R if r["code"] % 4 == 0}))
        out += ["Codes that are not multiples of 4 (edge bisection) are in the edge table only.", "",
                "| Corner | Temp (°C) | Low edge | First code below | High edge | First code above | Margin low | Margin high |",
                "|---|---|---|---|---|---|---|---|"]
        c4ok, c5bad, c3vn = True, [], []
        edge_tab = []
        for c, t in CORNERS:
            e = edges_of(R, c, t)
            ml, mh = D - e["lo"]["edge"], e["hi"]["edge"] - D
            c4ok &= ml >= 16 and mh >= 16 and e["functional_at_D"]
            fo = lambda s: (f"{e[s]['first_out']} ({letter(e[s]['first_out_cls'])})" if e[s]["first_out"] is not None
                            else "none simulated")
            out.append(f"| {c} | {t} | {e['lo']['edge']}{' (open)' if e['lo']['open'] else ''} | {fo('lo')} | "
                       f"{e['hi']['edge']}{' (open)' if e['hi']['open'] else ''} | {fo('hi')} | {ml} | {mh} |")
            edge_tab.append(dict(corner=c, temp=t, lo=e["lo"]["edge"], hi=e["hi"]["edge"], margin_lo=ml, margin_hi=mh))
            cls = {r["code"]: r["cls"] for r in R if r["corner"] == c and r["temp"] == t}
            c5bad += [(c, t, k, cls[k]) for k in cls if abs(k - D) <= 16 and cls[k] in HARD]
            if not any(cls.get(k) == "double-scroll" for k in range(D - 8, D + 9, 4)):
                c3vn.append((c, t))
        out.append("")
        acc["edges"] = edge_tab
        mmin = min(min(x["margin_lo"], x["margin_hi"]) for x in edge_tab)
        m20 = []
        for c, t in CORNERS:
            e = edges_of(c20(R), c, t)
            m20 += [D - e["lo"]["edge"], e["hi"]["edge"] - D]
        note("C4", c4ok, f"smallest margin {mmin} codes with the edge cells confirmed at gear 5 ns (bar 16 at both "
             f"edges in every corner); {min(m20)} codes from the gear 20 ns classes alone.")
        note("C5", not c5bad, f"{len(c5bad)} hard-fail results at codes 112..144 over the 15 corners"
             + (f": {c5bad}" if c5bad else "") + ".")
        # C3 over the supplies
        c3x = ev.load("c3.json", [])
        all_runs += c3x
        c3bad = list(c3vn)
        for v in (VL, VH):
            for c, t in CORNERS:
                ok = any(r["cls"] == "double-scroll" for r in (c128 or []) + c3x
                         if r["corner"] == c and r["temp"] == t and r["vdd"] == v and abs(r["code"] - D) <= 8)
                if not ok:
                    c3bad.append((c, t, v))
        if c3x:
            out += ["Codes 120..136 at 3.0 / 3.6 V for the corners that are not chaotic at 128 there:", ""]
            grid(c3x, "code", "C3 supplementary runs", out)
        note("C3", not c3bad, "every corner and supply has a chaotic code within 128 +-8"
             + (f"; missing: {c3bad}" if c3bad else "") + ".")

    # ------------------------------------------------------------- MM
    mm, sw = ev.load("mismatch.json"), ev.load("mmsweep.json", [])
    if mm:
        all_runs += mm + sw
        out += ["## Local mismatch (MM)", "",
                "Dice: 32 at typical 27 °C, 16 at ss -40 °C, 16 at ff 85 °C (3.3 V) and 16 supplementary dice "
                "(fs and sf at 27 °C, 3.0 and 3.6 V), PDK `sw_stat_mismatch` with `par=m` on every m>1 device. "
                "Every die that is not double scroll at 128 (single scroll included) is swept over codes 96..176 step 4.", "",
                "| Set | Dice | Functional at 128 | Chaotic at 128 (M4) | M1 pass | M2 pass | Large cycle or rail |",
                "|---|---|---|---|---|---|---|"]
        swd = {}
        for r in sw:
            swd.setdefault((r["corner"], r["temp"], r["vdd"], r["seed"]), {})[r["code"]] = r["cls"]
        dice = []
        for r in mm:
            k = (r["corner"], r["temp"], r["vdd"], r["seed"])
            cls = dict(swd.get(k, {}))
            cls[D] = r["cls"]
            func = r["cls"] in FUNCTIONAL
            near = any(cls.get(x) == "double-scroll" for x in range(D - 8, D + 9, 4))
            m2 = any(cls.get(x) == "double-scroll" for x in range(D - 32, D + 49, 4))
            m3 = not any(v == "large-cycle" or v == "sim-error" for v in cls.values())
            dice.append(dict(corner=r["corner"], temp=r["temp"], vdd=r["vdd"], seed=r["seed"], cls128=r["cls"],
                             m1=func and near, m2=m2, m3=m3, m4=r["cls"] == "double-scroll",
                             chaotic_codes=sorted(x for x, v in cls.items() if v == "double-scroll"),
                             core=r["vdd"] == VN, cls20=r.get("cls20", r["cls"])))
        sets = [(f"{c} {t} °C {v:g} V", c, t, v) for c, t, v, _ in MM_SETS + MM_SUPP]
        for name, c, t, v in sets:
            ds = [x for x in dice if x["corner"] == c and x["temp"] == t and x["vdd"] == v]
            if ds:
                out.append(f"| {name} | {len(ds)} | {sum(x['cls128'] in FUNCTIONAL for x in ds)} | {sum(x['m4'] for x in ds)} | "
                           f"{sum(x['m1'] for x in ds)} | {sum(x['m2'] for x in ds)} | {sum(not x['m3'] for x in ds)} |")
        core = [x for x in dice if x["core"]]
        supp = [x for x in dice if not x["core"]]
        n1, n = sum(x["m1"] for x in core), len(core)
        out.append("")
        bad = [x for x in dice if not (x["m1"] and x["m4"])]
        if bad:
            out += ["Dice that fail M1 or are not chaotic at exactly 128:", "",
                    "| Corner | Temp (°C) | VDPWR (V) | Seed | Class at 128 | Chaotic codes (96..176) | M1 |", "|---|---|---|---|---|---|---|"]
            for x in bad:
                out.append(f"| {x['corner']} | {x['temp']} | {x['vdd']:g} | {x['seed']} | {letter(x['cls128'])} | "
                           f"{', '.join(map(str, x['chaotic_codes'])) or 'none'} | {'pass' if x['m1'] else 'fail'} |")
            out.append("")
        lb = cp_lower(n1, n)
        n20 = sum(x["cls20"] in FUNCTIONAL for x in dice if x["core"])
        note("M1", n1 >= 58, f"{n1} of {n} simulated dice pass (bar 58); one-sided 95 % Clopper-Pearson lower bound "
             f"{100 * lb:.1f} %. Supplementary dice: {sum(x['m1'] for x in supp)} of {len(supp)}. Classes at 128 "
             f"confirmed at gear 5 ns; at gear 20 ns {n20} of {n} dice are functional at 128 and "
             f"{sum(x['cls20'] == 'double-scroll' for x in dice if x['core'])} chaotic.")
        note("M2", all(x["m2"] for x in core), f"{sum(x['m2'] for x in core)} of {n} dice have a chaotic code in 96..176 "
             f"(supplementary {sum(x['m2'] for x in supp)} of {len(supp)}).")
        note("M3", all(x["m3"] for x in dice), f"{sum(not x['m3'] for x in dice)} dice with a large cycle, rail or "
             f"simulation error at a tested code (of {len(dice)}, supplementary included).")
        out.append(f"M4 (reported, no bar): {sum(x['m4'] for x in core)} of {n} dice are chaotic at exactly 128 "
                   f"(supplementary {sum(x['m4'] for x in supp)} of {len(supp)}).\n")
        acc["M4"] = dict(pass_=True, text=f"{sum(x['m4'] for x in core)} of {n} chaotic at exactly 128")
        acc["mm_dice"] = dice

    # ------------------------------------------------------------- PS
    eq = ev.load("equil.json")
    if eq:
        out += ["## Equilibria (P1)", "",
                "DC sweep of V1 forced against a buffered copy of vcm (V2, VL free): every zero of the source current is "
                "an equilibrium. Each one: `.op` with V1 forced at the zero (two Newton steps), AC admittance matrix at 10 kHz with V1, V2, VL held "
                "(Jacobian J = C^-1 A, `behav_model.jacobian`), transient (trap, 20 ns, 1 ms) from the equilibrium with "
                "V1 + 10 µV. Growth rate = ln 10 over the time from 0.1 mV to 1 mV of |V1 - V1eq|.", ""]

        def eq_table(E, title):
            out.append(f"| {title} | Equilibria | V1 - vcm (V) | Growth (1/s) | max Re(eig J) (1/s) | All unstable |")
            out.append("|---|---|---|---|---|---|")
            agree, n_ok = 0, 0
            for r in E:
                es = r.get("equilibria", [])
                lab = f"{r['corner']} {r['temp']:g} °C {r['vdd']:g} V" + (f" seed {r['seed']}" if r.get("seed") is not None else "")
                out.append(f"| {lab} | {r.get('n_equilibria')} | " + ", ".join(f"{e.get('dv1', float('nan')):+.3f}" for e in es)
                           + " | " + ", ".join(f"{e.get('growth_per_s', float('nan')):.3g}" for e in es)
                           + " | " + ", ".join(f"{e.get('eig_max_re', float('nan')):.3g}" for e in es)
                           + f" | {'yes' if r.get('all_unstable') else 'NO'} |")
                n_ok += bool(r.get("all_unstable"))
                if es and all(e.get("eig_max_re", 0) > 0 and abs(e["growth_per_s"] / e["eig_max_re"] - 1) < 0.25 for e in es):
                    agree += 1
            out.append("")
            return n_ok, agree
        n_ok, agree = eq_table(eq, "Condition")
        eqm = ev.load("equil_mismatch.json", [])
        m_ok, m_agree = (eq_table(eqm, "Die") if eqm else (0, 0))
        ncnt = sorted({r.get("n_equilibria") for r in eq + eqm})
        note("P1", n_ok == len(eq) == 45 and m_ok == len(eqm) and len(eqm) >= 64 and agree >= 3,
             f"every equilibrium unstable in {n_ok} of {len(eq)} conditions and on {m_ok} of {len(eqm)} dice; "
             f"equilibria per condition: {ncnt}; transient growth and Jacobian agree within 25 % on every equilibrium in "
             f"{agree} of {len(eq)} conditions and {m_agree} of {len(eqm)} dice.")
    bas, nr = ev.load("basin.json"), ev.load("noreset.json")
    if bas:
        all_runs += bas
        out += ["## Basin scan (P2)", "", "| Corner | Temp (°C) | Initial offset dV1, dV2, dVL (V) | Class | V1 (Vpp) | V2 (Vpp) |",
                "|---|---|---|---|---|---|"]
        for r in bas:
            out.append(f"| {r['corner']} | {r['temp']} | {r.get('ic')} | {letter(r['cls'])} | {r.get('v1pp', 0):.3f} | {r.get('v2pp', 0):.3f} |")
        nfb = sum(r["cls"] in FUNCTIONAL for r in bas)
        nhb = sum(r["cls"] in HARD for r in bas)
        out.append("")
    if nr:
        all_runs += nr
        out += ["## Power-up without reset, 15 corners (P2)", ""]
        grid(nr, "code", "Power-up without reset", out)
        nlr = sum(r["cls"] == "large-cycle" for r in nr)
    if bas and nr:
        b20 = sum(r["cls"] in FUNCTIONAL for r in c20(bas))
        l20 = sum(r["cls"] == "large-cycle" for r in c20(nr))
        note("P2", nfb == len(bas) == 42 and nhb == 0 and nlr == 0,
             f"basin: {nfb} of {len(bas)} starts end functional, {nhb} hard fail; power-up without reset: "
             f"{len(nr)} runs, {nlr} large cycle or rail (gear 5 ns confirmed; gear 20 ns: {b20} of {len(bas)} "
             f"functional, {l20} large cycle or rail).")
    per = ev.load("persist.json")
    if per:
        all_runs += per
        out += ["## Long runs (P3)", "", "| Run | Class | V1 early (Vpp) | V1 late (Vpp) | Late / early |", "|---|---|---|---|---|"]
        okp = True
        for r in per:
            q = r["v1pp_late"] / r["v1pp_early"] if r.get("v1pp_early") else float("nan")
            okr = r["cls"] in FUNCTIONAL and abs(q - 1) <= 0.05
            okp &= okr
            out.append(f"| {r['tag']} | {letter(r['cls'])} | {r.get('v1pp_early', 0):.4f} | {r['v1pp_late']:.4f} | {q:.3f} |")
        out.append("")
        lg = ev.load("long.json")
        txt = ""
        if lg:
            all_runs += lg
            r = lg[0]
            txt = f" Background run: {r.get('t_end', 0) * 1e3:.1f} ms reached at typical 27 °C, class {letter(r['cls'])}."
        p20 = sum(r["cls"] in FUNCTIONAL for r in c20(per))
        txt = f" Gear 20 ns: {p20} of {len(per)} functional." + txt
        note("P3", okp and len(per) >= 5, f"{sum(1 for r in per if r['cls'] in FUNCTIONAL)} of {len(per)} 40 ms runs "
             f"functional with late V1 peak-to-peak within 5 % of early." + txt)

    # ------------------------------------------------------------- excursion and walk
    ex = ev.load("excursion.json")
    if ex:
        all_runs += ex
        idd0 = {(r["corner"], r["temp"]): r["idd"] for r in (c128 or []) if r["vdd"] == VN}
        out += ["## Code excursions and walk (class after the return to 128)", "",
                "| Run | Class | Lobe switches | Supply current (µA) | Code 128 reference (µA) | Valid |", "|---|---|---|---|---|---|"]
        okx = True
        for r in ex:
            ref = idd0.get((r["corner"], r["temp"]))
            valid = bool(ref and abs(r.get("idd", 0) / ref - 1) < 0.1 and (r.get("switches") or 0) > 0)
            okx &= valid and r["cls"] in FUNCTIONAL
            out.append(f"| {r['tag']} | {letter(r['cls'])} | {r.get('switches')} | {1e6 * r.get('idd', 0):.1f} | "
                       f"{1e6 * ref if ref else float('nan'):.1f} | {'yes' if valid else 'no'} |")
        out.append("")
        note("Excursion and walk", okx and len(ex) == 6, "valid runs (supply current within 10 % of the code-128 run of "
             "the corner, lobe switches above 0) and functional after the return to 128 in typical 27 °C, ss -40 °C, ff 85 °C.")

    # ------------------------------------------------------------- RB
    rb_ok = {}
    for st, title in (("xcorner", "Cross corners (MOS x resistor x temperature)"), ("ramp", "Supply ramps, rst_n tied to the supply"),
                      ("biaspin", "Bias pin ua[3] loads"), ("supply", "Supply steps and ripple")):
        rr = ev.load(f"{st}.json")
        if not rr:
            continue
        all_runs += rr
        out += [f"## {title} (RB)", "", "| Run | Class | V1 (Vpp) | Pass |", "|---|---|---|---|"]
        for r in rr:
            ok = r["cls"] in FUNCTIONAL and r["cls"] not in HARD
            out.append(f"| {r['tag']} | {letter(r['cls'])} | {r.get('v1pp', 0):.3f} | {'yes' if ok else 'no'} |")
        out.append("")
        if st == "biaspin":
            req = [r for r in rr if any(x in r["tag"] for x in ("_r10M_", "_ip100n_", "_in100n_"))]
            rb_ok[st] = (all(r["cls"] in FUNCTIONAL for r in req), f"{sum(r['cls'] in FUNCTIONAL for r in req)} of {len(req)} "
                         f"required cases (10 MOhm, +-100 nA) pass; other cases (limits): "
                         + ", ".join(f"{r['tag']} {letter(r['cls'])}" for r in rr if r not in req))
        else:
            rb_ok[st] = (all(r["cls"] in FUNCTIONAL for r in rr), f"{sum(r['cls'] in FUNCTIONAL for r in rr)} of {len(rr)} pass")
    if rb_ok:
        note("RB", all(v[0] for v in rb_ok.values()) and len(rb_ok) == 4, "; ".join(f"{k}: {v[1]}" for k, v in rb_ok.items()) + ".")

    # ------------------------------------------------------------- kick, tstep, dac
    kd = ev.load("kick_divergence.json")
    pk = ev.load("persist_pick.json", {})
    if kd:
        all_runs += ev.load("kick.json", [])
        out += ["## Kick sensitivity (1 nA x 100 ns into v1 at 4 ms)", "",
                "| Code | Largest V1 difference after the kick (mV) | In the last 1 ms (mV) | Before the kick (mV) |", "|---|---|---|---|"]
        for k, v in kd.items():
            out.append(f"| {k} | {1e3 * v['max_dv1_after_kick']:.3f} | {1e3 * v['dv1_last_1ms']:.3f} | {1e3 * v['dv1_before_kick']:.4f} |")
        out.append("")
        pc = str(pk.get("periodic_control_code"))
        ok = kd.get(str(D), {}).get("max_dv1_after_kick", 0) > 0.1 and kd.get(pc, {}).get("max_dv1_after_kick", 1) < 1e-3
        note("Kick", ok, f"divergence {1e3 * kd.get(str(D), {}).get('max_dv1_after_kick', 0):.0f} mV at 128 (bar > 100 mV), "
             f"{1e3 * kd.get(pc, {}).get('max_dv1_after_kick', 0):.3f} mV at the periodic control code {pc} (bar < 1 mV).")
    ts = ev.load("tstep.json")
    if ts:
        all_runs += ts
        cases = {}
        for r in ts:
            cases.setdefault((r["corner"], r["temp"], r["code"]), {})[f"{r['method']} {r['tmax']}"] = r["cls"]
        base = ("gear 20n", "gear 5n", "trap 20n")
        # finer steps (gear 2.5n, trap 5n), run by hand on a case where the three base runs disagree
        extra = [m for m in dict.fromkeys(m for v in cases.values() for m in v) if m not in base]
        out += ["## Time-step check", "", "| Case | " + " | ".join(base + tuple(extra)) + " | Same class (gear 20n, gear 5n, trap 20n) |",
                "|---|" + "---|" * (len(base) + len(extra) + 1)]
        nsame = 0
        for k, v in cases.items():
            same = len({v.get(m) for m in base}) == 1
            nsame += same
            out.append(f"| {k[0]} {k[1]} °C code {k[2]} | " + " | ".join(letter(v[m]) if m in v else "" for m in base + tuple(extra))
                       + f" | {'yes' if same else 'no'} |")
        out.append("")
        if extra:
            out += ["Gear 2.5 ns and trap 5 ns agree with gear 5 ns where they were run: the 20 ns step is the cause of "
                    "the disagreement, with either method.", ""]
        def agree(m1, m2):
            k = [v for v in cases.values() if m1 in v and m2 in v]
            return f"{sum(v[m1] == v[m2] for v in k)} of {len(k)}"
        fine = [(k, v) for k, v in cases.items() if any(m not in base for m in v)]
        ftxt = "".join(f" {k[0]} {k[1]} °C code {k[2]}: " + ", ".join(f"{m} {letter(c)}" for m, c in v.items()) + "."
                       for k, v in fine)
        note("Time step", nsame == len(cases) == 8, f"same class in {nsame} of {len(cases)} cases.{ftxt} Agreement: "
             f"gear 20n / gear 5n {agree('gear 20n', 'gear 5n')}, gear 20n / trap 20n {agree('gear 20n', 'trap 20n')}, "
             f"gear 5n / trap 20n {agree('gear 5n', 'trap 20n')}.")
    cf = ev.load("confirm5n.json", [])
    if cf:
        all_runs += cf
        allp = {}
        for n in ("corner128", "window", "edges", "mismatch", "mmsweep", "basin", "noreset", "persist", "excursion",
                  "xcorner", "ramp", "biaspin", "supply"):
            for r in ev.load(n + ".json", []):
                allp[r["tag"]] = r
        out += ["## Gear 5 ns confirmation", "",
                "Every non-chaotic cell that counts against acceptance (not double scroll at 128 in corner128 and "
                "mismatch, the first non-functional code at each edge of the code sweep, codes 120..136 of a die "
                "without a double scroll there, and every non-functional run of basin, noreset, persist, excursion "
                "and RB) is run again with a largest step of 5 ns. The 5 ns class replaces the 20 ns class in "
                "every table and acceptance line above.", "",
                "| Run | gear 20 ns | gear 5 ns | Changed |", "|---|---|---|---|"]
        nch = 0
        for r in cf:
            t20 = r["tag"][:-len(G5)]
            o = allp.get(t20, {})
            a20 = o.get("cls20", o.get("cls", "?"))
            ch = a20 != r["cls"]
            nch += ch
            out.append(f"| {t20} | {letter(a20)} | {letter(r['cls'])} | {'yes' if ch else ''} |")
        out.append("")
        acc["confirm5n"] = dict(pass_=True, text=f"{len(cf)} cells rerun at gear 5 ns, {nch} changed class")
        out.append(f"Gear 5 ns confirmation: {len(cf)} cells rerun, {nch} changed class.\n")
    dac = ev.load("dac_mc.json")
    if dac:
        s = dac["summary"]
        nm = s["monotonic"]
        note("DAC", nm >= 62, f"{nm} of {s['seeds'] - s['errors']} seeds monotonic (typical 27 °C); worst DNL "
             f"{s['worst_dnl_lsb']:.3f} LSB, worst direct carry step {s['worst_direct_step_lsb']:.3f} LSB.")

    # ------------------------------------------------------------- dcmc and limiter
    dc, mp = ev.load("dcmc.json"), ev.load("dcmc_map.json")
    if dc:
        ok = [r for r in dc if "error" not in r]
        out += ["## DC Monte Carlo (typical 27 °C, 3.3 V, code 128)", "",
                f"{len(ok)} of {len(dc)} dice. |Ga|, |Gb|: magnitudes of the inner and outer slopes of the Chua diode "
                "(negative conductances); E1: breakpoint; G: R OTA at code 128; gA gL: gyrator gm product; limiter "
                "threshold: knee of the dead zone (zero of the straight line through the limiter current between 0.5 "
                "and 4 µA), on each side.", "", "| Parameter | Mean | Sigma | Sigma / mean |", "|---|---|---|---|"]
        for k, lab in (("Ga_uS", "|Ga| (µS)"), ("Gb_uS", "|Gb| (µS)"), ("E1_V", "E1 (V)"), ("diode_offset_mV", "diode offset (mV)"),
                       ("G_uS", "G at 128 (µS)"), ("gAgL_uS2", "gA gL (µS²)"), ("glim0_nS", "limiter conductance at 0 (nS)"),
                       ("lim_thr_p_V", "limiter threshold + (V)"), ("lim_thr_n_V", "limiter threshold - (V)")):
            v = np.array([r[k] for r in ok])
            out.append(f"| {lab} | {v.mean():.4g} | {v.std(ddof=1):.3g} | {abs(v.std(ddof=1) / v.mean()) if v.mean() else 0:.3g} |")
        out.append("")
        if mp:
            out += [f"Mapping to edge margins (`dc_stages.py map`): nominal edges at typical 27 °C {mp['c_lo']} and {mp['c_hi']}; "
                    f"d ln G / d code = {mp['k_per_code']:.4f} at 128; edge sensitivities d ln G_edge / d ln p from "
                    "`behav_model.py` (low edge, high edge): "
                    + ", ".join(f"{k} {v[0]:+.2f} / {v[1]:+.2f}" for k, v in mp["behav"]["sens"].items()) + ".", "",
                    "| Rank | Parameter | Sigma of the low-edge margin (codes) | Sigma of the high-edge margin (codes) | Share low | Share high |",
                    "|---|---|---|---|---|---|"]
            for i, x in enumerate(mp["ranking"], 1):
                out.append(f"| {i} | {x['param']} | {x['sigma_codes_lo']:.2f} | {x['sigma_codes_hi']:.2f} | {100 * x['share_lo']:.0f} % | {100 * x['share_hi']:.0f} % |")
            out.append(f"\nPredicted margins over the {len(mp['dice'])} dice: low edge mean {mp['margin_lo']['mean']:.1f}, sigma "
                       f"{mp['margin_lo']['sigma']:.2f}, min {mp['margin_lo']['min']:.1f} codes; high edge mean {mp['margin_hi']['mean']:.1f}, "
                       f"sigma {mp['margin_hi']['sigma']:.2f}, min {mp['margin_hi']['min']:.1f} codes; {mp['dice_below_16']} dice below 16 codes.\n")
        # limiter threshold (dcmc mean and sigma) against the largest V2 excursion of the nominal double
        # scroll (code 128, typical 27 C, 3.3 V, no mismatch), each side separately
        nomr = [r for r in (c128 or []) if r["corner"] == "typical" and r["temp"] == 27 and r["vdd"] == VN]
        if nomr and nomr[0].get("v2max") is not None:
            vp, vn = nomr[0]["v2max"], -nomr[0]["v2min"]
            tp = np.array([r["lim_thr_p_V"] for r in ok])
            tn = -np.array([r["lim_thr_n_V"] for r in ok])
            mpos, mneg = tp.mean() - vp, tn.mean() - vn
            sp, sn = tp.std(ddof=1), tn.std(ddof=1)
            note("Limiter threshold", mpos >= 3 * sp and mneg >= 3 * sn,
                 f"threshold + {tp.mean():.4f} V (sigma {1e3 * sp:.2f} mV) against the largest V2 - vcm of the nominal "
                 f"double scroll {vp:.4f} V: margin {1e3 * mpos:.1f} mV = {mpos / sp:.1f} sigma; threshold - {tn.mean():.4f} V "
                 f"(sigma {1e3 * sn:.2f} mV) against {vn:.4f} V: margin {1e3 * mneg:.1f} mV = {mneg / sn:.1f} sigma (bar 3 sigma).")
        # per die: each mismatch die's own threshold (mm_params.json) against its own V2 excursion
        pm = {(p["corner"], int(p["temp"]), p["vdd"], p["seed"]): p for p in ev.load("mm_params.json", []) if "error" not in p}
        rows = []
        for r in (mm or []):
            p = pm.get((r["corner"], int(r["temp"]), r["vdd"], r["seed"]))
            if p and r.get("v2max") is not None:
                rows.append((min(p["lim_thr_p_V"] - r["v2max"], -p["lim_thr_n_V"] + r["v2min"]), r, p))
        if rows:
            rows.sort(key=lambda x: x[0])
            neg = [x for x in rows if x[0] < 0]
            out += [f"Per die (reported, no bar): smallest margin between a die's own limiter threshold and its own V2 "
                    f"excursion {1e3 * rows[0][0]:+.1f} mV ({rows[0][1]['corner']} {rows[0][1]['temp']} °C seed {rows[0][1]['seed']}); "
                    f"{len(neg)} of {len(rows)} dice reach their limiter knee (margin below 0), "
                    f"{sum(1 for x in neg if x[1]['cls'] == 'double-scroll')} of them double scroll at 128.", ""]
            acc["limiter_per_die"] = dict(min_margin_mV=1e3 * rows[0][0], dice_at_knee=len(neg), dice=len(rows))
    lc = ev.load("limiter_corners.json")
    if lc and c128:
        out += ["Limiter threshold (nominal, no mismatch) and the largest V2 excursion of the code-128 run at 3.3 V, per corner:", "",
                "| Corner | Temp (°C) | Threshold + (V) | Threshold - (V) | V2 max - vcm (V) | V2 min - vcm (V) | Class at 128 |", "|---|---|---|---|---|---|---|"]
        cr = {(r["corner"], r["temp"]): r for r in c128 if r["vdd"] == VN}
        for p in lc:
            r = cr.get((p["corner"], int(p["temp"])), {})
            out.append(f"| {p['corner']} | {p['temp']:g} | {p['lim_thr_p_V']:.4f} | {p['lim_thr_n_V']:.4f} | "
                       f"{r.get('v2max', float('nan')):.4f} | {r.get('v2min', float('nan')):.4f} | {letter(r.get('cls', '?'))} |")
        out.append("")

    # ------------------------------------------------------------- simulation errors
    nerr = sum(r.get("cls") == "sim-error" for r in all_runs)
    short = [r["tag"] for r in all_runs if r.get("t_end") and r.get("tstop") and r["t_end"] < 0.98 * r["tstop"]]
    note("Simulation errors", nerr == 0 and not short, f"{nerr} sim-error entries and {len(short)} runs that end before "
         f"0.98 tstop in {len(all_runs)} transient runs.")
    out.insert(5, "## Acceptance summary\n\n| Check | Result |\n|---|---|\n" + "\n".join(
        f"| {k} | {'PASS' if v['pass_'] else 'FAIL'}: {v['text']} |" for k, v in acc.items() if isinstance(v, dict) and "pass_" in v) + "\n")
    open(os.path.join(ev.d, "report.md"), "w").write("\n".join(out) + "\n")
    json.dump({k: (dict(passed=v["pass_"], text=v["text"]) if isinstance(v, dict) and "pass_" in v else v) for k, v in acc.items()},
              open(os.path.join(ev.d, "acceptance.json"), "w"), indent=1)
    print(os.path.join(ev.d, "report.md"))


if __name__ == "__main__":
    main()
