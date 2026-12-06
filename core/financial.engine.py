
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
    return [-initial_investment] + [
        annual_profit for _ in range(project_years)
    ]


def calculate_npv(
    cash_flows: list,
    discount_rate: float,
):
    if discount_rate <= -1:
        raise ValueError("Discount rate must be greater than -100%")

    return sum(
        cash_flow / ((1 + discount_rate) ** year)
        for year, cash_flow in enumerate(cash_flows)
    )


def calculate_irr(
    cash_flows: list,
) -> Optional[float]:
    if not any(value < 0 for value in cash_flows):
        return None

    if not any(value > 0 for value in cash_flows):
        return None

    def npv(rate):
        return sum(
            value / ((1 + rate) ** year)
            for year, value in enumerate(cash_flows)
        )

    low = -0.99
    high = 10.0

    if npv(low) * npv(high) > 0:
        return None

    for _ in range(250):
        mid = (low + high) / 2
        result = npv(mid)

        if abs(result) < 1e-7:
            return mid

        if npv(low) * result <= 0:
            high = mid
        else:
            low = mid

    return (low + high) / 2


def calculate_roi(
    annual_profit: float,
    initial_investment: float,
):
    if initial_investment <= 0:
        return None

    return (annual_profit / initial_investment) * 100


def calculate_payback(
    initial_investment: float,
    monthly_profit: float,
):
    if initial_investment <= 0 or monthly_profit <= 0:
        return None

    return initial_investment / monthly_profit


def calculate_break_even(
    fixed_costs: float,
    selling_price: float,
    variable_cost_per_unit: float,
):
    contribution = selling_price - variable_cost_per_unit

    if contribution <= 0:
        return None

    return fixed_costs / contribution

