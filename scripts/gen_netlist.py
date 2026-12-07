#!/usr/bin/env python3
"""Generate the transistor-level SPICE netlist of tt_um_chua_analog_gf180.

The same netlist is used for ngspice simulation and as the LVS reference.
All sizes live in the CFG table below (also reproduced in README.md).

  gen_netlist.py                         write netlist/tt_um_chua_analog_gf180.spice (LVS reference)
                                         and netlist/tt_um_chua_analog_gf180_cpar.spice (simulation:
                                         the same circuit plus the lumped node capacitances of CFG
                                         "parasitics")
  gen_netlist.py --cfg v.json --out x.sp variant: CFG deep-merged with the JSON file (x.sp is the
                                         simulation netlist, with the parasitics)
  gen_netlist.py --area [--json f]       print the area estimate (gate area + MOS-cap area) by block
  gen_netlist.py --area-of n.spice       the same estimate for another netlist (e.g. the legacy core)
"""
import argparse
import copy
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "netlist", "tt_um_chua_analog_gf180.spice")
OUT_SIM = os.path.join(HERE, "..", "netlist", "tt_um_chua_analog_gf180_cpar.spice")

CFG = {
    # Unit NMOS current device (all tails and DAC cells are multiples of it), ~0.25 uA at vbn
    "unit_n": dict(w=1.0, l=8.0),
    # 5-transistor OTAs: NMOS pair (pw/pl; pw2 = second input device if it differs), PMOS load
    # (lw/ll), tail = number of unit devices (or tw/tl for a single wide tail device).
    "otas": {
        "ota_gb":  dict(pw=1.5, pl=8.0, lw=4.0, ll=8.0, tail=10),   # |Gb| ~ 0.5 G0 (outer slope), strong inversion
        "ota_da":  dict(pw=12.0, pl=8.0, lw=4.0, ll=8.0, tail=8),   # breakpoint pair (moderate inversion, E1 ~ 0.14 V), Ga-Gb
        "ota_ga":  dict(pw=2.0, pl=8.0, lw=4.0, ll=8.0, tail=16),   # gyrator V2 -> VL (G0)
        "ota_gl":  dict(pw=6.0, pl=8.0, lw=12.0, ll=8.0, tail=52),  # gyrator VL -> V2
        "ota_buf": dict(pw=8.0, pl=1.0, lw=20.0, ll=2.0, tail=8, tw=5.0, tl=2.0),  # output buffers (~40 uA)
        "ota_r":   dict(pw=1.8, pl=8.0, lw=12.0, ll=8.0, tail=16),  # tail at vbr (DAC); wide PMOS load for headroom
    },
    # Core instances: name -> [ota, inp, inn, out, bias].  Output current = gm*(inp-inn) into out.
    # Bias "vbn" is the reference node (ua[3]); "vbr" is the DAC-controlled R bias.
    "core": {
        "XR1": ["ota_r", "v2", "v1", "v1", "vbr"],
        "XR2": ["ota_r", "v1", "v2", "v2", "vbr"],
        "XDB": ["ota_gb", "v1", "vcm", "v1", "vbn"],
        "XDA": ["ota_da", "v1", "vcm", "v1", "vbn"],
        "XGA": ["ota_ga", "vcm", "v2", "vl", "vbn"],
        "XGL": ["ota_gl", "vl", "vcm", "v2", "vbn"],
    },
    # Capacitors: MOS gate capacitors (nfet_03v3, gate = node at ~2 V, D/S/B = VGND), ~4.0 fF/um^2
    # in strong inversion (flat to 0.3 % over 1.7..2.3 V).  MIM is not usable: on gf180mcuD it is an
    # M4-M5 device and Metal5 is forbidden in Tiny Tapeout projects.  Unit = W10/L10 = 0.40 pF.
    "cap_unit": dict(w=10.0, l=10.0),
    "caps": {"C1": ["v1", 10], "C2": ["v2", 100], "CL": ["vl", 10], "CVCM": ["vcm", 5]},
    "res_unit": dict(w=1.0, l=40.0),   # ppolyf_u_1k, ~40 kOhm
    "bias": dict(n_rbias=6, ref_units=40),    # 240 kOhm into a 40-unit diode -> ~10 uA, 0.25 uA/unit
    "vcm_div": [2, 4],                  # top / bottom resistor units: vcm = 2/3 VDD
    # DAC: 8 binary bits + 'fixed' always-on units -> PMOS mirror mirror_in:1 -> NMOS diode 'mnd' units
    "dac": dict(bits=8, fixed=144, mirror_in=7, mirror_w=4.0, mirror_l=4.0, mnd=16,
                # current-steering switches (L sw_l): width per bit, width of the always-on switch
                sw_l=0.5, sw_w=[1.0, 1.0, 1.0, 1.0, 1.0, 2.0, 2.0, 2.0], fsw_w=2.0),
    # static logic: ui_in inverters of the DAC, rst inverter (rst_n -> rst), tie-low cells (NMOS nw/l)
    "logic": dict(pw=1.0, nw=0.5, l=0.28),
    "reset": True,
    # reset transmission gates (NMOS gate = rst, PMOS gate = rstb) and the rstb inverter
    "clamp": dict(nw=1.0, pw=2.0, l=0.5, ipw=1.0, inw=0.5),
    "buffers": True,
    # Current limiters (dead-zone conductance to vcm): name -> dict(node, N, d, pw, pl, gain, pm, nm).
    # A wide NMOS pair (tail 2N units) senses node-vcm.  Its vcm-side drain current I1 is copied twice:
    # against a sink of N+d units (excess -> sourced into the node) and against N-d units (deficit ->
    # sunk from the node), each through a rectifying diode and a mirror pair.  Inside the threshold
    # both rectifiers are off: the conductance at the origin is zero whatever the mismatch.
    # V2 limiter: threshold ~ (d/N) x overdrive of the sensing pair, 0.071 V (ss -40 C) to 0.14 V
    # (ff 85 C), 0.101 / -0.107 V at typical 27 C, 3.9 / 4.5 mV sigma under mismatch.  It removes the
    # relay-tank large cycle and the period-1 relay orbit of the cold corners (V2 about +-0.11 V),
    # and stays above the double scroll (|V2 - vcm| <= 0.089 V at typical 27 C) by more than 3 sigma.
    # Design iteration 1 of G3 (from pw=2.0, pl=8, gain=16): longer sensing pair W2.4/L16 (same
    # overdrive as W1.2/L8, 4x the area for its offset), balanced pair (bal), sense mirror W4/L8,
    # output gain 48.
    "lims": {"2": dict(node="v2", N=10, d=2, pw=2.4, pl=16.0, gain=48, bal=True, pmm=[4.0, 8.0])},
    # Lumped node capacitances of the wiring (fF), back-annotated from the extracted netlist of the
    # 1x2 layout of the legacy core (netlist/tt_um_chua_analog_gf180_pex.spice of tile-1x2, magic,
    # C to substrate + coupling, cthresh 0.01 fF).  "gnd": the total C of each net minus its coupling
    # to the other nets listed here (C to VGND, VDPWR, ua[3] and small nets is lumped to VGND);
    # "coupling": C between two of these nets.  Only in the simulation netlist (_cpar), not in the
    # LVS reference.  The new core is 5 % larger, so the values are an estimate for its layout.
    "parasitics": {
        "gnd": {"v1": 94.4, "v2": 473.7, "vl": 73.6, "vcm": 78.3, "vbr": 197.3},
        "coupling": {"v1 v2": 15.5, "v1 vl": 2.8, "v1 vcm": 6.3, "v1 vbr": 2.9,
                     "v2 vl": 15.5, "v2 vcm": 9.3, "v2 vbr": 3.0, "vl vcm": 9.3},
    },
}


def merge(a, b):
    for k, v in b.items():
        if v is None:                 # null in the override removes the entry (a core instance, a limiter)
            a.pop(k, None)
        elif isinstance(v, dict) and isinstance(a.get(k), dict) and not k == "core":
            merge(a[k], v)
        elif k == "core" and isinstance(v, dict):
            for n, spec in v.items():
                if spec is None:
                    a["core"].pop(n, None)
                else:
                    a["core"][n] = spec
        else:
            a[k] = v
    return a


def fet(name, d, g, s, b, typ, w, l, m=1):
    ms = f" m={m}" if m != 1 else ""
    return f"X{name} {d} {g} {s} {b} {typ} w={w:g}u l={l:g}u{ms}"


def ota(name, p, unit):
    """5-transistor OTA: out current = gm*(inp-inn) flowing into 'out'."""
    return "\n".join([
        f".subckt {name} inp inn out vbias vdd vss",
        fet("M1", "x", "inp", "tail", "vss", "nfet_03v3", p["pw"], p["pl"]),
        fet("M2", "out", "inn", "tail", "vss", "nfet_03v3", p.get("pw2", p["pw"]), p["pl"]),
        fet("M3", "x", "x", "vdd", "vdd", "pfet_03v3", p["lw"], p["ll"]),
        fet("M4", "out", "x", "vdd", "vdd", "pfet_03v3", p["lw"], p["ll"]),
        fet("M5", "tail", "vbias", "vss", "vss", "nfet_03v3", p.get("tw", unit["w"]), p.get("tl", unit["l"]), p["tail"]),
        f".ends {name}",
    ])


def limiter(name, p, unit):
    """Current limiter: zero current for |node-ref| < ~(d/N)*Vov, then a passive slope gm/2*gain,
    saturating at (N-d) units * gain.  The gain is in the last mirror (MQ1O, MQ2O: m = gain), so the
    rectifier devices carry only the small excess current.  Ports: node ref vbias vdd vss."""
    pm, nm, g = p.get("pm", [2.0, 4.0]), p.get("nm", [1.0, 4.0]), p.get("gain", 1)
    # pmm: W, L of the PMOS mirror that copies the sensing current I1 (MP0, MP1, MP2, MPB); its
    # mismatch moves the threshold by N/d times the copy error, so it may be larger than pm
    pmm = p.get("pmm", pm)
    N, d = p["N"], p["d"]
    return "\n".join([
        f".subckt {name} node ref vbias vdd vss",
        fet("M1", "a", "ref", "t", "vss", "nfet_03v3", p["pw"], p["pl"]),
        # balanced pair (bal): M2 drains into a diode-connected PMOS like MP0, so both input devices
        # see the same drain voltage and the two thresholds are symmetric
        fet("M2", "b" if p.get("bal") else "vdd", "node", "t", "vss", "nfet_03v3", p["pw"], p["pl"]),
        *([fet("MPB", "b", "b", "vdd", "vdd", "pfet_03v3", pmm[0], pmm[1])] if p.get("bal") else []),
        fet("MT", "t", "vbias", "vss", "vss", "nfet_03v3", unit["w"], unit["l"], 2 * N),
        fet("MP0", "a", "a", "vdd", "vdd", "pfet_03v3", pmm[0], pmm[1]),
        fet("MP1", "n1", "a", "vdd", "vdd", "pfet_03v3", pmm[0], pmm[1]),
        fet("MP2", "n2", "a", "vdd", "vdd", "pfet_03v3", pmm[0], pmm[1]),
        fet("MS1", "n1", "vbias", "vss", "vss", "nfet_03v3", unit["w"], unit["l"], N + d),
        fet("MS2", "n2", "vbias", "vss", "vss", "nfet_03v3", unit["w"], unit["l"], N - d),
        # source branch: excess of I1 over (N+d) units -> nmos diode -> nmos/pmos mirrors -> into node
        fet("MR1", "n1", "n1", "vss", "vss", "nfet_03v3", nm[0], nm[1]),
        fet("MR1O", "p1", "n1", "vss", "vss", "nfet_03v3", nm[0], nm[1]),
        fet("MQ1", "p1", "p1", "vdd", "vdd", "pfet_03v3", pm[0], pm[1]),
        fet("MQ1O", "node", "p1", "vdd", "vdd", "pfet_03v3", pm[0], pm[1], g),
        # sink branch: deficit of I1 below (N-d) units -> pmos diode -> pmos/nmos mirrors -> out of node
        fet("MR2", "n2", "n2", "vdd", "vdd", "pfet_03v3", pm[0], pm[1]),
        fet("MR2O", "k2", "n2", "vdd", "vdd", "pfet_03v3", pm[0], pm[1]),
        fet("MQ2", "k2", "k2", "vss", "vss", "nfet_03v3", nm[0], nm[1]),
        fet("MQ2O", "node", "k2", "vss", "vss", "nfet_03v3", nm[0], nm[1], g),
        f".ends {name}",
    ])


def res_chain(prefix, a, b, n, sub, ru):
    lines = []
    nodes = [a] + [f"{prefix}_n{i}" for i in range(1, n)] + [b]
    for i in range(n):
        lines.append(f"X{prefix}{i} {nodes[i]} {nodes[i+1]} {sub} ppolyf_u_1k r_width={ru['w']:g}u r_length={ru['l']:g}u")
    return lines


def build(C, parasitics=False):
    U = C["unit_n"]
    L = ["* tt_um_chua_analog_gf180 -- gm-C Chua oscillator with 8-bit static current-DAC resistor",
         "* generated by scripts/gen_netlist.py -- do not edit by hand", ""]
    used = {spec[0] for spec in C["core"].values()} | ({"ota_buf"} if C["buffers"] else set())
    order = [n for n in C["otas"] if n != "ota_r"] + ["ota_r"]
    for name in order:
        if name in used:
            L.append(ota(name, C["otas"][name], U)); L.append("")

    for name, p in C["lims"].items():
        L.append(limiter(f"lim_{name}", p, U)); L.append("")

    ports = ["VGND", "VDPWR"] + [f"ui_in[{i}]" for i in range(8)] + \
            [f"uo_out[{i}]" for i in range(8)] + [f"uio_in[{i}]" for i in range(8)] + \
            [f"uio_out[{i}]" for i in range(8)] + [f"uio_oe[{i}]" for i in range(8)] + \
            [f"ua[{i}]" for i in range(8)] + ["ena", "clk", "rst_n"]
    L.append(".subckt tt_um_chua_analog_gf180 " + " ".join(ports))
    V, G = "VDPWR", "VGND"
    B = C["bias"]

    L.append("* ---- bias: resistor reference -> vbn (also on ua[3] for trim/override)")
    L += res_chain("RB", V, "ua[3]", B["n_rbias"], G, C["res_unit"])
    L.append(fet("MREF", "ua[3]", "ua[3]", G, G, "nfet_03v3", U["w"], U["l"], B["ref_units"]))
    L.append("* ua[3] is wired straight to vbn")

    nt, nb = C["vcm_div"]
    L.append(f"* ---- mid-rail reference vcm = {nb}/{nt + nb} x VDPWR")
    L += res_chain("RVT", V, "vcm", C["vcm_div"][0], G, C["res_unit"])
    L += res_chain("RVB", "vcm", G, C["vcm_div"][1], G, C["res_unit"])
    cu = C["cap_unit"]
    node, n = C["caps"]["CVCM"]
    L.append(fet("CVCM", G, node, G, G, "nfet_03v3", cu["w"], cu["l"], n))

    D = C["dac"]
    L.append(f"* ---- {D['bits']}-bit static current-steering DAC (ui_in[{D['bits']-1}:0]), no clock")
    K = C["logic"]
    for i in range(D["bits"]):
        m = 2 ** i
        sw_w = D["sw_w"][i]
        L.append(f"* bit {i}")
        L.append(fet(f"MID{i}", f"dsrc{i}", "ua[3]", G, G, "nfet_03v3", U["w"], U["l"], m))
        # current-steering pair: ui_in[i]=1 steers the bit current to idac, 0 dumps it to VDPWR
        L.append(fet(f"MSWP{i}", "idac", f"ui_in[{i}]", f"dsrc{i}", G, "nfet_03v3", sw_w, D["sw_l"]))
        L.append(fet(f"MSWN{i}", V, f"bn{i}", f"dsrc{i}", G, "nfet_03v3", sw_w, D["sw_l"]))
        # static CMOS inverter for the complementary gate (own supply strap in layout)
        L.append(fet(f"MI1P{i}", f"bn{i}", f"ui_in[{i}]", V, V, "pfet_03v3", K["pw"], K["l"]))
        L.append(fet(f"MI1N{i}", f"bn{i}", f"ui_in[{i}]", G, G, "nfet_03v3", K["nw"], K["l"]))
    L.append(fet("MIDF", "dsrcf", "ua[3]", G, G, "nfet_03v3", U["w"], U["l"], D["fixed"]))
    L.append(fet("MSWF", "idac", V, "dsrcf", G, "nfet_03v3", D["fsw_w"], D["sw_l"]))
    L.append(f"* DAC current -> pmos mirror {D['mirror_in']}:1 -> nmos diode ({D['mnd']}u) -> R OTA tails")
    L.append(fet("MPD", "idac", "idac", V, V, "pfet_03v3", D["mirror_w"], D["mirror_l"], D["mirror_in"]))
    L.append(fet("MPO", "vbr", "idac", V, V, "pfet_03v3", D["mirror_w"], D["mirror_l"], 1))
    L.append(fet("MND", "vbr", "vbr", G, G, "nfet_03v3", U["w"], U["l"], D["mnd"]))

    L.append("* ---- Chua core (all voltages referred to vcm)")
    for inst, (o, inp, inn, out, bias) in C["core"].items():
        bias = "ua[3]" if bias == "vbn" else bias
        L.append(f"{inst} {inp} {inn} {out} {bias} {V} {G} {o}")
    for name, p in C["lims"].items():
        L.append(f"XQ{name} {p['node']} vcm ua[3] {V} {G} lim_{name}")
    for cname, (node, n) in C["caps"].items():
        if cname != "CVCM":
            L.append(fet(cname, G, node, G, G, "nfet_03v3", cu["w"], cu["l"], n))

    if C["reset"]:
        Q = C["logic"]
        K = C["clamp"]
        L.append("* ---- reset: rst_n low clamps v1, v2, vl to vcm through transmission gates (static, async)")
        L.append("* rst = not rst_n (digital row); rstb = not rst (static inverter next to the clamps)")
        L.append(fet("MRSTP", "rst", "rst_n", V, V, "pfet_03v3", Q["pw"], Q["l"]))
        L.append(fet("MRSTN", "rst", "rst_n", G, G, "nfet_03v3", Q["nw"], Q["l"]))
        L.append(fet("MRBP", "rstb", "rst", V, V, "pfet_03v3", K["ipw"], Q["l"]))
        L.append(fet("MRBN", "rstb", "rst", G, G, "nfet_03v3", K["inw"], Q["l"]))
        for n in ("v1", "v2", "vl"):
            L.append(fet(f"MCL{n}", n, "rst", "vcm", G, "nfet_03v3", K["nw"], K["l"]))
            L.append(fet(f"MCP{n}", n, "rstb", "vcm", V, "pfet_03v3", K["pw"], K["l"]))

    if C["buffers"]:
        L.append("* ---- output buffers (unity gain) -> analog pins")
        L.append(f"XB0 v1 ua[0] ua[0] ua[3] {V} {G} ota_buf")
        L.append(f"XB1 v2 ua[1] ua[1] ua[3] {V} {G} ota_buf")
        L.append(f"XB2 vl ua[2] ua[2] ua[3] {V} {G} ota_buf")

    if parasitics and C.get("parasitics"):
        P = C["parasitics"]
        L.append("* ---- lumped wiring capacitances (back-annotated, simulation only; not in the LVS reference)")
        for n, c in P.get("gnd", {}).items():
            L.append(f"CPAR_{n} {n} {G} {c:g}f")
        for pair, c in P.get("coupling", {}).items():
            a_, b_ = pair.split()
            L.append(f"CPAR_{a_}_{b_} {a_} {b_} {c:g}f")

    L.append("* ---- digital outputs tied low through nmos ties (TT rule: outputs driven)")
    for bus in ("uo_out", "uio_out", "uio_oe"):
        for i in range(8):
            L.append(fet(f"MT_{bus}{i}", f"{bus}[{i}]", V, G, G, "nfet_03v3", C["logic"]["nw"], C["logic"]["l"]))
    L.append(".ends tt_um_chua_analog_gf180")
    return "\n".join(L) + "\n"


def area(netlist_text, cap_names):
    """Gate area (W*L*m) per top-level instance group, MOS caps separately, resistors as W*L."""
    subs, cur = {}, None
    for ln in netlist_text.splitlines():
        if ln.startswith(".subckt"):
            cur = ln.split()[1]; subs[cur] = []
        elif ln.startswith(".ends"):
            cur = None
        elif cur:
            subs[cur].append(ln)

    def a_fet(ln):
        w = float(re.search(r" w=([\d.]+)u", ln).group(1)); l = float(re.search(r" l=([\d.]+)u", ln).group(1))
        m = re.search(r" m=(\d+)", ln)
        return w * l * (int(m.group(1)) if m else 1)

    groups = {}
    for ln in subs["tt_um_chua_analog_gf180"]:
        if not ln.startswith("X"):
            continue
        nm = ln.split()[0]
        if "ppolyf" in ln:
            w = float(re.search(r"r_width=([\d.]+)u", ln).group(1)); l = float(re.search(r"r_length=([\d.]+)u", ln).group(1))
            k, a = "resistors", w * l
        elif "fet_03v3" in ln:
            k = "caps" if nm[1:] in cap_names else re.sub(r"\d+$", "", nm)
            a = a_fet(ln)
        else:
            k, a = nm, sum(a_fet(x) for x in subs[ln.split()[-1]] if x.startswith("X"))
        groups[k] = groups.get(k, 0.0) + a
    return groups


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cfg", default=None, help="JSON file deep-merged into CFG")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--area", action="store_true")
    ap.add_argument("--area-of", default=None, help="area estimate of this netlist file instead of CFG")
    ap.add_argument("--json", default=None, help="with --area/--area-of: also write the groups as JSON")
    a = ap.parse_args()
    C = copy.deepcopy(CFG)
    if a.cfg:
        merge(C, json.load(open(a.cfg)))
    txt = build(C)
    if a.area or a.area_of:
        if a.area_of:
            src = open(a.area_of).read()
            caps = {ln.split()[0][1:] for ln in src.splitlines() if re.match(r"^XC\w* \S+ \S+ \S+ \S+ nfet", ln)}
            g = area(src, caps | set(C["caps"]))
        else:
            g = area(txt, C["caps"])
        for k, v in sorted(g.items(), key=lambda x: -x[1]):
            print(f"{k:14s} {v:9.1f}")
        print(f"{'total':14s} {sum(g.values()):9.1f} um^2")
        if a.json:
            json.dump(dict(groups=g, total=sum(g.values())), open(a.json, "w"), indent=1)
        return
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if a.cfg or a.out != OUT:
        # variant: one simulation netlist (with the parasitics) at --out
        with open(a.out, "w") as f:
            f.write(build(C, parasitics=True))
        print("wrote", os.path.normpath(a.out))
        return
    with open(a.out, "w") as f:
        f.write(txt)
    with open(OUT_SIM, "w") as f:
        f.write(build(C, parasitics=True))
    print("wrote", os.path.normpath(a.out), "and", os.path.normpath(OUT_SIM))


if __name__ == "__main__":
    main()
