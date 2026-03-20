# CTLE Topology Reconstruction From Gondi/Razavi Paper

This note reconstructs the circuit connections needed to build a first gm-only
CTLE simulation from the Gondi/Razavi paper. The goal is not a transistor-faithful
redraw; it is a connection-faithful block translation that preserves the signal
path, tuning knobs, and dominant pole-zero behavior.

## 1. Fig. 2: RC-Degenerated Differential Pair

### Paper-level connection intent
- Differential inputs drive a differential transconductor pair.
- Each half of the transconductor uses a frequency-dependent degeneration network.
- The degeneration creates:
- lower low-frequency gain
- reduced degeneration at high frequency
- one real zero that produces CTLE boost
- Output nodes are resistively loaded and then drive the next stage.

### gm-only translation used here
- Differential input nodes: `inp`, `inn`
- Internal peaking-control nodes: `vgm_p`, `vgm_n`
- Each control node is driven from the previous node through a parallel `Rdeg || Cdeg`
  coupling path so that high-frequency content couples more strongly than low-frequency content.
- A differential VCCS pair converts `vgm_p - vgm_n` into output current.
- Resistive and capacitive loads create the dominant output poles.

### Connectivity summary
- `inp -> (Rdeg || Cdeg) -> vgm_p`
- `inn -> (Rdeg || Cdeg) -> vgm_n`
- `GmP(outp,vss) controlled by (vgm_p, vgm_n)`
- `GmN(outn,vss) controlled by (vgm_n, vgm_p)`
- `Rload/Lshunt` connect each output back to `vdd`
- `Cload` connects each output to `vss`

## 2. Fig. 3: Passive High-Pass / Peaking Network

### Paper-level connection intent
- A passive front-end network provides gain boost before the active equalizer stages.
- A zero is created by the input series path and a pole by the loading/termination seen by that path.
- With series inductive peaking, the passive front-end can tolerate more input capacitance.

### gm-only translation used here
- A series capacitor is placed in each differential input path.
- Each passive boost node is weakly biased back to an internally generated common-mode voltage.
- The passive boost node then drives the RC-degenerated active gm cell.
- An optional series inductor in the output load is exposed as a parameter because it is easier
  to stabilize in the first gm-only model than putting the inductor directly at the input.

### Connectivity summary
- `inp -> Cpk -> npre_p`
- `inn -> Cpk -> npre_n`
- `npre_p -> Rbias_pre -> vcm_int`
- `npre_n -> Rbias_pre -> vcm_int`
- `npre_p/npre_n -> active gm stage`

## 3. Fig. 6: Equalizer Filter I

### Paper-level connection intent
- Five-stage cascade.
- Three peaking stages are interspersed with two gain stages.
- Reverse scaling reduces loading from one stage to the next.
- Some stage-to-stage interfaces are AC-coupled to isolate common-mode levels.
- Tuning changes degeneration resistance and varactor capacitance together.

### gm-only first-pass decision
- We do not build all five stages immediately.
- First simulation block = one passive input boost section + one active RC-degenerated gm stage.
- This is the minimum circuit that still preserves the key paper mechanisms:
- passive pre-emphasis
- active CTLE zero/pole shaping
- future expandability to cascaded reverse-scaled stages

### How this maps forward
- Stage 1 in the gm-only chain corresponds to one peaking stage in Fig. 6.
- Later, additional stages can be cascaded by reusing the same subcircuit with:
- smaller `gm`
- smaller `cin_gm`
- smaller `c_load`
- adjusted `rload`

## 4. Fig. 8: Equalizer Filter II

### Paper-level connection intent
- A passive peaking path and an all-pass path run in parallel.
- Their outputs are interpolated/summed for boost tuning.
- A phase-correction block is inserted in the all-pass path to reduce delay mismatch.

### gm-only first-pass decision
- The first circuit does not implement the full two-path interpolation architecture.
- Instead, the chosen first-pass circuit preserves the more important front-end passive path
  and one active peaking path.
- If the first CTLE stage meets the boost target but tuning range is too narrow, the next
  evolution should be:
- add an all-pass path
- add a differential summing node
- tune the interpolation coefficient instead of only `Rdeg/Cdeg`

## 5. Selected First Simulation Topology

The first simulation topology is therefore:

1. Differential source
2. Passive high-pass input peaking network
3. RC-coupled control path into a differential VCCS stage
4. Resistive + optional inductive output loading
5. Output capacitance to create the high-frequency poles

This is the simplest circuit that is still structurally faithful to the paper and
appropriate for gm-only Spectre exploration.

## 6. Files Implemented From This Reconstruction

- `ctle_gm_rcdeg.scs`
- `tb_ctle_gm_rcdeg_ac.scs`

These files are intended as the first AC-only verification step before any eye,
jitter, BER, or transistor-level implementation.
