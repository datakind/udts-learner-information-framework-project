# Target-to-Source (T2S) Experiment Report

**Date:** 2026-11-29
**Models Tested:** L-01 (Qwen 3.8 27B), L-02 (GLM-5.3-Flash)
**Schema:** PDP
**Reference:** Gold (29 PDP mappings). T2S runs are scored against the Gold reference only, as in the original T2S experiment; the source-to-target rows below use the same reference for a like-for-like comparison.

## Hypothesis

The T2S direction (LIF target → find PDP source) should have higher precision than S2T (PDP source → find LIF target) because:
- Smaller search space: 141 PDP fields vs 521 LIF fields
- Recognition task vs generation task
- Fewer field names to memorize (lower hallucination risk)

## Results

| Model | Dir | Precision | Recall | F0.5 | MCC | Hall | TP | FP | FN | TN |
|-------|-----|-----------|--------|------|-----|------|----|----|----|----|
| Qwen 3.8 27B | **S2T** | **0.649** | **0.828** | **0.678** | **0.714** | 0 | 24 | 13 | 2 | 102 |
| Qwen 3.8 27B | T2S | 0.411 | 0.793 | 0.455 | 0.589 | 0 | 23 | 33 | 2 | 463 |
| GLM-5.3-Flash | **S2T** | **0.615** | **0.828** | **0.649** | **0.666** | 0 | 24 | 15 | 3 | 99 |
| GLM-5.3-Flash | T2S | 0.333 | 0.793 | 0.377 | 0.522 | 0 | 23 | 46 | 2 | 450 |

*S2T rows are each model's first standard-mode PDP run. Both directions use field-by-field (standard) mode.*

## Finding

**T2S has lower precision than S2T for both models. The hypothesis is not supported.**

- Precision falls from 0.649 to 0.411 for Qwen 3.8 27B and from 0.615 to 0.333 for GLM-5.3-Flash.
- Recall is nearly unchanged (0.828 vs 0.793): both directions find almost the same real mappings.
- The difference comes from false positives: T2S produces 33 (Qwen) and 46 (GLM) false positives, against 13 and 15 in S2T.

### Why?

- **T2S class imbalance is severe:** Only 5.6% of LIF targets have sources (29/521)
- **Models propose sources for targets that have none:** each false positive is a LIF field for which the model found a plausible but incorrect PDP source
- **FP count increases:** 33-46 in T2S vs 13-15 in S2T

### Class Imbalance Comparison

| Direction | Total Fields | Gold Positives | Positive Rate |
|-----------|--------------|----------------|---------------|
| S2T | 141 | 29 | 20.6% |
| T2S | 521 | 29 | 5.6% |

The T2S direction asks the model to answer "NO_MATCH" for 94.4% of inputs. Both models answer NO_MATCH correctly for most of them (450-463 correct NO_MATCH answers), but the remaining errors outnumber the S2T errors.

## What T2S Does Well

- **Zero hallucinations** for both models: every proposed source is a real PDP field
- **High TN count:** 463 (Qwen) and 450 (GLM) unmapped targets correctly identified
- **High No-Match Precision:** 99.6% for both models when predicting NO_MATCH

## Cost

| Model | S2T Cost | T2S Cost | T2S Calls |
|-------|----------|----------|-----------|
| Qwen 3.8 27B | $1.33 | $1.93 | 521 |
| GLM-5.3-Flash | $0.07 | $0.11 | 521 |

T2S makes 521 calls (one per LIF target) against 141 for S2T, so it costs more per run.

## Conclusion

The **S2T direction (current approach) is better** for this task.

The T2S direction suffers from severe class imbalance. The models do not reliably answer "NO_MATCH" for the large majority of LIF fields that have no PDP source.

## Potential Improvements for T2S

If T2S were to be revisited:
1. **Calibrate the prompt** to emphasize that most targets have NO source
2. **Two-stage approach:** First filter to likely-mapped targets, then find sources
3. **Ensemble:** Use T2S for verification of S2T predictions only (not standalone)

## Run IDs

- `L-01_pdp_20261129-131613` (S2T)
- `L-01_t2s_pdp_20261129-132835` (T2S)
- `L-02_pdp_20261129-131612` (S2T)
- `L-02_t2s_pdp_20261129-132835` (T2S)
