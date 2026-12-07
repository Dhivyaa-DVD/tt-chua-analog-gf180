"""Tiny layout library: emits a magic Tcl script (gf180mcuD tech) from Python geometry.

All coordinates in microns, snapped to the 5 nm grid.  Contacts / vias are painted after all
other layers (magic contact types include their metals).  Geometry rules follow the gf180mcuD
magic DRC deck (values in comments).
"""

GRID = 0.005


def sn(v):
    return round(round(v / GRID) * GRID, 3)


# ---- rule constants (um) -------------------------------------------------------------------
CO = 0.23          # contact (ndc/pdc/psc/nsc/pc) drawn size
CO_SP = 0.24       # contact spacing (diff contacts) - magic arrays cuts itself
DIFF_CO = 0.065    # diff surround of contact
CO_GATE = 0.145    # diff contact to gate
GATE_EXT = 0.22    # poly endcap over diffusion
SD_END = 0.44      # diffusion beyond outermost gate (0.145 + 0.23 + 0.065)
GATE_PITCH_ADD = 0.52
M1W = 0.23
M1S = 0.23
V1 = 0.26
V2 = 0.28
V3 = 0.28
PAD = 0.40         # metal landing pad around vias (area 0.16 > 0.1444 min)
NW_PDIFF = 0.43    # nwell enclosure of pdiff
NW_NDIFF = 0.43    # nwell spacing to ndiff
NW_TAP = 0.12      # nwell enclosure of n-tap / spacing to p-tap
DUM_SP = 0.10      # end dummy poly to diffusion (PL.5a): dummy edge 0.54 from the outer gate, the
                   # gate-to-gate spacing inside the device is 0.52
DEVICES = []       # placement record of every MOS drawn: dict(kind, x0, y0, w, l, nf, tags, dummies, group)
GROUP = [None]     # current matching-group label (set by the caller around a placement)


class Lay:
    def __init__(self):
        self.base = []      # (layer, box)
        self.cuts = []      # contact/via layers painted last
        self.labels = []    # (text, layer, box, port spec)

    # -- primitives
    def r(self, layer, x0, y0, x1, y1):
        x0, x1 = sorted((sn(x0), sn(x1)))
        y0, y1 = sorted((sn(y0), sn(y1)))
        if x1 - x0 <= 0 or y1 - y0 <= 0:
            raise ValueError(f"empty rect {layer} {x0} {y0} {x1} {y1}")
        tgt = self.cuts if layer in CUT_LAYERS else self.base
        tgt.append((layer, (x0, y0, x1, y1)))

    def hw(self, layer, x0, x1, y, w):
        """horizontal wire centered on y"""
        self.r(layer, min(x0, x1) - 0, y - w / 2, max(x0, x1), y + w / 2)

    def vw(self, layer, x, y0, y1, w):
        self.r(layer, x - w / 2, min(y0, y1), x + w / 2, max(y0, y1))

    def label(self, text, layer, x0, y0, x1, y1, port=None):
        self.labels.append((text, layer, (sn(x0), sn(y0), sn(x1), sn(y1)), port))

    # -- vias (centered at x,y)
    def via1(self, x, y):
        h = PAD / 2
        self.r("metal1", x - h, y - h, x + h, y + h)
        self.r("metal2", x - h, y - h, x + h, y + h)
        self.r("via1", x - V1 / 2, y - V1 / 2, x + V1 / 2, y + V1 / 2)

    def via2(self, x, y):
        h = PAD / 2
        self.r("metal2", x - h, y - h, x + h, y + h)
        self.r("metal3", x - h, y - h, x + h, y + h)
        self.r("via2", x - V2 / 2, y - V2 / 2, x + V2 / 2, y + V2 / 2)

    def via3(self, x, y):
        h = PAD / 2
        self.r("metal3", x - h, y - h, x + h, y + h)
        self.r("metal4", x - h, y - h, x + h, y + h)
        self.r("via3", x - V3 / 2, y - V3 / 2, x + V3 / 2, y + V3 / 2)

    def via(self, x, y, frm, to):
        """stack of vias from metal level frm to level to (1..4)"""
        for lv in range(min(frm, to), max(frm, to)):
            [self.via1, self.via2, self.via3][lv - 1](x, y)

    def via_array(self, lv, x0, y0, x1, y1, pitch=0.8):
        """array of vias of level lv (1..3) inside the box, metals covering the box"""
        lo, hi = f"metal{lv}", f"metal{lv+1}"
        self.r(lo, x0, y0, x1, y1)
        self.r(hi, x0, y0, x1, y1)
        nx = max(1, int((x1 - x0 - PAD) / pitch) + 1)
        ny = max(1, int((y1 - y0 - PAD) / pitch) + 1)
        sx = (x1 - x0 - (nx - 1) * pitch) / 2
        sy = (y1 - y0 - (ny - 1) * pitch) / 2
        f = [self.via1, self.via2, self.via3][lv - 1]
        for i in range(nx):
            for j in range(ny):
                f(x0 + sx + i * pitch, y0 + sy + j * pitch)

    # -- output
    def tcl(self, cell):
        out = [f"load {cell} -silent", "box values 0 0 0 0", "snap internal"]
        order = ["nwell", "ndiff", "pdiff", "psd", "nsd", "poly", "nhighres",
                 "metal1", "metal2", "metal3", "metal4"]
        groups = {}
        for layer, b in self.base:
            groups.setdefault(layer, []).append(b)
        for layer in order + sorted(set(groups) - set(order)):
            for b in groups.get(layer, []):
                out.append("box %.3fum %.3fum %.3fum %.3fum" % b)
                out.append(f"paint {layer}")
        corder = ["ndc", "pdc", "psc", "nsc", "pc", "via1", "via2", "via3"]
        cg = {}
        for layer, b in self.cuts:
            cg.setdefault(layer, []).append(b)
        for layer in corder:
            for b in cg.get(layer, []):
                out.append("box %.3fum %.3fum %.3fum %.3fum" % b)
                out.append(f"paint {layer}")
        for text, layer, b, port in self.labels:
            out.append("box %.3fum %.3fum %.3fum %.3fum" % b)
            out.append(f"label {text} FreeSans 0.1u -{layer}")
            if port:
                out.append(f"port make")
                use, cls = port
                out.append(f"port use {use}")
                out.append(f"port class {cls}")
        return "\n".join(out) + "\n"


CUT_LAYERS = {"ndc", "pdc", "psc", "nsc", "pc", "via1", "via2", "via3"}


# ---------------------------------------------------------------------------------------------
class Dev:
    """Result of a MOS placement: column x centers with their net tag, gate strips, bbox."""

    def __init__(self):
        self.cols = []      # (x, tag)
        self.gates = []     # (x0, x1, y) of gate m1 strip(s); one per gate group
        self.bbox = None
        self.y0 = self.y1 = None
        self.col_bot = None  # bottom y of the S/D m1 columns (for vias)


def mos(L, kind, x0, y0, w, l, nf, tags, gate_groups=None, col_ext=1.0, nwell=True, dummy=False):
    """Draw a multi-finger MOS with horizontal diffusion starting at (x0,y0).

    tags: list of nf+1 net tags for the S/D columns (left to right).
    gate_groups: list of lists of finger indices whose gate contacts are joined in one m1 strip
                 (default: all fingers joined).
    S/D metal1 columns extend col_ext below the diffusion so vias can land there.
    Gate poly contacts sit above the diffusion; joined by metal1 strips.
    dummy: an end dummy (poly of the gate length, no diffusion, floating) at both ends, DUM_SP
    outside the diffusion; d.dx0 / d.dx1 = outer x of the dummies (= diffusion ends without).
    All gates are vertical poly (one orientation); every placement is recorded in DEVICES.
    """
    assert len(tags) == nf + 1
    d = Dev()
    diff = "ndiff" if kind == "n" else "pdiff"
    dc = "ndc" if kind == "n" else "pdc"
    xs = []  # gate left edges
    x = x0 + SD_END
    for i in range(nf):
        xs.append(x)
        x += l + GATE_PITCH_ADD
    xend = xs[-1] + l + SD_END
    L.r(diff, x0, y0, xend, y0 + w)
    d.dx0, d.dx1 = x0, xend
    if dummy:
        d.dx0, d.dx1 = x0 - DUM_SP - l, xend + DUM_SP + l
        L.r("poly", d.dx0, y0 - GATE_EXT, x0 - DUM_SP, y0 + w + GATE_EXT)
        L.r("poly", xend + DUM_SP, y0 - GATE_EXT, d.dx1, y0 + w + GATE_EXT)
    DEVICES.append(dict(kind=kind, x0=sn(x0), y0=sn(y0), x1=sn(xend), w=w, l=l, nf=nf, tags=list(tags),
                        gates=[sn(g) for g in xs], dummies=dummy, group=GROUP[0]))
    # columns
    cxs = [x0 + DIFF_CO + CO / 2] + [g + l + CO_GATE + CO / 2 for g in xs]
    cxs[-1] = xend - DIFF_CO - CO / 2
    ctop = y0 + w - DIFF_CO
    cbot = y0 + DIFF_CO
    colbot = y0 - col_ext
    for cx, t in zip(cxs, tags):
        L.r(dc, cx - CO / 2, cbot, cx + CO / 2, ctop)
        L.r("metal1", cx - 0.17, colbot, cx + 0.17, ctop + 0.055)
        d.cols.append((cx, t))
    # gates
    pcb = y0 + w + 0.30
    pct = pcb + CO
    for g in xs:
        L.r("poly", g, y0 - GATE_EXT, g + l, y0 + w)
        if l >= 0.36:
            L.r("poly", g, y0 + w, g + l, pct + 0.065)
            L.r("pc", g + 0.065, pcb, g + l - 0.065, pct)
        else:
            c = g + l / 2
            L.r("poly", g, y0 + w, g + l, pcb - 0.065)
            L.r("poly", c - 0.18, pcb - 0.065, c + 0.18, pct + 0.065)
            L.r("pc", c - CO / 2, pcb, c + CO / 2, pct)
    if gate_groups is None:
        gate_groups = [list(range(nf))]
    for grp in gate_groups:
        gl = min(xs[i] for i in grp)
        gr = max(xs[i] + l for i in grp)
        if l < 0.36:
            gl = min(xs[i] + l / 2 - 0.18 for i in grp)
            gr = max(xs[i] + l / 2 + 0.18 for i in grp)
        L.r("metal1", gl - 0.02, pcb - 0.035, gr + 0.02, pct + 0.035)
        d.gates.append((gl - 0.02, gr + 0.02, (pcb + pct) / 2))
    ytop = pct + 0.065
    if kind == "p" and nwell:
        L.r("nwell", x0 - NW_PDIFF, y0 - NW_PDIFF, xend + NW_PDIFF, max(y0 + w + NW_PDIFF, ytop + 0.1))
    d.bbox = (x0, colbot, xend, ytop)
    d.y0, d.y1 = y0, y0 + w
    d.col_bot = colbot
    d.xend = xend
    return d


def tap(L, kind, x0, y0, x1, y1):
    """Substrate (kind 'p': psd in p-sub) or well (kind 'n': nsd, caller provides nwell) tap strip
    with contact row and metal1 cover."""
    diff = "psd" if kind == "p" else "nsd"
    c = "psc" if kind == "p" else "nsc"
    L.r(diff, x0, y0, x1, y1)
    L.r(c, x0 + DIFF_CO, y0 + DIFF_CO, x1 - DIFF_CO, y1 - DIFF_CO)
    L.r("metal1", x0 + DIFF_CO - 0.055, y0 + DIFF_CO - 0.035, x1 - DIFF_CO + 0.055, y1 - DIFF_CO + 0.035)


def hires(L, x0, y0, w, length):
    """Vertical ppolyf_u_1k resistor; body from y0 to y0+length; returns (bottom_term, top_term)
    as (x, y) centers of the metal1 contact heads."""
    head = 0.61
    L.r("nhighres", x0, y0, x0 + w, y0 + length)
    L.r("poly", x0, y0 - head, x0 + w, y0)
    L.r("poly", x0, y0 + length, x0 + w, y0 + length + head)
    # contacts 0.315 from body
    cb0 = y0 - 0.315 - CO
    ct0 = y0 + length + 0.315
    L.r("pc", x0 + 0.065, cb0, x0 + w - 0.065, cb0 + CO)
    L.r("pc", x0 + 0.065, ct0, x0 + w - 0.065, ct0 + CO)
    L.r("metal1", x0 + 0.01, cb0 - 0.035, x0 + w - 0.01, cb0 + CO + 0.035)
    L.r("metal1", x0 + 0.01, ct0 - 0.035, x0 + w - 0.01, ct0 + CO + 0.035)
    return (x0 + w / 2, cb0 + CO / 2), (x0 + w / 2, ct0 + CO / 2)


def hires_h(L, x0, y0, w, length):
    """Horizontal ppolyf_u_1k resistor (hires() rotated by 90 degrees); body from x0 to x0+length,
    width w in y; returns (left_term, right_term) as (x, y) centers of the metal1 contact heads."""
    head = 0.61
    L.r("nhighres", x0, y0, x0 + length, y0 + w)
    L.r("poly", x0 - head, y0, x0, y0 + w)
    L.r("poly", x0 + length, y0, x0 + length + head, y0 + w)
    cl0 = x0 - 0.315 - CO
    cr0 = x0 + length + 0.315
    L.r("pc", cl0, y0 + 0.065, cl0 + CO, y0 + w - 0.065)
    L.r("pc", cr0, y0 + 0.065, cr0 + CO, y0 + w - 0.065)
    L.r("metal1", cl0 - 0.035, y0 + 0.01, cl0 + CO + 0.035, y0 + w - 0.01)
    L.r("metal1", cr0 - 0.035, y0 + 0.01, cr0 + CO + 0.035, y0 + w - 0.01)
    return (cl0 + CO / 2, y0 + w / 2), (cr0 + CO / 2, y0 + w / 2)
