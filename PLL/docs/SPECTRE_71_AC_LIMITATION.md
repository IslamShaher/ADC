# Spectre 7.1.1 AC Analysis Limitation

## Online search summary

- **ac on isource/vsource:** Spectre 7.1.1 ignores `ac` (SFE-30). Use **mag** for AC magnitude (e.g. `mag=1` or `mag=iac`); then AC analysis gives non-zero results.
- **idc/vdc:** Spectre 7.1 netlist primitives are `isource` and `vsource`; `idc` and `vdc` are not valid component names and cause “2 errors” (e.g. unknown model).
- **Include + subcircuit:** Include paths are relative to the netlist directory. Subcircuits must close with `ends subcktname` matching `subckt subcktname`. Duplicate definitions or missing `ends` can cause “end of file” / fatal errors. For command-line runs, ensure the included file is in the same directory as the netlist (e.g. copy both to `/tmp`).

## How vdc / idc from analogLib get netlisted (when you use them in schematic)

When you place **vdc** or **idc** from analogLib in Virtuoso they are schematic symbols; the generated Spectre netlist does **not** contain `vdc` or `idc` as component names. The netlister maps them to Spectre primitives: **vdc** → **vsource** (with `type=dc` and CDF params e.g. `dc`, `ac`), **idc** → **isource** (with `type=dc` and CDF params). The CDF defines **componentName** (vsource/isource) and **instParameters** written to the .scs. So: vdc/idc in schematic → vsource/isource in the netlist. In a hand-written .scs you must use **vsource** and **isource**; Spectre does not accept `vdc` or `idc` as component names (unknown model / 2 errors). Ref: Cadence "vsource and isource are the only sources you need".

## Error

```
WARNING (SFE-30): `ac' is not a valid parameter for an instance of `isource'. Ignored.
WARNING (SFE-30): `ac' is not a valid parameter for an instance of `vsource'. Ignored.
```

## Cause

**Spectre 7.1.1** (2009) reports SFE-30 for the `ac` parameter on `isource`/`vsource` (ignored). Use **`mag`** for AC magnitude instead: e.g. `vsource dc=0.75 ac=1 mag=1 type=dc` or `isource dc=0 ac=iac mag=iac type=dc`. With **mag** set, AC analysis produces non-zero node voltages.

## Impact

- AC analysis completes (0 errors) but produces zero magnitude for all saved nodes
- Frequency response / Z(s) / dB slope verification cannot be done from sim data
- Transient and DC analyses are unaffected

## Solutions

1. **Upgrade Spectre** to version 16+ (or MMSIM 13+) where `ac` is supported on both `isource` and `vsource`.

2. **Use XF (transfer function) analysis** if supported in 7.1:
   - XF can compute impedance directly (V/A) without AC stimulus
   - Syntax: `xf xf sweep=... stimuli=nodes_and_terminals`

3. **Theoretical verification** (current workaround):
   - Run `verify_freq_response_slopes.py` for theoretical Z(s) and expected slopes
   - Expected: -20 dB/dec (f<fz), 0 dB/dec (fz<f<fp2), -20 dB/dec (f>fp2)
   - fz≈497 kHz, fp2≈5.4 MHz (R1=16k, C1=20p, C2=2p)

## Affected Testbenches

- tb_lf_transfer, tb_lf_kvco_sensitivity, tb_lf_noise (LF Z(s))
- tb_cp_noise, tb_cp_output_impedance (CP AC)

## tb_lf_kvco_sensitivity “2 errors”

This testbench uses `include "lf_passive.scs"` and fails with 2 errors (fatal). Possible causes from search:

- Include file not found (path relative to run directory; ensure `lf_passive.scs` is in same dir as the netlist when running Spectre).
- Duplicate or malformed subcircuit (e.g. `ends` mismatch; our file has `ends lf_passive` matching `subckt lf_passive`).
- Second `simulator lang=spectre` in included file (some setups are sensitive; the included file may need to omit it if the top netlist already sets it).

**Workaround:** Inline the loop filter (R1, C1, C2) in the testbench so it does not use `include`; then re-run.

## References

- [EDAboard: AC analysis problem in Spectre](https://www.edaboard.com/threads/ac-analysis-problem-in-spectre-after-changing-the-ac-magnitude.84089/)
- [Cadence Spectre vsource/isource AC parameters](https://community.cadence.com/cadence_technology_forums/f/custom-ic-design/29368)
- [Include file in Spectre](https://www.edaboard.com/threads/include-file-in-spectre.355039/)
- [Spectre subcircuit ends must match](https://community.cadence.com/cadence_technology_forums/f/custom-ic-design/41581) (SFE-874, unexpected end of line)
