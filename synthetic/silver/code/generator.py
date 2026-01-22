"""Core generation logic for silver dataset using lib/ai.py."""

import json
import sys
import time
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


def format_lif_fields(lif_fields: list[dict]) -> str:
    """Format LIF fields for the system prompt."""
    lines = []
    for field in lif_fields:
        key = field.get("key", "")
        desc = field.get("description", "No description")
        lines.append(f"- `{key}`: {desc}")
    return "\n".join(lines)


def build_lif_field_set(lif_fields: list[dict]) -> set[str]:
    """Build a set of valid LIF field keys for validation."""
    return {field["key"] for field in lif_fields if "key" in field}


def build_system_prompt(lif_fields: list[dict]) -> str:
    """Build the system prompt with LIF schema."""
    template = config.SYSTEM_PROMPT_PATH.read_text()
    lif_formatted = format_lif_fields(lif_fields)
    return template.replace("{lif_fields}", lif_formatted)


def build_user_prompt(field: dict, source: SourceType = "pdp") -> str:
    """Build the user prompt for a single source field."""
    template = config.USER_PROMPT_PATH.read_text()
    source_name = source.upper()  # PDP or CDTL
    return (
        template
        .replace("{source_name}", source_name)
        .replace("{field_name}", field["field"])
        .replace("{field_full_path}", field.get("full_path", field["field"]))
        .replace("{field_schema}", field.get("schema", ""))
        .replace("{field_description}", field.get("description", "No description provided"))
    )


def validate_response(response: dict, valid_targets: set[str]) -> tuple[bool, str]:
    """Validate the model response against schema requirements."""
    required_fields = [
        "source_field",
        "mapping_type",
        "target_fields",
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

    target_fields = response["target_fields"]
    if response["mapping_type"] == "NO_MATCH":
        if target_fields != "NO_MATCH":
            return False, "NO_MATCH type must have target_fields='NO_MATCH'"
    else:
        if not isinstance(target_fields, list) or len(target_fields) == 0:
            return False, "target_fields must be a non-empty list for matches"
        for tf in target_fields:
            if tf not in valid_targets:
                return False, f"Invalid target field: {tf}"

    if not isinstance(response["confidence"], int) or not 1 <= response["confidence"] <= 5:
        return False, f"Confidence must be int 1-5, got: {response['confidence']}"

    return True, ""


def generate_mapping(
    system_prompt: str,
    field: dict,
    valid_targets: set[str],
    run_id: str,
    source: SourceType = "pdp",
    cache_system: bool = True,
) -> dict[str, Any]:
    """Generate mapping for a single field with retry logic."""
    user_prompt = build_user_prompt(field, source)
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
                    name=f"{source}-silver-mapping",
                    session_id=run_id,
                    tags=["silver", "schema-mapping", source],
                    metadata={
                        "source": source,
                        "source_field": field["field"],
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

            valid, error = validate_response(parsed, valid_targets)
            if not valid:
                raise ValueError(f"Validation failed: {error}")

            return {
                **parsed,
                # Override source_field with full_path for consistency with gold
                "source_field": field.get("full_path", field["field"]),
                "source_description": field.get("description", ""),
                "model": result.model,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "input_tokens": result.usage.input_tokens,
                "output_tokens": result.usage.output_tokens,
                "cached_tokens": result.usage.cached_tokens,
                "latency_ms": latency_ms,
                "cost_usd": result.cost_usd,
                "verified": False,
                "verification_agrees": None,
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
        "source_field": field.get("full_path", field["field"]),
        "source_description": field.get("description", ""),
        "error": last_error,
        "model": config.MODEL,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def save_results(
    source: SourceType,
    results: list[dict],
    started_at: str,
    json_path,
    csv_path,
):
    """Save current results to JSON and CSV (for incremental saving)."""
    import csv as csv_module

    successful_results = [r for r in results if "error" not in r]

    dataset = {
        "schema": f"{source}_silver",
        "source": source,
        "version": "1.0",
        "generated_at": started_at,
        "model": config.MODEL,
        "mapping_count": len(successful_results),
        "mappings": successful_results,
    }

    with open(json_path, "w") as f:
        json.dump(dataset, f, indent=2)

    # Save CSV
    if successful_results:
        csv_rows = []
        for r in successful_results:
            csv_rows.append({
                "source_field": r["source_field"],
                "source_description": r["source_description"],
                "mapping_type": r["mapping_type"],
                "target_fields": "|".join(r["target_fields"]) if isinstance(r["target_fields"], list) else r["target_fields"],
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


def run_generation(
    source: SourceType = "pdp",
    limit: int | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    """Run the full silver dataset generation for a source schema."""
    source_fields, lif_fields = load_schemas(source)
    valid_targets = build_lif_field_set(lif_fields)
    system_prompt = build_system_prompt(lif_fields)

    # Get output paths for this source
    json_path, csv_path, log_path = config.get_output_paths(source)

    if dry_run:
        return {
            "dry_run": True,
            "source": source,
            "source_field_count": len(source_fields),
            "lif_field_count": len(lif_fields),
            "system_prompt_length": len(system_prompt),
            "sample_user_prompt": build_user_prompt(source_fields[0], source),
            "valid_targets_count": len(valid_targets),
            "output_json": str(json_path),
            "output_csv": str(csv_path),
        }

    results = []
    completed_fields = set()

    # Load existing results unless --force
    if not force and json_path.exists():
        with open(json_path) as f:
            existing = json.load(f)
            results = existing.get("mappings", [])
            completed_fields = {r["source_field"] for r in results}
            print(f"Resuming: {len(completed_fields)} fields already completed", flush=True)

    fields_to_process = [f for f in source_fields if f["field"] not in completed_fields]
    if limit:
        fields_to_process = fields_to_process[:limit]

    run_id = f"{source}-silver-{datetime.now(timezone.utc).strftime('%Y-%m-%d-%H%M%S')}"
    started_at = datetime.now(timezone.utc).isoformat()
    successful = 0
    failed = 0
    total_input_tokens = 0
    total_output_tokens = 0
    total_cached_tokens = 0
    total_cost = 0.0
    errors = []

    progress_lock = Lock()
    completed_count = 0

    def process_field(field: dict, cache: bool) -> dict:
        """Process a single field."""
        nonlocal completed_count
        result = generate_mapping(system_prompt, field, valid_targets, run_id, source=source, cache_system=cache)
        with progress_lock:
            completed_count += 1
            status = f"[{completed_count}/{len(fields_to_process)}]"
        if "error" in result:
            print(f"{status} {field['field']}: ERROR - {result['error'][:50]}...", flush=True)
        else:
            print(f"{status} {field['field']} -> {result['mapping_type']}: {result['target_fields']}", flush=True)
        return result

    def handle_result(result: dict):
        """Update stats for a completed result and save incrementally."""
        nonlocal successful, failed, total_input_tokens, total_output_tokens, total_cached_tokens, total_cost
        results.append(result)
        if "error" in result:
            failed += 1
            errors.append({"field": result["source_field"], "error": result["error"]})
        else:
            successful += 1
            total_input_tokens += result.get("input_tokens", 0)
            total_output_tokens += result.get("output_tokens", 0)
            total_cached_tokens += result.get("cached_tokens", 0)
            total_cost += result.get("cost_usd", 0)
            # Save incrementally after each success
            save_results(source, results, started_at, json_path, csv_path)

    # Process first field sequentially to warm up cache
    if fields_to_process:
        print("Warming cache with first field...", flush=True)
        first_result = process_field(fields_to_process[0], cache=True)
        handle_result(first_result)
        remaining_fields = fields_to_process[1:]
    else:
        remaining_fields = []

    # Process remaining fields in parallel
    if remaining_fields:
        print(f"Processing {len(remaining_fields)} remaining fields with {config.MAX_PARALLEL} parallel workers...", flush=True)
        with ThreadPoolExecutor(max_workers=config.MAX_PARALLEL) as executor:
            futures = {executor.submit(process_field, field, True): field for field in remaining_fields}
            for future in as_completed(futures):
                result = future.result()
                handle_result(result)

    # Flush Langfuse traces
    flush_traces()

    # Ensure output directory exists
    config.SILVER_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Final save (in case no results were saved yet)
    save_results(source, results, started_at, json_path, csv_path)

    log = {
        "run_id": run_id,
        "source": source,
        "model": config.MODEL,
        "prompt_version": "v1.0",
        "started_at": started_at,
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "total_fields": len(fields_to_process),
        "successful": successful,
        "failed": failed,
        "total_input_tokens": total_input_tokens,
        "total_output_tokens": total_output_tokens,
        "total_cached_tokens": total_cached_tokens,
        "total_cost_usd": round(total_cost, 4),
        "errors": errors,
    }

    with open(log_path, "w") as f:
        json.dump(log, f, indent=2)

    return log
