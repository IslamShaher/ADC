#!/bin/bash
# Run bootstrapped switch testbench on remote VM (same style as CDAC tests)

VM_HOST="root@192.168.1.12"
VM_PASSWORD="elc411"
VM_HOSTKEY="f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
SSH_OPTS="-hostkey $VM_HOSTKEY"

TI_DIR="ADC/TimeInterleaveMUX/testbench"
NETLISTS_DIR="$TI_DIR/netlists"
RESULTS_DIR="$TI_DIR/results"
PROCESSING_DIR="$TI_DIR/processing"
VM_DIR="/tmp/ADC/TimeInterleaveMUX"

TESTBENCH="tb_bootstrap_switch_tran.scs"

echo "=========================================="
echo "Bootstrapped Switch Testbench"
echo "=========================================="

mkdir -p "$NETLISTS_DIR"
mkdir -p "$RESULTS_DIR"
mkdir -p "$PROCESSING_DIR"

echo ""
echo "[Setup] Creating VM directory..."
plink -pw $VM_PASSWORD $SSH_OPTS $VM_HOST "mkdir -p $VM_DIR"

echo ""
echo "[Step 1] Copying testbench to VM..."
if [ -f "$NETLISTS_DIR/$TESTBENCH" ]; then
    echo "  Copying $TESTBENCH..."
    pscp -pw $VM_PASSWORD $SSH_OPTS "$NETLISTS_DIR/$TESTBENCH" "$VM_HOST:$VM_DIR/"
else
    echo "  ✗ Error: $NETLISTS_DIR/$TESTBENCH not found"
    exit 1
fi

TB_NAME="${TESTBENCH%.scs}"
TB_RESULTS_DIR="$RESULTS_DIR/$TB_NAME"
TB_PROCESSING_DIR="$PROCESSING_DIR/$TB_NAME"

mkdir -p "$TB_RESULTS_DIR"
mkdir -p "$TB_PROCESSING_DIR"

echo ""
echo "[Step 2] Running testbench on VM..."
plink -pw $VM_PASSWORD $SSH_OPTS $VM_HOST << ENDSSH
cd $VM_DIR
source /opt/cadence/setup.sh 2>/dev/null || source ~/.bashrc 2>/dev/null || true
cadence
timeout 600 spectre -format psfascii $TESTBENCH > ${TESTBENCH}.log 2>&1
echo "Exit code: \$?"
ENDSSH

echo ""
echo "[Step 3] Copying results back..."
pscp -pw $VM_PASSWORD -r $SSH_OPTS "$VM_HOST:$VM_DIR/${TB_NAME}.raw" "$TB_RESULTS_DIR/" 2>/dev/null
pscp -pw $VM_PASSWORD $SSH_OPTS "$VM_HOST:$VM_DIR/${TESTBENCH}.log" "$TB_RESULTS_DIR/" 2>/dev/null

echo ""
echo "[Step 4] Creating processing directory..."
echo "# Processing results for $TB_NAME" > "$TB_PROCESSING_DIR/README.md"
echo "Results location: $TB_RESULTS_DIR" >> "$TB_PROCESSING_DIR/README.md"

echo ""
echo "=========================================="
echo "✓ Bootstrapped Switch Testbench Complete"
echo "=========================================="
echo "Netlist: $NETLISTS_DIR/$TESTBENCH"
echo "Results: $TB_RESULTS_DIR/"
echo "Processing: $TB_PROCESSING_DIR/"

