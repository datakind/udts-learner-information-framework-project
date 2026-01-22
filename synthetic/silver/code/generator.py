"""
Inverted silver dataset generation using lib/ai.py.

v2.0 Inverted Approach:
- System prompt contains all SOURCE fields (PDP/CDTL) - cached for efficiency
- Iterate over all LIF TARGET fields (521 fields)
- For each LIF field, ask: "Which source field(s) map to this?"
- Transpose results to source-centric format (same as v1.0 output)
- Derive NO_MATCH for source fields not mentioned by any LIF field

Benefits:
- Smaller search space per query (141 source fields vs 521 LIF fields)
- Source fields cached in system prompt (Anthropic prompt caching)
- Should improve precision by reducing search space
"""

import json
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any

# Add project root to path for lib imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from lib.ai import generate_text, flush_traces, TraceMetadata
from . import config
from .config import SourceType


def load_schemas(source: SourceType) -> tuple[list[dict], list[dict]]:
    """Load source schema and LIF fields from data files."""
    source_path = config.get_source_schema_path(source)
    with open(source_path) as f:
        source_data = json.load(f)
    with open(config.LIF_FIELDS_PATH) as f:
        lif_data = json.load(f)
    return source_data["fields"], lif_data["fields"]


def format_source_fields(source_fields: list[dict]) -> str:
    """Format source fields for the system prompt (this gets cached)."""
    lines = []
    for field in source_fields:
        name = field.get("field", "")
        full_path = field.get("full_path", name)
        schema = field.get("schema", "")
        desc = field.get("description", "No description")
        if schema:
            lines.append(f"- `{name}` [Path: {full_path}, Schema: {schema}]: {desc}")
        else:
            lines.append(f"- `{name}` [Path: {full_path}]: {desc}")
    return "\n".join(lines)


def build_source_field_set(source_fields: list[dict]) -> set[str]:
    """Build a set of valid source field names for validation."""
    return {field["field"] for field in source_fields if "field" in field}


def build_source_lookup(source_fields: list[dict]) -> dict[str, dict]:
    """Build a lookup dict from source field name to field metadata."""
    return {field["field"]: field for field in source_fields if "field" in field}


def build_lif_lookup(lif_fields: list[dict]) -> dict[str, dict]:
    """Build a lookup dict from LIF field key to field metadata."""
    return {field["key"]: field for field in lif_fields if "key" in field}


def build_system_prompt(source_fields: list[dict]) -> str:
    """Build the system prompt with source fields (this gets cached).

    Note: source_name is NOT included here to maximize cache efficiency.
    The source context is provided in the user prompt instead.
    """
    template = config.SYSTEM_PROMPT_PATH.read_text()
    source_formatted = format_source_fields(source_fields)
    return template.replace("{source_fields}", source_formatted)


def build_user_prompt(lif_field: dict, source: SourceType) -> str:
    """Build the user prompt for a single LIF target field."""
    template = config.USER_PROMPT_PATH.read_text()
    source_name = source.upper()
    return (
        template
        .replace("{source_name}", source_name)
        .replace("{target_key}", lif_field.get("key", ""))
        .replace("{target_schema}", lif_field.get("schema", ""))
        .replace("{target_field}", lif_field.get("field", ""))
        .replace("{target_description}", lif_field.get("description", "No description"))
    )


def validate_response(response: dict, valid_sources: set[str]) -> tuple[bool, str]:
    """Validate the model response against schema requirements."""
    required_fields = [
        "target_field",
        "mapping_type",
        "source_fields",
        "requires_transform",
        "confidence",
        "reasoning",
    ]

    for f in required_fields:
        if f not in response:
            return False, f"Missing required field: {f}"

    valid_types = {"CLEAN_MATCH", "SPLIT", "MERGE", "NO_MATCH"}
    if response["mapping_type"] not in valid_types:
        return False, f"Invalid mapping_type: {response['mapping_type']}"

    source_fields = response["source_fields"]
    if response["mapping_type"] == "NO_MATCH":
        if source_fields != "NO_MATCH":
            return False, "NO_MATCH type must have source_fields='NO_MATCH'"
    else:
        if not isinstance(source_fields, list) or len(source_fields) == 0:
            return False, "source_fields must be a non-empty list for matches"
        for sf in source_fields:
            if sf not in valid_sources:
                return False, f"Invalid source field: {sf}"

    if not isinstance(response["confidence"], int) or not 1 <= response["confidence"] <= 5:
        return False, f"Confidence must be int 1-5, got: {response['confidence']}"

    return True, ""


def generate_mapping(
    system_prompt: str,
    lif_field: dict,
    valid_sources: set[str],
    run_id: str,
    source: SourceType = "pdp",
    cache_system: bool = True,
) -> dict[str, Any]:
    """Generate mapping for a single LIF target field with retry logic."""
    user_prompt = build_user_prompt(lif_field, source)
    last_error = None

    for attempt in range(config.MAX_RETRIES):
        try:
            start_time = time.time()

            # Use lib/ai.py with caching and tracing
            result = generate_text(
                prompt=user_prompt,
                model="claude-opus",
                system=system_prompt,
                temperature=config.TEMPERATURE,
                max_tokens=config.MAX_TOKENS,
                cache_system=cache_system,
                trace=TraceMetadata(
                    name=f"{source}-silver-inverted",
                    session_id=run_id,
                    tags=["silver", "schema-mapping", "inverted", source],
                    metadata={
                        "source": source,
                        "target_field": lif_field.get("key", ""),
                        "attempt": attempt + 1,
                    },
                ),
            )

            latency_ms = int((time.time() - start_time) * 1000)
            raw_text = result.text

            # Strip markdown code blocks if present
            text_to_parse = raw_text.strip()
            if text_to_parse.startswith("```"):
                lines = text_to_parse.split("\n")
                lines = lines[1:]
                if lines and lines[-1].strip() == "```":
                    lines = lines[:-1]
                text_to_parse = "\n".join(lines)

            parsed = json.loads(text_to_parse)

            valid, error = validate_response(parsed, valid_sources)
            if not valid:
                raise ValueError(f"Validation failed: {error}")

            return {
                **parsed,
                "target_key": lif_field.get("key", ""),
                "target_schema": lif_field.get("schema", ""),
                "target_field_name": lif_field.get("field", ""),
                "target_description": lif_field.get("description", ""),
                "model": result.model,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "input_tokens": result.usage.input_tokens,
                "output_tokens": result.usage.output_tokens,
                "cached_tokens": result.usage.cached_tokens,
                "latency_ms": latency_ms,
                "cost_usd": result.cost_usd,
            }

        except json.JSONDecodeError as e:
            last_error = f"JSON parse error: {e}\nRaw: {raw_text[:200] if 'raw_text' in dir() else 'N/A'}"
        except ValueError as e:
            last_error = str(e)
        except Exception as e:
            last_error = f"Unexpected error: {e}"

        if attempt < config.MAX_RETRIES - 1:
            time.sleep(config.RETRY_BACKOFF_SECONDS[attempt])

    return {
        "target_key": lif_field.get("key", ""),
        "target_schema": lif_field.get("schema", ""),
        "target_field_name": lif_field.get("field", ""),
        "target_description": lif_field.get("description", ""),
        "error": last_error,
        "model": config.MODEL,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def transpose_results(
    inverted_results: list[dict],
    source_fields: list[dict],
    source_lookup: dict[str, dict],
    lif_lookup: dict[str, dict],
) -> list[dict]:
    """
    Transpose inverted results (LIF→source) to source-centric format (source→LIF).

    This converts:
        LIF.Person.firstName → PDP.first_name (CLEAN_MATCH)
        LIF.Person.fullName → [PDP.first_name, PDP.last_name] (MERGE)

    To:
        PDP.first_name → [LIF.Person.firstName, LIF.Person.fullName] (CLEAN_MATCH + contributes to MERGE)
        PDP.last_name → [LIF.Person.fullName] (contributes to MERGE)
    """
    # Group by source field
    source_to_targets: dict[str, list[dict]] = defaultdict(list)

    for inv in inverted_results:
        if "error" in inv:
            continue
        if inv["mapping_type"] == "NO_MATCH":
            continue

        source_fields_list = inv["source_fields"]
        if isinstance(source_fields_list, str):
            continue  # Skip "NO_MATCH" strings

        for src_field in source_fields_list:
            source_to_targets[src_field].append({
                "target_key": inv["target_key"],
                "target_schema": inv["target_schema"],
                "target_field_name": inv["target_field_name"],
                "target_description": inv["target_description"],
                "inverted_mapping_type": inv["mapping_type"],
                "requires_transform": inv["requires_transform"],
                "transform_description": inv.get("transform_description"),
                "confidence": inv["confidence"],
                "reasoning": inv["reasoning"],
            })

    # Build source-centric results
    results = []
    all_source_field_names = {f["field"] for f in source_fields}

    for src_field in all_source_field_names:
        targets = source_to_targets.get(src_field, [])
        src_info = source_lookup.get(src_field, {})

        if not targets:
            # NO_MATCH - source field has no LIF targets
            results.append({
                "source_field": src_field,
                "source_full_path": src_info.get("full_path", src_field),
                "source_schema": src_info.get("schema", ""),
                "source_description": src_info.get("description", ""),
                "mapping_type": "NO_MATCH",
                "target_fields": "NO_MATCH",
                "requires_transform": False,
                "transform_description": None,
                "confidence": 5,  # High confidence for derived NO_MATCH
                "reasoning": "No LIF field maps to this source field (derived from inverted mapping)",
                "verified": False,
                "verification_agrees": None,
            })
        elif len(targets) == 1:
            # Single target - determine type based on inverted mapping type
            t = targets[0]
            inv_type = t["inverted_mapping_type"]

            # Map inverted types to source-centric types
            if inv_type == "MERGE":
                # This source is ONE OF multiple sources contributing to a target
                mapping_type = "MERGE"
            elif inv_type == "SPLIT":
                # This should be rare from inverted - means source splits to multiple targets
                # but we only see one target here, so treat as CLEAN_MATCH
                mapping_type = "CLEAN_MATCH"
            else:
                mapping_type = "CLEAN_MATCH"

            results.append({
                "source_field": src_field,
                "source_full_path": src_info.get("full_path", src_field),
                "source_schema": src_info.get("schema", ""),
                "source_description": src_info.get("description", ""),
                "mapping_type": mapping_type,
                "target_fields": [t["target_key"]],
                "requires_transform": t["requires_transform"],
                "transform_description": t["transform_description"],
                "confidence": t["confidence"],
                "reasoning": t["reasoning"],
                "verified": False,
                "verification_agrees": None,
            })
        else:
            # Multiple targets - this is a SPLIT (one source → multiple targets)
            # Aggregate transform info
            any_transform = any(t["requires_transform"] for t in targets)
            transform_descs = [t["transform_description"] for t in targets if t["transform_description"]]
            min_confidence = min(t["confidence"] for t in targets)

            results.append({
                "source_field": src_field,
                "source_full_path": src_info.get("full_path", src_field),
                "source_schema": src_info.get("schema", ""),
                "source_description": src_info.get("description", ""),
                "mapping_type": "SPLIT",
                "target_fields": [t["target_key"] for t in targets],
                "requires_transform": any_transform,
                "transform_description": "; ".join(transform_descs) if transform_descs else None,
                "confidence": min_confidence,
                "reasoning": f"Source splits to {len(targets)} LIF targets",
                "verified": False,
                "verification_agrees": None,
            })

    # Sort by source field name for consistent output
    results.sort(key=lambda x: x["source_field"])
    return results


def save_results(
    source: SourceType,
    transposed_results: list[dict],
    inverted_results: list[dict],
    started_at: str,
    json_path,
    csv_path,
    log_path,
    lif_lookup: dict[str, dict] | None = None,
):
    """Save transposed results to JSON and CSV (source-centric format)."""
    import csv as csv_module

    # Save main results (source-centric, same format as v1.0)
    dataset = {
        "schema": f"{source}_silver",
        "source": source,
        "version": "2.0-inverted",
        "generated_at": started_at,
        "model": config.MODEL,
        "approach": "inverted",
        "description": "Generated by iterating LIF targets and asking which source fields map. Transposed to source-centric format.",
        "mapping_count": len([r for r in transposed_results if r["mapping_type"] != "NO_MATCH"]),
        "total_source_fields": len(transposed_results),
        "mappings": transposed_results,
    }

    with open(json_path, "w") as f:
        json.dump(dataset, f, indent=2)

    # Save CSV (source-centric)
    if transposed_results:
        lif_lookup = lif_lookup or {}
        csv_rows = []
        for r in transposed_results:
            target_fields = r["target_fields"]
            if isinstance(target_fields, list) and len(target_fields) > 0:
                target_descs = []
                target_schemas = []
                for tf in target_fields:
                    lif_info = lif_lookup.get(tf, {})
                    target_descs.append(lif_info.get("description", ""))
                    target_schemas.append(lif_info.get("schema", ""))
                target_description = "|".join(target_descs)
                target_schema = "|".join(target_schemas)
            else:
                target_description = ""
                target_schema = ""

            csv_rows.append({
                "source_field": r["source_field"],
                "source_full_path": r.get("source_full_path", r["source_field"]),
                "source_schema": r.get("source_schema", ""),
                "source_description": r.get("source_description", ""),
                "mapping_type": r["mapping_type"],
                "target_fields": "|".join(target_fields) if isinstance(target_fields, list) else target_fields,
                "target_schema": target_schema,
                "target_description": target_description,
                "requires_transform": r["requires_transform"],
                "transform_description": r.get("transform_description", ""),
                "confidence": r["confidence"],
                "reasoning": r["reasoning"],
                "verified": r["verified"],
            })
        with open(csv_path, "w", newline="") as f:
            writer = csv_module.DictWriter(f, fieldnames=csv_rows[0].keys())
            writer.writeheader()
            writer.writerows(csv_rows)

    # Also save raw inverted results for debugging/analysis
    inverted_json_path = json_path.parent / f"{source}_silver_inverted_raw.json"
    inverted_dataset = {
        "schema": f"{source}_silver_inverted_raw",
        "source": source,
        "version": "2.0-inverted",
        "generated_at": started_at,
        "model": config.MODEL,
        "description": "Raw inverted results (LIF target → source fields). For debugging.",
        "result_count": len(inverted_results),
        "results": inverted_results,
    }
    with open(inverted_json_path, "w") as f:
        json.dump(inverted_dataset, f, indent=2)


def run_generation(
    source: SourceType = "pdp",
    limit: int | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    """Run the inverted silver dataset generation for a source schema."""
    source_fields, lif_fields = load_schemas(source)
    valid_sources = build_source_field_set(source_fields)
    source_lookup = build_source_lookup(source_fields)
    lif_lookup = build_lif_lookup(lif_fields)
    system_prompt = build_system_prompt(source_fields)

    # Get output paths for this source
    json_path, csv_path, log_path = config.get_output_paths(source)

    if dry_run:
        return {
            "dry_run": True,
            "source": source,
            "approach": "inverted",
            "source_field_count": len(source_fields),
            "lif_field_count": len(lif_fields),
            "system_prompt_length": len(system_prompt),
            "system_prompt_tokens_estimate": len(system_prompt) // 4,  # rough estimate
            "sample_user_prompt": build_user_prompt(lif_fields[0], source),
            "valid_sources_count": len(valid_sources),
            "output_json": str(json_path),
            "output_csv": str(csv_path),
        }

    inverted_results = []
    completed_lif_keys = set()

    # Load existing inverted results unless --force
    inverted_json_path = json_path.parent / f"{source}_silver_inverted_raw.json"
    if not force and inverted_json_path.exists():
        with open(inverted_json_path) as f:
            existing = json.load(f)
            inverted_results = existing.get("results", [])
            # Only count successful results as completed (exclude errors)
            completed_lif_keys = {r["target_key"] for r in inverted_results if "target_key" in r and "error" not in r}
            error_count = len([r for r in inverted_results if "error" in r])
            # Remove errored results so they can be retried
            inverted_results = [r for r in inverted_results if "error" not in r]
            print(f"Resuming: {len(completed_lif_keys)} LIF fields completed, {error_count} errors to retry", flush=True)

    lif_to_process = [f for f in lif_fields if f.get("key") not in completed_lif_keys]
    if limit:
        lif_to_process = lif_to_process[:limit]

    run_id = f"{source}-silver-inverted-{datetime.now(timezone.utc).strftime('%Y-%m-%d-%H%M%S')}"
    started_at = datetime.now(timezone.utc).isoformat()
    successful = 0
    failed = 0
    no_match_count = 0
    total_input_tokens = 0
    total_output_tokens = 0
    total_cached_tokens = 0
    total_cost = 0.0
    errors = []

    progress_lock = Lock()
    completed_count = 0

    def process_lif_field(lif_field: dict, cache: bool) -> dict:
        """Process a single LIF target field."""
        nonlocal completed_count
        result = generate_mapping(system_prompt, lif_field, valid_sources, run_id, source=source, cache_system=cache)
        with progress_lock:
            completed_count += 1
            status = f"[{completed_count}/{len(lif_to_process)}]"
        if "error" in result:
            print(f"{status} {lif_field.get('key', '?')}: ERROR - {result['error'][:50]}...", flush=True)
        else:
            mapping_type = result.get("mapping_type", "?")
            source_fields = result.get("source_fields", "?")
            print(f"{status} {lif_field.get('key', '?')} <- {mapping_type}: {source_fields}", flush=True)
        return result

    def handle_result(result: dict):
        """Update stats for a completed result."""
        nonlocal successful, failed, no_match_count, total_input_tokens, total_output_tokens, total_cached_tokens, total_cost
        inverted_results.append(result)
        if "error" in result:
            failed += 1
            errors.append({"lif_field": result.get("target_key", "?"), "error": result["error"]})
        else:
            successful += 1
            if result.get("mapping_type") == "NO_MATCH":
                no_match_count += 1
            total_input_tokens += result.get("input_tokens", 0)
            total_output_tokens += result.get("output_tokens", 0)
            total_cached_tokens += result.get("cached_tokens", 0)
            total_cost += result.get("cost_usd", 0)

    # Process first field sequentially to warm up cache
    if lif_to_process:
        print(f"Processing {len(lif_to_process)} LIF fields (inverted approach)...", flush=True)
        print(f"Source fields ({len(source_fields)}) cached in system prompt.", flush=True)
        print("Warming cache with first field...", flush=True)
        first_result = process_lif_field(lif_to_process[0], cache=True)
        handle_result(first_result)
        remaining_fields = lif_to_process[1:]
    else:
        remaining_fields = []

    # Process remaining fields in parallel
    if remaining_fields:
        print(f"Processing {len(remaining_fields)} remaining LIF fields with {config.MAX_PARALLEL} parallel workers...", flush=True)
        with ThreadPoolExecutor(max_workers=config.MAX_PARALLEL) as executor:
            futures = {executor.submit(process_lif_field, field, True): field for field in remaining_fields}
            for future in as_completed(futures):
                result = future.result()
                handle_result(result)

    # Flush Langfuse traces
    flush_traces()

    # Transpose to source-centric format
    print("Transposing results to source-centric format...", flush=True)
    transposed_results = transpose_results(inverted_results, source_fields, source_lookup, lif_lookup)

    mapped_count = len([r for r in transposed_results if r["mapping_type"] != "NO_MATCH"])
    print(f"Transposition complete: {mapped_count} source fields have mappings, {len(transposed_results) - mapped_count} NO_MATCH", flush=True)

    # Ensure output directory exists
    config.SILVER_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Save results
    save_results(source, transposed_results, inverted_results, started_at, json_path, csv_path, log_path, lif_lookup)

    log = {
        "run_id": run_id,
        "source": source,
        "approach": "inverted",
        "model": config.MODEL,
        "prompt_version": "v2.0-inverted",
        "started_at": started_at,
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "lif_fields_processed": len(lif_to_process),
        "successful": successful,
        "failed": failed,
        "no_match_from_lif": no_match_count,
        "source_fields_with_mapping": mapped_count,
        "source_fields_no_match": len(transposed_results) - mapped_count,
        "total_input_tokens": total_input_tokens,
        "total_output_tokens": total_output_tokens,
        "total_cached_tokens": total_cached_tokens,
        "cache_hit_rate": round(total_cached_tokens / max(1, total_input_tokens + total_cached_tokens), 3),
        "total_cost_usd": round(total_cost, 4),
        "errors": errors,
    }

    with open(log_path, "w") as f:
        json.dump(log, f, indent=2)

    return log
