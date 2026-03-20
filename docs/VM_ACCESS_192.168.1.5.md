# How We Access 192.168.1.5 (VMware) in This Project

This project accesses the VMware machine at **192.168.1.5** in two ways: **PuTTY (plink/pscp)** for automation and **SSH** for manual use.

---

## 1. PuTTY (plink / pscp) — primary method

Used by scripts and automation across the repo. Requires **plink** and **pscp** (PuTTY command-line tools) on your PATH.

| Item | Value |
|------|--------|
| **Host** | `192.168.1.5` |
| **User** | `root` |
| **Password** | `elc411` |
| **Host key** | `f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b` |

**Run a command on the VM:**
```bash
plink -pw elc411 -hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b root@192.168.1.5 "your command here"
```

**Copy file to VM:**
```bash
pscp -pw elc411 -hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b localfile root@192.168.1.5:/path/on/vm
```

**Copy file from VM:**
```bash
pscp -pw elc411 -hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b root@192.168.1.5:/path/on/vm/file localfile
```

**Quick connectivity test:**
```bash
plink -pw elc411 -hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b root@192.168.1.5 "echo TEST_OK"
```

---

## 2. SSH — manual use

For interactive login (e.g. from Windows with OpenSSH or from WSL/Git Bash). The VM uses legacy host key types, so options are needed:

```bash
ssh -o HostKeyAlgorithms=+ssh-rsa -o PubkeyAcceptedAlgorithms=+ssh-rsa root@192.168.1.5
```

Password when prompted: **`elc411`**

If your client also needs `ssh-dss`:
```bash
ssh -o HostKeyAlgorithms=+ssh-rsa,ssh-dss -o PubkeyAcceptedKeyTypes=+ssh-rsa,ssh-dss root@192.168.1.5
```

---

## Where it’s defined in this directory

| Purpose | Location |
|--------|----------|
| Central automation (run_command, copy, Spectre runs) | `ADC/scripts/automate_ADC_simulation.py` — `VM_HOST`, `VM_PASSWORD`, `VM_HOSTKEY`, `SSH_OPTS` |
| LNA layout (copy .il, run Virtuoso) | `LNA_LAYOUT_README.md` |
| VM connectivity check | `check_vm_network.py` |
| FVF / refbuf simulations | `ADC/ReferenceBuffer/testbench/processing/run_fvf_*.py`, `run_fvf_settling_simulation.py`, etc. |
| SAR FFT sim | `ADC/System/processing/run_sar_fft_sim.py` |
| VCO automation | `automate_VCO_simulation.py`, `sweep_VCO_*.py`, `automate_sweep_complete.py` |
| Bootstrap / ADC shell scripts | `ADC/scripts/run_*_tests.sh`, `ADC/TimeInterleaveMUX/scripts/run_bootstrap_switch_tests.sh` |
| Network troubleshooting | `FIX_VM_NETWORK.md` |
| General SSH + password | `README.md` |

---

## Summary

- **Automation:** Use **plink** / **pscp** with `-pw elc411` and `-hostkey f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b` and `root@192.168.1.5`.
- **Manual login:** Use **SSH** with the legacy key options above and password **`elc411`**.
