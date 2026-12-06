"""Trajectory classifier for the Chua oscillator simulations.

classify() puts one transient run in one behavior class from V1, V2 and VL (each relative to vcm)
after the settling time t0.  The module has no simulator or PDK code: sim_chua.py, reset_tests.py
and the classifier self-test (sim_chua.py selftest, fixtures in sim/fixtures/) all use it.
"""
import numpy as np


# Classes (short codes used by report_sweep.py):
#   fixed-point      .  V1 peak-to-peak < 5 mV over the whole window
#   stopped          x  V1 moves by 5 mV or more in the window, but by less than 5 mV in the last
#                       10 % of it: the trajectory has come to rest (tested before periodicity)
#   periodic-N       p  one lobe, the V1 peak sequence repeats with period N
#   single-scroll    s  one lobe, aperiodic (chaotic)
#   double-scroll    D  lobe switching, aperiodic (chaotic)
#   periodic-window  w  lobe switching, but the peak sequence repeats exactly (small periodic orbit)
#   large-cycle      L  rail-limited two-lobe limit cycle (V1 > 0.9 Vpp or any node > 1 V from vcm)
#   transient/other  ?  1..3 lobe switches in the window
# A lobe switch is a move of V1 from above +LOBE_TH to below -LOBE_TH around vcm, or back.
CHAOTIC = ("single-scroll", "double-scroll")
PMAX = 120          # longest period (in V1 maxima) that is tested
LOBE_TH = 0.040     # lobe-switch threshold around vcm [V]


def peaks(tu, vu):
    """Local maxima of v1 on a uniform grid, refined by parabolic interpolation."""
    i = np.where((vu[1:-1] > vu[:-2]) & (vu[1:-1] >= vu[2:]))[0] + 1
    y0, y1, y2 = vu[i - 1], vu[i], vu[i + 1]
    den = y0 - 2 * y1 + y2
    with np.errstate(divide="ignore", invalid="ignore"):
        d = np.where(den != 0, 0.5 * (y0 - y2) / den, 0.0)
    return y1 - 0.25 * (y0 - y2) * d, tu[i]


def find_period(pk, amp):
    """Smallest P <= PMAX such that the tail of the peak sequence repeats with period P to within
    max(1 % of the V1 amplitude, 1 mV).  None if aperiodic.  The tail is the last quarter of the
    maxima, and at least the last 3 * PMAX maxima, so the test always includes the end of the run:
    a trajectory that locks onto a periodic orbit late in the run is reported as periodic."""
    q = pk[-max(len(pk) // 4, min(len(pk), 3 * PMAX)):]
    tol = max(0.01 * amp, 1e-3)
    for P in range(1, PMAX + 1):
        if len(q) < max(3 * P, 40):
            break
        if np.max(np.abs(q[P:] - q[:-P])) < tol:
            return P
    return None


def classify(t, v1, v2, vl, t0):
    """Classify the trajectory after t0 (signals relative to vcm)."""
    m = t >= t0
    t, v1, v2, vl = t[m], v1[m], v2[m], vl[m]
    if len(t) < 100:
        return dict(cls="error")
    res = {}
    amp = float(np.ptp(v1))
    res["v1pp"] = amp
    res["v2pp"] = float(np.ptp(v2))
    res["vlpp"] = float(np.ptp(vl))
    res["v1min"], res["v1max"] = float(v1.min()), float(v1.max())
    res["rail"] = bool(max(abs(v1).max(), abs(v2).max(), abs(vl).max()) > 1.0)
    if amp < 5e-3:
        res.update(cls="fixed-point", switches=0, period=None)
        return res
    # tail of the window: a trajectory at rest has a constant peak sequence, which the periodicity
    # test would accept as period 1, so test for it first
    tail = t >= t[-1] - 0.1 * (t[-1] - t[0])
    res["v1pp_tail"] = float(np.ptp(v1[tail]))
    res["v1_tail_mean"] = float(v1[tail].mean())
    if res["v1pp_tail"] < 5e-3:
        res.update(cls="stopped", switches=None, period=None)
        return res
    # lobe switching: hysteretic sign of v1, fixed threshold of +-40 mV around vcm.  A threshold
    # relative to the peak excursion counted the dips of a single scroll across vcm as switches.
    th = LOBE_TH
    state, switches = 0, 0
    for x in v1[:: max(1, len(v1) // 200000)]:
        sg = 1 if x > th else (-1 if x < -th else 0)
        if sg != 0:
            if state != 0 and sg != state:
                switches += 1
            state = sg
    res["switches"] = switches
    tu = np.linspace(t[0], t[-1], min(len(t), 400000))
    vu = np.interp(tu, t, v1)
    pk, tp = peaks(tu, vu)
    res["npeaks"] = int(len(pk))
    per = find_period(pk, amp) if len(pk) >= 40 else None
    res["period"] = per
    if per:
        n = len(pk) - max(len(pk) // 4, min(len(pk), 3 * PMAX))
        k = (len(pk) - n - 1) // per
        if k >= 1:
            res["f_orbit_hz"] = float(k / (tp[n + k * per] - tp[n]))
    if amp > 0.9 or res["rail"]:
        res["cls"] = "large-cycle"
    elif switches >= 4:
        res["cls"] = "periodic-window" if per else "double-scroll"
    elif switches == 0 and len(pk) > 3:
        res["cls"] = ("periodic-%d" % per) if per else "single-scroll"
    else:
        res["cls"] = "transient/other"
    # dominant spectral line of v1 (spiral frequency)
    sp = np.abs(np.fft.rfft((vu - vu.mean()) * np.hanning(len(vu))))
    fr = np.fft.rfftfreq(len(vu), tu[1] - tu[0])
    res["fpeak_hz"] = float(fr[1 + np.argmax(sp[1:])])
    hf = fr > 50e3
    res["fspec_hz"] = float(fr[hf][np.argmax(sp[hf])]) if hf.any() else None   # spiral line
    # mean spiral frequency: V1 maxima per second
    res["fspiral_hz"] = float(len(pk) / (t[-1] - t[0]))
    return res
