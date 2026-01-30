"""
Data loading utilities for Experiment 1.

Loads schemas, gold evaluation data, and LIF target fields.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from .config import (
    PDP_GOLD_EVAL, CDTL_GOLD_EVAL, LIF_FIELDS,
    PDP_GOLDB_EVAL, CDTL_GOLDB_EVAL,
    PDP_SCHEMA, CDTL_SCHEMA, LIF_SCHEMA,
    PDP_SILVER, CDTL_SILVER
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
class SilverMapping:
    """Silver (Opus-generated) mapping with type and transform data.

    Used as oracle for evaluating type classification and transform detection.
    """
    source: str
    source_description: str
    mapping_type: str  # CLEAN_MATCH, SPLIT, MERGE, NO_MATCH
    targets: list[str]  # Empty list for NO_MATCH
    requires_transform: bool
    transform_description: str | None
    confidence: int  # 1-5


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


def load_gold_eval(schema: str = "pdp", reference: str = "gold") -> GoldEvalData:
    """Load gold evaluation data for a schema.

    Args:
        schema: "pdp" or "cdtl"
        reference: "gold" (original) or "goldb" (enhanced with Tara verification)

    Returns:
        GoldEvalData with positive mappings and invalid targets
    """
    if reference == "goldb":
        path = PDP_GOLDB_EVAL if schema == "pdp" else CDTL_GOLDB_EVAL
    else:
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


def format_all_sources_for_prompt(source_fields: list[SourceField]) -> str:
    """Format ALL source fields for batch mapping prompt.

    Returns a string listing all source fields with descriptions,
    suitable for batch mapping where all fields are sent in one call.
    """
    lines = []
    for f in source_fields:
        desc = f.description[:100] + "..." if len(f.description) > 100 else f.description
        lines.append(f"- {f.name}: {desc}")
    return "\n".join(lines)


def get_lif_field_keys(lif_fields: list[LIFField]) -> set[str]:
    """Get set of all valid LIF field keys."""
    return {f.key for f in lif_fields}


def load_silver_data(schema: str = "pdp") -> list[SilverMapping]:
    """Load silver (Opus-generated) mappings for type/transform evaluation.

    Args:
        schema: "pdp" or "cdtl"

    Returns:
        List of SilverMapping objects for all source fields
    """
    path = PDP_SILVER if schema == "pdp" else CDTL_SILVER
    data = load_json(path)

    mappings = []
    for m in data["mappings"]:
        # Parse target_fields - handle both string "NO_MATCH" and list
        targets = m.get("target_fields", [])
        if isinstance(targets, str):
            targets = [] if targets == "NO_MATCH" else [targets]

        mappings.append(SilverMapping(
            source=m["source_field"],
            source_description=m.get("source_description", ""),
            mapping_type=m["mapping_type"],
            targets=targets,
            requires_transform=m.get("requires_transform", False),
            transform_description=m.get("transform_description"),
            confidence=m.get("confidence", 0)
        ))

    return mappings


def get_silver_mapping_dict(silver_data: list[SilverMapping]) -> dict[str, SilverMapping]:
    """Create lookup dict from source field name to silver mapping."""
    return {m.source: m for m in silver_data}


def load_goldb_tier2_data(schema: str = "pdp") -> list[SilverMapping]:
    """Load Gold-B data for type/transform evaluation.

    Gold-B = Silver (complete) + Tara's verification/corrections.
    This should be used instead of raw silver for tier2 evaluation.

    Args:
        schema: "pdp" or "cdtl"

    Returns:
        List of SilverMapping objects (reuses same class as silver)
    """
    path = PDP_GOLDB_EVAL if schema == "pdp" else CDTL_GOLDB_EVAL
    data = load_json(path)

    mappings = []

    # Build lookup of sources that have positive mappings
    positive_sources = set()
    for m in data["positive_mappings"]["mappings"]:
        source = m["source"]
        positive_sources.add(source)

        targets = m.get("targets", [])
        if isinstance(targets, str):
            targets = [targets] if targets != "NO_MATCH" else []

        mappings.append(SilverMapping(
            source=source,
            source_description=m.get("source_description", ""),
            mapping_type=m["mapping_type"],
            targets=targets,
            requires_transform=m.get("requires_transform", False),
            transform_description=m.get("transform_description"),
            confidence=0  # Gold-B doesn't have confidence scores
        ))

    # For completeness, we need all source fields including NO_MATCH
    # Load from the original silver to get all fields, then override with Gold-B
    silver_path = PDP_SILVER if schema == "pdp" else CDTL_SILVER
    silver_data = load_json(silver_path)

    for m in silver_data["mappings"]:
        source = m["source_field"]
        if source not in positive_sources:
            # This source is NO_MATCH in Gold-B
            mappings.append(SilverMapping(
                source=source,
                source_description=m.get("source_description", ""),
                mapping_type="NO_MATCH",
                targets=[],
                requires_transform=False,
                transform_description=None,
                confidence=0
            ))

    return mappings


def get_goldb_mapping_dict(schema: str = "pdp") -> dict[str, SilverMapping]:
    """Load Gold-B data and return as lookup dict."""
    return {m.source: m for m in load_goldb_tier2_data(schema)}


# =============================================================================
# Target-to-Source (T2S) Data Structures and Functions
# =============================================================================

@dataclass
class T2SGoldMapping:
    """Gold mapping from target to source(s) - inverted direction."""
    target: str
    target_description: str
    sources: list[str]
    mapping_type: str


@dataclass
class T2SGoldEvalData:
    """Target-to-source gold evaluation data."""
    source_schema: str
    positive_mappings: list[T2SGoldMapping]  # LIF targets with verified sources
    unmapped_targets: set[str]  # LIF targets with no source (invalid for source prediction)
    all_valid_sources: set[str]  # All valid source field names


def format_source_fields_for_prompt(source_fields: list[SourceField]) -> str:
    """Format source fields for inclusion in target-to-source LLM prompt.

    Returns a string listing all source field names with descriptions.
    """
    lines = []
    for f in source_fields:
        desc = f.description[:100] + "..." if len(f.description) > 100 else f.description
        lines.append(f"- {f.name}: {desc}")
    return "\n".join(lines)


def get_source_field_names(source_fields: list[SourceField]) -> set[str]:
    """Get set of all valid source field names."""
    return {f.name for f in source_fields}


def build_t2s_gold_eval(
    gold_eval: GoldEvalData,
    lif_fields: list[LIFField],
    source_fields: list[SourceField]
) -> T2SGoldEvalData:
    """Build target-to-source gold evaluation data from source-to-target gold.

    Transforms source→target mappings into target→source mappings.

    Args:
        gold_eval: Original gold evaluation data (source→target)
        lif_fields: All LIF fields
        source_fields: All source fields

    Returns:
        T2SGoldEvalData for evaluating target-to-source predictions
    """
    # Build reverse lookup: target → list of (source, mapping_type)
    target_to_sources: dict[str, list[tuple[str, str]]] = {}
    for m in gold_eval.positive_mappings:
        for target in m.targets:
            if target not in target_to_sources:
                target_to_sources[target] = []
            target_to_sources[target].append((m.source, m.mapping_type))

    # Build reverse mappings
    reverse_mappings = []
    lif_by_key = {f.key: f for f in lif_fields}

    for target, sources_info in target_to_sources.items():
        lif_field = lif_by_key.get(target)
        desc = lif_field.description if lif_field else ""

        # Determine mapping type for the reverse direction:
        # - If multiple sources map to this target, it's a MERGE (from target's perspective)
        # - If one source maps to multiple targets (SPLIT), this target is part of a split
        # - Otherwise, it's a CLEAN_MATCH
        if len(sources_info) > 1:
            mapping_type = "MERGE"
        else:
            # Keep original type (CLEAN_MATCH or SPLIT)
            mapping_type = sources_info[0][1]

        reverse_mappings.append(T2SGoldMapping(
            target=target,
            target_description=desc,
            sources=[s[0] for s in sources_info],
            mapping_type=mapping_type
        ))

    # Targets that have no source mapping (from invalid_targets in gold)
    unmapped_targets = gold_eval.invalid_targets

    # All valid source names
    all_valid_sources = get_source_field_names(source_fields)

    return T2SGoldEvalData(
        source_schema=gold_eval.source_schema,
        positive_mappings=reverse_mappings,
        unmapped_targets=unmapped_targets,
        all_valid_sources=all_valid_sources
    )


def get_t2s_gold_mapping_dict(t2s_gold: T2SGoldEvalData) -> dict[str, T2SGoldMapping]:
    """Create lookup dict from target field name to T2S gold mapping."""
    return {m.target: m for m in t2s_gold.positive_mappings}
