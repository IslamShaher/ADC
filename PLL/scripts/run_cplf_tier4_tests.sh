#!/bin/bash
# Run Tier 4 CP/LF testbenches on VM
# Tier 4: tb_lf_kvco_sensitivity, tb_cplf_integrated

VM_HOST="root@192.168.1.16"
VM_PASSWORD="elc411"
VM_HOSTKEY="f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
SSH_OPTS="-hostkey $VM_HOSTKEY"
VM_DIR="/tmp/PLL"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

declare -a TIER4=(
    "PLL/LoopFilter/testbench/netlists/tb_lf_kvco_sensitivity.scs:LoopFilter"
    "PLL/testbench/netlists/tb_cplf_integrated.scs:PLL"
)

echo "PLL CP/LF Tier 4 Test Suite"
cd "$ROOT"
plink -pw $VM_PASSWORD $SSH_OPTS $VM_HOST "mkdir -p $VM_DIR"

for entry in "${TIER4[@]}"; do
    netlist="${entry%%:*}"
    block="${entry##*:}"
    tb_name="$(basename "$netlist" .scs)"
    if [ "$block" = "PLL" ]; then
        results_dir="PLL/testbench/results/$tb_name"
    else
        results_dir="PLL/$block/testbench/results/$tb_name"
    fi
    [ -f "$netlist" ] || continue
    echo "  [ $tb_name ]"
    mkdir -p "$results_dir"
    pscp -pw $VM_PASSWORD $SSH_OPTS "$netlist" "$VM_HOST:$VM_DIR/"
    # Copy circuit netlist for testbenches that include lf_passive.scs
    if [ "$tb_name" = "tb_lf_kvco_sensitivity" ] || [ "$tb_name" = "tb_cplf_integrated" ]; then
        pscp -pw $VM_PASSWORD $SSH_OPTS "PLL/LoopFilter/circuit/lf_passive.scs" "$VM_HOST:$VM_DIR/" 2>/dev/null || true
    fi
    plink -pw $VM_PASSWORD $SSH_OPTS $VM_HOST "cd $VM_DIR && source /opt/cadence/setup.sh 2>/dev/null; timeout 600 spectre -format psfascii $(basename $netlist) > ${tb_name}.log 2>&1"
    pscp -pw $VM_PASSWORD -r $SSH_OPTS "$VM_HOST:$VM_DIR/${tb_name}.raw" "$results_dir/" 2>/dev/null
    pscp -pw $VM_PASSWORD $SSH_OPTS "$VM_HOST:$VM_DIR/${tb_name}.log" "$results_dir/" 2>/dev/null
done
echo "Verify: python PLL/ChargePump/testbench/processing/verify_tier4_specs.py"
