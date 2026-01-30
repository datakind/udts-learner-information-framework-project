"""Configuration for silver dataset generation."""

import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).parent.parent.parent.parent / ".env")

# Paths
ROOT_DIR = Path(__file__).parent.parent.parent.parent
DATA_DIR = ROOT_DIR / "data"
PROCESSED_DIR = DATA_DIR / "processed"
REFERENCE_DIR = DATA_DIR / "reference"
SILVER_OUTPUT_DIR = DATA_DIR / "silver"
PROMPTS_DIR = Path(__file__).parent.parent / "prompts"

# Source schemas (PDP: 141 fields, CDTL: 139 fields)
SOURCE_SCHEMAS = {
    "pdp": PROCESSED_DIR / "pdp_schema.json",
    "cdtl": PROCESSED_DIR / "cdtl_schema.json",
}

# Target schema (LIF: 521 fields)
LIF_FIELDS_PATH = REFERENCE_DIR / "lif_fields.json"

# Prompt files (field-by-field)
SYSTEM_PROMPT_PATH = PROMPTS_DIR / "system_v1.0.txt"
USER_PROMPT_PATH = PROMPTS_DIR / "user_v1.0.txt"

# Prompt files (batch)
BATCH_SYSTEM_PROMPT_PATH = PROMPTS_DIR / "system_v1.0_batch.txt"
BATCH_USER_PROMPT_PATH = PROMPTS_DIR / "user_v1.0_batch.txt"

# Model configuration
MODEL = "claude-opus-4-5-20251101"
TEMPERATURE = 0.0
MAX_TOKENS = 500
BATCH_MAX_TOKENS = 16000  # For batch mode (~113 tokens per field)

# Retry configuration
MAX_RETRIES = 3
RETRY_BACKOFF_SECONDS = [1, 2, 4]

# Parallel processing
MAX_PARALLEL = 5

SourceType = Literal["pdp", "cdtl"]


def get_source_schema_path(source: SourceType) -> Path:
    """Get schema path for a source."""
    if source not in SOURCE_SCHEMAS:
        raise ValueError(f"Unknown source: {source}. Must be one of: {list(SOURCE_SCHEMAS.keys())}")
    return SOURCE_SCHEMAS[source]


def get_output_paths(source: SourceType, batch: bool = False) -> tuple[Path, Path, Path]:
    """Get output paths for a source.

    Args:
        source: Source schema (pdp or cdtl)
        batch: If True, use batch-specific filenames

    Returns: (json_path, csv_path, log_path)
    """
    suffix = "_batch" if batch else ""
    return (
        SILVER_OUTPUT_DIR / f"{source}_silver{suffix}.json",
        SILVER_OUTPUT_DIR / f"{source}_silver{suffix}.csv",
        SILVER_OUTPUT_DIR / f"{source}_silver{suffix}_log.json",
    )


def get_api_key() -> str:
    """Get Anthropic API key from environment."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise ValueError("ANTHROPIC_API_KEY environment variable not set")
    return key
