"""Read and query the curated source registry.

This module never downloads source data. It helps callers discover sources and
prevents unverified or unlicensed sources from being treated as ingestion-ready.
"""
import json
from pathlib import Path

from core.source_registry import validate_source_registry


DEFAULT_REGISTRY_PATH = Path(__file__).resolve().parents[1] / "data" / "source_registry.json"


def load_source_registry(path=None):
    """Load and validate a registry JSON file.

    Raises ValueError for I/O, JSON, or schema errors rather than silently
    returning an empty registry.
    """
    registry_path = Path(path) if path is not None else DEFAULT_REGISTRY_PATH
    try:
        with registry_path.open("r", encoding="utf-8") as registry_file:
            registry = json.load(registry_file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Unable to load source registry: {exc}") from exc
    return validate_source_registry(registry)


def find_sources(registry, country=None, topic=None):
    """Return source entries matching an optional country and exact topic."""
    validated = validate_source_registry(registry)
    country_filter = country.strip().upper() if isinstance(country, str) else country
    topic_filter = topic.strip().casefold() if isinstance(topic, str) else topic
    if country_filter == "":
        country_filter = None
    if topic_filter == "":
        topic_filter = None
    if country_filter is not None and (
        not isinstance(country_filter, str) or len(country_filter) != 2
    ):
        raise ValueError("country must be a two-letter country code.")
    if topic_filter is not None and not isinstance(topic_filter, str):
        raise ValueError("topic must be text.")

    matches = []
    for source in validated["sources"]:
        if country_filter is not None and source["country"] != country_filter:
            continue
        if topic_filter is not None and topic_filter not in {
            item.casefold() for item in source["topics"]
        }:
            continue
        matches.append(source)
    return matches


def get_source(registry, source_id):
    """Return one source by its stable ID, or raise KeyError."""
    if not isinstance(source_id, str) or not source_id.strip():
        raise ValueError("source_id must be non-empty text.")
    validated = validate_source_registry(registry)
    for source in validated["sources"]:
        if source["source_id"] == source_id:
            return source
    raise KeyError(source_id)


def ingestion_eligibility(source):
    """Explain whether a source meets both access and reuse gates.

    A source is eligible only after endpoint access has been tested and an
    open commercial reuse license has been verified. This is a metadata gate,
    not a legal opinion or a substitute for dataset-level review.
    """
    if not isinstance(source, dict):
        raise ValueError("source must be an object.")
    # Validate the complete source record before trusting its status flags.
    # A minimal dict with two optimistic strings must never pass the gate.
    verified_on = source.get("last_verified_on")
    if not isinstance(verified_on, str) or not verified_on.strip():
        raise ValueError("source must include last_verified_on before ingestion eligibility can be evaluated.")
    validated = validate_source_registry({
        "schema_version": "1.0",
        "registry_updated_on": verified_on,
        "sources": [source],
    })
    source = validated["sources"][0]
    reasons = []
    if source.get("endpoint_status") not in {"access_tested", "ingested"}:
        reasons.append("dataset_endpoint_not_access_tested")
    if source.get("license_status") != "open_license_verified":
        reasons.append("commercial_reuse_license_not_verified")
    return {
        "eligible": not reasons,
        "reasons": reasons,
    }


def ingestion_readiness_report(registry):
    """Return an eligibility explanation for each validated registry entry."""
    validated = validate_source_registry(registry)
    return [
        {
            "source_id": source["source_id"],
            **ingestion_eligibility(source),
        }
        for source in validated["sources"]
    ]
