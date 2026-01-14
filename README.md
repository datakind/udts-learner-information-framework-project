# Ed-Schema

AI-enabled schema mapping for the Learner Information Framework (LIF).

## Setup

```bash
# Install dependencies
uv sync

# Copy and configure API keys
cp .env.example .env
```

## Usage

```python
from lib import generate_text, get_pricing

# Generate text with any supported model
result = generate_text("Your prompt", model="claude-haiku")
print(result.text)
print(result.usage.input_tokens, result.usage.output_tokens)
print(f"Cost: ${result.cost_usd:.6f}")

# View pricing
get_pricing()
```

### Supported Models

| Shortcut | Provider | Model |
|----------|----------|-------|
| `claude-opus` | Anthropic | claude-opus-4-5-20251101 |
| `claude-sonnet` | Anthropic | claude-sonnet-4-5-20250929 |
| `claude-haiku` | Anthropic | claude-haiku-4-5-20251001 |
| `gemini-pro` | Google | gemini-3-pro-preview |
| `gemini-flash` | Google | gemini-3-flash-preview |
| `gpt-oss` | Groq | openai/gpt-oss-120b |
| `llama-70b` | Groq | llama-3.3-70b-versatile |
| `gpt-4o` | OpenAI | gpt-4o |
| `gpt-4o-mini` | OpenAI | gpt-4o-mini |

## Tests

```bash
# Run unit tests
uv run --extra dev pytest -v -m "not integration"

# Run integration tests (requires API keys)
uv run --extra dev pytest -v -m "integration"

# Run all tests
uv run --extra dev pytest -v
```

## Project Structure

```
ed-schema/
├── lib/             # Shared utilities
├── tests/           # Test suite
├── data/            # Schemas and gold mappings
├── experiments/     # Experiment code and outputs
├── scraps/          # Working documents
└── docs/            # Finalized documentation
```
