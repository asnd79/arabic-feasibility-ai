"""Evidence provenance and freshness validation for market intelligence records.

This module deliberately validates metadata only. It does not verify that a
publisher is authoritative or that a cited source supports the recorded claim.
"""
from datetime import date, datetime, timezone
import math
from urllib.parse import urlparse


EVIDENCE_TYPES = {
    "verified_observation",
    "source_estimate",
    "technical_reference",
    "official_regulatory_reference",
    "user_input",
    "model_assumption",
    "ai_interpretation",
}
SOURCED_TYPES = {
    "verified_observation",
    "source_estimate",
    "technical_reference",
    "official_regulatory_reference",
}
ALLOWED_FIELDS = {
    "record_id",
    "source_id",
    "claim",
    "value",
    "unit",
    "geography",
    "evidence_type",
    "confidence",
    "source_url",
    "publisher",
    "publication_date",
    "retrieved_at",
    "update_frequency",
    "license_status",
    "license_terms_url",
    "methodology",
    "notes",
}


def _required_text(record, field):
    value = record.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be non-empty text.")
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"{field} cannot contain control characters.")
    return value.strip()


def _iso_date(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO 8601 date.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO 8601 date.") from exc
    if parsed.isoformat() != value:
        raise ValueError(f"{field} must use YYYY-MM-DD format.")
    return parsed


def _iso_datetime(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be an ISO 8601 datetime.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO 8601 datetime.") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone.")
    return parsed.astimezone(timezone.utc)


def validate_evidence_record(record):
    """Return a normalized copy of one evidence record or raise ValueError.

    Sourced observations and estimates require a traceable URL, publisher,
    publication date, and retrieval timestamp. Other evidence types remain
    explicitly distinguishable and must not masquerade as sourced facts.
    """
    if not isinstance(record, dict):
        raise ValueError("Evidence record must be an object.")
    if any(not isinstance(key, str) for key in record):
        raise ValueError("Evidence field names must be strings.")
    unknown = set(record) - ALLOWED_FIELDS
    if unknown:
        raise ValueError("Unsupported evidence fields: " + ", ".join(sorted(unknown)))

    normalized = dict(record)
    for field in ("record_id", "claim", "unit", "geography", "evidence_type"):
        normalized[field] = _required_text(record, field)

    if normalized["evidence_type"] not in EVIDENCE_TYPES:
        raise ValueError("Unsupported evidence_type.")
    if "source_id" in record and record["source_id"] not in (None, ""):
        if normalized["evidence_type"] not in SOURCED_TYPES:
            raise ValueError("source_id can only be attached to sourced evidence types.")
        normalized["source_id"] = _required_text(record, "source_id")
    if "value" not in record or record["value"] is None:
        raise ValueError("value is required and cannot be null.")
    if isinstance(record["value"], bool):
        raise ValueError("Boolean values are not valid evidence values.")
    if isinstance(record["value"], (int, float)):
        try:
            if not math.isfinite(float(record["value"])):
                raise ValueError("Numeric evidence values must be finite.")
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("Numeric evidence values must be finite.") from exc
    elif not isinstance(record["value"], str):
        raise ValueError("value must be text or a finite number.")

    confidence = record.get("confidence")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        raise ValueError("confidence must be a number between 0 and 1.")
    try:
        confidence = float(confidence)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("confidence must be a number between 0 and 1.") from exc
    if not math.isfinite(confidence) or not 0 <= confidence <= 1:
        raise ValueError("confidence must be a number between 0 and 1.")
    normalized["confidence"] = confidence

    for field in ("methodology", "notes"):
        if field in record and record[field] is not None:
            if not isinstance(record[field], str):
                raise ValueError(f"{field} must be text.")
            if any(ord(char) < 32 and char not in "\n\t" for char in record[field]):
                raise ValueError(f"{field} contains unsupported control characters.")

    if normalized["evidence_type"] in SOURCED_TYPES:
        source_url = _required_text(record, "source_url")
        parsed_url = urlparse(source_url)
        if (
            parsed_url.scheme not in {"http", "https"}
            or not parsed_url.hostname
            or parsed_url.username is not None
            or parsed_url.password is not None
        ):
            raise ValueError("source_url must be an absolute HTTP(S) URL without embedded credentials.")
        try:
            parsed_url.port
        except ValueError as exc:
            raise ValueError("source_url must contain a valid port.") from exc
        normalized["source_url"] = source_url
        normalized["publisher"] = _required_text(record, "publisher")
        published = _iso_date(record.get("publication_date"), "publication_date")
        retrieved = _iso_datetime(record.get("retrieved_at"), "retrieved_at")
        if published > retrieved.date():
            raise ValueError("publication_date cannot be later than the retrieval date.")
        update_frequency = _required_text(record, "update_frequency")
        normalized["update_frequency"] = update_frequency
        license_status = _required_text(record, "license_status")
        allowed_license_statuses = {
            "not_reviewed", "terms_review_required", "permission_required",
            "open_license_verified", "restricted",
        }
        if license_status not in allowed_license_statuses:
            raise ValueError("license_status is unsupported.")
        if license_status == "open_license_verified" and not record.get("license_terms_url"):
            raise ValueError("license_terms_url is required when an open license is marked verified.")
        normalized["license_status"] = license_status
        if record.get("license_terms_url"):
            license_url = _required_text(record, "license_terms_url")
            parsed_license_url = urlparse(license_url)
            if (
                parsed_license_url.scheme != "https"
                or not parsed_license_url.hostname
                or parsed_license_url.username is not None
                or parsed_license_url.password is not None
            ):
                raise ValueError("license_terms_url must be an absolute HTTPS URL without embedded credentials.")
            try:
                parsed_license_url.port
            except ValueError as exc:
                raise ValueError("license_terms_url must contain a valid port.") from exc
            normalized["license_terms_url"] = license_url
    else:
        for field in ("source_url", "publisher", "publication_date", "retrieved_at"):
            if field in record and record[field] not in (None, ""):
                if field == "source_url":
                    parsed_url = urlparse(str(record[field]))
                    if (
                        parsed_url.scheme not in {"http", "https"}
                        or not parsed_url.hostname
                        or parsed_url.username is not None
                        or parsed_url.password is not None
                    ):
                        raise ValueError("source_url must be an absolute HTTP(S) URL without embedded credentials.")
                    try:
                        parsed_url.port
                    except ValueError as exc:
                        raise ValueError("source_url must contain a valid port.") from exc
                elif field == "publication_date":
                    _iso_date(record[field], field)
                elif field == "retrieved_at":
                    _iso_datetime(record[field], field)
                elif not isinstance(record[field], str):
                    raise ValueError(f"{field} must be text.")
    return normalized


def freshness_status(record, as_of=None, max_age_days=365):
    """Classify a validated record as current, stale, or not source-dated."""
    normalized = validate_evidence_record(record)
    if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or max_age_days < 0:
        raise ValueError("max_age_days must be a non-negative integer.")
    if as_of is None:
        as_of = datetime.now(timezone.utc).date()
    elif isinstance(as_of, datetime):
        as_of = as_of.date()
    elif not isinstance(as_of, date):
        raise ValueError("as_of must be a date or datetime.")
    if normalized["evidence_type"] not in SOURCED_TYPES:
        return "not_source_dated"
    published = _iso_date(normalized["publication_date"], "publication_date")
    if published > as_of:
        raise ValueError("publication_date cannot be in the future relative to as_of.")
    retrieved = _iso_datetime(normalized["retrieved_at"], "retrieved_at").date()
    if retrieved > as_of:
        raise ValueError("retrieved_at cannot be in the future relative to as_of.")
    # Retrieval is an audit timestamp, not evidence of dataset recency. A
    # stale publication does not become current merely because it was
    # downloaded again today.
    publication_age_days = (as_of - published).days
    return "stale" if publication_age_days > max_age_days else "current"
