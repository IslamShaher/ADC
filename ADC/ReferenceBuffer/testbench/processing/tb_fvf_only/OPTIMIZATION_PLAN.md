# FVF Circuit Optimization Plan

## Current Status
- **M2 gm/gds = 3.49** (target: > 10)
- **M2 VDS = -0.1185 V**
- **M2 in saturation** ✅
- **M2 gds = 621.75 μS** (high)

## Optimization Options

### Option 1: Increase Channel Length (l_pmos)
**Theory**: Longer channel reduces channel length modulation, reducing gds
- **Try**: l_pmos = 1.2u, 1.5u, 2.0u
- **Expected**: Lower gds, higher gm/gds
- **Risk**: May push M2 into triode if VDSAT increases too much

### Option 2: Further Increase Bias Current
**Theory**: Higher current increases gm, may improve VDS
- **Try**: ibias = 300u, 400u, 500u
- **Expected**: Higher gm, potentially better VDS
- **Risk**: More power, may affect VDSAT

### Option 3: Optimize Device Width
**Theory**: Balance between gm and gds
- **Try**: w_pmos = 120u, 150u, 200u, 240u
- **Expected**: Find optimal width for best gm/gds
- **Risk**: May affect VDSAT and saturation margin

### Option 4: Different Sizes for M2 and M3
**Theory**: M2 and M3 can have different sizes for optimization
- **Try**: 
  - M2: w=180u, l=1.2u (optimize for gm/gds)
  - M3: w=90u, l=0.6u (keep original)
- **Expected**: Optimize M2 independently
- **Risk**: Circuit topology may need adjustment

### Option 5: Increase Channel Length with Adjusted Width
**Theory**: Longer channel + adjusted width for balance
- **Try**: l_pmos = 1.2u, w_pmos = 150u
- **Expected**: Lower gds while maintaining saturation
- **Risk**: Need to balance carefully

### Option 6: Combined Approach
**Theory**: Multiple parameters together
- **Try**: 
  - l_pmos = 1.5u, w_pmos = 150u, ibias = 250u
- **Expected**: Best overall performance
- **Risk**: More complex optimization

## Test Matrix

| Option | l_pmos | w_pmos | ibias | M2/M3 Same? | Priority |
|--------|--------|--------|-------|------------|----------|
| 1a     | 1.2u   | 180u   | 200u  | Yes        | High     |
| 1b     | 1.5u   | 180u   | 200u  | Yes        | High     |
| 1c     | 2.0u   | 180u   | 200u  | Yes        | Medium   |
| 2a     | 0.9u   | 180u   | 300u  | Yes        | Medium   |
| 2b     | 0.9u   | 180u   | 400u  | Yes        | Medium   |
| 3a     | 0.9u   | 120u   | 200u  | Yes        | Low      |
| 3b     | 0.9u   | 150u   | 200u  | Yes        | Low      |
| 3c     | 0.9u   | 240u   | 200u  | Yes        | Low      |
| 4      | 1.2u/0.6u | 180u/90u | 200u | No (M2/M3) | High     |
| 5      | 1.2u   | 150u   | 200u  | Yes        | High     |
| 6      | 1.5u   | 150u   | 250u  | Yes        | High     |

## Success Criteria
- M2 in saturation (margin > 0)
- M2 gm/gds > 10 ✅
- M3 properly biased (gm/gds > 10) ✅
- Reasonable power consumption

## Testing Order
1. Option 1 (l_pmos variations) - Most likely to help
2. Option 4 (different M2/M3 sizes) - Flexible optimization
3. Option 5 (balanced approach)
4. Option 6 (combined)
5. Option 2 (higher bias) - If needed
6. Option 3 (width variations) - Fine-tuning
