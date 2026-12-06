#!/usr/bin/env python3
"""Behavioral gm-C Chua model used to choose gm/C ratios before transistor sizing.

Every OTA is a square-law differential pair: output current
    dI = (Iss/(2 Vov^2)) * v * sqrt(4 Vov^2 - v^2), clipped at +-Iss beyond |v| = sqrt(2) Vov,
small-signal gm = Iss / Vov.  Finite output conductance is modeled as a parallel loss on each node.

Usage: behav_model.py [sweep|nominal]
"""
import sys
import numpy as np
from scipy.integrate import solve_ivp


def dp(v, iss, vov):
    lim = np.sqrt(2.0) * vov
    vc = np.clip(v, -lim, lim)
    return iss / (2 * vov**2) * vc * np.sqrt(np.maximum(4 * vov**2 - vc**2, 0.0))


P = dict(
    C1=4e-12, C2=40e-12, CL=2.22e-12,
    G0=10e-6,          # gm of R OTA at mid code
    Vov_R=0.40,        # R OTA overdrive at mid code
    Vov_b=0.20,        # Gb OTA overdrive (its saturation gives the outer breakpoints)
    Vov_L=0.40,        # gyrator OTA (V2 -> VL integrator) overdrive
    Vov_Lb=0.40,       # gyrator OTA (VL -> current into V2) overdrive
    kb=0.736,          # |Gb|/G0   (Kennedy: Gb=-0.409 mS at R=1.8k)
    ka=0.626,          # |Ga-Gb|/G0 (Kennedy: Ga=-0.757 mS)
    Vov_a=0.07,        # breakpoint pair overdrive (sat at sqrt2*Vov_a)
    gml=10e-6,         # gyrator gm of the V2->VL integrator OTA (ga)
    gmlb=10e-6,        # gyrator gm of the VL->V2 OTA (gb); L = CL/(ga*gb)
    kp=0.0,            # positive wide-range OTA at V1 (outer slope), |Gp|/G0
    Vov_p=0.40,
    gloss=0.02,        # output conductance per OTA as a fraction of its gm
)


def make_rhs(p, g_scale):
    # R OTA: tail current scales with code; fixed W/L -> gm ~ sqrt(I), Vov ~ sqrt(I)
    G = p["G0"] * g_scale
    vovR = p["Vov_R"] * g_scale  # gm = Iss/Vov, Iss ~ s^2, Vov ~ s -> gm ~ s
    issR = G * vovR
    gb = p["kb"] * p["G0"]
    issb = gb * p["Vov_b"]
    ga = p["ka"] * p["G0"]
    issa = ga * p["Vov_a"]
    gl = p["gml"]
    issl = gl * p["Vov_L"]
    glb = p["gmlb"]
    isslb = glb * p["Vov_Lb"]
    lo = p["gloss"]
    gp = p["kp"] * p["G0"]
    issp = gp * p["Vov_p"]

    def rhs(t, s):
        v1, v2, vl = s
        iR = dp(v2 - v1, issR, vovR)
        i1 = iR + dp(v1, issb, p["Vov_b"]) + dp(v1, issa, p["Vov_a"]) - dp(v1, issp, p["Vov_p"]) - lo * (G + gb + ga + gp) * v1
        i2 = -iR + dp(vl, isslb, p["Vov_Lb"]) - lo * (G + glb) * v2
        il = -dp(v2, issl, p["Vov_L"]) - lo * gl * vl
        d = np.array([i1 / p["C1"], i2 / p["C2"], il / p["CL"]])
        # output-swing limits of the OTAs (about +-1 V around Vcm)
        st = np.array(s)
        d[(st > 1.0) & (d > 0)] = 0.0
        d[(st < -1.0) & (d < 0)] = 0.0
        return d

    return rhs


def jacobian(A, C):
    """Linearization of C dv/dt = F(v) at an equilibrium, v = (V1, V2, VL) relative to vcm.

    A = dF/dv (3x3 conductance matrix, S) and C (3x3 capacitance matrix, F), both measured on the
    transistor-level circuit (dc_stages.py equil).  For the ideal gm-C Chua circuit
        A = [[-G + g, G, 0], [G, -G, gL], [0, -gA, 0]],  C = diag(C1, C2, CL)
    with g = -Ga (inner) or -Gb (outer segment) and L = CL / (gA gL).
    Returns J = C^-1 A and its eigenvalues (1/s)."""
    J = np.linalg.solve(np.asarray(C, float), np.asarray(A, float))
    return J, np.linalg.eigvals(J)


def classify(t, v1, v2):
    """Classify the steady part of a trajectory."""
    n = len(t)
    v = v1[n // 3:]
    amp = v.max() - v.min()
    if amp < 1e-3:
        return "fixed", 0, amp
    sgn = np.sign(v)
    switches = int(np.sum(sgn[1:] != sgn[:-1]))
    if switches == 0:
        # one lobe: periodic or single-scroll chaotic; look at peak spread
        pk = v[1:-1][(v[1:-1] > v[:-2]) & (v[1:-1] > v[2:])]
        spread = (pk.max() - pk.min()) / amp if len(pk) > 2 else 0
        return ("single-scroll" if spread > 0.05 else "periodic(1lobe)"), switches, amp
    pk = v[1:-1][(v[1:-1] > v[:-2]) & (v[1:-1] > v[2:])]
    spread = (pk.max() - pk.min()) / amp if len(pk) > 2 else 0
    if spread < 0.02:
        return "periodic(2lobe)", switches, amp
    return "double-scroll", switches, amp


def run(p, s, T=2e-3, ic=(0.01, 0, 0)):
    sol = solve_ivp(make_rhs(p, s), (0, T), ic, max_step=2e-7, rtol=1e-7, atol=1e-10)
    return sol.t, sol.y


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "sweep"
    for k in sys.argv[2:]:
        a, b = k.split("=")
        P[a] = float(b)
    if mode == "sweep":
        ic = (P.pop("ic", 0.01), 0, 0)
        for s in np.arange(0.70, 1.41, 0.04):
            t, y = run(P, s, ic=ic)
            c, sw, amp = classify(t, y[0], y[1])
            print(f"G/G0={s:.2f} {c:16s} switches={sw:4d} V1pp={amp*1e3:7.1f}mV V2pp={np.ptp(y[1][len(t)//3:])*1e3:6.1f}mV VLpp={np.ptp(y[2][len(t)//3:])*1e3:6.1f}mV")
    else:
        s = float(mode)
        t, y = run(P, s)
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        n = len(t) // 3
        plt.plot(y[0][n:], y[1][n:], lw=0.3)
        plt.savefig("behav.png", dpi=120)
        print(classify(t, y[0], y[1]))
