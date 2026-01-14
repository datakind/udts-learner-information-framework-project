# Reference Data Notes

**Generated:** 2026-01-14

## Summary

| Schema | Source Fields | Verified Mappings | Unique Fields | Coverage | CLEAN_MATCH | SPLIT |
|--------|---------------|-------------------|---------------|----------|-------------|-------|
| PDP    | 141           | 31 rows           | 29            | 20.6%    | 28          | 1     |
| CDTL   | 139           | 66 rows           | 64            | 46.0%    | 62          | 2     |
| LIF    | 521 (target)  | -                 | -             | -        | -           | -     |

## Why Row Count ≠ Unique Field Count

The gold CSV files have `DeemedMatch=Yes` rows, but some source fields map to multiple LIF targets (SPLIT mappings):

### PDP
- **31 rows** with DeemedMatch=Yes
- **29 unique** PDP fields
- **1 SPLIT:** `credential_engine_identifier` → 3 LIF targets:
  - `Credential.identifier`
  - `Credential.Requirements.identifier`
  - `Course.identifier`

### CDTL
- **66 rows** with DeemedMatch=Yes
- **64 unique** CDTL fields
- **2 SPLITs** (fields mapping to multiple LIF targets)

## File Descriptions

| File | Purpose |
|------|---------|
| `pdp_gold_eval.json` | 29 verified PDP→LIF mappings for experiment evaluation |
| `pdp_to_lif_reference.json` | Full PDP reference (all 141 fields with status) |
| `cdtl_gold_eval.json` | 64 verified CDTL→LIF mappings for experiment evaluation |
| `cdtl_to_lif_reference.json` | Full CDTL reference (all 139 fields with status) |
| `lif_fields.json` | All 521 valid LIF target fields (for hallucination detection) |

## Field Status Types

In the `*_to_lif_reference.json` files, each source field has a status:

| Status | Meaning |
|--------|---------|
| `VERIFIED` | Has DeemedMatch=Yes in gold data - confirmed correct mapping |
| `NO_DATA` | No mapping attempted or recorded in gold data |

## Mapping Types

| Type | Meaning |
|------|---------|
| `CLEAN_MATCH` | 1 source field → 1 LIF target |
| `SPLIT` | 1 source field → multiple LIF targets |
| `UNKNOWN` | Status is NO_DATA, mapping type undetermined |

## Usage in Experiments

For evaluation, use the `*_gold_eval.json` files which contain only verified mappings:

```python
import json

# Load evaluation reference
with open('data/reference/pdp_gold_eval.json') as f:
    gold = json.load(f)

# Check a prediction
for mapping in gold['mappings']:
    source = mapping['source']           # e.g., "student_id"
    targets = mapping['targets']         # e.g., ["Person.Identifier.identifier"]
    mapping_type = mapping['mapping_type']  # "CLEAN_MATCH" or "SPLIT"
```

For hallucination detection, use `lif_fields.json`:

```python
with open('data/reference/lif_fields.json') as f:
    lif = json.load(f)

valid_targets = set(lif['fields'])  # 521 valid LIF field keys

# Check if prediction is valid
if predicted_target not in valid_targets:
    # Hallucination - model invented a field that doesn't exist
```

## Data Source

Generated from:
- `data/schemas/pdp_schema_20260108.csv`
- `data/schemas/cdtl_schema_20260108.csv`
- `data/schemas/reduced_lif_schema_20260108.csv`
- `data/gold/pdp_to_lif_mapping_20260109_w_manual_check.csv`
- `data/gold/cdtl_to_lif_mapping_20260109_w_manual_check.csv`

Script: `data/scripts/build_reference.py`
