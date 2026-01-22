# Silver Dataset Generation

Generates AI-classified schema mappings from source schemas (PDP, CDTL) to the Learner Information Framework (LIF).

## Quick Start

```bash
# Dry run to validate setup
uv run python -m synthetic.silver.code.run --source pdp --dry-run

# Generate silver dataset for PDP (141 fields)
uv run python -m synthetic.silver.code.run --source pdp

# Generate silver dataset for CDTL (139 fields)
uv run python -m synthetic.silver.code.run --source cdtl

# Limit fields (for testing)
uv run python -m synthetic.silver.code.run --source pdp --limit 10

# Force restart (ignore existing progress)
uv run python -m synthetic.silver.code.run --source pdp --force
```

Resume is automatic - if interrupted, just run again without `--force` to continue.

## Output Files

Generated files are saved to `/data/silver/`:

| File | Description |
|------|-------------|
| `pdp_silver.json` | Full PDP silver dataset (141 mappings) |
| `pdp_silver.csv` | Same data in CSV for human review |
| `pdp_silver_log.json` | Run metadata, costs, errors |
| `cdtl_silver.json` | Full CDTL silver dataset (136 mappings) |
| `cdtl_silver.csv` | Same data in CSV for human review |
| `cdtl_silver_log.json` | Run metadata, costs, errors |

## Generation Results

| Source | Success | Failed | Cost | vs Gold |
|--------|---------|--------|------|---------|
| PDP | 141/141 | 0 | $2.44 | 79% exact match |
| CDTL | 136/139 | 3 | $2.39 | - |
| **Total** | **277/280** | **3** | **$4.83** | |

## Silver Dataset Schema

Each mapping entry (JSON) contains:

```json
{
  "source_field": "enrollment_date",
  "source_description": "Date student enrolled...",
  "source_full_path": "AssessmentProfile.enrollment_date",
  "source_schema": "AssessmentProfile",
  "mapping_type": "CLEAN_MATCH",
  "target_fields": ["Person.Enrollment.enrollmentDate"],
  "requires_transform": true,
  "transform_description": "Date format conversion",
  "confidence": 4,
  "reasoning": "Direct semantic match for enrollment date",
  "model": "claude-opus-4-5-20251101",
  "input_tokens": 1247,
  "output_tokens": 312,
  "cached_tokens": 26349,
  "cost_usd": 0.015,
  "verified": false,
  "verification_agrees": null
}
```

### CSV Columns

The CSV files include additional columns for human verification:

| Column | Description |
|--------|-------------|
| `source_field` | Field name from source schema |
| `source_full_path` | Full path (e.g., `AssessmentProfile.name`) |
| `source_schema` | Entity/schema (e.g., `AssessmentProfile`) |
| `source_description` | Description from source schema |
| `mapping_type` | `CLEAN_MATCH`, `SPLIT`, `MERGE`, or `NO_MATCH` |
| `target_fields` | LIF field(s), pipe-separated if multiple |
| `target_schema` | LIF schema(s) for target fields |
| `target_description` | LIF description(s) for target fields |
| `requires_transform` | Whether data transformation is needed |
| `transform_description` | Description of required transform |
| `confidence` | Model confidence (1-5) |
| `reasoning` | Model's reasoning for low-confidence matches |
| `verified` | Human verification status |

## Mapping Types

| Type | Description |
|------|-------------|
| `CLEAN_MATCH` | Direct 1:1 correspondence to single LIF field |
| `SPLIT` | One source field maps to multiple LIF fields |
| `MERGE` | Source field contributes to a composite LIF field |
| `NO_MATCH` | No corresponding LIF field exists |

## Architecture

### Prompt Caching

Uses Anthropic's prompt caching to reduce costs:
- **System prompt**: Contains full LIF schema (521 fields with schema context, ~128K chars) - cached
- **User prompt**: Source field with full path, schema, and description - not cached

The first call warms the cache, subsequent calls read from cache (10x cheaper).

### Incremental Saving

Results are saved after each successful mapping, so progress is never lost:
- Interrupt with Ctrl+C anytime
- Run again to resume from where you left off
- Use `--force` to start fresh

### Parallel Processing

- First field processed sequentially to warm cache
- Remaining fields processed in parallel (5 workers)
- Thread-safe progress tracking and result collection

### Tracing

All generations are logged to Langfuse with:
- Name: `{source}-silver-mapping` (e.g., `pdp-silver-mapping`)
- Tags: `["silver", "schema-mapping", "{source}"]`
- Session ID: Run ID for grouping
- Metadata: source field, attempt number, costs

## Directory Structure

```
synthetic/silver/
├── README.md           # This file
├── PLAN.md             # Original design document
├── code/
│   ├── __init__.py
│   ├── config.py       # Paths, model settings, source schemas
│   ├── generator.py    # Core generation logic with retry
│   └── run.py          # CLI entry point
└── prompts/
    ├── system_v1.0.txt # System prompt template (LIF schema)
    └── user_v1.0.txt   # User prompt template (per-field)
```

## Dependencies

Uses `lib/ai.py` for:
- Native Anthropic client (required for `cache_control`)
- Langfuse tracing
- Cost calculation

Required environment variables:
- `ANTHROPIC_API_KEY`
- `LANGFUSE_SECRET_KEY`, `LANGFUSE_PUBLIC_KEY` (optional, for tracing)
