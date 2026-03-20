# Incremental ENOB Verification Plan

## Step 1: Ideal baseline ✓
- **Method**: Python behavioral (`verify_sar_diff_ideal.py`)
- **Result**: ENOBfs = 11.81 bits (code range 0..4094)
- **Note**: Spectre `tb_sar_diff_ideal` and `tb_sar_diff_ideal_cdac` have extraction/oscillation issues; use Python for ideal baseline.

## Step 2: Full transistor CDAC
- **Config**: `tb_sar_diff_transistor`, cu=2f, fs=100k, w_n=500u, w_p=1000u
- **Result**: ENOB ≈ -4.96 bits (varying but saturating) or -50 (flat) depending on run
- **Degradation**: ~17 bits vs ideal

## Add transistors one by one

To isolate where degradation occurs:

| Stage | CDAC block | Caps | Switches | How to test |
|-------|------------|------|----------|-------------|
| 1 | Ideal | Ideal | Ideal | Python `verify_sar_diff_ideal` → 11.81 |
| 2 | Ideal caps + trans switches | Spectre `capacitor` | nch/pch | New `cdac_12bit_diff_ideal_caps.cir` (same C, transistor MP/MN) |
| 3 | Full transistor | Spectre `capacitor` | nch/pch | Current `cdac_12bit_diff` |

Stage 2 requires a CDAC that uses ideal linear caps (as in diff) but real transistor switches—same netlist as `cdac_12bit_diff.cir`; caps are already ideal. The degradation is likely from switch Ron, nonlinearity, or charge injection, not cap mismatch.

## Run incremental test
```bash
python ADC/System/processing/run_ideal_then_transistor_incremental.py
```

## Fix Spectre ideal CDAC (optional)
- `cdac_diff_ideal.va` (resistive) and `cdac_diff_ideal_va.va` (voltage-driven) oscillate or terminate early in Spectre
- To get Spectre-based ideal ENOB ~12, stabilize one of these or fix `sar_diff_ideal` code_out extraction
