#!/bin/bash
# Script to run all Reference Buffer testbenches on VM
# Results organized in ReferenceBuffer/testbench/results/
# Processing in ReferenceBuffer/testbench/processing/

VM_HOST="root@192.168.1.10"
VM_PASSWORD="elc411"
VM_HOSTKEY="f1:e2:e7:2c:d1:b0:2a:f7:4c:19:0e:26:45:b2:7f:8b"
SSH_OPTS="-hostkey $VM_HOSTKEY"

REFBUF_DIR="ADC/ReferenceBuffer/testbench"
NETLISTS_DIR="$REFBUF_DIR/netlists"
RESULTS_DIR="$REFBUF_DIR/results"
PROCESSING_DIR="$REFBUF_DIR/processing"
VM_DIR="/tmp/ADC/ReferenceBuffer"

# List of testbenches
TESTBENCHES=(
    "tb_refbuf_noise.scs"
    "tb_refbuf_psrr.scs"
    "tb_refbuf_settling.scs"
    "tb_refbuf_crosstalk.scs"
    "tb_refbuf_load_reg.scs"
)

echo "=========================================="
echo "Reference Buffer Test Suite"
echo "=========================================="

# Create local directories
mkdir -p "$NETLISTS_DIR"
mkdir -p "$RESULTS_DIR"
mkdir -p "$PROCESSING_DIR"

# Create VM directory
echo ""
echo "[Setup] Creating VM directory..."
plink -pw $VM_PASSWORD $SSH_OPTS $VM_HOST "mkdir -p $VM_DIR"

# Copy all testbenches
echo ""
echo "[Step 1] Copying testbenches to VM..."
for tb in "${TESTBENCHES[@]}"; do
    if [ -f "$NETLISTS_DIR/$tb" ]; then
        echo "  Copying $tb..."
        pscp -pw $VM_PASSWORD $SSH_OPTS "$NETLISTS_DIR/$tb" "$VM_HOST:$VM_DIR/"
    else
        echo "  ⚠ Warning: $NETLISTS_DIR/$tb not found (skipping)"
    fi
done

# Run each testbench
echo ""
echo "[Step 2] Running testbenches..."
for tb in "${TESTBENCHES[@]}"; do
    if [ -f "$NETLISTS_DIR/$tb" ]; then
        tb_name="${tb%.scs}"
        tb_results_dir="$RESULTS_DIR/$tb_name"
        tb_processing_dir="$PROCESSING_DIR/$tb_name"
        
        mkdir -p "$tb_results_dir"
        mkdir -p "$tb_processing_dir"
        
        echo ""
        echo "  Running $tb..."
        plink -pw $VM_PASSWORD $SSH_OPTS $VM_HOST << ENDSSH
cd $VM_DIR
source /opt/cadence/setup.sh 2>/dev/null || source ~/.bashrc 2>/dev/null || true
cadence
timeout 600 spectre -format psfascii $tb > ${tb}.log 2>&1
echo "Exit code: \$?"
ENDSSH
        
        # Copy results back
        echo "  Copying results to $tb_results_dir..."
        pscp -pw $VM_PASSWORD -r $SSH_OPTS "$VM_HOST:$VM_DIR/${tb_name}.raw" "$tb_results_dir/" 2>/dev/null
        pscp -pw $VM_PASSWORD $SSH_OPTS "$VM_HOST:$VM_DIR/${tb}.log" "$tb_results_dir/" 2>/dev/null
        
        # Create processing placeholder
        echo "  Creating processing directory: $tb_processing_dir"
        echo "# Processing results for $tb_name" > "$tb_processing_dir/README.md"
        echo "Results location: $tb_results_dir" >> "$tb_processing_dir/README.md"
    fi
done

echo ""
echo "=========================================="
echo "✓ Reference Buffer Test Suite Complete"
echo "=========================================="
echo "Netlists: $NETLISTS_DIR/"
echo "Results: $RESULTS_DIR/"
echo "Processing: $PROCESSING_DIR/"
