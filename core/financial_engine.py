from typing import Optional


def calculate_profit(monthly_revenue: float, monthly_costs: float):
    monthly_profit = monthly_revenue - monthly_costs
    annual_profit = monthly_profit * 12
    return {
        "monthly_profit": monthly_profit,
        "annual_profit": annual_profit,
    }


def calculate_cash_flows(
    initial_investment: float,
    annual_profit: float,
    project_years: int,
):
    if project_years < 1:
        raise ValueError("Project years must be at least 1")
    return [-initial_investment] + [annual_profit] * project_years


def calculate_npv(cash_flows: list, discount_rate: float):
    if discount_rate <= -1:
        raise ValueError("Discount rate must be greater than -100%")
    return sum(
        cash_flow / ((1 + discount_rate) ** year)
        for year, cash_flow in enumerate(cash_flows)
    )


def calculate_irr(cash_flows: list) -> Optional[float]:
    if not any(value < 0 for value in cash_flows):
        return None
    if not any(value > 0 for value in cash_flows):
        return None

    def npv(rate):
        return sum(
            value / ((1 + rate) ** year)
            for year, value in enumerate(cash_flows)
        )

    low, high = -0.99, 10.0
    f_low, f_high = npv(low), npv(high)
    if f_low * f_high > 0:
        return None

    for _ in range(250):
        mid = (low + high) / 2
        f_mid = npv(mid)
        if abs(f_mid) < 1e-7:
            return mid
        if f_low * f_mid <= 0:
            high = mid
            f_high = f_mid
        else:
            low = mid
            f_low = f_mid
    return (low + high) / 2


def calculate_roi(annual_profit: float, initial_investment: float):
    if initial_investment <= 0:
        return None
    return (annual_profit / initial_investment) * 100


def calculate_payback(initial_investment: float, monthly_profit: float):
    if initial_investment <= 0 or monthly_profit <= 0:
        return None
    return initial_investment / monthly_profit


def calculate_payback_from_cash_flows(cash_flows: list) -> Optional[float]:
    """Return simple payback in years using cumulative cash flows.

    The result is linearly interpolated within the year in which cumulative
    cash flow first reaches zero. Returns None if the investment is not
    recovered during the supplied cash-flow period.
    """
    if len(cash_flows) < 2 or cash_flows[0] >= 0:
        return None

    cumulative = float(cash_flows[0])
    for year, flow in enumerate(cash_flows[1:], start=1):
        previous_cumulative = cumulative
        cumulative += flow
        if previous_cumulative < 0 <= cumulative and flow > 0:
            fraction = -previous_cumulative / flow
            return (year - 1) + fraction

    return None


def calculate_break_even(
    fixed_costs: float,
    selling_price: float,
    variable_cost_per_unit: float,
):
    contribution = selling_price - variable_cost_per_unit
    if fixed_costs < 0 or contribution <= 0:
        return None
    return fixed_costs / contribution
