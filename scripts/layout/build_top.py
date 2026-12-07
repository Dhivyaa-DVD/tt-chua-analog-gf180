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

Floorplan (um, tile 346.64 x 325.36):
  y 299-318  digital row;  y 286-300 DAC switches + MPD/MPO;  y 282-289 dsrc channel
  y 232-282  DAC unit array (13 rows of 8 slots, the bottom row holds MND)
  y 229-231  vbr and rst from the top into the core
  core       p+ guard ring, polygon (7.5,26)-(200,26)-(200,62)-(334,62)-(334,228)-(7.5,228):
             cap array (right-aligned at x = 175, y 30-160), trunk channel TR (x 177-194),
             OTA column 1 (x 213-252), analog stripes (x 255-261), channels TMa/TMb (x 264-278),
             OTA column 2 (x 279-318), channel TRR (x 320-325), analog stripes (x 327-332).
             Free for later blocks: top left (x 8-175, y 162-227), the ragged left edge of the
             short cap rows, and the pockets above the OTA columns.
  y   1-25   bias block (x 8-167);  buffers with rings at x 202-332, y 7-60
Power (metal4, 2 um wide, y 5-320.36):
  x 1/4       VDPWR/VGND: tie cells, DAC sources, MND, bias resistors, MREF
  x 255/258.6 VDPWR/VGND, analog: caps, OTA column 1, clamps, rstb inverter, core guard ring
  x 326.6/329.8 VDPWR/VGND, analog: OTA column 2
  x 338/342   VDPWR/VGND: digital drivers, DAC switches, PMOS mirror, output buffers and rings
"""
import argparse
import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
from lay import Lay, mos, tap, hires_h, PAD  # noqa: E402
from blocks import (ota, cap_row, inverter, tie, switch_pair, fixed_switch,  # noqa: E402
                    gate_via, unit_array, unit_rows)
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
    return dict(pw=o["pw"], pl=o["pl"], lw=o["lw"], ll=o["ll"], units=o["tail"])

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
    "bias": dict(rx=9.0, ry=3.0, mref_x=56.0, mref_y=10.0),
    "buffers": dict(y=12.0, x=(300.0, 256.0, 212.0)),
    "cap_array": dict(x1=175.0, y=33.5),
    "gyrator": dict(x=214.0, y=71.0),
    "reset_clamps": dict(x=214.0),           # y: on top of the gyrator
    "r_pair": dict(x=280.0, y=71.0),
    "chua_diode": dict(x=280.0),             # y: on top of the R pair
}
CORE_RING = [(7.5, 26.0), (200.0, 26.0), (200.0, 62.0), (334.0, 62.0), (334.0, 228.0), (7.5, 228.0)]

# stripe sets: left (L), analog column 1 + caps (A), analog column 2 (A2), digital / buffers (D)
STRIPES = [("VDPWR", 1.0, "L"), ("VGND", 4.0, "L"), ("VDPWR", 255.0, "A"), ("VGND", 258.6, "A"),
           ("VDPWR", 326.6, "A2"), ("VGND", 329.8, "A2"), ("VDPWR", 338.0, "D"), ("VGND", 342.0, "D")]
SX = {(n, s): x + 1.0 for n, x, s in STRIPES}   # stripe center per (net, set)

# metal3 trunk channels of the core
XCG = 177.0                                       # cap ground trunk
TRK = {
    "TR": {"rst": 179.5, "v1": 185.5, "v2": 187.5, "vl": 189.5, "vcm": 191.5, "vbn": 193.5},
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
    L.via2(255.8, fs["g_y"])
    m2h(255.8, fs["g_x"], fs["g_y"])
    L.via2(255.8, YS - 1.6)
    m3(255.8, YS - 1.6, fs["g_y"])
    m2h(x_mpd0, PIN_X["ui_in[0]"] + 1.0, YS - 0.8)          # idac rail
    m2h(x_mpd0 - 2.0, PIN_X["ui_in[0]"] + 1.0, YS - 1.6)    # VDD rail
    pdrop("VDPWR", "D", YS - 1.6, PIN_X["ui_in[0]"])
    tap(L, "p", 256.0, YS - 3.6, PIN_X["ui_in[0]"] + 1.0, YS - 3.1)
    m2h(256.0, PIN_X["ui_in[0]"] + 1.0, YS - 4.4)
    pdrop("VGND", "D", YS - 4.4, PIN_X["ui_in[0]"])
    for xx in (257.0, 290.0, 316.0):
        L.r("metal1", xx - 0.2, YS - 4.6, xx + 0.2, YS - 3.1)
        L.via1(xx, YS - 4.4)
    # PMOS DAC mirror: MPD (mirror_in fingers, diode on idac) and MPO (one finger, drain vbr)
    mw, ml, mi = DC["mirror_w"], DC["mirror_l"], DC["mirror_in"]
    mpd = mos(L, "p", x_mpd0, YS, mw, ml, mi, ["V" if i % 2 == 0 else "I" for i in range(mi + 1)], col_ext=2.6)
    for x, t in mpd.cols:
        L.via1(x, YS - (0.8 if t == "I" else 1.6))
    mpo = mos(L, "p", mpd.xend + 2.0, YS, mw, ml, 1, ["V", "R"], col_ext=2.6)
    L.via1(mpo.cols[0][0], YS - 1.6)
    L.r("nwell", mpd.xend, YS - 0.43, mpo.bbox[0], YS + mw + 0.43)
    xi = mpd.cols[1][0]
    gyp = mpd.gates[0][2]
    L.via1(xi, gyp + 0.05)
    L.via2(xi, gyp + 0.05)
    L.via2(xi, YS - 0.8)
    m3(xi, YS - 0.8, gyp + 0.05)
    L.r("metal1", mpd.gates[0][1] - 0.1, gyp - 0.15, mpo.gates[0][0] + 0.1, gyp + 0.15)
    tap(L, "n", x_mpd0 - 1.3, YS, x_mpd0 - 0.7, YS + 2.0)
    L.r("nwell", x_mpd0 - 1.73, YS - 0.43, x_mpd0, YS + mw + 0.43)
    L.r("metal1", x_mpd0 - 1.2, YS - 1.8, x_mpd0 - 0.8, YS + 0.3)
    L.via1(x_mpd0 - 1.0, YS - 1.6)
    xt2 = mpo.xend + 0.6
    tap(L, "n", xt2, YS, xt2 + 0.6, YS + 2.0)
    L.r("nwell", mpo.xend, YS - 0.43, xt2 + 1.03, YS + mw + 0.43)
    L.r("metal1", xt2 + 0.1, YS - 1.8, xt2 + 0.5, YS + 0.3)
    L.via1(xt2 + 0.3, YS - 1.6)
    YNT = YS + mw + 1.0
    tap(L, "n", x_mpd0 - 1.3, YNT, xt2 + 0.6, YNT + 0.5)
    L.r("nwell", x_mpd0 - 1.73, YS + mw, xt2 + 1.03, YNT + 0.5 + 0.43)
    L.r("metal1", x_mpd0 - 1.2, YS + 0.3, x_mpd0 - 0.8, YNT + 0.3)
    x_vbr = mpo.cols[1][0]
    L.via1(x_vbr, YS - 2.4)
    L.via2(x_vbr, YS - 2.4)
    # Unit-device sources (CFG unit_n, one device per finger, identical to the netlist).
    # Bottom row: MND (mnd-unit diode on vbr) in the right slots.  Then the DAC rows of 8 slots:
    #   fixed units, bit 7, bit 6, bit 5 (whole rows),
    #   last row: bit 4 (4 slots), bit 3 (2 slots), bit 2 (1 slot), bits 1 and 0 (one slot of 3 units)
    assert DC["mnd"] % 4 == 0 and DC["mnd"] <= 32
    mnd_row = [["G"]] * (8 - DC["mnd"] // 4) + [["G", "vbr", "G", "vbr", "G"]] * (DC["mnd"] // 4)
    rows = ([mnd_row] + unit_rows(DC["fixed"], "dsrcf", 8)
            + sum((unit_rows(2 ** k, f"dsrc{k}", 8) for k in (7, 6, 5)), [])
            + [[["G", "dsrc4", "G", "dsrc4", "G"]] * 4 + [["G", "dsrc3", "G", "dsrc3", "G"]] * 2
               + [["G", "dsrc2", "G", "dsrc2", "G"], ["G", "dsrc1", "G", "dsrc0"]]])
    dac = unit_array(L, XDAC, YDAC, rows, UNIT)
    for k, row in enumerate(dac["rows"]):
        pdrop("VGND", "L", row["gnd_y"], XDAC)
        if k == 0:                                          # MND: gate = drain = vbr
            L.via2(x_vbr, row["d_y"])
            L.via2(x_vbr, row["gate_y"])
        else:
            m2h(XVBN, XDAC, row["gate_y"])
            L.via2(XVBN, row["gate_y"])
    LANE = {"dsrcf": 16.4, "dsrc7": 17.6, "dsrc6": 18.8, "dsrc5": 20.0}
    lane_rows = {n: [r for r in dac["rows"] if n in r["d"]] for n in LANE}
    for n, xl_ in LANE.items():
        for r in lane_rows[n]:
            m2h(xl_, r["d"][n][0], r["d_y"])
            L.via2(xl_, r["d_y"])
    top = dac["rows"][-1]
    RISER = {n: top["d"][n][0] for n in ("dsrc4", "dsrc3", "dsrc2", "dsrc1", "dsrc0")}
    order = ["f", 7, 6, 5, 4, 3, 2, 1, 0]
    for lvl, k in enumerate(order):
        yl = 282.6 + 0.7 * lvl
        n = f"dsrc{k}"
        if n in LANE:
            xr_ = LANE[n]
            m3(xr_, min(r["d_y"] for r in lane_rows[n]), yl)
        else:
            xr_ = RISER[n]
            L.via2(xr_, top["d_y"])
            m3(xr_, top["d_y"], yl)
        L.via2(xr_, yl)
        xs_ = sw[k]["d_x"] if k != "f" else fs["d_x"]
        m2h(xr_, xs_, yl)
        L.via2(xs_, yl)
        L.via2(xs_, YS - 2.4)
        m3(xs_, yl, YS - 2.4)
    return dict(sw=sw, fs=fs, x_vbr=x_vbr, ybot=dac["ybot"], vbn_top=top["gate_y"],
                vbn_bot=dac["rows"][1]["gate_y"])


# ============================================================================ block: bias
def bias_block(RX0, RY0, XMR, YMR):
    """11 horizontal ppolyf_u_1k (CFG res_unit) at 2 um pitch, rows bottom to top: R10 .. R0.
    RB chain R0..R5 (VDPWR at R0 left .. vbn at R5 left), RVT R6-R7 (VDPWR at R6 left, vcm at
    R7 left), RVB R8-R10 (vcm at R8 left .. VGND at R10 right).  MREF: ref_units-unit diode on vbn."""
    RU, BI = CFG["res_unit"], CFG["bias"]
    assert BI["n_rbias"] == 6 and list(CFG["vcm_div"]) == [2, 3], "the wiring below is for 6 + 2 + 3 resistors"
    heads = {}
    for i in range(11):
        heads[i] = hires_h(L, RX0, RY0 + 2.0 * (10 - i), RU["w"], RU["l"])

    def link(i, j, side):                    # side 0 = left head, 1 = right head
        a, c = heads[i][side], heads[j][side]
        L.r("metal1", a[0] - 0.15, min(a[1], c[1]), a[0] + 0.15, max(a[1], c[1]))

    link(0, 1, 1); link(1, 2, 0); link(2, 3, 1); link(3, 4, 0); link(4, 5, 1)
    link(6, 7, 1); link(7, 8, 0); link(8, 9, 1); link(9, 10, 0)
    for i in (0, 6):                         # VDPWR
        x, y = heads[i][0]
        L.via1(x, y)
        pdrop("VDPWR", "L", y, x)
    x, y = heads[10][1]                      # VGND: metal3 up to y = 6 (stripes start at y = 5)
    L.via1(x, y)
    L.via2(x, y)
    m3(x, y, 6.0)
    L.via2(x, 6.0)
    pdrop("VGND", "L", 6.0, x)
    x, y = heads[5][0]                       # vbn
    L.via1(x, y)
    m2h(x, XVBN, y)
    L.r("metal2", XVBN - 0.2, y - 0.6, XVBN + 0.2, y + 0.2)     # joins the MREF drain line
    # vcm: R7/R8 left link -> metal3 down to y = 1 -> metal2 to the core trunk
    x7, y7 = heads[7][0]
    y78 = heads[7][0][1] - 0.2               # on the R7-R8 link, clear of the MREF ground strip
    L.via1(x7, y78)
    L.via2(x7, y78)
    m3(x7, 1.0, y78)
    L.via2(x7, 1.0)
    mref = unit_array(L, XMR, YMR, unit_rows(BI["ref_units"], "vbn", 3), UNIT)
    for row in mref["rows"]:
        pdrop("VGND", "L", row["gnd_y"], XMR)
        m2h(XVBN, row["d"]["vbn"][0], row["d_y"])
        L.via2(XVBN, row["d_y"])
        m2h(XVBN, XMR, row["gate_y"])
        L.via2(XVBN, row["gate_y"])
    return dict(vcm=(x7, 1.0), vbn_bot=min(r["d_y"] for r in mref["rows"]) - 0.2, top=mref["ytop"])


# ============================================================================ block: buffers
def buffers_block(YBUF, xs, x_vbias):
    o = CFG["otas"]["ota_buf"]
    PB = dict(pw=o["pw"], pl=o["pl"], lw=o["lw"], ll=o["ll"], tw=o["tw"], tnf=o["tail"], tl=o["tl"])
    buf = {}
    for k, (net_pin, x0) in enumerate(zip(("ua[0]", "ua[1]", "ua[2]"), xs)):
        xp = PIN_X[net_pin]
        xin = x0 - 4.0
        P = ota(L, x0, YBUF, PB, UNIT, xl=(xin, x_vbias), xr=(xp, xp))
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
            Pd = ota(Lay(), x0, yo, p, UNIT, xl=xl, xr=xr)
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


# ============================================================================ placement
fp = FLOORPLAN
with block("digital_row"):
    inv = digital_row(fp["digital_row"]["y"])
with block("dac"):
    D = dac_block(fp["dac"]["x"], fp["dac"]["y"], fp["dac"]["ys"], fp["dac"]["x_mpd"], inv)
with block("bias"):
    B = bias_block(fp["bias"]["rx"], fp["bias"]["ry"], fp["bias"]["mref_x"], fp["bias"]["mref_y"])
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
tcl = [f"def read {os.path.abspath(outdir)}/tt_analog_1x2.def",
       f"cellname rename tt_um_template {TOP}", f"load {TOP}"]
body = L.tcl(TOP)
tcl.append("\n".join(body.splitlines()[1:]))
open(os.path.join(outdir, "draw.tcl"), "w").write("\n".join(tcl) + "\n")
print("wrote", os.path.join(outdir, "draw.tcl"), "rects:", len(L.base) + len(L.cuts))
