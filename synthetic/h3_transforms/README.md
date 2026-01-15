# H3 Transform Labels (Synthetic)

Synthetic dataset for testing **H3: Transform detection needs reasoning**.

## Purpose

The gold dataset contains field mappings but no ground truth for whether each mapping requires data transformation. This synthetic dataset uses Claude Opus to generate transform labels, creating a silver standard for evaluating other models' transform detection capabilities.

## Generation

```bash
# Dry run (see what will be processed without API calls)
python synthetic/h3_transforms/generate.py --dry-run

# Generate labels for all 31 mappings
python synthetic/h3_transforms/generate.py

# Generate labels for first N mappings (testing)
python synthetic/h3_transforms/generate.py --limit 5
```

## Output Format

`transform_labels.json`:

```json
{
  "description": "Synthetic transform labels for H3 hypothesis testing",
  "generated_by": "claude-opus-4-5-20251101",
  "generated_at": "2026-01-14T...",
  "total_mappings": 31,
  "summary": {
    "requires_transform": 8,
    "no_transform": 23,
    "total_cost_usd": 0.15
  },
  "labels": [
    {
      "source_field": "date_of_birth",
      "target_path": "Person.Birth.birthDate",
      "requires_transform": true,
      "confidence": 5,
      "transform_type": "format",
      "reasoning": "PDP uses YYYYMMDD format while LIF expects ISO 8601...",
      "transform_example": "20010115 → 2001-01-15"
    }
  ]
}
```

## Transform Types

| Type | Description | Example |
|------|-------------|---------|
| `format` | Date/time format conversion | YYYYMMDD → ISO 8601 |
| `enumeration` | Code/value mapping | "M" → "Male" |
| `type` | Data type conversion | "123" → 123 |
| `parsing` | String parsing/splitting | "John Doe" → ["John", "Doe"] |
| `encoding` | Character encoding | UTF-8 normalization |
| `null_handling` | Empty value handling | "" → null |
| `none` | No transformation needed | Direct copy |

## Validation

After generation, 30% of labels should be human-verified:

1. Sort by `confidence` (ascending) to prioritize uncertain cases
2. Review ~10 labels for accuracy
3. Document disagreements in `validation_notes.md`

## Cost Estimate

- ~500 tokens per mapping (prompt + response)
- 31 mappings × $0.005/mapping ≈ $0.15 total
