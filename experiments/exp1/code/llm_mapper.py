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

from .config import (
    SYSTEM_PROMPT, USER_PROMPT_TEMPLATE, PROMPT_VERSION,
    TEMPERATURE, MAX_TOKENS, LLM_MODELS, MAPPING_TYPES
)
from .data_loader import SourceField, LIFField, format_lif_fields_for_prompt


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
        result = generate_text(
            prompt=user_prompt,
            model=self.model_config.model_shortcut,
            system=SYSTEM_PROMPT,
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
            cache_system=True,  # Cache system prompt for efficiency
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

        for i, source in enumerate(sources):
            if progress_callback:
                progress_callback(i + 1, len(sources), source.name)

            try:
                pred = self.predict(source, {"run_id": run_id, "index": i})
                predictions.append(pred)
                total_cost += pred.cost_usd
                total_input += pred.input_tokens
                total_output += pred.output_tokens
                total_cached += pred.cached_tokens
            except Exception as e:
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
