"""Device-level operating point table (gm, gds, Id, Vdsat, region ...).

Parsed from ngspice's `show` output, which is the same data the .op analysis
uses. Handy for the design report: it documents every transistor's inversion
level and saturation margin.
"""
import os
import re
import subprocess

import amp_tb as T
import simlib

DEVICES = ["m.xamp.m1", "m.xamp.m2", "m.xamp.m3", "m.xamp.m4",
           "m.xamp.m5", "m.xamp.m5c", "m.xamp.m6", "m.xamp.m7",
           "mb", "m9", "mp0", "mp1", "m10"]

FIELDS = ["gm", "gds", "id", "vdsat", "vgs", "vds", "vth"]


def _show_one(net, dev, path):
    """Run `show <dev>` alone so ngspice prints one device per block."""
    net_dev = net.replace("show " + " ".join(DEVICES), "show " + dev)
    simlib.write(path, net_dev)
    log = subprocess.run(["ngspice", "-b", path], cwd=simlib.ROOT,
                         capture_output=True, text=True).stdout
    blocks = re.split(r"\n\s+device\s+", log)
    for blk in blocks[1:]:
        if blk.split()[0] == dev:
            return blk
    return None


def device_table(px):
    net = T.tb_op(px).replace(
        "wrdata results/raw/op_point.txt v(out) i(VDD) @m.xamp.m5[id] @m.xamp.m7[id] "
        "@m.xamp.m6[id] @m.xamp.m1[id] @m.xamp.m3[id] v(xamp.ns) v(xamp.n1) v(xamp.n2) v(nb) v(pb)",
        "show " + " ".join(DEVICES))
    path = os.path.join(simlib.BUILD, "show.sp")

    rows = []
    for dev in DEVICES:
        blk = _show_one(net, dev, path)
        if blk is None:
            continue
        row = {"device": dev}
        for f in FIELDS:
            m = re.search(rf"\n\s+{f}\s+([0-9.eE+-]+)", blk)
            row[f] = float(m.group(1)) if m else None
        if row.get("id") and row.get("gds"):
            row["ro"] = 1.0 / row["gds"]
            row["gm_id"] = row["gm"] / row["id"]
        rows.append(row)
    return rows


if __name__ == "__main__":
    import json
    sizing = json.load(open(os.path.join(simlib.ROOT, "sizing_final.json")))
    for r in device_table(sizing):
        print(f"{r['device']:12s} gm={r['gm']*1e6:7.1f}uS gds={r['gds']*1e6:7.2f}uS "
              f"Id={r['id']*1e6:6.1f}uA Vdsat={r['vdsat']:.3f}V gm/Id={r['gm_id']:5.1f}")
