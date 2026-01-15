# Silver Dataset Generation

## Purpose

Generate AI-classified type mappings and transform flags for all 141 PDP fields using Claude Opus 4.5. This silver dataset serves as ground truth for Tier 2 evaluation metrics (type classification, transform detection) in Sprint 1.

## Directory Structure

```
synthetic/silver/
├── PLAN.md              # This file
├── code/
│   ├── __init__.py
│   ├── config.py        # Paths, API settings, model config
│   ├── generator.py     # Core generation logic with retry
│   └── run.py           # CLI entry point
└── prompts/
    ├── system_v1.0.txt  # System prompt (LIF schema - cached)
    └── user_v1.0.txt    # User prompt template (per-field)
```

## Output

```
data/silver/
├── silver_dataset.json      # Full dataset (141 entries)
├── silver_dataset.csv       # CSV for human review
└── generation_log.json      # Run metadata, costs, errors
```

## Prompt Architecture (Cache-Optimized)

To leverage Anthropic's prompt caching, we split the prompt:

### System Message (Cached)
- Role definition
- Full LIF schema (521 fields) - this is the large, static content
- Output format specification
- Validation rules

### User Message (Per-Field)
- Source field name
- Source field description
- Task instruction

This ensures the ~521 field LIF schema is cached after the first request, reducing costs by ~90% on subsequent calls.

## Silver Dataset Schema

```json
{
  "source_field": "enrollment_date",
  "source_description": "Date student enrolled in the institution",
  "mapping_type": "CLEAN_MATCH",
  "target_fields": ["LearnerRecord.enrollmentDate"],
  "requires_transform": true,
  "transform_description": "Date format conversion from MM/DD/YYYY to ISO 8601",
  "confidence": 4,
  "reasoning": "Direct semantic match for enrollment date concept",
  "model": "claude-opus-4-5-20251101",
  "timestamp": "2026-01-14T10:30:00Z",
  "input_tokens": 1247,
  "output_tokens": 312,
  "cached_tokens": 8500,
  "latency_ms": 2341,
  "verified": false,
  "verification_agrees": null
}
```

## Generation Log Schema

```json
{
  "run_id": "silver-2026-01-14-001",
  "model": "claude-opus-4-5-20251101",
  "prompt_version": "v1.0",
  "started_at": "2026-01-14T10:00:00Z",
  "completed_at": "2026-01-14T10:45:00Z",
  "total_fields": 141,
  "successful": 140,
  "failed": 1,
  "retried": 3,
  "total_input_tokens": 175000,
  "total_output_tokens": 44000,
  "total_cached_tokens": 1190000,
  "total_cost_usd": 1.83,
  "errors": [
    {
      "field": "some_field",
      "error": "JSON parse failed",
      "raw_response": "..."
    }
  ]
}
```

## Implementation Details

### config.py
- Load API key from environment (`ANTHROPIC_API_KEY`)
- Model: `claude-opus-4-5-20251101`
- Temperature: 0.0
- Max tokens: 500
- Paths to schemas, prompts, outputs

### generator.py
- `load_schemas()` - Load PDP and LIF from `/data/processed/`
- `build_system_prompt()` - Construct system message with LIF schema
- `build_user_prompt(field)` - Construct per-field user message
- `generate_mapping(field)` - Single field generation with retry
- `validate_response(response)` - JSON + schema validation
- `run_generation()` - Orchestrate full dataset generation

### Retry Logic
- Max retries: 3
- Backoff: exponential (1s, 2s, 4s)
- Retry on:
  - API rate limits (429)
  - Server errors (5xx)
  - JSON parse failures
  - Timeout errors
- Fail permanently on:
  - Invalid API key (401)
  - Max retries exceeded

### run.py
- CLI entry point
- Args: `--dry-run`, `--limit N`, `--resume`
- Progress bar with cost tracking
- Graceful shutdown (save progress on Ctrl+C)

## Validation Rules

1. **JSON Parse:** Response must be valid JSON
2. **Required Fields:** All schema fields present
3. **Type Validation:** `mapping_type` in {CLEAN_MATCH, SPLIT, MERGE, NO_MATCH}
4. **Target Validation:** All `target_fields` must exist in LIF schema
5. **Consistency:** If `mapping_type` is NO_MATCH, `target_fields` must be "NO_MATCH"

## Cost Estimate

| Component | Tokens | Cost |
|-----------|--------|------|
| System prompt (LIF schema) | ~8,500 | Cached after first call |
| User prompt per field | ~200 | $0.001 per field |
| Output per field | ~300 | $0.0075 per field |
| **Total (141 fields)** | | **~$1.50-2.00** |

With caching, the LIF schema is only charged once at full price (~$0.04), then at 1/10th price for remaining 140 fields.

## Run Order

1. Verify schemas exist in `/data/processed/`
2. Create `/data/silver/` directory
3. Run `python -m synthetic.silver.code.run --dry-run` to validate setup
4. Run `python -m synthetic.silver.code.run` for full generation
5. Review `generation_log.json` for errors
6. Spot-check `silver_dataset.csv` for sanity

## Dependencies

```
anthropic>=0.40.0
pandas
tqdm
tenacity  # for retry logic
```
