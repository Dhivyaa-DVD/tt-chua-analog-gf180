#!/usr/bin/env python3
"""Generate the full layout of tt_um_chua_analog_gf180 (TT 1x2 analog tile, gf180mcuD) as a magic
Tcl script.  Run build.sh to execute magic (DEF template -> layout -> .mag/.gds/.lef).

Floorplan (um, tile 346.64 x 325.36):
  y 299-318  digital row: tie-low cells under uo/uio pins, ui_in inverters, rst_n inverter
  y 286-300  DAC current-steering switches (under ui_in pins) + PMOS DAC mirror (MPD/MPO)
  y 282-289  dsrc routing channel
  y 236-282  DAC binary-weighted current sources (unit arrays), MND below at y 217-222
  y 214-216  rst and vbr from the top into the analog core
  y  62-212  analog core inside a p+ guard ring: MOS caps C2/C1/CL/Cvcm (left), trunk channel TR,
             OTA column 1 (XGL, XGA, reset clamps, rstb inverter), analog power stripes, trunk
             channel TM, OTA column 2 (XR2, XR1, XDB, XDA), trunk channel TRR
  y   6-60   bias resistors + MREF (left, next to ua[3] = vbn); three output buffers in a
             double guard ring next to ua[0..2] (right)
Power (metal4, 2 um wide, y 5-320.36):
  x 1/4      VDPWR/VGND: tie cells, DAC sources, MND, bias resistors, MREF
  x 255/258.6 VDPWR/VGND, analog: caps, OTAs, clamps, rstb inverter, core guard ring
  x 338/342  VDPWR/VGND: digital drivers, DAC switches, PMOS mirror, output buffers and rings
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lay import Lay, mos, tap, hires, PAD  # noqa: E402
from blocks import (ota, cap_row, inverter, tie, switch_pair, fixed_switch,  # noqa: E402
                    gate_via, unit_array, unit_rows)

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

# stripe sets: left (L), analog core (A), digital / buffers (D); value = stripe left edge
STRIPES = [("VDPWR", 1.0, "L"), ("VGND", 4.0, "L"), ("VDPWR", 255.0, "A"), ("VGND", 258.6, "A"),
           ("VDPWR", 338.0, "D"), ("VGND", 342.0, "D")]
SX = {(n, s): x + 1.0 for n, x, s in STRIPES}   # stripe centre per (net, set)

DROPS = []   # (stripe x, y) of every metal2 power drop, to place later straps clear of them


def pdrop(net, sset, y, x_from):
    """Connect a metal2 rail at height y to the stripe of `net` in stripe set `sset` (extend the
    rail from x_from to the stripe and drop via2+via3 stacks)."""
    xs = SX[(net, sset)]
    DROPS.append((xs, y))
    L.r("metal2", min(x_from, xs - 0.9), y - 0.2, max(x_from, xs + 0.9), y + 0.2)
    for dx in (-0.5, 0.5):
        L.via2(xs + dx, y)
        L.via3(xs + dx, y)


def pin_stub_top(x, ybot=318.3):
    """metal4 from a top-edge pin down to ybot, via3 to metal3 there."""
    L.r("metal4", x - 0.3, ybot - 0.4, x + 0.3, H)
    L.via3(x, ybot)


def m3(x, y0, y1):
    L.vw("metal3", x, y0, y1, 0.4)


def m2h(x0, x1, y):
    L.r("metal2", min(x0, x1) - 0.2, y - 0.2, max(x0, x1) + 0.2, y + 0.2)


# ============================================================================ power stripes
for n, x, _ in STRIPES:
    L.r("metal4", x, 5.0, x + 2.0, 320.36)
    L.label(n, "metal4", x, 5.0, x + 2.0, 320.36,
            port=("ground" if n == "VGND" else "power", "bidirectional"))

# ============================================================================ digital row
YD = 306.0
# --- tie-low cells for all digital outputs
tie_pins = [f"uo_out[{i}]" for i in range(8)] + [f"uio_out[{i}]" for i in range(8)] + \
           [f"uio_oe[{i}]" for i in range(8)]
gy_tie = None
for pn in tie_pins:
    x = PIN_X[pn]
    t = tie(L, x, YD)
    gy_tie = t["gate_y"]
    pin_stub_top(x)
    m3(x, YD - 1.5, 318.3)
    L.via2(x, YD - 1.5)
    L.via1(x, YD - 1.5)
xt_min = min(PIN_X[p] for p in tie_pins) - 2.0
xt_max = max(PIN_X[p] for p in tie_pins) + 2.0
m2h(xt_min, xt_max, YD - 2.8)                 # tie GND rail
pdrop("VGND", "L", YD - 2.8, xt_min)
m2h(xt_min, xt_max, gy_tie)                  # tie VDD (gate) rail
pdrop("VDPWR", "L", gy_tie, xt_min)
tap(L, "p", xt_min, YD - 4.6, xt_max, YD - 4.1)
for pn in tie_pins[::3]:
    xx = PIN_X[pn] + 3.6
    if xx > xt_max - 0.5:          # keep the link on the tap strip / rail
        xx = xt_max - 0.6
    L.r("metal1", xx - 0.2, YD - 4.6, xx + 0.2, YD - 2.6)
    L.via1(xx, YD - 2.8)

# --- DAC drivers (one static inverter per bit) and rst_n inverter
inv = {}
for i in range(8):
    x = PIN_X[f"ui_in[{i}]"]
    inv[i] = inverter(L, x, YD)
    pin_stub_top(x)
inv["rst"] = inverter(L, PIN_X["rst_n"], YD)
pin_stub_top(PIN_X["rst_n"])
m3(PIN_X["rst_n"], inv["rst"]["in_y"], 318.3)
xd_min = PIN_X["ui_in[7]"] - 4.4
xd_max = PIN_X["rst_n"] + 4.2
m2h(xd_min, xd_max, YD - 3.5)                 # driver VDD strap
pdrop("VDPWR", "D", YD - 3.5, xd_min)
m2h(xd_min, xd_max, YD - 2.7)                 # driver GND strap
pdrop("VGND", "D", YD - 2.7, xd_min)
tap(L, "p", xd_min, YD - 4.6, xd_max, YD - 4.1)

# ============================================================================ DAC switches
YS = 294.0
sw = {}
for i in range(8):
    x = PIN_X[f"ui_in[{i}]"]
    w = 2.0 if i >= 5 else 1.0
    s = switch_pair(L, x, YS, w)
    sw[i] = s
    # ui_in[i] metal3 from the pin through the inverter input to the steer gate
    L.via2(x, s["g_y"])
    m3(x, s["g_y"], 318.3)
    # bn[i]: inverter output -> dump gate
    xb = inv[i]["out_x"]
    L.via2(xb, inv[i]["out_y"])
    L.via2(xb, s["g_y"])
    m3(xb, s["g_y"], inv[i]["out_y"])
    m2h(xb, s["g0_x"], s["g_y"])
fs = fixed_switch(L, 258.0, YS, 2.0)
# gate -> VDD: metal2 jog left to x=255.8, metal3 down to the VDD rail
L.via2(255.8, fs["g_y"])
m2h(255.8, fs["g_x"], fs["g_y"])
L.via2(255.8, YS - 1.6)
m3(255.8, YS - 1.6, fs["g_y"])
# rails: idac (YS-0.8), VDD (YS-1.6); tap + GND rail
x_mpd0 = 150.0
m2h(x_mpd0, PIN_X["ui_in[0]"] + 1.0, YS - 0.8)          # idac rail
m2h(x_mpd0 - 2.0, PIN_X["ui_in[0]"] + 1.0, YS - 1.6)    # VDD rail
pdrop("VDPWR", "D", YS - 1.6, PIN_X["ui_in[0]"])
tap(L, "p", 256.0, YS - 3.6, PIN_X["ui_in[0]"] + 1.0, YS - 3.1)
m2h(256.0, PIN_X["ui_in[0]"] + 1.0, YS - 4.4)          # GND rail for the tap
pdrop("VGND", "D", YS - 4.4, PIN_X["ui_in[0]"])
for xx in (257.0, 290.0, 316.0):
    L.r("metal1", xx - 0.2, YS - 4.6, xx + 0.2, YS - 3.1)
    L.via1(xx, YS - 4.4)

# --- PMOS DAC mirror: MPD (W4/L4 x11, diode on idac) and MPO (W4/L4 x1, drain vbr)
mpd = mos(L, "p", x_mpd0, YS, 4.0, 4.0, 11, ["V" if i % 2 == 0 else "I" for i in range(12)], col_ext=2.6)
for x, t in mpd.cols:
    L.via1(x, YS - (0.8 if t == "I" else 1.6))
mpo = mos(L, "p", mpd.xend + 2.0, YS, 4.0, 4.0, 1, ["V", "R"], col_ext=2.6)
L.via1(mpo.cols[0][0], YS - 1.6)
L.r("nwell", mpd.xend, YS - 0.43, mpo.bbox[0], YS + 4.43)
# diode: MPD gate strip <-> an I column; MPO gate joined by metal1 bridge between the strips
xi = mpd.cols[1][0]
gyp = mpd.gates[0][2]
L.via1(xi, gyp + 0.05)
L.via2(xi, gyp + 0.05)
L.via2(xi, YS - 0.8)
m3(xi, YS - 0.8, gyp + 0.05)
L.r("metal1", mpd.gates[0][1] - 0.1, gyp - 0.15, mpo.gates[0][0] + 0.1, gyp + 0.15)
# n-tap for the mirror well
tap(L, "n", x_mpd0 - 1.3, YS, x_mpd0 - 0.7, YS + 2.0)
L.r("nwell", x_mpd0 - 1.73, YS - 0.43, x_mpd0, YS + 4.43)
L.r("metal1", x_mpd0 - 1.2, YS - 1.8, x_mpd0 - 0.8, YS + 0.3)
L.via1(x_mpd0 - 1.0, YS - 1.6)
# second n-tap right of MPO (DF.13: every PCOMP within 20 um of an n-tap)
xt2 = mpo.xend + 0.6
tap(L, "n", xt2, YS, xt2 + 0.6, YS + 2.0)
L.r("nwell", mpo.xend, YS - 0.43, xt2 + 1.03, YS + 4.43)
L.r("metal1", xt2 + 0.1, YS - 1.8, xt2 + 0.5, YS + 0.3)
L.via1(xt2 + 0.3, YS - 1.6)
# n-tap strip above the MPD/MPO gates (the middle of the 11-finger MPD is 25 um from the end
# taps); joined to the left n-tap by a metal1 column
YNT = YS + 5.0
tap(L, "n", x_mpd0 - 1.3, YNT, xt2 + 0.6, YNT + 0.5)
L.r("nwell", x_mpd0 - 1.73, YS + 4.0, xt2 + 1.03, YNT + 0.5 + 0.43)
L.r("metal1", x_mpd0 - 1.2, YS + 0.3, x_mpd0 - 0.8, YNT + 0.3)
x_vbr = mpo.cols[1][0]
L.via1(x_vbr, YS - 2.4)
L.via2(x_vbr, YS - 2.4)

# ============================================================================ DAC current sources
# Every current source is built from the netlist unit NMOS (W1/L8), one device per finger, so the
# layout is device-for-device identical to the netlist (checked by the strict LVS).
# 12 rows of 8 slots (4 units per slot, p-tap columns between slots), bottom to top:
#   rows 0-3 fixed 128 units, rows 4-7 bit 7, rows 8-9 bit 6, row 10 bit 5,
#   row 11: bit 4 (4 slots), bit 3 (2 slots), bit 2 (1 slot), bits 1 and 0 (one slot of 3 units)
XDAC, YDAC = 24.0, 237.5
XVBN = 14.0
dac_rows = (unit_rows(128, "dsrcf", 8) + unit_rows(128, "dsrc7", 8) + unit_rows(64, "dsrc6", 8)
            + unit_rows(32, "dsrc5", 8)
            + [[["G", "dsrc4", "G", "dsrc4", "G"]] * 4 + [["G", "dsrc3", "G", "dsrc3", "G"]] * 2
               + [["G", "dsrc2", "G", "dsrc2", "G"], ["G", "dsrc1", "G", "dsrc0"]]])
dac = unit_array(L, XDAC, YDAC, dac_rows)
for row in dac["rows"]:
    pdrop("VGND", "L", row["gnd_y"], XDAC)              # source strips -> VGND stripe x=4
    m2h(XVBN, XDAC, row["gate_y"])                       # gate lines -> vbn trunk
    L.via2(XVBN, row["gate_y"])
# multi-row drain nets: metal3 lanes left of the array
LANE = {"dsrcf": 16.4, "dsrc7": 17.6, "dsrc6": 18.8, "dsrc5": 20.0}
lane_rows = {n: [r for r in dac["rows"] if n in r["d"]] for n in LANE}
for n, xl_ in LANE.items():
    for r in lane_rows[n]:
        m2h(xl_, r["d"][n][0], r["d_y"])
        L.via2(xl_, r["d_y"])
# top-row drain nets rise straight up from one of their drain columns
top = dac["rows"][-1]
RISER = {"dsrc4": top["d"]["dsrc4"][0], "dsrc3": top["d"]["dsrc3"][0], "dsrc2": top["d"]["dsrc2"][0],
         "dsrc1": top["d"]["dsrc1"][0], "dsrc0": top["d"]["dsrc0"][0]}

# MND: 16-unit diode on vbr (gate = drain), fed by MPO
XMND, YMND = 140.0, 219.0
mnd = unit_array(L, XMND, YMND, unit_rows(16, "vbr", 4))
pdrop("VGND", "L", mnd["rows"][0]["gnd_y"], XMND)
mnd_vbr_ys = [mnd["rows"][0]["d_y"], mnd["rows"][0]["gate_y"]]
for yy in mnd_vbr_ys:
    L.via2(x_vbr, yy)

# dsrc channel (y 282.6..288.2) from the array to the current-steering switches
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

# ============================================================================ bias resistors + MREF
# bottom left, next to ua[3] (vbn).  MREF (40 units, 4 slots per row) at x 20-167, the 11
# resistors at x 172-193.
RX0, RYB, RLEN = 172.0, 12.0, 40.0
heads = []
for i in range(11):
    b, t = hires(L, RX0 + 2.0 * i, RYB, 1.0, RLEN)
    heads.append((b, t))


def link(i, j, which):
    a = heads[i][which]
    c = heads[j][which]
    L.r("metal1", a[0], a[1] - 0.15, c[0], a[1] + 0.15)


# RB chain: R0..R5  VDPWR(R0 top) ... vbn (R5 top)
link(0, 1, 0); link(1, 2, 1); link(2, 3, 0); link(3, 4, 1); link(4, 5, 0)
# RVT: R6 bottom = VDPWR, R6 top - R7 top, R7 bottom = vcm ; RVB: R8 bottom = vcm, R8-R9 top, R9-R10 bottom, R10 top = GND
link(6, 7, 1); link(7, 8, 0); link(8, 9, 1); link(9, 10, 0)
yt = heads[0][1][1]
yb = heads[0][0][1]
# VDPWR to R0 top and R6 bottom
L.via1(heads[0][1][0], yt)
pdrop("VDPWR", "L", yt, heads[0][1][0])
L.via1(heads[6][0][0], yb)
pdrop("VDPWR", "L", yb, heads[6][0][0])
# vbn from R5 top: metal1 up to y=yt+1.6, m2 to trunk
x5 = heads[5][1][0]
L.r("metal1", x5 - 0.2, yt, x5 + 0.2, yt + 1.8)
L.via1(x5, yt + 1.6)
m2h(XVBN, x5, yt + 1.6)
L.via2(XVBN, yt + 1.6)
# GND from R10 top
x10 = heads[10][1][0]
L.r("metal1", x10 - 0.2, yt, x10 + 0.2, yt + 3.3)
L.via1(x10, yt + 3.1)
pdrop("VGND", "L", yt + 3.1, x10)
# vcm at R7/R8 bottom link: metal1 down, via, metal3 up into the core (bridge level)
x7 = heads[7][0][0]
L.r("metal1", x7 - 0.2, yb - 1.8, x7 + 0.2, yb)
L.via1(x7, yb - 1.6)
L.via2(x7, yb - 1.6)
XVCM_L = x7
# MREF: 40-unit diode on vbn (gate = drain), 3 rows of 4 slots
XMR, YMR = 20.0, 18.0
mref = unit_array(L, XMR, YMR, unit_rows(40, "vbn", 4))
for row in mref["rows"]:
    pdrop("VGND", "L", row["gnd_y"], XMR)
    m2h(XVBN, row["d"]["vbn"][0], row["d_y"])
    L.via2(XVBN, row["d_y"])
    m2h(XVBN, XMR, row["gate_y"])
    L.via2(XVBN, row["gate_y"])

# ============================================================================ output buffers
PB = dict(pw=8.0, pl=1.0, lw=20.0, ll=2.0, tw=5.0, tnf=8, tl=2.0)
YBUF = 12.0
XBVB = 199.0          # buffer bias (vbn) riser, between the resistors and the buffer rings
buf = {}
for k, (net_pin, x0) in enumerate((("ua[0]", 300.0), ("ua[1]", 256.0), ("ua[2]", 212.0))):
    xp = PIN_X[net_pin]
    xin = x0 - 4.0
    P = ota(L, x0, YBUF, PB, xl=(xin, XBVB), xr=(xp, xp))
    buf[k] = (P, xin, xp)
    # right trunk = output = inn, down to the pin
    L.via2(xp, P["inn_y"])
    L.via2(xp, P["out_y"])
    m3(xp, 3.0, max(P["inn_y"], P["out_y"]))
    L.via3(xp, 3.0)
    L.r("metal4", xp - 1.5, 0.0, xp + 1.5, 3.4)
    L.via2(xin, P["inp_y"])
Pb = buf[0][0]
L.via2(XBVB, Pb["vbias_y"])
# continuous buffer rails -> digital-side stripes
m2h(208.0, 336.0, Pb["vdd_y"])
pdrop("VDPWR", "D", Pb["vdd_y"], 320.0)
m2h(208.0, 336.0, Pb["gnd_y"])
pdrop("VGND", "D", Pb["gnd_y"], 320.0)
# ua[3] = vbn
xp3 = PIN_X["ua[3]"]
L.r("metal4", xp3 - 1.5, 0.0, xp3 + 1.5, 5.4)
L.via3(xp3, 5.0)
L.via2(xp3, 5.0)
m2h(XVBN, xp3, 5.0)
L.via2(XVBN, 5.0)
# vbn trunk
m3(XVBN, 5.0, dac["rows"][-1]["gate_y"])


def ring(kind, x0, y0, x1, y1, w=0.6):
    """Closed tap ring (p: psd in substrate; n: nsd in an n-well ring) with metal1 on top."""
    for b in ((x0, y0, x1, y0 + w), (x0, y1 - w, x1, y1), (x0, y0, x0 + w, y1), (x1 - w, y0, x1, y1)):
        tap(L, kind, *b)
        if kind == "n":
            L.r("nwell", b[0] - 0.6, b[1] - 0.6, b[2] + 0.6, b[3] + 0.6)


def free_y(xs, y, gap=0.9):
    """nearest y >= y with no power drop to stripe xs within gap"""
    while any(abs(sx - xs) < 1.0 and abs(dy - y) < gap for sx, dy in DROPS):
        y += 0.1
    return y


# --- double guard ring around the pad-connected output buffers:
#     inner p+ substrate ring (VGND), outer n-well ring (VDPWR)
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

# ============================================================================ analog core
# Three metal3 trunk channels: TR (left of OTA column 1; cap gate branches, column-1 inputs,
# clamps, rst), TM (between the analog stripes and OTA column 2), TRR (right of column 2).
# rst sits 6 um from v1 and only above y 180 (it toggles only during reset); XCG = cap ground trunk.
XCG = 189.0
TRK = {
    "TR": {"rst": 191.5, "v1": 197.5, "v2": 199.5, "vl": 201.5, "vcm": 203.5, "vbn": 205.5},
    "TM": {"v1": 266.0, "v2": 268.0, "vl": 270.0, "vcm": 272.0, "vbr": 274.0, "vbn": 276.0},
    "TRR": {"v1": 327.5, "v2": 329.5, "vcm": 331.5},
}
span = {c: {n: [1e9, -1e9] for n in d} for c, d in TRK.items()}


def tr_tap(ch, net, y):
    x = TRK[ch][net]
    L.via2(x, y)
    span[ch][net][0] = min(span[ch][net][0], y)
    span[ch][net][1] = max(span[ch][net][1], y)


# --- bottom levels inside the core ring (y 62.6 ..): cap ground to the analog VGND stripe, vbn
# from the trunk at x = 14, bridges joining the three trunk channels
YCG = 63.6
YVBN = 65.0
YBR = {"v1": 66.0, "v2": 67.0, "vl": 68.0, "vcm": 69.0}

# --- MOS capacitors, 15 fingers per row.  Ground plates go to their own metal3 trunk (x = XCG)
# and from there to the analog VGND stripe (not shared with the digital row or the buffers).
XC0 = 27.5
yrow = 74.0
cap_gy = []          # cap gate branch levels (metal2, run left->right into the TR trunks)
cap_gnd = []
CAPROWS = [("v2", 15)] * 6 + [("v2", 10), ("v1", 10), ("vl", 13), ("vcm", 5)]
for net, nf in CAPROWS:
    c = cap_row(L, XC0, yrow, nf, TRK["TR"][net], XCG)
    tr_tap("TR", net, c["gate_y"][0])
    cap_gy.append(c["gate_y"][0])
    cap_gnd.append(c["gnd_y"])
    L.via2(XCG, c["gnd_y"])
    yrow += 13.2
y_cap_top = yrow
L.r("metal3", XCG - 0.5, YCG - 0.5, XCG + 0.5, max(cap_gnd) + 0.2)
L.r("metal2", XCG - 0.5, YCG - 0.5, SX[("VGND", "A")] + 0.9, YCG + 0.5)
L.via2(XCG, YCG)
for dx in (-0.5, 0.5):
    L.via2(SX[("VGND", "A")] + dx, YCG)
    L.via3(SX[("VGND", "A")] + dx, YCG)

# --- OTA columns.  Tails are unit arrays (W1/L8 units, 4 per row) like the netlist.
XO1, XO2 = 214.0, 287.0
PR = dict(pw=2.0, pl=8.0, lw=4.0, ll=8.0, units=16)
COL1 = [
    # name, params, inp, inn, out, vbias
    ("XGL", dict(pw=6.0, pl=8.0, lw=12.0, ll=8.0, units=48), "vl", "vcm", "v2", "vbn"),
    ("XGA", dict(pw=2.0, pl=8.0, lw=4.0, ll=8.0, units=16), "vcm", "v2", "vl", "vbn"),
]
COL2 = [
    ("XR2", PR, "v1", "v2", "v2", "vbr"),
    ("XR1", PR, "v2", "v1", "v1", "vbr"),
    ("XDB", dict(pw=3.5, pl=8.0, lw=2.0, ll=8.0, units=7), "v1", "vcm", "v1", "vbn"),
    ("XDA", dict(pw=16.0, pl=2.0, lw=1.0, ll=8.0, units=3), "v1", "vcm", "v1", "vbn"),
]
YO0 = 71.0
busy_mid = []        # metal2 levels that column 1 and the clamps run into the stripe/TM region


def clear(ys, busy, gap=0.9):
    return all(abs(y - c) >= gap for y in ys for c in busy)


yo = YO0
for name, p, ninp, ninn, nout, nvb in COL1:
    # left branches (inp, vbias) cross the cap gate branches in the TR region: avoid their levels
    xl, xr = (TRK["TR"][ninp], TRK["TR"][nvb]), (TRK["TM"][ninn], TRK["TM"][nout])
    while True:
        Pd = ota(Lay(), XO1, yo, p, xl=xl, xr=xr)
        if clear([Pd["inp_y"], Pd["vbias_y"]], cap_gy):
            break
        yo += 0.1
    P = ota(L, XO1, yo, p, xl=xl, xr=xr)
    tr_tap("TR", ninp, P["inp_y"])
    tr_tap("TR", nvb, P["vbias_y"])
    tr_tap("TM", ninn, P["inn_y"])
    tr_tap("TM", nout, P["out_y"])
    pdrop("VDPWR", "A", P["vdd_y"], P["x1"])
    for gy_ in P["gnd_ys"]:
        pdrop("VGND", "A", gy_, P["x1"])
    busy_mid += [P["inn_y"], P["out_y"], P["vdd_y"]] + list(P["gnd_ys"])
    yo = P["y1"] + 1.6
y_ota_top = yo

# --- reset transmission gates (v1, v2, vl -> vcm), above OTA column 1.
# NMOS gate = rst (from the digital row), PMOS gate = rstb from a local static inverter.
XO = XO1
YCL = y_ota_top + 4.0
while not clear([YCL - 0.6, YCL - 1.3, YCL - 2.0, YCL - 2.7, YCL + 1.5], cap_gy):
    YCL += 0.1
cl1 = mos(L, "n", XO, YCL, 1.0, 0.5, 2, ["v1", "vcm", "v2"], col_ext=3.0)
cl2 = mos(L, "n", cl1.xend + 2.0, YCL, 1.0, 0.5, 1, ["vl", "vcm"], col_ext=3.0)
pl1 = mos(L, "p", cl2.xend + 3.5, YCL, 2.0, 0.5, 2, ["v1", "vcm", "v2"], col_ext=3.0, nwell=False)
pl2 = mos(L, "p", pl1.xend + 2.0, YCL, 2.0, 0.5, 1, ["vl", "vcm"], col_ext=3.0, nwell=False)
xnt = pl2.xend + 0.8                                   # n-tap of the PMOS clamp well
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
# NMOS gates (rst)
gy1 = cl1.gates[0][2]
L.r("metal1", cl1.gates[0][1] - 0.1, gy1 - 0.15, cl2.gates[0][0] + 0.1, gy1 + 0.15)
gx_, gy_ = gate_via(L, cl1, 0, "l")
# PMOS gates (rstb)
gyp1 = pl1.gates[0][2]
L.r("metal1", pl1.gates[0][1] - 0.1, gyp1 - 0.15, pl2.gates[0][0] + 0.1, gyp1 + 0.15)
pgx, pgy = gate_via(L, pl2, 0, "r")
# rstb inverter above the clamp row
xci = xnt + 8.0
YI = YCL + 9.0
ri = inverter(L, xci, YI)
m2h(xci - 4.4, xci + 4.2, YI - 3.5)                 # inverter VDD
pdrop("VDPWR", "A", YI - 3.5, xci + 4.2)
m2h(xci - 4.4, xci + 4.2, YI - 2.7)                 # inverter GND
pdrop("VGND", "A", YI - 2.7, xci + 4.2)
tap(L, "p", xci - 4.4, YI - 4.6, xci + 4.2, YI - 4.1)
# rst: trunk -> NMOS clamp gates -> inverter input (metal3 at xci)
m2h(TRK["TR"]["rst"], xci, gy_)
tr_tap("TR", "rst", gy_)
L.via2(xci, gy_)
m3(xci, gy_, ri["in_ytop"])
# rstb: inverter output -> PMOS clamp gates
xo_ = ri["out_x"]
L.via2(xo_, ri["out_y"])
L.via2(xo_, pgy)
m3(xo_, pgy, ri["out_y"])
m2h(pgx, xo_, pgy)
# p-tap of the NMOS clamps
tap(L, "p", XO - 2.0, YCL, XO - 1.4, YCL + 1.0)
L.r("metal1", XO - 1.9, YCL - 3.4, XO - 1.5, YCL + 0.3)
L.via1(XO - 1.7, YCL - 3.4)
pdrop("VGND", "A", YCL - 3.4, XO - 1.7)
busy_mid += [YCL - 4.1, YCL - 3.4, YI - 3.5, YI - 2.7]
y_col1_top = YI + 2.5

# --- OTA column 2: left branches (inp, vbias) to TM; right branches (inn, out) to TRR; power
# rails run left to the analog stripes.  Their levels must clear column 1's levels in that region.
yo = YO0
for name, p, ninp, ninn, nout, nvb in COL2:
    xl, xr = (TRK["TM"][ninp], TRK["TM"][nvb]), (TRK["TRR"][ninn], TRK["TRR"][nout])
    while True:
        Pd = ota(Lay(), XO2, yo, p, xl=xl, xr=xr)
        if clear([Pd["inp_y"], Pd["vbias_y"], Pd["vdd_y"]] + list(Pd["gnd_ys"]), busy_mid):
            break
        yo += 0.1
    P = ota(L, XO2, yo, p, xl=xl, xr=xr)
    tr_tap("TM", ninp, P["inp_y"])
    tr_tap("TM", nvb, P["vbias_y"])
    tr_tap("TRR", ninn, P["inn_y"])
    tr_tap("TRR", nout, P["out_y"])
    pdrop("VDPWR", "A", P["vdd_y"], P["x0"])
    for gy_ in P["gnd_ys"]:
        pdrop("VGND", "A", gy_, P["x0"])
    yo = P["y1"] + 1.6
y_col2_top = yo

# --- bridges below the OTA columns join the trunk channels; vbn enters from the x = 14 trunk
for n, yb_ in YBR.items():
    chans = [c for c in ("TR", "TM", "TRR") if n in TRK[c]]
    xs_ = [TRK[c][n] for c in chans]
    m2h(min(xs_), max(xs_), yb_)
    for c in chans:
        tr_tap(c, n, yb_)
m2h(XVBN, TRK["TM"]["vbn"], YVBN)
L.via2(XVBN, YVBN)
tr_tap("TR", "vbn", YVBN)
tr_tap("TM", "vbn", YVBN)
# buffer inputs rise into the core and land on the bridges
for k, n in ((0, "v1"), (1, "v2"), (2, "vl")):
    P_, xin, _ = buf[k]
    m3(xin, P_["inp_y"], YBR[n])
    L.via2(xin, YBR[n])
# buffer bias: riser from the buffer vbias branch to the vbn level
m3(XBVB, Pb["vbias_y"], YVBN)
L.via2(XBVB, YVBN)
# vcm from the divider: metal3 up to the vcm bridge, bridge extended left to it
m3(XVCM_L, yb - 1.6, YBR["vcm"])
L.via2(XVCM_L, YBR["vcm"])
m2h(XVCM_L, TRK["TR"]["vcm"], YBR["vcm"])

# --- rst and vbr from the top, above the core ring
YRST, YVBR = 214.5, 215.5
xrs = inv["rst"]["out_x"]
L.via2(xrs, inv["rst"]["out_y"])
m3(xrs, YRST, inv["rst"]["out_y"])
L.via2(xrs, YRST)
m2h(TRK["TR"]["rst"], xrs, YRST)
tr_tap("TR", "rst", YRST)
m3(x_vbr, YVBR, YS - 2.4)
L.via2(x_vbr, YVBR)
m2h(x_vbr, TRK["TM"]["vbr"], YVBR)
tr_tap("TM", "vbr", YVBR)

# trunks
for c in TRK:
    for n, (y0_, y1_) in span[c].items():
        if y0_ < y1_:
            m3(TRK[c][n], y0_, y1_)

# --- p+ substrate guard ring around the analog core (caps, both OTA columns, clamps), tied to
#     the analog VGND stripe where the stripe crosses its bottom and top sides
y_core_top = max(y_cap_top, y_col1_top, y_col2_top)
CR = (24.0, 62.0, 334.0, 212.0)
assert y_core_top < CR[3] - 1.5, y_core_top
ring("p", *CR)
xg_a = SX[("VGND", "A")]
for yy in (CR[1] + 0.3, CR[3] - 0.3):
    for dx in (-0.5, 0.5):
        L.via1(xg_a + dx, yy)
    pdrop("VGND", "A", yy, xg_a)

# ============================================================================ net labels (debug/LVS)
def nlabel(net, layer, x, y):
    L.label(net, layer, x - 0.1, y - 0.1, x + 0.1, y + 0.1)


for n in TRK["TR"]:
    nlabel(n, "metal3", TRK["TR"][n], span["TR"][n][1] - 0.5)
nlabel("vbr", "metal3", TRK["TM"]["vbr"], span["TM"]["vbr"][1] - 0.5)
nlabel("idac", "metal2", 240.0, YS - 0.8)
for i in range(8):
    nlabel(f"bn{i}", "metal3", inv[i]["out_x"], 300.0)
    nlabel(f"dsrc{i}", "metal3", sw[i]["d_x"], 290.0)
nlabel("dsrcf", "metal2", 100.0, 282.6)

print(f"core: caps top {y_cap_top:.1f}, column 1 top {y_col1_top:.1f}, column 2 top {y_col2_top:.1f}")

# ============================================================================ output
os.makedirs(sys.argv[1] if len(sys.argv) > 1 else ".", exist_ok=True)
outdir = sys.argv[1] if len(sys.argv) > 1 else "."
tcl = []
tcl.append(f"def read {os.path.abspath(outdir)}/tt_analog_1x2.def")
tcl.append(f"cellname rename tt_um_template {TOP}")
tcl.append(f"load {TOP}")
body = L.tcl(TOP)
# L.tcl starts with load; drop its first line
tcl.append("\n".join(body.splitlines()[1:]))
open(os.path.join(outdir, "draw.tcl"), "w").write("\n".join(tcl) + "\n")
print("wrote", os.path.join(outdir, "draw.tcl"), "rects:", len(L.base) + len(L.cuts))
