"""Evidence provenance and study-readiness gates.

This module does not fetch or certify external data. It validates the evidence
metadata and human-review attestations supplied by the analyst. Passing a gate
means ready for qualified review, never automatic approval of an investment.
"""
from datetime import date
from math import isfinite
from urllib.parse import urlparse

REQUIRED_EVIDENCE_FIELDS = (
    "record_id", "title", "publisher", "url", "geography", "metric", "unit",
    "reference_period", "published_date", "retrieved_date", "license",
)
SUPPORTED_JURISDICTIONS = {"EG", "SA"}
REQUIRED_STUDY_SECTIONS = ("market", "technical", "operational", "legal", "financial")


def _as_date(name, value, flags):
    try:
        parsed = date.fromisoformat(value)
    except (TypeError, ValueError):
        flags.append(f"invalid_{name}")
        return None
    return parsed


def evaluate_evidence_record(record, reference_date=None, max_age_days=730):
    """Validate provenance and freshness; never infer that a URL is truthful."""
    if not isinstance(record, dict):
        raise ValueError("evidence record must be a mapping")
    if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or not 1 <= max_age_days <= 3650:
        raise ValueError("max_age_days must be an integer between 1 and 3650")
    today = date.today() if reference_date is None else date.fromisoformat(reference_date)
    flags = []
    for field in REQUIRED_EVIDENCE_FIELDS:
        if not isinstance(record.get(field), str) or not record[field].strip():
            flags.append(f"missing_{field}")
    raw_url = record.get("url", "")
    parsed_url = urlparse(raw_url) if isinstance(raw_url, str) else None
    if not parsed_url or parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
        flags.append("invalid_url")
    published = _as_date("published_date", record.get("published_date"), flags)
    retrieved = _as_date("retrieved_date", record.get("retrieved_date"), flags)
    if published and published > today:
        flags.append("future_published_date")
    if retrieved and retrieved > today:
        flags.append("future_retrieved_date")
    if published and (today - published).days > max_age_days:
        flags.append("stale_evidence")
    if retrieved and (today - retrieved).days > max_age_days:
        flags.append("stale_retrieval")
    for field, flag in (
        ("source_access_checked", "source_access_not_checked"),
        ("methodology_reviewed", "methodology_review_required"),
        ("license_reviewed", "license_review_required"),
    ):
        if record.get(field) is not True:
            flags.append(flag)
    eligible = not flags
    return {
        "record_id": record.get("record_id"),
        "eligible": eligible,
        "status": "eligible_for_human_review" if eligible else "review_required",
        "flags": flags,
        "published_age_days": (today - published).days if published else None,
        "retrieved_age_days": (today - retrieved).days if retrieved else None,
        "note": "Eligibility indicates metadata/review completeness only; it does not prove source accuracy or investment suitability.",
    }


def validate_tax_profile(profile, reference_date=None):
    """Validate an analyst-reviewed tax profile; no country rates are defaulted."""
    if profile is None:
        return {"ready": False, "flags": ["tax_profile_not_configured"], "jurisdiction": None}
    if not isinstance(profile, dict):
        raise ValueError("tax profile must be a mapping")
    today = date.today() if reference_date is None else date.fromisoformat(reference_date)
    flags = []
    jurisdiction = profile.get("jurisdiction")
    if jurisdiction not in SUPPORTED_JURISDICTIONS:
        flags.append("unsupported_or_missing_jurisdiction")
    rate = profile.get("tax_rate")
    if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not isfinite(float(rate)) or not 0 <= rate <= 1:
        flags.append("invalid_tax_rate")
    for field in ("tax_basis", "effective_from", "source_title", "source_publisher",
                  "source_url", "reviewed_by", "reviewed_on"):
        if not isinstance(profile.get(field), str) or not profile[field].strip():
            flags.append(f"missing_{field}")
    url = profile.get("source_url", "")
    parsed = urlparse(url) if isinstance(url, str) else None
    if not parsed or parsed.scheme not in {"http", "https"} or not parsed.netloc:
        flags.append("invalid_tax_source_url")
    effective = _as_date("tax_effective_from", profile.get("effective_from"), flags)
    reviewed = _as_date("tax_reviewed_on", profile.get("reviewed_on"), flags)
    if effective and effective > today:
        flags.append("tax_profile_not_yet_effective")
    if reviewed and reviewed > today:
        flags.append("tax_review_date_in_future")
    if reviewed and (today - reviewed).days > 365:
        flags.append("tax_review_stale")
    return {"ready": not flags, "flags": flags, "jurisdiction": jurisdiction}


def assess_study_quality(evidence_records, tax_profile=None, section_statuses=None,
                         reference_date=None, max_evidence_age_days=730):
    """Return transparent blockers for a client-facing study decision gate."""
    if not isinstance(evidence_records, (list, tuple)):
        raise ValueError("evidence_records must be a list or tuple")
    statuses = section_statuses or {}
    if not isinstance(statuses, dict):
        raise ValueError("section_statuses must be a mapping")
    evidence_results = [
        evaluate_evidence_record(record, reference_date, max_evidence_age_days)
        for record in evidence_records
    ]
    eligible_count = sum(1 for item in evidence_results if item["eligible"])
    coverage = eligible_count / len(evidence_results) if evidence_results else 0.0
    blockers = []
    if not evidence_results:
        blockers.append("no_evidence_records")
    if eligible_count == 0:
        blockers.append("no_eligible_evidence")
    for section in REQUIRED_STUDY_SECTIONS:
        if statuses.get(section) != "evidence_linked":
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
