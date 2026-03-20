## CDAC schematic (from `tb_cdac_code_sweep_fullbits.scs`)

This schematic matches the **simulated** topology:
- **Fully differential** binary-weighted CDAC (11 bits, weights 1..1024)
- **Top plates**: `voutp`, `voutn`
- **Bottom plates**: `bp<i>`, `bn<i>`
- **Reset**:
  - Bottom plates clamped to `Vcm` when `vreset=1`
  - Top plates clamped to `Vcm` when `vreset=1`
- **Convert**:
  - After reset releases, each bit `b<i>` connects:
    - `bp<i>` → `Vrefp` if `b<i>=1` else `Vrefn`
    - `bn<i>` → `Vrefn` if `b<i>=1` else `Vrefp` (complementary)

### One-bit cell (bit *i*)

```text
                  (TOP PLATES)
                ┌───────────┐
                │           │
              voutp       voutn
                │           │
               || Ci       || Ci          Ci = 2^i * Cu
                │           │
               bp_i        bn_i          (BOTTOM PLATES)
                │           │
       ┌────────┴───┐   ┌───┴────────┐
       │            │   │            │
   [RST→Vcm]    [b_i]  [RST→Vcm]   [b_i]  (switch network)
       │            │   │            │
      Vcm     Vrefp/Vrefn Vcm     Vrefn/Vrefp
```

### Full CDAC (conceptual)

```mermaid
flowchart LR
  subgraph P["Positive CDAC (voutp)"]
    VOUTP((voutp))
    VOUTP_RST["Top-plate reset clamp\nvoutp↔Vcm when vreset=1"]
    VOUTP --- VOUTP_RST --- VCM[(Vcm)]

    C0P["C0 (1*Cu)"] --- BP0((bp0))
    C1P["C1 (2*Cu)"] --- BP1((bp1))
    C2P["C2 (4*Cu)"] --- BP2((bp2))
    C3P["C3 (8*Cu)"] --- BP3((bp3))
    C4P["C4 (16*Cu)"] --- BP4((bp4))
    C5P["C5 (32*Cu)"] --- BP5((bp5))
    C6P["C6 (64*Cu)"] --- BP6((bp6))
    C7P["C7 (128*Cu)"] --- BP7((bp7))
    C8P["C8 (256*Cu)"] --- BP8((bp8))
    C9P["C9 (512*Cu)"] --- BP9((bp9))
    C10P["C10 (1024*Cu)"] --- BP10((bp10))

    VOUTP --- C0P
    VOUTP --- C1P
    VOUTP --- C2P
    VOUTP --- C3P
    VOUTP --- C4P
    VOUTP --- C5P
    VOUTP --- C6P
    VOUTP --- C7P
    VOUTP --- C8P
    VOUTP --- C9P
    VOUTP --- C10P

    BP0_SW["Bottom switch bp0:\nreset→Vcm; b0=1→Vrefp else→Vrefn"]
    BP1_SW["Bottom switch bp1:\nreset→Vcm; b1=1→Vrefp else→Vrefn"]
    BP2_SW["..."]
    BP10_SW["Bottom switch bp10:\nreset→Vcm; b10=1→Vrefp else→Vrefn"]

    BP0 --- BP0_SW
    BP1 --- BP1_SW
    BP2 --- BP2_SW
    BP10 --- BP10_SW

    VREFP[(Vrefp)] --- BP0_SW
    VREFN[(Vrefn)] --- BP0_SW
    VREFP --- BP10_SW
    VREFN --- BP10_SW
    VCM --- BP0_SW
    VCM --- BP10_SW
  end

  subgraph N["Negative CDAC (voutn)"]
    VOUTN((voutn))
    VOUTN_RST["Top-plate reset clamp\nvoutn↔Vcm when vreset=1"]
    VOUTN --- VOUTN_RST --- VCM

    C0N["C0 (1*Cu)"] --- BN0((bn0))
    C1N["C1 (2*Cu)"] --- BN1((bn1))
    C2N["..."] --- BN2((bn2))
    C10N["C10 (1024*Cu)"] --- BN10((bn10))

    VOUTN --- C0N
    VOUTN --- C1N
    VOUTN --- C2N
    VOUTN --- C10N

    BN0_SW["Bottom switch bn0:\nreset→Vcm; b0=1→Vrefn else→Vrefp (complement)"]
    BN10_SW["Bottom switch bn10:\nreset→Vcm; b10=1→Vrefn else→Vrefp (complement)"]
    BN0 --- BN0_SW
    BN10 --- BN10_SW

    VREFP --- BN0_SW
    VREFN --- BN0_SW
    VREFP --- BN10_SW
    VREFN --- BN10_SW
    VCM --- BN0_SW
    VCM --- BN10_SW
  end

  %% Differential output
  VOUTP --- VDIFF["Vdiff = voutp - voutn"] --- VOUTN
```

