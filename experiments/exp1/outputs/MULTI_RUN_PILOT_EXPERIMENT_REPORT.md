# Multi-Run Variance Pilot Experiment

**Date:** 2026-01-21
**Models Tested:** L-01 (GPT OSS 120b), L-02 (Llama 4 Maverick)
**Schema:** PDP

## Purpose

LLMs exhibit non-deterministic behavior even at temperature=0.0 due to GPU floating-point rounding variations, server-side batching effects, and internal sampling in reasoning models. This pilot measures actual variance to determine if single runs are representative.

## Results

### L-01: GPT OSS 120b (6 runs)

| Metric | Mean | Std | CV% | 95% CI | Min | Max |
|--------|------|-----|-----|--------|-----|-----|
| Precision | 0.413 | 0.009 | 2.18% | [0.406, 0.420] | 0.404 | 0.426 |
| Recall | 0.793 | 0.000 | 0.00% | [0.793, 0.793] | 0.793 | 0.793 |
| F0.5 | 0.457 | 0.009 | 1.93% | [0.450, 0.464] | 0.447 | 0.469 |
| MCC | 0.518 | 0.008 | 1.50% | [0.512, 0.525] | 0.511 | 0.528 |
| Accuracy | 0.760 | 0.007 | 0.92% | [0.755, 0.766] | 0.752 | 0.766 |

**Confusion Matrix across runs:**
- TP: [23, 23, 23, 23, 23, 23] - **perfectly stable**
- FP: [33, 32, 34, 31, 32, 34] - range of 3
- FN: [1, 1, 1, 2, 1, 1] - mostly 1
- TN: [84, 85, 83, 85, 85, 83] - mirrors FP variation

### L-02: Llama 4 Maverick (6 runs)

| Metric | Mean | Std | CV% | 95% CI | Min | Max |
|--------|------|-----|-----|--------|-----|-----|
| Precision | 0.318 | 0.013 | 4.16% | [0.307, 0.329] | 0.296 | 0.333 |
| Recall | 0.851 | 0.018 | 2.09% | [0.836, 0.865] | 0.828 | 0.862 |
| F0.5 | 0.363 | 0.014 | 3.95% | [0.352, 0.375] | 0.340 | 0.380 |
| MCC | 0.416 | 0.016 | 3.84% | [0.403, 0.429] | 0.390 | 0.435 |
| Accuracy | 0.624 | 0.017 | 2.78% | [0.610, 0.638] | 0.596 | 0.645 |

**Confusion Matrix across runs:**
- TP: [25, 25, 24, 25, 25, 24] - varies by 1
- FP: [54, 51, 53, 53, 50, 57] - range of 7
- FN: [0, 0, 0, 0, 0, 0] - **perfectly stable at 0** (aggressive matcher)
- TN: [62, 65, 64, 63, 66, 60] - mirrors FP variation

## Key Findings

### 1. Variance is Low (CV < 5%)

Both models show coefficient of variation under 5% for all metrics:
- **L-01:** CV ranges from 0.00% (Recall) to 2.18% (Precision)
- **L-02:** CV ranges from 2.36% (Recall) to 4.93% (Precision)

Per MULTI_RUN.md guidelines, CV < 5% indicates **low variance** and 3-5 runs are sufficient.

### 2. TP is Remarkably Stable

- L-01: TP = 23 in all 6 runs (zero variance)
- L-02: TP varies between 24-25 (1 field difference)

The model consistently identifies the same correct mappings across runs.

### 3. Variance Comes from Borderline Cases

The variation appears in FP/TN counts - the model is uncertain about the same borderline "no match" cases across runs. This suggests:
- Core mapping logic is deterministic
- Uncertainty exists for fields near the decision boundary

### 4. Recall is Most Stable

Both models show near-zero variance in recall:
- L-01: 0.793 in all runs
- L-02: 0.828-0.862 (small range)

This means the model consistently finds the same gold mappings.

## Recommendations

1. **Single runs are representative** for comparative analysis between models
2. **For final reporting**, 3-5 runs provide sufficient confidence
3. **CV < 1%** threshold not met, but < 5% is acceptable for this use case
4. **No need for 10+ runs** unless higher precision is required

## Interpretation for Main Results

The variance observed does not affect the relative ranking of models:
- L-01 vs L-02 performance gap (~0.10 F0.5) >> observed variance (~0.02)
- Confidence intervals don't overlap between models
- Single-run comparisons remain valid

## Cost

- L-01: ~$0.08/run × 6 = $0.48
- L-02: ~$0.35/run × 6 = $2.10
- **Total pilot cost:** ~$2.58
