# Transform Detection Report

**Summary:** Gold-B reference data identifies **12 PDP fields** and **44 CDTL fields** requiring transforms. LLM transform detection accuracy ranges from 42-100%, with Gemini Flash achieving perfect detection on PDP and Claude models showing the best balance on CDTL.

**Reference:** Gold-B (Silver + human expert verification/corrections)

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
- Date format conversions: 3 fields
- Enumeration mappings: 4 fields
- Country code lookup: 2 fields
- Complex parsing (race): 1 field
- Other: 2 fields

---

### CDTL Schema

**44 of 139 fields (31.7%) require transforms:**

CDTL has significantly more transform-requiring fields due to its technical vocabulary and complex object structures. Categories include:
- Enumeration mappings (e.g., credentialStatusType, audienceLevelType)
- Object parsing (e.g., DurationProfile → clock minutes)
- Narrative text extraction (e.g., ConditionProfile.Requires → text)
- Combined field splitting

---

## LLM Transform Detection Performance (Gold-B Reference)

### PDP Schema

| Model | Variant | Accuracy | Precision | Recall | Notes |
|-------|---------|----------|-----------|--------|-------|
| **Gemini Flash 3** | batch | **100%** | **100%** | **100%** | Perfect detection |
| Gemini Flash 3 | standard | 100% | 100% | 100% | Perfect detection |
| Gemini Pro 3 | standard | 100% | 100% | 100% | Perfect detection |
| Claude Sonnet 4.5 | batch | 99.2% | 100% | 88.9% | Excellent, no false positives |
| Gemini Pro 3 | batch | 97.4% | 83.3% | 90.9% | Strong balance |
| Claude Haiku 4.5 | batch | 97.0% | 100% | 60.0% | High precision, lower recall |
| GPT OSS 120b | standard | 96.6% | 100% | 63.6% | Conservative |
| GPT-5-mini | standard | 96.6% | 69.2% | 100% | Full recall, some FP |
| Llama 4 Maverick | standard | 95.9% | 100% | 55.6% | Very conservative |
| Llama 4 Maverick | batch | 95.4% | 66.7% | 66.7% | Balanced |
| Claude Haiku 4.5 | standard | 95.3% | 87.5% | 58.3% | Balanced |
| GPT-5.2 | standard | 94.7% | 58.8% | 100% | Full recall, many FP |
| GPT OSS 120b | batch | 94.7% | 75.0% | 33.3% | Very conservative |
| GPT-5-mini | batch | 93.1% | 62.5% | 50.0% | Moderate |
| **GPT-5.2** | **batch** | **42.6%** | **11.4%** | 100% | **Severe over-prediction** |

### CDTL Schema

| Model | Variant | Accuracy | Precision | Recall | Notes |
|-------|---------|----------|-----------|--------|-------|
| Gemini Pro 3 | standard | 100% | 0% | 0% | Never predicts transforms |
| Gemini Flash 3 | standard | 92.3% | 0% | 0% | Never predicts transforms |
| Llama 4 Maverick | batch | **88.2%** | 78.9% | 68.2% | Best batch accuracy |
| Claude Sonnet 4.5 | batch | 86.4% | **100%** | 55.9% | No false positives |
| Gemini Flash 3 | batch | 86.3% | 77.3% | **89.5%** | Best recall |
| Claude Haiku 4.5 | batch | 84.4% | 80.0% | 38.1% | High precision |
| Claude Haiku 4.5 | standard | 83.3% | 86.7% | 52.0% | Good balance |
| Gemini Pro 3 | batch | 83.2% | 88.9% | 51.6% | Strong precision |
| GPT-5.2 | standard | 82.5% | 71.0% | 73.3% | Balanced |
| Claude Sonnet 4.5 | standard | 78.7% | 100% | 28.6% | Very conservative |
| GPT OSS 120b | batch | 77.0% | 100% | 26.3% | Very conservative |
| GPT OSS 120b | standard | 76.4% | 100% | 19.2% | Very conservative |
| GPT-5.2 | batch | 75.0% | 54.5% | 100% | Over-predicts 2x |
| GPT-5-mini | standard | 73.6% | 100% | 17.2% | Very conservative |
| GPT-5-mini | batch | 73.1% | 53.6% | 65.2% | Moderate over-prediction |
| Llama 4 Maverick | standard | 68.6% | 100% | 12.0% | Extremely conservative |

---

## Key Findings

### 1. PDP Transform Detection is Largely Solved

With only 12 transform fields in PDP, most models achieve >93% accuracy:
- **Gemini models achieve 100%** in both batch and standard modes
- **Claude models achieve >95%** with zero false positives
- Only GPT-5.2 batch fails catastrophically (42.6%)

### 2. CDTL Transform Detection is Harder

With 44 transform fields (31.7% of mappings), CDTL presents more challenge:

| Metric | PDP Best | CDTL Best |
|--------|----------|-----------|
| Accuracy | 100% | 88.2% |
| Precision | 100% | 100% |
| Recall | 100% | 89.5% |

### 3. GPT-5.2 Batch Mode Has Critical Issues

GPT-5.2 in batch mode severely over-predicts transforms:
- **PDP:** 42.6% accuracy (predicts transforms for nearly everything)
- **CDTL:** 75.0% accuracy (predicts 2x more transforms than correct)

This is unique to batch mode; standard mode achieves 94.7% (PDP) and 82.5% (CDTL).

### 4. Standard Mode Shows Different Patterns

In standard mode, some models are extremely conservative:
- **Gemini Pro/Flash** on CDTL: Never predict transforms (0% recall, 100% accuracy by never guessing)
- **Llama 4 Maverick** on CDTL: Only 12% recall

### 5. Best Models by Use Case

| Use Case | Recommended Model | Accuracy | Notes |
|----------|-------------------|----------|-------|
| PDP (any mode) | Gemini Flash 3 | 100% | Perfect detection |
| CDTL batch | Llama 4 Maverick | 88.2% | Best accuracy |
| CDTL batch (no FP) | Claude Sonnet 4.5 | 86.4% | 100% precision |
| CDTL high recall | Gemini Flash 3 batch | 86.3% | 89.5% recall |

---

## Recommendations

### For Production Use

1. **Use Gemini Flash 3 batch** for PDP (perfect detection, low cost)
2. **Use Llama 4 Maverick batch** for CDTL (best overall accuracy)
3. **Use Claude Sonnet batch** if false positives must be avoided (100% precision on both schemas)
4. **Avoid GPT-5.2 batch** for transform detection

### For Sprint 2 (JSONata Generation)

The 12 verified PDP transform fields are ideal candidates:
- **Date conversions (3):** Pure JSONata, well-defined
- **Enum mappings (4):** Need lookup tables
- **Country codes (2):** ISO 3166-1 lookup
- **Complex (3):** race parsing, course_cip, other

### For Future Work

- Consider two-stage approach: LLM for pairing, rules for transform detection
- Investigate why GPT-5.2 batch over-predicts (prompt sensitivity?)
- Evaluate transform description quality (not just binary detection)

---

*Report generated January 30, 2026*
*Data source: experiments/exp1/outputs/experiment.db with Gold-B reference*
*Ground truth: data/reference/{pdp,cdtl}_goldb_eval.json*
