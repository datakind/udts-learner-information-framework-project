# Experiment 2: Transform Expression Generation

## Purpose

Given a field mapping that requires transformation (from exp1's Gold-B), generate a valid JSONata expression that performs the transformation.

**Example:**
- Input: `country` → `Person.Contact.Address.countryCode`
- Transform needed: "Convert country name to ISO 2-character code"
- Output: `country ? $countryToISO(country) : null`

---

## File Structure

```
experiments/exp2/
├── DESIGN.md                    # Experiment design document
├── README.md                    # This file
├── functions/
│   ├── custom_functions.js     # JavaScript implementations for LIF pipeline
│   └── manifest.json           # Function descriptions (injected into prompts)
├── prompts/
│   ├── system_v1.1.md          # System prompt with {custom_functions} placeholder
│   └── user_v1.1.md            # User prompt template
├── code/
│   ├── __init__.py
│   ├── config.py               # Paths, models, prompt loading, allowed functions
│   ├── data_loader.py          # Load transforms from Gold-B
│   ├── generator.py            # LLM JSONata generation
│   ├── validator.py            # Syntax + function hallucination validation
│   ├── evaluator.py            # Compute metrics
│   ├── tracker.py              # SQLite + JSON persistence
│   └── run_experiment.py       # CLI entry point
└── outputs/
    ├── experiment.db           # SQLite database
    └── runs/                   # JSON files per run
```

---

## Data Flow

```
┌─────────────────────────────────────────────────────────────────┐
│  1. LOAD DATA                                                    │
│     data_loader.py                                               │
│     ↓                                                            │
│     Gold-B JSON files (data/reference/*_goldb_eval.json)         │
│     → Filter where requires_transform=true                       │
│     → 12 PDP + 44 CDTL = 56 transforms                          │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│  2. LOAD PROMPTS                                                 │
│     config.py                                                    │
│     ↓                                                            │
│     prompts/system_v1.1.md + functions/manifest.json             │
│     → Inject custom function list into system prompt             │
│     → Load user prompt template                                  │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│  3. GENERATE                                                     │
│     generator.py                                                 │
│     ↓                                                            │
│     For each transform:                                          │
│       → Build prompt from template                               │
│       → Call LLM via lib/ai.py                                   │
│       → Parse JSON response (handle ```json``` blocks)           │
│       → Return GeneratedExpression dataclass                     │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│  4. VALIDATE                                                     │
│     validator.py                                                 │
│     ↓                                                            │
│     → Syntax check: Parse with jsonata-python                    │
│     → Function check: Extract $functionName() calls              │
│       → Compare against ALLOWED_FUNCTIONS                        │
│       → Flag hallucinated functions                              │
│     → Set syntax_valid and functions_valid flags                 │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│  5. EVALUATE & SAVE                                              │
│     evaluator.py + tracker.py                                    │
│     ↓                                                            │
│     → Compute metrics (syntax_validity_rate, functions_validity_ │
│       rate, full_pass_rate)                                      │
│     → Save to SQLite (runs, metrics, predictions tables)         │
│     → Save to JSON (outputs/runs/<run_id>.json)                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Custom Functions

To prevent LLMs from generating huge lookup tables or hallucinating functions, we define a set of custom helper functions that would exist in a production LIF pipeline.

### Available Functions

| Function | Signature | Description |
|----------|-----------|-------------|
| `$countryToISO` | `$countryToISO(name)` | Country name to ISO 3166-1 alpha-2 code |
| `$normalizeDate` | `$normalizeDate(dateStr)` | Normalize date to ISO8601 (YYYY-MM-DD) |
| `$genderToText` | `$genderToText(code)` | Gender code (M/F/X/U) to full text |
| `$ethnicityToText` | `$ethnicityToText(code)` | Ethnicity code (H/N/U) to full text |
| `$deliveryMethodToText` | `$deliveryMethodToText(code)` | Delivery method code to full text |

### Files

- `functions/custom_functions.js` - JavaScript implementations
- `functions/manifest.json` - Descriptions for prompt injection

---

## Prompts

Prompts are stored as markdown files with placeholders.

### System Prompt (`prompts/system_v1.1.md`)

Lists:
- Built-in JSONata functions allowed
- Custom LIF functions available (injected from manifest.json)
- Rules: only use listed functions, no inventing

### User Prompt (`prompts/user_v1.1.md`)

Template with placeholders:
- `{source_field}`, `{source_description}`
- `{target_field}`, `{target_description}`
- `{transform_description}`

---

## Models

| ID | Model | Rationale |
|----|-------|-----------|
| L-03 | Claude Haiku 4.5 | Reliable for CDTL, cost-effective |
| L-06 | Claude Sonnet 4.5 | Strong transform detection in exp1 |
| L-08 | GPT-5.2 | Best overall accuracy in exp1 |

### Settings

- Temperature: 0.0
- Max tokens: 2000
- Prompt version: v1.1

---

## Validation

### Checks Performed

1. **Syntax validity** - Does the expression parse as valid JSONata?
2. **Functions validity** - Are all `$function()` calls in the allowed list?

### Hallucination Detection

```python
# Extract function calls from expression
pattern = r'\$([a-zA-Z_][a-zA-Z0-9_]*)\s*\('
# Check against ALLOWED_FUNCTIONS list in config.py
```

---

## Database Schema

```sql
-- Run metadata
CREATE TABLE runs (
    run_id TEXT PRIMARY KEY,
    model_id TEXT NOT NULL,
    schema TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    status TEXT DEFAULT 'running',
    prompt_version TEXT
);

-- Aggregated metrics per run
CREATE TABLE metrics (
    run_id TEXT PRIMARY KEY,
    total INTEGER,
    syntax_valid INTEGER,
    functions_valid INTEGER,
    execution_success INTEGER,
    output_correct INTEGER,
    syntax_validity_rate REAL,
    functions_validity_rate REAL,
    execution_success_rate REAL,
    output_correctness_rate REAL,
    full_pass_rate REAL,
    total_cost_usd REAL,
    cost_per_expression REAL
);

-- Individual predictions
CREATE TABLE predictions (
    id INTEGER PRIMARY KEY,
    run_id TEXT NOT NULL,
    source_field TEXT,
    target_field TEXT,
    jsonata_expression TEXT,
    explanation TEXT,
    confidence INTEGER,
    syntax_valid INTEGER,
    functions_valid INTEGER,
    execution_success INTEGER,
    output_correct INTEGER,
    validation_error TEXT,
    cost_usd REAL
);
```

---

## CLI Commands

```bash
# Run experiment
uv run python -m experiments.exp2.code.run_experiment --model L-03 --schema pdp

# Test on limited transforms
uv run python -m experiments.exp2.code.run_experiment --model L-03 --schema pdp --limit 1

# Run all schemas
uv run python -m experiments.exp2.code.run_experiment --model L-06 --schema all

# List runs
uv run python -m experiments.exp2.code.run_experiment --list

# Show run details
uv run python -m experiments.exp2.code.run_experiment --run-id <run_id>

# Delete a run
uv run python -m experiments.exp2.code.run_experiment --delete <run_id>
```

---

## Metrics

| Metric | Definition |
|--------|------------|
| syntax_validity_rate | % expressions that parse as valid JSONata |
| functions_validity_rate | % with no hallucinated functions (of syntax-valid) |
| full_pass_rate | % that pass both syntax and functions checks |
| execution_success_rate | % that run without error (future) |
| output_correctness_rate | % with correct output (future) |

---

## Dependencies

- `jsonata-python` - Pure Python JSONata parser for syntax validation
- `lib/ai.py` - Shared LLM wrapper with Langfuse tracing
