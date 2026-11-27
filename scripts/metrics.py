"""Metric extraction from the raw ngspice outputs."""
import numpy as np

import simlib

DB = 20.0


def ac_metrics(path, tag):
    """A0 (dB), GBW (Hz), phase margin (deg) from a wrdata AC file.

    wrdata layout for two AC vectors: f, vdb(f), f, vp(f)
    """
    d = simlib.load_wrdata(path, 4)
    f, vdb, vp = d[:, 0], d[:, 1], d[:, 3]

    a0_db = float(vdb[0])
    # unity-gain frequency: first crossing of 0 dB going down
    idx = np.where(vdb <= 0.0)[0]
    if len(idx) == 0:
        gbw = float("nan")
    else:
        i = idx[0]
        x0, x1 = f[i - 1], f[i]
        y0, y1 = vdb[i - 1], vdb[i]
        gbw = float(x0 + (0.0 - y0) * (x1 - x0) / (y1 - y0))

    # phase margin: the loop gain L = -A has 0 deg at DC, PM = 180 + angle(L)
    a_phase = np.degrees(np.unwrap(vp))          # starts at -180 deg
    l_phase = a_phase + 180.0                     # loop gain L = -A (0 deg at DC)
    ph_at_gbw = float(np.interp(gbw, f, l_phase))
    pm = 180.0 + ph_at_gbw                        # PM = 180 - total lag
    return {"f": f, "vdb": vdb, "phase": l_phase, "a_phase": a_phase, "a0_db": a0_db,
            "gbw_hz": gbw, "pm_deg": pm, "phase_at_gbw": ph_at_gbw}


def cmrr_psrr(path):
    """Low-frequency (100 Hz) rejection ratio from a common-mode / supply testbench."""
    d = simlib.load_wrdata(path, 4)
    f, vdb = d[:, 0], d[:, 1]
    return float(np.interp(100.0, f, vdb))


def op_point(path):
    d = np.loadtxt(path, ndmin=2)[0]
    # columns of the wrdata op file: dummy scale, value, dummy, value, ...
    vals = d[1::2]
    keys = ["v_out", "i_vdd", "i_m5", "i_m7", "i_m6", "i_m1", "i_m3",
            "v_ns", "v_n1", "v_n2", "v_nb", "v_pb"]
    return {k: float(v) for k, v in zip(keys, vals)}


def tran_metrics(path, tag, t_step=20e-9, t_fall=420e-9):
    """SR from the 10-90 % slope of the rising edge, settling to 1 %."""
    d = simlib.load_wrdata(path, 6)
    t, vout = d[:, 0], d[:, 1]

    base = float(np.median(vout[(t > 2e-9) & (t < t_step - 5e-9)]))
    plat = float(np.median(vout[(t > t_fall - 60e-9) & (t < t_fall - 10e-9)]))
    swing = plat - base
    v10, v90 = base + 0.1 * swing, base + 0.9 * swing

    ris = (t < t_fall)
    t10 = float(t[ris][np.where(vout[ris] >= v10)[0][0]])
    t90 = float(t[ris][np.where(vout[ris] >= v90)[0][0]])
    sr = (v90 - v10) / (t90 - t10) / 1e6

    band = 0.01 * abs(swing)
    outside = np.where((np.abs(vout - plat) > band) & ris)[0]
    t_settle = float(t[outside[-1] + 1]) - t_step if len(outside) else float("nan")
    return {"t": t, "vout": vout, "sr_pos_vus": sr, "sr_neg_vus": sr,
            "settling_ns": t_settle * 1e9, "v_base": base, "v_plat": plat}


def swing_metrics(path):
    """Output range where the buffer error stays below 20 mV."""
    d = simlib.load_wrdata(path, 4)  # sweep, v(out), sweep, i(VDD)
    vin, vout = d[:, 0], d[:, 1]
    ok = np.abs(vout - vin) < 20e-3
    if not ok.any():
        return {"v_low": float("nan"), "v_high": float("nan"), "vpp": 0.0}
    v_low, v_high = float(vin[ok][0]), float(vin[ok][-1])
    return {"v_low": v_low, "v_high": v_high, "vpp": v_high - v_low}


def icmr_metrics(path):
    """Range of the input common mode where M5 and the input pair stay saturated."""
    d = simlib.load_wrdata(path, 10)  # sweep + ns, n1, vdsat1, vdsat5, i_d1
    vcm, ns, n1 = d[:, 0], d[:, 1], d[:, 3]
    vdsat1, vdsat5 = d[:, 5], d[:, 7]
    ok = (ns > vdsat5 * 1.1) & (n1 - ns > vdsat1 * 1.1)
    if not ok.any():
        return {"v_low": float("nan"), "v_high": float("nan")}
    return {"v_low": float(vcm[ok][0]), "v_high": float(vcm[ok][-1])}
