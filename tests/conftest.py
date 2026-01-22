"""Pytest configuration and shared fixtures."""

import os
import pytest


@pytest.fixture
def mock_env(monkeypatch):
    """Set mock API keys for testing."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-anthropic-key")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-google-key")
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")


@pytest.fixture
def has_anthropic_key():
    """Skip if no real Anthropic key."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        pytest.skip("ANTHROPIC_API_KEY not set")


@pytest.fixture
def has_google_key():
    """Skip if no real Google key."""
    if not os.getenv("GOOGLE_API_KEY"):
        pytest.skip("GOOGLE_API_KEY not set")


@pytest.fixture
def has_groq_key():
    """Skip if no real Groq key."""
    if not os.getenv("GROQ_API_KEY"):
        pytest.skip("GROQ_API_KEY not set")


@pytest.fixture
def has_openai_key():
    """Skip if no real OpenAI key."""
    if not os.getenv("OPENAI_API_KEY"):
        pytest.skip("OPENAI_API_KEY not set")
