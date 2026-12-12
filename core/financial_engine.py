from math import exp, expm1, fsum, isfinite, log, log1p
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


def _validated_cash_flows(cash_flows, name="cash_flows"):
    """Require an explicit finite cash-flow sequence; reject strings and iterators."""
    if isinstance(cash_flows, (str, bytes)) or not isinstance(cash_flows, (list, tuple)):
        raise ValueError(f"{name} must be a list or tuple of cash-flow values")
    for year, cash_flow in enumerate(cash_flows):
        _require_finite(f"{name}[{year}]", cash_flow)
    return cash_flows



def _scaled_signed_cash_flow_sum(cash_flows, log_discount_factor: float):
    """Return a cancellation-aware signed sum and its logarithmic scale.

    Normalize by the largest absolute cash flow before applying discounting.
    For terms close to one, split exp(delta) into 1 + expm1(delta) so fsum
    retains small differences that would otherwise disappear when adding
    nearly equal positive and negative present values.
    """
    max_abs = max((abs(float(value)) for value in cash_flows), default=0.0)
    if max_abs == 0:
        return 0.0, float("-inf")

    log_max_abs = log(max_abs)
    terms = []
    for year, value in enumerate(cash_flows):
        if value == 0:
            continue
        ratio = abs(float(value)) / max_abs
        log_ratio = (
            log(ratio)
            if ratio > 0
            else log(abs(float(value))) - log_max_abs
        )
        terms.append((
            log_ratio - year * log_discount_factor,
            1 if value > 0 else -1,
        ))

    scale = max(term_log for term_log, _ in terms)
    parts = []
    for term_log, sign in terms:
        delta = term_log - scale
        if delta >= -0.5:
            # Keep the unit term and its small correction separate so
            # compensated summation can preserve near-cancellation detail.
            parts.extend((sign, sign * expm1(delta)))
        else:
            parts.append(sign * exp(delta))

    return fsum(parts), log_max_abs + scale

def calculate_npv(cash_flows: list, discount_rate: float):
    """Calculate NPV with log-scaled discounting to avoid power overflow."""
    cash_flows = _validated_cash_flows(cash_flows)
    if not cash_flows:
        raise ValueError("cash_flows must contain at least one period")
    _require_finite("discount_rate", discount_rate)
    if discount_rate <= -1:
        raise ValueError("Discount rate must be greater than -100%")

    log_discount_factor = log1p(discount_rate)
    scaled_sum, log_scale = _scaled_signed_cash_flow_sum(
        cash_flows, log_discount_factor
    )
    if scaled_sum == 0:
        return 0.0

    log_absolute_result = log_scale + log(abs(scaled_sum))
    if log_absolute_result > log(float.fromhex("0x1.fffffffffffffp+1023")):
        raise ValueError("NPV exceeds the supported numeric range")
    result = (1.0 if scaled_sum > 0 else -1.0) * exp(log_absolute_result)
    _require_finite("NPV", result)
    return result


def calculate_irr(cash_flows: list) -> Optional[float]:
    """Return the unique representable IRR for conventional cash flows.

    IRR can be undefined or non-unique for non-conventional cash flows. The
    function returns None whenever the cash-flow sequence has more than one
    sign change, because such sequences can have multiple or tangent roots.
    For a single sign change, it brackets the unique positive discount-factor
    root adaptively over the representable rate domain (-1, max_float).
    This remains a screening result; review IRR alongside NPV and the cash-flow
    profile.
    """
    cash_flows = _validated_cash_flows(cash_flows)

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
        # Evaluate the sign of NPV using the same cancellation-aware scaling
        # as calculate_npv, avoiding precision loss for near-equal terms.
        return _scaled_signed_cash_flow_sum(cash_flows, log_factor)[0]

    # With exactly one cash-flow sign change, Descartes' rule guarantees
    # exactly one positive discount-factor root. Bracket it adaptively rather
    # than relying on a fixed grid, which can miss valid extreme-rate roots.
    first_sign = 1 if next(value for value in cash_flows if value != 0) > 0 else -1
    value_at_zero = npv_at_log_factor(0.0)
    if value_at_zero == 0:
        return 0.0

    # The representable rate domain is (-1, max_float). Work in
    # log(1 + rate), whose finite floating-point bounds are well behaved.
    lower_bound = log1p(-0.9999999999999999)
    upper_bound = log(float.fromhex("0x1.fffffffffffffp+1023"))
    if (value_at_zero < 0) != (first_sign < 0):
        low = 0.0
        f_low = value_at_zero
        high = 1.0
        while high < upper_bound:
            f_high = npv_at_log_factor(high)
            if (f_low < 0) != (f_high < 0):
                break
            high = min(high * 2.0, upper_bound)
        else:
            return None
        f_high = npv_at_log_factor(high)
        if (f_low < 0) == (f_high < 0):
            return None
    else:
        high = 0.0
        f_high = value_at_zero
        low = -1.0
        while low > lower_bound:
            f_low = npv_at_log_factor(low)
            if (f_low < 0) != (f_high < 0):
                break
            low = max(low * 2.0, lower_bound)
        else:
            return None
        f_low = npv_at_log_factor(low)
        if (f_low < 0) == (f_high < 0):
            return None

    for _ in range(256):
        mid = (low + high) / 2.0
        if mid == low or mid == high:
            break
        f_mid = npv_at_log_factor(mid)
        if f_mid == 0:
            return expm1(mid)
        if (f_low < 0) != (f_mid < 0):
            high = mid
            f_high = f_mid
        else:
            low = mid
            f_low = f_mid
    return expm1((low + high) / 2.0)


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
    cash_flows = _validated_cash_flows(cash_flows)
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
