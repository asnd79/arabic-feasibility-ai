"""Explicit, probability-free stress testing for annual project cash flows.

Scenario shocks are analyst inputs, not forecasts or probabilities. The module
reports the impact on project NPV, IRR, and simple payback using the same annual
cash-flow engine as the base case.
"""
from math import isfinite

from core.advanced_model import build_project_cash_flows
from core.financial_engine import (
    calculate_irr,
    calculate_npv,
    calculate_payback_from_cash_flows,
)


def _shock(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not isfinite(result) or result < -1:
        raise ValueError(f"{name} must be finite and at least -100%")
    return result


def validate_stress_scenarios(scenarios, allow_empty=False):
    """Validate and normalize saved/user-defined stress scenario records."""
    minimum = 0 if allow_empty else 1
    if not isinstance(scenarios, (list, tuple)) or not minimum <= len(scenarios) <= 12:
        raise ValueError("scenarios must contain between 1 and 12 cases")
    allowed_fields = {
        "name", "revenue_change", "operating_cost_change",
        "replacement_capex_change",
    }
    normalized = []
    seen_names = set()
    for index, scenario in enumerate(scenarios, start=1):
        if not isinstance(scenario, dict):
            raise ValueError(f"scenarios[{index}] must be a mapping")
        if any(not isinstance(key, str) for key in scenario):
            raise ValueError(f"scenarios[{index}] field names must be strings")
        unknown = set(scenario) - allowed_fields
        if unknown:
            raise ValueError(
                f"scenarios[{index}] has unsupported fields: {', '.join(sorted(unknown))}"
            )
        raw_name = scenario.get("name")
        if not isinstance(raw_name, str):
            raise ValueError(f"scenarios[{index}].name must contain 1 to 80 characters")
        if any(ord(character) < 32 or ord(character) == 127 for character in raw_name):
            raise ValueError(f"scenarios[{index}].name cannot contain control characters")
        name = " ".join(raw_name.split())
        if not name or len(name) > 80:
            raise ValueError(f"scenarios[{index}].name must contain 1 to 80 characters")
        normalized_name = name.casefold()
        if normalized_name in seen_names:
            raise ValueError("scenario names must be unique (case-insensitive)")
        seen_names.add(normalized_name)
        normalized.append({
            "name": name,
            "revenue_change": _shock(f"{name}.revenue_change", scenario.get("revenue_change", 0.0)),
            "operating_cost_change": _shock(f"{name}.operating_cost_change", scenario.get("operating_cost_change", 0.0)),
            "replacement_capex_change": _shock(f"{name}.replacement_capex_change", scenario.get("replacement_capex_change", 0.0)),
        })
    return normalized


def calculate_project_stress_scenarios(base_assumptions, scenarios, discount_rate):
    """Calculate analyst-defined stress cases without assigning probabilities."""
    if not isinstance(base_assumptions, dict):
        raise ValueError("base_assumptions must be a mapping")
    scenarios = validate_stress_scenarios(scenarios)
    if isinstance(discount_rate, bool) or not isinstance(discount_rate, (int, float)):
        raise ValueError("discount_rate must be a finite number")
    try:
        numeric_discount_rate = float(discount_rate)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("discount_rate must be finite and greater than -100%") from exc
    if not isfinite(numeric_discount_rate) or numeric_discount_rate <= -1:
        raise ValueError("discount_rate must be finite and greater than -100%")

    base = build_project_cash_flows(**base_assumptions)
    base_npv = calculate_npv(base["cash_flows"], discount_rate)
    base_capex = base_assumptions.get("replacement_capex_by_year")
    if base_capex is None:
        base_capex = [0.0] * (len(base["annual_rows"]))
    results = []
    for scenario in scenarios:
        name = scenario["name"]
        revenue_change = scenario["revenue_change"]
        cost_change = scenario["operating_cost_change"]
        capex_change = scenario["replacement_capex_change"]

        adjusted = dict(base_assumptions)
        adjusted["annual_revenue"] = base_assumptions["annual_revenue"] * (1 + revenue_change)
        adjusted["annual_operating_costs"] = base_assumptions["annual_operating_costs"] * (1 + cost_change)
        adjusted["replacement_capex_by_year"] = [
            amount * (1 + capex_change) for amount in base_capex
        ]
        project = build_project_cash_flows(**adjusted)
        flows = project["cash_flows"]
        npv = calculate_npv(flows, discount_rate)
        results.append({
            "name": name,
            "revenue_change": revenue_change,
            "operating_cost_change": cost_change,
            "replacement_capex_change": capex_change,
            "npv": npv,
            "npv_change_vs_base": npv - base_npv,
            "irr": calculate_irr(flows),
            "simple_payback_years": calculate_payback_from_cash_flows(flows),
            "negative_npv": npv < 0,
            "cash_flows": flows,
        })
    return {
        "base_npv": base_npv,
        "scenarios": results,
        "probabilities_assigned": False,
        "interpretation": "Stress cases are conditional what-if calculations, not forecasts, likelihood estimates, or investment recommendations.",
    }
