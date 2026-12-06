"""Layout blocks for tt_um_chua_analog_gf180 built from lay.py primitives.

Conventions inside blocks:
  metal1: device columns, gate strips, taps
  metal2: horizontal straps, branches, local rails
  metal3: vertical connections / trunks
Every block returns a dict with connection points.
"""
from lay import mos, tap, hires, PAD


def strip_connect(L, dev, tag, y):
    """Connect all columns of `dev` tagged `tag` with a metal2 strip at height y."""
    xs = [x for x, t in dev.cols if t == tag]
    for x in xs:
        L.via1(x, y)
    x0, x1 = min(xs) - PAD / 2, max(xs) + PAD / 2
    L.r("metal2", x0, y - 0.2, x1, y + 0.2)
    return x0, x1


def gate_via(L, dev, gi, side="l", inset=0.25):
    """via1 on gate strip gi near its left/right end; returns (x, y)."""
    gx0, gx1, gy = dev.gates[gi]
    x = gx0 + inset if side == "l" else gx1 - inset
    # the via pad (0.4) is taller than the strip; keep it above the column tops
    y = gy + 0.05
    L.via1(x, y)
    return x, y


# ---------------------------------------------------------------------------------------------
def ota(L, x0, y0, p, xl=None, xr=None):
    """5T OTA (M1 inp/diode side, M2 inn/out side, M3/M4 pmos mirror, M5 tail).
    p: pw pl lw ll tw tnf [tl]
    Branches (metal2) are drawn from the terminals to x = xl (left: inp, vbias) and
    x = xr (right: inn, out).  Returns ys of the branches, rails and bbox."""
    P = {}
    tl = p.get("tl", 8.0)
    yg = y0 + 0.2                      # GND rail center
    yA = y0 + 2.2
    units = p.get("units")
    if units:
        # tail = `units` unit NMOS (W1/L8), one slot (4 units) per row, p-taps on both sides
        ua = unit_array(L, x0, yA, unit_rows(units, "T", 1))
        tail_top = ua["rows"][-1]["gate_y"] + 0.25
        tail_xend = ua["x1"]
        yB = tail_top + 2.0
    else:
        tail = mos(L, "n", x0 + 1.4, yA, p["tw"], tl, p["tnf"],
                   ["G" if i % 2 == 0 else "T" for i in range(p["tnf"] + 1)], col_ext=2.0)
        strip_connect(L, tail, "G", yg)
        ytail = yA - 1.0
        strip_connect(L, tail, "T", ytail)
        tap(L, "p", x0, yA, x0 + 0.6, yA + max(min(p["tw"], 4), 0.6))
        L.r("metal1", x0 + 0.1, yg - 0.2, x0 + 0.5, yA + 0.3)
        L.via1(x0 + 0.3, yg)
        tail_xend = tail.xend
        yB = tail.bbox[3] + 2.0
    # pair
    pair = mos(L, "n", x0 + 1.4, yB, p["pw"], p["pl"], 2, ["X", "S", "O"], gate_groups=[[0], [1]], col_ext=1.4)
    xs = pair.cols[1][0]
    L.via1(xs, yB - 1.2)
    L.via2(xs, yB - 1.2)
    if units:
        # tail node: metal3 from the pair source down through every tail row's drain strip
        for row in ua["rows"]:
            xa, xb = row["d"]["T"]
            L.r("metal2", min(xa, xs) - 0.2, row["d_y"] - 0.2, max(xb, xs) + 0.2, row["d_y"] + 0.2)
            L.via2(xs, row["d_y"])
        L.vw("metal3", xs, ua["rows"][0]["d_y"] - 0.2, yB - 1.2, 0.4)
    else:
        L.via2(xs, ytail)
        L.vw("metal3", xs, ytail, yB - 1.2, 0.4)
        L.r("metal2", min(xs, tail.cols[1][0]) - 0.2, ytail - 0.2, max(xs, tail.cols[1][0]) + 0.2, ytail + 0.2)
    # load
    yC = pair.bbox[3] + 2.6
    load = mos(L, "p", x0 + 1.4, yC, p["lw"], p["ll"], 2, ["X", "V", "O"], col_ext=1.4)
    cx = load.cols[0][0]
    gx0, gx1, gy = load.gates[0]
    L.r("metal1", cx - 0.17, load.y1 - 0.1, cx + 0.17, gy + 0.15)
    L.r("metal1", cx - 0.17, gy - 0.15, gx0 + 0.3, gy + 0.15)
    xX = pair.cols[0][0]
    yxb, yxt = yB - 0.6, yC - 0.6
    for yy in (yxb, yxt):
        L.via1(xX, yy)
        L.via2(xX, yy)
    L.vw("metal3", xX, yxb, yxt, 0.4)
    xo_p, xo_l = pair.cols[2][0], load.cols[2][0]
    yob = yB - 1.2
    L.via1(xo_p, yob)
    L.r("metal2", min(xo_p, xo_l) - 0.2, yob - 0.2, max(xo_p, xo_l) + 0.2, yob + 0.2)
    L.via2(xo_l, yob)
    yot = yC - 1.3
    L.via1(xo_l, yot)
    L.via2(xo_l, yot)
    L.vw("metal3", xo_l, yob, yot, 0.4)
    # VDD
    xv = load.cols[1][0]
    ytop = load.bbox[3] + 1.2
    yv = ytop + 0.2
    xt0 = load.xend + 0.5
    L.r("nwell", load.xend, yC - 0.43, xt0 + 0.6 + 0.43, yC + max(p["lw"], 0.6) + 0.43)
    tap(L, "n", xt0, yC, xt0 + 0.6, yC + max(min(p["lw"], 4), 0.6))
    yvs = yC - 0.6
    L.via1(xv, yvs)
    L.r("metal2", xv - 0.2, yvs - 0.2, xt0 + 0.5, yvs + 0.2)
    L.r("metal1", xt0 + 0.1, yvs - 0.2, xt0 + 0.5, yC + 0.3)
    L.via1(xt0 + 0.3, yvs)
    xrr = xt0 + 0.3
    L.via2(xrr, yvs)
    L.via2(xrr, yv)
    L.vw("metal3", xrr, yvs, yv, 0.4)
    x1 = max(tail_xend, pair.xend, xt0 + 0.6 + 0.43) + 0.5
    # xl = (x for inp branch, x for vbias branch); xr = (x for inn branch, x for out branch)
    xl = xl or (x0, x0)
    xr = xr or (x1, x1)
    L.r("metal2", x0, yv - 0.2, x1, yv + 0.2)
    if units:
        # gate lines of all tail rows joined by a metal3 lane at x0-1; the top one is the branch
        xg = x0 - 1.0
        for row in ua["rows"]:
            L.r("metal2", xg - 0.2, row["gate_y"] - 0.2, x0 + 0.2, row["gate_y"] + 0.2)
            L.via2(xg, row["gate_y"])
        if len(ua["rows"]) > 1:
            L.vw("metal3", xg, ua["rows"][0]["gate_y"], ua["rows"][-1]["gate_y"], 0.4)
        vy = ua["rows"][-1]["gate_y"]
        L.r("metal2", xl[1] - 0.2, vy - 0.2, xg, vy + 0.2)
        P["gnd_ys"] = [row["gnd_y"] for row in ua["rows"]]
        for row in ua["rows"]:
            L.r("metal2", ua["x1"] - 0.2, row["gnd_y"] - 0.2, x1, row["gnd_y"] + 0.2)
    else:
        L.r("metal2", x0, yg - 0.2, x1, yg + 0.2)
        P["gnd_ys"] = [yg]
        vx, vy = gate_via(L, tail, 0, "l")
        L.r("metal2", xl[1] - 0.2, vy - 0.2, vx + 0.2, vy + 0.2)
    ix, iy = gate_via(L, pair, 0, "l")
    L.r("metal2", xl[0] - 0.2, iy - 0.2, ix + 0.2, iy + 0.2)
    nx, ny = gate_via(L, pair, 1, "r")
    L.r("metal2", nx - 0.2, ny - 0.2, xr[0] + 0.2, ny + 0.2)
    L.r("metal2", xo_l - 0.2, yob - 0.2, xr[1] + 0.2, yob + 0.2)
    P.update(vbias_y=vy, inp_y=iy, inn_y=ny, out_y=yob, vdd_y=yv, gnd_y=yg,
             x0=x0, x1=x1, y0=y0, y1=yv + 0.2, xl=xl, xr=xr)
    return P


# ---------------------------------------------------------------------------------------------
def cap_row(L, x0, y0, nf, xg_to, gnd_x_to, segs=None):
    """Row of MOS capacitor fingers (nfet W10/L10), S/D to GND, gates joined.
    segs: list of (start_finger, n_fingers) groups with separate gate strips (default one group).
    Gate strip(s) connected by via1 + metal2 branch at the strip height to x = xg_to (list per seg).
    GND strip (metal2) at y0-1.0 extended to gnd_x_to.  Returns dict."""
    tags = ["G"] * (nf + 1)
    groups = [list(range(s, s + n)) for s, n in (segs or [(0, nf)])]
    d = mos(L, "n", x0 + 1.4, y0, 10.0, 10.0, nf, tags, gate_groups=groups, col_ext=1.2)
    yg = y0 - 1.0
    xa, xb = strip_connect(L, d, "G", yg)
    L.r("metal2", min(xa, gnd_x_to, x0 + 0.1), yg - 0.2, max(xb, gnd_x_to), yg + 0.2)
    tap(L, "p", x0, y0, x0 + 0.6, y0 + 2.0)
    L.r("metal1", x0 + 0.1, yg - 0.2, x0 + 0.5, y0 + 0.3)
    L.via1(x0 + 0.3, yg)
    # p-tap strip under the whole row (every finger within 12 um of a tap), tied to the columns
    tap(L, "p", x0 + 1.4, y0 - 2.1, d.xend, y0 - 1.6)
    for cx, _ in d.cols:
        L.r("metal1", cx - 0.17, y0 - 1.7, cx + 0.17, y0 - 1.15)
    ys = []
    if not isinstance(xg_to, (list, tuple)):
        xg_to = [xg_to] * len(groups)
    for gi, xt in enumerate(xg_to):
        gx, gy = gate_via(L, d, gi, "r")
        L.r("metal2", min(gx, xt) - 0.2, gy - 0.2, max(gx, xt) + 0.2, gy + 0.2)
        ys.append(gy)
    return dict(gate_y=ys, gnd_y=yg, x1=d.xend, top=d.bbox[3])


# ---------------------------------------------------------------------------------------------
def inverter(L, xc, y0, kind_tags=None):
    """Static inverter for the DAC drivers: nfet W0.5/L0.28 at xc-3.2, pfet W1/L0.28 at xc+0.8,
    input on metal3 at x = xc (via stack on both gate strips), output strip (metal2) at y0-1.7.
    Rails: VDD m2 at y0-3.5, GND m2 at y0-2.7 (drawn by caller across the row).
    Returns dict(out_x, out_y, in_y)."""
    n = mos(L, "n", xc - 3.2, y0, 0.5, 0.28, 1, ["G", "O"], col_ext=3.7)
    p = mos(L, "p", xc + 0.8, y0, 1.0, 0.28, 1, ["O", "V"], col_ext=3.7, nwell=False)
    L.r("nwell", xc + 0.8 - 0.43, y0 - 0.43, xc + 3.23, y0 + 1.0 + 0.6 + 0.2)
    # n-tap
    tap(L, "n", xc + 2.3, y0, xc + 2.8, y0 + 1.0)
    L.r("metal1", xc + 2.35, y0 - 3.7, xc + 2.75, y0 + 0.3)
    L.via1(xc + 2.55, y0 - 3.5)
    # p-tap: strip under the row is drawn by the caller; link it to the GND rail here
    L.r("metal1", xc + 3.38, y0 - 4.6, xc + 3.78, y0 - 2.5)
    L.via1(xc + 3.58, y0 - 2.7)
    # rails taps
    L.via1(n.cols[0][0], y0 - 2.7)          # nfet source -> GND
    L.via1(p.cols[1][0], y0 - 3.5)          # pfet source -> VDD
    # output
    yo = y0 - 1.7
    L.via1(n.cols[1][0], yo)
    L.via1(p.cols[0][0], yo)
    L.r("metal2", n.cols[1][0] - 0.2, yo - 0.2, p.cols[0][0] + 0.2, yo + 0.2)
    # input: via1 on both gate strips -> metal2 -> via2 at xc
    gxn, gyn = gate_via(L, n, 0, "l", inset=0.2)
    gxp, gyp = gate_via(L, p, 0, "r", inset=0.2)
    L.r("metal2", gxn - 0.2, gyn - 0.2, xc + 0.2, gyn + 0.2)
    L.r("metal2", xc - 0.2, gyp - 0.2, gxp + 0.2, gyp + 0.2)
    L.r("metal2", xc - 0.2, gyn - 0.2, xc + 0.2, gyp + 0.2)
    L.via2(xc, gyp)
    return dict(out_x=n.cols[1][0], out_y=yo, in_y=min(gyn, gyp), in_ytop=max(gyn, gyp))


def tie(L, xc, y0):
    """Tie-low cell: nfet W0.5/L0.28, drain column exactly at x = xc, source -> GND rail at
    y0-2.8 (m2), gate -> VDD rail (m2) at the gate strip height.  Returns dict."""
    x0 = xc - 0.98
    d = mos(L, "n", x0, y0, 0.5, 0.28, 1, ["G", "O"], col_ext=3.0)
    assert abs(d.cols[1][0] - xc) < 1e-6, d.cols
    L.via1(d.cols[0][0], y0 - 2.8)
    gx, gy = gate_via(L, d, 0, "l", inset=0.2)
    return dict(gate_y=gy, out_x=xc)


def switch_pair(L, xc, y0, w):
    """Current-steering pair for one DAC bit, 2 fingers L=0.5: columns [VDD, dsrc, idac];
    gate0 (dump, bn) at left, gate1 (steer, ui_in) centered at x = xc.
    Column levels (metal2): idac at y0-0.8, VDD at y0-1.6, dsrc pad at y0-2.4."""
    x0 = xc - 1.71
    d = mos(L, "n", x0, y0, w, 0.5, 2, ["V", "D", "I"], gate_groups=[[0], [1]], col_ext=2.6)
    assert abs((d.gates[1][0] + d.gates[1][1]) / 2 - xc) < 0.01
    L.via1(d.cols[2][0], y0 - 0.8)
    L.via1(d.cols[0][0], y0 - 1.6)
    L.via1(d.cols[1][0], y0 - 2.4)
    g0 = d.gates[0]
    g1 = d.gates[1]
    gy = g1[2] + 0.05
    L.via1(xc, gy)
    L.via1(g0[0] + 0.27, gy)
    return dict(d_x=d.cols[1][0], d_y=y0 - 2.4, g_y=gy, g0_x=g0[0] + 0.27, x0=x0, x1=d.xend)


def fixed_switch(L, x0, y0, w):
    """Always-on switch for the fixed DAC current: columns [idac, dsrcf], gate = VDD."""
    d = mos(L, "n", x0, y0, w, 0.5, 1, ["I", "D"], col_ext=2.6)
    L.via1(d.cols[0][0], y0 - 0.8)
    L.via1(d.cols[1][0], y0 - 2.4)
    gx, gy = gate_via(L, d, 0, "l", inset=0.2)
    return dict(d_x=d.cols[1][0], d_y=y0 - 2.4, g_x=gx, g_y=gy, x1=d.xend)


def src_dev(L, x0, y0, w, nf, l=8.0):
    """Current source (nfet L=8): columns alternate GND / D; GND strip at y0-1.6, D strip at
    y0-0.8; gate strip on top.  Returns dict."""
    tags = ["G" if i % 2 == 0 else "D" for i in range(nf + 1)]
    d = mos(L, "n", x0, y0, w, l, nf, tags, col_ext=1.8)
    if nf == 1:
        # one D column only
        pass
    ga, gb = strip_connect(L, d, "G", y0 - 1.6)
    da, db = strip_connect(L, d, "D", y0 - 0.8)
    gx, gy = gate_via(L, d, 0, "r")
    return dict(dev=d, gnd=(ga, gb, y0 - 1.6), dr=(da, db, y0 - 0.8), gate=(gx, gy), x1=d.xend,
                top=d.bbox[3])


# ---------------------------------------------------------------------------------------------
UNIT_W, UNIT_L = 1.0, 8.0          # the unit NMOS current source (netlist UNIT_N)
UA_PITCH = 3.9                     # row pitch of a unit array
UA_SLOT = 4                        # units per slot; a p-tap column sits between slots
UA_GAP = 0.8                       # tap column to diffusion spacing
UA_TAPW = 0.6


def ua_slot_pitch():
    seg = 2 * 0.44 + UA_SLOT * UNIT_L + (UA_SLOT - 1) * 0.52
    return seg + 2 * UA_GAP + UA_TAPW


def unit_array(L, x0, y0, rows):
    """Array of unit NMOS current sources (W1/L8, one device per finger).

    rows: list (bottom to top) of rows; a row is a list of segments (one per slot, left to
    right); a segment is the list of its S/D column tags: 'G' = source (VGND), any other string
    = drain net.  len(tags) - 1 = number of units in the segment (<= UA_SLOT).
    Per row (y = row diffusion bottom):
      metal2 G strip at y-1.6 over the full row (via1 on every G column and on every tap column),
      metal2 drain strip per net at y-0.8 (spanning that net's columns),
      metal2 gate line at gy (via1 on the gate strip of every segment), full row.
    p-tap columns (psd, contact, metal1) between all slots, over the full array height.
    Returns dict(rows=[dict(y, gnd_y, gate_y, d={net: [xa, xb]}, x1)], taps=[x centers], x1,
                 ybot, ytop)."""
    sp = ua_slot_pitch()
    nslot = max(len(r) for r in rows)
    out = dict(rows=[], taps=[])
    ybot = y0 - 1.9
    ytop = y0 + (len(rows) - 1) * UA_PITCH + 1.75
    tapx = [x0 + k * sp for k in range(nslot + 1)]
    for tx in tapx:
        tap(L, "p", tx, ybot, tx + UA_TAPW, ytop)
        out["taps"].append(tx + UA_TAPW / 2)
    x1 = tapx[-1] + UA_TAPW
    for r, segs in enumerate(rows):
        y = y0 + r * UA_PITCH
        d = {}
        gy = None
        for k, tags in enumerate(segs):
            nf = len(tags) - 1
            if nf < 1:
                continue
            xs = tapx[k] + UA_TAPW + UA_GAP
            dev = mos(L, "n", xs, y, UNIT_W, UNIT_L, nf, tags, col_ext=1.8)
            for cx, t in dev.cols:
                if t == "G":
                    L.via1(cx, y - 1.6)
                else:
                    L.via1(cx, y - 0.8)
                    d.setdefault(t, [cx, cx])
                    d[t][0] = min(d[t][0], cx)
                    d[t][1] = max(d[t][1], cx)
            gx, gy = gate_via(L, dev, 0, "r")
        for tx in out["taps"]:
            L.via1(tx, y - 1.6)
        L.r("metal2", x0, y - 1.8, x1, y - 1.4)                 # G strip
        L.r("metal2", x0, gy - 0.2, x1, gy + 0.2)                # gate line
        for t, (xa, xb) in d.items():
            L.r("metal2", xa - 0.2, y - 1.0, xb + 0.2, y - 0.6)  # drain strip
        out["rows"].append(dict(y=y, gnd_y=y - 1.6, gate_y=gy, d_y=y - 0.8, d=d, x1=x1))
    out.update(x1=x1, ybot=ybot, ytop=ytop)
    return out


def unit_rows(n, net, slots_per_row):
    """Row list for unit_array: n units of one drain net, filled slot by slot, G-D-G-D..."""
    rows, row = [], []
    while n > 0:
        k = min(UA_SLOT, n)
        row.append(["G" if i % 2 == 0 else net for i in range(k + 1)])
        n -= k
        if len(row) == slots_per_row:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return rows


def test_ota():
    from lay import Lay
    L = Lay()
    ota(L, 0, 0, dict(pw=6.0, pl=8.0, lw=12.0, ll=8.0, units=7), xl=(-10, -12), xr=(45, 47))
    ota(L, 0, 60, dict(pw=16.0, pl=2.0, lw=1.0, ll=8.0, units=3), xl=(-10, -12), xr=(45, 47))
    return L


def test_ua():
    from lay import Lay
    L = Lay()
    rows = unit_rows(7, "T", 1) + [[["G", "b1", "G", "b0"], ["G", "b2", "G", "b2", "G"]]]
    unit_array(L, 0, 2, rows)
    return L
