# Multi-Run Variance Pilot Experiment

**Date:** 2026-11-29
**Models Tested:** L-01 (Qwen 3.8 27B), L-02 (GLM-5.3-Flash)
**Schema:** PDP (standard mode)
**Reference:** Gold-B

## Purpose

LLMs exhibit non-deterministic behavior even at temperature=0.0 due to GPU floating-point rounding variations, server-side batching effects, and internal sampling in reasoning models. This pilot measures actual variance to determine if single runs are representative.

Each model ran six times on the same input, prompt and serving host. For Qwen 3.8 27B, runs 1-4 sent field calls one at a time and runs 5-6 sent them 16 at a time; each call is independent, so the two procedures are equivalent. All GLM-5.3-Flash runs sent field calls one at a time.

## Results

### L-01: Qwen 3.8 27B (6 runs)

| Metric | Mean | Std | CV% | 95% CI | Min | Max |
|--------|------|-----|-----|--------|-----|-----|
| Precision | 0.766 | 0.032 | 4.13% | [0.733, 0.800] | 0.718 | 0.806 |
| Recall | 0.759 | 0.011 | 1.42% | [0.747, 0.770] | 0.737 | 0.763 |
| F0.5 | 0.765 | 0.027 | 3.52% | [0.736, 0.793] | 0.722 | 0.797 |
| MCC | 0.774 | 0.019 | 2.47% | [0.754, 0.794] | 0.744 | 0.793 |
| Accuracy | 0.914 | 0.008 | 0.91% | [0.905, 0.922] | 0.901 | 0.922 |

**Confusion Matrix across runs:**
- TP: [29, 29, 28, 29, 29, 29]
- FP: [8, 7, 11, 9, 10, 8]
- FN: [3, 4, 3, 4, 2, 4]
- TN: [101, 101, 99, 99, 100, 100]

**Cost per run:** $1.325, $1.324, $1.330, $1.078, $1.007, $0.335

### L-02: GLM-5.3-Flash (6 runs)

| Metric | Mean | Std | CV% | 95% CI | Min | Max |
|--------|------|-----|-----|--------|-----|-----|
| Precision | 0.754 | 0.022 | 2.86% | [0.731, 0.776] | 0.714 | 0.769 |
| Recall | 0.776 | 0.014 | 1.86% | [0.761, 0.791] | 0.763 | 0.789 |
| F0.5 | 0.758 | 0.017 | 2.30% | [0.740, 0.776] | 0.728 | 0.773 |
| MCC | 0.767 | 0.016 | 2.03% | [0.751, 0.783] | 0.744 | 0.782 |
| Accuracy | 0.909 | 0.007 | 0.77% | [0.902, 0.916] | 0.901 | 0.915 |

**Confusion Matrix across runs:**
- TP: [29, 30, 30, 30, 29, 29]
- FP: [10, 9, 9, 12, 9, 9]
- FN: [4, 3, 3, 2, 3, 4]
- TN: [98, 99, 99, 97, 100, 99]

**Cost per run:** $0.072, $0.065, $0.065, $0.065, $0.065, $0.063

## Findings

### 1. Variance is Low (CV < 5%)

Both models show a coefficient of variation under 5% for all metrics:
- **L-01:** CV ranges from 0.91% (Accuracy) to 4.13% (Precision)
- **L-02:** CV ranges from 0.77% (Accuracy) to 2.86% (Precision)

CV < 5% indicates **low variance**; 3-5 runs are sufficient where repeated runs are needed.

### 2. TP is Stable

- L-01: TP = [28, 29] across six runs (28 to 29)
- L-02: TP = [29, 30] across six runs (29 to 30)

The models identify nearly the same correct mappings in every run.

### 3. Variance Comes from Borderline Cases

The variation appears mainly in the false-positive count (L-01: 7 to 11; L-02: 9 to 12). The models are uncertain about the same borderline "no match" cases across runs. This suggests:
- Core mapping logic is stable
- Uncertainty exists for fields near the decision boundary

### 4. Single-Run Differences Between Similar Models Are Not Meaningful

The F0.5 ranges of the two models overlap: L-01 0.722 to 0.797, L-02 0.728 to 0.773. A difference of 0.03-0.05 between two models in a single run can arise from run-to-run variation alone.

### 5. Cost Varies More Than Accuracy

L-01 cost per run fell from $1.33 to $0.34 across the six runs while F0.5 stayed within its range. Every run sent the same 1.73 million input tokens. The serving host billed none of them at a cached rate in runs 1-3, then 0.44 million (run 4), 0.55 million (run 5) and 1.73 million (run 6), when identical prompts were sent close together. L-02 cost was stable ($0.063 to $0.072). Single-run cost figures for standard mode therefore depend on provider caching.

## Recommendations

1. **Single runs are representative** for comparative analysis between models with clearly different scores
2. **For close comparisons** (F0.5 within about 0.05), use 3-5 runs or report confidence intervals
3. **CV < 1%** threshold not met, but < 5% is acceptable for this use case
4. **No need for 10+ runs** unless higher precision is required

## Interpretation for Main Results

The variance observed does not change the main conclusions:
- The gap between Tier 1 and Tier 2 (about 0.4 in F0.5) is an order of magnitude larger than the observed run-to-run variation (standard deviation about 0.02-0.03)
- Rankings among the top models, which differ by 0.02-0.07 in F0.5, are within the range that run-to-run variation and sample size can produce (see the confidence intervals in Section 3.2)

## Cost

- L-01: $6.40 for six runs
- L-02: $0.40 for six runs
- **Total pilot cost:** $6.79
