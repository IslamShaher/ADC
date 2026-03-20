#!/bin/bash
# Run single Charge Pump or Loop Filter testbench on VM
# Same pattern as ADC/scripts/run_adc_simulation.sh
# Usage: ./PLL/scripts/run_cplf_simulation.sh [netlist_file.scs]

VM_HOST="root@192.168.1.16"
VM_PASSWORD="elc411"
VM_HOSTKEY="f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
SSH_OPTS="-hostkey $VM_HOSTKEY"

NETLIST_FILE="${1:-PLL/ChargePump/testbench/netlists/tb_cp_pump_char.scs}"

if [ ! -f "$NETLIST_FILE" ]; then
    echo "Error: Netlist file not found: $NETLIST_FILE"
    echo "Usage: $0 [netlist_file.scs]"
    echo ""
    echo "Examples:"
    echo "  $0 PLL/ChargePump/testbench/netlists/tb_cp_pump_char.scs"
    echo "  $0 PLL/ChargePump/testbench/netlists/tb_cp_output_impedance.scs"
    echo "  $0 PLL/LoopFilter/testbench/netlists/tb_lf_transfer.scs"
    exit 1
fi

echo "=========================================="
echo "PLL CP/LF Simulation on VM"
echo "=========================================="
echo "Netlist: $NETLIST_FILE"
echo ""

NETLIST_NAME=$(basename "$NETLIST_FILE")
TB_NAME="${NETLIST_NAME%.scs}"
NETLIST_DIR=$(dirname "$NETLIST_FILE")
TESTBENCH_DIR=$(dirname "$NETLIST_DIR")
RESULTS_DIR="$TESTBENCH_DIR/results/$TB_NAME"
PROCESSING_DIR="$TESTBENCH_DIR/processing/$TB_NAME"

mkdir -p "$RESULTS_DIR"
mkdir -p "$PROCESSING_DIR"

VM_NETLIST="/tmp/PLL/$NETLIST_NAME"
VM_RESULTS="/tmp/PLL/${TB_NAME}.raw"

echo "Results: $RESULTS_DIR"
echo ""

echo "[Step 1] Copying netlist to VM..."
plink -pw $VM_PASSWORD $SSH_OPTS $VM_HOST "mkdir -p /tmp/PLL"
pscp -pw $VM_PASSWORD $SSH_OPTS "$NETLIST_FILE" "$VM_HOST:$VM_NETLIST"

if [ $? -eq 0 ]; then
    echo "  Done"
else
    echo "  Failed"
    exit 1
fi

echo ""
echo "[Step 2] Running Spectre on VM..."
plink -pw $VM_PASSWORD $SSH_OPTS $VM_HOST << ENDSSH
cd /tmp/PLL
source /opt/cadence/setup.sh 2>/dev/null || source ~/.bashrc 2>/dev/null || true
cadence
timeout 600 spectre -format psfascii $NETLIST_NAME > ${TB_NAME}.log 2>&1
echo "Exit: \$?"
ENDSSH

echo ""
echo "[Step 3] Copying results..."
pscp -pw $VM_PASSWORD -r $SSH_OPTS "$VM_HOST:$VM_RESULTS" "$RESULTS_DIR/" 2>/dev/null
pscp -pw $VM_PASSWORD $SSH_OPTS "$VM_HOST:/tmp/PLL/${TB_NAME}.log" "$RESULTS_DIR/" 2>/dev/null

echo ""
echo "=========================================="
echo "Done"
echo "=========================================="
echo "Results: $RESULTS_DIR"
echo "  - ${TB_NAME}.raw/"
echo "  - ${TB_NAME}.log"
