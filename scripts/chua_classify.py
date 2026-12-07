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
#   periodic-N       p  the tail of the V1 peak sequence repeats with period N (find_period), and the
#                       periodic part of the run has no lobe switch
#   single-scroll    s  no lobe switch, aperiodic (chaotic, one lobe)
#   double-scroll    D  4 or more lobe switches, aperiodic (chaotic)
#   periodic-window  w  the tail repeats (as for p), and the periodic part of the run switches lobes
#   large-cycle      L  large or rail-limited cycle.  lrule "legacy" (default, the rule of the signed-off
#                       core): V1 > 0.9 Vpp or any node > 1 V from vcm.  lrule "rail" (cores with the V2
#                       limiter, needs vcm and vdd): a node within RAIL_MARGIN of VGND or VDPWR, or V2 above
#                       V2_LARGE peak-to-peak (the tank-dominated large orbit)
#   transient/other  ?  1..3 lobe switches in the window, aperiodic
# A lobe switch is a move of V1 from above +LOBE_TH to below -LOBE_TH around vcm, or back.
CHAOTIC = ("single-scroll", "double-scroll")
PMAX = 120          # longest period (in V1 maxima) that is tested
LOBE_TH = 0.040     # lobe-switch threshold around vcm [V]
RAIL_MARGIN = 0.3   # lrule "rail": a node closer than this to VGND or VDPWR is rail-limited [V]
V2_LARGE = 0.4      # lrule "rail": V2 peak-to-peak of the large orbit [V] (the double scroll stays below ~0.3)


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
    max(1 % of the V1 amplitude, 1 mV).  The tail is the last quarter of the maxima, and at least
    the last 3 * PMAX maxima (the whole window if it has fewer), so the test always includes the end
    of the run: a trajectory that locks onto a periodic orbit late in a long run is reported as
    periodic.  In a window with fewer than 3 * PMAX maxima (the reset and evidence windows), a late
    lock is found only if it covers the whole window.  Only lag-P differences are compared, so a
    spiral that grows or decays slowly over the tail can pass as periodic-1.  Returns (P, i0), where i0
    is the index of the first maximum from which the sequence repeats with period P up to the last
    maximum, or (None, None) if the tail is aperiodic."""
    q = pk[-max(len(pk) // 4, min(len(pk), 3 * PMAX)):]
    tol = max(0.01 * amp, 1e-3)
    for P in range(1, PMAX + 1):
        if len(q) < max(3 * P, 40):
            break
        if np.max(np.abs(q[P:] - q[:-P])) < tol:
            bad = np.nonzero(np.abs(pk[P:] - pk[:-P]) >= tol)[0]
            return P, (int(bad[-1]) + 1 if len(bad) else 0)
    return None, None


def lobe_switches(v1):
    """Number of changes of the hysteretic sign of v1 (threshold +-LOBE_TH around vcm)."""
    state, switches = 0, 0
    for x in v1[:: max(1, len(v1) // 200000)]:
        sg = 1 if x > LOBE_TH else (-1 if x < -LOBE_TH else 0)
        if sg != 0:
            if state != 0 and sg != state:
                switches += 1
            state = sg
    return switches


def classify(t, v1, v2, vl, t0, vcm=None, vdd=None, lrule="legacy"):
    """Classify the trajectory after t0 (signals relative to vcm).

    vcm (mean absolute vcm in the window) and vdd are needed only for lrule "rail"; with the
    default arguments the large-cycle rule of the signed-off core applies (see the class table)."""
    if lrule not in ("legacy", "rail"):
        raise ValueError("lrule must be 'legacy' or 'rail'")
    if lrule == "rail" and (vcm is None or vdd is None):
        raise ValueError("lrule 'rail' needs vcm and vdd")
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
    if lrule == "legacy":
        res["rail"] = bool(max(abs(v1).max(), abs(v2).max(), abs(vl).max()) > 1.0)
        large = amp > 0.9 or res["rail"]
    else:
        hi = max(v1.max(), v2.max(), vl.max()) + vcm
        lo = min(v1.min(), v2.min(), vl.min()) + vcm
        res["rail"] = bool(hi > vdd - RAIL_MARGIN or lo < RAIL_MARGIN)
        large = res["rail"] or res["v2pp"] > V2_LARGE
    res["lrule"] = lrule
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
    switches = lobe_switches(v1)
    res["switches"] = switches
    tu = np.linspace(t[0], t[-1], min(len(t), 400000))
    vu = np.interp(tu, t, v1)
    pk, tp = peaks(tu, vu)
    res["npeaks"] = int(len(pk))
    per, i0 = find_period(pk, amp) if len(pk) >= 40 else (None, None)
    res["period"] = per
    if per:
        # time from which the orbit repeats up to the end of the run, and the lobe switches on it:
        # a run that switches lobes and then locks onto a one-lobe orbit is periodic-N, not a window
        res["periodic_from_s"] = float(tp[i0])
        res["switches_periodic"] = lobe_switches(v1[t >= tp[i0]])
        k = (len(pk) - i0 - 1) // per
        if k >= 1:
            res["f_orbit_hz"] = float(k / (tp[i0 + k * per] - tp[i0]))
    if large:
        res["cls"] = "large-cycle"
    elif per and len(pk) > 3:
        res["cls"] = "periodic-window" if res["switches_periodic"] > 0 else "periodic-%d" % per
    elif switches >= 4:
        res["cls"] = "double-scroll"
    elif switches == 0 and len(pk) > 3:
        res["cls"] = "single-scroll"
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
