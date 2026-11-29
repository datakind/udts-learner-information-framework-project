"""
Tier 1: Embedding-based schema mapping methods.

Implements fuzzy matching, static embeddings, and sentence transformers.
"""

import re
import numpy as np
from dataclasses import dataclass
from rapidfuzz import fuzz
from rapidfuzz.distance import JaroWinkler
from sentence_transformers import SentenceTransformer
from model2vec import StaticModel

from .data_loader import SourceField, LIFField


# Domain-specific abbreviation expansions for schema field names
ABBREVIATIONS = {
    "id": "identifier",
    "num": "number",
    "desc": "description",
    "addr": "address",
    "dob": "date of birth",
    "qty": "quantity",
    "amt": "amount",
    "dept": "department",
    "org": "organization",
    "inst": "institution",
    "cred": "credit credential",
    "cert": "certification certificate",
    "enroll": "enrollment",
    "acad": "academic",
    "prog": "program",
    "degr": "degree",
    "gpa": "grade point average",
    "cip": "classification instructional program",
    "opeid": "office postsecondary education identifier",
}


def _split_camel_case(text: str) -> str:
    """Split camelCase and PascalCase into separate words.

    'birthDate' -> 'birth Date'
    'firstName' -> 'first Name'
    """
    return re.sub(r'([a-z])([A-Z])', r'\1 \2', text)


def _normalize_text(text: str) -> str:
    """Normalize text for fuzzy matching.

    - Split camelCase
    - Replace underscores with spaces
    - Expand abbreviations
    - Lowercase
    """
    # Split camelCase first
    text = _split_camel_case(text)
    # Replace underscores and dots with spaces
    text = text.replace("_", " ").replace(".", " ")
    # Lowercase
    text = text.lower()
    # Expand abbreviations (whole word only)
    words = text.split()
    expanded = []
    for word in words:
        if word in ABBREVIATIONS:
            expanded.append(ABBREVIATIONS[word])
        else:
            expanded.append(word)
    return " ".join(expanded)


def _extract_field_name(lif_key: str) -> str:
    """Extract the leaf field name from a LIF key.

    'Person.Identifier.identifier' -> 'identifier'
    'Course.name' -> 'name'
    """
    return lif_key.split(".")[-1]


def _extract_schema_context(lif_key: str) -> str:
    """Extract schema context from a LIF key.

    'Person.Identifier.identifier' -> 'Person Identifier'
    'Course.name' -> 'Course'
    """
    parts = lif_key.split(".")
    return " ".join(parts[:-1]) if len(parts) > 1 else ""


def _simplify_lif_key(lif_key: str) -> str:
    """Simplify a LIF key to schema + leaf format for embedding.

    Reduces noise from deep paths while preserving semantic context.

    'Person.Identifier.identifier' -> 'Person identifier'
    'CompetencyFramework.Competency.ProficiencyDefinition.identifier' -> 'CompetencyFramework identifier'
    'Course.name' -> 'Course name'

    The schema (first part) provides domain context, the leaf (last part)
    provides the field semantics. Middle path components are dropped as
    they add token noise without improving semantic matching.
    """
    parts = lif_key.split(".")
    if len(parts) == 1:
        return _normalize_text(parts[0])

    schema = parts[0]
    leaf = parts[-1]
    # Normalize the leaf (split camelCase, lowercase)
    leaf_normalized = _split_camel_case(leaf).lower()
    return f"{schema} {leaf_normalized}"


def _multi_algo_fuzzy_score(s1: str, s2: str) -> float:
    """Compute fuzzy score using multiple algorithms, return best.

    Uses RapidFuzz's various algorithms:
    - ratio: Simple Levenshtein ratio
    - partial_ratio: Best substring match
    - token_sort_ratio: Order-independent word matching
    - token_set_ratio: Set-based matching
    - WRatio: Weighted combination
    - jaro_winkler: Rewards matching prefixes (good for field names)
    """
    scores = [
        fuzz.ratio(s1, s2),
        fuzz.partial_ratio(s1, s2),
        fuzz.token_sort_ratio(s1, s2),
        fuzz.token_set_ratio(s1, s2),
        fuzz.WRatio(s1, s2),
        JaroWinkler.similarity(s1, s2) * 100,  # Scale to 0-100 like fuzz functions
    ]
    return max(scores) / 100.0


@dataclass
class EmbeddingPrediction:
    """Result of embedding-based mapping."""
    source_field: str
    predicted_target: str | None
    similarity_score: float
    all_scores: list[tuple[str, float]]  # Top-k candidates


class EmbeddingMapper:
    """Base class for embedding-based mappers."""

    def __init__(self):
        self.target_texts: list[str] = []
        self.target_keys: list[str] = []

    def _lif_field_to_text(self, lif_key: str, description: str) -> str:
        """Convert LIF field key and description to text for embedding.

        Uses simplified key format (schema + leaf) to reduce noise from
        deep paths like 'CompetencyFramework.Competency.ProficiencyDefinition.identifier'.
        """
        simplified = _simplify_lif_key(lif_key)
        return f"{simplified}: {description}"

    def _source_field_to_text(self, name: str, description: str) -> str:
        """Convert source field name and description to text for embedding."""
        # Normalize source field name (expand abbreviations, split underscores)
        normalized = _normalize_text(name)
        return f"{normalized}: {description}"

    def index_targets(self, lif_fields: list[LIFField]) -> None:
        """Index target fields for similarity search."""
        self.target_keys = [f.key for f in lif_fields]
        self.target_texts = [
            self._lif_field_to_text(f.key, f.description)
            for f in lif_fields
        ]

    def predict(
        self,
        source: SourceField,
        threshold: float = 0.7,
        top_k: int = 5
    ) -> EmbeddingPrediction:
        """Predict target mapping for a source field."""
        raise NotImplementedError

    def predict_batch(
        self,
        sources: list[SourceField],
        threshold: float = 0.7,
        top_k: int = 5
    ) -> list[EmbeddingPrediction]:
        """Predict mappings for multiple source fields."""
        return [self.predict(s, threshold, top_k) for s in sources]


class FuzzyMatcher(EmbeddingMapper):
    """Enhanced fuzzy string matching using RapidFuzz with multi-algorithm scoring.

    Improvements over basic fuzzy matching:
    1. Multi-algorithm ensemble: Uses best score from ratio, partial_ratio,
       token_sort_ratio, token_set_ratio, WRatio, and jaro_winkler
    2. Text normalization: Splits camelCase, expands abbreviations, normalizes
    3. Component-based matching: Separately matches field names and descriptions
       with weighted combination (70% name, 15% desc, 10% context, 5% full text)
    4. LIF hierarchy parsing: Extracts leaf field name and schema context
    5. Depth penalty: Slight penalty for very deep paths (4+ levels)
    """

    def __init__(self):
        super().__init__()
        # Preprocessed target data
        self.target_field_names: list[str] = []
        self.target_descriptions: list[str] = []
        self.target_contexts: list[str] = []

    def index_targets(self, lif_fields: list[LIFField]) -> None:
        """Index target fields with preprocessing."""
        super().index_targets(lif_fields)

        # Preprocess and cache target components
        self.target_field_names = []
        self.target_descriptions = []
        self.target_contexts = []

        for f in lif_fields:
            # Extract and normalize the leaf field name
            field_name = _extract_field_name(f.key)
            self.target_field_names.append(_normalize_text(field_name))

            # Normalize description
            self.target_descriptions.append(_normalize_text(f.description))

            # Extract schema context (e.g., "Person Identifier")
            context = _extract_schema_context(f.key)
            self.target_contexts.append(_normalize_text(context))

    def predict(
        self,
        source: SourceField,
        threshold: float = 0.7,
        top_k: int = 5
    ) -> EmbeddingPrediction:
        # Preprocess source field
        source_name_norm = _normalize_text(source.name)
        source_desc_norm = _normalize_text(source.description)

        # Compute scores with component-based matching
        scores = []
        for i, key in enumerate(self.target_keys):
            target_name = self.target_field_names[i]
            target_desc = self.target_descriptions[i]
            target_ctx = self.target_contexts[i]

            # Score 1: Source field name vs target field name (primary signal)
            name_score = _multi_algo_fuzzy_score(source_name_norm, target_name)

            # Score 2: Source description vs target description
            desc_score = _multi_algo_fuzzy_score(source_desc_norm, target_desc)

            # Score 3: Source name vs target schema context (bonus for domain match)
            # Only use first 2 levels of context to avoid deep paths getting unfair bonus
            ctx_parts = target_ctx.split()[:2]
            ctx_short = " ".join(ctx_parts)
            ctx_score = _multi_algo_fuzzy_score(source_name_norm, ctx_short) if ctx_short else 0.0

            # Score 4: Full text comparison (fallback)
            source_full = f"{source_name_norm} {source_desc_norm}"
            target_full = f"{target_name} {ctx_short} {target_desc}"
            full_score = _multi_algo_fuzzy_score(source_full, target_full)

            # Weighted combination: prioritize field name matches
            # 70% field name, 15% description, 10% context, 5% full text
            combined_score = (
                0.70 * name_score +
                0.15 * desc_score +
                0.10 * ctx_score +
                0.05 * full_score
            )

            # Apply small penalty for very deep paths (4+ levels)
            path_depth = key.count(".")
            if path_depth >= 3:
                depth_penalty = (path_depth - 2) * 0.01
                combined_score = combined_score - depth_penalty

            scores.append((key, combined_score))

        # Sort by score descending
        scores.sort(key=lambda x: x[1], reverse=True)
        top_scores = scores[:top_k]

        best_key, best_score = top_scores[0]
        predicted = best_key if best_score >= threshold else None

        return EmbeddingPrediction(
            source_field=source.name,
            predicted_target=predicted,
            similarity_score=best_score,
            all_scores=top_scores
        )


class StaticEmbeddingMapper(EmbeddingMapper):
    """Static embeddings using model2vec.

    Default model is potion-retrieval-32M (512-dim, 32.3M params) - retrieval-optimized.
    For resource-constrained use, try potion-base-8M (256-dim, 7.5M params).
    """

    def __init__(self, model_name: str = "minishlab/potion-retrieval-32M"):
        super().__init__()
        self.model = StaticModel.from_pretrained(model_name)
        self.target_embeddings: np.ndarray | None = None

    def index_targets(self, lif_fields: list[LIFField]) -> None:
        super().index_targets(lif_fields)
        self.target_embeddings = self.model.encode(self.target_texts)

    def predict(
        self,
        source: SourceField,
        threshold: float = 0.7,
        top_k: int = 5
    ) -> EmbeddingPrediction:
        source_text = self._source_field_to_text(source.name, source.description)
        source_emb = self.model.encode([source_text])[0]

        # Cosine similarity - model2vec embeddings are pre-normalized,
        # so dot product equals cosine similarity
        similarities = np.dot(self.target_embeddings, source_emb)

        # Get top-k indices
        top_indices = np.argsort(similarities)[-top_k:][::-1]
        top_scores = [
            (self.target_keys[i], float(similarities[i]))
            for i in top_indices
        ]

        best_key, best_score = top_scores[0]
        predicted = best_key if best_score >= threshold else None

        return EmbeddingPrediction(
            source_field=source.name,
            predicted_target=predicted,
            similarity_score=best_score,
            all_scores=top_scores
        )


class SentenceTransformerMapper(EmbeddingMapper):
    """Sentence transformer embeddings."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        super().__init__()
        self.model = SentenceTransformer(model_name)
        self.target_embeddings: np.ndarray | None = None

    def index_targets(self, lif_fields: list[LIFField]) -> None:
        super().index_targets(lif_fields)
        self.target_embeddings = self.model.encode(
            self.target_texts,
            convert_to_numpy=True,
            show_progress_bar=False
        )

    def predict(
        self,
        source: SourceField,
        threshold: float = 0.7,
        top_k: int = 5
    ) -> EmbeddingPrediction:
        source_text = self._source_field_to_text(source.name, source.description)
        source_emb = self.model.encode(
            [source_text],
            convert_to_numpy=True,
            show_progress_bar=False
        )[0]

        # Cosine similarity
        similarities = np.dot(self.target_embeddings, source_emb) / (
            np.linalg.norm(self.target_embeddings, axis=1) * np.linalg.norm(source_emb)
        )

        # Get top-k indices
        top_indices = np.argsort(similarities)[-top_k:][::-1]
        top_scores = [
            (self.target_keys[i], float(similarities[i]))
            for i in top_indices
        ]

        best_key, best_score = top_scores[0]
        predicted = best_key if best_score >= threshold else None

        return EmbeddingPrediction(
            source_field=source.name,
            predicted_target=predicted,
            similarity_score=best_score,
            all_scores=top_scores
        )


class BGEEmbeddingMapper(EmbeddingMapper):
    """BGE embedding model with proper query instruction prefix.

    BGE models (BAAI/bge-*) require asymmetric encoding:
    - Queries (source fields) need instruction prefix
    - Documents (target fields) have no prefix

    Additionally, BGE similarity scores are compressed into [0.6, 1.0] range,
    so thresholds should be higher than for other models (0.75-0.85 vs 0.5-0.7).

    See: https://huggingface.co/BAAI/bge-large-en-v1.5
    """

    # Instruction prefix for queries (source fields)
    QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "

    def __init__(self, model_name: str = "BAAI/bge-large-en-v1.5"):
        super().__init__()
        self.model = SentenceTransformer(model_name)
        self.target_embeddings: np.ndarray | None = None

    def index_targets(self, lif_fields: list[LIFField]) -> None:
        """Index target fields WITHOUT instruction prefix."""
        super().index_targets(lif_fields)
        # Documents don't get the instruction prefix
        self.target_embeddings = self.model.encode(
            self.target_texts,
            convert_to_numpy=True,
            normalize_embeddings=True,  # Required for BGE
            show_progress_bar=False
        )

    def predict(
        self,
        source: SourceField,
        threshold: float = 0.78,  # Higher default for BGE's compressed range
        top_k: int = 5
    ) -> EmbeddingPrediction:
        """Predict with query instruction prefix."""
        source_text = self._source_field_to_text(source.name, source.description)

        # Add instruction prefix for queries
        query_text = self.QUERY_INSTRUCTION + source_text

        source_emb = self.model.encode(
            [query_text],
            convert_to_numpy=True,
            normalize_embeddings=True,  # Required for BGE
            show_progress_bar=False
        )[0]

        # With normalized embeddings, dot product = cosine similarity
        similarities = np.dot(self.target_embeddings, source_emb)

        # Get top-k indices
        top_indices = np.argsort(similarities)[-top_k:][::-1]
        top_scores = [
            (self.target_keys[i], float(similarities[i]))
            for i in top_indices
        ]

        best_key, best_score = top_scores[0]
        predicted = best_key if best_score >= threshold else None

        return EmbeddingPrediction(
            source_field=source.name,
            predicted_target=predicted,
            similarity_score=best_score,
            all_scores=top_scores
        )


class PromptedEmbeddingMapper(EmbeddingMapper):
    """Sentence-transformers model encoded with its documented prompts (v2 suite).

    Source fields are queries (prompt "query"), LIF fields are documents
    (prompt "document"), as defined in each model's config_sentence_transformers.json.
    This is the same asymmetric encoding v1 applied to BGE. Embeddings are
    L2-normalized, so the dot product is cosine similarity.
    """

    QUERY_PROMPT = "query"
    DOCUMENT_PROMPT = "document"

    def __init__(self, model_name: str):
        super().__init__()
        self.model = SentenceTransformer(model_name)
        prompts = getattr(self.model, "prompts", {}) or {}
        missing = {self.QUERY_PROMPT, self.DOCUMENT_PROMPT} - set(prompts)
        if missing:
            raise ValueError(f"{model_name} has no {sorted(missing)} prompt(s); found {sorted(prompts)}")
        self.target_embeddings: np.ndarray | None = None

    def _encode(self, texts: list[str], prompt_name: str) -> np.ndarray:
        return self.model.encode(
            texts,
            prompt_name=prompt_name,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

    def index_targets(self, lif_fields: list[LIFField]) -> None:
        super().index_targets(lif_fields)
        self.target_embeddings = self._encode(self.target_texts, self.DOCUMENT_PROMPT)

    def predict(
        self,
        source: SourceField,
        threshold: float = 0.7,
        top_k: int = 5
    ) -> EmbeddingPrediction:
        source_text = self._source_field_to_text(source.name, source.description)
        source_emb = self._encode([source_text], self.QUERY_PROMPT)[0]
        similarities = np.dot(self.target_embeddings, source_emb)

        top_indices = np.argsort(similarities)[-top_k:][::-1]
        top_scores = [(self.target_keys[i], float(similarities[i])) for i in top_indices]

        best_key, best_score = top_scores[0]
        predicted = best_key if best_score >= threshold else None

        return EmbeddingPrediction(
            source_field=source.name,
            predicted_target=predicted,
            similarity_score=best_score,
            all_scores=top_scores
        )


class GatewayEmbeddingMapper(PromptedEmbeddingMapper):
    """Remote embedding model via Vercel AI Gateway (ZDR, pinned host).

    Applies the same query/document prompts that sentence-transformers applies
    locally (copied from the model's config_sentence_transformers.json) and
    L2-normalizes the returned vectors.
    """

    PROMPTS = {
        "alibaba/qwen3-embedding-8b": {
            "query": "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:",
            "document": "",
        },
    }

    def __init__(self, model_name: str):
        EmbeddingMapper.__init__(self)
        self.model_name = model_name
        self.prompts = self.PROMPTS[model_name]
        self.target_embeddings: np.ndarray | None = None
        self.tokens_used = 0

    def _encode(self, texts: list[str], prompt_name: str) -> np.ndarray:
        from lib.ai import embed_texts
        prefix = self.prompts[prompt_name]
        vectors, tokens = embed_texts([prefix + t for t in texts], self.model_name)
        self.tokens_used += tokens
        arr = np.asarray(vectors, dtype=np.float32)
        return arr / np.linalg.norm(arr, axis=1, keepdims=True)


def create_embedding_mapper(model_id: str) -> EmbeddingMapper:
    """Factory function to create embedding mapper by model ID.

    Args:
        model_id: One of E-01, E-02, E-03, E-04

    Returns:
        Configured EmbeddingMapper instance
    """
    from .config import EMBEDDING_MODELS

    config = EMBEDDING_MODELS[model_id]

    # v2 suite: dispatch on the configured loader
    if config.loader == "static":
        return StaticEmbeddingMapper(config.model_name)
    if config.loader == "prompted":
        return PromptedEmbeddingMapper(config.model_name)
    if config.loader == "gateway":
        return GatewayEmbeddingMapper(config.model_name)

    if model_id == "E-01":
        return FuzzyMatcher()
    elif model_id == "E-02":
        return StaticEmbeddingMapper(config.model_name)
    elif model_id == "E-03":
        return SentenceTransformerMapper(config.model_name)
    elif model_id == "E-04":
        # BGE models need special handling (query prefix, normalization)
        return BGEEmbeddingMapper(config.model_name)
    else:
        raise ValueError(f"Unknown embedding model: {model_id}")
