#!/usr/bin/env python3
"""Evidence plots + numbers from the kept runs of scripts/evidence_sims.sh.
usage: plot_evidence.py [prefix=ev]   (ev: schematic netlist; px: extracted netlist, evidence_sims.sh --netlist pex)
writes sim/evidence/*.png, *.csv and evidence_<prefix>.json"""
import sys, os, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from chua_classify import LOBE_TH  # noqa: E402
RUNS = os.path.join(ROOT, "sim", "runs")
OUT = os.path.join(ROOT, "sim", "evidence")
os.makedirs(OUT, exist_ok=True)
pre = sys.argv[1] if len(sys.argv) > 1 else "ev"


def load(tag):
    d = np.load(os.path.join(RUNS, tag, "out.npy")).astype(float)
    return dict(t=d[:, 0], v1=d[:, 1] - d[:, 4], v2=d[:, 2] - d[:, 4], vl=d[:, 3] - d[:, 4],
                vcm=d[:, 4], ua0=d[:, 5], ua1=d[:, 6], ua2=d[:, 7], ua3=d[:, 8], idd=-d[:, 10],
                res=json.load(open(os.path.join(RUNS, tag, "result.json"))))


def lobe_switches(t, v1, t0, h=LOBE_TH):
    s, cnt, times = 0, 0, []
    for ti, x in zip(t, v1):
        if ti < t0:
            continue
        n = 1 if x > h else (-1 if x < -h else s)
        if s and n != s:
            cnt += 1
            times.append(ti)
        s = n
    return cnt, times


ev = {}
nom = load(f"{pre}_nom128")
t, v1 = nom["t"], nom["v1"]
t0 = 1e-3
m = t >= t0
n_sw, _ = lobe_switches(t, v1, t0)
ev["nominal"] = dict(code=128, window_ms=[1.0, t[-1] * 1e3], lobe_switches=n_sw,
                     v1_min=float(v1[m].min()), v1_max=float(v1[m].max()),
                     v2_min=float(nom["v2"][m].min()), v2_max=float(nom["v2"][m].max()),
                     vl_min=float(nom["vl"][m].min()), vl_max=float(nom["vl"][m].max()),
                     ua0_min=float(nom["ua0"][m].min()), ua0_max=float(nom["ua0"][m].max()),
                     idd_uA=float(np.mean(nom["idd"][m]) * 1e6), cls=nom["res"]["cls"],
                     fspec_khz_classifier_window=nom["res"].get("fspec_hz", 0) / 1e3)
# bias point with rst_n low (operating point run), if it was made
if os.path.exists(os.path.join(RUNS, f"{pre}_op128", "result.json")):
    op = json.load(open(os.path.join(RUNS, f"{pre}_op128", "result.json")))
    ev["op128"] = dict(vbn=op["vbn"], vcm=op["vcm"], idd_uA=op["idd"] * 1e6, dv1=op["dv1"], dv2=op["dv2"], dvl=op["dvl"])
# bounded: split the window into halves, compare envelopes
h1, h2 = m & (t < (t0 + t[-1]) / 2), t >= (t0 + t[-1]) / 2
ev["nominal"]["bounded"] = dict(first_half_pp=float(np.ptp(v1[h1])), second_half_pp=float(np.ptp(v1[h2])))
fig, ax = plt.subplots(2, 2, figsize=(13, 8))
ax[0, 0].plot(t * 1e3, nom["v1"], lw=0.4, label="V1-vcm")
ax[0, 0].plot(t * 1e3, nom["v2"], lw=0.4, label="V2-vcm")
ax[0, 0].plot(t * 1e3, nom["vl"], lw=0.4, label="VL-vcm (iL proxy)")
ax[0, 0].set_xlabel("t [ms]"); ax[0, 0].set_ylabel("V"); ax[0, 0].legend(fontsize=7)
ax[0, 0].set_title(f"code 128: {n_sw} lobe switches in {t[-1]*1e3-1:.0f} ms")
ax[0, 1].plot(t * 1e3, nom["ua0"], lw=0.4, label="ua[0]")
ax[0, 1].plot(t * 1e3, nom["ua1"], lw=0.4, label="ua[1]")
ax[0, 1].plot(t * 1e3, nom["ua2"], lw=0.4, label="ua[2]")
ax[0, 1].plot(t * 1e3, nom["ua3"], lw=0.8, label="ua[3] (vbn)")
ax[0, 1].set_xlabel("t [ms]"); ax[0, 1].legend(fontsize=7); ax[0, 1].set_title("analog pins (with pad load)")
ax[1, 0].plot(v1[m], nom["v2"][m], lw=0.2); ax[1, 0].set_xlabel("V1 [V]"); ax[1, 0].set_ylabel("V2 [V]")
ax[1, 0].set_title("double scroll V1-V2")
ax[1, 1].plot(v1[m], nom["vl"][m], lw=0.2); ax[1, 1].set_xlabel("V1 [V]"); ax[1, 1].set_ylabel("VL [V]")
ax[1, 1].set_title("V1-VL")
fig.suptitle(f"{pre}: transistor-level Chua, typical 27 C, code 128")
fig.tight_layout(); fig.savefig(os.path.join(OUT, f"{pre}_nominal_128.png"), dpi=110); plt.close(fig)
k = slice(None, None, 10)
np.savetxt(os.path.join(OUT, f"{pre}_nominal_128.csv"),
           np.column_stack([t[k], nom["v1"][k], nom["v2"][k], nom["vl"][k], nom["ua0"][k], nom["ua1"][k], nom["ua2"][k]]),
           delimiter=",", header="t,v1-vcm,v2-vcm,vl-vcm,ua0,ua1,ua2", fmt="%.6e")

# sensitivity to initial conditions: run A has a zero-amplitude kick source and run B a 1 nA x 100 ns
# kick into v1 at TK, on the attractor.  Both runs have the same time-step breakpoints, so they are
# identical before TK.  A periodic control code gets the same kick and must not diverge.
TK = 4e-3


def sens(tag_a, tag_b):
    A, B = load(tag_a), load(tag_b)
    n = min(len(A["t"]), len(B["t"]))
    tt = A["t"][:n]
    va, vb = A["v1"][:n], np.interp(tt, B["t"], B["v1"])
    dv = np.abs(va - vb)
    idx = np.where((tt > TK) & (dv > 0.1))[0]
    tdiv = float(tt[idx[0]] - TK) if len(idx) else None
    early = (tt > TK + 2e-6) & (tt < TK + 20e-6)
    late = (tt >= TK + 1e-3) & (tt <= TK + 2e-3)
    return dict(tt=tt, va=va, vb=vb, dv=dv, tdiv=tdiv, res=dict(
        cls=A["res"]["cls"], kick_time_ms=TK * 1e3,
        max_dv_before_kick_V=float(dv[tt < TK].max()),
        dv_after_kick_V=float(np.median(dv[early])),
        t_diverge_100mV_after_kick_ms=tdiv * 1e3 if tdiv else None,
        max_dv_after_kick_V=float(dv[tt > TK].max()),
        corr_v1_1_to_2ms_after_kick=float(np.corrcoef(va[late], vb[late])[0, 1]),
        window_end_ms=float(tt[-1] * 1e3)))


S = sens(f"{pre}_nom128", f"{pre}_nom128_kick")
C = sens(f"{pre}_ctl040", f"{pre}_ctl040_kick")
ev["sensitivity"] = dict(kick="1 nA x 100 ns into v1 at %.0f ms, on the attractor (0.1 fC: 25 uV on C1 = 4 pF; "
                              "dv_after_kick_V is the measured median |dV1| 2-20 us after the kick)" % (TK * 1e3),
                         code128=S["res"], control_code40=C["res"])
fig, ax = plt.subplots(3, 1, figsize=(12, 9))
w = (S["tt"] > TK - 0.1e-3) & (S["tt"] < TK + 1e-3)
ax[0].plot((S["tt"][w] - TK) * 1e3, S["va"][w], lw=0.6, label="run A (no kick)")
ax[0].plot((S["tt"][w] - TK) * 1e3, S["vb"][w], lw=0.6, label="run B (1 nA x 100 ns kick)", alpha=0.8)
ax[0].set_ylabel("V1-vcm [V]"); ax[0].legend(fontsize=8)
ax[0].set_title(f"code 128 ({S['res']['cls']}): kick at {TK*1e3:.0f} ms on the attractor")
for d, lab in ((S, "code 128"), (C, f"control code 40 ({C['res']['cls']})")):
    m = d["tt"] > TK - 0.1e-3
    ax[1].semilogy((d["tt"][m] - TK) * 1e3, np.maximum(d["dv"][m], 1e-9), lw=0.5, label=lab)
ax[1].axhline(0.1, color="r", lw=0.5)
if S["tdiv"]:
    ax[1].axvline(S["tdiv"] * 1e3, color="r", lw=0.5)
ax[1].set_xlabel("t - t_kick [ms]"); ax[1].set_ylabel("|V1A - V1B| [V]"); ax[1].legend(fontsize=8)
w = (C["tt"] > TK - 0.1e-3) & (C["tt"] < TK + 0.2e-3)
ax[2].plot((C["tt"][w] - TK) * 1e3, C["va"][w], lw=0.6, label="control A")
ax[2].plot((C["tt"][w] - TK) * 1e3, C["vb"][w], lw=0.6, label="control B (kick)", alpha=0.8)
ax[2].set_xlabel("t - t_kick [ms]"); ax[2].set_ylabel("V1-vcm [V]"); ax[2].legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(OUT, f"{pre}_sensitivity.png"), dpi=110); plt.close(fig)

if True:   # the same evidence set for both netlists (prefix ev or px)
    # code change during chaos
    ev["code_change"] = {}
    fig, ax = plt.subplots(3, 2, figsize=(13, 10), gridspec_kw=dict(width_ratios=[2.2, 1]))
    for row, tag in enumerate([f"{pre}_sw128_160", f"{pre}_sw128_100"]):
        r = load(tag)
        ts = 2.5e-3
        a, b = lobe_switches(r["t"], r["v1"], 1e-3)[1], None
        pre_sw = len([x for x in a if x < ts]); post_sw = len([x for x in a if x >= ts])
        mpost = r["t"] > ts + 0.1e-3
        ev["code_change"][tag] = dict(t_switch_ms=2.5, lobe_switches_before=pre_sw, lobe_switches_after=post_sw,
                                      v1pp_after=float(np.ptp(r["v1"][mpost])), cls_after=r["res"]["cls"],
                                      rail_after=bool(r["res"].get("rail")))
        ax[row, 0].plot(r["t"] * 1e3, r["v1"], lw=0.4)
        ax[row, 0].axvline(2.5, color="r", lw=0.8)
        ax[row, 0].set_title(f"{tag}: code switches at 2.5 ms (red); lobe switches before/after: {pre_sw}/{post_sw}")
        ax[row, 0].set_ylabel("V1-vcm [V]")
        mb = (r["t"] > 1e-3) & (r["t"] < ts)
        ax[row, 1].plot(r["v1"][mb], r["v2"][mb], lw=0.2, label="before")
        ax[row, 1].plot(r["v1"][mpost], r["v2"][mpost], lw=0.2, label="after", alpha=0.7)
        ax[row, 1].legend(fontsize=7); ax[row, 1].set_xlabel("V1"); ax[row, 1].set_ylabel("V2")
    r = load(f"{pre}_sw128_160")
    w = (r["t"] > 2.49e-3) & (r["t"] < 2.53e-3)
    ax[2, 0].plot(r["t"][w] * 1e6, r["v1"][w], label="V1-vcm")
    ax[2, 0].plot(r["t"][w] * 1e6, r["v2"][w], label="V2-vcm")
    ax[2, 0].axvline(2500, color="r", lw=0.8)
    ax[2, 0].set_xlabel("t [us]"); ax[2, 0].legend(fontsize=7); ax[2, 0].set_title("zoom: 128->160 transition (no glitch)")
    ax[2, 1].axis("off")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, f"{pre}_code_change.png"), dpi=110); plt.close(fig)

    # start-up
    ev["startup"] = {}
    fig, ax = plt.subplots(2, 2, figsize=(13, 8))
    for i, tag in enumerate([f"{pre}_nom128", f"{pre}_start_slowramp", f"{pre}_start_noreset", f"{pre}_start_noreset_ss_m40"]):
        r = load(tag)
        a_ = ax.flat[i]
        a_.plot(r["t"] * 1e3, r["v1"] + r["vcm"], lw=0.4, label="V1")
        a_.plot(r["t"] * 1e3, r["vcm"], lw=0.8, label="vcm")
        a_.plot(r["t"] * 1e3, r["ua3"], lw=0.8, label="vbn (ua[3])")
        a_.plot(r["t"] * 1e3, r["idd"] * 1e3, lw=0.8, label="IDD [mA]")
        a_.set_title(f"{tag}: {r['res']['cls']}"); a_.legend(fontsize=7); a_.set_xlabel("t [ms]")
        ev["startup"][tag] = dict(cls=r["res"]["cls"], rail=bool(r["res"].get("rail")), v1pp=r["res"]["v1pp"],
                                  idd_max_mA=float(r["idd"].max() * 1e3), idd_end_uA=float(r["idd"][-1] * 1e6),
                                  vcm_end=float(r["vcm"][-1]), vbn_end=float(r["ua3"][-1]))
    for tag in [f"{pre}_start_noreset_ff_85"]:
        r = load(tag)
        ev["startup"][tag] = dict(cls=r["res"]["cls"], rail=bool(r["res"].get("rail")), v1pp=r["res"]["v1pp"],
                                  idd_max_mA=float(r["idd"].max() * 1e3), idd_end_uA=float(r["idd"][-1] * 1e6))
    fig.tight_layout(); fig.savefig(os.path.join(OUT, f"{pre}_startup.png"), dpi=110); plt.close(fig)

    # glitchy multi-bit transitions and a chattering LSB
    ev["glitch"] = {}
    gl = [(f"{pre}_glitch_via0_1u", "127->128 via code 0 for 1 us"), (f"{pre}_glitch_via255_1u", "128->127 via code 255 for 1 us"),
          (f"{pre}_glitch_via0_50n", "127->128 via code 0 for 50 ns"), (f"{pre}_chatter_bit0", "128<->129 at 1 MHz from 2.5 ms")]
    fig, ax = plt.subplots(len(gl), 2, figsize=(13, 3.0 * len(gl)), gridspec_kw=dict(width_ratios=[2.2, 1]))
    for row, (tag, what) in enumerate(gl):
        r = load(tag)
        ts = 2.5e-3
        sw = lobe_switches(r["t"], r["v1"], 1e-3)[1]
        pre_sw = len([x for x in sw if x < ts]); post_sw = len([x for x in sw if x >= ts])
        mz = (r["t"] > ts - 10e-6) & (r["t"] < ts + 40e-6)
        mpost = r["t"] > ts + 0.1e-3
        # largest step of V1 within 2 us of the transition, compared with the normal slew over 2 us
        mw = (r["t"] >= ts) & (r["t"] <= ts + 2e-6)
        mref = (r["t"] >= ts - 102e-6) & (r["t"] <= ts - 2e-6)
        dt = r["t"][1] - r["t"][0]
        k2 = max(1, int(round(2e-6 / dt)))
        slew_ref = float(np.max(np.abs(r["v1"][mref][k2:] - r["v1"][mref][:-k2])))
        ev["glitch"][tag] = dict(what=what, lobe_switches_before=pre_sw, lobe_switches_after=post_sw,
                                 cls_after=r["res"]["cls"], rail_after=bool(r["res"].get("rail")),
                                 v1pp_after=float(np.ptp(r["v1"][mpost])),
                                 v1_change_in_2us_after_edge_mV=float(np.ptp(r["v1"][mw]) * 1e3),
                                 v1_max_change_in_2us_before_mV=slew_ref * 1e3)
        ax[row, 0].plot(r["t"] * 1e3, r["v1"], lw=0.4)
        ax[row, 0].axvline(2.5, color="r", lw=0.8)
        ax[row, 0].set_title(f"{tag}: {what}; lobe switches before/after: {pre_sw}/{post_sw}; "
                             f"after: {r['res']['cls']}", fontsize=9)
        ax[row, 0].set_ylabel("V1-vcm [V]")
        ax[row, 1].plot((r["t"][mz] - ts) * 1e6, r["v1"][mz], label="V1-vcm")
        ax[row, 1].plot((r["t"][mz] - ts) * 1e6, r["v2"][mz], label="V2-vcm")
        ax[row, 1].axvline(0, color="r", lw=0.8)
        ax[row, 1].set_xlabel("t - 2.5 ms [us]"); ax[row, 1].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, f"{pre}_code_glitch.png"), dpi=110); plt.close(fig)

    # pad loads: gain from the internal node to the pad (behind the 500 ohm analog mux)
    ev["pad_load"] = {}
    for tag, load_ in ((f"{pre}_nom128", "10 Mohm || 15 pF (10x probe)"), (f"{pre}_load_1M_100p", "1 Mohm || 100 pF (1x probe)"),
                       (f"{pre}_load_10k", "10 kohm || 15 pF")):
        r = load(tag)["res"]
        ev["pad_load"][tag] = dict(load=load_, gain_v1=r["pad0pp"] / r["v1pp"], gain_v2=r["pad1pp"] / r["v2pp"],
                                   v1pp_internal=r["v1pp"], v2pp_internal=r["v2pp"], cls=r["cls"])

json.dump(ev, open(os.path.join(OUT, f"evidence_{pre}.json"), "w"), indent=1)
print(json.dumps(ev, indent=1))
