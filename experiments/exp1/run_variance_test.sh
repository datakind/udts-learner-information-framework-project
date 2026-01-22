#!/bin/bash
# Run multiple iterations of L-01 and L-02 with 1-second waterfall delays
# Usage: ./run_variance_test.sh [num_runs] [schema]
# Example: ./run_variance_test.sh 5 pdp

NUM_RUNS=${1:-5}
SCHEMA=${2:-pdp}

echo "Running $NUM_RUNS iterations each of L-01 and L-02 on $SCHEMA schema"
echo "Using 1-second waterfall delays to avoid timestamp collisions"
echo ""

# Arrays to track background PIDs
L01_PIDS=()
L02_PIDS=()

# Launch runs with staggered starts
for i in $(seq 1 $NUM_RUNS); do
    echo "[$(date +%H:%M:%S)] Starting L-01 run $i..."
    uv run python -m experiments.exp1.code.run_experiment --llm L-01 --schema $SCHEMA > /tmp/l01_run_$i.log 2>&1 &
    L01_PIDS+=($!)

    sleep 1

    echo "[$(date +%H:%M:%S)] Starting L-02 run $i..."
    uv run python -m experiments.exp1.code.run_experiment --llm L-02 --schema $SCHEMA > /tmp/l02_run_$i.log 2>&1 &
    L02_PIDS+=($!)

    sleep 1
done

echo ""
echo "All runs started. Waiting for completion..."
echo ""

# Wait for all L-01 runs
echo "Waiting for L-01 runs..."
for pid in "${L01_PIDS[@]}"; do
    wait $pid
done
echo "L-01 runs complete."

# Wait for all L-02 runs
echo "Waiting for L-02 runs..."
for pid in "${L02_PIDS[@]}"; do
    wait $pid
done
echo "L-02 runs complete."

echo ""
echo "=== Summary ==="
echo "L-01 results:"
grep "Run saved:" /tmp/l01_run_*.log
echo ""
echo "L-02 results:"
grep "Run saved:" /tmp/l02_run_*.log

echo ""
echo "All done! Run 'uv run python -m experiments.exp1.code.run_experiment --list' to see results."
