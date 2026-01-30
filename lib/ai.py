"""
Generic AI wrapper with native client support for provider-specific features.

Providers:
- Anthropic: Native client for caching support, Langfuse via decorator
- Google Gemini: Native API for JSON mode, OpenAI-compatible for standard calls
- Groq: OpenAI-compatible API with JSON mode support
- OpenAI: Native OpenAI API with JSON mode support

Caching:
- Anthropic prompt caching requires native client with cache_control parameter
- Pass cache_system=True to cache the system prompt (must be >1024 tokens for most models)
- See: https://platform.claude.com/docs/en/build-with-claude/prompt-caching

JSON Mode:
- Pass json_mode=True to guarantee valid JSON output
- Supported: Groq, OpenAI (via response_format), Gemini (via native API)
- Not supported: Anthropic (use tool_use instead)

Tracing:
- Langfuse integration for observability (https://langfuse.com/docs/sdk/python)
- Set LANGFUSE_SECRET_KEY, LANGFUSE_PUBLIC_KEY, LANGFUSE_HOST env vars to enable
- Pass trace to generate_text() for experiment tracking
"""

import os
from dataclasses import dataclass, field
from enum import Enum
from typing import Literal

import anthropic
from google import genai
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# Langfuse tracing - enabled when env vars are set
_langfuse_enabled = bool(
    os.getenv("LANGFUSE_SECRET_KEY") and os.getenv("LANGFUSE_PUBLIC_KEY")
)

if _langfuse_enabled:
    from langfuse import Langfuse
    _langfuse = Langfuse()
else:
    _langfuse = None


@dataclass
class TraceMetadata:
    """Metadata for Langfuse tracing."""
    name: str | None = None  # Generation name (e.g., "schema-mapping")
    trace_id: str | None = None  # Custom trace ID for grouping
    session_id: str | None = None  # Session ID for multi-turn conversations
    user_id: str | None = None  # User identifier
    tags: list[str] = field(default_factory=list)  # Tags for filtering
    metadata: dict = field(default_factory=dict)  # Arbitrary metadata


class Provider(Enum):
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    GROQ = "groq"
    OPENAI = "openai"


@dataclass
class TokenUsage:
    """Normalized token usage across providers."""
    input_tokens: int
    output_tokens: int
    cached_tokens: int
    total_tokens: int


@dataclass
class GenerationResult:
    """Complete result from text generation."""
    text: str
    model: str
    provider: Provider
    usage: TokenUsage
    cost_usd: float


# Provider configurations for OpenAI-compatible APIs
PROVIDER_CONFIG = {
    Provider.GOOGLE: {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/",
        "api_key_env": "GOOGLE_API_KEY",
    },
    Provider.GROQ: {
        "base_url": "https://api.groq.com/openai/v1",
        "api_key_env": "GROQ_API_KEY",
    },
    Provider.OPENAI: {
        "base_url": "https://api.openai.com/v1",
        "api_key_env": "OPENAI_API_KEY",
    },
}

# Model shortcuts mapping to full model names
MODELS = {
    # Anthropic
    "claude-opus": "claude-opus-4-5-20251101",
    "claude-sonnet": "claude-sonnet-4-5-20250929",
    "claude-haiku": "claude-haiku-4-5-20251001",
    # Google Gemini 3
    "gemini-pro": "gemini-3-pro-preview",
    "gemini-flash": "gemini-3-flash-preview",
    # Groq
    "gpt-oss": "openai/gpt-oss-120b",
    "llama-maverick": "meta-llama/llama-4-maverick-17b-128e-instruct",
    # OpenAI (GPT-5 series uses internal reasoning, no temperature support)
    "gpt-5-mini": "gpt-5-mini",
    "gpt-5.2": "gpt-5.2",
}

# Pricing per million tokens (USD)
PRICING = {
    # Anthropic Claude 4.5
    "claude-opus-4-5-20251101": {"input": 5.00, "output": 25.00, "cached": 0.50},
    "claude-sonnet-4-5-20250929": {"input": 3.00, "output": 15.00, "cached": 0.30},
    "claude-haiku-4-5-20251001": {"input": 1.00, "output": 5.00, "cached": 0.10},
    # Google Gemini 3
    "gemini-3-pro-preview": {"input": 2.00, "output": 12.00, "cached": 0.20},
    "gemini-3-flash-preview": {"input": 0.50, "output": 3.00, "cached": 0.05},
    # Groq
    "openai/gpt-oss-120b": {"input": 0.15, "output": 0.60, "cached": 0.075},
    "meta-llama/llama-4-maverick-17b-128e-instruct": {"input": 0.20, "output": 0.60, "cached": 0.10},
    # OpenAI (GPT-5 uses internal reasoning, temperature not supported)
    "gpt-5-mini": {"input": 0.25, "output": 2.00, "cached": 0.025},
    "gpt-5.2": {"input": 1.75, "output": 14.00, "cached": 0.175},
}


def _resolve_model(model: str) -> str:
    """Resolve model shortcut to full name."""
    return MODELS.get(model, model)


def _infer_provider(model: str) -> Provider:
    """Infer provider from model name."""
    model_lower = model.lower()
    if "claude" in model_lower:
        return Provider.ANTHROPIC
    elif "gemini" in model_lower:
        return Provider.GOOGLE
    elif "gpt-oss" in model_lower or "llama" in model_lower or "maverick" in model_lower:
        return Provider.GROQ
    elif "gpt-5" in model_lower:
        return Provider.OPENAI
    raise ValueError(f"Cannot infer provider for model: {model}")


def _calculate_cost(model: str, usage: TokenUsage) -> float:
    """Calculate cost in USD based on model pricing and token usage."""
    if model not in PRICING:
        return 0.0

    prices = PRICING[model]
    non_cached_input = max(0, usage.input_tokens - usage.cached_tokens)

    input_cost = (non_cached_input / 1_000_000) * prices["input"]
    cached_cost = (usage.cached_tokens / 1_000_000) * prices.get("cached", prices["input"])
    output_cost = (usage.output_tokens / 1_000_000) * prices["output"]

    return input_cost + cached_cost + output_cost


def _get_openai_client(provider: Provider) -> OpenAI:
    """Create OpenAI client for non-Anthropic providers."""
    config = PROVIDER_CONFIG[provider]
    api_key = os.getenv(config["api_key_env"])
    if not api_key:
        raise ValueError(f"Missing API key: set {config['api_key_env']}")
    return OpenAI(base_url=config["base_url"], api_key=api_key)


def _get_anthropic_client() -> anthropic.Anthropic:
    """Create native Anthropic client."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("Missing API key: set ANTHROPIC_API_KEY")
    return anthropic.Anthropic(api_key=api_key)


def _call_anthropic(
    client: anthropic.Anthropic,
    model: str,
    prompt: str,
    system: str | None,
    temperature: float,
    max_tokens: int,
    cache_system: bool,
) -> tuple[str, TokenUsage]:
    """Call Anthropic API with native client (supports caching)."""
    # Build system message with optional caching
    system_content = None
    if system:
        if cache_system:
            system_content = [
                {"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}
            ]
        else:
            system_content = system

    kwargs = {
        "model": model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "messages": [{"role": "user", "content": prompt}],
    }
    if system_content:
        kwargs["system"] = system_content

    response = client.messages.create(**kwargs)

    # Extract usage
    usage = response.usage
    input_tokens = usage.input_tokens
    output_tokens = usage.output_tokens
    cached_tokens = getattr(usage, "cache_read_input_tokens", 0) or 0

    token_usage = TokenUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_tokens=cached_tokens,
        total_tokens=input_tokens + output_tokens,
    )

    text = response.content[0].text
    return text, token_usage


def _get_gemini_client() -> genai.Client:
    """Create native Google Gemini client."""
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("Missing API key: set GOOGLE_API_KEY")
    return genai.Client(api_key=api_key)


def _call_gemini_native(
    client: genai.Client,
    model: str,
    prompt: str,
    system: str | None,
    temperature: float,
    max_tokens: int,
    json_mode: bool = False,
) -> tuple[str, TokenUsage]:
    """Call Gemini native API with JSON mode support.

    See: https://ai.google.dev/gemini-api/docs/json-mode
    """
    from google.genai import types

    # Build config using proper type (dict doesn't work reliably)
    # temperature=0 is critical for reliable JSON mode
    config = types.GenerateContentConfig(
        max_output_tokens=max_tokens,
        temperature=temperature,
        response_mime_type="application/json" if json_mode else None,
        system_instruction=system,
    )

    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=config,
    )

    # Extract usage from response
    usage_meta = getattr(response, "usage_metadata", None)
    if usage_meta:
        input_tokens = getattr(usage_meta, "prompt_token_count", 0) or 0
        output_tokens = getattr(usage_meta, "candidates_token_count", 0) or 0
        cached_tokens = getattr(usage_meta, "cached_content_token_count", 0) or 0
    else:
        input_tokens = 0
        output_tokens = 0
        cached_tokens = 0

    token_usage = TokenUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_tokens=cached_tokens,
        total_tokens=input_tokens + output_tokens,
    )

    text = response.text or ""
    return text, token_usage


def _is_reasoning_model(model: str, provider: Provider) -> bool:
    """Check if model is a reasoning model that supports reasoning_effort."""
    # OpenAI GPT-5 series
    if model.startswith("gpt-5"):
        return True
    # Groq GPT-OSS models
    if provider == Provider.GROQ and "gpt-oss" in model:
        return True
    # Google Gemini 3 models
    if provider == Provider.GOOGLE and "gemini-3" in model:
        return True
    return False


def _call_openai_compat(
    client: OpenAI,
    model: str,
    prompt: str,
    system: str | None,
    temperature: float,
    max_tokens: int,
    provider: Provider,
    reasoning_effort: str | None,
    json_mode: bool = False,
) -> tuple[str, TokenUsage]:
    """Call OpenAI-compatible API."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    kwargs = {
        "model": model,
        "messages": messages,
    }

    # Check if this is a reasoning model
    is_reasoning = _is_reasoning_model(model, provider)

    # GPT-5 models use internal multi-pass reasoning - temperature is not supported
    # See: https://community.openai.com/t/temperature-in-gpt-5-models/1337133
    if provider == Provider.OPENAI:
        kwargs["max_completion_tokens"] = max_tokens
        if not model.startswith("gpt-5"):
            kwargs["temperature"] = temperature
    else:
        kwargs["max_tokens"] = max_tokens
        kwargs["temperature"] = temperature

    # Add reasoning parameters for reasoning models
    # See: https://platform.openai.com/docs/guides/reasoning
    # See: https://console.groq.com/docs/reasoning
    # Note: Gemini 3 thinking mode not supported via OpenAI-compatible API
    if is_reasoning and reasoning_effort:
        if provider == Provider.GOOGLE:
            # Gemini 3 thinking_level not supported in OpenAI-compatible API
            # Skip reasoning parameters for now
            pass
        else:
            kwargs["reasoning_effort"] = reasoning_effort

    # JSON mode for structured output (Groq and OpenAI only)
    # See: https://console.groq.com/docs/text-chat#json-mode-object-object
    # See: https://platform.openai.com/docs/guides/structured-outputs
    # Note: Gemini via OpenAI compat doesn't reliably support response_format
    if json_mode and provider in (Provider.GROQ, Provider.OPENAI):
        kwargs["response_format"] = {"type": "json_object"}

    response = client.chat.completions.create(**kwargs)

    # Extract usage
    usage = response.usage
    input_tokens = getattr(usage, "prompt_tokens", 0) or 0
    output_tokens = getattr(usage, "completion_tokens", 0) or 0

    # Try to get cached tokens
    cached_tokens = 0
    prompt_details = getattr(usage, "prompt_tokens_details", None)
    if prompt_details:
        cached_tokens = getattr(prompt_details, "cached_tokens", 0) or 0

    token_usage = TokenUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_tokens=cached_tokens,
        total_tokens=input_tokens + output_tokens,
    )

    text = response.choices[0].message.content or ""
    return text, token_usage


def generate_text(
    prompt: str,
    model: str = "claude-sonnet",
    system: str | None = None,
    provider: Provider | None = None,
    temperature: float = 0.0,
    max_tokens: int = 4096,
    cache_system: bool = False,
    reasoning_effort: str | None = "low",
    json_mode: bool = False,
    trace: TraceMetadata | None = None,
) -> GenerationResult:
    """
    Generate text using any supported LLM.

    Args:
        prompt: The user prompt
        model: Model name (use shortcuts like "claude-sonnet" or full names)
        system: Optional system prompt
        provider: Provider enum (auto-inferred from model if not specified)
        temperature: Sampling temperature (default 0.0)
        max_tokens: Maximum tokens in response
        cache_system: If True, cache the system prompt (Anthropic only, requires >1024 tokens)
        reasoning_effort: Reasoning effort for reasoning models (GPT-5, GPT-OSS, Gemini 3).
            Values: "low", "medium", "high". Default "low" for minimal reasoning overhead.
            Note: Gemini 3 via OpenAI compat has a bug where "medium" doesn't work.
            See: https://platform.openai.com/docs/guides/reasoning
        json_mode: If True, request JSON output format. Guarantees valid JSON for
            Groq, OpenAI, and Gemini (via native API). Not supported for Anthropic
            (use tool_use instead).
        trace: TraceMetadata for Langfuse observability

    Returns:
        GenerationResult with text, usage stats, and cost
    """
    resolved_model = _resolve_model(model)
    resolved_provider = provider or _infer_provider(resolved_model)

    # Call the appropriate API
    if resolved_provider == Provider.ANTHROPIC:
        client = _get_anthropic_client()
        text, usage = _call_anthropic(
            client, resolved_model, prompt, system, temperature, max_tokens, cache_system
        )
    elif resolved_provider == Provider.GOOGLE and json_mode:
        # Use native Gemini API for JSON mode (OpenAI compat doesn't support it reliably)
        client = _get_gemini_client()
        text, usage = _call_gemini_native(
            client, resolved_model, prompt, system, temperature, max_tokens, json_mode
        )
    else:
        client = _get_openai_client(resolved_provider)
        text, usage = _call_openai_compat(
            client, resolved_model, prompt, system, temperature, max_tokens,
            resolved_provider, reasoning_effort, json_mode
        )

    cost = _calculate_cost(resolved_model, usage)

    result = GenerationResult(
        text=text,
        model=resolved_model,
        provider=resolved_provider,
        usage=usage,
        cost_usd=cost,
    )

    # Log to Langfuse if tracing enabled
    if trace and _langfuse:
        # Truncate system prompt for logging (keep first 500 chars)
        system_for_log = system[:500] + "..." if system and len(system) > 500 else system
        input_for_log = {"system": system_for_log, "prompt": prompt} if system else prompt

        generation = _langfuse.start_generation(
            name=trace.name or "llm-call",
            model=resolved_model,
            input=input_for_log,
            metadata={
                **trace.metadata,
                "session_id": trace.session_id,
                "user_id": trace.user_id,
                "tags": trace.tags,
                "cached_tokens": usage.cached_tokens,
                "cost_usd": cost,
                "provider": resolved_provider.value,
                "cache_system": cache_system,
            },
        )
        generation.update(
            output=text,
            usage_details={
                "input": usage.input_tokens + usage.cached_tokens,  # Total input including cached
                "output": usage.output_tokens,
                "total": usage.total_tokens + usage.cached_tokens,
            },
        )
        generation.end()

    return result


def get_pricing(model: str | None = None) -> dict:
    """Get pricing information for models."""
    if model:
        resolved = _resolve_model(model)
        if resolved in PRICING:
            return {resolved: {**PRICING[resolved], "unit": "USD per 1M tokens"}}
        return {}
    return {m: {**p, "unit": "USD per 1M tokens"} for m, p in PRICING.items()}


def flush_traces() -> None:
    """Flush pending Langfuse traces. Call at end of scripts."""
    if _langfuse:
        _langfuse.flush()


def is_tracing_enabled() -> bool:
    """Check if Langfuse tracing is enabled."""
    return _langfuse_enabled
