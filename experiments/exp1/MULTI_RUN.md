# Multi-Run Analysis for LLM Experiments

## Purpose

LLMs exhibit non-deterministic behavior even at temperature=0.0 due to:
- GPU floating-point rounding variations
- Server-side batching effects
- Internal sampling in reasoning models
- Potential model weight updates over time

To establish confidence in our results, we run multiple iterations of each LLM experiment and compute aggregate statistics.

## Run Groups

A **run group** links multiple runs of the same model/schema combination:

```
run_group: "L-01_pdp_batch001"
├── L-01_pdp_20260121-140001 (run 1)
├── L-01_pdp_20260121-140532 (run 2)
├── L-01_pdp_20260121-141103 (run 3)
├── L-01_pdp_20260121-141634 (run 4)
└── L-01_pdp_20260121-142205 (run 5)
```

### Run Group Schema (Future)

```sql
ALTER TABLE runs ADD COLUMN run_group TEXT;
ALTER TABLE runs ADD COLUMN run_number INTEGER DEFAULT 1;
```

## Recommended Run Counts

| Phase | Runs | Purpose |
|-------|------|---------|
| Pilot | 5 | Measure actual variance at temp=0 |
| Standard | 10-30 | Statistically meaningful confidence intervals |
| High-precision | 50+ | Only if variance is high and precision critical |

**Note:** Start with 5 runs. If coefficient of variation (CV) < 1%, variance is negligible and fewer runs suffice.

## Aggregate Metrics

For each primary metric (Precision, Recall, F0.5, MCC, etc.) across N runs:

### Central Tendency

| Metric | Formula | Interpretation |
|--------|---------|----------------|
| **Mean (μ)** | Σxᵢ / N | Expected value across runs |
| **Median** | Middle value | Robust to outliers |

### Variability

| Metric | Formula | Interpretation |
|--------|---------|----------------|
| **Standard Deviation (σ)** | √(Σ(xᵢ - μ)² / (N-1)) | Absolute spread |
| **Coefficient of Variation (CV)** | σ / μ × 100% | Relative spread (% of mean) |
| **Range** | max - min | Full spread of observed values |

### Confidence Intervals

| Metric | Formula | Interpretation |
|--------|---------|----------------|
| **95% CI** | μ ± 1.96 × (σ / √N) | Range containing true mean with 95% confidence |
| **Standard Error (SE)** | σ / √N | Uncertainty in the mean estimate |

### Interpretation Guidelines

| CV Range | Interpretation | Action |
|----------|----------------|--------|
| < 1% | Negligible variance | 3-5 runs sufficient |
| 1-5% | Low variance | 10 runs recommended |
| 5-10% | Moderate variance | 20-30 runs recommended |
| > 10% | High variance | Investigate cause; 50+ runs |

## Reporting Format

### Single Model Summary

```
Model: GPT OSS 120b (L-01) | Schema: PDP | Runs: 5

Metric          Mean      Std     CV%     95% CI           Min     Max
─────────────────────────────────────────────────────────────────────────
Precision       0.857     0.012   1.4%    [0.847, 0.867]   0.841   0.871
Recall          0.724     0.018   2.5%    [0.708, 0.740]   0.703   0.748
F0.5            0.815     0.011   1.3%    [0.805, 0.825]   0.801   0.828
MCC             0.652     0.015   2.3%    [0.639, 0.665]   0.634   0.672
```

### Cross-Model Comparison (with variance bands)

```
Model               F0.5 Mean   95% CI           CV%    Significantly Different?
────────────────────────────────────────────────────────────────────────────────
GPT OSS 120b        0.815       [0.805, 0.825]   1.3%   Baseline
Llama 4 Maverick       0.798       [0.785, 0.811]   1.6%   Yes (CIs don't overlap)
Claude Haiku 4.5    0.823       [0.815, 0.831]   1.0%   No (CIs overlap)
```

## Statistical Significance

When comparing two models A and B:

1. **Overlapping CIs**: Difference likely not significant
2. **Non-overlapping CIs**: Difference likely significant
3. **Formal test**: Welch's t-test for mean comparison (if N ≥ 5)

### Welch's t-test

```
t = (μ_A - μ_B) / √(σ_A²/N_A + σ_B²/N_B)

If |t| > 2.0 and p < 0.05: statistically significant difference
```

## Implementation Notes

### CLI Usage (Future)

```bash
# Run 5 iterations of a model
uv run python -m experiments.exp1.code.run_experiment --llm L-01 --schema pdp --repeat 5

# Aggregate results for a run group
uv run python -m experiments.exp1.code.run_experiment --aggregate L-01_pdp_batch001

# Compare models with variance bands
uv run python -m experiments.exp1.code.run_experiment --compare --with-variance
```

### Manual Aggregation Query (Current)

Until run groups are implemented, aggregate manually:

```sql
-- Get all runs for a model/schema combination
SELECT run_id, m.precision, m.recall, m.f05, m.mcc
FROM runs r
JOIN metrics m ON r.run_id = m.run_id
WHERE r.model_id = 'L-01' AND r.source_schema = 'pdp'
ORDER BY r.timestamp;

-- Compute aggregates
SELECT
    AVG(m.precision) as mean_precision,
    AVG(m.recall) as mean_recall,
    AVG(m.f05) as mean_f05,
    AVG(m.mcc) as mean_mcc,
    -- Standard deviation (sample)
    SQRT(AVG(m.f05 * m.f05) - AVG(m.f05) * AVG(m.f05)) as std_f05,
    MIN(m.f05) as min_f05,
    MAX(m.f05) as max_f05,
    COUNT(*) as n_runs
FROM runs r
JOIN metrics m ON r.run_id = m.run_id
WHERE r.model_id = 'L-01' AND r.source_schema = 'pdp';
```

## Cost Considerations

| Model | Cost/Run (PDP) | 5 Runs | 10 Runs | 30 Runs |
|-------|----------------|--------|---------|---------|
| GPT OSS 120b | ~$0.08 | $0.40 | $0.80 | $2.40 |
| Llama 4 Maverick | ~$0.06 | $0.30 | $0.60 | $1.80 |
| Claude Haiku 4.5 | ~$0.84 | $4.20 | $8.40 | $25.20 |
| Claude Sonnet 4.5 | ~$2.24 | $11.20 | $22.40 | $67.20 |

**Pilot (5 runs × L-01 + L-02):** ~$0.70 total
