#!/usr/bin/env python3
"""Generate the full layout of tt_um_chua_analog_gf180 (TT 1x2 analog tile, gf180mcuD) as a magic
Tcl script.  Run build.sh to execute magic (DEF template -> layout -> .mag/.gds/.lef).

usage: build_top.py <outdir> [--cfg file.json]   (--cfg: JSON merged into CFG, as gen_netlist.py --cfg)

Every device size comes from CFG of scripts/gen_netlist.py (the netlist generator), so the layout and
the LVS reference are drawn from one table.  The layout is built from placeable blocks.  Each block is one function that draws its devices and
local wiring at an origin taken from the FLOORPLAN table and returns its connection points:

  digital_row   tie-low cells, ui_in inverters, rst_n inverter (top, under the pins)
  dac           current-steering switches, PMOS mirror MPD/MPO, unit-device sources, MND row
  bias          bias and vcm resistors (horizontal), MREF unit array (bottom left)
  buffers       three output buffers with their double guard ring (bottom right, at ua[0..2])
  cap_array     MOS capacitors C2, C1, CL, CVCM (core, left)
  gyrator       XGL, XGA (core, OTA column 1)
  reset_clamps  transmission-gate clamps and the rstb inverter (core, above the gyrator)
  r_pair        XR2, XR1 (core, OTA column 2)
  chua_diode    XDB, XDA (core, above the R pair)

The core router joins the block ports with metal3 trunk channels and metal2 bridges.  A changed
block needs a new FLOORPLAN entry (or the same one, if it still fits) and, if it has new nets, new
trunks; the other blocks are not touched.  build/layout/blocks.json lists every block bounding box.

Floorplan (um, tile 346.64 x 325.36), stability core of CFG (scripts/cfg/legacy_core.json gives the
legacy floorplan of tag legacy-1x2-r1):
  y 299-318  digital row;  y 286-300 DAC switches + MPD/MPO (3 islands);  y 282-289 dsrc channel
  y 232-282  DAC unit array (12 rows of 8 slots, symmetric about the mixed row) and row 0:
             fixed units in the outer slots, MND in the middle
  y 229-231  vbr and rst from the top into the core
  core       p+ guard ring, polygon: cap array (right-aligned, y 30-163), V2 limiter (x 8-178,
             y 160-226, buses at y 221-226), trunk channel TR (x 181.5-193.5: v1 v2 vl vcm vbn rst),
             OTA column 1, analog stripes (x 255-261), channels TMa/TMb (x 264-278), OTA column 2,
             channel TRR (x 320-325), analog stripes (x 327-332).  Free: the ragged left edge of
             the short cap rows and the pockets above the OTA columns (reports/free_area.txt).
  y   1-25   bias block (12 resistors at 2 um pitch, MREF);  buffers with rings at x 190-344, y 0-61
Power (metal4, 2 um wide, y 5-320.36):
  x 1/4       VDPWR/VGND: tie cells, DAC sources, MND, bias resistors, MREF
  x 255/258.6 VDPWR/VGND, analog: caps, OTA column 1, clamps, rstb inverter, limiter, core guard
              ring; the DAC PMOS mirror (VDPWR only)
  x 326.6/329.8 VDPWR/VGND, analog: OTA column 2
  x 338/342   VDPWR/VGND: digital drivers, DAC switches, output buffers and rings
"""
import argparse
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
from lay import Lay, mos, tap, hires_h, PAD, DEVICES, GROUP  # noqa: E402
from blocks import (ota, cap_row, inverter, tie, switch_pair, fixed_switch,  # noqa: E402
                    gate_via, unit_array, unit_rows, dev_rows)
import gen_netlist  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("outdir", nargs="?", default=".")
ap.add_argument("--cfg", default=None, help="JSON file deep-merged into CFG (as gen_netlist.py --cfg)")
ARGS = ap.parse_args()
CFG = copy.deepcopy(gen_netlist.CFG)
if ARGS.cfg:
    gen_netlist.merge(CFG, json.load(open(ARGS.cfg)))
UNIT = CFG["unit_n"]                 # unit NMOS current source of every unit array
LOGIC = CFG["logic"]


def ota_p(inst):
    """Layout parameters of core instance `inst` from CFG: pair, load, tail of unit devices."""
    o = CFG["otas"][CFG["core"][inst][0]]
    assert o.get("pw2", o["pw"]) == o["pw"] and "tw" not in o, inst
    return dict(pw=o["pw"], pl=o["pl"], lw=o["lw"], ll=o["ll"], units=o["tail"], dummies=True, name=inst)

TOP = "tt_um_chua_analog_gf180"
W, H = 346.64, 325.36
L = Lay()

PIN_X = {
    "rst_n": 323.96, "ua[0]": 327.32, "ua[1]": 283.64, "ua[2]": 239.96, "ua[3]": 196.28,
}
for i in range(8):
    PIN_X[f"ui_in[{i}]"] = 316.68 - 7.28 * i
    PIN_X[f"uo_out[{i}]"] = 200.20 - 7.28 * i
    PIN_X[f"uio_out[{i}]"] = 141.96 - 7.28 * i
    PIN_X[f"uio_oe[{i}]"] = 83.72 - 7.28 * i

# ============================================================================ floorplan table
FLOORPLAN = {
    "digital_row": dict(y=306.0),
    "dac": dict(x=24.0, y=233.6, ys=294.0, x_mpd=150.0),
    "bias": dict(rx=9.0, ry=1.0, rp=2.0, mref_x=56.0, mref_y=10.0),   # rp >= 2.0: SAB spacing (SB.2)
    "buffers": dict(y=12.0, x=(300.0, 256.0, 212.0)),
    "cap_array": dict(x1=175.0, y=33.5),
    "gyrator": dict(x=214.0, y=71.0),
    "reset_clamps": dict(x=214.0),           # y: on top of the gyrator
    "r_pair": dict(x=280.0, y=71.0),
    "chua_diode": dict(x=280.0),             # y: on top of the R pair
    "limiter": dict(xn=11.5, xp=104.2, y=168.0),   # upper-left pocket of the core, above the caps
}
CORE_RING = [(7.5, 26.0), (200.0, 26.0), (200.0, 62.0), (334.0, 62.0), (334.0, 228.0), (7.5, 228.0)]

# stripe sets: left (L), analog column 1 + caps (A), analog column 2 (A2), digital / buffers (D)
STRIPES = [("VDPWR", 1.0, "L"), ("VGND", 4.0, "L"), ("VDPWR", 255.0, "A"), ("VGND", 258.6, "A"),
           ("VDPWR", 326.6, "A2"), ("VGND", 329.8, "A2"), ("VDPWR", 338.0, "D"), ("VGND", 342.0, "D")]
SX = {(n, s): x + 1.0 for n, x, s in STRIPES}   # stripe center per (net, set)

# metal3 trunk channels of the core
XCG = 177.0                                       # cap ground trunk
TRK = {
    # TR: rst on the far side from v1/v2 (vl, vcm and vbn between), so the rst branch to the clamps
    # crosses no other trunk of the channel
    "TR": {"v1": 181.5, "v2": 183.5, "vl": 185.5, "vcm": 187.5, "vbn": 189.5, "rst": 193.5},
    "TMa": {"vcm": 264.0, "v2": 266.0, "vl": 268.0},
    "TMb": {"v1": 271.0, "v2": 273.0, "vbr": 275.0, "vbn": 277.0},
    "TRR": {"v1": 320.5, "v2": 322.5, "vcm": 324.5},
}
XVBN = 14.0                                       # vbn trunk (DAC gate lines, MREF)

# ============================================================================ helpers
DROPS = []   # (stripe x, y) of every metal2 power drop
BLOCKS = {}  # name -> bbox


class block:
    """Context manager: records the bounding box of everything a block draws."""

    def __init__(self, name):
        self.name = name

    def __enter__(self):
        self.n0, self.c0 = len(L.base), len(L.cuts)

    def __exit__(self, *a):
        bs = [b for _, b in L.base[self.n0:] + L.cuts[self.c0:]]
        if bs:
            BLOCKS[self.name] = [round(min(b[0] for b in bs), 2), round(min(b[1] for b in bs), 2),
                                 round(max(b[2] for b in bs), 2), round(max(b[3] for b in bs), 2)]


def pdrop(net, sset, y, x_from):
    """Connect a metal2 rail at height y to the stripe of `net` in stripe set `sset`."""
    xs = SX[(net, sset)]
    DROPS.append((xs, y))
    L.r("metal2", min(x_from, xs - 0.9), y - 0.2, max(x_from, xs + 0.9), y + 0.2)
    for dx in (-0.5, 0.5):
        L.via2(xs + dx, y)
        L.via3(xs + dx, y)


def pin_stub_top(x, ybot=318.3):
    L.r("metal4", x - 0.3, ybot - 0.4, x + 0.3, H)
    L.via3(x, ybot)


def m3(x, y0, y1):
    L.vw("metal3", x, y0, y1, 0.4)


def m2h(x0, x1, y):
    L.r("metal2", min(x0, x1) - 0.2, y - 0.2, max(x0, x1) + 0.2, y + 0.2)


span = {c: {n: [1e9, -1e9] for n in d} for c, d in TRK.items()}


def tr_tap(ch, net, y):
    """via2 from a metal2 branch at height y onto trunk `net` of channel `ch` (extends the trunk)."""
    L.via2(TRK[ch][net], y)
    span[ch][net][0] = min(span[ch][net][0], y)
    span[ch][net][1] = max(span[ch][net][1], y)


def tr_extend(ch, net, y):
    span[ch][net][0] = min(span[ch][net][0], y)
    span[ch][net][1] = max(span[ch][net][1], y)


def clear(ys, busy, gap=0.9):
    return all(abs(y - c) >= gap for y in ys for c in busy)


def free_y(xs, y, gap=0.9):
    while any(abs(sx - xs) < 1.0 and abs(dy - y) < gap for sx, dy in DROPS):
        y += 0.1
    return y


def ring(kind, x0, y0, x1, y1, w=0.6):
    """Closed rectangular tap ring (p: psd in substrate; n: nsd in an n-well ring), metal1 on top."""
    for b in ((x0, y0, x1, y0 + w), (x0, y1 - w, x1, y1), (x0, y0, x0 + w, y1), (x1 - w, y0, x1, y1)):
        tap(L, kind, *b)
        if kind == "n":
            L.r("nwell", b[0] - 0.6, b[1] - 0.6, b[2] + 0.6, b[3] + 0.6)


# ============================================================================ power stripes
for n, x, _ in STRIPES:
    L.r("metal4", x, 5.0, x + 2.0, 320.36)
    L.label(n, "metal4", x, 5.0, x + 2.0, 320.36,
            port=("ground" if n == "VGND" else "power", "bidirectional"))


# ============================================================================ block: digital_row
def digital_row(YD):
    tie_pins = [f"uo_out[{i}]" for i in range(8)] + [f"uio_out[{i}]" for i in range(8)] + \
               [f"uio_oe[{i}]" for i in range(8)]
    gy_tie = None
    for pn in tie_pins:
        x = PIN_X[pn]
        t = tie(L, x, YD, LOGIC["nw"], LOGIC["l"])
        gy_tie = t["gate_y"]
        pin_stub_top(x)
        m3(x, YD - 1.5, 318.3)
        L.via2(x, YD - 1.5)
        L.via1(x, YD - 1.5)
    xt_min = min(PIN_X[p] for p in tie_pins) - 2.0
    xt_max = max(PIN_X[p] for p in tie_pins) + 2.0
    m2h(xt_min, xt_max, YD - 2.8)
    pdrop("VGND", "L", YD - 2.8, xt_min)
    m2h(xt_min, xt_max, gy_tie)
    pdrop("VDPWR", "L", gy_tie, xt_min)
    tap(L, "p", xt_min, YD - 4.6, xt_max, YD - 4.1)
    for pn in tie_pins[::3]:
        xx = PIN_X[pn] + 3.6
        if xx > xt_max - 0.5:
            xx = xt_max - 0.6
        L.r("metal1", xx - 0.2, YD - 4.6, xx + 0.2, YD - 2.6)
        L.via1(xx, YD - 2.8)
    inv = {}
    for i in range(8):
        x = PIN_X[f"ui_in[{i}]"]
        inv[i] = inverter(L, x, YD, LOGIC["nw"], LOGIC["pw"], LOGIC["l"])
        pin_stub_top(x)
    inv["rst"] = inverter(L, PIN_X["rst_n"], YD, LOGIC["nw"], LOGIC["pw"], LOGIC["l"])
    pin_stub_top(PIN_X["rst_n"])
    m3(PIN_X["rst_n"], inv["rst"]["in_y"], 318.3)
    xd_min = PIN_X["ui_in[7]"] - 4.4
    xd_max = PIN_X["rst_n"] + 4.2
    m2h(xd_min, xd_max, YD - 3.5)
    pdrop("VDPWR", "D", YD - 3.5, xd_min)
    m2h(xd_min, xd_max, YD - 2.7)
    pdrop("VGND", "D", YD - 2.7, xd_min)
    tap(L, "p", xd_min, YD - 4.6, xd_max, YD - 4.1)
    return inv


# ============================================================================ block: dac
def dac_block(XDAC, YDAC, YS, x_mpd0, inv):
    """Current-steering switches, PMOS mirror, unit-device sources (MND in the bottom row)."""
    DC = CFG["dac"]
    assert DC["bits"] == 8
    sw = {}
    for i in range(8):
        x = PIN_X[f"ui_in[{i}]"]
        s = switch_pair(L, x, YS, DC["sw_w"][i], DC["sw_l"])
        sw[i] = s
        L.via2(x, s["g_y"])
        m3(x, s["g_y"], 318.3)
        xb = inv[i]["out_x"]
        L.via2(xb, inv[i]["out_y"])
        L.via2(xb, s["g_y"])
        m3(xb, s["g_y"], inv[i]["out_y"])
        m2h(xb, s["g0_x"], s["g_y"])
    fs = fixed_switch(L, 258.0, YS, DC["fsw_w"], DC["sw_l"])
    L.via2(255.5, fs["g_y"])                                # gate -> VDPWR (via2 of the mirror rail drop)
    m2h(255.5, fs["g_x"], fs["g_y"])
    m3(255.5, YS - 1.6, fs["g_y"])
    m2h(x_mpd0, PIN_X["ui_in[0]"] + 1.0, YS - 0.8)          # idac rail
    # VDD rail of the switches (digital stripes D); the PMOS mirror has its own rail (stripes A)
    m2h(257.6, PIN_X["ui_in[0]"] + 1.0, YS - 1.6)
    pdrop("VDPWR", "D", YS - 1.6, PIN_X["ui_in[0]"])
    tap(L, "p", 256.0, YS - 3.6, PIN_X["ui_in[0]"] + 1.0, YS - 3.1)
    m2h(256.0, PIN_X["ui_in[0]"] + 1.0, YS - 4.4)
    pdrop("VGND", "D", YS - 4.4, PIN_X["ui_in[0]"])
    for xx in (257.0, 290.0, 316.0):
        L.r("metal1", xx - 0.2, YS - 4.6, xx + 0.2, YS - 3.1)
        L.via1(xx, YS - 4.4)
    # PMOS DAC mirror MPD (mirror_in fingers, diode on idac) : MPO (one finger, drain vbr).  One row
    # of three islands, MPO in the middle: [MPD x nl] [MPO] [MPD x (mirror_in - nl)], poly end
    # dummies on every island, all gates on idac.  Powered from the analog stripes A.
    mw, ml, mi = DC["mirror_w"], DC["mirror_l"], DC["mirror_in"]
    nl = mi // 2
    gap_i = 2 * (ml + 0.1) + 0.24 + 0.2                     # island to island (two dummies between)
    GROUP[0] = "dac_mirror"
    isl = []
    xx = x_mpd0
    for nf, tags in ((nl, ["V" if k % 2 == 0 else "I" for k in range(nl + 1)]),
                     (1, ["V", "R"]),
                     (mi - nl, ["V" if k % 2 == 0 else "I" for k in range(mi - nl + 1)])):
        d_ = mos(L, "p", xx, YS, mw, ml, nf, tags, col_ext=2.6, nwell=False, dummy=True)
        for x, t in d_.cols:
            L.via1(x, YS - {"I": 0.8, "V": 1.6, "R": 2.4}[t])
        isl.append(d_)
        xx = d_.xend + gap_i
    GROUP[0] = None
    gyp = isl[0].gates[0][2]
    for a_, b_ in ((isl[0], isl[1]), (isl[1], isl[2])):    # gate strips joined across the islands
        L.r("metal1", a_.gates[-1][1] - 0.1, gyp - 0.15, b_.gates[0][0] + 0.1, gyp + 0.15)
    xi = isl[0].cols[1][0]                                  # diode: idac column -> gate strip
    L.via1(xi, gyp + 0.05)
    L.via2(xi, gyp + 0.05)
    L.via2(xi, YS - 0.8)
    m3(xi, YS - 0.8, gyp + 0.05)
    xtl = isl[0].dx0 - 0.3 - 0.6                            # n-taps left, right and on top
    xtr = isl[2].dx1 + 0.3
    YNT = YS + mw + 1.0
    for xt_ in (xtl, xtr):
        tap(L, "n", xt_, YS, xt_ + 0.6, YS + 2.0)
        L.r("metal1", xt_ + 0.1, YS - 1.8, xt_ + 0.5, YS + 0.3)
        L.via1(xt_ + 0.3, YS - 1.6)
    tap(L, "n", xtl, YNT, xtr + 0.6, YNT + 0.5)
    L.r("metal1", xtl + 0.1, YS + 0.3, xtl + 0.5, YNT + 0.3)
    L.r("nwell", xtl - 0.43, YS - 0.43, xtr + 0.6 + 0.43, YNT + 0.5 + 0.43)
    m2h(xtl + 0.3, 254.0, YS - 1.6)                         # mirror VDD rail -> analog VDPWR stripe
    pdrop("VDPWR", "A", YS - 1.6, xtl + 0.3)
    x_vbr = isl[1].cols[1][0]
    L.via2(x_vbr, YS - 2.4)
    # Unit-device sources (CFG unit_n, one device per finger, identical to the netlist), 8 slots of
    # 4 units per row.  Row 0: MND (mnd-unit diode on vbr) in the middle slots, fixed units in the
    # outer slots (gate pieces: vbn | vbr | vbn).  Rows 1..: whole-row groups (fixed, bits 7, 6, 5)
    # in rows placed symmetrically about the centre row, and the row of bits 4..0 in the centre:
    # bit 4 in slots 2-5, bit 3 in slots 1 and 6, bit 2 in slot 7, bits 1 and 0 in slot 0.
    nm4 = DC["mnd"] // 4
    f0 = 8 - nm4                                            # fixed slots in row 0
    assert DC["mnd"] % 4 == 0 and f0 % 2 == 0 and (DC["fixed"] - 4 * f0) % 32 == 0
    F = (["G", "dsrcf", "G", "dsrcf", "G"], ["vbn"] * 4)
    M = (["G", "vbr", "G", "vbr", "G"], ["vbr"] * 4)
    row0 = [F] * (f0 // 2) + [M] * nm4 + [F] * (f0 // 2)
    b = lambda k: ["G", f"dsrc{k}", "G", f"dsrc{k}", "G"]   # noqa: E731
    mixed = [["G", "dsrc1", "G", "dsrc0"], b(3), b(4), b(4), b(4), b(4), b(3), b(2)]
    groups = [("mixed", 1), ("dsrc5", 1), ("dsrc6", 2), ("dsrc7", 4), ("dsrcf", (DC["fixed"] - 4 * f0) // 32)]
    nrow = sum(n for _, n in groups)
    c = (nrow + 1) / 2.0                                    # centre of rows 1..nrow
    order = sorted(range(1, nrow + 1), key=lambda r: (abs(r - c), -r))
    rowmap, k = {}, 0
    for g, n in groups:
        for _ in range(n):
            rowmap[order[k]] = g
            k += 1
    rows = [row0] + [mixed if rowmap[r] == "mixed" else [["G", rowmap[r], "G", rowmap[r], "G"]] * 8
                     for r in range(1, nrow + 1)]
    GROUP[0] = "dac_units"
    dac = unit_array(L, XDAC, YDAC, rows, UNIT)
    GROUP[0] = None
    r0, r1 = dac["rows"][0], dac["rows"][1]
    for k, row in enumerate(dac["rows"]):
        pdrop("VGND", "L", row["gnd_y"], XDAC)
        if k > 0:
            m2h(XVBN, XDAC, row["gate_y"])
            L.via2(XVBN, row["gate_y"])
    pv = {n_: (a_, b_) for n_, a_, b_ in r0["pieces"] if n_ == "vbr"}
    assert pv["vbr"][0] + 0.5 < x_vbr < pv["vbr"][1] - 0.5, (pv, x_vbr)
    assert r0["d"]["vbr"][0] < x_vbr < r0["d"]["vbr"][1]
    L.via2(x_vbr, r0["dy"]["vbr"])                          # MND: gate = drain = vbr
    L.via2(x_vbr, r0["gate_y"])
    vbn_pc = [(a_, b_) for n_, a_, b_ in r0["pieces"] if n_ == "vbn"]
    m2h(XVBN, vbn_pc[0][0], r0["gate_y"])                   # left vbn piece -> vbn trunk
    L.via2(XVBN, r0["gate_y"])
    xj = vbn_pc[1][1] - 1.0                                 # right vbn piece -> row 1 gate line
    L.via2(xj, r0["gate_y"])
    L.via2(xj, r1["gate_y"])
    m3(xj, r0["gate_y"], r1["gate_y"])
    LANE = {"dsrcf": 16.4, "dsrc7": 17.6, "dsrc6": 18.8, "dsrc5": 20.0}
    lane_rows = {n: [r for r in dac["rows"] if n in r["d"]] for n in LANE}
    for n, xl_ in LANE.items():
        for r in lane_rows[n]:
            m2h(xl_, r["d"][n][0], r["dy"][n])
            L.via2(xl_, r["dy"][n])
    mrow = next(r for r in dac["rows"] if "dsrc4" in r["d"])
    RISER = {n: mrow["d"][n][0] for n in ("dsrc4", "dsrc3", "dsrc2", "dsrc1", "dsrc0")}
    order = ["f", 7, 6, 5, 4, 3, 2, 1, 0]
    for lvl, k in enumerate(order):
        yl = 282.6 + 0.7 * lvl
        n = f"dsrc{k}"
        if n in LANE:
            xr_ = LANE[n]
            m3(xr_, min(r["dy"][n] for r in lane_rows[n]), yl)
        else:
            xr_ = RISER[n]
            L.via2(xr_, mrow["dy"][n])
            m3(xr_, mrow["dy"][n], yl)
        L.via2(xr_, yl)
        xs_ = sw[k]["d_x"] if k != "f" else fs["d_x"]
        m2h(xr_, xs_, yl)
        L.via2(xs_, yl)
        L.via2(xs_, YS - 2.4)
        m3(xs_, yl, YS - 2.4)
    top = dac["rows"][-1]
    return dict(sw=sw, fs=fs, x_vbr=x_vbr, ybot=dac["ybot"], vbn_top=top["gate_y"],
                vbn_bot=r0["gate_y"], rowmap=rowmap)


# ============================================================================ block: bias
def bias_block(RX0, RY0, XMR, YMR, RP):
    """Horizontal ppolyf_u_1k resistors (CFG res_unit) at pitch RP, top to bottom R0 .. R(n-1):
    RB chain (n_rbias: VDPWR at R0 left .. vbn at the left head of its last resistor), RVT
    (vcm_div[0]: VDPWR at its first left head .. vcm at its last left head), RVB (vcm_div[1]:
    vcm .. VGND).  Successive resistors of a chain are linked on alternating sides (metal1).
    MREF: ref_units-unit diode on vbn."""
    RU, BI = CFG["res_unit"], CFG["bias"]
    nb, (nt, nv) = BI["n_rbias"], CFG["vcm_div"]
    n = nb + nt + nv
    assert nb % 2 == 0 and nt % 2 == 0, "vbn and vcm must end on a left head"
    heads = {}
    for i in range(n):
        heads[i] = hires_h(L, RX0, RY0 + RP * (n - 1 - i), RU["w"], RU["l"])

    def link(i, j, side):                    # side 0 = left head, 1 = right head
        a, c = heads[i][side], heads[j][side]
        L.r("metal1", a[0] - 0.15, min(a[1], c[1]), a[0] + 0.15, max(a[1], c[1]))

    for a0, cnt in ((0, nb), (nb, nt + nv)):  # RB; RVT + RVB (one chain through vcm)
        for k in range(cnt - 1):
            link(a0 + k, a0 + k + 1, 1 - k % 2)
    for i in (0, nb):                        # VDPWR
        x, y = heads[i][0]
        L.via1(x, y)
        pdrop("VDPWR", "L", y, x)
    xg, yg = heads[n - 1][(nt + nv) % 2]     # VGND end of RVB
    L.via1(xg, yg)
    if (nt + nv) % 2:                        # right head: metal3 up to y = 6 (stripes start at y = 5)
        L.via2(xg, yg)
        m3(xg, yg, 6.0)
        L.via2(xg, 6.0)
        pdrop("VGND", "L", 6.0, xg)
    else:                                    # left head: metal2 left, metal3 up to y = 6
        xq = xg - 2.0
        m2h(xg, xq, yg)
        L.via2(xq, yg)
        m3(xq, yg, 6.0)
        L.via2(xq, 6.0)
        pdrop("VGND", "L", 6.0, xq)
    x, y = heads[nb - 1][0]                  # vbn
    L.via1(x, y)
    m2h(x, XVBN, y)
    L.r("metal2", XVBN - 0.2, y - 0.4, XVBN + 0.2, y + 0.2)     # joins the MREF drain line
    # vcm: RVT/RVB left link -> metal3 down below the resistors -> metal2 to the core trunk
    x7, y7 = heads[nb + nt - 1][0]
    y78 = y7 - 0.2                           # on the RVT-RVB link, clear of the MREF ground strip
    yv = RY0 - 0.4
    L.via1(x7, y78)
    L.via2(x7, y78)
    m3(x7, yv, y78)
    L.via2(x7, yv)
    GROUP[0] = "mref"
    mref = unit_array(L, XMR, YMR, unit_rows(BI["ref_units"], "vbn", 3), UNIT)
    GROUP[0] = None
    for row in mref["rows"]:
        pdrop("VGND", "L", row["gnd_y"], XMR)
        m2h(XVBN, row["d"]["vbn"][0], row["d_y"])
        L.via2(XVBN, row["d_y"])
        m2h(XVBN, XMR, row["gate_y"])
        L.via2(XVBN, row["gate_y"])
    return dict(vcm=(x7, yv), vbn_bot=min(r["d_y"] for r in mref["rows"]) - 0.2, top=mref["ytop"])


# ============================================================================ block: buffers
def buffers_block(YBUF, xs, x_vbias):
    o = CFG["otas"]["ota_buf"]
    PB = dict(pw=o["pw"], pl=o["pl"], lw=o["lw"], ll=o["ll"], tw=o["tw"], tnf=o["tail"], tl=o["tl"], dummies=True)
    buf = {}
    for k, (net_pin, x0) in enumerate(zip(("ua[0]", "ua[1]", "ua[2]"), xs)):
        xp = PIN_X[net_pin]
        xin = x0 - 4.0
        P = ota(L, x0, YBUF, dict(PB, name=f"XB{k}"), UNIT, xl=(xin, x_vbias), xr=(xp, xp))
        buf[k] = (P, xin, xp)
        L.via2(xp, P["inn_y"])
        L.via2(xp, P["out_y"])
        m3(xp, 3.0, max(P["inn_y"], P["out_y"]))
        L.via3(xp, 3.0)
        L.r("metal4", xp - 1.5, 0.0, xp + 1.5, 3.4)
        L.via2(xin, P["inp_y"])
    Pb = buf[0][0]
    m2h(208.0, 336.0, Pb["vdd_y"])
    pdrop("VDPWR", "D", Pb["vdd_y"], 320.0)
    m2h(208.0, 336.0, Pb["gnd_y"])
    pdrop("VGND", "D", Pb["gnd_y"], 320.0)
    # double guard ring: inner p+ substrate ring (VGND), outer n-well ring (VDPWR)
    BR_P = (204.6, 9.4, 329.4, 57.4)
    BR_N = (202.0, 6.8, 332.0, 60.0)
    ring("p", *BR_P)
    ring("n", *BR_N)
    for y in (25.0, 40.0):
        y = free_y(SX[("VGND", "D")], y)
        L.via1(BR_P[2] - 0.3, y)
        pdrop("VGND", "D", y, BR_P[2] - 0.3)
    for y in (33.0, 48.0):
        y = free_y(SX[("VDPWR", "D")], y)
        L.via1(BR_N[2] - 0.3, y)
        pdrop("VDPWR", "D", y, BR_N[2] - 0.3)
    return dict(buf=buf, vbias_y=Pb["vbias_y"])


# ============================================================================ block: cap_array
CAP_ROW_MAX = 15                     # fingers per capacitor row
CAPROWS = []                         # (net, fingers) per row, bottom to top: C2, C1, CL, CVCM
for _cn in ("C2", "C1", "CL", "CVCM"):
    _net, _n = CFG["caps"][_cn]
    CAPROWS += [(_net, CAP_ROW_MAX)] * (_n // CAP_ROW_MAX) + ([(_net, _n % CAP_ROW_MAX)] if _n % CAP_ROW_MAX else [])
CAP_PITCH = 13.2


def cap_array(x1, y0):
    """MOS capacitors (nfet W10/L10 fingers), rows right-aligned at x1 so the free area of the
    short rows is on the left.  Gate branches run right to the TR trunks; the ground strips go to
    the cap ground trunk XCG and from there to the analog VGND stripe only."""
    gys, gnds = [], []
    y = y0
    cu = CFG["cap_unit"]
    for net, nf in CAPROWS:
        width = 2 * 0.44 + nf * cu["l"] + (nf - 1) * 0.52 + 1.4      # tap + diffusion
        c = cap_row(L, x1 - width, y, nf, TRK["TR"][net], XCG, cu)
        tr_tap("TR", net, c["gate_y"][0])
        gys.append(c["gate_y"][0])
        gnds.append(c["gnd_y"])
        L.via2(XCG, c["gnd_y"])
        y += CAP_PITCH
    return dict(gate_ys=gys, gnd_ys=gnds, top=y - CAP_PITCH + 10.7)


# ============================================================================ OTA stacks
def ota_stack(x0, y0, otas, chan_l, chan_r, pset, pside, avoid_left=()):
    """5T OTAs stacked upward from (x0, y0).  Left branches (inp, vbias) go to channel chan_l,
    right branches (inn, out) to chan_r; power rails go to stripe set pset on side pside."""
    yo = y0
    out = []
    for name, p, ninp, ninn, nout, nvb in otas:
        xl = (TRK[chan_l][ninp], TRK[chan_l][nvb])
        xr = (TRK[chan_r][ninn], TRK[chan_r][nout])
        while True:
            n0 = len(DEVICES)
            Pd = ota(Lay(), x0, yo, p, UNIT, xl=xl, xr=xr)
            del DEVICES[n0:]                 # trial placement: not a device of the layout
            if clear([Pd["inp_y"], Pd["vbias_y"]], avoid_left):
                break
            yo += 0.1
        P = ota(L, x0, yo, p, UNIT, xl=xl, xr=xr)
        tr_tap(chan_l, ninp, P["inp_y"])
        tr_tap(chan_l, nvb, P["vbias_y"])
        tr_tap(chan_r, ninn, P["inn_y"])
        tr_tap(chan_r, nout, P["out_y"])
        xf = P["x1"] if pside == "r" else P["x0"]
        pdrop("VDPWR", pset, P["vdd_y"], xf)
        for gy_ in P["gnd_ys"]:
            pdrop("VGND", pset, gy_, xf)
        out.append((name, P))
        yo = P["y1"] + 1.6
    return dict(otas=out, top=yo)


def stack_spec(insts):
    """(name, layout params, inp, inn, out, bias) per core instance, nets from CFG core."""
    return [(n, ota_p(n), *CFG["core"][n][1:]) for n in insts]


def gyrator(x0, y0, avoid):
    return ota_stack(x0, y0, stack_spec(["XGL", "XGA"]), "TR", "TMa", "A", "r", avoid)


def r_pair(x0, y0):
    return ota_stack(x0, y0, stack_spec(["XR2", "XR1"]), "TMb", "TRR", "A2", "r")


def chua_diode(x0, y0):
    return ota_stack(x0, y0, stack_spec(["XDB", "XDA"]), "TMb", "TRR", "A2", "r")


# ============================================================================ block: reset_clamps
def reset_clamps(XO, y0, avoid):
    """Transmission gates v1, v2, vl -> vcm (NMOS gate rst, PMOS gate rstb) and the rstb inverter.
    Source/drain branches and the rst gate branch go left to the TR trunks; power to stripes A."""
    YCL = y0 + 4.0
    while not clear([YCL - 0.6, YCL - 1.3, YCL - 2.0, YCL - 2.7, YCL + 1.5], avoid):
        YCL += 0.1
    K = CFG["clamp"]
    cl1 = mos(L, "n", XO, YCL, K["nw"], K["l"], 2, ["v1", "vcm", "v2"], col_ext=3.0)
    cl2 = mos(L, "n", cl1.xend + 2.0, YCL, K["nw"], K["l"], 1, ["vl", "vcm"], col_ext=3.0)
    pl1 = mos(L, "p", cl2.xend + 3.5, YCL, K["pw"], K["l"], 2, ["v1", "vcm", "v2"], col_ext=3.0, nwell=False)
    pl2 = mos(L, "p", pl1.xend + 2.0, YCL, K["pw"], K["l"], 1, ["vl", "vcm"], col_ext=3.0, nwell=False)
    xnt = pl2.xend + 0.8
    L.r("nwell", pl1.bbox[0] - 0.43, YCL - 0.43, xnt + 0.6 + 0.43, pl1.bbox[3] + 0.1)
    tap(L, "n", xnt, YCL, xnt + 0.6, YCL + 2.0)
    L.r("metal1", xnt + 0.1, YCL - 4.3, xnt + 0.5, YCL + 0.3)
    L.via1(xnt + 0.3, YCL - 4.1)
    pdrop("VDPWR", "A", YCL - 4.1, xnt + 0.3)
    lv = {"v1": YCL - 0.6, "vcm": YCL - 1.3, "v2": YCL - 2.0, "vl": YCL - 2.7}
    for d in (cl1, cl2, pl1, pl2):
        for x, t in d.cols:
            L.via1(x, lv[t])
            m2h(TRK["TR"][t], x, lv[t])
    for t in lv:
        tr_tap("TR", t, lv[t])
    gy1 = cl1.gates[0][2]
    L.r("metal1", cl1.gates[0][1] - 0.1, gy1 - 0.15, cl2.gates[0][0] + 0.1, gy1 + 0.15)
    gx_, gy_ = gate_via(L, cl1, 0, "l")
    gyp1 = pl1.gates[0][2]
    L.r("metal1", pl1.gates[0][1] - 0.1, gyp1 - 0.15, pl2.gates[0][0] + 0.1, gyp1 + 0.15)
    pgx, pgy = gate_via(L, pl2, 0, "r")
    xci = xnt + 8.0
    YI = YCL + 9.0
    ri = inverter(L, xci, YI, K["inw"], K["ipw"], LOGIC["l"])
    m2h(xci - 4.4, xci + 4.2, YI - 3.5)
    pdrop("VDPWR", "A", YI - 3.5, xci + 4.2)
    m2h(xci - 4.4, xci + 4.2, YI - 2.7)
    pdrop("VGND", "A", YI - 2.7, xci + 4.2)
    tap(L, "p", xci - 4.4, YI - 4.6, xci + 4.2, YI - 4.1)
    m2h(TRK["TR"]["rst"], xci, gy_)
    tr_tap("TR", "rst", gy_)
    L.via2(xci, gy_)
    m3(xci, gy_, ri["in_ytop"])
    xo_ = ri["out_x"]
    L.via2(xo_, ri["out_y"])
    L.via2(xo_, pgy)
    m3(xo_, pgy, ri["out_y"])
    m2h(pgx, xo_, pgy)
    tap(L, "p", XO - 2.0, YCL, XO - 1.4, YCL + 1.0)
    L.r("metal1", XO - 1.9, YCL - 3.4, XO - 1.5, YCL + 0.3)
    L.via1(XO - 1.7, YCL - 3.4)
    pdrop("VGND", "A", YCL - 3.4, XO - 1.7)
    return dict(top=YI + 2.5)


# ============================================================================ block: limiter
def limiter_block(XN, XP, Y0):
    """V2 current limiter lim_<name> of CFG lims (see gen_netlist.limiter), in the upper-left pocket.
    Left part (NMOS): sink array MT/MS1/MS2 (unit devices, slots of 2, rows point-symmetric about
    the array centre), MQ2O rows with MR1/MR1O and MQ2 in the centre row.  Right part: sense pair
    M1/M2, PMOS mirror MP1 MP0 | MP2 MPB, MQ1O rows with MR2/MR2O and MQ1 in the centre row.
    Internal nets run on metal3 lanes in the channel between the two parts; v2, vcm and vbn come
    from the TR trunks on metal2 buses above the block; power from the analog stripes A."""
    (name, p), = CFG["lims"].items()
    N, d, g = p["N"], p["d"], p["gain"]
    nm, pm = p.get("nm", [1.0, 4.0]), p.get("pm", [2.0, 4.0])
    pmm = p.get("pmm", pm)
    assert p["node"] == "v2" and p.get("bal") and (N, d) == (10, 2) and g % 4 == 0
    # channel lanes (metal3, pitch 0.8): the left part serves the NMOS part, the right part the
    # right part; a net used on both sides has one lane in each part, joined above the block
    shared = ["t", "n1", "n2", "k2", "p1", "v2"]
    XLN = {n_: XN + 80.2 + k * 0.8 for k, n_ in enumerate(shared)}
    XL = {n_: XN + 85.0 + k * 0.8 for k, n_ in enumerate(shared + ["a", "b", "vcm"])}
    assert max(XL.values()) < XP - 1.0
    LG, LVB = XN - 3.0, XN - 1.6                    # left lanes: VGND, vbn
    XV2R, XVDDR, XGR = 174.6, 175.6, 176.6          # right lanes: v2, VDPWR, VGND
    YVDD, YGND, YVBN, YVCM, YV2 = 225.8, 224.6, 223.4, 222.2, 221.0
    taps = {}                                        # lane -> list of y

    def lt(net, x, y):
        L.via2(x, y)
        taps.setdefault(x, []).append(y)

    def jumper(x, ya, yb):
        L.via2(x, ya)
        L.via2(x, yb)
        m3(x, ya, yb)
    ch = []                                          # metal2 shapes in the channel: (y, xa, xb, net)
    # ---- sinks: MT (t, 2N), MS1 (n1, N+d), MS2 (n2, N-d); 2 units per slot, 5 x 4 slots
    pat = [["t", "n2", "t", "n1"], ["n1", "t", "n2", "t"], ["t", "n1", "n1", "t"]]
    pat = pat + [r[::-1] for r in pat[1::-1]]
    GROUP[0] = "lim_sinks"
    S = unit_array(L, XN, Y0, [[["G", n_, "G"] for n_ in r] for r in pat], UNIT, slot=2,
                   ext={n_: XLN[n_] for n_ in ("t", "n1", "n2")})
    GROUP[0] = None
    for r in S["rows"]:
        m2h(LG, XN, r["gnd_y"]); lt("VGND", LG, r["gnd_y"])
        m2h(LVB, XN, r["gate_y"]); lt("vbn", LVB, r["gate_y"])
        for n_, y_ in r["dy"].items():
            lt(n_, XLN[n_], y_); ch.append((y_, S["x1"], XLN[n_], n_))
    # ---- MQ2 block (NMOS nm): MQ2O rows (g/4 fingers, drain v2, gate k2), centre row MR1|MR1O, MQ2
    g4 = g // 4
    ro = [dict(tags=["G" if k % 2 == 0 else "v2" for k in range(g4 + 1)], gates=["k2"] * g4)]
    w_isl = 2 * 0.44 + g4 * nm[1] + (g4 - 1) * 0.52
    first = 0.6 + 0.3 + nm[1] + 0.1
    rd = [dict(tags=["n1", "G", "p1"], gates=["n1", "n1"]),
          dict(tags=["k2", "G"], gates=["k2"], x=first + w_isl / 2 - (0.88 + nm[1]) / 2)]
    y2 = S["ytop"] + 1.5 + 2.7
    eo, go = {"v2": XLN["v2"]}, {"k2": XLN["k2"]}
    GROUP[0] = "lim_mq2"
    Q2 = dev_rows(L, "n", XN, y2, dict(w=nm[0], l=nm[1]), [ro, ro, rd, ro, ro],
                  ext=[eo, eo, {"n1": XLN["n1"], "p1": XLN["p1"], "k2": XLN["k2"]}, eo, eo],
                  gate_ext=[go, go, None, go, go])
    GROUP[0] = None
    for k, r in enumerate(Q2["rows"]):
        m2h(LG, XN, r["gnd_y"]); lt("VGND", LG, r["gnd_y"])
        for n_, y_ in r["dy"].items():
            lt(n_, XLN[n_], y_); ch.append((y_, Q2["x1"], XLN[n_], n_))
        if k == 2:
            pc = {n_: (a_, b_) for n_, a_, b_ in r["pieces"]}
            jumper(pc["n1"][0] + 0.5, r["gate_y"], r["dy"]["n1"])     # MR1 diode
            jumper(pc["k2"][0] + 1.0, r["gate_y"], r["dy"]["k2"])     # MQ2 diode
        else:
            lt("k2", XLN["k2"], r["gate_y"]); ch.append((r["gate_y"], Q2["x1"], XLN["k2"], "k2"))
    # ---- sense pair M1 (a, gate vcm) | M2 (b, gate v2), shared source t
    GROUP[0] = "lim_pair"
    PP = dev_rows(L, "n", XP, Y0 + 1.2, dict(w=p["pw"], l=p["pl"]),
                  [[dict(tags=["a", "t", "b"], gates=["vcm", "v2"])]],
                  ext=[{n_: XL[n_] for n_ in ("a", "t", "b")}], gate_ext=[{"vcm": XL["vcm"], "v2": XV2R}])
    GROUP[0] = None
    r = PP["rows"][0]
    m2h(PP["x1"], XGR, r["gnd_y"]); lt("VGND", XGR, r["gnd_y"])
    for n_, y_ in r["dy"].items():
        lt(n_, XL[n_], y_); ch.append((y_, XL[n_], XP, n_))
    lt("vcm", XL["vcm"], r["gate_y"]); ch.append((r["gate_y"], XL["vcm"], XP, "vcm"))
    lt("v2", XV2R, r["gate_y"])
    # ---- PMOS mirror (pmm), 2 x 2 common centroid: row 1 [MP1 (n1) | MP0 (a, diode)],
    #      row 2 [MPB (b, diode) | MP2 (n2)]: MP1 + MP2 and MP0 + MPB share one centroid
    GROUP[0] = "lim_pmirror"
    PM = dev_rows(L, "p", XP, PP["ytop"] + 1.5 + 2.7, dict(w=pmm[0], l=pmm[1]),
                  [[dict(tags=["n1", "G", "a"], gates=["a", "a"])], [dict(tags=["b", "G", "n2"], gates=["b", "a"])]],
                  ext=[{"n1": XL["n1"]}, {"n2": XL["n2"], "b": XL["b"]}], gate_ext=[{"a": XL["a"]}, {"b": XL["b"]}])
    GROUP[0] = None
    for k, r in enumerate(PM["rows"]):
        m2h(PM["x1"], XVDDR, r["gnd_y"]); lt("VDPWR", XVDDR, r["gnd_y"])
        for n_ in (("n1",) if k == 0 else ("n2", "b")):
            lt(n_, XL[n_], r["dy"][n_]); ch.append((r["dy"][n_], XL[n_], XP, n_))
    r = PM["rows"][0]
    lt("a", XL["a"], r["gate_y"]); ch.append((r["gate_y"], XL["a"], XP, "a"))
    xa_ = max(x for x, t in r["cols"] if t == "a")
    jumper(xa_, r["gate_y"], r["dy"]["a"])                            # MP0 diode
    r = PM["rows"][1]                                                 # MP2 gate (a): piece right
    lt("b", XL["b"], r["gate_y"]); ch.append((r["gate_y"], XL["b"], XP, "b"))
    pa = next((a_, b_) for n_, a_, b_ in r["pieces"] if n_ == "a")
    xa2 = max(x for x, t in r["cols"] if t == "n2")
    L.r("metal2", pa[0] - 0.2, r["gate_y"] - 0.2, xa2 + 1.6, r["gate_y"] + 0.2)
    jumper(xa2 + 1.4, r["gate_y"], PM["rows"][0]["gate_y"])          # MP2 gate -> row 1 gate (a)
    xb_ = min(x for x, t in r["cols"] if t == "b")                    # MPB diode: b column -> b piece
    pb = next((a_, b_) for n_, a_, b_ in r["pieces"] if n_ == "b")
    L.r("metal2", xb_ - 0.2, r["gate_y"] - 0.2, pb[0] + 0.2, r["gate_y"] + 0.2)
    jumper(xb_, r["gate_y"], r["dy"]["b"])
    # ---- MQ1 block (PMOS pm): MQ1O rows (drain v2, gate p1), centre row MR2|MR2O, MQ1
    ro = [dict(tags=["G" if k % 2 == 0 else "v2" for k in range(g4 + 1)], gates=["p1"] * g4)]
    w_isl = 2 * 0.44 + g4 * pm[1] + (g4 - 1) * 0.52
    first = 0.6 + 0.3 + pm[1] + 0.1
    rd = [dict(tags=["n2", "G", "k2"], gates=["n2", "n2"]),
          dict(tags=["p1", "G"], gates=["p1"], x=first + w_isl / 2 - (0.88 + pm[1]) / 2)]
    eo, go = {"v2": XL["v2"]}, {"p1": XL["p1"]}
    GROUP[0] = "lim_mq1"
    Q1 = dev_rows(L, "p", XP, PM["ytop"] + 3.1, dict(w=pm[0], l=pm[1]), [ro, ro, rd, ro, ro],
                  ext=[eo, eo, {"n2": XL["n2"], "k2": XL["k2"], "p1": XL["p1"]}, eo, eo],
                  gate_ext=[go, go, None, go, go])
    GROUP[0] = None
    for k, r in enumerate(Q1["rows"]):
        m2h(Q1["x1"], XVDDR, r["gnd_y"]); lt("VDPWR", XVDDR, r["gnd_y"])
        for n_, y_ in r["dy"].items():
            lt(n_, XL[n_], y_); ch.append((y_, XL[n_], XP, n_))
        if k == 2:
            pc = {n_: (a_, b_) for n_, a_, b_ in r["pieces"]}
            for n_ in ("n2", "p1"):                                   # MR2 and MQ1 diodes
                xc_ = min(x for x, t in r["cols"] if t == n_)
                L.r("metal2", xc_ - 0.2, r["gate_y"] - 0.2, pc[n_][0] + 0.2, r["gate_y"] + 0.2)
                jumper(xc_, r["gate_y"], r["dy"][n_])
        else:
            lt("p1", XL["p1"], r["gate_y"]); ch.append((r["gate_y"], XL["p1"], XP, "p1"))
    top = max(S["ytop"], Q2["ytop"], Q1["ytop"])
    assert top < YV2 - 1.0, top
    assert Q1["x1"] < XV2R - 1.0 and PM["x1"] < XV2R - 1.0 and PP["x1"] < XV2R - 1.0
    # no two metal2 shapes of different nets overlap in the channel
    for i_, (ya, a0, a1, na) in enumerate(ch):
        for yb, b0, b1, nb in ch[i_ + 1:]:
            if na != nb and abs(ya - yb) < 0.69:
                assert max(min(a0, a1), min(b0, b1)) > min(max(a0, a1), max(b0, b1)) + 0.7, (na, nb, ya, yb)
    # ---- buses above the block (metal2) and power
    pdrop("VDPWR", "A", YVDD, XVDDR); lt("VDPWR", XVDDR, YVDD)
    pdrop("VGND", "A", YGND, LG); lt("VGND", LG, YGND); lt("VGND", XGR, YGND)
    m2h(LVB, TRK["TR"]["vbn"], YVBN); lt("vbn", LVB, YVBN); tr_tap("TR", "vbn", YVBN)
    m2h(XL["vcm"], TRK["TR"]["vcm"], YVCM); lt("vcm", XL["vcm"], YVCM); tr_tap("TR", "vcm", YVCM)
    m2h(XL["v2"], TRK["TR"]["v2"], YV2); lt("v2", XL["v2"], YV2); lt("v2", XV2R, YV2); tr_tap("TR", "v2", YV2)
    for k, n_ in enumerate(shared):                  # join the two lanes of each shared net, in the
        yj = Y0 - 3.2 - 1.0 * k                      # channel below the block (above the cap rows)
        assert yj > 151.0
        m2h(XLN[n_], XL[n_], yj); lt(n_, XLN[n_], yj); lt(n_, XL[n_], yj)
    for x, ys in taps.items():
        if len(ys) > 1:
            m3(x, min(ys), max(ys))
    return dict(top=top)


# ============================================================================ placement
fp = FLOORPLAN
with block("digital_row"):
    inv = digital_row(fp["digital_row"]["y"])
with block("dac"):
    D = dac_block(fp["dac"]["x"], fp["dac"]["y"], fp["dac"]["ys"], fp["dac"]["x_mpd"], inv)
with block("bias"):
    B = bias_block(fp["bias"]["rx"], fp["bias"]["ry"], fp["bias"]["mref_x"], fp["bias"]["mref_y"], fp["bias"]["rp"])
with block("buffers"):
    U = buffers_block(fp["buffers"]["y"], fp["buffers"]["x"], TRK["TR"]["vbn"])
tr_tap("TR", "vbn", U["vbias_y"])
with block("cap_array"):
    C = cap_array(fp["cap_array"]["x1"], fp["cap_array"]["y"])
with block("gyrator"):
    G = gyrator(fp["gyrator"]["x"], fp["gyrator"]["y"], C["gate_ys"])
with block("reset_clamps"):
    R = reset_clamps(fp["reset_clamps"]["x"], G["top"], C["gate_ys"])
with block("r_pair"):
    RP = r_pair(fp["r_pair"]["x"], fp["r_pair"]["y"])
with block("chua_diode"):
    CD = chua_diode(fp["chua_diode"]["x"], RP["top"])
if CFG["lims"]:
    with block("limiter"):
        LM = limiter_block(fp["limiter"]["xn"], fp["limiter"]["xp"], fp["limiter"]["y"])

# ============================================================================ core router
with block("core_routing"):
    # cap ground trunk -> analog VGND stripe (bottom of the right part of the core)
    YCG = 63.6
    xg = SX[("VGND", "A")]
    L.r("metal3", XCG - 0.5, min(C["gnd_ys"]) - 0.2, XCG + 0.5, max(C["gnd_ys"]) + 0.2)
    L.r("metal2", XCG - 0.5, YCG - 0.5, xg + 0.9, YCG + 0.5)
    L.via2(XCG, YCG)
    for dx in (-0.5, 0.5):
        L.via2(xg + dx, YCG)
        L.via3(xg + dx, YCG)
    # bridges below the OTA columns join the channels
    YBR = {"vbn": 65.0, "v1": 66.0, "v2": 67.0, "vl": 68.0, "vcm": 69.0}
    for n, yb_ in YBR.items():
        chans = [c for c in TRK if n in TRK[c]]
        xs_ = [TRK[c][n] for c in chans]
        m2h(min(xs_), max(xs_), yb_)
        for c in chans:
            tr_tap(c, n, yb_)
    # buffer inputs rise into the core and land on the bridges
    for k, n in ((0, "v1"), (1, "v2"), (2, "vl")):
        P_, xin, _ = U["buf"][k]
        m3(xin, P_["inp_y"], YBR[n])
        L.via2(xin, YBR[n])
    # vbn: trunk x = 14 -> TR vbn below the core ring; ua[3] from TR vbn
    YVB = 24.6
    m2h(XVBN, TRK["TR"]["vbn"], YVB)
    L.via2(XVBN, YVB)
    tr_tap("TR", "vbn", YVB)
    m3(XVBN, B["vbn_bot"], D["vbn_top"])
    xp3 = PIN_X["ua[3]"]
    L.r("metal4", xp3 - 1.5, 0.0, xp3 + 1.5, 5.4)
    L.via3(xp3, 5.0)
    L.via2(xp3, 5.0)
    m2h(TRK["TR"]["vbn"], xp3, 5.0)
    tr_tap("TR", "vbn", 5.0)
    # vcm from the divider
    xv, yv = B["vcm"]
    m2h(xv, TRK["TR"]["vcm"], yv)
    tr_tap("TR", "vcm", yv)
    # rst and vbr from the top, between the core ring and the DAC
    YVBR, YRST = 229.0, 230.2
    xrs = inv["rst"]["out_x"]
    L.via2(xrs, inv["rst"]["out_y"])
    m3(xrs, YRST, inv["rst"]["out_y"])
    L.via2(xrs, YRST)
    m2h(TRK["TR"]["rst"], xrs, YRST)
    tr_tap("TR", "rst", YRST)
    m3(D["x_vbr"], YVBR, fp["dac"]["ys"] - 2.4)
    L.via2(D["x_vbr"], YVBR)
    m2h(D["x_vbr"], TRK["TMb"]["vbr"], YVBR)
    tr_tap("TMb", "vbr", YVBR)
    for c in TRK:
        for n, (y0_, y1_) in span[c].items():
            if y0_ < y1_:
                m3(TRK[c][n], y0_, y1_)

# --- p+ guard ring around the analog core, tied to the analog VGND stripe where it crosses
with block("core_ring"):
    for i in range(len(CORE_RING)):
        (xa, ya), (xb, yb) = CORE_RING[i], CORE_RING[(i + 1) % len(CORE_RING)]
        if ya == yb:
            tap(L, "p", min(xa, xb), ya - 0.6, max(xa, xb) + 0.6, ya)
        else:
            tap(L, "p", xa, min(ya, yb) - 0.6, xa + 0.6, max(ya, yb))
    for yy in (62.0 - 0.3, 228.0 - 0.3):
        for dx in (-0.5, 0.5):
            L.via1(xg + dx, yy)
        pdrop("VGND", "A", yy, xg)
y_core_top = max(C["top"], R["top"], CD["top"])
assert y_core_top < 228.0 - 2.0, y_core_top

# ============================================================================ net labels
def nlabel(net, layer, x, y):
    L.label(net, layer, x - 0.1, y - 0.1, x + 0.1, y + 0.1)


for n in TRK["TR"]:
    nlabel(n, "metal3", TRK["TR"][n], span["TR"][n][1] - 0.5)
nlabel("vbr", "metal3", TRK["TMb"]["vbr"], span["TMb"]["vbr"][1] - 0.5)
nlabel("idac", "metal2", 240.0, fp["dac"]["ys"] - 0.8)
for i in range(8):
    nlabel(f"bn{i}", "metal3", inv[i]["out_x"], 300.0)
    nlabel(f"dsrc{i}", "metal3", D["sw"][i]["d_x"], 290.0)
nlabel("dsrcf", "metal2", 100.0, 282.6)

print(f"core: caps top {C['top']:.1f}, column 1 top {R['top']:.1f}, column 2 top {CD['top']:.1f}")

# ============================================================================ output
outdir = ARGS.outdir
os.makedirs(outdir, exist_ok=True)
json.dump(dict(die=[0, 0, W, H], core_ring=CORE_RING, blocks=BLOCKS, floorplan=FLOORPLAN, trunks=TRK),
          open(os.path.join(outdir, "blocks.json"), "w"), indent=1)
json.dump(dict(cfg=CFG, devices=DEVICES, dac_rows=D["rowmap"]), open(os.path.join(outdir, "devices.json"), "w"))
tcl = [f"def read {os.path.abspath(outdir)}/tt_analog_1x2.def",
       f"cellname rename tt_um_template {TOP}", f"load {TOP}"]
body = L.tcl(TOP)
tcl.append("\n".join(body.splitlines()[1:]))
open(os.path.join(outdir, "draw.tcl"), "w").write("\n".join(tcl) + "\n")
print("wrote", os.path.join(outdir, "draw.tcl"), "rects:", len(L.base) + len(L.cuts))
