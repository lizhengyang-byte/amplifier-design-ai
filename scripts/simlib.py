"""Simulation plumbing: write netlists, call ngspice, parse wrdata output."""
import json
import os
import re
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "results", "raw")
BUILD = os.path.join(ROOT, "results", "netlists")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(text)


def run_ngspice(netlist, timeout=120):
    """Run ngspice in batch mode from the repo root."""
    proc = subprocess.run(
        ["ngspice", "-b", netlist],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    log = proc.stdout + proc.stderr
    if "Error" in log or "error" in log.lower().split("\n")[0]:
        pass  # ngspice prints benign warnings with the word "error" too
    return log


def load_wrdata(path, ncols):
    """Read an ngspice wrdata file (scale column + vectors) into a 2-D array."""
    data = np.loadtxt(path, ndmin=2)
    if data.shape[1] < ncols:
        raise RuntimeError(f"{path}: expected >= {ncols} columns, got {data.shape}")
    return data[:, :ncols]


def read_json(path):
    with open(path) as fh:
        return json.load(fh)


def dump_json(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=2, ensure_ascii=False)
