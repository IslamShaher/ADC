#!/usr/bin/env python3
import re
import sys
import numpy as np


def parse(path: str):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        s = f.read()
    voutp = [float(x) for x in re.findall(r'"voutp"\s+([\d.eE+-]+)', s)]
    voutn = [float(x) for x in re.findall(r'"voutn"\s+([\d.eE+-]+)', s)]
    if not voutp or not voutn:
        print("No voutp/voutn found")
        return 2
    print("n", len(voutp), len(voutn))
    print("last_voutp", voutp[-1], "last_voutn", voutn[-1], "last_vdiff", voutp[-1] - voutn[-1])
    win = min(200, len(voutp), len(voutn))
    vp = np.array(voutp[-win:], dtype=float)
    vn = np.array(voutn[-win:], dtype=float)
    vdiff = vp - vn
    print("tail_win", win)
    print("tail_mean_voutp", float(vp.mean()), "tail_mean_voutn", float(vn.mean()), "tail_mean_vdiff", float(vdiff.mean()))
    print("tail_minmax_vdiff", float(vdiff.min()), float(vdiff.max()), "tail_pp_vdiff", float(vdiff.max() - vdiff.min()))
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: debug_parse_tran.py <path-to-tran.tran>")
        sys.exit(1)
    sys.exit(parse(sys.argv[1]))

