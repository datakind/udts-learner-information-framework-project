"""
Data loading utilities for Experiment 1.

Loads schemas, gold evaluation data, and LIF target fields.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from .config import (
    PDP_GOLD_EVAL, CDTL_GOLD_EVAL, LIF_FIELDS,
    PDP_SCHEMA, CDTL_SCHEMA, LIF_SCHEMA
)


@dataclass
class SourceField:
    """A source schema field to be mapped."""
    name: str
    description: str


@dataclass
class GoldMapping:
    """A verified gold mapping from source to target(s)."""
    source: str
    source_description: str
    targets: list[str]
    mapping_type: str


@dataclass
class LIFField:
    """A LIF target field."""
    key: str
    schema: str
    field: str
    description: str
    has_source: bool | None


@dataclass
class GoldEvalData:
    """Complete gold evaluation dataset."""
    source_schema: str
    positive_mappings: list[GoldMapping]
    invalid_targets: set[str]
    all_valid_targets: set[str]


def load_json(path: Path) -> dict:
    """Load JSON file."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_source_schema(schema: str = "pdp") -> list[SourceField]:
    """Load source schema fields.

    Args:
        schema: "pdp" or "cdtl"

    Returns:
        List of SourceField objects
    """
    path = PDP_SCHEMA if schema == "pdp" else CDTL_SCHEMA
    data = load_json(path)

    return [
        SourceField(name=f["full_path"], description=f["description"])
        for f in data["fields"]
    ]


def load_lif_fields() -> list[LIFField]:
    """Load all LIF target fields."""
    data = load_json(LIF_FIELDS)

    return [
        LIFField(
            key=f["key"],
            schema=f["schema"],
            field=f["field"],
            description=f["description"],
            has_source=f["has_source"]
        )
        for f in data["fields"]
    ]


def load_gold_eval(schema: str = "pdp") -> GoldEvalData:
    """Load gold evaluation data for a schema.

    Args:
        schema: "pdp" or "cdtl"

    Returns:
        GoldEvalData with positive mappings and invalid targets
    """
    path = PDP_GOLD_EVAL if schema == "pdp" else CDTL_GOLD_EVAL
    data = load_json(path)

    positive_mappings = [
        GoldMapping(
            source=m["source"],
            source_description=m["source_description"],
            targets=m["targets"],
            mapping_type=m["mapping_type"]
        )
        for m in data["positive_mappings"]["mappings"]
    ]

    invalid_targets = set(data["invalid_targets"]["targets"])

    # All valid targets are those in positive mappings
    all_valid_targets = set()
    for m in positive_mappings:
        all_valid_targets.update(m.targets)

    return GoldEvalData(
        source_schema=data["source_schema"],
        positive_mappings=positive_mappings,
        invalid_targets=invalid_targets,
        all_valid_targets=all_valid_targets
    )


def get_gold_mapping_dict(gold_eval: GoldEvalData) -> dict[str, GoldMapping]:
    """Create lookup dict from source field name to gold mapping."""
    return {m.source: m for m in gold_eval.positive_mappings}


def format_lif_fields_for_prompt(lif_fields: list[LIFField]) -> str:
    """Format LIF fields for inclusion in LLM prompt.

    Returns a string listing all LIF field keys with descriptions.
    """
    lines = []
    for f in lif_fields:
        desc = f.description[:100] + "..." if len(f.description) > 100 else f.description
        lines.append(f"- {f.key}: {desc}")
    return "\n".join(lines)


def get_lif_field_keys(lif_fields: list[LIFField]) -> set[str]:
    """Get set of all valid LIF field keys."""
    return {f.key for f in lif_fields}
