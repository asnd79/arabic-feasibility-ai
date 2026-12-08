"""Monthly unlevered project cash-flow model.

Timing convention:
- Month 0 is the investment date, before operating activity.
- Initial working capital is funded at month 0 using the first operating
  month's revenue.
- Each operating month deducts the increase (or adds the release) in working
  capital relative to the prior month.
- All remaining working capital is released in the final operating month.

The revenue-percentage working-capital method applies the percentage to each
month's revenue (not annualized revenue). Normalize the percentage base before
comparing its results with an annual model.

This module excludes debt, equity distributions, depreciation and taxes. It
keeps those items out until separately specified and validated.
"""

from math import isfinite
from typing import Dict, List, Sequence


def _finite_number(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        valid = isfinite(float(value))
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not valid:
        raise ValueError(f"{name} must be a finite number")


def _monthly_series(name: str, values: Sequence[float]) -> List[float]:
    if isinstance(values, (str, bytes)) or not isinstance(values, (list, tuple)):
        raise ValueError(f"{name} must be a list or tuple of monthly values")
    if not 1 <= len(values) <= 600:
        raise ValueError(f"{name} must contain between 1 and 600 months")
    result = []
    for index, value in enumerate(values, start=1):
        _finite_number(f"{name}[{index}]", value)
        if value < 0:
            raise ValueError(f"{name}[{index}] cannot be negative")
        result.append(float(value))
    return result


def parse_monthly_series(name: str, raw_values: str, expected_months: int) -> List[float]:
    """Parse a comma-, semicolon-, or newline-separated monthly series."""
    if isinstance(expected_months, bool) or not isinstance(expected_months, int) or not 1 <= expected_months <= 600:
        raise ValueError("expected_months must be an integer between 1 and 600")
    if not isinstance(raw_values, str):
        raise ValueError(f"{name} must be text containing monthly values")
    normalized = raw_values.strip().replace("\r\n", "\n").replace("\r", "\n")
    tokens = [
        token.strip()
        for token in normalized.replace(";", ",").replace("\n", ",").split(",")
    ]
    if any(not token for token in tokens):
        raise ValueError(f"{name} contains an empty monthly value")
    if len(tokens) != expected_months:
        raise ValueError(f"{name} must contain exactly {expected_months} monthly values")
    values = []
    for index, token in enumerate(tokens, start=1):
        try:
            value = float(token)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"{name}[{index}] must be a finite number") from exc
        _finite_number(f"{name}[{index}]", value)
        if value < 0:
            raise ValueError(f"{name}[{index}] cannot be negative")
        values.append(value)
    return values


def build_monthly_project_cash_flows(
    initial_investment: float,
    monthly_revenues: Sequence[float],
    monthly_operating_costs: Sequence[float],
    working_capital_pct_revenue: float = 0.0,
    receivables_days: float = 0.0,
    inventory_days: float = 0.0,
    payable_days: float = 0.0,
) -> Dict[str, list]:
    """Build monthly unlevered free cash flows from explicit monthly inputs.

    Revenue and operating-cost arrays must have equal length. Values are
    nominal currency amounts for each month. Working capital may be estimated
    as a percentage of revenue or from receivables, inventory, and payables
    days (30-day month approximation). The methods are mutually exclusive.
    No financing or tax assumptions are inferred.
    """
    _finite_number("initial_investment", initial_investment)
    _finite_number("working_capital_pct_revenue", working_capital_pct_revenue)
    cycle_days = {
        "receivables_days": receivables_days,
        "inventory_days": inventory_days,
        "payable_days": payable_days,
    }
    for name, value in cycle_days.items():
        _finite_number(name, value)
        if not 0 <= value <= 365:
            raise ValueError(f"{name} must be between 0 and 365")
    if initial_investment < 0:
        raise ValueError("initial_investment cannot be negative")
    if working_capital_pct_revenue < 0:
        raise ValueError("working_capital_pct_revenue cannot be negative")
    uses_operating_cycle = any(value > 0 for value in cycle_days.values())
    if uses_operating_cycle and working_capital_pct_revenue > 0:
        raise ValueError(
            "Choose either working_capital_pct_revenue or operating-cycle days, not both"
        )

    revenues = _monthly_series("monthly_revenues", monthly_revenues)
    costs = _monthly_series("monthly_operating_costs", monthly_operating_costs)
    if len(revenues) != len(costs):
        raise ValueError("Revenue and operating-cost series must have equal length")

    def working_capital_components(revenue, operating_costs):
        if uses_operating_cycle:
            receivables = revenue * receivables_days / 30
            inventory = operating_costs * inventory_days / 30
            payables = operating_costs * payable_days / 30
            working_capital = receivables + inventory - payables
        else:
            receivables = inventory = payables = None
            working_capital = revenue * working_capital_pct_revenue
        values = (receivables, inventory, payables, working_capital)
        if not all(value is None or isfinite(value) for value in values):
            raise ValueError("working-capital balances exceed the supported numeric range")
        return receivables, inventory, payables, working_capital

    first_components = working_capital_components(revenues[0], costs[0])
    initial_working_capital = first_components[3]
    if not isfinite(initial_working_capital):
        raise ValueError("initial working capital is outside the supported numeric range")

    initial_outflow = initial_investment + initial_working_capital
    if not isfinite(initial_outflow):
        raise ValueError("initial project outflow is outside the supported numeric range")

    cash_flows = [-initial_outflow]
    rows = []
    previous_working_capital = initial_working_capital

    for month, (revenue, operating_costs) in enumerate(zip(revenues, costs), start=1):
        receivables, inventory, payables, working_capital = (
            working_capital_components(revenue, operating_costs)
        )
        change_in_working_capital = working_capital - previous_working_capital
        working_capital_release = working_capital if month == len(revenues) else 0.0
        operating_cash_flow = revenue - operating_costs
        free_cash_flow = (
            operating_cash_flow
            - change_in_working_capital
            + working_capital_release
        )
        values = (
            working_capital,
            change_in_working_capital,
            operating_cash_flow,
            free_cash_flow,
        )
        if not all(isfinite(value) for value in values):
            raise ValueError(f"month {month} cash flow is outside the supported numeric range")

        rows.append({
            "month": month,
            "revenue": revenue,
            "operating_costs": operating_costs,
            "operating_cash_flow": operating_cash_flow,
            "accounts_receivable": receivables,
            "inventory": inventory,
            "accounts_payable": payables,
            "working_capital": working_capital,
            "change_in_working_capital": change_in_working_capital,
            "working_capital_release": working_capital_release,
            "free_cash_flow": free_cash_flow,
        })
        cash_flows.append(free_cash_flow)
        previous_working_capital = working_capital

    return {
        "cash_flows": cash_flows,
        "monthly_rows": rows,
        "initial_working_capital": initial_working_capital,
        "working_capital_method": "operating_cycle" if uses_operating_cycle else "revenue_percentage",
        "total_months": len(revenues),
    }
