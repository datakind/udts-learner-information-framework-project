"""
Generic AI wrapper using OpenAI-compatible endpoints.

All providers expose OpenAI-compatible APIs:
- Anthropic: https://api.anthropic.com/v1/ (docs: https://platform.claude.com/docs/en/api/openai-sdk)
- Google Gemini: https://generativelanguage.googleapis.com/v1beta/ (docs: https://ai.google.dev/gemini-api/docs/gemini-3)
- Groq: https://api.groq.com/openai/v1 (docs: https://console.groq.com/docs/openai)
- OpenAI: https://api.openai.com/v1 (native)

Token usage is normalized across providers:
- OpenAI: usage.prompt_tokens, usage.completion_tokens, usage.prompt_tokens_details.cached_tokens
- Anthropic: usage.input_tokens, usage.output_tokens, usage.cache_read_input_tokens
- Google: usage.prompt_tokens, usage.completion_tokens, usage.cached_content_token_count
- Groq: usage.prompt_tokens, usage.completion_tokens, usage.prompt_tokens_details.cached_tokens
"""

import os
from dataclasses import dataclass
from enum import Enum
from typing import Literal
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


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


# Provider configurations
PROVIDER_CONFIG = {
    Provider.ANTHROPIC: {
        "base_url": "https://api.anthropic.com/v1/",
        "api_key_env": "ANTHROPIC_API_KEY",
    },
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
    # Anthropic (https://platform.claude.com/docs/en/about-claude/models/overview)
    "claude-opus": "claude-opus-4-5-20251101",
    "claude-sonnet": "claude-sonnet-4-5-20250929",
    "claude-haiku": "claude-haiku-4-5-20251001",
    # Google Gemini 3 (https://ai.google.dev/gemini-api/docs/gemini-3)
    "gemini-pro": "gemini-3-pro-preview",
    "gemini-flash": "gemini-3-flash-preview",
    # Groq
    "gpt-oss": "openai/gpt-oss-120b",
    "llama-scout": "meta-llama/llama-4-scout-17b-16e-instruct",
    # OpenAI
    "gpt-5-mini": "gpt-5-mini",
    "gpt-5.2": "gpt-5.2",
}

# Pricing per million tokens (USD) as of January 2026
# Format: {"input": price, "output": price, "cached": price} per 1M tokens
# Sources:
#   - Anthropic: https://platform.claude.com/docs/en/about-claude/pricing
#   - Google: https://ai.google.dev/gemini-api/docs/pricing
#   - Groq: https://console.groq.com/docs/prompt-caching#pricing (50% discount on cached)
#   - OpenAI: https://platform.openai.com/docs/pricing
PRICING = {
    # Anthropic Claude 4.5
    "claude-opus-4-5-20251101": {"input": 5.00, "output": 25.00, "cached": 0.50},
    "claude-sonnet-4-5-20250929": {"input": 3.00, "output": 15.00, "cached": 0.30},
    "claude-haiku-4-5-20251001": {"input": 1.00, "output": 5.00, "cached": 0.10},
    # Google Gemini 3
    "gemini-3-pro-preview": {"input": 2.00, "output": 12.00, "cached": 0.20},
    "gemini-3-flash-preview": {"input": 0.50, "output": 3.00, "cached": 0.05},
    # Groq (fast inference) - 50% discount on cached tokens
    "openai/gpt-oss-120b": {"input": 0.15, "output": 0.60, "cached": 0.075},
    "meta-llama/llama-4-scout-17b-16e-instruct": {"input": 0.11, "output": 0.34, "cached": 0.055},
    # OpenAI
    "gpt-5-mini": {"input": 0.25, "output": 2.00, "cached": 0.025},
    "gpt-5.2": {"input": 1.75, "output": 14.00, "cached": 0.175},
}


def _get_client(provider: Provider) -> OpenAI:
    """Create OpenAI client configured for the specified provider."""
    config = PROVIDER_CONFIG[provider]
    api_key = os.getenv(config["api_key_env"])
    if not api_key:
        raise ValueError(f"Missing API key: set {config['api_key_env']} environment variable")
    return OpenAI(base_url=config["base_url"], api_key=api_key)


def _resolve_model(model: str) -> str:
    """Resolve model shortcut to full name, or return as-is if not found."""
    return MODELS.get(model, model)


def _infer_provider(model: str) -> Provider:
    """Infer provider from model name."""
    model_lower = model.lower()
    if "claude" in model_lower:
        return Provider.ANTHROPIC
    elif "gemini" in model_lower:
        return Provider.GOOGLE
    elif "gpt-oss" in model_lower or "llama" in model_lower or "scout" in model_lower:
        return Provider.GROQ
    elif "gpt-5" in model_lower:
        return Provider.OPENAI
    raise ValueError(f"Cannot infer provider for model: {model}. Specify provider explicitly.")


def _extract_usage(response, provider: Provider) -> TokenUsage:
    """
    Extract and normalize token usage from API response.

    Different providers report cached tokens differently:
    - OpenAI: usage.prompt_tokens_details.cached_tokens
    - Anthropic: usage.cache_read_input_tokens (via OpenAI-compat may vary)
    - Google: usage.cached_content_token_count
    - Groq: usage.prompt_tokens_details.cached_tokens
    """
    usage = response.usage
    if usage is None:
        return TokenUsage(input_tokens=0, output_tokens=0, cached_tokens=0, total_tokens=0)

    # Base token counts (OpenAI-compatible format)
    input_tokens = getattr(usage, "prompt_tokens", 0) or 0
    output_tokens = getattr(usage, "completion_tokens", 0) or 0
    total_tokens = getattr(usage, "total_tokens", 0) or (input_tokens + output_tokens)

    # Extract cached tokens based on provider
    cached_tokens = 0

    # Try OpenAI/Groq format: prompt_tokens_details.cached_tokens
    prompt_details = getattr(usage, "prompt_tokens_details", None)
    if prompt_details:
        cached_tokens = getattr(prompt_details, "cached_tokens", 0) or 0

    # Try Anthropic format: cache_read_input_tokens
    if cached_tokens == 0:
        cached_tokens = getattr(usage, "cache_read_input_tokens", 0) or 0

    # Try Google format: cached_content_token_count
    if cached_tokens == 0:
        cached_tokens = getattr(usage, "cached_content_token_count", 0) or 0

    return TokenUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_tokens=cached_tokens,
        total_tokens=total_tokens,
    )


def _calculate_cost(model: str, usage: TokenUsage) -> float:
    """
    Calculate cost in USD based on model pricing and token usage.

    Cached tokens are charged at the cached rate, not the input rate.
    Non-cached input tokens = input_tokens - cached_tokens
    """
    if model not in PRICING:
        return 0.0

    prices = PRICING[model]
    input_price = prices["input"]
    output_price = prices["output"]
    cached_price = prices.get("cached", input_price)  # Default to input price if no cache pricing

    # Calculate non-cached input tokens
    non_cached_input = max(0, usage.input_tokens - usage.cached_tokens)

    # Prices are per million tokens
    input_cost = (non_cached_input / 1_000_000) * input_price
    cached_cost = (usage.cached_tokens / 1_000_000) * cached_price
    output_cost = (usage.output_tokens / 1_000_000) * output_price

    return input_cost + cached_cost + output_cost


def _thinking_budget(level: str) -> int:
    """Map reasoning level to thinking token budget."""
    budgets = {
        "low": 1024,
        "medium": 8192,
        "high": 24576,
    }
    return budgets.get(level, 8192)


def generate_text(
    prompt: str,
    model: str = "claude-sonnet",
    system: str | None = None,
    provider: Provider | None = None,
    temperature: float = 0.0,
    max_tokens: int = 4096,
    reasoning: Literal["off", "low", "medium", "high"] | None = None,
) -> GenerationResult:
    """
    Generate text using any supported LLM via OpenAI-compatible API.

    Args:
        prompt: The user prompt
        model: Model name (use shortcuts like "claude-sonnet" or full names)
        system: Optional system prompt
        provider: Provider enum (auto-inferred from model if not specified)
        temperature: Sampling temperature (default 0.0 for deterministic output)
        max_tokens: Maximum tokens in response
        reasoning: Reasoning/thinking level - "off", "low", "medium", "high"
                   - Anthropic: enables extended thinking
                   - Google: maps to minimal/low/medium/high thinking levels
                   - Groq: reasoning_effort for GPT-OSS models

    Returns:
        GenerationResult with text, usage stats, and cost
    """
    resolved_model = _resolve_model(model)
    resolved_provider = provider or _infer_provider(resolved_model)
    client = _get_client(resolved_provider)

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    # Build extra params for reasoning support
    extra_body = None

    if reasoning and reasoning != "off":
        if resolved_provider == Provider.ANTHROPIC:
            # Anthropic extended thinking via extra_body
            extra_body = {"thinking": {"type": "enabled", "budget_tokens": _thinking_budget(reasoning)}}
        elif resolved_provider == Provider.GOOGLE:
            # Gemini 3 uses thinking_level: minimal, low, medium, high
            # https://ai.google.dev/gemini-api/docs/gemini-3
            thinking_level = "minimal" if reasoning == "low" else reasoning
            extra_body = {"google": {"thinking_config": {"thinking_level": thinking_level}}}
        elif resolved_provider == Provider.GROQ:
            # Groq reasoning_effort for GPT-OSS models
            extra_body = {"reasoning_effort": reasoning}

    # Build API call kwargs
    kwargs = {
        "model": resolved_model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if extra_body:
        kwargs["extra_body"] = extra_body

    response = client.chat.completions.create(**kwargs)

    # Extract results
    text = response.choices[0].message.content or ""
    usage = _extract_usage(response, resolved_provider)
    cost = _calculate_cost(resolved_model, usage)

    return GenerationResult(
        text=text,
        model=resolved_model,
        provider=resolved_provider,
        usage=usage,
        cost_usd=cost,
    )


def get_pricing(model: str | None = None) -> dict:
    """
    Get pricing information.

    Args:
        model: Specific model to get pricing for, or None for all models

    Returns:
        Dict with pricing info: {model: {"input": price, "output": price, "cached": price, "unit": "per 1M tokens"}}
    """
    if model:
        resolved = _resolve_model(model)
        if resolved in PRICING:
            prices = PRICING[resolved]
            return {resolved: {**prices, "unit": "USD per 1M tokens"}}
        return {}

    return {
        m: {**prices, "unit": "USD per 1M tokens"}
        for m, prices in PRICING.items()
    }
