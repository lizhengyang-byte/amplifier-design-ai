"""One-command design verification: netlists -> ngspice -> metrics -> plots.

Usage:
    python3 scripts/run_design.py            # verify the checked-in sizing
    python3 scripts/run_design.py --check    # exit code 1 if any spec fails (CI)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import amp_tb as T          # noqa: E402
import device_table as D   # noqa: E402
import evaluate as E       # noqa: E402
import make_plots as P     # noqa: E402
import simlib              # noqa: E402


def load_sizing():
    path = os.path.join(simlib.ROOT, "sizing_final.json")
    if os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    return dict(T.INIT_SIZING)


def _write_device_md(devices):
    """Human-readable operating point table shipped with the report."""
    lines = ["| device | gm (uS) | gds (uS) | Id (uA) | Vdsat (V) | Vds (V) | gm/Id |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in devices:
        lines.append(f"| {r['device']} | {r['gm']*1e6:.1f} | {r['gds']*1e6:.2f} | "
                     f"{r['id']*1e6:.1f} | {r['vdsat']:.3f} | {r['vds']:.3f} | {r['gm_id']:.1f} |")
    path = os.path.join(simlib.ROOT, "results", "device_table.md")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")


def main():
    check = "--check" in sys.argv
    px = load_sizing()
    res = E.evaluate(px)
    ok, rows = E.check_spec(res)

    figures = P.make_all(res)
    devices = D.device_table(px)

    summary = {
        "sizing": {k: (float(v) if isinstance(v, (int, float)) else v) for k, v in px.items()},
        "metrics": {k: (round(v, 6) if isinstance(v, float) else v)
                    for k, v in res.items() if k not in ("failed", "converged")},
        "spec": [{"name": r[0], "requirement": r[1], "value": round(float(r[2]), 3),
                  "unit": r[3], "pass": bool(r[4])} for r in rows],
        "all_pass": bool(ok),
        "devices": devices,
    }
    path = os.path.join(simlib.ROOT, "results", "metrics.json")
    simlib.dump_json(summary, path)

    print(f"\n{'指标':<16}{'要求':<14}{'结果':>10}  {'判定'}")
    print("-" * 52)
    for name, req, val, unit, passed in rows:
        mark = "PASS" if passed else "FAIL"
        print(f"{name:<16}{req:<14}{val:>10.2f}  {mark}")
    print("-" * 52)
    print(f"总判定: {'全部满足' if ok else '存在未达标项'}   结果写入 {path}")
    print(f"波形: {', '.join(figures)}")

    _write_device_md(devices)
    if check and not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
