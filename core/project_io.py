"""Safe, versioned JSON project profiles for the Streamlit application."""
import json
import math

SCHEMA_VERSION = 2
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
    "adv_replacement_capex": ("str", "0,0,0,0,0", 1, 600),
    "adv_stress_scenarios_json": ("str", "[]", 2, 6000),
    "quality_evidence_json": ("str", "[]", 2, 100000),
    "quality_sections_json": ("str", "{}", 2, 120000),
    "quality_market_sizing_json": ("str", "{}", 2, 20000),
    "quality_tax_profile_json": ("str", "{}", 2, 10000),
    "quality_financial_reviewed": ("bool", False, 0, 1),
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
    "mc_crop_count": ("int", 2, 1, 12),
    "mc_available_land": ("float", 100.0, 0, 1e15),
    "mc_shared_fixed": ("float", 20000.0, 0, 1e15),
    "mc_crop_plans_json": ("str", "[]", 2, 24000),
}


def _reject_duplicate_keys(pairs):
    """Reject ambiguous JSON objects instead of silently keeping the last key."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_nonstandard_constant(value):
    raise ValueError(f"Non-standard JSON numeric constant is not allowed: {value}")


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
        elif kind == "bool":
            if not isinstance(value, bool):
                raise ValueError(f"{key} must be a boolean.")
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
    if "adv_replacement_capex" not in values:
        cleaned["adv_replacement_capex"] = ",".join(["0"] * cleaned["project_years"])
    capex_tokens = [token.strip() for token in cleaned["adv_replacement_capex"].split(",")]
    if len(capex_tokens) != cleaned["project_years"] or any(not token for token in capex_tokens):
        raise ValueError("adv_replacement_capex must contain one amount per project year.")
    try:
        capex_values = [float(token) for token in capex_tokens]
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("adv_replacement_capex must contain finite numbers.") from exc
    if any(not math.isfinite(value) or value < 0 for value in capex_values):
        raise ValueError("adv_replacement_capex values must be finite and non-negative.")
    try:
        stress_scenarios = json.loads(
            cleaned["adv_stress_scenarios_json"],
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonstandard_constant,
        )
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("adv_stress_scenarios_json must contain valid JSON.") from exc
    try:
        from core.risk_analysis import validate_stress_scenarios
        validate_stress_scenarios(stress_scenarios, allow_empty=True)
    except ValueError as exc:
        raise ValueError(f"Invalid saved stress scenarios: {exc}") from exc
    try:
        evidence_records = json.loads(
            cleaned["quality_evidence_json"], object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonstandard_constant,
        )
        study_sections = json.loads(
            cleaned["quality_sections_json"], object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonstandard_constant,
        )
        market_sizing = json.loads(
            cleaned["quality_market_sizing_json"], object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonstandard_constant,
        )
        tax_profile = json.loads(
            cleaned["quality_tax_profile_json"], object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonstandard_constant,
        )
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Quality/evidence project fields must contain valid JSON.") from exc
    if not isinstance(evidence_records, list):
        raise ValueError("quality_evidence_json must contain a list of evidence records.")
    if not isinstance(study_sections, dict) or not isinstance(market_sizing, dict) or not isinstance(tax_profile, dict):
        raise ValueError("Quality section, market-sizing, and tax-profile JSON fields must be objects.")
    from core.evidence import validate_evidence_record
    from core.study_sections import evaluate_study_sections
    for index, record in enumerate(evidence_records):
        try:
            validate_evidence_record(record)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid quality evidence record at index {index}: {exc}") from exc
    try:
        evaluate_study_sections(study_sections, evidence_records)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid quality study sections: {exc}") from exc
    if market_sizing:
        try:
            from core.market_sizing import calculate_market_sizing
            calculate_market_sizing(**market_sizing, evidence_records=evidence_records)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid quality market-sizing inputs: {exc}") from exc
    crop_payload = cleaned["mc_crop_plans_json"]
    try:
        crop_plans = json.loads(
            crop_payload,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_nonstandard_constant,
        )
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("mc_crop_plans_json must contain valid JSON.") from exc
    if not isinstance(crop_plans, list) or len(crop_plans) not in (0, cleaned["mc_crop_count"]):
        raise ValueError("Saved crop plans must be empty or match mc_crop_count.")
    if len(crop_plans) > 12:
        raise ValueError("At most 12 crop plans can be saved.")
    if crop_plans:
        from core.multi_crop_agriculture import calculate_multi_crop_economics
        try:
            calculate_multi_crop_economics(
                crop_plans,
                annual_shared_fixed_costs=cleaned["mc_shared_fixed"],
                available_land_hectares=cleaned["mc_available_land"] if cleaned["mc_available_land"] > 0 else None,
            )
        except ValueError as exc:
            raise ValueError(f"Invalid saved multi-crop inputs: {exc}") from exc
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
            parse_constant=_reject_nonstandard_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise ValueError("Invalid project JSON file.") from exc
    if not isinstance(payload, dict) or payload.get("format") != "arabic-feasibility-ai-project":
        raise ValueError("This is not an Arabic Feasibility AI project file.")
    version = payload.get("schema_version")
    if isinstance(version, bool) or not isinstance(version, int) or version not in (1, SCHEMA_VERSION):
        raise ValueError("Unsupported project file version.")
    if set(payload) != {"format", "schema_version", "project"}:
        raise ValueError("Unexpected project document structure.")
    project_values = payload["project"]
    if version == 1:
        if not isinstance(project_values, dict):
            raise ValueError("Project data must be a JSON object.")
        project_values = dict(project_values)
        project_values.setdefault("mc_crop_plans_json", "[]")
    return _validated_values(project_values)


def apply_multi_crop_session_state(session_state, restored_values, is_ar=False):
    """Reset every crop widget before applying a restored project's crop plans.

    Streamlit retains keyed widget values between reruns. Resetting all slots
    prevents crops from a previously opened project leaking into a new/legacy
    project, including slots above the restored crop count.
    """
    for index in range(12):
        session_state[f"mc_name_{index}"] = (
            "قمح" if is_ar else "Wheat"
        ) if index == 0 else (
            f"محصول {index + 1}" if is_ar else f"Crop {index + 1}"
        )
        session_state[f"mc_area_{index}"] = 10.0
        session_state[f"mc_yield_{index}"] = 3.0
        session_state[f"mc_cycles_{index}"] = 1
        session_state[f"mc_price_{index}"] = 1200.0
        session_state[f"mc_variable_{index}"] = 650.0

    crop_plans = json.loads(restored_values["mc_crop_plans_json"])
    # Restore the saved count even when the project contains no crop plans;
    # otherwise a previous project's widget count survives the restore.
    session_state["mc_crop_count"] = len(crop_plans) if crop_plans else restored_values["mc_crop_count"]
    if crop_plans:
        for index, plan in enumerate(crop_plans):
            session_state[f"mc_name_{index}"] = plan["crop_name"]
            session_state[f"mc_area_{index}"] = plan["cultivated_area_hectares"]
            session_state[f"mc_yield_{index}"] = plan["yield_tonnes_per_hectare_per_cycle"]
            session_state[f"mc_cycles_{index}"] = plan["crop_cycles_per_year"]
            session_state[f"mc_price_{index}"] = plan["selling_price_per_tonne"]
            session_state[f"mc_variable_{index}"] = sum(
                plan["variable_costs_per_hectare_per_cycle"].values()
            )
