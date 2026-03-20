# TCL Script to Run All ADC Block Tests
# Usage: source run_all_tests.tcl

puts "=========================================="
puts "ADC Design Test Suite"
puts "=========================================="

# Set simulation directory
set sim_dir "../"

# CDAC Tests
puts "\n--- Running CDAC Tests ---"
source "${sim_dir}CDAC/testbench/run_cdac_tests.tcl"

# Reference Buffer Tests
puts "\n--- Running Reference Buffer Tests ---"
source "${sim_dir}ReferenceBuffer/testbench/run_refbuf_tests.tcl"

# Comparator Tests
puts "\n--- Running Comparator Tests ---"
source "${sim_dir}Comparator/testbench/run_comp_tests.tcl"

# SAR Logic Tests
puts "\n--- Running SAR Logic Tests ---"
source "${sim_dir}SARLogic/testbench/run_sar_tests.tcl"

# Track-and-Hold Tests
puts "\n--- Running Track-and-Hold Tests ---"
source "${sim_dir}TrackHold/testbench/run_th_tests.tcl"

# Clock Generation Tests
puts "\n--- Running Clock Generation Tests ---"
source "${sim_dir}ClockGen/testbench/run_clock_tests.tcl"

# System Tests
puts "\n--- Running System Tests ---"
source "${sim_dir}System/testbench/run_system_tests.tcl"

puts "\n=========================================="
puts "All Tests Complete"
puts "=========================================="
