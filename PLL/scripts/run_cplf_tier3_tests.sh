#!/bin/bash
# Run all Tier 3 CP/LF noise testbenches on VM
# Tier 3: tb_cp_noise, tb_lf_noise

VM_HOST="root@192.168.1.16"
VM_PASSWORD="elc411"
VM_HOSTKEY="f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
SSH_OPTS="-hostkey $VM_HOSTKEY"

VM_DIR="/tmp/PLL"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

declare -a TIER3=(
    "PLL/ChargePump/testbench/netlists/tb_cp_noise.scs:ChargePump"
    "PLL/LoopFilter/testbench/netlists/tb_lf_noise.scs:LoopFilter"
)

echo "=========================================="
echo "PLL CP/LF Tier 3 (Noise) Test Suite"
echo "=========================================="

cd "$ROOT"
mkdir -p PLL/ChargePump/testbench/results
mkdir -p PLL/LoopFilter/testbench/results

echo ""
plink -pw $VM_PASSWORD $SSH_OPTS $VM_HOST "mkdir -p $VM_DIR"

for entry in "${TIER3[@]}"; do
    netlist="${entry%%:*}"
    block="${entry##*:}"
    tb_name="$(basename "$netlist" .scs)"
    results_dir="PLL/$block/testbench/results/$tb_name"

    if [ ! -f "$netlist" ]; then
        echo "  Skip $tb_name (not found)"
        continue
    fi

    echo ""
    echo "  [ $tb_name ]"
    mkdir -p "$results_dir"
    pscp -pw $VM_PASSWORD $SSH_OPTS "$netlist" "$VM_HOST:$VM_DIR/"
    plink -pw $VM_PASSWORD $SSH_OPTS $VM_HOST "cd $VM_DIR && source /opt/cadence/setup.sh 2>/dev/null; timeout 600 spectre -format psfascii $(basename $netlist) > ${tb_name}.log 2>&1"
    pscp -pw $VM_PASSWORD -r $SSH_OPTS "$VM_HOST:$VM_DIR/${tb_name}.raw" "$results_dir/" 2>/dev/null
    pscp -pw $VM_PASSWORD $SSH_OPTS "$VM_HOST:$VM_DIR/${tb_name}.log" "$results_dir/" 2>/dev/null
done

echo ""
echo "Tier 3 done. Verify: python PLL/ChargePump/testbench/processing/verify_tier3_specs.py"
