# Why All Optimization Runs Show Same Value (3.49)

## Root Cause Analysis

After investigation, I found **three critical issues** causing all runs to show the same gm/gds value:

### Issue 1: Results Directory Not Cleared Between Runs

**Problem**: The optimization script reads from the same results directory (`tb_fvf_only.raw`) for every test, so it's reading **cached/old results** instead of new simulation results.

**Location**: `test_all_optimizations.py` line 70:
```python
RESULTS_DIR = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / "tb_fvf_only" / "tb_fvf_only.raw"
```

**Impact**: Even if parameters change and new simulations run, the analysis script reads the same old results file.

### Issue 2: Parameter Update Regex May Not Match

**Problem**: The regex pattern assumes parameters are on a single line in a specific order:
```python
r'parameters w_pmos=[\d.]+u l_pmos=[\d.]+u ibias=[\d.]+u'
```

**Actual file format**:
- Parameters might be on separate lines
- Order might be different
- Format might have different spacing

**Impact**: Parameters might not actually be updated in the files, so simulations run with the same parameters.

### Issue 3: Simulation May Not Re-Run

**Problem**: The `run_fvf_simulation.py` script might skip simulation if results already exist, or the VM might cache results.

**Impact**: New simulations might not actually execute with new parameters.

## Evidence

1. **All results show exactly 3.49**: This is suspiciously identical across all parameter combinations
2. **Margin values are different**: Some runs show 0.0237, others show 0.1619, suggesting some simulations did run
3. **Files show last test values**: Current files show `l_pmos=3.0u, w_pmos=120u, ibias=150u` (from last extreme test)

## Solutions

### Solution 1: Clear Results Directory Before Each Run
```python
import shutil
if RESULTS_DIR.exists():
    shutil.rmtree(RESULTS_DIR)
```

### Solution 2: Use Line-by-Line Parameter Replacement
Instead of regex, replace parameters line by line:
```python
for line in lines:
    if 'w_pmos=' in line:
        line = re.sub(r'w_pmos=[\d.]+u', f'w_pmos={w}', line)
    if 'l_pmos=' in line:
        line = re.sub(r'l_pmos=[\d.]+u', f'l_pmos={l}', line)
    if 'ibias=' in line:
        line = re.sub(r'ibias=[\d.]+u', f'ibias={ib}', line)
```

### Solution 3: Verify Parameters Before Simulation
Add verification step:
```python
# After updating files, verify they were updated correctly
with open(FVF_CIR, 'r') as f:
    content = f.read()
    assert f'w_pmos={w}' in content
    assert f'l_pmos={l}' in content
    assert f'ibias={ib}' in content
```

### Solution 4: Use Unique Result Directories
```python
RESULTS_DIR = BASE_DIR / "ReferenceBuffer" / "testbench" / "results" / f"tb_fvf_only_{opt['name']}" / "tb_fvf_only.raw"
```

## Recommended Fix

The most likely issue is **Issue 1** (cached results). The fix should:

1. **Clear results directory** before each simulation
2. **Verify parameters** are actually updated in files
3. **Check simulation log** to confirm new parameters were used
4. **Use unique result directories** for each optimization

## Next Steps

1. Fix the optimization script to clear results between runs
2. Improve parameter update mechanism
3. Add verification steps
4. Re-run optimization sweep with fixes
