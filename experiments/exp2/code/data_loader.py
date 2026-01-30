"""
Data loader for Experiment 2.

Loads transform mappings from Gold-B reference files.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from .config import PDP_GOLDB_PATH, CDTL_GOLDB_PATH


@dataclass
class TransformMapping:
    """A field mapping that requires transformation."""
    source_field: str
    source_description: str
    target_field: str
    target_description: str
    transform_description: str
    schema: str  # "pdp" or "cdtl"


def load_transform_mappings(schema: str = "all") -> list[TransformMapping]:
    """
    Load transform mappings from Gold-B reference files.

    Args:
        schema: "pdp", "cdtl", or "all"

    Returns:
        List of TransformMapping objects where requires_transform=True
    """
    mappings = []

    if schema in ("pdp", "all"):
        mappings.extend(_load_from_goldb(PDP_GOLDB_PATH, "pdp"))

    if schema in ("cdtl", "all"):
        mappings.extend(_load_from_goldb(CDTL_GOLDB_PATH, "cdtl"))

    return mappings


def _load_from_goldb(path: Path, schema: str) -> list[TransformMapping]:
    """Load transform mappings from a Gold-B JSON file."""
    if not path.exists():
        raise FileNotFoundError(f"Gold-B file not found: {path}")

    with open(path) as f:
        data = json.load(f)

    # Gold-B structure: positive_mappings.mappings
    mappings_data = data.get("positive_mappings", {}).get("mappings", [])

    mappings = []
    for item in mappings_data:
        if item.get("requires_transform", False):
            # Get first target (most have only one)
            targets = item.get("targets", [])
            target_field = targets[0] if targets else ""

            mappings.append(TransformMapping(
                source_field=item.get("source", ""),
                source_description=item.get("source_description", ""),
                target_field=target_field,
                target_description="",  # Not in Gold-B, would need LIF lookup
                transform_description=item.get("transform_description", ""),
                schema=schema,
            ))

    return mappings
