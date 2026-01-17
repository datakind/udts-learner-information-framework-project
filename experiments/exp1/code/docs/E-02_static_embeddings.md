# E-02: Static Embeddings (model2vec)

**Model ID:** E-02
**Type:** Tier 1 (Embedding/NLP - Free, Local)
**Library:** [model2vec](https://github.com/MinishLab/model2vec)
**Model:** `minishlab/potion-retrieval-32M` (32.3M parameters, 512 dimensions, retrieval-optimized)

## Overview

Static embeddings provide a step up from fuzzy string matching by representing text as dense vectors that capture some semantic meaning. Unlike contextual embeddings, static embeddings assign the same vector to a word regardless of context.

Model2Vec distills sentence transformer models into small, fast static embedding models - reducing size by up to 50x and improving speed by up to 500x with minimal quality loss.

We use `potion-retrieval-32M` instead of `potion-base-32M` because it's specifically fine-tuned for retrieval tasks (finding similar items), which better matches our schema mapping use case.

## Algorithm

### Embedding Generation

1. Concatenate field name and description: `"field_name: description"`
2. Encode text using the static embedding model
3. Result: 512-dimensional dense vector (pre-normalized to unit length)

### Similarity Computation

Model2vec embeddings are **pre-normalized** (unit vectors), so cosine similarity simplifies to a dot product:

```python
# Embeddings have norm=1, so dot product = cosine similarity
similarities = np.dot(target_embeddings, source_emb)
```

### Prediction

1. Compute similarity between source embedding and all target embeddings
2. Sort by similarity (descending)
3. Return top-k candidates
4. Apply threshold to determine if best match is accepted

## Text Format

Source and target fields are converted to text using:

```python
def _field_to_text(name: str, description: str) -> str:
    return f"{name}: {description}"
```

Example:
- Input: `student_id`, `"A unique ID number assigned to each student"`
- Output: `"student_id: A unique ID number assigned to each student"`

## Available Models

Model2Vec offers several pre-trained models:

| Model | Parameters | Dimensions | Notes |
|-------|------------|------------|-------|
| `potion-retrieval-32M` | 32.3M | 512 | **Used** - retrieval-optimized |
| `potion-base-32M` | 32.3M | 512 | General-purpose top performer |
| `potion-base-8M` | 7.5M | 256 | Resource-constrained deployments |
| `potion-base-4M` | 3.7M | 256 | Minimal footprint |
| `potion-base-2M` | 1.8M | 256 | Smallest available |

We use `potion-retrieval-32M` for this experiment because it's optimized for retrieval tasks, which aligns with our goal of finding the most similar target field for each source field.

## Model Characteristics

| Property | Value |
|----------|-------|
| Parameters | 32.3 million |
| Embedding Dimension | 512 |
| Output | Pre-normalized (unit vectors) |
| Context | None (static) |
| Speed | Very fast (CPU) |
| Memory | ~130MB |

## Strengths

- **Fast inference**: No neural network forward pass, just lookup and averaging
- **Low memory**: Small model size
- **Pre-normalized**: Cosine similarity = simple dot product
- **Some semantic capture**: Words with similar meanings have similar vectors
- **CPU-friendly**: No GPU required

## Limitations

- **No context**: Same word always gets same embedding regardless of usage
- **Limited vocabulary**: Out-of-vocabulary words use fallback
- **No subword handling**: Compound words may not embed well
- **Distilled quality**: Trade-off between speed and accuracy

## Expected Performance

Static embeddings should:
- Outperform fuzzy matching on semantic relationships
- Handle synonyms better (e.g., "student" ≈ "person")
- Still struggle with domain-specific mappings
- Be beaten by larger sentence transformer models

## Usage

```python
from experiments.exp1.code.embeddings import StaticEmbeddingMapper
from experiments.exp1.code.data_loader import load_source_schema, load_lif_fields

# Load data
sources = load_source_schema('pdp')
targets = load_lif_fields()

# Create mapper (loads model on init)
mapper = StaticEmbeddingMapper()  # Uses potion-retrieval-32M by default

# Index targets (computes all target embeddings once)
mapper.index_targets(targets)

# Predict
pred = mapper.predict(sources[0], threshold=0.7, top_k=5)
print(f"Best match: {pred.predicted_target} ({pred.similarity_score:.3f})")
```

## Configuration

Thresholds tested: `[0.5, 0.6, 0.7, 0.8, 0.9]`

The experiment reports results at each threshold and identifies the best by F0.5 score.

## Implementation

See `experiments/exp1/code/embeddings.py`:
- Lines 268-312: `StaticEmbeddingMapper` class

Key methods:
- `__init__`: Loads model from HuggingFace Hub
- `index_targets`: Pre-computes all target embeddings
- `predict`: Computes source embedding and finds nearest neighbors via dot product

## References

- [model2vec GitHub](https://github.com/MinishLab/model2vec)
- [model2vec on PyPI](https://pypi.org/project/model2vec/)
- [potion-retrieval-32M on HuggingFace](https://huggingface.co/minishlab/potion-retrieval-32M)
- [HuggingFace Models](https://huggingface.co/minishlab)
