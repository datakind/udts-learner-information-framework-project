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
    _calculate_cost,
    _get_openai_client,
    _get_anthropic_client,
    get_pricing,
)


class TestModels:
    """Test model configuration."""

    def test_all_shortcuts_defined(self):
        """Verify expected model shortcuts exist."""
        expected = [
            "claude-opus", "claude-sonnet", "claude-haiku",
            "gemini-pro", "gemini-flash",
            "gpt-oss", "llama-maverick",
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
        assert _infer_provider("llama-4-maverick") == Provider.GROQ
        assert _infer_provider("meta-llama/llama-4-maverick-17b-128e-instruct") == Provider.GROQ

    def test_infer_openai(self):
        assert _infer_provider("gpt-5-mini") == Provider.OPENAI
        assert _infer_provider("gpt-5.2") == Provider.OPENAI

    def test_infer_unknown_raises(self):
        with pytest.raises(ValueError, match="Cannot infer provider"):
            _infer_provider("unknown-model-xyz")


class TestProviderConfig:
    """Test provider configuration."""

    def test_openai_compat_providers_configured(self):
        """OpenAI-compatible providers (Google, Groq, OpenAI) have config."""
        # Note: Anthropic uses native client, not OpenAI-compatible API
        expected = [Provider.GOOGLE, Provider.GROQ, Provider.OPENAI]
        for provider in expected:
            assert provider in PROVIDER_CONFIG

    def test_config_has_required_keys(self):
        """Each config has base_url and api_key_env."""
        for provider, config in PROVIDER_CONFIG.items():
            assert "base_url" in config, f"{provider} missing base_url"
            assert "api_key_env" in config, f"{provider} missing api_key_env"


class TestTokenUsage:
    """Test token usage extraction and normalization."""

    def test_token_usage_dataclass(self):
        """TokenUsage dataclass works correctly."""
        usage = TokenUsage(input_tokens=100, output_tokens=50, cached_tokens=20, total_tokens=150)
        assert usage.input_tokens == 100
        assert usage.output_tokens == 50
        assert usage.cached_tokens == 20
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
        # Llama Maverick: $0.20 input, $0.60 output, $0.10 cached
        assert PRICING["meta-llama/llama-4-maverick-17b-128e-instruct"]["cached"] == pytest.approx(0.10)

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
    """Test client creation."""

    def test_anthropic_missing_api_key_raises(self, monkeypatch):
        """Missing Anthropic API key raises ValueError."""
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        with pytest.raises(ValueError, match="Missing API key"):
            _get_anthropic_client()

    def test_openai_missing_api_key_raises(self, monkeypatch):
        """Missing OpenAI API key raises ValueError."""
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        with pytest.raises(ValueError, match="Missing API key"):
            _get_openai_client(Provider.OPENAI)

    def test_anthropic_client_created_with_key(self, mock_env):
        """Anthropic client created when key is set."""
        client = _get_anthropic_client()
        assert client.base_url.host == "api.anthropic.com"

    def test_openai_client_created_with_key(self, mock_env):
        """OpenAI client created when key is set."""
        client = _get_openai_client(Provider.OPENAI)
        assert "openai" in client.base_url.host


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
        result = generate_text("Say 'test'", model="llama-maverick", max_tokens=20)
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

    @pytest.mark.integration
    def test_openai_with_usage(self, has_openai_key):
        """OpenAI call returns usage stats."""
        from lib import generate_text
        result = generate_text("Say 'test'", model="gpt-5-mini", max_tokens=20)
        assert isinstance(result, GenerationResult)
        assert result.usage.total_tokens > 0


class TestExp1Models:
    """Integration tests for all LLM models configured in exp1.

    These tests verify that all models in experiments/exp1/code/config.py
    can be called successfully via lib/ai.py.
    """

    # Tier 2: Small LLMs
    @pytest.mark.integration
    def test_L01_claude_haiku(self, has_anthropic_key):
        """L-01: Claude Haiku 4.5"""
        from lib import generate_text
        result = generate_text("Say 'ok'", model="claude-haiku", max_tokens=10)
        assert result.text
        assert result.provider == Provider.ANTHROPIC

    @pytest.mark.integration
    def test_L02_gemini_flash(self, has_google_key):
        """L-02: Gemini Flash 3"""
        from lib import generate_text
        result = generate_text("Say 'ok'", model="gemini-flash", max_tokens=50)
        assert result.provider == Provider.GOOGLE

    @pytest.mark.integration
    def test_L03_gpt_oss(self, has_groq_key):
        """L-03: GPT OSS 120b (via Groq)

        Note: GPT-OSS is a reasoning model that uses tokens for internal
        reasoning before generating output. Requires higher max_tokens.
        See: https://console.groq.com/docs/reasoning
        """
        from lib import generate_text
        # Reasoning model needs higher token limit
        result = generate_text("Say 'ok'", model="gpt-oss", max_tokens=500)
        assert result.text
        assert result.provider == Provider.GROQ

    @pytest.mark.integration
    def test_L04_gpt_5_mini(self, has_openai_key):
        """L-04: GPT-5-mini

        Note: GPT-5 models use internal multi-pass reasoning. They need higher
        max_completion_tokens since reasoning consumes tokens before output.
        Temperature is not supported (always uses default=1).
        See: https://platform.openai.com/docs/guides/reasoning
        """
        from lib import generate_text
        # GPT-5 needs higher token limit - reasoning uses tokens before output
        result = generate_text("Say 'ok'", model="gpt-5-mini", max_tokens=500)
        assert result.text
        assert result.provider == Provider.OPENAI

    @pytest.mark.integration
    def test_L02_llama_maverick(self, has_groq_key):
        """L-02: Llama 4 Maverick (via Groq)"""
        from lib import generate_text
        result = generate_text("Say 'ok'", model="llama-maverick", max_tokens=10)
        assert result.text
        assert result.provider == Provider.GROQ

    # Tier 3: Large LLMs
    @pytest.mark.integration
    def test_L06_claude_sonnet(self, has_anthropic_key):
        """L-06: Claude Sonnet 4.5"""
        from lib import generate_text
        result = generate_text("Say 'ok'", model="claude-sonnet", max_tokens=10)
        assert result.text
        assert result.provider == Provider.ANTHROPIC

    @pytest.mark.integration
    def test_L07_claude_opus(self, has_anthropic_key):
        """L-07: Claude Opus 4.5"""
        from lib import generate_text
        result = generate_text("Say 'ok'", model="claude-opus", max_tokens=10)
        assert result.text
        assert result.provider == Provider.ANTHROPIC

    @pytest.mark.integration
    def test_L08_gemini_pro(self, has_google_key):
        """L-08: Gemini Pro 3

        Note: Gemini 3 via OpenAI compatibility may have empty response issues.
        See: https://discuss.ai.google.dev/t/gemini-3-0-pro-preview-with-empty-response-text/109818
        """
        from lib import generate_text
        result = generate_text("Say 'ok'", model="gemini-pro", max_tokens=500)
        assert result.text
        assert result.provider == Provider.GOOGLE

    @pytest.mark.integration
    def test_L09_gpt_52(self, has_openai_key):
        """L-09: GPT-5.2"""
        from lib import generate_text
        result = generate_text("Say 'ok'", model="gpt-5.2", max_tokens=10)
        assert result.text
        assert result.provider == Provider.OPENAI
