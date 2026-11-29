# Generated tables (v1)

Source: `/Users/olivier/DEV/datakind/DataKind-EduSchema/ed-schema/experiments/exp1/outputs/v1_archive/experiment_v1_rescored.db`, `experiments/exp2/outputs/experiment.db`. LLM reference: goldb. Tier 1 reference: goldb.


## 3.1 Tier 1, PDP (goldb, best threshold per method)

| Method | Precision | Recall | F0.5 | MCC | Threshold | Correct Proposals | Mappings Found |
|---|---|---|---|---|---|---|---|
| Sentence Transformer B (E-04) | 50% | 61% | 0.52 | 0.45 | 0.70 | 23 of 46 | 23 of 32 |
| Sentence Transformer A (E-03) | 46% | 16% | 0.33 | 0.16 | 0.70 | 6 of 13 | 6 of 34 |
| Static Embedding (E-02) | 39% | 18% | 0.32 | 0.15 | 0.60 | 7 of 18 | 7 of 32 |
| Fuzzy Matching (E-01) | 42% | 13% | 0.29 | 0.13 | 0.95 | 5 of 12 | 5 of 33 |

## 3.1 Tier 1, CDTL (goldb, best threshold per method)

| Method | Precision | Recall | F0.5 | MCC | Threshold | Correct Proposals | Mappings Found |
|---|---|---|---|---|---|---|---|
| Sentence Transformer A (E-03) | 67% | 31% | 0.55 | 0.15 | 0.80 | 31 of 46 | 31 of 79 |
| Sentence Transformer B (E-04) | 62% | 31% | 0.52 | 0.07 | 0.82 | 31 of 50 | 31 of 80 |
| Static Embedding (E-02) | 42% | 29% | 0.39 | -0.05 | 0.70 | 29 of 69 | 29 of 62 |
| Fuzzy Matching (E-01) | 43% | 26% | 0.38 | -0.19 | 0.95 | 26 of 60 | 26 of 75 |

## 3.2 LLM results, PDP (batch mode, goldb)

| Model | Tier | Precision | Recall | F0.5 | MCC | Hallucinations | Cost |
|---|---|---|---|---|---|---|---|
| GPT-5.2 | 3 | 86% | 79% | 0.84 | 0.83 | 0 | $0.116 |
| GPT OSS 120b | 2 | 85% | 74% | 0.82 | 0.78 | 0 | $0.005 |
| Claude Sonnet 4.5 | 3 | 74% | 74% | 0.74 | 0.76 | 0 | $0.139 |
| Llama 4 Maverick | 2 | 74% | 68% | 0.73 | 0.73 | 4 | $0.006 |
| Claude Haiku 4.5 | 2 | 67% | 76% | 0.69 | 0.77 | 0 | $0.046 |
| GPT-5-mini | 2 | 52% | 74% | 0.55 | 0.57 | 5 | $0.013 |
| Gemini Pro 3 | 3 | 49% | 76% | 0.53 | 0.60 | 5 | $0.097 |
| Gemini Flash 3 | 2 | 39% | 79% | 0.44 | 0.48 | 0 | $0.024 |

## 3.2 LLM results, CDTL (batch mode, goldb)

| Model | Tier | Precision | Recall | F0.5 | MCC | Hallucinations | Cost |
|---|---|---|---|---|---|---|---|
| Claude Sonnet 4.5 | 3 | 67% | 66% | 0.67 | 0.36 | 0 | $0.167 |
| Claude Haiku 4.5 | 2 | 63% | 57% | 0.62 | 0.24 | 3 | $0.048 |
| Gemini Pro 3 | 3 | 61% | 63% | 0.61 | 0.23 | 0 | $0.094 |
| GPT-5.2 | 3 | 61% | 61% | 0.61 | 0.21 | 2 | $0.141 |
| Gemini Flash 3 | 2 | 58% | 71% | 0.60 | 0.28 | 0 | $0.024 |
| GPT OSS 120b | 2 | 38% | 54% | 0.40 | 0.00 | 74 | $0.005 |
| Llama 4 Maverick | 2 | 34% | 55% | 0.37 | -0.01 | 62 | $0.007 |
| GPT-5-mini | 2 | 20% | 61% | 0.23 | 0.02 | 28 | $0.026 |

## 3.2 Tier jump, PDP (Tier 1 best vs batch best per tier, goldb)

| Metric | Tier 1 Best | Tier 2 Best | Tier 3 Best | T1→T2 Gain | T2→T3 Gain |
|---|---|---|---|---|---|
| F0.5 | 0.52 | 0.82 | 0.84 | +59% | +2% |
| Precision | 50% | 85% | 86% | +70% | +1% |
| MCC | 0.45 | 0.78 | 0.83 | +73% | +5% |

## 3.2 Cost vs accuracy, PDP batch (goldb)

| Model | Tier | F0.5 | Cost | % of Best F0.5 | Cost vs Cheapest |
|---|---|---|---|---|---|
| GPT OSS 120b | 2 | 0.82 | $0.005 | 98% | 1.0x |
| Llama 4 Maverick | 2 | 0.73 | $0.006 | 87% | 1.2x |
| GPT-5-mini | 2 | 0.55 | $0.013 | 65% | 2.7x |
| Gemini Flash 3 | 2 | 0.44 | $0.024 | 52% | 4.9x |
| Claude Haiku 4.5 | 2 | 0.69 | $0.046 | 82% | 9.4x |
| Gemini Pro 3 | 3 | 0.53 | $0.097 | 63% | 19.6x |
| GPT-5.2 | 3 | 0.84 | $0.116 | 100% | 23.5x |
| Claude Sonnet 4.5 | 3 | 0.74 | $0.139 | 87% | 28.1x |

## 3.2 Cost vs accuracy, CDTL batch (goldb)

| Model | Tier | F0.5 | Cost | % of Best F0.5 | Cost vs Cheapest |
|---|---|---|---|---|---|
| GPT OSS 120b | 2 | 0.40 | $0.005 | 61% | 1.0x |
| Llama 4 Maverick | 2 | 0.37 | $0.007 | 56% | 1.5x |
| Gemini Flash 3 | 2 | 0.60 | $0.024 | 90% | 5.1x |
| GPT-5-mini | 2 | 0.23 | $0.026 | 34% | 5.6x |
| Claude Haiku 4.5 | 2 | 0.62 | $0.048 | 92% | 10.2x |
| Gemini Pro 3 | 3 | 0.61 | $0.094 | 92% | 20.2x |
| GPT-5.2 | 3 | 0.61 | $0.141 | 91% | 30.3x |
| Claude Sonnet 4.5 | 3 | 0.67 | $0.167 | 100% | 35.8x |

## 3.3 Batch vs standard, PDP (goldb)

| Model | Standard F0.5 | Standard Cost | Batch F0.5 | Batch Cost | Improvement | Savings |
|---|---|---|---|---|---|---|
| GPT OSS 120b | 0.55 | $0.146 | 0.82 | $0.005 | +49% | 97% |
| Llama 4 Maverick | 0.41 | $0.345 | 0.73 | $0.006 | +76% | 98% |
| Claude Haiku 4.5 | 0.65 | $2.25 | 0.69 | $0.046 | +6% | 98% |
| GPT-5-mini | 0.56 | $0.144 | 0.55 | $0.013 | -2% | 91% |
| Gemini Flash 3 | 0.61 | $0.964 | 0.44 | $0.024 | -28% | 97% |
| Gemini Pro 3 | 0.72 | $0.958 | 0.53 | $0.097 | -27% | 90% |
| GPT-5.2 | 0.76 | $0.831 | 0.84 | $0.116 | +10% | 86% |

## 3.3 Batch vs standard, CDTL (goldb)

| Model | Standard F0.5 | Standard Cost | Batch F0.5 | Batch Cost | Improvement | Savings |
|---|---|---|---|---|---|---|
| GPT OSS 120b | 0.55 | $0.154 | 0.40 | $0.005 | -26% | 97% |
| Llama 4 Maverick | 0.43 | $0.339 | 0.37 | $0.007 | -13% | 98% |
| Claude Haiku 4.5 | 0.50 | $2.21 | 0.62 | $0.048 | +22% | 98% |
| GPT-5-mini | 0.57 | $0.129 | 0.23 | $0.026 | -60% | 80% |
| Gemini Flash 3 | 0.59 | $0.907 | 0.60 | $0.024 | +2% | 97% |
| Claude Sonnet 4.5 | 0.57 | $6.63 | 0.67 | $0.167 | +18% | 97% |
| Gemini Pro 3 | 0.14 | $0.448 | 0.61 | $0.094 | +352% | 79% |
| GPT-5.2 | 0.60 | $0.807 | 0.61 | $0.141 | +1% | 83% |

## 3.4 PDP vs CDTL (batch, goldb)

| Characteristic | PDP | CDTL |
|---|---|---|
| Best F0.5 | 0.84 | 0.67 |
| Best Precision | 86% | 67% |
| Average Hallucinations (batch runs) | 1.8 | 21.1 |
| Average Hallucinations (all runs) | 1.3 | 13.8 |

## 3.4 CDTL batch hallucinations (goldb)

| Model | Hallucinations | False Positives | Share of Proposals |
|---|---|---|---|
| Claude Sonnet 4.5 | 0 | 32 | 0% |
| Gemini Pro 3 | 0 | 40 | 0% |
| Gemini Flash 3 | 0 | 51 | 0% |
| GPT-5.2 | 2 | 39 | 2% |
| Claude Haiku 4.5 | 3 | 33 | 3% |
| GPT-5-mini | 28 | 244 | 9% |
| Llama 4 Maverick | 62 | 103 | 39% |
| GPT OSS 120b | 74 | 86 | 53% |

## 3.5 Type classification and transform detection (goldb Tier 2 metrics)

| Model | Mode | PDP Type Acc | CDTL Type Acc | PDP Transform Acc | CDTL Transform Acc | PDP Transform Prec | CDTL Transform Prec |
|---|---|---|---|---|---|---|---|
| GPT OSS 120b | batch | 100% | 95% | 95% | 77% | 75% | 100% |
| GPT OSS 120b | standard | 100% | 96% | 97% | 76% | 100% | 100% |
| Llama 4 Maverick | batch | 98% | 98% | 95% | 88% | 67% | 79% |
| Llama 4 Maverick | standard | 99% | 96% | 96% | 69% | 100% | 100% |
| Claude Haiku 4.5 | batch | 100% | 100% | 97% | 84% | 100% | 80% |
| Claude Haiku 4.5 | standard | 98% | 83% | 95% | 83% | 88% | 87% |
| GPT-5-mini | batch | 98% | 99% | 93% | 73% | 62% | 54% |
| GPT-5-mini | standard | 99% | 98% | 97% | 74% | 69% | 100% |
| Gemini Flash 3 | batch | 100% | 100% | 100% | 86% | 100% | 77% |
| Gemini Flash 3 | standard | 100% | 100% | 100% | 92% | 100% | 0% |
| Claude Sonnet 4.5 | batch | 100% | 100% | 99% | 86% | 100% | 100% |
| Claude Sonnet 4.5 | standard | n/a | 96% | n/a | 79% | n/a | 100% |
| Gemini Pro 3 | batch | 100% | 99% | 97% | 83% | 83% | 89% |
| Gemini Pro 3 | standard | 100% | 100% | 100% | 100% | 100% | 0% |
| GPT-5.2 | batch | 100% | 100% | 43% | 75% | 11% | 55% |
| GPT-5.2 | standard | 100% | 97% | 95% | 82% | 59% | 71% |

## 3.6 Multi-run pilot, PDP standard (goldb)

| Model | Runs | Precision CV | Recall CV | F0.5 CV | MCC CV | TP values |
|---|---|---|---|---|---|---|

## Appendix H: target-to-source vs source-to-target, PDP (gold)

| Model | Dir | Precision | Recall | F0.5 | MCC | Hall | TP | FP | FN | TN |
|---|---|---|---|---|---|---|---|---|---|---|

## All LLM runs: F0.5 by reference

| Run | Model | Gold | Gold-B | Silver | Cost |
|---|---|---|---|---|---|
| L-04_pdp_20260121-165452 | GPT-5-mini | 0.48 | 0.56 | 0.60 | $0.144 |
| L-07_pdp_20260121-165510 | Gemini Pro 3 | 0.62 | 0.72 | 0.70 | $0.958 |
| L-05_pdp_20260121-170659 | Gemini Flash 3 | 0.52 | 0.61 | 0.56 | $0.964 |
| L-08_pdp_20260121-170909 | GPT-5.2 | 0.66 | 0.76 | 0.77 | $0.831 |
| L-01_pdp_20260121-175541 | GPT OSS 120b | 0.47 | 0.55 | 0.53 | $0.146 |
| L-02_pdp_20260121-210540 | Llama 4 Maverick | 0.38 | 0.41 | 0.42 | $0.345 |
| L-03_pdp_20260121-215554 | Claude Haiku 4.5 | 0.57 | 0.65 | 0.67 | $2.25 |
| L-01_cdtl_20260121-220035 | GPT OSS 120b | 0.50 | 0.55 | 0.64 | $0.154 |
| L-03_cdtl_20260121-222018 | Claude Haiku 4.5 | 0.46 | 0.50 | 0.64 | $2.21 |
| L-04_cdtl_20260121-222018 | GPT-5-mini | 0.54 | 0.57 | 0.72 | $0.129 |
| L-08_cdtl_20260121-222351 | GPT-5.2 | 0.56 | 0.60 | 0.78 | $0.807 |
| L-03_batch_pdp_20260121-225948 | Claude Haiku 4.5 | 0.60 | 0.69 | 0.71 | $0.046 |
| L-06_batch_pdp_20260121-230438 | Claude Sonnet 4.5 | 0.64 | 0.74 | 0.79 | $0.139 |
| L-08_batch_pdp_20260121-230658 | GPT-5.2 | 0.74 | 0.84 | 0.79 | $0.116 |
| L-04_batch_pdp_20260121-230831 | GPT-5-mini | 0.47 | 0.55 | 0.53 | $0.013 |
| L-06_cdtl_20260121-231301 | Claude Sonnet 4.5 | 0.51 | 0.57 | 0.72 | $6.63 |
| L-01_batch_pdp_20260121-233609 | GPT OSS 120b | 0.71 | 0.82 | 0.74 | $0.005 |
| L-07_batch_pdp_20260121-234221 | Gemini Pro 3 | 0.45 | 0.53 | 0.52 | $0.097 |
| L-01_batch_cdtl_20260121-234817 | GPT OSS 120b | 0.39 | 0.40 | 0.46 | $0.005 |
| L-06_batch_cdtl_20260121-235910 | Claude Sonnet 4.5 | 0.61 | 0.67 | 0.82 | $0.167 |
| L-03_batch_cdtl_20260122-000125 | Claude Haiku 4.5 | 0.62 | 0.62 | 0.80 | $0.048 |
| L-07_batch_cdtl_20260122-000510 | Gemini Pro 3 | 0.59 | 0.61 | 0.77 | $0.094 |
| L-02_cdtl_20260122-003929 | Llama 4 Maverick | 0.39 | 0.43 | 0.53 | $0.339 |
| L-08_batch_cdtl_20260122-004416 | GPT-5.2 | 0.58 | 0.61 | 0.81 | $0.141 |
| L-05_batch_pdp_20260122-005815 | Gemini Flash 3 | 0.38 | 0.44 | 0.42 | $0.024 |
| L-02_batch_pdp_20260130-122148 | Llama 4 Maverick | 0.62 | 0.73 | n/a | $0.006 |
| L-04_batch_cdtl_20260130-122148 | GPT-5-mini | 0.21 | 0.23 | n/a | $0.026 |
| L-02_batch_cdtl_20260130-123802 | Llama 4 Maverick | 0.37 | 0.37 | n/a | $0.007 |
| L-05_batch_cdtl_20260130-124604 | Gemini Flash 3 | 0.54 | 0.60 | n/a | $0.024 |
| L-07_cdtl_20260130-132731 | Gemini Pro 3 | 0.19 | 0.14 | n/a | $0.448 |
| L-05_cdtl_20260130-132731 | Gemini Flash 3 | 0.71 | 0.59 | n/a | $0.907 |
| L-07_cdtl_20260130-134655 | Gemini Pro 3 | 0.07 | 0.05 | n/a | $0.054 |
| L-05_cdtl_20260130-134655 | Gemini Flash 3 | 0.24 | n/a | n/a | $0.175 |

## 3.7 Experiment 2, combined (56 transforms)

| Model | Tier | Syntax Valid | Functions Valid | Full Pass | Total Cost | Total Time |
|---|---|---|---|---|---|---|
| Claude Haiku 4.5 | 2 | 96.4% | 96.4% | 96.4% | $0.127 | 4.9 min |
| Gemini Flash 3 | 2 | 98.2% | 98.2% | 98.2% | $0.039 | 12.1 min |
| Claude Sonnet 4.5 | 3 | 94.6% | 94.6% | 94.6% | $0.322 | 6.6 min |
| GPT-5.2 | 3 | 92.9% | 91.1% | 91.1% | $0.282 | 5.4 min |

## 3.7 Experiment 2, schema difficulty

| Model | PDP Pass | CDTL Pass | Difference |
|---|---|---|---|
| Claude Haiku 4.5 | 100.0% | 95.5% | -4.5% |
| Gemini Flash 3 | 91.7% | 100.0% | +8.3% |
| Claude Sonnet 4.5 | 100.0% | 93.2% | -6.8% |
| GPT-5.2 | 100.0% | 88.6% | -11.4% |

## 3.7 Experiment 2, speed and cost

| Model | Avg Time/Transform | Cost/Transform |
|---|---|---|
| Claude Haiku 4.5 | 5.2s | $0.0023 |
| Gemini Flash 3 | 12.9s | $0.0007 |
| Claude Sonnet 4.5 | 7.1s | $0.0057 |
| GPT-5.2 | 5.8s | $0.0050 |

## 3.7 Experiment 2, failures

| Model | Schema | Source | Target | Syntax | Functions | Error |
|---|---|---|---|---|---|---|
| Claude Haiku 4.5 | cdtl | Credential.@type | Credential.level | 0 | None | The symbol @ cannot be used as a unary operator |
| Claude Sonnet 4.5 | cdtl | Credential.@type | Credential.level | 0 | None | The symbol @ cannot be used as a unary operator |
| Gemini Flash 3 | pdp | course_cip | Course.courseCodeSystem | 0 | None | Empty expression |
| Claude Sonnet 4.5 | cdtl | Competency.ceasn:alignTo | CompetencyFramework.Competency.CompetencyAlignments.alignsToUri | 0 | None | Expected ), got : |
| Claude Sonnet 4.5 | cdtl | Course.ValueProfile.ceterms:creditLevelType | Course.courseCreditLevelType | 0 | None | Syntax error: : |
| Claude Haiku 4.5 | cdtl | Learning Program.instructionalProgramType | Program.instructionalProgramUse | 0 | None | Syntax error: Program |
| GPT-5.2 | cdtl | CredentialOrganization|QACredentialOrganization.agentType | Credential.Accreditation.ctdlOrganizationType | 0 | None | Expected ), got / |
| GPT-5.2 | cdtl | Competency.ceterms:physicalCapabilityType | CompetencyFramework.Competency.Accessibility.physicalCapabilityType | 0 | None | Syntax error: : |
| GPT-5.2 | cdtl | Competency.ceasn:alignTo | CompetencyFramework.Competency.CompetencyAlignments.alignsToUri | 0 | None | Syntax error: : |
| GPT-5.2 | cdtl | Course.estimatedDuration | Course.courseSectionTimeRequiredFor | 1 | 0 | Hallucinated functions: $let, $let |
| GPT-5.2 | cdtl | CredentialOrganization|QACredentialOrganization.accreditedBy | Credential.Accreditation.accreditedBy | 0 | None | Syntax error: / |

## Totals

Exp1 completed runs: 41. Exp1 total LLM cost: $18.45. Exp2 total cost: $0.77.

