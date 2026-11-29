"""
Configuration for Experiment 2: Transform Expression Generation.

Paths, model configs, and constants.
"""

import json
import os
import sys
from pathlib import Path

# Model suite: "v1" (Jan 2026 official runs, default) or "v2" (Nov 2026 model refresh).
# Select with ED_SCHEMA_SUITE=v2 or the --suite flag of run_experiment.
# --suite on the command line wins: config can be imported (via the package
# __init__) before run_experiment parses its arguments.
if "--suite" in sys.argv[:-1]:
    os.environ["ED_SCHEMA_SUITE"] = sys.argv[sys.argv.index("--suite") + 1]
SUITE = os.getenv("ED_SCHEMA_SUITE", "v1")
if SUITE not in ("v1", "v2"):
    raise ValueError(f"ED_SCHEMA_SUITE must be 'v1' or 'v2', got {SUITE!r}")

# Paths
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
REFERENCE_DIR = DATA_DIR / "reference"
EXP_DIR = Path(__file__).parent.parent
OUTPUT_DIR = EXP_DIR / "outputs" if SUITE == "v1" else EXP_DIR / "outputs" / "v2"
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
V1_MODELS = {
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

# v2: same slots, newer models, all via Vercel AI Gateway with ZDR and a pinned host.
V2_MODELS = {
    "L-03": {"id": "L-03", "name": "Claude Haiku 5.5", "model_id": "claude-haiku-5.5", "provider": "gateway", "tier": 2},
    "L-05": {"id": "L-05", "name": "Gemini 3.8 Flash", "model_id": "gemini-3.8-flash", "provider": "gateway", "tier": 2},
    "L-06": {"id": "L-06", "name": "Claude Sonnet 5.5", "model_id": "claude-sonnet-5.5", "provider": "gateway", "tier": 3},
    "L-08": {"id": "L-08", "name": "GPT-6.2 Sol", "model_id": "gpt-6.2-sol", "provider": "gateway", "tier": 3},
}

MODELS = V1_MODELS if SUITE == "v1" else V2_MODELS

# LLM settings
LLM_TEMPERATURE = 0.0
LLM_MAX_TOKENS = 4096  # Sufficient for all models
LLM_REASONING_EFFORT = "low"  # For reasoning models (GPT-5.2)

# Prompt version
PROMPT_VERSION = "v1.2"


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
    "system_v1.2.md",
    custom_functions=CUSTOM_FUNCTIONS_LIST,
)

# User prompt template (loaded without formatting - formatted at runtime)
USER_PROMPT_TEMPLATE = (PROMPTS_DIR / "user_v1.2.md").read_text()


# List of allowed function names for validation
ALLOWED_CUSTOM_FUNCTIONS = [
    "$countryToISO",
    "$normalizeDate",
    "$genderToText",
    "$ethnicityToText",
    "$deliveryMethodToText",
]

# Complete list of JSONata built-in functions
# Source: https://docs.jsonata.org/overview
JSONATA_BUILTINS = {
    # String
    "$string", "$length", "$substring", "$substringBefore", "$substringAfter",
    "$uppercase", "$lowercase", "$trim", "$pad", "$contains", "$split", "$join",
    "$match", "$replace", "$eval", "$base64encode", "$base64decode",
    "$encodeUrlComponent", "$encodeUrl", "$decodeUrlComponent", "$decodeUrl",
    # Numeric
    "$number", "$abs", "$floor", "$ceil", "$round", "$power", "$sqrt",
    "$random", "$formatNumber", "$formatBase", "$formatInteger", "$parseInteger",
    # Aggregation
    "$sum", "$max", "$min", "$average",
    # Boolean
    "$boolean", "$not", "$exists",
    # Array
    "$count", "$append", "$sort", "$reverse", "$shuffle", "$distinct", "$zip",
    # Object
    "$keys", "$values", "$spread", "$merge", "$each", "$error", "$assert",
    "$type", "$lookup", "$sift",
    # Date/Time
    "$now", "$millis", "$toMillis", "$fromMillis",
    # Higher-order
    "$map", "$filter", "$single", "$reduce", "$clone",
}

ALLOWED_FUNCTIONS = JSONATA_BUILTINS | set(ALLOWED_CUSTOM_FUNCTIONS)
