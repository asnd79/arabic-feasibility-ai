"""Probability-weighted project risk analysis built on the validated NPV engine.

Scenario probabilities are user-supplied assumptions, not forecasts. The
module does not estimate probabilities or certify the underlying cash flows.
"""
from math import fsum, isfinite, sqrt

from core.financial_engine import calculate_npv


def _finite_number(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        if not isfinite(float(value)):
            raise ValueError(f"{name} must be a finite number")
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    return float(value)


def analyze_probability_weighted_scenarios(scenarios, discount_rate, tolerance=1e-9):
    """Calculate expected NPV and downside risk for user-defined scenarios.

    Each scenario must contain exactly: name, probability, and cash_flows.
    Probabilities are fractions in [0, 1] and must sum to one within tolerance.
    All scenarios must use the same number of periods so their NPVs are
    comparable. Cash flows include the initial investment at period zero.
    """
    rate = _finite_number("discount_rate", discount_rate)
    if rate <= -1:
        raise ValueError("discount_rate must be greater than -100%")
    tol = _finite_number("tolerance", tolerance)
    if tol < 0 or tol > 1e-6:
        raise ValueError("tolerance must be between 0 and 1e-6")
    if not isinstance(scenarios, (list, tuple)) or not 2 <= len(scenarios) <= 50:
        raise ValueError("scenarios must contain between 2 and 50 entries")

    names = set()
    probabilities = []
    scenario_results = []
    expected_terms = []
    period_count = None

    for index, scenario in enumerate(scenarios):
        if not isinstance(scenario, dict) or set(scenario) != {"name", "probability", "cash_flows"}:
            raise ValueError(f"scenarios[{index}] must contain exactly name, probability, and cash_flows")
        name = scenario["name"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"scenarios[{index}].name must be non-empty text")
        name = name.strip()
        if name in names:
            raise ValueError(f"Scenario names must be unique: {name}")
        names.add(name)

        probability = _finite_number(f"scenarios[{index}].probability", scenario["probability"])
        if not 0 <= probability <= 1:
            raise ValueError(f"scenarios[{index}].probability must be between 0 and 1")

        cash_flows = scenario["cash_flows"]
        if not isinstance(cash_flows, (list, tuple)) or not 2 <= len(cash_flows) <= 101:
            raise ValueError(f"scenarios[{index}].cash_flows must contain period zero and 1 to 100 future periods")
        if period_count is None:
            period_count = len(cash_flows)
        elif len(cash_flows) != period_count:
            raise ValueError("All scenarios must have the same number of cash-flow periods")

        normalized_flows = [
            _finite_number(f"scenarios[{index}].cash_flows[{period}]", flow)
            for period, flow in enumerate(cash_flows)
        ]
        if normalized_flows[0] >= 0:
            raise ValueError(
                f"scenarios[{index}].cash_flows[0] must be a negative initial investment"
            )
        npv = calculate_npv(normalized_flows, rate)
        probabilities.append(probability)
        scenario_results.append({
            "name": name,
            "entered_probability": probability,
            "probability": probability,
            "npv": npv,
        })

    probability_total = fsum(probabilities)
    if abs(probability_total - 1.0) > tol:
        raise ValueError("Scenario probabilities must sum to 1 within the configured tolerance")

    # The tolerance accepts floating-point representation noise only. Normalize
    # accepted inputs so expected values and downside probabilities still use
    # a mathematically valid probability distribution summing to exactly one.
    for result in scenario_results:
        result["probability"] = result["entered_probability"] / probability_total
        expected_terms.append(result["probability"] * result["npv"])

    try:
        expected_npv = fsum(expected_terms)
    except OverflowError as exc:
        raise ValueError("Expected NPV exceeds the supported numeric range") from exc
    if not isfinite(expected_npv):
        raise ValueError("Expected NPV exceeds the supported numeric range")

    # Scale both operands before subtraction: opposite-sign finite NPVs can
    # overflow when their raw difference is formed, even when the weighted
    # standard deviation itself remains representable.
    deviation_scale = max(
        abs(expected_npv),
        *(abs(result["npv"]) for result in scenario_results),
    )
    if deviation_scale == 0:
        standard_deviation = 0.0
    else:
        scaled_variance = fsum(
            result["probability"] * (
                result["npv"] / deviation_scale - expected_npv / deviation_scale
            ) ** 2
            for result in scenario_results
        )
        try:
            standard_deviation = deviation_scale * sqrt(scaled_variance)
        except OverflowError as exc:
            raise ValueError("Scenario NPV standard deviation exceeds the supported numeric range") from exc
        if not isfinite(standard_deviation):
            raise ValueError("Scenario NPV standard deviation exceeds the supported numeric range")
    downside_probability = fsum(
        result["probability"] for result in scenario_results if result["npv"] < 0
    )

    return {
        "discount_rate": rate,
        "probability_total": probability_total,
        "expected_npv": expected_npv,
        "npv_standard_deviation": standard_deviation,
        "probability_of_negative_npv": downside_probability,
        "best_case_npv": max(result["npv"] for result in scenario_results),
        "worst_case_npv": min(result["npv"] for result in scenario_results),
        "scenarios": scenario_results,
        "interpretation_note": (
            "Probabilities are user-supplied assumptions; expected NPV and downside "
            "probability are conditional on those assumptions and are not forecasts."
        ),
    }
