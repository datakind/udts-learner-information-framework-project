# Target-to-Source (T2S) Experiment Report

**Date:** 2026-01-21
**Models Tested:** L-01 (GPT OSS 120b), L-02 (Llama 4 Maverick)
**Schema:** PDP

## Hypothesis

The T2S direction (LIF target → find PDP source) should have higher precision than S2T (PDP source → find LIF target) because:
- Smaller search space: 141 PDP fields vs 521 LIF fields
- Recognition task vs generation task
- Fewer field names to memorize (lower hallucination risk)

## Results

| Model | Dir | Precision | Recall | F0.5 | MCC | Hall | TP | FP | FN | TN |
|-------|-----|-----------|--------|------|-----|------|----|----|----|----|
| GPT OSS 120b | **S2T** | **0.411** | 0.793 | **0.455** | **0.519** | 0.007 | 23 | 33 | 1 | 84 |
| GPT OSS 120b | T2S | 0.179 | 0.724 | 0.211 | 0.354 | **0.000** | 21 | 96 | 2 | 401 |
| Llama 4 Maverick | **S2T** | **0.296** | **0.828** | **0.340** | **0.390** | 0.014 | 24 | 57 | 0 | 60 |
| Llama 4 Maverick | T2S | 0.139 | 0.690 | 0.165 | 0.297 | **0.000** | 20 | 124 | 2 | 375 |

## Unexpected Finding

**T2S has LOWER precision, not higher.** The hypothesis was wrong.

### Why?

- **T2S class imbalance is severe:** Only 5.6% of LIF targets have sources (29/521)
- **Models are too eager to find mappings** - they predict sources for targets that don't have them
- **FP count explodes:** 96-124 in T2S vs 33-57 in S2T

### Class Imbalance Comparison

| Direction | Total Fields | Gold Positives | Positive Rate |
|-----------|--------------|----------------|---------------|
| S2T | 141 | 29 | 20.6% |
| T2S | 521 | 29 | 5.6% |

The T2S direction asks the model to say "NO_MATCH" for 94.4% of inputs. The models fail at this - they find spurious mappings instead.

## What T2S Does Well

- **Zero hallucinations** - smaller source vocabulary (141 fields) is easier to remember
- **High TN count** - correctly identifies most unmapped targets
- **High No-Match Precision** - 99.5% when predicting NO_MATCH

## Conclusion

The **S2T direction (current approach) is better** for this task.

The T2S direction suffers from severe class imbalance. The model doesn't know when to say "NO_MATCH" for the vast majority of LIF fields that have no PDP source.

## Potential Improvements for T2S

If T2S were to be revisited:
1. **Calibrate the prompt** to emphasize that most targets have NO source
2. **Two-stage approach:** First filter to likely-mapped targets, then find sources
3. **Ensemble:** Use T2S for verification of S2T predictions only (not standalone)

## Run IDs

- `L-01_pdp_20260121-175547` (S2T)
- `L-01_t2s_pdp_20260121-202649` (T2S)
- `L-02_pdp_20260121-194643` (S2T)
- `L-02_t2s_pdp_20260121-203219` (T2S)
