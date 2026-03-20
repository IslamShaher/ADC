#!/bin/bash
# Script to copy ADC netlist and run Spectre simulation on remote VM
# Results organized in block/testbench/results/
# Based on run_simulation.sh pattern

# Configuration
VM_HOST="root@192.168.1.10"
VM_PASSWORD="elc411"
VM_HOSTKEY="f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
SSH_OPTS="-hostkey $VM_HOSTKEY"

# Get netlist file from argument or use default
NETLIST_FILE="${1:-ADC/CDAC/testbench/netlists/tb_cdac_settling.scs}"

if [ ! -f "$NETLIST_FILE" ]; then
    echo "Error: Netlist file not found: $NETLIST_FILE"
    echo "Usage: $0 [netlist_file.scs]"
    echo ""
    echo "Expected path structure: ADC/[Block]/testbench/netlists/[testbench].scs"
    exit 1
fi

echo "=========================================="
echo "ADC Simulation on VM"
echo "=========================================="
echo "Netlist: $NETLIST_FILE"
echo ""

# Extract paths
NETLIST_NAME=$(basename "$NETLIST_FILE")
TB_NAME="${NETLIST_NAME%.scs}"
NETLIST_DIR=$(dirname "$NETLIST_FILE")
TESTBENCH_DIR=$(dirname "$NETLIST_DIR")  # Go up from netlists/
RESULTS_DIR="$TESTBENCH_DIR/results/$TB_NAME"
PROCESSING_DIR="$TESTBENCH_DIR/processing/$TB_NAME"

# Create directories
mkdir -p "$RESULTS_DIR"
mkdir -p "$PROCESSING_DIR"

VM_NETLIST="/tmp/$NETLIST_NAME"
VM_RESULTS="/tmp/${TB_NAME}.raw"

echo "Results will be saved to: $RESULTS_DIR"
echo "Processing will be saved to: $PROCESSING_DIR"
echo ""

echo "[Step 1] Copying netlist to VM..."
pscp -pw $VM_PASSWORD $SSH_OPTS "$NETLIST_FILE" "$VM_HOST:$VM_NETLIST"

if [ $? -eq 0 ]; then
    echo "  ✓ Netlist copied successfully"
else
    echo "  ✗ Failed to copy netlist"
    exit 1
fi

echo ""
echo "[Step 2] Running Spectre simulation on VM..."
echo "  This may take a few minutes..."

plink -pw $VM_PASSWORD $SSH_OPTS $VM_HOST << ENDSSH
cd /tmp
source /opt/cadence/setup.sh 2>/dev/null || source ~/.bashrc 2>/dev/null || true
cadence
timeout 600 spectre -format psfascii $VM_NETLIST > ${TB_NAME}.log 2>&1
echo "Simulation exit code: \$?"
ENDSSH

if [ $? -eq 0 ]; then
    echo "  ✓ Simulation completed"
else
    echo "  ✗ Simulation failed"
    exit 1
fi

echo ""
echo "[Step 3] Copying results from VM..."
pscp -pw $VM_PASSWORD -r $SSH_OPTS "$VM_HOST:$VM_RESULTS" "$RESULTS_DIR/" 2>/dev/null
pscp -pw $VM_PASSWORD $SSH_OPTS "$VM_HOST:/tmp/${TB_NAME}.log" "$RESULTS_DIR/" 2>/dev/null

if [ $? -eq 0 ]; then
    echo "  ✓ Results copied to local directory"
    
    # Create processing README
    echo "# Processing results for $TB_NAME" > "$PROCESSING_DIR/README.md"
    echo "Results location: $RESULTS_DIR" >> "$PROCESSING_DIR/README.md"
    echo "Netlist: $NETLIST_FILE" >> "$PROCESSING_DIR/README.md"
    
    echo ""
    echo "=========================================="
    echo "✓ Simulation complete!"
    echo "=========================================="
    echo ""
    echo "Results in: $RESULTS_DIR"
    echo "  - ${TB_NAME}.raw/ (simulation results)"
    echo "  - ${TB_NAME}.log (simulation log)"
    echo ""
    echo "Processing in: $PROCESSING_DIR"
else
    echo "  ✗ Failed to copy results"
fi
