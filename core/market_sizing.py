"""Transparent TAM/SAM/SOM calculations with explicit evidence classification.

The module calculates market-size scenarios from analyst-entered inputs. It
does not collect market data, infer demand, or validate the truth of an input.
Every input must be labeled as sourced, client-provided, or an analyst
assumption, with sourced inputs linked to canonical evidence records.
"""
from math import isfinite

from core.evidence import SOURCED_TYPES, validate_evidence_record
from core.evidence_quality import evaluate_evidence_record

INPUT_TYPES = {"sourced", "client_input", "analyst_assumption"}


def _number(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not isfinite(result) or result < 0:
        raise ValueError(f"{name} must be finite and non-negative")
    return result


def calculate_market_sizing(method, inputs, currency, period, input_types,
                            evidence_by_metric, evidence_records):
    """Calculate top-down or bottom-up market size and retain source lineage."""
    if not isinstance(method, str) or method not in {"top_down", "bottom_up"}:
        raise ValueError("method must be top_down or bottom_up")
    if not isinstance(inputs, dict) or not isinstance(input_types, dict) or not isinstance(evidence_by_metric, dict):
        raise ValueError("inputs, input_types, and evidence_by_metric must be mappings")
    if (
        not isinstance(currency, str)
        or not currency.strip()
        or len(currency.strip()) > 12
        or any(ord(char) < 32 or ord(char) == 127 for char in currency)
    ):
        raise ValueError("currency must contain 1 to 12 printable characters")
    if (
        not isinstance(period, str)
        or not period.strip()
        or len(period.strip()) > 40
        or any(ord(char) < 32 or ord(char) == 127 for char in period)
    ):
        raise ValueError("period must contain 1 to 40 printable characters")
    if not isinstance(evidence_records, (list, tuple)):
        raise ValueError("evidence_records must be a list or tuple")

    evidence_map = {}
    for raw in evidence_records:
        record = validate_evidence_record(raw)
        if record["record_id"] in evidence_map:
            raise ValueError("evidence record IDs must be unique")
        evidence_map[record["record_id"]] = record

    required = (
        ("total_market_value", "target_segment_share", "serviceable_geography_share", "attainable_share")
        if method == "top_down"
        else ("potential_customers", "annual_spend_per_customer", "serviceable_customers", "obtainable_customers")
    )
    if set(inputs) != set(required) or set(input_types) != set(required):
        raise ValueError("inputs and input_types must contain exactly the required metrics for the selected method")
    if set(evidence_by_metric) - set(required):
        raise ValueError("evidence_by_metric contains unknown metrics")

    values = {key: _number(key, inputs[key]) for key in required}
    lineage = {}
    evidence_review = {}
    sourced_count = 0
    eligible_sourced_count = 0
    for metric in required:
        classification = input_types[metric]
        if not isinstance(classification, str) or classification not in INPUT_TYPES:
            raise ValueError(f"input_types[{metric}] must be sourced, client_input, or analyst_assumption")
        record_ids = evidence_by_metric.get(metric, [])
        if not isinstance(record_ids, list) or any(not isinstance(item, str) or not item.strip() for item in record_ids):
            raise ValueError(f"evidence_by_metric[{metric}] must be a list of evidence IDs")
        if len(record_ids) != len(set(record_ids)):
            raise ValueError(f"evidence_by_metric[{metric}] contains duplicate IDs")
        record_ids = list(record_ids)
        if classification == "sourced":
            if not record_ids:
                raise ValueError(f"{metric} is labeled sourced but has no linked evidence")
            metric_reviews = []
            for record_id in record_ids:
                record = evidence_map.get(record_id)
                if record is None or record["evidence_type"] not in SOURCED_TYPES:
                    raise ValueError(f"{metric} references missing or non-sourced evidence: {record_id}")
                metric_reviews.append(evaluate_evidence_record(record))
            evidence_review[metric] = metric_reviews
            sourced_count += 1
            if all(item["eligible"] for item in metric_reviews):
                eligible_sourced_count += 1
        elif record_ids:
            raise ValueError(f"{metric} has evidence links but is classified as {classification}")
        lineage[metric] = {"classification": classification, "evidence_ids": record_ids}

    if method == "top_down":
        for key in ("target_segment_share", "serviceable_geography_share", "attainable_share"):
            if values[key] > 1:
                raise ValueError(f"{key} must be between 0 and 1")
        tam = values["total_market_value"]
        sam = tam * values["target_segment_share"] * values["serviceable_geography_share"]
        som = sam * values["attainable_share"]
        formulas = {
            "TAM": "total_market_value",
            "SAM": "TAM × target_segment_share × serviceable_geography_share",
            "SOM": "SAM × attainable_share",
        }
    else:
        if any(not float(values[key]).is_integer() for key in ("potential_customers", "serviceable_customers", "obtainable_customers")):
            raise ValueError("customer counts must be whole numbers")
        if values["serviceable_customers"] > values["potential_customers"]:
            raise ValueError("serviceable_customers cannot exceed potential_customers")
        if values["obtainable_customers"] > values["serviceable_customers"]:
            raise ValueError("obtainable_customers cannot exceed serviceable_customers")
        tam = values["potential_customers"] * values["annual_spend_per_customer"]
        sam = values["serviceable_customers"] * values["annual_spend_per_customer"]
        som = values["obtainable_customers"] * values["annual_spend_per_customer"]
        formulas = {
            "TAM": "potential_customers × annual_spend_per_customer",
            "SAM": "serviceable_customers × annual_spend_per_customer",
            "SOM": "obtainable_customers × annual_spend_per_customer",
        }

    for label, amount in (("TAM", tam), ("SAM", sam), ("SOM", som)):
        if not isfinite(amount):
            raise ValueError(f"{label} exceeds the supported numeric range")
    return {
        "method": method,
        "currency": currency.strip(),
        "period": period.strip(),
        "TAM": tam,
        "SAM": sam,
        "SOM": som,
        "formulas": formulas,
        "input_lineage": lineage,
        "sourced_input_coverage": sourced_count / len(required),
        "eligible_sourced_input_coverage": eligible_sourced_count / len(required),
        "evidence_review": evidence_review,
        "sourced_input_count": sourced_count,
        "input_count": len(required),
        "status": "analyst_estimate_human_review_required",
        "disclaimer": "TAM/SAM/SOM are conditional calculations from entered inputs, not independently verified market demand or a forecast. Review every source, assumption, geography, period, and unit.",
    }
