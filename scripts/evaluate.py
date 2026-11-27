"""Run the whole testbench suite for one sizing and return the metric dict."""
import os
import time

import amp_tb as T
import metrics as M
import simlib

AXES = ["op", "ac", "cmrr", "psrr", "swing", "tran", "icmr"]


def _write_and_run(px, name, text):
    path = os.path.join(simlib.BUILD, name + ".sp")
    simlib.write(path, text)
    log = simlib.run_ngspice(path)
    if "Singular matrix" in log or "doAnalyses: iteration limit reached" in log:
        return False
    return True


def evaluate(px, quick=False):
    """quick=True runs only the .op and AC testbenches (used while tuning)."""
    os.makedirs(simlib.RAW, exist_ok=True)
    simlib.write(os.path.join(simlib.ROOT, "netlists", "opamp_core.sp"), T.core_subckt(px))

    tests = {
        "op": T.tb_op(px),
        "ac": T.tb_ac(px),
    }
    if not quick:
        tests.update({
            "cmrr": T.tb_ac_cm(px),
            "psrr": T.tb_ac_psrr(px),
            "swing": T.tb_buffer(px, "swing", dc_sweep=True),
            "tran": T.tb_buffer(px, "tran", tran=True),
            "icmr": T.tb_icmr(px),
        })

    ok = {name: _write_and_run(px, name, text) for name, text in tests.items()}
    raw = simlib.RAW

    result = {"converged": all(ok.values()), "failed": [k for k, v in ok.items() if not v]}

    op = M.op_point(os.path.join(raw, "op_point.txt"))
    result.update({
        "power_w": abs(op["i_vdd"]) * T.SPEC["vdd"],
        "i_total_a": abs(op["i_vdd"]),
        "v_out_dc": op["v_out"],
        "i_tail": op["i_m5"],
        "i_stage2": op["i_m7"],
        "saturated": (op["v_n1"] > 0.3 and op["v_out"] > 0.35),
    })

    a = M.ac_metrics(os.path.join(raw, "ac_gain.txt"), "ac")
    result.update({
        "a0_db": a["a0_db"],
        "gbw_hz": a["gbw_hz"],
        "pm_deg": a["pm_deg"],
    })
    if not quick:
        swing = M.swing_metrics(os.path.join(raw, "swing_dc.txt"))
        tr = M.tran_metrics(os.path.join(raw, "tran_tran.txt"), "tran")
        icmr = M.icmr_metrics(os.path.join(raw, "icmr_dc.txt"))
        result.update({
            "cmrr_db": a["a0_db"] - M.cmrr_psrr(os.path.join(raw, "cmrr_gain.txt")),
            "psrr_db": a["a0_db"] - M.cmrr_psrr(os.path.join(raw, "psrr_gain.txt")),
            "v_low": swing["v_low"], "v_high": swing["v_high"],
            "vpp": swing["vpp"],
            "sr_vus": max(tr["sr_pos_vus"], tr["sr_neg_vus"]),
            "settling_ns": tr["settling_ns"],
            "icmr_low": icmr["v_low"], "icmr_high": icmr["v_high"],
        })
    return result


def check_spec(res):
    """Returns (passed, rows) with one row per requirement, formatted from SPEC."""
    s = T.SPEC
    rows = [
        ("开环增益 A0", f">= {s['a0_db_min']:.0f} dB", res["a0_db"], "dB", res["a0_db"] >= s["a0_db_min"]),
        ("单位增益带宽 GBW", f">= {s['gbw_hz_min']/1e6:.0f} MHz", res["gbw_hz"] / 1e6, "MHz",
         res["gbw_hz"] >= s["gbw_hz_min"]),
        ("相位裕度 PM", f">= {s['pm_deg_min']:.0f} deg", res["pm_deg"], "deg",
         res["pm_deg"] >= s["pm_deg_min"]),
    ]
    if "sr_vus" in res:
        rows += [
            ("压摆率 SR", f">= {s['sr_vus_min']:.0f} V/us", res["sr_vus"], "V/us",
             res["sr_vus"] >= s["sr_vus_min"]),
            ("静态功耗", f"<= {s['power_w_max']*1e3:.0f} mW", res["power_w"] * 1e3, "mW",
             res["power_w"] <= s["power_w_max"]),
            ("CMRR", f">= {s['cmrr_db_min']:.0f} dB", res["cmrr_db"], "dB",
             res["cmrr_db"] >= s["cmrr_db_min"]),
            ("PSRR+", f">= {s['psrr_db_min']:.0f} dB", res["psrr_db"], "dB",
             res["psrr_db"] >= s["psrr_db_min"]),
            ("输出摆幅", f">= {s['swing_vpp_min']:.1f} Vpp", res["vpp"], "V",
             res["vpp"] >= s["swing_vpp_min"]),
            ("ICMR 下限", f"<= {s['icmr_min']:.2f} V", res["icmr_low"], "V",
             res["icmr_low"] <= s["icmr_min"]),
            ("ICMR 上限", f">= {s['icmr_max']:.2f} V", res["icmr_high"], "V",
             res["icmr_high"] >= s["icmr_max"]),
        ]
    return all(r[4] for r in rows), rows
