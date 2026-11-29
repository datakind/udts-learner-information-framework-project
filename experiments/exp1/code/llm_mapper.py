"""
Tier 2-3: LLM-based schema mapping.

Uses lib/ai.py for API calls with structured JSON output.
"""

import json
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

# Add project root to path for lib imports
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from lib.ai import generate_text, TraceMetadata, flush_traces

import os
from concurrent.futures import ThreadPoolExecutor, as_completed

# Field-level concurrency for standard and T2S runs. Each field is an independent
# API call, so running them in parallel does not change the method; results are
# returned in input order. Set LLM_CONCURRENCY=1 for sequential execution.
LLM_CONCURRENCY = int(os.getenv("LLM_CONCURRENCY", "16"))


def _map_parallel(items, call, label, progress_callback=None):
    """Run call(item, index) for every item with LLM_CONCURRENCY workers.

    Returns (results, exceptions) as lists aligned with items; a failed call
    leaves None in results and the exception in exceptions.
    """
    results = [None] * len(items)
    exceptions = [None] * len(items)
    done = 0
    with ThreadPoolExecutor(max_workers=max(1, LLM_CONCURRENCY)) as pool:
        futures = {pool.submit(call, item, i): i for i, item in enumerate(items)}
        for fut in as_completed(futures):
            i = futures[fut]
            try:
                results[i] = fut.result()
            except Exception as e:  # recorded per field, as in the sequential loop
                exceptions[i] = e
            done += 1
            if progress_callback:
                progress_callback(done, len(items), label(items[i]))
    return results, exceptions

from .config import (
    SYSTEM_PROMPT, USER_PROMPT_TEMPLATE, PROMPT_VERSION,
    T2S_SYSTEM_PROMPT, T2S_USER_PROMPT_TEMPLATE, T2S_PROMPT_VERSION,
    BATCH_SYSTEM_PROMPT, BATCH_USER_PROMPT_TEMPLATE, BATCH_PROMPT_VERSION,
    TEMPERATURE, MAX_TOKENS, LLM_MODELS, MAPPING_TYPES
)
from .data_loader import (
    SourceField, LIFField,
    format_lif_fields_for_prompt, format_source_fields_for_prompt, format_all_sources_for_prompt
)


@dataclass
class LLMPrediction:
    """Result of LLM-based mapping."""
    source_field: str
    mapping_type: str
    target_fields: list[str]
    requires_transform: bool
    transform_description: str | None
    confidence: int
    reasoning: str
    raw_response: str
    parse_error: str | None = None
    cost_usd: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0


@dataclass
class LLMRunResult:
    """Complete results from an LLM run."""
    run_id: str
    model_id: str
    model_name: str
    prompt_version: str
    timestamp: str
    predictions: list[LLMPrediction]
    total_cost_usd: float
    total_input_tokens: int
    total_output_tokens: int
    total_cached_tokens: int
    errors: list[str] = field(default_factory=list)


def parse_llm_response(response: str, source_field: str) -> LLMPrediction:
    """Parse LLM JSON response into structured prediction.

    Args:
        response: Raw LLM response text
        source_field: Name of source field being mapped

    Returns:
        LLMPrediction with parsed or error data
    """
    # Try to extract JSON from response (handle markdown code blocks)
    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", response)
    if json_match:
        json_str = json_match.group(1)
    else:
        json_str = response.strip()

    try:
        data = json.loads(json_str)

        # Normalize target_fields
        targets = data.get("target_fields", [])
        if isinstance(targets, str):
            targets = [targets] if targets != "NO_MATCH" else []

        return LLMPrediction(
            source_field=source_field,
            mapping_type=data.get("mapping_type", "NO_MATCH"),
            target_fields=targets,
            requires_transform=data.get("requires_transform", False),
            transform_description=data.get("transform_description"),
            confidence=data.get("confidence", 0),
            reasoning=data.get("reasoning", ""),
            raw_response=response,
            parse_error=None
        )

    except json.JSONDecodeError as e:
        return LLMPrediction(
            source_field=source_field,
            mapping_type="PARSE_ERROR",
            target_fields=[],
            requires_transform=False,
            transform_description=None,
            confidence=0,
            reasoning="",
            raw_response=response,
            parse_error=str(e)
        )


class LLMMapper:
    """LLM-based schema mapper using lib/ai.py."""

    def __init__(
        self,
        model_id: str,
        source_schema_name: str = "Postsecondary Data Partnership (PDP)",
        session_id: str | None = None
    ):
        """Initialize LLM mapper.

        Args:
            model_id: LLM model ID (e.g., L-01, L-07)
            source_schema_name: Name of source schema for prompts
            session_id: Optional session ID for Langfuse tracing
        """
        self.model_config = LLM_MODELS[model_id]
        self.model_id = model_id
        self.source_schema_name = source_schema_name
        self.session_id = session_id or f"exp1-{model_id}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        self.lif_fields_text: str | None = None

    def index_targets(self, lif_fields: list[LIFField]) -> None:
        """Prepare LIF fields text for prompts."""
        self.lif_fields_text = format_lif_fields_for_prompt(lif_fields)

    def predict(
        self,
        source: SourceField,
        trace_metadata: dict | None = None
    ) -> LLMPrediction:
        """Predict mapping for a single source field.

        Args:
            source: Source field to map
            trace_metadata: Optional metadata for Langfuse tracing

        Returns:
            LLMPrediction with mapping result
        """
        if self.lif_fields_text is None:
            raise ValueError("Must call index_targets() before predict()")

        # Build prompt
        user_prompt = USER_PROMPT_TEMPLATE.format(
            source_schema_name=self.source_schema_name,
            target_field_list=self.lif_fields_text,
            source_field_name=source.name,
            source_field_description=source.description
        )

        # Build trace metadata
        trace = TraceMetadata(
            name=f"schema-mapping-{self.model_id}",
            session_id=self.session_id,
            tags=["exp1", f"tier{self.model_config.tier}", self.model_id],
            metadata={
                "source_field": source.name,
                "prompt_version": PROMPT_VERSION,
                **(trace_metadata or {})
            }
        )

        # Call LLM
        # json_mode=True guarantees valid JSON for Groq/OpenAI/Gemini providers
        result = generate_text(
            prompt=user_prompt,
            model=self.model_config.model_shortcut,
            system=SYSTEM_PROMPT,
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
            cache_system=True,  # Cache system prompt for efficiency
            json_mode=True,  # Enforce JSON output format
            trace=trace
        )

        # Parse response
        prediction = parse_llm_response(result.text, source.name)
        prediction.cost_usd = result.cost_usd
        prediction.input_tokens = result.usage.input_tokens
        prediction.output_tokens = result.usage.output_tokens
        prediction.cached_tokens = result.usage.cached_tokens

        return prediction

    def predict_batch(
        self,
        sources: list[SourceField],
        progress_callback=None
    ) -> LLMRunResult:
        """Predict mappings for multiple source fields.

        Args:
            sources: List of source fields to map
            progress_callback: Optional callback(i, total, source_name) for progress

        Returns:
            LLMRunResult with all predictions and aggregate stats
        """
        timestamp = datetime.now().isoformat()
        run_id = f"{self.model_id}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

        predictions = []
        errors = []
        total_cost = 0.0
        total_input = 0
        total_output = 0
        total_cached = 0

        results, exceptions = _map_parallel(
            sources, lambda source, i: self.predict(source, {"run_id": run_id, "index": i}),
            lambda source: source.name, progress_callback)

        for source, pred, e in zip(sources, results, exceptions):
            if e is None:
                predictions.append(pred)
                total_cost += pred.cost_usd
                total_input += pred.input_tokens
                total_output += pred.output_tokens
                total_cached += pred.cached_tokens
            else:
                errors.append(f"Error mapping {source.name}: {str(e)}")
                predictions.append(LLMPrediction(
                    source_field=source.name,
                    mapping_type="API_ERROR",
                    target_fields=[],
                    requires_transform=False,
                    transform_description=None,
                    confidence=0,
                    reasoning="",
                    raw_response="",
                    parse_error=str(e)
                ))

        # Flush traces
        flush_traces()

        return LLMRunResult(
            run_id=run_id,
            model_id=self.model_id,
            model_name=self.model_config.name,
            prompt_version=PROMPT_VERSION,
            timestamp=timestamp,
            predictions=predictions,
            total_cost_usd=total_cost,
            total_input_tokens=total_input,
            total_output_tokens=total_output,
            total_cached_tokens=total_cached,
            errors=errors
        )


def validate_prediction(
    prediction: LLMPrediction,
    valid_targets: set[str]
) -> tuple[bool, list[str]]:
    """Validate LLM prediction against schema.

    Args:
        prediction: LLM prediction to validate
        valid_targets: Set of valid LIF field keys

    Returns:
        (is_valid, list of validation errors)
    """
    errors = []

    # Check mapping type
    if prediction.mapping_type not in MAPPING_TYPES + ["PARSE_ERROR", "API_ERROR"]:
        errors.append(f"Invalid mapping_type: {prediction.mapping_type}")

    # Check target fields exist
    for target in prediction.target_fields:
        if target not in valid_targets:
            errors.append(f"Hallucinated target: {target}")

    # Check consistency
    if prediction.mapping_type == "NO_MATCH" and prediction.target_fields:
        errors.append("NO_MATCH should have empty target_fields")
    if prediction.mapping_type in ["CLEAN_MATCH", "SPLIT", "MERGE"] and not prediction.target_fields:
        errors.append(f"{prediction.mapping_type} should have target_fields")

    return len(errors) == 0, errors


# =============================================================================
# Target-to-Source (T2S) Mapper
# =============================================================================

@dataclass
class T2SLLMPrediction:
    """Result of target-to-source LLM-based mapping."""
    target_field: str
    mapping_type: str
    source_fields: list[str]
    requires_transform: bool
    transform_description: str | None
    confidence: int
    reasoning: str
    raw_response: str
    parse_error: str | None = None
    cost_usd: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0


@dataclass
class T2SLLMRunResult:
    """Complete results from a target-to-source LLM run."""
    run_id: str
    model_id: str
    model_name: str
    prompt_version: str
    timestamp: str
    predictions: list[T2SLLMPrediction]
    total_cost_usd: float
    total_input_tokens: int
    total_output_tokens: int
    total_cached_tokens: int
    errors: list[str] = field(default_factory=list)


def parse_t2s_llm_response(response: str, target_field: str) -> T2SLLMPrediction:
    """Parse target-to-source LLM JSON response into structured prediction.

    Args:
        response: Raw LLM response text
        target_field: Name of target field being mapped

    Returns:
        T2SLLMPrediction with parsed or error data
    """
    # Try to extract JSON from response (handle markdown code blocks)
    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", response)
    if json_match:
        json_str = json_match.group(1)
    else:
        json_str = response.strip()

    try:
        data = json.loads(json_str)

        # Normalize source_fields
        sources = data.get("source_fields", [])
        if isinstance(sources, str):
            sources = [sources] if sources != "NO_MATCH" else []

        return T2SLLMPrediction(
            target_field=target_field,
            mapping_type=data.get("mapping_type", "NO_MATCH"),
            source_fields=sources,
            requires_transform=data.get("requires_transform", False),
            transform_description=data.get("transform_description"),
            confidence=data.get("confidence", 0),
            reasoning=data.get("reasoning", ""),
            raw_response=response,
            parse_error=None
        )

    except json.JSONDecodeError as e:
        return T2SLLMPrediction(
            target_field=target_field,
            mapping_type="PARSE_ERROR",
            source_fields=[],
            requires_transform=False,
            transform_description=None,
            confidence=0,
            reasoning="",
            raw_response=response,
            parse_error=str(e)
        )


class T2SLLMMapper:
    """Target-to-source LLM-based schema mapper.

    Maps LIF target fields to source schema fields (inverted direction).
    """

    def __init__(
        self,
        model_id: str,
        source_schema_name: str = "Postsecondary Data Partnership (PDP)",
        session_id: str | None = None
    ):
        """Initialize target-to-source LLM mapper.

        Args:
            model_id: LLM model ID (e.g., L-01, L-07)
            source_schema_name: Name of source schema for prompts
            session_id: Optional session ID for Langfuse tracing
        """
        self.model_config = LLM_MODELS[model_id]
        self.model_id = model_id
        self.source_schema_name = source_schema_name
        self.session_id = session_id or f"exp1-t2s-{model_id}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        self.source_fields_text: str | None = None
        self.valid_sources: set[str] = set()

    def index_sources(self, source_fields: list[SourceField]) -> None:
        """Prepare source fields text for prompts."""
        self.source_fields_text = format_source_fields_for_prompt(source_fields)
        self.valid_sources = {f.name for f in source_fields}

    def predict(
        self,
        target: LIFField,
        trace_metadata: dict | None = None
    ) -> T2SLLMPrediction:
        """Predict source mapping for a single LIF target field.

        Args:
            target: LIF target field to find source for
            trace_metadata: Optional metadata for Langfuse tracing

        Returns:
            T2SLLMPrediction with mapping result
        """
        if self.source_fields_text is None:
            raise ValueError("Must call index_sources() before predict()")

        # Build prompt
        user_prompt = T2S_USER_PROMPT_TEMPLATE.format(
            source_schema_name=self.source_schema_name,
            source_field_list=self.source_fields_text,
            target_field_name=target.key,
            target_field_description=target.description
        )

        # Build trace metadata
        trace = TraceMetadata(
            name=f"t2s-mapping-{self.model_id}",
            session_id=self.session_id,
            tags=["exp1", "t2s", f"tier{self.model_config.tier}", self.model_id],
            metadata={
                "target_field": target.key,
                "prompt_version": T2S_PROMPT_VERSION,
                **(trace_metadata or {})
            }
        )

        # Call LLM
        result = generate_text(
            prompt=user_prompt,
            model=self.model_config.model_shortcut,
            system=T2S_SYSTEM_PROMPT,
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
            cache_system=True,  # Cache system prompt for efficiency
            trace=trace
        )

        # Parse response
        prediction = parse_t2s_llm_response(result.text, target.key)
        prediction.cost_usd = result.cost_usd
        prediction.input_tokens = result.usage.input_tokens
        prediction.output_tokens = result.usage.output_tokens
        prediction.cached_tokens = result.usage.cached_tokens

        return prediction

    def predict_batch(
        self,
        targets: list[LIFField],
        progress_callback=None
    ) -> T2SLLMRunResult:
        """Predict source mappings for multiple LIF target fields.

        Args:
            targets: List of LIF target fields to find sources for
            progress_callback: Optional callback(i, total, target_name) for progress

        Returns:
            T2SLLMRunResult with all predictions and aggregate stats
        """
        timestamp = datetime.now().isoformat()
        run_id = f"{self.model_id}-t2s-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

        predictions = []
        errors = []
        total_cost = 0.0
        total_input = 0
        total_output = 0
        total_cached = 0

        results, exceptions = _map_parallel(
            targets, lambda target, i: self.predict(target, {"run_id": run_id, "index": i}),
            lambda target: target.key, progress_callback)

        for target, pred, e in zip(targets, results, exceptions):
            if e is None:
                predictions.append(pred)
                total_cost += pred.cost_usd
                total_input += pred.input_tokens
                total_output += pred.output_tokens
                total_cached += pred.cached_tokens
            else:
                errors.append(f"Error mapping {target.key}: {str(e)}")
                predictions.append(T2SLLMPrediction(
                    target_field=target.key,
                    mapping_type="API_ERROR",
                    source_fields=[],
                    requires_transform=False,
                    transform_description=None,
                    confidence=0,
                    reasoning="",
                    raw_response="",
                    parse_error=str(e)
                ))

        # Flush traces
        flush_traces()

        return T2SLLMRunResult(
            run_id=run_id,
            model_id=self.model_id,
            model_name=self.model_config.name,
            prompt_version=T2S_PROMPT_VERSION,
            timestamp=timestamp,
            predictions=predictions,
            total_cost_usd=total_cost,
            total_input_tokens=total_input,
            total_output_tokens=total_output,
            total_cached_tokens=total_cached,
            errors=errors
        )


def validate_t2s_prediction(
    prediction: T2SLLMPrediction,
    valid_sources: set[str]
) -> tuple[bool, list[str]]:
    """Validate target-to-source LLM prediction against schema.

    Args:
        prediction: T2S LLM prediction to validate
        valid_sources: Set of valid source field names

    Returns:
        (is_valid, list of validation errors)
    """
    errors = []

    # Check mapping type
    if prediction.mapping_type not in MAPPING_TYPES + ["PARSE_ERROR", "API_ERROR"]:
        errors.append(f"Invalid mapping_type: {prediction.mapping_type}")

    # Check source fields exist
    for source in prediction.source_fields:
        if source not in valid_sources:
            errors.append(f"Hallucinated source: {source}")

    # Check consistency
    if prediction.mapping_type == "NO_MATCH" and prediction.source_fields:
        errors.append("NO_MATCH should have empty source_fields")
    if prediction.mapping_type in ["CLEAN_MATCH", "SPLIT", "MERGE"] and not prediction.source_fields:
        errors.append(f"{prediction.mapping_type} should have source_fields")

    return len(errors) == 0, errors


# =============================================================================
# Batch Mapping (all fields in one call)
# =============================================================================

@dataclass
class BatchLLMRunResult:
    """Complete results from a batch LLM run (single API call for all fields)."""
    run_id: str
    model_id: str
    model_name: str
    prompt_version: str
    timestamp: str
    predictions: list[LLMPrediction]
    total_cost_usd: float
    total_input_tokens: int
    total_output_tokens: int
    total_cached_tokens: int
    errors: list[str] = field(default_factory=list)
    missing_fields: list[str] = field(default_factory=list)  # Source fields not in output


def parse_batch_response(
    response: str,
    source_fields: list[SourceField],
    total_cost: float,
    total_input_tokens: int,
    total_output_tokens: int,
    total_cached_tokens: int
) -> tuple[list[LLMPrediction], list[str], list[str]]:
    """Parse batch LLM JSON response into individual predictions.

    Args:
        response: Raw LLM response text (JSON with "mappings" array)
        source_fields: List of source fields that were mapped
        total_cost: Total cost of the API call
        total_input_tokens: Total input tokens
        total_output_tokens: Total output tokens
        total_cached_tokens: Total cached tokens

    Returns:
        Tuple of (predictions, errors, missing_fields)
    """
    predictions = []
    errors = []
    source_names = {f.name for f in source_fields}
    found_sources = set()

    # Distribute cost across fields
    n_fields = len(source_fields)
    cost_per_field = total_cost / n_fields if n_fields > 0 else 0
    input_per_field = total_input_tokens // n_fields if n_fields > 0 else 0
    output_per_field = total_output_tokens // n_fields if n_fields > 0 else 0
    cached_per_field = total_cached_tokens // n_fields if n_fields > 0 else 0

    # Try to extract JSON from response (handle markdown code blocks)
    # First try complete code fence: ```json ... ```
    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", response)
    if json_match:
        json_str = json_match.group(1)
    else:
        # Handle truncated code-fenced response (no closing ```)
        truncated_match = re.search(r"```(?:json)?\s*([\s\S]*)", response)
        if truncated_match:
            json_str = truncated_match.group(1).strip()
        else:
            json_str = response.strip()

    try:
        data = json.loads(json_str)
        mappings = data.get("mappings", [])

        for m in mappings:
            source = m.get("source", "")
            if not source:
                errors.append("Mapping missing 'source' field")
                continue

            found_sources.add(source)

            # Handle target as string or array
            target = m.get("target", "NO_MATCH")
            if isinstance(target, str):
                target_fields = [] if target == "NO_MATCH" else [target]
            else:
                target_fields = target  # Already a list for SPLIT

            # Normalize mapping type
            mapping_type = m.get("type", "NO_MATCH").upper()
            if mapping_type not in MAPPING_TYPES:
                errors.append(f"Invalid type '{mapping_type}' for {source}, defaulting to NO_MATCH")
                mapping_type = "NO_MATCH"
                target_fields = []

            predictions.append(LLMPrediction(
                source_field=source,
                mapping_type=mapping_type,
                target_fields=target_fields,
                requires_transform=m.get("transform", False),
                transform_description=None,  # Not collected in batch
                confidence=0,  # Not collected in batch
                reasoning="",  # Not collected in batch
                raw_response=response,  # Full batch response
                parse_error=None,
                cost_usd=cost_per_field,
                input_tokens=input_per_field,
                output_tokens=output_per_field,
                cached_tokens=cached_per_field
            ))

    except json.JSONDecodeError as e:
        errors.append(f"JSON parse error: {str(e)}")
        # Return error predictions for all source fields
        for sf in source_fields:
            predictions.append(LLMPrediction(
                source_field=sf.name,
                mapping_type="PARSE_ERROR",
                target_fields=[],
                requires_transform=False,
                transform_description=None,
                confidence=0,
                reasoning="",
                raw_response=response,
                parse_error=str(e),
                cost_usd=cost_per_field,
                input_tokens=input_per_field,
                output_tokens=output_per_field,
                cached_tokens=cached_per_field
            ))
        return predictions, errors, []

    # Check for missing fields
    missing_fields = list(source_names - found_sources)
    if missing_fields:
        errors.append(f"Missing {len(missing_fields)} fields in output")
        # Add NO_MATCH predictions for missing fields
        for source in missing_fields:
            predictions.append(LLMPrediction(
                source_field=source,
                mapping_type="NO_MATCH",
                target_fields=[],
                requires_transform=False,
                transform_description=None,
                confidence=0,
                reasoning="Missing from batch output",
                raw_response=response,
                parse_error="Field missing from batch output",
                cost_usd=cost_per_field,
                input_tokens=input_per_field,
                output_tokens=output_per_field,
                cached_tokens=cached_per_field
            ))

    return predictions, errors, missing_fields


class BatchLLMMapper:
    """Batch LLM-based schema mapper - all fields in one API call."""

    def __init__(
        self,
        model_id: str,
        source_schema_name: str = "Postsecondary Data Partnership (PDP)",
        session_id: str | None = None
    ):
        """Initialize batch LLM mapper.

        Args:
            model_id: LLM model ID (e.g., L-03, L-06)
            source_schema_name: Name of source schema for prompts
            session_id: Optional session ID for Langfuse tracing
        """
        self.model_config = LLM_MODELS[model_id]
        self.model_id = model_id
        self.source_schema_name = source_schema_name
        self.session_id = session_id or f"exp1-batch-{model_id}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        self.lif_fields_text: str | None = None

    def index_targets(self, lif_fields: list[LIFField]) -> None:
        """Prepare LIF fields text for prompts."""
        self.lif_fields_text = format_lif_fields_for_prompt(lif_fields)

    def predict_all(
        self,
        sources: list[SourceField],
        trace_metadata: dict | None = None
    ) -> BatchLLMRunResult:
        """Predict mappings for all source fields in a single API call.

        Args:
            sources: List of all source fields to map
            trace_metadata: Optional metadata for Langfuse tracing

        Returns:
            BatchLLMRunResult with all predictions
        """
        if self.lif_fields_text is None:
            raise ValueError("Must call index_targets() before predict_all()")

        timestamp = datetime.now().isoformat()
        run_id = f"{self.model_id}-batch-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

        # Format all source fields
        all_sources_text = format_all_sources_for_prompt(sources)

        # Build prompt
        user_prompt = BATCH_USER_PROMPT_TEMPLATE.format(
            source_schema_name=self.source_schema_name,
            target_field_list=self.lif_fields_text,
            all_source_fields=all_sources_text,
            field_count=len(sources)
        )

        # Build trace metadata
        trace = TraceMetadata(
            name=f"batch-mapping-{self.model_id}",
            session_id=self.session_id,
            tags=["exp1", "batch", f"tier{self.model_config.tier}", self.model_id],
            metadata={
                "field_count": len(sources),
                "prompt_version": BATCH_PROMPT_VERSION,
                **(trace_metadata or {})
            }
        )

        errors = []
        try:
            # Call LLM (single call for all fields)
            # json_mode=True guarantees valid JSON for Groq/OpenAI providers
            result = generate_text(
                prompt=user_prompt,
                model=self.model_config.model_shortcut,
                system=BATCH_SYSTEM_PROMPT,
                temperature=TEMPERATURE,
                max_tokens=self.model_config.batch_max_tokens,
                cache_system=True,
                json_mode=True,  # Enforce JSON output format
                trace=trace
            )

            # Parse batch response
            predictions, parse_errors, missing_fields = parse_batch_response(
                response=result.text,
                source_fields=sources,
                total_cost=result.cost_usd,
                total_input_tokens=result.usage.input_tokens,
                total_output_tokens=result.usage.output_tokens,
                total_cached_tokens=result.usage.cached_tokens
            )
            errors.extend(parse_errors)

            total_cost = result.cost_usd
            total_input = result.usage.input_tokens
            total_output = result.usage.output_tokens
            total_cached = result.usage.cached_tokens

        except Exception as e:
            errors.append(f"API error: {str(e)}")
            # Return error predictions for all fields
            predictions = [
                LLMPrediction(
                    source_field=sf.name,
                    mapping_type="API_ERROR",
                    target_fields=[],
                    requires_transform=False,
                    transform_description=None,
                    confidence=0,
                    reasoning="",
                    raw_response="",
                    parse_error=str(e),
                    cost_usd=0,
                    input_tokens=0,
                    output_tokens=0,
                    cached_tokens=0
                )
                for sf in sources
            ]
            missing_fields = []
            total_cost = 0.0
            total_input = 0
            total_output = 0
            total_cached = 0

        # Flush traces
        flush_traces()

        return BatchLLMRunResult(
            run_id=run_id,
            model_id=self.model_id,
            model_name=self.model_config.name,
            prompt_version=BATCH_PROMPT_VERSION,
            timestamp=timestamp,
            predictions=predictions,
            total_cost_usd=total_cost,
            total_input_tokens=total_input,
            total_output_tokens=total_output,
            total_cached_tokens=total_cached,
            errors=errors,
            missing_fields=missing_fields
        )
