# Reference Data

**Generated:** 2026-01-14 (Gold), 2026-01-30 (Gold-B)

## Files

| File | Purpose |
|------|---------|
| `pdp_gold_eval.json` | PDP original gold: 29 positive + 479 invalid targets |
| `cdtl_gold_eval.json` | CDTL original gold: 64 positive + 323 invalid targets |
| `pdp_goldb_eval.json` | PDP Gold-B: 38 positive + 492 invalid + **12 transform fields** |
| `cdtl_goldb_eval.json` | CDTL Gold-B: 99 positive + 454 invalid + **44 transform fields** |
| `lif_fields.json` | 521 LIF fields with combined `has_source` status |

## Gold vs Gold-B

| Dataset | Description | Use Case |
|---------|-------------|----------|
| **Gold** | Original Tara mappings | Baseline pairing evaluation |
| **Gold-B** | Silver + Tara verification/corrections | Pairing + **transform evaluation** |

Gold-B includes:
- All silver mappings (complete field coverage)
- Tara's corrections where silver was incorrect
- Transform ground truth (`requires_transform`, `transform_description`)

## Evaluation Data Structure

Each `*_gold_eval.json` contains:

```json
{
  "positive_mappings": {
    "count": 29,
    "mappings": [{"source": "...", "targets": [...], "mapping_type": "..."}]
  },
  "invalid_targets": {
    "count": 479,
    "targets": ["LIF.field.key", ...]
  }
}
```

**Evaluation logic:**
- **TP:** Model predicts source→target that matches `positive_mappings`
- **FP:** Model predicts target in `invalid_targets` (verified NO source exists)
- **Hallucination:** Model predicts target not in `lif_fields.json`

## Summary

| Schema | Positive | Invalid Targets | Total Eval Points |
|--------|----------|-----------------|-------------------|
| PDP    | 29       | 479             | 508               |
| CDTL   | 64       | 323             | 387               |

| LIF `has_source` | Count | Meaning |
|------------------|-------|---------|
| `true`  | 92  | Has verified source (from PDP or CDTL) |
| `false` | 422 | Reviewed, no source found |
| `null`  | 7   | Not reviewed |

## Usage

```python
import json

with open('data/reference/pdp_gold_eval.json') as f:
    gold = json.load(f)

# Build lookup structures
positive_map = {m['source']: m['targets'] for m in gold['positive_mappings']['mappings']}
invalid_targets = set(gold['invalid_targets']['targets'])

# Evaluate a prediction
def evaluate(source, predicted_target):
    if predicted_target in invalid_targets:
        return "FP"  # Target verified as having no source
    if source in positive_map:
        if predicted_target in positive_map[source]:
            return "TP"
        else:
            return "FP"  # Wrong target
    return "UNKNOWN"  # Source not in gold
```

## Gold-B Data Structure

Each `*_goldb_eval.json` contains:

```json
{
  "positive_mappings": {
    "count": 38,
    "mappings": [
      {
        "source": "...",
        "targets": [...],
        "mapping_type": "...",
        "requires_transform": true,
        "transform_description": "..."
      }
    ]
  },
  "invalid_targets": {...},
  "transform_ground_truth": {
    "count": 12,
    "fields": [
      {"source": "...", "target": "...", "transform_description": "..."}
    ]
  }
}
```

## Data Sources

**Gold (original):**
- `data/gold/pdp_to_lif_mapping_*.csv`
- `data/gold/cdtl_to_lif_mapping_*.csv`
- Script: `data/scripts/build_reference.py`

**Gold-B (enhanced):**
- `data/silver/*_verified_by_gold_tara_additions_*.csv`
- Script: `data/scripts/build_goldb_reference.py`
