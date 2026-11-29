"""
JSONata expression generator using LLMs.

Uses lib/ai.py for LLM calls.
"""

import json
import re
import time
from dataclasses import dataclass

from lib.ai import generate_text, TraceMetadata
from .config import (
    LLM_TEMPERATURE, LLM_MAX_TOKENS, LLM_REASONING_EFFORT, MODELS,
    SYSTEM_PROMPT, USER_PROMPT_TEMPLATE,
)
from .data_loader import TransformMapping


@dataclass
class GeneratedExpression:
    """Result of JSONata generation."""
    source_field: str
    target_field: str
    jsonata_expression: str
    explanation: str
    assumptions: list[str]
    confidence: int
    raw_response: str
    cost_usd: float
    time_seconds: float  # Time taken to generate this expression

    # Validation results (populated by validator)
    syntax_valid: bool | None = None
    functions_valid: bool | None = None  # No hallucinated functions
    execution_success: bool | None = None
    output_correct: bool | None = None
    validation_error: str | None = None


def build_user_prompt(mapping: TransformMapping, sample_value: str | None = None) -> str:
    """Build the user prompt for a transform mapping."""
    # Build source description with optional sample value
    source_desc = mapping.source_description
    if sample_value:
        source_desc = f"{source_desc}\n- **Sample value:** {sample_value}"

    return USER_PROMPT_TEMPLATE.format(
        source_field=mapping.source_field,
        source_description=source_desc,
        target_field=mapping.target_field,
        target_description=mapping.target_description or "(see transform description)",
        transform_description=mapping.transform_description,
    )


def generate_jsonata(
    mapping: TransformMapping,
    model_id: str,
    sample_value: str | None = None,
    trace: TraceMetadata | None = None,
) -> GeneratedExpression:
    """
    Generate a JSONata expression for a transform mapping.

    Args:
        mapping: The transform mapping to generate an expression for
        model_id: Model ID from config (e.g., "L-06")
        sample_value: Optional sample source value for context
        trace: Optional Langfuse trace metadata

    Returns:
        GeneratedExpression with the generated JSONata and metadata
    """
    model_config = MODELS.get(model_id)
    if not model_config:
        raise ValueError(f"Unknown model ID: {model_id}")

    user_prompt = build_user_prompt(mapping, sample_value)

    # Build kwargs for generate_text
    kwargs = {
        "prompt": user_prompt,
        "model": model_config["model_id"],
        "system": SYSTEM_PROMPT,
        "temperature": LLM_TEMPERATURE,
        "max_tokens": LLM_MAX_TOKENS,
        "json_mode": True,  # Request JSON output
    }

    # Add reasoning effort for reasoning models
    if model_config["provider"] == "openai" and "gpt-5" in model_config["model_id"]:
        kwargs["reasoning_effort"] = LLM_REASONING_EFFORT
    # v2 (Gateway): every model receives the same reasoning effort
    if model_config["provider"] == "gateway":
        kwargs["reasoning_effort"] = LLM_REASONING_EFFORT

    if trace:
        kwargs["trace"] = trace

    start_time = time.time()
    result = generate_text(**kwargs)
    elapsed_time = time.time() - start_time

    # Parse the response
    return _parse_response(result.text, mapping, result.cost_usd, elapsed_time)


def _parse_response(response: str, mapping: TransformMapping, cost_usd: float, time_seconds: float) -> GeneratedExpression:
    """
    Parse LLM response into GeneratedExpression.

    Handles markdown code blocks like exp1.
    """
    # Try to extract JSON from markdown code blocks (```json ... ```)
    # First try complete code fence
    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", response)
    if json_match:
        json_str = json_match.group(1)
    else:
        # Handle truncated code-fenced response (no closing ```)
        truncated_match = re.search(r"```(?:json)?\s*([\s\S]*)", response)
        if truncated_match:
            json_str = truncated_match.group(1).strip()
        else:
            # Fall back to raw response
            json_str = response.strip()

    try:
        parsed = json.loads(json_str)
        return GeneratedExpression(
            source_field=mapping.source_field,
            target_field=mapping.target_field,
            jsonata_expression=parsed.get("jsonata_expression", ""),
            explanation=parsed.get("explanation", ""),
            assumptions=parsed.get("assumptions", []),
            confidence=parsed.get("confidence", 0),
            raw_response=response,
            cost_usd=cost_usd,
            time_seconds=time_seconds,
        )
    except json.JSONDecodeError as e:
        return GeneratedExpression(
            source_field=mapping.source_field,
            target_field=mapping.target_field,
            jsonata_expression="",
            explanation="",
            assumptions=[],
            confidence=0,
            raw_response=response,
            cost_usd=cost_usd,
            time_seconds=time_seconds,
            syntax_valid=False,
            validation_error=f"JSON parse error: {e}",
        )
