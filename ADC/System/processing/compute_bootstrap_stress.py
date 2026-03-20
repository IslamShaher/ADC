#!/usr/bin/env python3
from pathlib import Path


def main() -> int:
    tran = Path(
        "ADC/System/results/tb_sar_diff_ideal_wlan_sampling_switch/"
        "tb_sar_diff_ideal_wlan_sampling_switch.raw/tran.tran"
    )
    keys = [
        "vinp",
        "vinn",
        "XSWP.Msw:vgs",
        "XSWP.Msw:vds",
        "XSWN.Msw:vgs",
        "XSWN.Msw:vds",
    ]
    vals = {key: [] for key in keys}

    in_value = False
    with tran.open("r", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if s == "VALUE":
                in_value = True
                continue
            if not in_value:
                continue
            if s == "END":
                break
            parts = s.split()
            if len(parts) < 2:
                continue
            name = parts[0].strip('"')
            if name in vals:
                try:
                    vals[name].append(float(parts[1]))
                except ValueError:
                    pass

    n = min(len(v) for v in vals.values())
    for key in vals:
        vals[key] = vals[key][:n]

    vinp = vals["vinp"]
    vinn = vals["vinn"]
    vgs_p = vals["XSWP.Msw:vgs"]
    vds_p = vals["XSWP.Msw:vds"]
    vgs_n = vals["XSWN.Msw:vgs"]
    vds_n = vals["XSWN.Msw:vds"]

    vgd_p = [a - b for a, b in zip(vgs_p, vds_p)]
    vgd_n = [a - b for a, b in zip(vgs_n, vds_n)]
    vg_p = [a + b for a, b in zip(vgs_p, vinp)]
    vg_n = [a + b for a, b in zip(vgs_n, vinn)]

    def extrema(arr):
        return min(arr), max(arr)

    print(f"samples={n}")
    print(f"P Vgs min/max={extrema(vgs_p)}")
    print(f"P Vgd min/max={extrema(vgd_p)}")
    print(f"P Vg  min/max={extrema(vg_p)}")
    print(f"N Vgs min/max={extrema(vgs_n)}")
    print(f"N Vgd min/max={extrema(vgd_n)}")
    print(f"N Vg  min/max={extrema(vg_n)}")
    print(f"Overall max Vgs={max(max(vgs_p), max(vgs_n))}")
    print(f"Overall max Vgd={max(max(vgd_p), max(vgd_n))}")
    print(f"Overall max Vg={max(max(vg_p), max(vg_n))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
