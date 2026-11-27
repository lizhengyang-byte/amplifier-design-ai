"""Plots for the design report (Bode, step response, swing, ICMR)."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import simlib

RAW = simlib.RAW
FIG = os.path.join(simlib.ROOT, "results", "figures")


def _style():
    plt.rcParams.update({
        "figure.dpi": 150, "font.size": 9, "axes.grid": True,
        "grid.alpha": 0.3, "axes.spines.top": False, "axes.spines.right": False,
        "svg.fonttype": "none",   # keep SVG small: reference fonts instead of paths
    })


def plot_bode(res):
    d = np.loadtxt(os.path.join(RAW, "ac_gain.txt"))
    f, vdb = d[:, 0], d[:, 1]
    ap = np.degrees(np.unwrap(d[:, 3]))   # vp() is already radian
    lph = ap + 180.0

    fig, (a1, a2) = plt.subplots(2, 1, figsize=(5.6, 4.6), sharex=True)
    a1.semilogx(f, vdb, color="#1f4e79", lw=1.6)
    a1.set_ylabel("gain (dB)")
    a1.set_title("Open-loop Bode plot (CL = 2 pF)")
    a1.axhline(0, color="k", lw=0.6, ls=":")
    a1.plot(res["gbw_hz"], 0, "o", mfc="none", mec="#c00000")
    a1.annotate(f"A0 = {res['a0_db']:.1f} dB", (3, res["a0_db"] - 6), color="#1f4e79")
    a1.annotate(f"GBW = {res['gbw_hz']/1e6:.1f} MHz", (res["gbw_hz"] * 1.5, 3.5))

    a2.semilogx(f, lph, color="#7f6000", lw=1.6)
    a2.axhline(-180, color="#c00000", lw=0.8, ls=":", label="-180 deg (oscillation limit)")
    a2.axhline(0, color="k", lw=0.4, ls=":")
    a2.set_ylim(-200, 20)
    a2.set_ylabel("loop phase (deg)")
    a2.set_xlabel("frequency (Hz)")
    pm = res["pm_deg"]
    a2.annotate(f"PM = {pm:.0f} deg", (res["gbw_hz"] * 1.4, -170))
    a2.legend(frameon=False, fontsize=7, loc="lower left")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "bode.png"))
    fig.savefig(os.path.join(FIG, "bode.svg"))
    plt.close(fig)


def plot_step(res):
    d = np.loadtxt(os.path.join(RAW, "tran_tran.txt"))
    t, vo, vi = d[:, 0] * 1e9, d[:, 1], d[:, 3]  # vi = v(inn), the step source
    fig, ax = plt.subplots(figsize=(5.6, 2.8))
    ax.plot(t, vi, "--", color="#7f7f7f", lw=1.0, label="input")
    ax.plot(t, vo, color="#1f4e79", lw=1.6, label="output")
    ax.set_xlabel("time (ns)")
    ax.set_ylabel("voltage (V)")
    ax.set_title(f"Unity-gain step response: SR = {res['sr_vus']:.0f} V/us, "
                 f"settling = {res['settling_ns']:.0f} ns")
    ax.legend(loc="lower right", frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "step.png"))
    fig.savefig(os.path.join(FIG, "step.svg"))
    plt.close(fig)


def plot_swing(res):
    d = np.loadtxt(os.path.join(RAW, "swing_dc.txt"))
    vin, vout = d[:, 0], d[:, 1]
    fig, ax = plt.subplots(figsize=(4.4, 3.4))
    ax.plot(vin, vout, color="#1f4e79", lw=1.6, label="buffer output")
    ax.plot([0, 1.8], [0, 1.8], "k:", lw=0.7, label="ideal")
    ax.axvspan(res["v_low"], res["v_high"], color="#c6e0b4", alpha=0.5,
               label=f"1 % linear range {res['v_low']:.2f}-{res['v_high']:.2f} V")
    ax.set_xlabel("input (V)")
    ax.set_ylabel("output (V)")
    ax.set_title(f"Output swing = {res['vpp']:.2f} Vpp")
    ax.legend(frameon=False, fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "swing.png"))
    fig.savefig(os.path.join(FIG, "swing.svg"))
    plt.close(fig)


def plot_icmr(res):
    d = np.loadtxt(os.path.join(RAW, "icmr_dc.txt"))
    vcm, ns, n1 = d[:, 0], d[:, 1], d[:, 3]
    vdsat1, vdsat5 = d[:, 5], d[:, 7]
    fig, ax = plt.subplots(figsize=(4.4, 3.4))
    ax.plot(vcm, ns, color="#1f4e79", lw=1.4, label="tail node (M5 drain)")
    ax.plot(vcm, n1, color="#c55a11", lw=1.4, label="first-stage output (n1)")
    ax.plot(vcm, vdsat5, "--", color="#1f4e79", lw=0.9, label="M5 Vdsat")
    ax.plot(vcm, n1 - ns, color="#7f6000", lw=1.2, label="M1 Vds")
    ax.axvspan(res["icmr_low"], res["icmr_high"], color="#c6e0b4", alpha=0.5,
               label=f"ICMR {res['icmr_low']:.2f}-{res['icmr_high']:.2f} V")
    ax.set_xlabel("input common mode (V)")
    ax.set_ylabel("voltage (V)")
    ax.set_title("Input common-mode range")
    ax.legend(frameon=False, fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "icmr.png"))
    fig.savefig(os.path.join(FIG, "icmr.svg"))
    plt.close(fig)


def make_all(res):
    _style()
    os.makedirs(FIG, exist_ok=True)
    plot_bode(res)
    plot_step(res)
    plot_swing(res)
    plot_icmr(res)
    return sorted(os.listdir(FIG))
