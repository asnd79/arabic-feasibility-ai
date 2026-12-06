"""Safe, versioned JSON project profiles for the Streamlit application."""
import json
import math

SCHEMA_VERSION = 1
MAX_PROJECT_FILE_BYTES = 256_000

PROJECT_FIELDS = {
    "currency": ("str", "USD", 1, 12),
    "initial_investment": ("float", 50000.0, 0, 1e15),
    "monthly_revenue": ("float", 12000.0, 0, 1e15),
    "monthly_costs": ("float", 8000.0, 0, 1e15),
    "project_years": ("int", 5, 1, 30),
    "discount_rate_pct": ("float", 15.0, 0, 100),
    "fixed_costs": ("float", 5000.0, 0, 1e15),
    "selling_price": ("float", 100.0, 0, 1e15),
    "variable_cost": ("float", 60.0, 0, 1e15),
    "adv_revenue": ("float", 144000.0, 0, 1e15),
    "adv_costs": ("float", 96000.0, 0, 1e15),
    "adv_tax": ("float", 20.0, 0, 100),
    "adv_growth": ("float", 5.0, -99, 300),
    "adv_cost_growth": ("float", 0.0, -99, 300),
    "adv_asset": ("float", 50000.0, 0, 1e15),
    "adv_salvage": ("float", 0.0, 0, 1e15),
    "adv_life": ("int", 5, 1, 50),
    "adv_wc": ("float", 10.0, 0, 100),
    "adv_loan": ("float", 0.0, 0, 1e15),
    "adv_rate": ("float", 10.0, 0, 100),
    "adv_term": ("int", 5, 1, 30),
    "mfg_capacity": ("float", 10000.0, 1, 1e15),
    "mfg_utilization": ("float", 75.0, 0, 100),
    "mfg_price": ("float", 100.0, 0, 1e15),
    "mfg_variable_cost": ("float", 60.0, 0, 1e15),
    "mfg_fixed_costs": ("float", 200000.0, 0, 1e15),
    "mcf_months": ("int", 12, 1, 60),
    "mcf_schedule_mode": ("int", 0, 0, 1),
    "mcf_revenue_series": ("str", "", 0, 6000),
    "mcf_cost_series": ("str", "", 0, 6000),
    "mcf_revenue": ("float", 12000.0, 0, 1e15),
    "mcf_costs": ("float", 8000.0, 0, 1e15),
    "mcf_wc_method": ("int", 0, 0, 1),
    "mcf_wc": ("float", 10.0, 0, 100),
    "mcf_receivables_days": ("float", 30.0, 0, 365),
    "mcf_inventory_days": ("float", 30.0, 0, 365),
    "mcf_payable_days": ("float", 15.0, 0, 365),
    "report_project_name": ("str", "مشروعي", 1, 120),
}


def _reject_duplicate_keys(pairs):
    """Reject ambiguous JSON objects instead of silently keeping the last key."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _validated_values(values):
    if not isinstance(values, dict):
        raise ValueError("Project data must be a JSON object.")
    if any(not isinstance(key, str) for key in values):
        raise ValueError("Project field names must be strings.")
    unknown = set(values) - set(PROJECT_FIELDS)
    if unknown:
        raise ValueError("Unsupported project fields: " + ", ".join(sorted(unknown)))
    cleaned = {}
    for key, (kind, default, minimum, maximum) in PROJECT_FIELDS.items():
        value = values.get(key, default)
        if kind == "str":
            if not isinstance(value, str):
                raise ValueError(f"{key} must be text.")
            value = value.strip()
            try:
                value.encode("utf-8")
            except UnicodeEncodeError as exc:
                raise ValueError(f"{key} must contain valid Unicode text.") from exc
            if any(ord(character) < 32 or ord(character) == 127 for character in value):
                raise ValueError(f"{key} cannot contain control characters.")
            if not minimum <= len(value) <= maximum:
                raise ValueError(f"{key} must contain {minimum} to {maximum} characters.")
        elif kind == "int":
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{key} must be an integer.")
            if not minimum <= value <= maximum:
                raise ValueError(f"{key} is outside the allowed range.")
        else:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{key} must be a number.")
            try:
                value = float(value)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(f"{key} must be a finite number.") from exc
            if not math.isfinite(value) or not minimum <= value <= maximum:
                raise ValueError(f"{key} is outside the allowed range.")
        cleaned[key] = value
    return cleaned


def export_project(values):
    """Serialize only allow-listed inputs into a portable project document."""
    payload = {
        "format": "arabic-feasibility-ai-project",
        "schema_version": SCHEMA_VERSION,
        "project": _validated_values(values),
    }
    return (json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def import_project(data):
    """Validate a bounded JSON project file and return safe, typed inputs."""
    if isinstance(data, str):
        try:
            data = data.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ValueError("Project file must be valid UTF-8 text.") from exc
    if not isinstance(data, (bytes, bytearray)):
        raise ValueError("Project file must be bytes or text.")
    if len(data) > MAX_PROJECT_FILE_BYTES:
        raise ValueError("Project file is too large.")
    try:
        payload = json.loads(
            data.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Invalid project JSON file.") from exc
    if not isinstance(payload, dict) or payload.get("format") != "arabic-feasibility-ai-project":
        raise ValueError("This is not an Arabic Feasibility AI project file.")
    version = payload.get("schema_version")
    if isinstance(version, bool) or not isinstance(version, int) or version != SCHEMA_VERSION:
        raise ValueError("Unsupported project file version.")
    if set(payload) != {"format", "schema_version", "project"}:
        raise ValueError("Unexpected project document structure.")
    return _validated_values(payload["project"])
