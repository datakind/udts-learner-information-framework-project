# E-03 & E-04: Sentence Transformers

**Model IDs:** E-03, E-04
**Type:** Tier 1 (Embedding/NLP - Free, Local)
**Library:** [sentence-transformers](https://www.sbert.net/)

## Overview

Sentence transformers are neural network models specifically trained to produce meaningful sentence embeddings. Unlike static embeddings, they consider the full context of the input text, producing different embeddings for the same words in different contexts.

We test two models representing different points on the speed-accuracy trade-off.

## Models

### E-03: all-MiniLM-L6-v2

| Property | Value |
|----------|-------|
| Parameters | 22 million |
| Embedding Dimension | 384 |
| Layers | 6 |
| Speed | Fast |
| Quality | Good general-purpose |

A lightweight model optimized for speed while maintaining good semantic quality. Suitable for most use cases where latency matters.

### E-04: bge-large-en-v1.5

| Property | Value |
|----------|-------|
| Parameters | 335 million |
| Embedding Dimension | 1024 |
| Layers | 24 |
| Speed | Slower |
| Quality | State-of-the-art |

A larger model from the BGE (BAAI General Embedding) family, achieving state-of-the-art results on many embedding benchmarks. Best choice when accuracy is more important than speed.

**⚠️ BGE Requires Special Handling:**

BGE models differ from standard sentence transformers in important ways:

1. **Query Instruction Prefix**: Queries (source fields) must be prefixed with:
   ```
   "Represent this sentence for searching relevant passages: "
   ```
   Documents (target fields) have NO prefix.

2. **Normalized Embeddings**: Must use `normalize_embeddings=True` for proper cosine similarity.

3. **Compressed Score Range**: Due to contrastive training with temperature=0.01, similarity scores are compressed into **[0.6, 1.0]** instead of the typical [0.0, 1.0]. This means:
   - Standard threshold 0.7 is meaningless for BGE (everything exceeds it)
   - BGE needs thresholds in 0.78-0.85 range
   - Scores are NOT comparable across models

See: https://huggingface.co/BAAI/bge-large-en-v1.5

## Algorithm

### Embedding Generation

1. Concatenate field name and description: `"field_name: description"`
2. Tokenize and encode through transformer model
3. Pool token embeddings (typically mean pooling)
4. Result: Dense vector (384-dim or 1024-dim)

### Similarity Computation

Compare embeddings using cosine similarity:

```python
similarities = np.dot(target_embeddings, source_emb) / (
    np.linalg.norm(target_embeddings, axis=1) * np.linalg.norm(source_emb)
)
```

### Prediction

1. Pre-compute all target embeddings (done once during indexing)
2. For each source field:
   - Compute source embedding
   - Calculate cosine similarity with all targets
   - Sort by similarity (descending)
   - Return top-k candidates
   - Apply threshold for final prediction

## Text Format

Same as static embeddings:

```python
def _field_to_text(name: str, description: str) -> str:
    return f"{name}: {description}"
```

## Strengths

- **Contextual understanding**: Considers full sentence context
- **Semantic similarity**: Captures meaning beyond surface text
- **Pre-trained on diverse data**: Good generalization
- **No fine-tuning required**: Works well out of the box

## Limitations

- **Slower than static embeddings**: Requires full model inference
- **Higher memory usage**: Especially for bge-large
- **May need GPU for large batches**: Though CPU inference is possible
- **No domain-specific training**: Generic models may miss education-specific nuances

## Comparison

| Aspect | E-03 (MiniLM) | E-04 (BGE-Large) |
|--------|---------------|------------------|
| Speed | ~100 fields/sec (CPU) | ~20 fields/sec (CPU) |
| Memory | ~100MB | ~1.3GB |
| Embedding Size | 384 | 1024 |
| Score Range | 0.0 - 1.0 | 0.6 - 1.0 (compressed) |
| Optimal Thresholds | 0.6 - 0.8 | 0.78 - 0.85 |
| Query Prefix | Not needed | Required |
| Implementation | `SentenceTransformerMapper` | `BGEEmbeddingMapper` |

## Expected Performance

Sentence transformers should:
- Significantly outperform fuzzy matching and static embeddings
- Handle synonyms and paraphrasing well
- Capture semantic relationships (e.g., "delivery method" ≈ "instructional delivery")
- E-04 should outperform E-03, validating model size impact
- May approach Tier 2 (small LLM) performance on simpler mappings

## Usage

```python
from experiments.exp1.code.embeddings import (
    SentenceTransformerMapper,
    BGEEmbeddingMapper
)
from experiments.exp1.code.data_loader import load_source_schema, load_lif_fields

# Load data
sources = load_source_schema('pdp')
targets = load_lif_fields()

# E-03: MiniLM (standard sentence transformer)
mapper_e03 = SentenceTransformerMapper(model_name="all-MiniLM-L6-v2")
mapper_e03.index_targets(targets)
pred = mapper_e03.predict(sources[0], threshold=0.7, top_k=5)

# E-04: BGE-Large (requires special mapper)
mapper_e04 = BGEEmbeddingMapper(model_name="BAAI/bge-large-en-v1.5")
mapper_e04.index_targets(targets)
pred = mapper_e04.predict(sources[0], threshold=0.80, top_k=5)  # Higher threshold for BGE!

print(f"Best match: {pred.predicted_target} ({pred.similarity_score:.3f})")
```

**Important:** Do NOT use `SentenceTransformerMapper` with BGE models—it will produce poor results because it doesn't add the query instruction prefix.

## Configuration

Thresholds tested differ by model:
- E-03 (MiniLM): `[0.5, 0.6, 0.7, 0.8, 0.9, 0.95]`
- E-04 (BGE): `[0.70, 0.75, 0.78, 0.80, 0.82, 0.85]`

The experiment reports results at each threshold and identifies the best by F0.5 score.

## Implementation

See `experiments/exp1/code/embeddings.py`:
- `SentenceTransformerMapper` class: Standard sentence transformers (E-03)
- `BGEEmbeddingMapper` class: BGE models with query prefix (E-04)

Key differences in `BGEEmbeddingMapper`:
- `QUERY_INSTRUCTION` constant with prefix string
- `index_targets()`: Uses `normalize_embeddings=True`, NO prefix
- `predict()`: Adds instruction prefix to source text, uses `normalize_embeddings=True`

## Model Download

Models are automatically downloaded from HuggingFace Hub on first use:
- E-03: `sentence-transformers/all-MiniLM-L6-v2`
- E-04: `BAAI/bge-large-en-v1.5`

Cached locally after first download.
