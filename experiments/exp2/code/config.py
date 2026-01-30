"""
Configuration for Experiment 2: Transform Expression Generation.

Paths, model configs, and constants.
"""

import json
from pathlib import Path

# Paths
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
REFERENCE_DIR = DATA_DIR / "reference"
EXP_DIR = Path(__file__).parent.parent
OUTPUT_DIR = EXP_DIR / "outputs"
RUNS_DIR = OUTPUT_DIR / "runs"
PROMPTS_DIR = EXP_DIR / "prompts"
FUNCTIONS_DIR = EXP_DIR / "functions"

# Ensure output directories exist
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
RUNS_DIR.mkdir(parents=True, exist_ok=True)

# Reference files (Gold-B with transform data)
PDP_GOLDB_PATH = REFERENCE_DIR / "pdp_goldb_eval.json"
CDTL_GOLDB_PATH = REFERENCE_DIR / "cdtl_goldb_eval.json"

# Database
DB_PATH = OUTPUT_DIR / "experiment.db"

# Model configurations
MODELS = {
    "L-03": {
        "id": "L-03",
        "name": "Claude Haiku 4.5",
        "model_id": "claude-haiku",
        "provider": "anthropic",
        "tier": 2,
    },
    "L-05": {
        "id": "L-05",
        "name": "Gemini Flash 3",
        "model_id": "gemini-flash",
        "provider": "google",
        "tier": 2,
    },
    "L-06": {
        "id": "L-06",
        "name": "Claude Sonnet 4.5",
        "model_id": "claude-sonnet",
        "provider": "anthropic",
        "tier": 3,
    },
    "L-08": {
        "id": "L-08",
        "name": "GPT-5.2",
        "model_id": "gpt-5.2",
        "provider": "openai",
        "tier": 3,
    },
}

# LLM settings
LLM_TEMPERATURE = 0.0
LLM_MAX_TOKENS = 2000  # Reduced - no need for huge lookup tables now
LLM_REASONING_EFFORT = "low"  # For reasoning models (GPT-5.2)

# Prompt version
PROMPT_VERSION = "v1.1"


def load_custom_functions_list() -> str:
    """Load custom functions from manifest and format for prompt injection."""
    manifest_path = FUNCTIONS_DIR / "manifest.json"
    if not manifest_path.exists():
        return "No custom functions available."

    with open(manifest_path) as f:
        manifest = json.load(f)

    lines = []
    for func in manifest.get("functions", []):
        lines.append(f"- `{func['signature']}` - {func['description']}")
        lines.append(f"  Example: `{func['example']}`")

    return "\n".join(lines)


def load_prompt(filename: str, **kwargs) -> str:
    """Load a prompt template from file and format with kwargs."""
    prompt_path = PROMPTS_DIR / filename
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt file not found: {prompt_path}")

    with open(prompt_path) as f:
        template = f.read()

    return template.format(**kwargs)


# Load prompts with custom functions injected
CUSTOM_FUNCTIONS_LIST = load_custom_functions_list()

SYSTEM_PROMPT = load_prompt(
    "system_v1.1.md",
    custom_functions=CUSTOM_FUNCTIONS_LIST,
)

# User prompt template (loaded without formatting - formatted at runtime)
USER_PROMPT_TEMPLATE = (PROMPTS_DIR / "user_v1.1.md").read_text()


# List of allowed function names for validation
ALLOWED_CUSTOM_FUNCTIONS = [
    "$countryToISO",
    "$normalizeDate",
    "$genderToText",
    "$ethnicityToText",
    "$deliveryMethodToText",
]

ALLOWED_BUILTIN_FUNCTIONS = [
    "$string", "$number", "$boolean",
    "$substring", "$trim", "$uppercase", "$lowercase",
    "$now", "$toMillis", "$fromMillis",
    "$sum", "$average", "$count",
    "$map", "$filter", "$reduce",
    "$lookup", "$join", "$split",
    "$length", "$replace", "$match",
    "$abs", "$floor", "$ceil", "$round",
    "$keys", "$values", "$merge", "$append",
    "$sort", "$reverse", "$shuffle",
    "$exists", "$type", "$assert", "$error",
]

ALLOWED_FUNCTIONS = ALLOWED_BUILTIN_FUNCTIONS + ALLOWED_CUSTOM_FUNCTIONS
