"""Evidence provenance and study-readiness gates.

Evidence records use the canonical schema in core.evidence. This module adds
freshness, analyst review, reuse-permission, and country-tax checks. It does
not fetch sources or approve investment decisions.
"""
from datetime import date, datetime
from math import isfinite

from core.evidence import SOURCED_TYPES, freshness_status, validate_evidence_record

SUPPORTED_JURISDICTIONS = {"EG", "SA"}
REQUIRED_STUDY_SECTIONS = ("market", "technical", "operational", "legal", "financial")


def _reference_date(value):
    if value is None:
        return date.today()
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        raise ValueError("reference_date must be an ISO date, date, or datetime")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("reference_date must use YYYY-MM-DD format") from exc
    if parsed.isoformat() != value:
        raise ValueError("reference_date must use YYYY-MM-DD format")
    return parsed


def _is_safe_https_url(value):
    if not isinstance(value, str) or not value or any(
        ord(char) < 32 or char.isspace() for char in value
    ):
        return False
    from urllib.parse import urlparse
    try:
        parsed = urlparse(value)
    except ValueError:
        return False
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        return False
    try:
        parsed.port
    except ValueError:
        return False
    return True


def evaluate_evidence_record(record, reference_date=None, max_age_days=730):
    """Validate one canonical evidence record and its analyst review controls."""
    if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or not 1 <= max_age_days <= 3650:
        raise ValueError("max_age_days must be an integer between 1 and 3650")
    normalized = validate_evidence_record(record)
    today = _reference_date(reference_date)
    flags = []
    if normalized["evidence_type"] not in SOURCED_TYPES:
        flags.append("not_sourced_evidence")
    else:
        freshness = freshness_status(normalized, as_of=today, max_age_days=max_age_days)
        if freshness != "current":
            flags.append("stale_evidence")
        for field, flag in (
            ("source_access_checked", "source_access_not_checked"),
            ("methodology_reviewed", "methodology_review_required"),
            ("license_reviewed", "license_review_required"),
        ):
            if normalized.get(field) is not True:
                flags.append(flag)
        if normalized.get("license_status") not in {"open_license_verified", "permission_granted"}:
            flags.append("reuse_permission_unverified")
    return {
        "record_id": normalized["record_id"],
        "eligible": not flags,
        "status": "eligible_for_human_review" if not flags else "review_required",
        "flags": flags,
        "note": "Eligibility indicates provenance, freshness, and review completeness only; it does not prove that the source supports the claim or that the project is viable.",
    }


def validate_tax_profile(profile, reference_date=None):
    """Validate an analyst-reviewed tax profile; no country rates are defaulted."""
    if profile is None:
        return {"ready": False, "flags": ["tax_profile_not_configured"], "jurisdiction": None}
    if not isinstance(profile, dict):
        raise ValueError("tax profile must be a mapping")
    today = _reference_date(reference_date)
    flags = []
    jurisdiction = profile.get("jurisdiction")
    if not isinstance(jurisdiction, str) or jurisdiction not in SUPPORTED_JURISDICTIONS:
        flags.append("unsupported_or_missing_jurisdiction")
    rate = profile.get("tax_rate")
    if isinstance(rate, bool) or not isinstance(rate, (int, float)):
        numeric_rate = float("nan")
    else:
        try:
            numeric_rate = float(rate)
        except (TypeError, ValueError, OverflowError):
            numeric_rate = float("nan")
    if not isfinite(numeric_rate) or not 0 <= numeric_rate <= 1:
        flags.append("invalid_tax_rate")
    for field in ("tax_basis", "effective_from", "source_title", "source_publisher",
                  "source_url", "reviewed_by", "reviewed_on"):
        if not isinstance(profile.get(field), str) or not profile[field].strip():
            flags.append(f"missing_{field}")
    if not _is_safe_https_url(profile.get("source_url", "")):
        flags.append("invalid_tax_source_url")
    try:
        effective = date.fromisoformat(profile.get("effective_from", ""))
    except (TypeError, ValueError):
        effective = None
        flags.append("invalid_tax_effective_from")
    try:
        reviewed = date.fromisoformat(profile.get("reviewed_on", ""))
    except (TypeError, ValueError):
        reviewed = None
        flags.append("invalid_tax_reviewed_on")
    if effective and effective > today:
        flags.append("tax_profile_not_yet_effective")
    if reviewed and reviewed > today:
        flags.append("tax_review_date_in_future")
    if reviewed and (today - reviewed).days > 365:
        flags.append("tax_review_stale")
    return {"ready": not flags, "flags": flags, "jurisdiction": jurisdiction}


def assess_study_quality(evidence_records, tax_profile=None, section_statuses=None,
                         reference_date=None, max_evidence_age_days=730):
    """Return transparent blockers; a passed gate still requires human sign-off."""
    if not isinstance(evidence_records, (list, tuple)):
        raise ValueError("evidence_records must be a list or tuple")
    statuses = {} if section_statuses is None else section_statuses
    if not isinstance(statuses, dict):
        raise ValueError("section_statuses must be a mapping")
    evidence_results = []
    seen_record_ids = set()
    for record in evidence_records:
        result = evaluate_evidence_record(record, reference_date, max_evidence_age_days)
        if result["record_id"] in seen_record_ids:
            raise ValueError("evidence record IDs must be unique in a study quality assessment")
        seen_record_ids.add(result["record_id"])
        evidence_results.append(result)
    eligible_count = sum(1 for item in evidence_results if item["eligible"])
    coverage = eligible_count / len(evidence_results) if evidence_results else 0.0
    blockers = []
    if not evidence_results:
        blockers.append("no_evidence_records")
    if eligible_count == 0:
        blockers.append("no_eligible_evidence")
    for section in REQUIRED_STUDY_SECTIONS:
        section_status = statuses.get(section)
        if not isinstance(section_status, str) or section_status not in {"evidence_linked", "evidence_linked_review_required"}:
            blockers.append(f"{section}_section_not_reviewed")
    tax_result = validate_tax_profile(tax_profile, reference_date)
    if not tax_result["ready"]:
        blockers.append("tax_profile_not_configured")
    return {
        "investment_decision_ready": False,
        "review_gate_passed": not blockers,
        "evidence_count": len(evidence_results),
        "eligible_evidence_count": eligible_count,
        "evidence_coverage": coverage,
        "evidence_results": evidence_results,
        "tax_profile": tax_result,
        "blocking_issues": blockers,
        "decision": "human_review_required" if not blockers else "blocked_pending_evidence_and_review",
        "disclaimer": "This gate checks completeness only. It cannot certify market demand, legal compliance, tax correctness, financing approval, or investment viability.",
    }
