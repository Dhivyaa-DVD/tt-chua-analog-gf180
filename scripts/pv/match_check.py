#!/usr/bin/env python3
"""Matching check of the ratioed device groups, on the generator tables (CFG of gen_netlist.py) and
on the placed instances (build/layout/devices.json, written by build_top.py: every MOS drawn, with
its group, diffusion origin, W, L, finger gate positions, S/D column tags, gate nets, dummies).

usage: match_check.py <devices.json>          exit 0 = no violations

Rules (each line of the report is one rule on one group):
  units     every finger of the group has the W and L of the generator table, and the group has
            the unit count of the table (per drain net)
  orient    one orientation: every finger is a vertical poly gate over a horizontal diffusion
            (the only kind of device the generator draws) and all records of the group are of
            one device type
  dummies   pairs and mirrors: a poly end dummy (gate length, floating) at both ends of every
            diffusion of the group
  arrange   pairs: two fingers in one diffusion with the shared source column in the middle, so
            the two devices are mirror images about that column (interdigitated AB);
            mirrors: the centroid of every output device set is within one finger pitch (x) and
            one row pitch (y) of the centroid of the input (diode) set;
            unit arrays with several drain nets: the centroid of every net of 8 units or more is
            within one finger pitch (x) and one row pitch (y) of the centroid of the array
  endbal    unit arrays (no dummies: a slot of identical unit fingers between two tap columns
            repeats over the array, see below): the fraction of fingers next to a diffusion end
            differs by at most 0.1 between the nets of 4 units or more of one array, and between
            each OTA tail and MREF
Unit arrays have no end dummies: a dummy of the gate length (8 um) at both ends of every 4-unit
slot would widen the slot from 36.6 um to 53.7 um.  Their outer and inner fingers are instead
balanced per net (endbal).  Nets of fewer than 4 units (DAC bits 0-1, 3 units in all) and nets of
fewer than 8 units in the centroid rule (DAC bit 2) are reported, not checked.
"""
import json
import sys

D = json.load(open(sys.argv[1]))
CFG, DEV = D["cfg"], D["devices"]
viol, lines = [], []


def rule(group, name, ok, detail, check=True):
    tag = "pass" if ok else ("FAIL" if check else "info")
    lines.append(f"{tag:4s}  {group:14s} {name:8s} {detail}")
    if check and not ok:
        viol.append((group, name, detail))


def fingers(r):
    """(x centre, y centre, identity net, gate net, end finger?) per finger of a record."""
    t, nf = r["tags"], r["nf"]
    src = [s for s in ("G", "V") if s in t] or ([t[1]] if nf == 2 else [])
    out = []
    for i in range(nf):
        a, b = t[i], t[i + 1]
        ident = b if a in src else a
        g = (r.get("gnets") or [None] * nf)[i]
        out.append((r["gates"][i] + r["l"] / 2, r["y0"] + r["w"] / 2, ident, g, i in (0, nf - 1)))
    return out


def recs(group):
    return [r for r in DEV if r["group"] == group]


def centroid(fs):
    return (sum(f[0] for f in fs) / len(fs), sum(f[1] for f in fs) / len(fs))


def wl(group, rs, w, l):
    bad = [(r["w"], r["l"]) for r in rs if (abs(r["w"] - w) > 1e-6 or abs(r["l"] - l) > 1e-6)]
    return not bad, f"W{w:g}/L{l:g} expected, {sum(r['nf'] for r in rs)} fingers" + (f", wrong: {bad[:3]}" if bad else "")


def orient(group, rs):
    kinds = {r["kind"] for r in rs}
    rule(group, "orient", len(kinds) == 1, f"{len(rs)} diffusion(s), device type {sorted(kinds)}, vertical gates")


def pair(group, rs, w, l, label):
    ok, det = wl(group, rs, w, l)
    rule(group, "units", ok and len(rs) == 1 and rs[0]["nf"] == 2, f"{label}: {det}")
    orient(group, rs)
    rule(group, "dummies", all(r["dummies"] for r in rs), "poly end dummies at both ends")
    t = rs[0]["tags"]
    rule(group, "arrange", rs[0]["nf"] == 2 and t[0] != t[2] and t[1] not in (t[0], t[2]),
         f"columns {t}: shared source in the middle, AB mirror-symmetric")


def mirror(group, rs, w, l, inp, outs, row_pitch, counts):
    ok, det = wl(group, rs, w, l)
    fs = [f for r in rs for f in fingers(r)]
    n = {k: sum(1 for f in fs if f[2] == k) for k in counts}
    rule(group, "units", ok and n == counts, f"{det}; devices per drain net {n} (table {counts})")
    orient(group, rs)
    rule(group, "dummies", all(r["dummies"] for r in rs), f"poly end dummies on all {len(rs)} diffusions")
    pf = l + 0.52
    ci = centroid([f for f in fs if f[2] == inp])
    for o in outs:
        co = centroid([f for f in fs if f[2] in o])
        dx, dy = co[0] - ci[0], co[1] - ci[1]
        rule(group, "arrange", abs(dx) <= pf + 1e-6 and abs(dy) <= row_pitch + 1e-6,
             f"centroid {'+'.join(o)} - {inp}: dx {dx:+.2f} um (tol {pf:.2f}), dy {dy:+.2f} um (tol {row_pitch:.2f})")


def endfrac(fs, net):
    sel = [f for f in fs if f[2] == net]
    return sum(1 for f in sel if f[4]) / len(sel), len(sel)


def unit_array(group, rs, counts, centroid_nets=None, row_pitch=3.9):
    U = CFG["unit_n"]
    ok, det = wl(group, rs, U["w"], U["l"])
    fs = [f for r in rs for f in fingers(r)]
    n = {k: sum(1 for f in fs if f[2] == k) for k in counts}
    rule(group, "units", ok and n == counts, f"{det}; units per drain net {n} (table {counts})")
    orient(group, rs)
    fr = {k: endfrac(fs, k) for k in counts}
    big = {k: v for k, (v, c) in fr.items() if c >= 4}
    if big:
        sp = max(big.values()) - min(big.values())
        rule(group, "endbal", sp <= 0.1 + 1e-9,
             "end-finger fraction " + ", ".join(f"{k} {v:.2f}" for k, v in big.items()) + f" (spread {sp:.2f}, tol 0.10)")
    for k, (v, c) in fr.items():
        if c < 4:
            rule(group, "endbal", True, f"{k}: {c} unit(s), end fraction {v:.2f} (fewer than 4 units: reported only)", check=False)
    if centroid_nets:
        pf = U["l"] + 0.52
        ca = centroid([f for f in fs if f[2] in centroid_nets])
        for k in centroid_nets:
            c_ = centroid([f for f in fs if f[2] == k])
            dx, dy = c_[0] - ca[0], c_[1] - ca[1]
            chk = n[k] >= 8
            rule(group, "arrange", (abs(dx) <= pf + 1e-6 and abs(dy) <= row_pitch + 1e-6) or not chk,
                 f"centroid {k} ({n[k]} units) - array: dx {dx:+.2f} um, dy {dy:+.2f} um (tol {pf:.2f}, {row_pitch:.2f})"
                 + ("" if chk else " (fewer than 8 units: reported only)"), check=chk)
    return fr


# ---------------------------------------------------------------- OTA pairs, loads, tails, MREF
mref = recs("mref")
fr_mref = unit_array("mref", mref, {"vbn": CFG["bias"]["ref_units"]})
for inst, (o, *_rest) in CFG["core"].items():
    P = CFG["otas"][o]
    assert P.get("pw2", P["pw"]) == P["pw"]
    pair(f"{inst}.pair", recs(f"{inst}.pair"), P["pw"], P["pl"], "input pair M1/M2")
    pair(f"{inst}.load", recs(f"{inst}.load"), P["lw"], P["ll"], "PMOS load M3/M4")
    fr = unit_array(f"{inst}.tail", recs(f"{inst}.tail"), {"T": P["tail"]})
    d = abs(fr["T"][0] - fr_mref["vbn"][0])
    rule(f"{inst}.tail", "endbal", d <= 0.1 + 1e-9, f"end fraction vs MREF: {fr['T'][0]:.2f} vs {fr_mref['vbn'][0]:.2f} (tol 0.10)")
P = CFG["otas"]["ota_buf"]
for k in range(3):
    pair(f"XB{k}.pair", recs(f"XB{k}.pair"), P["pw"], P["pl"], "buffer input pair")
    pair(f"XB{k}.load", recs(f"XB{k}.load"), P["lw"], P["ll"], "buffer PMOS load")
lines.append("info  XB0..2.tail    -        buffer tails are single W5/L2 devices (not a unit mirror of MREF): not checked")

# ---------------------------------------------------------------- DAC
DC = CFG["dac"]
cnt = {"dsrcf": DC["fixed"], "vbr": DC["mnd"], **{f"dsrc{k}": 2 ** k for k in range(DC["bits"])}}
unit_array("dac_units", recs("dac_units"), cnt, centroid_nets=["dsrcf"] + [f"dsrc{k}" for k in range(DC["bits"])])
mirror("dac_mirror", recs("dac_mirror"), DC["mirror_w"], DC["mirror_l"], "I", [["R"]], 0.0,
       {"I": DC["mirror_in"], "R": 1})

# ---------------------------------------------------------------- limiter
for name, p in CFG["lims"].items():
    N, d, g = p["N"], p["d"], p["gain"]
    nm, pm = p.get("nm", [1.0, 4.0]), p.get("pm", [2.0, 4.0])
    pmm = p.get("pmm", pm)
    unit_array("lim_sinks", recs("lim_sinks"), {"t": 2 * N, "n1": N + d, "n2": N - d}, centroid_nets=["t", "n1", "n2"])
    pair("lim_pair", recs("lim_pair"), p["pw"], p["pl"], "sense pair M1/M2")
    rs = recs("lim_pmirror")
    mirror("lim_pmirror", rs, pmm[0], pmm[1], "a", [["n1", "n2"], ["n1"], ["n2"]], pmm[0] + 3.7,
           {"a": 1, "n1": 1, "n2": 1, "b": 1})
    fs = [f for r in rs for f in fingers(r)]                 # 2 x 2: MP1 + MP2 against MP0 + MPB
    c1, c2 = centroid([f for f in fs if f[2] in ("n1", "n2")]), centroid([f for f in fs if f[2] in ("a", "b")])
    rule("lim_pmirror", "arrange", abs(c1[0] - c2[0]) < 0.01 and abs(c1[1] - c2[1]) < 0.01,
         f"common centroid MP1+MP2 vs MP0+MPB: dx {c1[0] - c2[0]:+.2f} um, dy {c1[1] - c2[1]:+.2f} um")
    q2 = recs("lim_mq2")
    mr1 = [r for r in q2 if r["tags"] == ["n1", "G", "p1"]]
    pair("lim_mr1", mr1, nm[0], nm[1], "MR1/MR1O")
    mirror("lim_mq2", [r for r in q2 if r not in mr1], nm[0], nm[1], "k2", [["v2"]], nm[0] + 3.7, {"k2": 1, "v2": g})
    q1 = recs("lim_mq1")
    mr2 = [r for r in q1 if r["tags"] == ["n2", "G", "k2"]]
    pair("lim_mr2", mr2, pm[0], pm[1], "MR2/MR2O")
    mirror("lim_mq1", [r for r in q1 if r not in mr2], pm[0], pm[1], "p1", [["v2"]], pm[0] + 3.7, {"p1": 1, "v2": g})

print("Matching check of the ratioed groups (scripts/pv/match_check.py)")
print("columns: result, group, rule, detail (rules in the script header)")
for ln in lines:
    print(ln)
print(f"checks: {sum(1 for ln in lines if ln[:4] in ('pass', 'FAIL'))}, violations: {len(viol)}")
print("MATCH_CHECK", "PASS: 0 violations" if not viol else f"FAIL: {len(viol)} violation(s)")
sys.exit(1 if viol else 0)
