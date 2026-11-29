#!/usr/bin/env bash
# Run the full v2 suite (Nov 2026 model refresh) with every job in parallel.
#
# Jobs: exp1 T2S (L-01, L-02 PDP, as v1 Appendix H), exp1 batch (16) and standard (16, of which L-01/L-02 PDP standard run
# 6 times each for the multi-run pilot), exp1 Tier 1 (6 methods x 2 schemas),
# exp2 (4 models x 2 schemas). All LLM calls go through Vercel AI Gateway with
# ZDR and a pinned host (lib/ai.py). Within each standard or T2S run, field
# calls run in parallel (LLM_CONCURRENCY, default 16; see llm_mapper.py).
#
# Usage: scripts/run_v2_suite.sh [--skip-existing]
#   --skip-existing  skip jobs whose model/variant/schema already has a
#                    completed run in the v2 databases
set -u
cd "$(dirname "$0")/.."

LOG_DIR=experiments/exp1/outputs/v2/logs
mkdir -p "$LOG_DIR"
SKIP_EXISTING=0
[ "${1:-}" = "--skip-existing" ] && SKIP_EXISTING=1

EXP1_DB=experiments/exp1/outputs/v2/experiment.db
EXP2_DB=experiments/exp2/outputs/v2/experiment.db
PILOT_RUNS=6

exists_exp1() {  # model variant schema
  [ -f "$EXP1_DB" ] || return 1
  n=$(sqlite3 "$EXP1_DB" "select count(*) from runs where model_id='$1' and variant='$2' and source_schema='$3' and status='completed'")
  [ "$n" -gt 0 ]
}
exists_exp2() {  # model schema
  [ -f "$EXP2_DB" ] || return 1
  n=$(sqlite3 "$EXP2_DB" "select count(*) from runs where model_id='$1' and schema='$2' and status='completed'")
  [ "$n" -gt 0 ]
}

pids=()
launch() {  # name, command...
  local name=$1; shift
  ( "$@" >"$LOG_DIR/$name.log" 2>&1; echo "exit=$?" >>"$LOG_DIR/$name.log" ) &
  pids+=($!)
  echo "started $name"
}

E1="uv run python -m experiments.exp1.code.run_experiment --suite v2"
E2="uv run python -m experiments.exp2.code.run_experiment --suite v2"

for schema in pdp cdtl; do
  for m in L-01 L-02 L-03 L-04 L-05 L-06 L-07 L-08; do
    if [ $SKIP_EXISTING -eq 1 ] && exists_exp1 "$m" batch "$schema"; then
      echo "skip exp1 $m batch $schema"
    else
      launch "exp1_${m}_batch_${schema}" $E1 --llm "$m" --batch --schema "$schema"
    fi

    if [ "$schema" = pdp ] && { [ "$m" = L-01 ] || [ "$m" = L-02 ]; }; then
      # Multi-run pilot: repeats run in parallel, started 2 s apart because
      # run IDs are per-second timestamps
      for i in $(seq 1 $PILOT_RUNS); do
        launch "exp1_${m}_standard_${schema}_pilot_run${i}" $E1 --llm "$m" --schema "$schema"
        sleep 2
      done
    elif [ $SKIP_EXISTING -eq 1 ] && exists_exp1 "$m" standard "$schema"; then
      echo "skip exp1 $m standard $schema"
    else
      launch "exp1_${m}_standard_${schema}" $E1 --llm "$m" --schema "$schema"
    fi
  done

  # Target-to-source (v1 Appendix H scope: L-01 and L-02, PDP only)
  if [ "$schema" = pdp ]; then
    for m in L-01 L-02; do
      if [ $SKIP_EXISTING -eq 1 ] && exists_exp1 "$m" t2s "$schema"; then
        echo "skip exp1 $m t2s $schema"
      else
        launch "exp1_${m}_t2s_${schema}" $E1 --llm "$m" --target-to-source --schema "$schema"
      fi
    done
  fi

  # Tier 1: one process per schema, methods in sequence (local models share the GPU)
  launch "exp1_tier1_${schema}" $E1 --tier 1 --schema "$schema"

  for m in L-03 L-05 L-06 L-08; do
    if [ $SKIP_EXISTING -eq 1 ] && exists_exp2 "$m" "$schema"; then
      echo "skip exp2 $m $schema"
    else
      launch "exp2_${m}_${schema}" $E2 --model "$m" --schema "$schema"
    fi
  done
done

echo "launched ${#pids[@]} jobs; logs in $LOG_DIR"
for p in "${pids[@]}"; do wait "$p"; done
echo "all jobs finished"
grep -H "^exit=" "$LOG_DIR"/*.log | grep -v "exit=0" || echo "all exit codes 0"
