"""Extended project-finance calculations for early-stage feasibility analysis.

All rates are decimals (for example, 0.20 means 20%). Cash flows are annual.
This module deliberately keeps unlevered project cash flows separate from the
loan repayment schedule to avoid mixing project returns with financing returns.
"""

from math import isfinite
from typing import Dict, List


def _require_finite(name: str, value: float) -> None:
    """Require a real finite number; reject bools and numeric strings."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        finite = isfinite(float(value))
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not finite:
        raise ValueError(f"{name} must be a finite number")


def _require_positive_years(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be a positive integer")


def calculate_straight_line_depreciation(
    asset_cost: float,
    salvage_value: float,
    useful_life_years: int,
) -> float:
    """Return annual straight-line depreciation."""
    for name, value in (("asset_cost", asset_cost), ("salvage_value", salvage_value)):
        _require_finite(name, value)
    _require_positive_years("useful_life_years", useful_life_years)
    if asset_cost < 0 or salvage_value < 0 or salvage_value > asset_cost:
        raise ValueError("Values must satisfy 0 <= salvage_value <= asset_cost")
    return (asset_cost - salvage_value) / useful_life_years


def calculate_loan_schedule(
    principal: float,
    annual_interest_rate: float,
    term_years: int,
) -> List[Dict[str, float]]:
    """Build an annual, level-payment amortization schedule."""
    for name, value in (
        ("principal", principal),
        ("annual_interest_rate", annual_interest_rate),
    ):
        _require_finite(name, value)
    _require_positive_years("term_years", term_years)
    if principal < 0:
        raise ValueError("principal cannot be negative")
    if annual_interest_rate < 0:
        raise ValueError("annual_interest_rate cannot be negative")

    if principal == 0:
        payment = 0.0
    elif annual_interest_rate == 0:
        payment = principal / term_years
    else:
        factor = (1 + annual_interest_rate) ** term_years
        payment = principal * annual_interest_rate * factor / (factor - 1)

    balance = principal
    schedule = []
    for year in range(1, term_years + 1):
        interest = balance * annual_interest_rate
        principal_paid = min(balance, max(0.0, payment - interest))
        if year == term_years:
            principal_paid = balance
            total_payment = principal_paid + interest
        else:
            total_payment = payment
        balance = max(0.0, balance - principal_paid)
        schedule.append({
            "year": float(year),
            "opening_balance": balance + principal_paid,
            "payment": total_payment,
            "interest": interest,
            "principal": principal_paid,
            "closing_balance": balance,
        })
    return schedule


def build_project_cash_flows(
    initial_investment: float,
    annual_revenue: float,
    annual_operating_costs: float,
    project_years: int,
    tax_rate: float,
    annual_depreciation: float = 0.0,
    working_capital_pct_revenue: float = 0.0,
    annual_revenue_growth: float = 0.0,
    salvage_value: float = 0.0,
) -> Dict[str, list]:
    """Build annual unlevered project cash flows after operating tax.

    Working capital is funded at year 0, adjusted for revenue changes each
    year, and fully released at the end of the project. Tax losses are not
    carried forward; taxes are floored at zero in each individual year.
    """
    inputs = {
        "initial_investment": initial_investment,
        "annual_revenue": annual_revenue,
        "annual_operating_costs": annual_operating_costs,
        "tax_rate": tax_rate,
        "annual_depreciation": annual_depreciation,
        "working_capital_pct_revenue": working_capital_pct_revenue,
        "annual_revenue_growth": annual_revenue_growth,
        "salvage_value": salvage_value,
    }
    for name, value in inputs.items():
        _require_finite(name, value)
    _require_positive_years("project_years", project_years)
    if initial_investment < 0 or annual_revenue < 0 or annual_operating_costs < 0:
        raise ValueError("Investment, revenue, and operating costs cannot be negative")
    if annual_depreciation < 0 or salvage_value < 0:
        raise ValueError("Depreciation and salvage value cannot be negative")
    if not 0 <= tax_rate <= 1:
        raise ValueError("tax_rate must be between 0 and 1")
    if working_capital_pct_revenue < 0:
        raise ValueError("working_capital_pct_revenue cannot be negative")
    if annual_revenue_growth <= -1:
        raise ValueError("annual_revenue_growth must be greater than -100%")

    first_year_revenue = annual_revenue
    initial_working_capital = first_year_revenue * working_capital_pct_revenue
    cash_flows = [-(initial_investment + initial_working_capital)]
    rows = []
    previous_working_capital = initial_working_capital

    for year in range(1, project_years + 1):
        revenue = annual_revenue * ((1 + annual_revenue_growth) ** (year - 1))
        operating_costs = annual_operating_costs
        ebit = revenue - operating_costs - annual_depreciation
        tax = max(0.0, ebit * tax_rate)
        nopat = ebit - tax
        working_capital = revenue * working_capital_pct_revenue
        change_in_working_capital = working_capital - previous_working_capital
        cash_flow = nopat + annual_depreciation - change_in_working_capital
        salvage_proceeds = salvage_value if year == project_years else 0.0
        working_capital_release = working_capital if year == project_years else 0.0
        cash_flow += salvage_proceeds + working_capital_release

        rows.append({
            "year": year,
            "revenue": revenue,
            "operating_costs": operating_costs,
            "depreciation": annual_depreciation,
            "ebit": ebit,
            "tax": tax,
            "nopat": nopat,
            "working_capital": working_capital,
            "change_in_working_capital": change_in_working_capital,
            "salvage_proceeds": salvage_proceeds,
            "working_capital_release": working_capital_release,
            "free_cash_flow": cash_flow,
        })
        cash_flows.append(cash_flow)
        previous_working_capital = working_capital

    return {"cash_flows": cash_flows, "annual_rows": rows}
