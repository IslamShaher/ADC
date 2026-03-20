#!/bin/bash
# Run all Tier 1 CP/LF testbenches on VM (same pattern as run_refbuf_tests.sh)
# Tier 1: tb_cp_pump_char, tb_lf_transfer, tb_cp_output_impedance

VM_HOST="root@192.168.1.16"
VM_PASSWORD="elc411"
VM_HOSTKEY="f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
SSH_OPTS="-hostkey $VM_HOSTKEY"

VM_DIR="/tmp/PLL"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

# Tier 1 testbenches: (netlist_path, results_subdir)
# results_subdir used to place results under correct block
declare -a TIER1=(
    "PLL/ChargePump/testbench/netlists/tb_cp_pump_char.scs:ChargePump"
    "PLL/LoopFilter/testbench/netlists/tb_lf_transfer.scs:LoopFilter"
    "PLL/ChargePump/testbench/netlists/tb_cp_output_impedance.scs:ChargePump"
)

echo "=========================================="
echo "PLL CP/LF Tier 1 Test Suite"
echo "=========================================="

cd "$ROOT"
mkdir -p PLL/ChargePump/testbench/results
mkdir -p PLL/LoopFilter/testbench/results
mkdir -p PLL/ChargePump/testbench/processing
mkdir -p PLL/LoopFilter/testbench/processing

echo ""
echo "[Setup] Creating VM directory..."
plink -pw $VM_PASSWORD $SSH_OPTS $VM_HOST "mkdir -p $VM_DIR"

for entry in "${TIER1[@]}"; do
    netlist="${entry%%:*}"
    block="${entry##*:}"
    tb_name="$(basename "$netlist" .scs)"
    results_dir="PLL/$block/testbench/results/$tb_name"
    processing_dir="PLL/$block/testbench/processing/$tb_name"

    if [ ! -f "$netlist" ]; then
        echo "  Skip $tb_name (not found)"
        continue
    fi

    echo ""
    echo "  [ $tb_name ]"
    mkdir -p "$results_dir"
    mkdir -p "$processing_dir"

    echo "    Copy netlist..."
    pscp -pw $VM_PASSWORD $SSH_OPTS "$netlist" "$VM_HOST:$VM_DIR/"

    echo "    Run Spectre..."
    plink -pw $VM_PASSWORD $SSH_OPTS $VM_HOST << ENDSSH
cd $VM_DIR
source /opt/cadence/setup.sh 2>/dev/null || source ~/.bashrc 2>/dev/null || true
cadence
timeout 600 spectre -format psfascii $(basename $netlist) > ${tb_name}.log 2>&1
ENDSSH

    echo "    Copy results..."
    pscp -pw $VM_PASSWORD -r $SSH_OPTS "$VM_HOST:$VM_DIR/${tb_name}.raw" "$results_dir/" 2>/dev/null
    pscp -pw $VM_PASSWORD $SSH_OPTS "$VM_HOST:$VM_DIR/${tb_name}.log" "$results_dir/" 2>/dev/null

    echo "    # $tb_name" > "$processing_dir/README.md"
    echo "Results: $results_dir" >> "$processing_dir/README.md"
done

echo ""
echo "=========================================="
echo "Tier 1 CP/LF tests done"
echo "=========================================="
echo "Results: PLL/ChargePump/testbench/results/, PLL/LoopFilter/testbench/results/"
