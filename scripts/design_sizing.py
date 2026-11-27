"""Analytic initial sizing for the two-stage Miller OTA.

The numbers are deliberately simple square-law estimates; the point is to
land close enough that the SPICE-in-the-loop refinement converges in a few
iterations.  All equations below are the ones quoted in docs/design_report.md.
"""
import json
import os

import amp_tb as T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# effective transconductance parameters obtained by fitting the model card
# in the moderate-inversion region: KP_n ~ 300 uA/V^2, KP_p ~ 50 uA/V^2
KPN = 300e-6
KPP = 50e-6
VTHN = 0.50
VTHP = 0.44
LAMBDA_N = 0.15      # 1/um, output conductance per unit length (pessimistic card)
LAMBDA_P = 0.10


def analytic_sizing():
    """Returns the first-pass sizing dict (W/L from hand equations)."""
    itail, i2 = 100e-6, 160e-6
    av1, av2 = 50.0, 30.0          # 34 dB + 30 dB -> 64 dB total, 4 dB margin

    # --- stage 1 -------------------------------------------------------
    # gain: A1 = gm1 * (ro1 || ro3) = gm1 / (gds1 + gds3)
    # with gds = lambda*Id:  A1 = gm1 / (Id*(lambda_n + lambda_p))
    gm1 = av1 * itail / 2 * (LAMBDA_N + LAMBDA_P) * 1e6   # lambda per um
    gm1 = max(gm1, 0.3e-3)
    wl1 = gm1 ** 2 / (2 * KPN * itail / 2)                # gm = sqrt(2*KP*W/L*Id)
    l1 = 3.0e-6
    w1 = wl1 * l1

    # PMOS load: choose Vsg so that the stage-2 gate sits at ~1.0 V
    vsg3 = 1.8 - 1.0
    wl3 = 2 * (itail / 2) / (KPP * (vsg3 - VTHP) ** 2)
    l3 = 3.5e-6
    w3 = wl3 * l3

    # --- stage 2 -------------------------------------------------------
    # A2 = gm7*ro7 || gm7*ro6  -> pick L7/L6 long, size M7 for the mirror current
    vgs7 = 1.0
    wl7 = 2 * i2 / (KPN * (vgs7 - VTHN) ** 2)
    l7 = 4.0e-6
    w7 = wl7 * l7
    l6 = 4.0e-6
    w6 = (i2 / (itail / 2)) * w3 * (l6 / l3)              # 1:X mirror of M3

    # --- compensation --------------------------------------------------
    gbw = 10e6
    gm1_target = 0.9e-3
    cc = gm1_target / (2 * 3.14159 * 1.4 * gbw)           # 40 % bandwidth margin
    rz = 1.0 / (gm1_target * 1.6)

    # --- bias ----------------------------------------------------------
    ibias = 20e-6
    rb = (1.8 - 0.72) / ibias
    w8 = 2 * ibias / (KPN * 0.25 ** 2) * 0.5e-6
    w9 = (i2 / ibias) * (w8 / 0.5e-6) * 1.0e-6

    px = dict(T.INIT_SIZING)
    px.update({
        "w1": round(w1, 7), "l1": l1, "w3": round(w3, 7), "l3": l3,
        "w7": round(w7, 7), "l7": l7, "w6": round(w6, 7), "l6": l6,
        "cc": round(cc, 13), "rz": round(rz, 1), "rb": round(rb, 1),
        "w8": round(w8, 7), "w9": round(w9, 7),
    })
    return px


def main():
    px = analytic_sizing()
    path = os.path.join(ROOT, "sizing_initial.json")
    with open(path, "w") as fh:
        json.dump(px, fh, indent=2)
    print(f"analytic initial sizing -> {path}")
    for k, v in px.items():
        print(f"  {k:6s} {v:.4g}")


if __name__ == "__main__":
    main()
