# Transform Detection Report (v2)

**Summary:** Gold-B reference data identifies **12 PDP fields** and **44 CDTL fields** requiring transforms. LLM transform detection accuracy ranges from 94.1% to 100% on PDP and from 78.0% to 92.0% on CDTL. Three batch configurations (Claude Haiku 5.5, GPT-6 Luna, Claude Sonnet 5.5) achieve 100% accuracy, precision and recall on PDP. Gemini 3.1 Pro batch achieves the highest CDTL accuracy (92.0%). No model shows systematic transform over-prediction in batch mode. Type classification accuracy is 100% for every evaluated run on PDP and ranges from 95.0% to 100% on CDTL.

**Reference:** Gold-B (Silver + human expert verification/corrections)

**Pending:** Qwen 3.8 27B (L-01) standard-mode Tier 2 metrics are not yet recorded in the v2 database for either schema.

---

## Ground Truth: Fields Requiring Transforms

### PDP Schema

**12 of 141 fields (8.5%) require transforms:**

| Field | Transform Required |
|-------|-------------------|
| `country` | Convert country name to ISO 2-character code |
| `course_begin_date` | Convert YYYYMMDD → ISO 8601 date format |
| `course_cip` | Pass through with type indicator for course code system |
| `course_end_date` | Convert YYYYMMDD → ISO 8601 date format |
| `course_type` | Map PDP values → LIF courseLevelCharacteristic enumeration |
| `current_country` | Convert country name to ISO 2-character code |
| `date_of_birth` | Convert YYYYMMDD → ISO 8601 date format |
| `degree_type_sought` | Map PDP codes (C1, C2, A, B, M, D, etc.) → CEDS credential level |
| `delivery_method` | Map → LIF instructionalDelivery enumeration |
| `ethnicity` | Map PDP codes → LIF ethnicity format |
| `gender` | Map PDP values → LIF sex enumeration |
| `race` | Parse/split single field → multiple boolean race indicators |

**Transform categories:**
- Date format conversions: 3 fields (`course_begin_date`, `course_end_date`, `date_of_birth`)
- Enumeration mappings: 5 fields (`course_type`, `degree_type_sought`, `delivery_method`, `ethnicity`, `gender`)
- Country code lookup: 2 fields (`country`, `current_country`)
- Complex parsing: 1 field (`race`)
- Code system annotation: 1 field (`course_cip`)

---

### CDTL Schema

**44 of 139 fields (31.7%) require transforms:**

CDTL contains more transform-requiring fields than PDP because of its technical vocabulary and nested object structures. Categories include:
- Enumeration mappings (e.g., lifeCycleStatusType, audienceLevelType)
- Object parsing (e.g., Course.estimatedDuration DurationProfile → minutes)
- Narrative text extraction (e.g., Credential.requires ConditionProfile → requirements text)
- Combined field splitting (e.g., creditUnitType and value → separate fields)

---

## LLM Transform Detection Performance (Gold-B Reference)

Tier 2 metrics are computed only on source fields whose pairing is correct (correct primary target, or correct NO_MATCH). True positive counts can therefore be lower than the 12 PDP ground-truth transforms. PDP confusion counts in the Notes column are derived from the v2 predictions table and reproduce the recorded accuracy, precision and recall for every PDP run.

### PDP Schema

| Model | Variant | Accuracy | Precision | Recall | Notes |
|-------|---------|----------|-----------|--------|-------|
| **Claude Haiku 5.5** | batch | **100%** | **100%** | **100%** | 9 TP, 0 FP, 0 FN |
| **GPT-6 Luna** | batch | **100%** | **100%** | **100%** | 11 TP, 0 FP, 0 FN |
| **Claude Sonnet 5.5** | batch | **100%** | **100%** | **100%** | 10 TP, 0 FP, 0 FN |
| Qwen 3.8 27B | batch | 99.3% | 90.0% | 100% | 9 TP, 1 FP, 0 FN |
| Gemini 3.8 Flash | batch | 99.1% | 92.3% | 100% | 12 TP, 1 FP, 0 FN; 116 pairings evaluated |
| Claude Sonnet 5.5 | standard | 98.5% | 100% | 81.8% | 9 TP, 0 FP, 2 FN |
| Gemini 3.8 Flash | standard | 98.5% | 100% | 81.8% | 9 TP, 0 FP, 2 FN |
| Gemini 3.1 Pro | batch | 97.8% | 100% | 62.5% | 5 TP, 0 FP, 3 FN |
| GPT-6.2 Sol | standard | 97.7% | 100% | 66.7% | 6 TP, 0 FP, 3 FN |
| GPT-6 Luna | standard | 97.7% | 100% | 57.1% | 4 TP, 0 FP, 3 FN |
| Gemini 3.1 Pro | standard | 97.7% | 100% | 66.7% | 6 TP, 0 FP, 3 FN |
| GLM-5.3-Flash | standard | 97.0% | 87.5% | 70.0% | 7 TP, 1 FP, 3 FN |
| GPT-6.2 Sol | batch | 96.3% | 61.5% | 100% | 8 TP, 5 FP, 0 FN |
| Claude Haiku 5.5 | standard | 96.2% | 63.6% | 87.5% | 7 TP, 4 FP, 1 FN |
| GLM-5.3-Flash | batch | 94.1% | 58.3% | 70.0% | 7 TP, 5 FP, 3 FN |
| Qwen 3.8 27B | standard | [PENDING: L-01 PDP standard goldb Tier 2 metrics] | [PENDING] | [PENDING] | Run in progress |

GLM-5.3-Flash standard figures are from run `L-02_pdp_20261129-131612`. Two further completed GLM-5.3-Flash PDP standard runs record transform accuracy of 96.2% and 97.0%, precision of 75.0% and 77.8%, and recall of 66.7% and 77.8%.

### CDTL Schema

| Model | Variant | Accuracy | Precision | Recall | Notes |
|-------|---------|----------|-----------|--------|-------|
| **Gemini 3.1 Pro** | batch | **92.0%** | 90.5% | 76.0% | Highest accuracy |
| Claude Haiku 5.5 | batch | 89.6% | 75.0% | **93.1%** | Highest recall |
| Claude Haiku 5.5 | standard | 88.5% | 85.7% | 75.0% | Highest standard-mode accuracy |
| Qwen 3.8 27B | batch | 87.9% | 77.8% | 75.0% | |
| GPT-6.2 Sol | batch | 87.1% | 71.0% | 84.6% | Lowest batch precision |
| GPT-6 Luna | batch | 86.5% | 94.1% | 55.2% | |
| GPT-6.2 Sol | standard | 84.1% | 87.5% | 48.3% | |
| GLM-5.3-Flash | standard | 82.8% | 81.8% | 40.9% | |
| GPT-6 Luna | standard | 82.8% | **100%** | 25.0% | No false positives |
| Gemini 3.8 Flash | batch | 82.2% | **100%** | 51.3% | No false positives |
| Claude Sonnet 5.5 | standard | 81.9% | **100%** | 36.7% | No false positives |
| GLM-5.3-Flash | batch | 80.4% | 85.7% | 40.0% | |
| Claude Sonnet 5.5 | batch | 78.8% | **100%** | 35.9% | No false positives |
| Gemini 3.8 Flash | standard | 78.4% | **100%** | 21.4% | No false positives |
| Gemini 3.1 Pro | standard | 78.0% | **100%** | 12.0% | Lowest recall |
| Qwen 3.8 27B | standard | [PENDING: L-01 CDTL standard goldb Tier 2 metrics] | [PENDING] | [PENDING] | Not yet evaluated |

---

## Key Findings

### 1. PDP Transform Detection

All 15 evaluated PDP configurations achieve at least 94.1% transform accuracy:
- **Claude Haiku 5.5, GPT-6 Luna and Claude Sonnet 5.5** achieve 100% accuracy, precision and recall in batch mode.
- **Claude Sonnet 5.5, Gemini 3.8 Flash, Gemini 3.1 Pro, GPT-6 Luna and GPT-6.2 Sol** record zero false positives in standard mode.
- The lowest PDP accuracy is GLM-5.3-Flash batch (94.1%).

### 2. CDTL Transform Detection

With 44 transform fields (31.7% of source fields), CDTL yields lower accuracy and recall than PDP:

| Metric | PDP Best | CDTL Best |
|--------|----------|-----------|
| Accuracy | 100% | 92.0% |
| Precision | 100% | 100% |
| Recall | 100% | 93.1% |

### 3. GPT-6.2 Sol Batch Mode

GPT-6.2 Sol batch mode does not show systematic transform over-prediction:
- **PDP:** batch accuracy is 96.3%, against 97.7% in standard mode.
- **CDTL:** batch accuracy is 87.1%, against 84.1% in standard mode.

GPT-6.2 Sol batch mode shifts toward over-prediction at a smaller scale:
- **PDP:** precision falls from 100% (standard) to 61.5% (batch); recall rises from 66.7% to 100%.
- **CDTL:** precision falls from 87.5% to 71.0%; recall rises from 48.3% to 84.6%.
- **Raw flag counts:** GPT-6.2 Sol batch flags 14 PDP fields (ground truth: 12) and 45 CDTL fields (ground truth: 44).

GLM-5.3-Flash batch shows the same precision drop on PDP (58.3%, 5 false positives).

Gemini 3.8 Flash batch flags 33 of 141 PDP fields as requiring transforms. Of these, 20 fall on fields with an incorrect pairing and are excluded from Tier 2 metrics. This run also evaluates the fewest correct pairings (116) and records the lowest PDP Gold-B F0.5 among v2 LLM runs (0.53).

### 4. Standard Mode Patterns

In standard mode on CDTL, several models are conservative:
- **Gemini 3.1 Pro:** 12.0% recall at 100% precision
- **Gemini 3.8 Flash:** 21.4% recall at 100% precision
- **GPT-6 Luna:** 25.0% recall at 100% precision

No v2 model records 0% recall on CDTL in standard mode.

### 5. Best Models by Use Case

| Use Case | Recommended Model | Accuracy | Notes |
|----------|-------------------|----------|-------|
| PDP (batch) | GPT-6 Luna batch | 100% | 100% precision and recall; run cost $0.004 |
| PDP (batch) | Claude Haiku 5.5 batch | 100% | 100% precision and recall; run cost $0.009 |
| CDTL batch | Gemini 3.1 Pro batch | 92.0% | Highest accuracy; run cost $0.111 |
| CDTL batch (no FP) | Gemini 3.8 Flash batch | 82.2% | 100% precision, 51.3% recall |
| CDTL high recall | Claude Haiku 5.5 batch | 89.6% | 93.1% recall |

---

## Recommendations

### For Production Use

1. **Use GPT-6 Luna batch or Claude Haiku 5.5 batch** for PDP (100% accuracy, precision and recall; run cost under $0.01).
2. **Use Gemini 3.1 Pro batch** for CDTL (92.0% accuracy).
3. **Use Claude Sonnet 5.5 batch** if false positives must be avoided on both schemas (100% precision on PDP and CDTL).
4. **Review transform flags from GLM-5.3-Flash batch and GPT-6.2 Sol batch** on PDP (precision of 58.3% and 61.5%).

### For Sprint 2 (JSONata Generation)

The 12 verified PDP transform fields fall into these groups:
- **Date conversions (3):** Pure JSONata, well-defined
- **Enum mappings (5):** Need lookup tables
- **Country codes (2):** ISO 3166-1 lookup
- **Complex (2):** race parsing, course_cip code system annotation

### For Future Work

- Consider a two-stage approach: LLM for pairing, rules for transform detection.
- Investigate the batch-mode precision drop on PDP for GPT-6.2 Sol and GLM-5.3-Flash.
- Investigate transform flags on incorrectly paired fields (Gemini 3.8 Flash batch, PDP: 20 fields).
- Evaluate transform description quality (not only binary detection).
- Complete Tier 2 evaluation for Qwen 3.8 27B standard mode.

---

*Report generated November 29, 2026*
*Data source: experiments/exp1/outputs/v2/experiment.db with Gold-B reference*
*Ground truth: data/reference/{pdp,cdtl}_goldb_eval.json*
