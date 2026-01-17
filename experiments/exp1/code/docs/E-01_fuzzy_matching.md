# E-01: Enhanced Fuzzy String Matching

**Model ID:** E-01
**Type:** Tier 1 (Embedding/NLP - Free, Local)
**Library:** [RapidFuzz](https://github.com/maxbachmann/RapidFuzz)

## Overview

Fuzzy string matching serves as the baseline approach for schema mapping. It compares source and target field names/descriptions using string similarity algorithms without any semantic understanding.

This implementation goes beyond naive fuzzy matching with several enhancements designed to maximize performance within the constraints of string-based comparison.

## Algorithm

### Multi-Algorithm Ensemble

Rather than using a single fuzzy algorithm, we compute scores using six RapidFuzz algorithms and take the best:

| Algorithm | Strength |
|-----------|----------|
| `ratio` | Simple Levenshtein distance ratio |
| `partial_ratio` | Best substring match (handles fields within descriptions) |
| `token_sort_ratio` | Order-independent word matching |
| `token_set_ratio` | Set-based matching (handles repetition) |
| `WRatio` | Weighted combination of above |
| `jaro_winkler` | Rewards matching prefixes (good for field names like `firstName`) |

```python
def _multi_algo_fuzzy_score(s1: str, s2: str) -> float:
    scores = [
        fuzz.ratio(s1, s2),
        fuzz.partial_ratio(s1, s2),
        fuzz.token_sort_ratio(s1, s2),
        fuzz.token_set_ratio(s1, s2),
        fuzz.WRatio(s1, s2),
        JaroWinkler.similarity(s1, s2) * 100,
    ]
    return max(scores) / 100.0
```

### Text Preprocessing

Before comparison, text is normalized to improve matching:

1. **CamelCase splitting**: `birthDate` → `birth Date`
2. **Underscore/dot replacement**: `student_id` → `student id`
3. **Lowercase conversion**
4. **Abbreviation expansion**: Domain-specific abbreviations are expanded

```python
ABBREVIATIONS = {
    "id": "identifier",
    "num": "number",
    "desc": "description",
    "addr": "address",
    "dob": "date of birth",
    # ... more in embeddings.py
}
```

### Component-Based Scoring

Instead of matching full concatenated strings, we match components separately with weighted combination:

| Component | Weight | Description |
|-----------|--------|-------------|
| Field Name | 70% | Source field name vs target field name (primary signal) |
| Description | 15% | Source description vs target description |
| Schema Context | 10% | Source name vs LIF schema hierarchy (e.g., "Person.Identifier") |
| Full Text | 5% | Full source text vs full target text (fallback) |

### LIF Hierarchy Parsing

Target fields in LIF have hierarchical keys like `Person.Identifier.identifier`. We extract:

- **Leaf field name**: Last component (e.g., `identifier`)
- **Schema context**: Parent components (e.g., `Person Identifier`)

This allows matching `student_id` to `identifier` while using `Person.Identifier` as context signal.

### Depth Penalty

Very deep paths (4+ levels) receive a small penalty to prefer simpler, more direct targets:

```python
path_depth = key.count(".")
if path_depth >= 3:
    depth_penalty = (path_depth - 2) * 0.01
    combined_score -= depth_penalty
```

## Scoring Formula

Final score for a source-target pair:

```
score = 0.70 * name_score
      + 0.15 * desc_score
      + 0.10 * ctx_score
      + 0.05 * full_score
      - depth_penalty (if path depth >= 3)
```

## Strengths

- **Zero cost**: No API calls or model loading
- **Fast**: Sub-millisecond per field comparison
- **Deterministic**: No randomness, fully reproducible
- **No dependencies on external services**

## Limitations

- **No semantic understanding**: Cannot infer that "student" relates to "person"
- **Sensitive to naming conventions**: Different naming styles may not match
- **Cannot detect transforms**: No reasoning about data transformations
- **Limited by string similarity**: Misses conceptual relationships

## Expected Performance

As a baseline, fuzzy matching is expected to:
- Achieve moderate precision on exact/near-exact field name matches
- Struggle with semantic mappings (e.g., `delivery_method` → `instructionalDelivery`)
- Have high recall on "no match" cases (conservatively predicts no match below threshold)

## Usage

```python
from experiments.exp1.code.embeddings import FuzzyMatcher
from experiments.exp1.code.data_loader import load_source_schema, load_lif_fields

# Load data
sources = load_source_schema('pdp')
targets = load_lif_fields()

# Create and index matcher
matcher = FuzzyMatcher()
matcher.index_targets(targets)

# Predict single field
pred = matcher.predict(sources[0], threshold=0.7, top_k=5)
print(f"Best match: {pred.predicted_target} ({pred.similarity_score:.3f})")

# Batch prediction
preds = matcher.predict_batch(sources, threshold=0.7)
```

## Configuration

Thresholds tested: `[0.5, 0.6, 0.7, 0.8, 0.9, 0.95]`

The experiment reports results at each threshold and identifies the best by F0.5 score. For fuzzy matching, optimal thresholds are typically 0.90-0.95—higher than embedding methods (0.7-0.8)—because fuzzy scores reflect literal character overlap rather than semantic similarity.

## Implementation

See `experiments/exp1/code/embeddings.py`:
- Lines 17-38: Constants (ABBREVIATIONS)
- Lines 41-110: Helper functions (_split_camel_case, _normalize_text, etc.)
- Lines 161-265: `FuzzyMatcher` class
