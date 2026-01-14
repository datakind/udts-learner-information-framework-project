"""Tests for lib/ai.py module."""

import pytest
from lib.ai import (
    Provider,
    MODELS,
    PRICING,
    PROVIDER_CONFIG,
    TokenUsage,
    GenerationResult,
    _resolve_model,
    _infer_provider,
    _thinking_budget,
    _extract_usage,
    _calculate_cost,
    _get_client,
    get_pricing,
)


class TestModels:
    """Test model configuration."""

    def test_all_shortcuts_defined(self):
        """Verify expected model shortcuts exist."""
        expected = [
            "claude-opus", "claude-sonnet", "claude-haiku",
            "gemini-pro", "gemini-flash",
            "gpt-oss", "llama-scout",
            "gpt-5-mini", "gpt-5.2",
        ]
        for shortcut in expected:
            assert shortcut in MODELS, f"Missing shortcut: {shortcut}"

    def test_resolve_model_shortcut(self):
        """Resolve shortcut to full model name."""
        assert _resolve_model("claude-sonnet") == "claude-sonnet-4-5-20250929"
        assert _resolve_model("gemini-flash") == "gemini-3-flash-preview"

    def test_resolve_model_passthrough(self):
        """Unknown model names pass through unchanged."""
        assert _resolve_model("custom-model-v1") == "custom-model-v1"


class TestProviderInference:
    """Test provider inference from model names."""

    def test_infer_anthropic(self):
        assert _infer_provider("claude-sonnet-4-5") == Provider.ANTHROPIC
        assert _infer_provider("claude-opus-4-5-20251101") == Provider.ANTHROPIC

    def test_infer_google(self):
        assert _infer_provider("gemini-3-pro-preview") == Provider.GOOGLE
        assert _infer_provider("gemini-flash") == Provider.GOOGLE

    def test_infer_groq(self):
        assert _infer_provider("openai/gpt-oss-120b") == Provider.GROQ
        assert _infer_provider("llama-4-scout") == Provider.GROQ
        assert _infer_provider("meta-llama/llama-4-scout-17b-16e-instruct") == Provider.GROQ

    def test_infer_openai(self):
        assert _infer_provider("gpt-5-mini") == Provider.OPENAI
        assert _infer_provider("gpt-5.2") == Provider.OPENAI

    def test_infer_unknown_raises(self):
        with pytest.raises(ValueError, match="Cannot infer provider"):
            _infer_provider("unknown-model-xyz")


class TestProviderConfig:
    """Test provider configuration."""

    def test_all_providers_configured(self):
        """Every provider has config."""
        for provider in Provider:
            assert provider in PROVIDER_CONFIG

    def test_config_has_required_keys(self):
        """Each config has base_url and api_key_env."""
        for provider, config in PROVIDER_CONFIG.items():
            assert "base_url" in config, f"{provider} missing base_url"
            assert "api_key_env" in config, f"{provider} missing api_key_env"


class TestThinkingBudget:
    """Test thinking budget mapping."""

    def test_budget_levels(self):
        assert _thinking_budget("low") == 1024
        assert _thinking_budget("medium") == 8192
        assert _thinking_budget("high") == 24576

    def test_budget_default(self):
        """Unknown level defaults to medium."""
        assert _thinking_budget("unknown") == 8192


class TestTokenUsage:
    """Test token usage extraction and normalization."""

    def test_token_usage_dataclass(self):
        """TokenUsage dataclass works correctly."""
        usage = TokenUsage(input_tokens=100, output_tokens=50, cached_tokens=20, total_tokens=150)
        assert usage.input_tokens == 100
        assert usage.output_tokens == 50
        assert usage.cached_tokens == 20
        assert usage.total_tokens == 150

    def test_extract_usage_with_none(self):
        """Handle None usage gracefully."""
        class MockResponse:
            usage = None

        usage = _extract_usage(MockResponse(), Provider.ANTHROPIC)
        assert usage.input_tokens == 0
        assert usage.output_tokens == 0
        assert usage.cached_tokens == 0
        assert usage.total_tokens == 0

    def test_extract_usage_openai_format(self):
        """Extract from OpenAI-style response."""
        class MockUsage:
            prompt_tokens = 100
            completion_tokens = 50
            total_tokens = 150
            prompt_tokens_details = None

        class MockResponse:
            usage = MockUsage()

        usage = _extract_usage(MockResponse(), Provider.OPENAI)
        assert usage.input_tokens == 100
        assert usage.output_tokens == 50
        assert usage.cached_tokens == 0
        assert usage.total_tokens == 150

    def test_extract_usage_with_cached_tokens(self):
        """Extract cached tokens from prompt_tokens_details."""
        class MockPromptDetails:
            cached_tokens = 30

        class MockUsage:
            prompt_tokens = 100
            completion_tokens = 50
            total_tokens = 150
            prompt_tokens_details = MockPromptDetails()

        class MockResponse:
            usage = MockUsage()

        usage = _extract_usage(MockResponse(), Provider.OPENAI)
        assert usage.input_tokens == 100
        assert usage.output_tokens == 50
        assert usage.cached_tokens == 30
        assert usage.total_tokens == 150


class TestPricing:
    """Test pricing configuration and cost calculation."""

    def test_all_models_have_pricing(self):
        """Every model in MODELS has pricing defined."""
        for shortcut, full_name in MODELS.items():
            assert full_name in PRICING, f"Missing pricing for {full_name} ({shortcut})"

    def test_pricing_format(self):
        """Pricing is dict with input, output, cached prices."""
        for model, pricing in PRICING.items():
            assert isinstance(pricing, dict), f"{model} pricing not a dict"
            assert "input" in pricing, f"{model} missing input price"
            assert "output" in pricing, f"{model} missing output price"
            assert "cached" in pricing, f"{model} missing cached price"
            assert all(isinstance(pricing[k], (int, float)) for k in ["input", "output", "cached"])

    def test_calculate_cost_basic(self):
        """Basic cost calculation without cached tokens."""
        usage = TokenUsage(
            input_tokens=1_000_000, output_tokens=500_000,
            cached_tokens=0, total_tokens=1_500_000
        )
        # Claude Sonnet: $3 input, $15 output per 1M tokens
        cost = _calculate_cost("claude-sonnet-4-5-20250929", usage)
        expected = 3.00 + (0.5 * 15.00)  # $3 + $7.50 = $10.50
        assert cost == pytest.approx(expected)

    def test_calculate_cost_with_cached(self):
        """Cost calculation with cached tokens."""
        usage = TokenUsage(
            input_tokens=1_000_000, output_tokens=500_000,
            cached_tokens=400_000, total_tokens=1_500_000
        )
        # Claude Sonnet: $3 input, $15 output, $0.30 cached per 1M tokens
        cost = _calculate_cost("claude-sonnet-4-5-20250929", usage)
        # Non-cached input: 600k tokens * $3/1M = $1.80
        # Cached input: 400k tokens * $0.30/1M = $0.12
        # Output: 500k tokens * $15/1M = $7.50
        expected = 1.80 + 0.12 + 7.50
        assert cost == pytest.approx(expected)

    def test_calculate_cost_small_usage(self):
        """Cost calculation with small token counts."""
        usage = TokenUsage(input_tokens=1000, output_tokens=500, cached_tokens=0, total_tokens=1500)
        # Claude Haiku: $1 input, $5 output per 1M tokens
        cost = _calculate_cost("claude-haiku-4-5-20251001", usage)
        expected = (1000 / 1_000_000) * 1.00 + (500 / 1_000_000) * 5.00
        assert cost == pytest.approx(expected)

    def test_calculate_cost_unknown_model(self):
        """Unknown model returns 0 cost."""
        usage = TokenUsage(input_tokens=1000, output_tokens=500, cached_tokens=0, total_tokens=1500)
        cost = _calculate_cost("unknown-model", usage)
        assert cost == 0.0

    def test_groq_cached_discount(self):
        """Groq cached tokens are 50% of input price."""
        # GPT OSS 120b: $0.15 input, $0.60 output, $0.075 cached
        assert PRICING["openai/gpt-oss-120b"]["cached"] == pytest.approx(0.075)
        # Llama Scout: $0.11 input, $0.34 output, $0.055 cached
        assert PRICING["meta-llama/llama-4-scout-17b-16e-instruct"]["cached"] == pytest.approx(0.055)

    def test_get_pricing_all(self):
        """Get all pricing info."""
        pricing = get_pricing()
        assert len(pricing) == len(PRICING)
        for model, info in pricing.items():
            assert "input" in info
            assert "output" in info
            assert "cached" in info
            assert "unit" in info

    def test_get_pricing_specific(self):
        """Get pricing for specific model."""
        pricing = get_pricing("claude-haiku")
        assert "claude-haiku-4-5-20251001" in pricing
        assert pricing["claude-haiku-4-5-20251001"]["input"] == 1.00
        assert pricing["claude-haiku-4-5-20251001"]["output"] == 5.00
        assert pricing["claude-haiku-4-5-20251001"]["cached"] == 0.10

    def test_get_pricing_unknown(self):
        """Unknown model returns empty dict."""
        pricing = get_pricing("unknown-model")
        assert pricing == {}


class TestGenerationResult:
    """Test GenerationResult dataclass."""

    def test_generation_result_dataclass(self):
        """GenerationResult holds all expected fields."""
        usage = TokenUsage(input_tokens=100, output_tokens=50, cached_tokens=10, total_tokens=150)
        result = GenerationResult(
            text="Hello world",
            model="claude-sonnet-4-5-20250929",
            provider=Provider.ANTHROPIC,
            usage=usage,
            cost_usd=0.001,
        )
        assert result.text == "Hello world"
        assert result.model == "claude-sonnet-4-5-20250929"
        assert result.provider == Provider.ANTHROPIC
        assert result.usage.input_tokens == 100
        assert result.usage.cached_tokens == 10
        assert result.cost_usd == 0.001


class TestClientCreation:
    """Test OpenAI client creation."""

    def test_missing_api_key_raises(self, monkeypatch):
        """Missing API key raises ValueError."""
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        with pytest.raises(ValueError, match="Missing API key"):
            _get_client(Provider.ANTHROPIC)

    def test_client_created_with_key(self, mock_env):
        """Client created when key is set."""
        client = _get_client(Provider.ANTHROPIC)
        assert client.base_url.host == "api.anthropic.com"


# Integration tests (require real API keys)
class TestIntegration:
    """Integration tests with real API calls."""

    @pytest.mark.integration
    def test_anthropic_with_usage(self, has_anthropic_key):
        """Anthropic call returns usage stats."""
        from lib import generate_text
        result = generate_text("Say 'test'", model="claude-haiku", max_tokens=20)
        assert isinstance(result, GenerationResult)
        assert result.usage.input_tokens > 0
        assert result.usage.output_tokens > 0
        assert result.cost_usd > 0

    @pytest.mark.integration
    def test_groq_with_usage(self, has_groq_key):
        """Groq call returns usage stats."""
        from lib import generate_text
        result = generate_text("Say 'test'", model="llama-scout", max_tokens=20)
        assert isinstance(result, GenerationResult)
        assert result.usage.total_tokens > 0

    @pytest.mark.integration
    def test_google_with_usage(self, has_google_key):
        """Google call returns usage stats.

        Note: Gemini 3 Flash via OpenAI compatibility has known issues with
        empty responses due to thought signature requirements.
        See: https://discuss.ai.google.dev/t/gemini-3-flash-preview-have-multiple-issue-on-openai-compatibiltiy
        """
        from lib import generate_text
        result = generate_text("Say 'test'", model="gemini-flash", max_tokens=100)
        assert isinstance(result, GenerationResult)
        # Note: Gemini 3 via OpenAI compat may return empty content
        # We just verify the call succeeds and returns a result
        assert result.usage.input_tokens > 0 or result.usage.total_tokens > 0
