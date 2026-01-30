# Batch Mapping: All Fields in One API Call

**Model IDs:** L-01 through L-08 with `--batch` flag
**Type:** Cloud LLMs via API (batch mode)
**Implementation:** `experiments/exp1/code/llm_mapper.py` (`BatchLLMMapper` class)

## Overview

Batch mapping sends ALL source fields to the LLM in a single API call, instead of the standard field-by-field approach. This dramatically reduces cost by eliminating repeated system prompt overhead.

### Standard vs Batch Comparison

| Aspect | Standard (field-by-field) | Batch (all at once) |
|--------|---------------------------|---------------------|
| API calls | N (one per field) | 1 |
| System prompt | Repeated N times | Sent once |
| Output per field | Full reasoning, confidence | Simplified (type + transform only) |
| Context | Single field focus | Sees all fields together |

## Prompt Template (v1.0-batch)

### System Prompt

```
You are a data schema mapping expert. Map source fields to target schema fields with precision.
```

### User Prompt

```
Map ALL source fields to the target schema in a single response.

SOURCE SCHEMA: {source_schema_name}
TARGET SCHEMA: Learner Information Framework (LIF)

TARGET SCHEMA FIELDS:
{target_field_list}

SOURCE FIELDS TO MAP ({field_count} fields):
{all_source_fields}

For EACH source field, identify the best matching target field(s).

Respond with JSON containing all {field_count} mappings:
{
  "mappings": [
    {"source": "<field_name>", "target": "<LIF.Path.field>", "type": "<CLEAN_MATCH|SPLIT|NO_MATCH>", "transform": <true|false>},
    ...
  ]
}

Rules:
- target: Use exact field name from TARGET SCHEMA FIELDS, or "NO_MATCH"
- For SPLIT mappings: target should be an array ["field1", "field2"]
- type: CLEAN_MATCH (1:1), SPLIT (1:many), NO_MATCH (no valid target)
- transform: true if data transformation needed
- Include ALL {field_count} source fields in output
- Output ONLY valid JSON
```

## Output Format

Simplified JSON array - no reasoning or confidence scores:

```json
{
  "mappings": [
    {"source": "student_id", "target": "Person.Identifier.identifier", "type": "CLEAN_MATCH", "transform": false},
    {"source": "enrollment_date", "target": "Enrollment.entryDate", "type": "CLEAN_MATCH", "transform": true},
    {"source": "full_name", "target": ["Person.Name.firstName", "Person.Name.lastName"], "type": "SPLIT", "transform": false},
    {"source": "custom_field", "target": "NO_MATCH", "type": "NO_MATCH", "transform": false}
  ]
}
```

### Fields Collected

| Field | Type | Description |
|-------|------|-------------|
| `source` | string | Source field name |
| `target` | string or array | Target field(s) or "NO_MATCH" |
| `type` | enum | CLEAN_MATCH, SPLIT, or NO_MATCH |
| `transform` | bool | Whether transformation is needed |

**Not collected in batch mode:**
- `confidence` (1-5 score)
- `reasoning` (explanation text)
- `transform_description` (transformation details)

## Configuration

```python
BATCH_PROMPT_VERSION = "v1.0-batch"
BATCH_MAX_TOKENS = 16000  # ~113 tokens per field for 141 fields
```

## Usage

```bash
# Run batch experiment
uv run python -m experiments.exp1.code.run_experiment --llm L-03 --batch --schema pdp

# List batch runs
uv run python -m experiments.exp1.code.run_experiment --list --variant batch

# Compare batch runs
uv run python -m experiments.exp1.code.run_experiment --compare --variant batch

# Evaluate against silver reference
uv run python -m experiments.exp1.code.run_experiment --evaluate --reference silver --run-id L-03_batch_pdp_...
```

### Python API

```python
from experiments.exp1.code.llm_mapper import BatchLLMMapper
from experiments.exp1.code.data_loader import load_source_schema, load_lif_fields

# Load data
sources = load_source_schema('pdp')
lif_fields = load_lif_fields()

# Create batch mapper
mapper = BatchLLMMapper("L-03", source_schema_name="PDP")
mapper.index_targets(lif_fields)

# Single API call for all fields
result = mapper.predict_all(sources)

print(f"Predictions: {len(result.predictions)}")
print(f"Total cost: ${result.total_cost_usd:.4f}")
print(f"Errors: {result.errors}")
```

## When to Use Batch Mode

**Use batch when:**
- Cost is a primary concern
- You don't need per-field reasoning
- Prototyping or iterating quickly

**Use standard when:**
- You need detailed reasoning for each field
- Debugging specific mapping decisions
- Per-field confidence scores are important

## Implementation Details

### Cost Distribution

Total API cost is distributed evenly across predictions for per-field cost tracking:

```python
cost_per_field = total_cost / len(sources)
```

### Error Handling

| Error Type | Treatment |
|------------|-----------|
| JSON parse failure | All fields marked PARSE_ERROR |
| Missing fields in output | Added as NO_MATCH with parse_error flag |
| Invalid mapping type | Defaulted to NO_MATCH |
| API error | All fields marked API_ERROR |

### Database Schema

Batch runs are tracked with `variant='batch'` in the runs table:

```sql
SELECT * FROM runs WHERE variant = 'batch';
```

Run IDs follow the pattern: `L-03_batch_pdp_20260121-225948`

## Comparison to Standard Approach

See `L-01_to_L-08_LLM_Mapper.md` for the standard field-by-field approach.

For experiment results and analysis, see `BATCH_EXPERIMENT_REPORT.md` in the outputs directory.
