from math import exp, fsum, isfinite, log, log1p
from typing import Optional


def _require_finite(name: str, value: float) -> None:
    """Reject booleans, non-numeric values, NaN, and infinite inputs."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        finite = isfinite(float(value))
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not finite:
        raise ValueError(f"{name} must be a finite number")


def calculate_profit(monthly_revenue: float, monthly_costs: float):
    _require_finite("monthly_revenue", monthly_revenue)
    _require_finite("monthly_costs", monthly_costs)
    if monthly_revenue < 0 or monthly_costs < 0:
        raise ValueError("Revenue and costs cannot be negative")
    monthly_profit = monthly_revenue - monthly_costs
    annual_profit = monthly_profit * 12
    _require_finite("annual_profit", annual_profit)
    return {
        "monthly_profit": monthly_profit,
        "annual_profit": annual_profit,
    }


def calculate_cash_flows(
    initial_investment: float,
    annual_profit: float,
    project_years: int,
):
    _require_finite("initial_investment", initial_investment)
    _require_finite("annual_profit", annual_profit)
    if initial_investment < 0:
        raise ValueError("Initial investment cannot be negative")
    if isinstance(project_years, bool) or not isinstance(project_years, int) or not 1 <= project_years <= 100:
        raise ValueError("Project years must be an integer between 1 and 100")
    return [-initial_investment] + [annual_profit] * project_years


def calculate_npv(cash_flows: list, discount_rate: float):
    """Calculate NPV with log-scaled discounting to avoid power overflow."""
    _require_finite("discount_rate", discount_rate)
    if discount_rate <= -1:
        raise ValueError("Discount rate must be greater than -100%")

    log_discount_factor = log1p(discount_rate)
    present_values = []
    for year, cash_flow in enumerate(cash_flows):
        _require_finite(f"cash_flows[{year}]", cash_flow)
        if cash_flow == 0:
            continue
        log_present_value = log(abs(float(cash_flow))) - year * log_discount_factor
        if log_present_value > log(float.fromhex("0x1.fffffffffffffp+1023")):
            raise ValueError("NPV exceeds the supported numeric range")
        try:
            present_value = exp(log_present_value)
        except OverflowError as exc:
            raise ValueError("NPV exceeds the supported numeric range") from exc
        present_values.append(present_value if cash_flow > 0 else -present_value)

    try:
        result = fsum(present_values)
    except OverflowError as exc:
        raise ValueError("NPV exceeds the supported numeric range") from exc
    _require_finite("NPV", result)
    return result


def calculate_irr(cash_flows: list) -> Optional[float]:
    """Return the unique IRR found over a broad search interval.

    IRR can be undefined or non-unique for non-conventional cash flows. The
    function searches discount factors from 1e-6 to 1e6. It conservatively
    returns None whenever the cash-flow sequence has more than one sign
    change, because a sampled scan can miss tangent or closely spaced roots.
    It also returns None when no unique root is found in the search interval.
    This is a screening result, not a mathematical proof of uniqueness; all
    IRR results should be reviewed alongside NPV and the cash-flow profile.
    """
    for year, cash_flow in enumerate(cash_flows):
        _require_finite(f"cash_flows[{year}]", cash_flow)

    # IRR is a positive root of the NPV polynomial in x = 1 / (1 + r).
    # Descartes' rule of signs bounds the number of positive roots by the
    # number of sign changes in the cash-flow sequence (zeros are ignored).
    # When that bound exceeds one, a sampled scan can miss an even-multiplicity
    # root or two closely spaced roots and incorrectly report a unique IRR.
    # Prefer an explicit undefined result over a potentially misleading rate.
    signs = [1 if value > 0 else -1 for value in cash_flows if value != 0]
    sign_changes = sum(
        signs[index] != signs[index - 1]
        for index in range(1, len(signs))
    )
    if sign_changes > 1:
        return None

    if not any(value < 0 for value in cash_flows):
        return None
    if not any(value > 0 for value in cash_flows):
        return None
    if len(cash_flows) < 2:
        return None

    def npv_at_log_factor(log_factor):
        # Evaluate the sign of NPV in log space. Scaling every term by the
        # same positive factor preserves its roots while avoiding overflow
        # for long-duration projects or cash flows with very different sizes.
        terms = [
            (log(abs(value)) - year * log_factor, 1 if value > 0 else -1)
            for year, value in enumerate(cash_flows)
            if value != 0
        ]
        scale = max(term_log for term_log, _ in terms)
        return sum(sign * exp(term_log - scale) for term_log, sign in terms)

    steps = 4096
    lower_log_factor = log1p(-0.999999)
    upper_log_factor = log1p(999999.0)
    step_size = (upper_log_factor - lower_log_factor) / steps
    samples = []
    for index in range(steps + 1):
        log_factor = lower_log_factor + index * step_size
        value = npv_at_log_factor(log_factor)
        samples.append((log_factor, value))

    brackets = []
    exact_roots = []
    for index, (log_factor, value) in enumerate(samples):
        if value == 0:
            exact_roots.append(log_factor)
        if index == 0:
            continue
        previous_log, previous_value = samples[index - 1]
        if previous_value != 0 and value != 0 and ((previous_value < 0) != (value < 0)):
            brackets.append((previous_log, log_factor, previous_value))

    if len(brackets) + len(exact_roots) != 1:
        return None
    if exact_roots:
        return exp(exact_roots[0]) - 1

    low, high, f_low = brackets[0]
    for _ in range(200):
        mid = (low + high) / 2
        f_mid = npv_at_log_factor(mid)
        if f_mid == 0:
            return exp(mid) - 1
        if (f_low < 0) != (f_mid < 0):
            high = mid
        else:
            low = mid
            f_low = f_mid
        if high - low < 1e-13:
            break
    return exp((low + high) / 2) - 1


def calculate_roi(annual_profit: float, initial_investment: float):
    _require_finite("annual_profit", annual_profit)
    _require_finite("initial_investment", initial_investment)
    if initial_investment <= 0:
        return None
    result = (annual_profit / initial_investment) * 100
    _require_finite("roi", result)
    return result


def calculate_payback(initial_investment: float, monthly_profit: float):
    _require_finite("initial_investment", initial_investment)
    _require_finite("monthly_profit", monthly_profit)
    if initial_investment <= 0 or monthly_profit <= 0:
        return None
    result = initial_investment / monthly_profit
    _require_finite("payback_months", result)
    return result


def calculate_payback_from_cash_flows(cash_flows: list) -> Optional[float]:
    """Return simple payback in years using cumulative cash flows.

    The result is linearly interpolated within the year in which cumulative
    cash flow first reaches zero. Returns None if the investment is not
    recovered during the supplied cash-flow period.
    """
    for year, cash_flow in enumerate(cash_flows):
        _require_finite(f"cash_flows[{year}]", cash_flow)
    if len(cash_flows) < 2 or cash_flows[0] >= 0:
        return None

    cumulative = float(cash_flows[0])
    for year, flow in enumerate(cash_flows[1:], start=1):
        previous_cumulative = cumulative
        cumulative += flow
        _require_finite("cumulative_cash_flow", cumulative)
        if previous_cumulative < 0 <= cumulative and flow > 0:
            fraction = -previous_cumulative / flow
            return (year - 1) + fraction

    return None


def calculate_break_even(
    fixed_costs: float,
    selling_price: float,
    variable_cost_per_unit: float,
):
    _require_finite("fixed_costs", fixed_costs)
    _require_finite("selling_price", selling_price)
    _require_finite("variable_cost_per_unit", variable_cost_per_unit)
    contribution = selling_price - variable_cost_per_unit
    if fixed_costs < 0:
        return None
    if contribution <= 0:
        return None
    result = fixed_costs / contribution
    _require_finite("break_even_units", result)
    return result
