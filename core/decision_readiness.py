"""Transparent investment decision-readiness checks.

The result is a review-routing aid, not an investment recommendation,
certification, or probability of project success. Review checkboxes are
explicit user attestations and are not independently verified.
"""
from datetime import date, datetime

from core.evidence import SOURCED_TYPES, freshness_status, validate_evidence_record


REQUIRED_REVIEW_CHECKS = (
    "project_inputs_reviewed",
    "market_evidence_reviewed",
    "regulatory_assumptions_reviewed",
    "downside_scenarios_reviewed",
    "implementation_plan_reviewed",
)


def evaluate_decision_readiness(
    review_checks,
    evidence_records,
    as_of=None,
    max_age_days=365,
):
    """Return explainable readiness status, evidence coverage, and blockers.

    Statuses:
      - insufficient_evidence: no current sourced records are available.
      - conditional: current sourced evidence exists, but one or more review
        attestations are missing.
      - ready_for_human_review: all attestations are true and at least one
        current sourced record exists.

    A ready status only means the file is organized for qualified human review.
    It does not mean the evidence is sufficient for every project or that the
    investment should proceed. Evidence quality and source authority still
    require substantive review.
    """
    if not isinstance(review_checks, dict) or set(review_checks) != set(REQUIRED_REVIEW_CHECKS):
        raise ValueError("review_checks must contain exactly the required review keys")
    for key, value in review_checks.items():
        if not isinstance(value, bool):
            raise ValueError(f"review_checks[{key}] must be a boolean")
    if not isinstance(evidence_records, (list, tuple)):
        raise ValueError("evidence_records must be a list or tuple")
    if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or max_age_days < 0:
        raise ValueError("max_age_days must be a non-negative integer")
    if as_of is not None and not isinstance(as_of, (date, datetime)):
        raise ValueError("as_of must be a date or datetime")

    counts = {
        "total": 0,
        "sourced": 0,
        "current_sourced": 0,
        "stale_sourced": 0,
        "user_input": 0,
        "model_assumption": 0,
        "ai_interpretation": 0,
        "distinct_publishers": 0,
    }
    publishers = set()
    seen_record_ids = set()
    stale_record_ids = []
    for index, raw_record in enumerate(evidence_records):
        try:
            record = validate_evidence_record(raw_record)
            record_id = record["record_id"]
            if record_id in seen_record_ids:
                raise ValueError(f"Duplicate evidence record_id: {record_id}.")
            seen_record_ids.add(record_id)
            freshness = freshness_status(
                record, as_of=as_of, max_age_days=max_age_days
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(f"evidence_records[{index}] is invalid: {exc}") from exc
        counts["total"] += 1
        evidence_type = record["evidence_type"]
        if evidence_type in SOURCED_TYPES:
            counts["sourced"] += 1
            publishers.add(record["publisher"].casefold())
            if freshness == "current":
                counts["current_sourced"] += 1
            else:
                counts["stale_sourced"] += 1
                stale_record_ids.append(record["record_id"])
        else:
            counts[evidence_type] += 1
    counts["distinct_publishers"] = len(publishers)

    blockers = [
        key for key in REQUIRED_REVIEW_CHECKS if not review_checks[key]
    ]
    if counts["current_sourced"] == 0:
        status = "insufficient_evidence"
        blockers.insert(0, "no_current_sourced_evidence")
    elif blockers:
        status = "conditional"
    else:
        status = "ready_for_human_review"

    return {
        "status": status,
        "review_checks": dict(review_checks),
        "evidence_coverage": counts,
        "stale_record_ids": stale_record_ids,
        "blockers": blockers,
        "interpretation_note": (
            "Readiness is a file-review aid only. User attestations are not "
            "independently verified; source authority, evidence sufficiency, "
            "legal compliance, and investment merit require qualified review."
        ),
    }
