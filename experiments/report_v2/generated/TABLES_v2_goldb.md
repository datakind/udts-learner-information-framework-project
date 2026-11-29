# Generated tables (v2)

Source: `/Users/olivier/DEV/datakind/DataKind-EduSchema/ed-schema/experiments/exp1/outputs/v2/experiment.db`, `experiments/exp2/outputs/v2/experiment.db`. LLM reference: goldb. Tier 1 reference: goldb.


## 3.1 Tier 1, PDP (goldb, best threshold per method)

| Method | Precision | Recall | F0.5 | MCC | Threshold | Correct Proposals | Mappings Found |
|---|---|---|---|---|---|---|---|
| blink-8M (static) (E-02) | 44% | 50% | 0.45 | 0.37 | 0.55 | 19 of 43 | 19 of 30 |
| UltraBERT-Embed-150M (E-03) | 53% | 24% | 0.42 | 0.24 | 0.50 | 9 of 17 | 9 of 35 |
| Qwen3-Embedding-0.6B (E-05) | 80% | 11% | 0.34 | 0.23 | 0.70 | 4 of 5 | 4 of 37 |
| Qwen3-Embedding-8B (E-06) | 100% | 8% | 0.30 | 0.24 | 0.70 | 3 of 3 | 3 of 38 |
| Fuzzy Matching (E-01) | 42% | 13% | 0.29 | 0.13 | 0.95 | 5 of 12 | 5 of 33 |
| EmbeddingGemma 2 (E-04) | 30% | 18% | 0.27 | 0.10 | 0.80 | 7 of 23 | 7 of 30 |

## 3.1 Tier 1, CDTL (goldb, best threshold per method)

| Method | Precision | Recall | F0.5 | MCC | Threshold | Correct Proposals | Mappings Found |
|---|---|---|---|---|---|---|---|
| UltraBERT-Embed-150M (E-03) | 78% | 28% | 0.58 | 0.12 | 0.70 | 28 of 36 | 28 of 95 |
| EmbeddingGemma 2 (E-04) | 84% | 16% | 0.46 | 0.13 | 0.90 | 16 of 19 | 16 of 96 |
| Qwen3-Embedding-8B (E-06) | 49% | 33% | 0.45 | -0.09 | 0.70 | 33 of 67 | 33 of 75 |
| Qwen3-Embedding-0.6B (E-05) | 64% | 18% | 0.43 | -0.01 | 0.75 | 18 of 28 | 18 of 91 |
| Fuzzy Matching (E-01) | 48% | 29% | 0.42 | -0.19 | 0.95 | 29 of 61 | 29 of 81 |
| blink-8M (static) (E-02) | 47% | 29% | 0.42 | -0.13 | 0.75 | 29 of 62 | 29 of 75 |

## 3.2 LLM results, PDP (batch mode, goldb)

| Model | Tier | Precision | Recall | F0.5 [95% CI] | MCC | Hallucinations | Cost |
|---|---|---|---|---|---|---|---|
| Gemini 3.1 Pro | 3 | 94% | 76% | 0.90 [0.75, 0.96] | 0.83 | 0 | $0.114 |
| Qwen 3.8 27B | 2 | 91% | 76% | 0.87 [0.72, 0.95] | 0.83 | 0 | $0.027 |
| Claude Sonnet 5.5 | 3 | 88% | 76% | 0.85 [0.70, 0.93] | 0.82 | 0 | $0.128 |
| GLM-5.3-Flash | 2 | 85% | 76% | 0.83 [0.68, 0.92] | 0.81 | 0 | $0.005 |
| GPT-6.2 Sol | 3 | 82% | 71% | 0.79 [0.63, 0.90] | 0.76 | 0 | $0.074 |
| Claude Haiku 5.5 | 2 | 79% | 79% | 0.79 [0.64, 0.89] | 0.84 | 0 | $0.009 |
| GPT-6 Luna | 2 | 78% | 74% | 0.77 [0.61, 0.88] | 0.75 | 0 | $0.004 |
| Gemini 3.8 Flash | 2 | 49% | 79% | 0.53 [0.40, 0.65] | 0.60 | 0 | $0.032 |

## 3.2 LLM results, CDTL (batch mode, goldb)

| Model | Tier | Precision | Recall | F0.5 [95% CI] | MCC | Hallucinations | Cost |
|---|---|---|---|---|---|---|---|
| Gemini 3.1 Pro | 3 | 76% | 58% | 0.71 [0.61, 0.80] | 0.29 | 0 | $0.111 |
| GPT-6 Luna | 2 | 68% | 66% | 0.67 [0.57, 0.76] | 0.33 | 1 | $0.004 |
| Claude Haiku 5.5 | 2 | 69% | 60% | 0.67 [0.57, 0.76] | 0.32 | 2 | $0.010 |
| Claude Sonnet 5.5 | 3 | 67% | 69% | 0.67 [0.57, 0.75] | 0.40 | 0 | $0.138 |
| Qwen 3.8 27B | 2 | 68% | 63% | 0.67 [0.57, 0.76] | 0.37 | 5 | $0.027 |
| GPT-6.2 Sol | 3 | 66% | 57% | 0.64 [0.53, 0.73] | 0.25 | 0 | $0.077 |
| GLM-5.3-Flash | 2 | 60% | 63% | 0.60 [0.51, 0.69] | 0.27 | 0 | $0.005 |
| Gemini 3.8 Flash | 2 | 58% | 72% | 0.60 [0.51, 0.68] | 0.37 | 0 | $0.032 |

## 3.2 Tier jump, PDP (Tier 1 best vs batch best per tier, goldb)

| Metric | Tier 1 Best | Tier 2 Best | Tier 3 Best | T1→T2 Gain | T2→T3 Gain |
|---|---|---|---|---|---|
| F0.5 | 0.45 | 0.87 | 0.90 | +93% | +2% |
| Precision | 44% | 91% | 94% | +105% | +3% |
| MCC | 0.37 | 0.84 | 0.83 | +125% | -1% |

## 3.2 Cost vs accuracy, PDP batch (goldb)

| Model | Tier | F0.5 | Cost | % of Best F0.5 | Cost vs Cheapest |
|---|---|---|---|---|---|
| GPT-6 Luna | 2 | 0.77 | $0.004 | 86% | 1.0x |
| GLM-5.3-Flash | 2 | 0.83 | $0.005 | 93% | 1.4x |
| Claude Haiku 5.5 | 2 | 0.79 | $0.009 | 88% | 2.3x |
| Qwen 3.8 27B | 2 | 0.87 | $0.027 | 98% | 7.2x |
| Gemini 3.8 Flash | 2 | 0.53 | $0.032 | 59% | 8.7x |
| GPT-6.2 Sol | 3 | 0.79 | $0.074 | 89% | 19.9x |
| Gemini 3.1 Pro | 3 | 0.90 | $0.114 | 100% | 30.7x |
| Claude Sonnet 5.5 | 3 | 0.85 | $0.128 | 95% | 34.7x |

## 3.2 Cost vs accuracy, CDTL batch (goldb)

| Model | Tier | F0.5 | Cost | % of Best F0.5 | Cost vs Cheapest |
|---|---|---|---|---|---|
| GPT-6 Luna | 2 | 0.67 | $0.004 | 94% | 1.0x |
| GLM-5.3-Flash | 2 | 0.60 | $0.005 | 84% | 1.2x |
| Claude Haiku 5.5 | 2 | 0.67 | $0.010 | 94% | 2.7x |
| Qwen 3.8 27B | 2 | 0.67 | $0.027 | 94% | 7.1x |
| Gemini 3.8 Flash | 2 | 0.60 | $0.032 | 84% | 8.3x |
| GPT-6.2 Sol | 3 | 0.64 | $0.077 | 89% | 20.1x |
| Gemini 3.1 Pro | 3 | 0.71 | $0.111 | 100% | 28.9x |
| Claude Sonnet 5.5 | 3 | 0.67 | $0.138 | 94% | 36.0x |

## 3.3 Batch vs standard, PDP (goldb)

| Model | Standard F0.5 | Standard Cost | Batch F0.5 | Batch Cost | Improvement | Savings |
|---|---|---|---|---|---|---|
| Qwen 3.8 27B | 0.78 | $1.33 | 0.87 | $0.027 | +12% | 98% |
| GLM-5.3-Flash | 0.75 | $0.072 | 0.83 | $0.005 | +11% | 93% |
| Claude Haiku 5.5 | 0.79 | $0.389 | 0.79 | $0.009 | +0% | 98% |
| GPT-6 Luna | 0.84 | $0.217 | 0.77 | $0.004 | -9% | 98% |
| Gemini 3.8 Flash | 0.73 | $1.23 | 0.53 | $0.032 | -27% | 97% |
| Claude Sonnet 5.5 | 0.79 | $7.55 | 0.85 | $0.128 | +8% | 98% |
| Gemini 3.1 Pro | 0.74 | $3.91 | 0.90 | $0.114 | +21% | 97% |
| GPT-6.2 Sol | 0.79 | $4.29 | 0.79 | $0.074 | +1% | 98% |

## 3.3 Batch vs standard, CDTL (goldb)

| Model | Standard F0.5 | Standard Cost | Batch F0.5 | Batch Cost | Improvement | Savings |
|---|---|---|---|---|---|---|
| Qwen 3.8 27B | 0.64 | $1.34 | 0.67 | $0.027 | +4% | 98% |
| GLM-5.3-Flash | 0.55 | $0.069 | 0.60 | $0.005 | +10% | 93% |
| Claude Haiku 5.5 | 0.67 | $0.395 | 0.67 | $0.010 | +1% | 97% |
| GPT-6 Luna | 0.54 | $0.215 | 0.67 | $0.004 | +24% | 98% |
| Gemini 3.8 Flash | 0.66 | $1.16 | 0.60 | $0.032 | -10% | 97% |
| Claude Sonnet 5.5 | 0.65 | $7.44 | 0.67 | $0.138 | +3% | 98% |
| Gemini 3.1 Pro | 0.64 | $3.70 | 0.71 | $0.111 | +12% | 97% |
| GPT-6.2 Sol | 0.68 | $4.23 | 0.64 | $0.077 | -6% | 98% |

## 3.4 PDP vs CDTL (batch, goldb)

| Characteristic | PDP | CDTL |
|---|---|---|
| Best F0.5 | 0.90 | 0.71 |
| Best Precision | 94% | 76% |
| Average Hallucinations (batch runs) | 0.0 | 1.0 |
| Average Hallucinations (all runs) | 0.0 | 0.9 |

## 3.4 CDTL batch hallucinations (goldb)

| Model | Hallucinations | False Positives | Share of Proposals |
|---|---|---|---|
| Gemini 3.1 Pro | 0 | 18 | 0% |
| Claude Sonnet 5.5 | 0 | 34 | 0% |
| GPT-6.2 Sol | 0 | 29 | 0% |
| GLM-5.3-Flash | 0 | 42 | 0% |
| Gemini 3.8 Flash | 0 | 52 | 0% |
| GPT-6 Luna | 1 | 31 | 1% |
| Claude Haiku 5.5 | 2 | 26 | 2% |
| Qwen 3.8 27B | 5 | 29 | 5% |

## 3.5 Type classification and transform detection (goldb Tier 2 metrics)

| Model | Mode | PDP Type Acc | CDTL Type Acc | PDP Transform Acc | CDTL Transform Acc | PDP Transform Prec | CDTL Transform Prec |
|---|---|---|---|---|---|---|---|
| Qwen 3.8 27B | batch | 100% | 99% | 99% | 88% | 90% | 78% |
| Qwen 3.8 27B | standard | 100% | 95% | 99% | 81% | 100% | 92% |
| GLM-5.3-Flash | batch | 100% | 99% | 94% | 80% | 58% | 86% |
| GLM-5.3-Flash | standard | 100% | 97% | 97% | 83% | 88% | 82% |
| Claude Haiku 5.5 | batch | 100% | 100% | 100% | 90% | 100% | 75% |
| Claude Haiku 5.5 | standard | 100% | 96% | 96% | 88% | 64% | 86% |
| GPT-6 Luna | batch | 100% | 97% | 100% | 87% | 100% | 94% |
| GPT-6 Luna | standard | 100% | 98% | 98% | 83% | 100% | 100% |
| Gemini 3.8 Flash | batch | 100% | 100% | 99% | 82% | 92% | 100% |
| Gemini 3.8 Flash | standard | 100% | 98% | 99% | 78% | 100% | 100% |
| Claude Sonnet 5.5 | batch | 100% | 100% | 100% | 79% | 100% | 100% |
| Claude Sonnet 5.5 | standard | 100% | 97% | 99% | 82% | 100% | 100% |
| Gemini 3.1 Pro | batch | 100% | 99% | 98% | 92% | 100% | 90% |
| Gemini 3.1 Pro | standard | 100% | 98% | 98% | 78% | 100% | 100% |
| GPT-6.2 Sol | batch | 100% | 95% | 96% | 87% | 62% | 71% |
| GPT-6.2 Sol | standard | 100% | 95% | 98% | 84% | 100% | 88% |

## 3.6 Multi-run pilot, PDP standard (goldb)

| Model | Runs | Precision CV | Recall CV | F0.5 CV | MCC CV | TP values |
|---|---|---|---|---|---|---|
| Qwen 3.8 27B | 6 | 4.1% | 1.4% | 3.5% | 2.5% | 28, 29 |
| GLM-5.3-Flash | 6 | 2.9% | 1.9% | 2.3% | 2.0% | 29, 30 |

## Appendix H: target-to-source vs source-to-target, PDP (gold)

| Model | Dir | Precision | Recall | F0.5 | MCC | Hall | TP | FP | FN | TN |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen 3.8 27B | S2T | 0.649 | 0.828 | 0.678 | 0.714 | 0 | 24 | 13 | 2 | 102 |
| Qwen 3.8 27B | T2S | 0.411 | 0.793 | 0.455 | 0.589 | 0 | 23 | 33 | 2 | 463 |
| GLM-5.3-Flash | S2T | 0.615 | 0.828 | 0.649 | 0.666 | 0 | 24 | 15 | 3 | 99 |
| GLM-5.3-Flash | T2S | 0.333 | 0.793 | 0.377 | 0.522 | 0 | 23 | 46 | 2 | 450 |

## All LLM runs: F0.5 by reference

| Run | Model | Gold | Gold-B | Silver | Cost |
|---|---|---|---|---|---|
| L-03_batch_pdp_20261129-125319 | Claude Haiku 5.5 | 0.69 | 0.79 | 0.77 | $0.009 |
| L-02_batch_pdp_20261129-131608 | GLM-5.3-Flash | 0.73 | 0.83 | 0.75 | $0.005 |
| L-07_batch_pdp_20261129-131612 | Gemini 3.1 Pro | 0.78 | 0.90 | 0.81 | $0.114 |
| L-04_pdp_20261129-131612 | GPT-6 Luna | 0.72 | 0.84 | 0.82 | $0.217 |
| L-06_batch_pdp_20261129-131612 | Claude Sonnet 5.5 | 0.75 | 0.85 | 0.83 | $0.128 |
| L-01_batch_pdp_20261129-131612 | Qwen 3.8 27B | 0.76 | 0.87 | 0.82 | $0.027 |
| L-02_pdp_20261129-131612 | GLM-5.3-Flash | 0.65 | 0.75 | 0.78 | $0.072 |
| L-03_pdp_20261129-131612 | Claude Haiku 5.5 | 0.68 | 0.79 | 0.82 | $0.389 |
| L-05_pdp_20261129-131612 | Gemini 3.8 Flash | 0.63 | 0.73 | 0.81 | $1.23 |
| L-08_pdp_20261129-131613 | GPT-6.2 Sol | 0.68 | 0.79 | 0.76 | $4.29 |
| L-04_batch_pdp_20261129-131613 | GPT-6 Luna | 0.66 | 0.77 | 0.77 | $0.004 |
| L-06_pdp_20261129-131613 | Claude Sonnet 5.5 | 0.69 | 0.79 | 0.74 | $7.55 |
| L-07_pdp_20261129-131613 | Gemini 3.1 Pro | 0.66 | 0.74 | 0.74 | $3.91 |
| L-04_cdtl_20261129-131613 | GPT-6 Luna | 0.54 | 0.54 | 0.63 | $0.215 |
| L-03_batch_cdtl_20261129-131613 | Claude Haiku 5.5 | 0.64 | 0.67 | 0.80 | $0.010 |
| L-02_batch_cdtl_20261129-131613 | GLM-5.3-Flash | 0.58 | 0.60 | 0.76 | $0.005 |
| L-01_pdp_20261129-131613 | Qwen 3.8 27B | 0.68 | 0.78 | 0.84 | $1.33 |
| L-05_batch_pdp_20261129-131613 | Gemini 3.8 Flash | 0.46 | 0.53 | 0.55 | $0.032 |
| L-01_cdtl_20261129-131613 | Qwen 3.8 27B | 0.61 | 0.64 | 0.80 | $1.34 |
| L-08_cdtl_20261129-131613 | GPT-6.2 Sol | 0.66 | 0.68 | 0.83 | $4.23 |
| L-08_batch_pdp_20261129-131613 | GPT-6.2 Sol | 0.68 | 0.79 | 0.83 | $0.074 |
| L-05_cdtl_20261129-131613 | Gemini 3.8 Flash | 0.66 | 0.66 | 0.89 | $1.16 |
| L-08_batch_cdtl_20261129-131613 | GPT-6.2 Sol | 0.64 | 0.64 | 0.80 | $0.077 |
| L-02_cdtl_20261129-131613 | GLM-5.3-Flash | 0.53 | 0.55 | 0.70 | $0.069 |
| L-05_batch_cdtl_20261129-131613 | Gemini 3.8 Flash | 0.54 | 0.60 | 0.72 | $0.032 |
| L-04_batch_cdtl_20261129-131614 | GPT-6 Luna | 0.62 | 0.67 | 0.79 | $0.004 |
| L-01_batch_cdtl_20261129-131614 | Qwen 3.8 27B | 0.65 | 0.67 | 0.78 | $0.027 |
| L-06_cdtl_20261129-131614 | Claude Sonnet 5.5 | 0.63 | 0.65 | 0.82 | $7.44 |
| L-07_cdtl_20261129-131614 | Gemini 3.1 Pro | 0.63 | 0.64 | 0.84 | $3.70 |
| L-07_batch_cdtl_20261129-131614 | Gemini 3.1 Pro | 0.72 | 0.71 | 0.85 | $0.111 |
| L-06_batch_cdtl_20261129-131614 | Claude Sonnet 5.5 | 0.62 | 0.67 | 0.78 | $0.138 |
| L-03_cdtl_20261129-131614 | Claude Haiku 5.5 | 0.62 | 0.67 | 0.77 | $0.395 |
| L-02_pdp_20261129-132038 | GLM-5.3-Flash | 0.68 | 0.77 | 0.78 | $0.065 |
| L-02_pdp_20261129-132454 | GLM-5.3-Flash | 0.68 | 0.77 | 0.78 | $0.065 |
| L-01_t2s_pdp_20261129-132835 | Qwen 3.8 27B | 0.45 | n/a | n/a | $1.93 |
| L-02_t2s_pdp_20261129-132835 | GLM-5.3-Flash | 0.38 | n/a | n/a | $0.112 |
| L-02_pdp_20261129-132950 | GLM-5.3-Flash | 0.63 | 0.73 | 0.75 | $0.065 |
| L-02_pdp_20261129-133558 | GLM-5.3-Flash | 0.66 | 0.76 | 0.82 | $0.065 |
| L-01_pdp_20261129-133744 | Qwen 3.8 27B | 0.69 | 0.80 | 0.86 | $1.32 |
| L-02_pdp_20261129-134104 | GLM-5.3-Flash | 0.66 | 0.76 | 0.79 | $0.063 |
| L-01_pdp_20261129-135605 | Qwen 3.8 27B | 0.62 | 0.72 | 0.80 | $1.33 |
| L-01_pdp_20261129-141620 | Qwen 3.8 27B | 0.66 | 0.76 | 0.79 | $1.08 |
| L-01_pdp_20261129-142217 | Qwen 3.8 27B | 0.65 | 0.75 | 0.83 | $1.01 |
| L-01_pdp_20261129-142220 | Qwen 3.8 27B | 0.68 | 0.78 | 0.84 | $0.335 |

## 3.7 Experiment 2, combined (56 transforms)

| Model | Tier | Syntax Valid | Functions Valid | Full Pass | Total Cost | Total Time |
|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 2 | 100.0% | 100.0% | 100.0% | $0.024 | 4.1 min |
| Gemini 3.8 Flash | 2 | 100.0% | 100.0% | 100.0% | $0.055 | 1.9 min |
| Claude Sonnet 5.5 | 3 | 96.4% | 94.6% | 94.6% | $0.275 | 2.8 min |
| GPT-6.2 Sol | 3 | 100.0% | 100.0% | 100.0% | $0.131 | 2.2 min |

## 3.7 Experiment 2, schema difficulty

| Model | PDP Pass | CDTL Pass | Difference |
|---|---|---|---|
| Claude Haiku 5.5 | 100.0% | 100.0% | +0.0% |
| Gemini 3.8 Flash | 100.0% | 100.0% | +0.0% |
| Claude Sonnet 5.5 | 83.3% | 97.7% | +14.4% |
| GPT-6.2 Sol | 100.0% | 100.0% | +0.0% |

## 3.7 Experiment 2, speed and cost

| Model | Avg Time/Transform | Cost/Transform |
|---|---|---|
| Claude Haiku 5.5 | 4.3s | $0.0004 |
| Gemini 3.8 Flash | 2.0s | $0.0010 |
| Claude Sonnet 5.5 | 3.0s | $0.0049 |
| GPT-6.2 Sol | 2.4s | $0.0023 |

## 3.7 Experiment 2, failures

| Model | Schema | Source | Target | Syntax | Functions | Error |
|---|---|---|---|---|---|---|
| Claude Sonnet 5.5 | pdp | course_end_date | Course.courseEndDate | 0 | None | Expected ), got as |
| Claude Sonnet 5.5 | pdp | date_of_birth | Person.Birth.birthDate | 0 | None | Syntax error: as |
| Claude Sonnet 5.5 | cdtl | CredentialOrganization|QACredentialOrganization.AccreditedBy, ApprovedBy, recognizedBy, regulatedBy | Credential.Accreditation.accreditedBy | 1 | 0 | Hallucinated functions: $toArray, $toArray, $toArray, $toArray, $toArray |

## Totals

Exp1 completed runs: 56. Exp1 total LLM cost: $45.77. Exp2 total cost: $0.48.

