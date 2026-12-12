"""Validation for the curated official-source registry.

Registry entries describe discovery and access status. They do not certify
data quality, grant reuse rights, or imply that an API has been tested.
"""
from copy import deepcopy
from datetime import date
from urllib.parse import urlparse


ENDPOINT_STATUSES = {
    "catalogued",
    "landing_page_verified",
    "api_documented_not_tested",
    "access_tested",
    "ingested",
}
LICENSE_STATUSES = {
    "not_reviewed",
    "terms_review_required",
    "permission_required",
    "open_license_verified",
    "restricted",
}
REQUIRED_SOURCE_FIELDS = {
    "source_id",
    "institution",
    "country",
    "official_domain",
    "landing_page",
    "topics",
    "access_methods",
    "endpoint_status",
    "license_status",
    "last_verified_on",
    "verification_note",
}
OPTIONAL_SOURCE_FIELDS = {"data_page", "policy_page", "update_frequency", "license_terms_url"}


def _non_empty_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be non-empty text.")
    return value.strip()


def _https_url(value, field, required=True, official_domain=None):
    if value is None and not required:
        return
    value = _non_empty_text(value, field)
    parsed = urlparse(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise ValueError(f"{field} must be an absolute HTTPS URL without embedded credentials.")
    try:
        parsed.port
    except ValueError as exc:
        raise ValueError(f"{field} must contain a valid port.") from exc
    if official_domain:
        host = parsed.hostname.lower()
        domain = official_domain.lower()
        if host != domain and not host.endswith("." + domain):
            raise ValueError(f"{field} must belong to official_domain.")


def validate_source_registry(registry):
    """Return a defensive copy of a valid registry or raise ValueError."""
    if not isinstance(registry, dict):
        raise ValueError("Registry must be an object.")
    if set(registry) != {"schema_version", "registry_updated_on", "sources"}:
        raise ValueError("Registry must contain only schema_version, registry_updated_on, and sources.")
    if registry.get("schema_version") != "1.0":
        raise ValueError("Unsupported registry schema_version.")
    try:
        updated_text = _non_empty_text(registry.get("registry_updated_on"), "registry_updated_on")
        updated = date.fromisoformat(updated_text)
    except ValueError as exc:
        raise ValueError("registry_updated_on must use YYYY-MM-DD format.") from exc
    if updated.isoformat() != updated_text:
        raise ValueError("registry_updated_on must use YYYY-MM-DD format.")

    sources = registry.get("sources")
    if not isinstance(sources, list) or not sources:
        raise ValueError("sources must be a non-empty list.")

    seen_ids = set()
    for index, source in enumerate(sources):
        prefix = f"sources[{index}]"
        if not isinstance(source, dict):
            raise ValueError(f"{prefix} must be an object.")
        missing = REQUIRED_SOURCE_FIELDS - set(source)
        unknown = set(source) - REQUIRED_SOURCE_FIELDS - OPTIONAL_SOURCE_FIELDS
        if missing:
            raise ValueError(f"{prefix} missing fields: {', '.join(sorted(missing))}.")
        if unknown:
            raise ValueError(f"{prefix} has unsupported fields: {', '.join(sorted(unknown))}.")

        source_id = _non_empty_text(source["source_id"], f"{prefix}.source_id")
        if source_id in seen_ids:
            raise ValueError(f"Duplicate source_id: {source_id}.")
        seen_ids.add(source_id)

        _non_empty_text(source["institution"], f"{prefix}.institution")
        country = _non_empty_text(source["country"], f"{prefix}.country")
        if len(country) != 2 or not country.isascii() or not country.isalpha() or country.upper() != country:
            raise ValueError(f"{prefix}.country must be a two-letter uppercase code.")

        domain = _non_empty_text(source["official_domain"], f"{prefix}.official_domain").lower()
        if "/" in domain or ":" in domain or " " in domain or "." not in domain:
            raise ValueError(f"{prefix}.official_domain must be a hostname.")

        _https_url(source["landing_page"], f"{prefix}.landing_page", official_domain=domain)
        for field in ("data_page", "policy_page"):
            if field in source:
                _https_url(source[field], f"{prefix}.{field}", required=False, official_domain=domain)

        for field in ("topics", "access_methods"):
            values = source[field]
            if not isinstance(values, list) or not values:
                raise ValueError(f"{prefix}.{field} must be a non-empty list.")
            if any(not isinstance(item, str) or not item.strip() for item in values):
                raise ValueError(f"{prefix}.{field} entries must be non-empty text.")

        endpoint_status = _non_empty_text(source["endpoint_status"], f"{prefix}.endpoint_status")
        if endpoint_status not in ENDPOINT_STATUSES:
            raise ValueError(f"{prefix}.endpoint_status is unsupported.")
        license_status = _non_empty_text(source["license_status"], f"{prefix}.license_status")
        if license_status not in LICENSE_STATUSES:
            raise ValueError(f"{prefix}.license_status is unsupported.")
        if license_status == "open_license_verified" and not source.get("license_terms_url"):
            raise ValueError(f"{prefix}.license_terms_url is required when an open license is marked verified.")
        if "license_terms_url" in source:
            _https_url(
                source["license_terms_url"],
                f"{prefix}.license_terms_url",
                required=False,
            )

        verified_text = _non_empty_text(source["last_verified_on"], f"{prefix}.last_verified_on")
        try:
            parsed_date = date.fromisoformat(verified_text)
        except ValueError as exc:
            raise ValueError(f"{prefix}.last_verified_on must use YYYY-MM-DD format.") from exc
        if parsed_date.isoformat() != verified_text:
            raise ValueError(f"{prefix}.last_verified_on must use YYYY-MM-DD format.")
        if parsed_date > updated:
            raise ValueError(f"{prefix}.last_verified_on cannot be after registry_updated_on.")

        _non_empty_text(source["verification_note"], f"{prefix}.verification_note")
        if "update_frequency" in source and source["update_frequency"] is not None:
            _non_empty_text(source["update_frequency"], f"{prefix}.update_frequency")

    return deepcopy(registry)
