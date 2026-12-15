"""Extended project-finance calculations for early-stage feasibility analysis.

All rates are decimals (for example, 0.20 means 20%). Cash flows are annual.
This module deliberately keeps unlevered project cash flows separate from the
loan repayment schedule to avoid mixing project returns with financing returns.
"""

from math import expm1, isclose, isfinite, log1p
from typing import Dict, List, Optional, Sequence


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
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 100:
        raise ValueError(f"{name} must be an integer between 1 and 100")


def _require_finite_result(name: str, value: float) -> float:
    """Reject overflowed intermediate or final results."""
    if not isfinite(value):
        raise ValueError(f"{name} is outside the supported numeric range")
    return value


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
        # Algebraically equivalent to the annuity formula, but avoids
        # overflowing (1 + rate) ** term for high rates or long terms.
        log_factor = term_years * log1p(annual_interest_rate)
        denominator = 1.0 if not isfinite(log_factor) else -expm1(-log_factor)
        payment = principal * (annual_interest_rate / denominator)
    _require_finite_result("loan payment", payment)

    balance = principal
    schedule = []
    for year in range(1, term_years + 1):
        interest = _require_finite_result("loan interest", balance * annual_interest_rate)
        principal_paid = min(balance, max(0.0, payment - interest))
        if year == term_years:
            principal_paid = balance
            total_payment = principal_paid + interest
        else:
            total_payment = payment
        balance = max(0.0, balance - principal_paid)
        _require_finite_result("loan payment", total_payment)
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
    annual_operating_cost_growth: float = 0.0,
    depreciation_years: Optional[int] = None,
    tax_loss_carryforward: bool = False,
    maintenance_capex_schedule: Optional[Sequence[float]] = None,
) -> Dict[str, list]:
    """Build annual unlevered project cash flows after operating tax.

    Working capital is funded at year 0, adjusted for revenue changes each
    year, and fully released at the end of the project. By default tax losses
    are not carried forward and taxes are floored at zero in each individual
    year. With ``tax_loss_carryforward=True`` operating losses accumulate in
    a loss pool that offsets later positive EBIT with no expiry and no cap;
    each annual row then also reports ``tax_loss_used`` and
    ``tax_loss_balance``. Jurisdiction-specific expiry or offset limits are
    not modeled.
    """
    inputs = {
        "initial_investment": initial_investment,
        "annual_revenue": annual_revenue,
        "annual_operating_costs": annual_operating_costs,
        "tax_rate": tax_rate,
        "annual_depreciation": annual_depreciation,
        "working_capital_pct_revenue": working_capital_pct_revenue,
        "annual_revenue_growth": annual_revenue_growth,
        "annual_operating_cost_growth": annual_operating_cost_growth,
        "salvage_value": salvage_value,
    }
    for name, value in inputs.items():
        _require_finite(name, value)
    _require_positive_years("project_years", project_years)
    if not isinstance(tax_loss_carryforward, bool):
        raise ValueError("tax_loss_carryforward must be a boolean")
    if maintenance_capex_schedule is None:
        maintenance_capex_values = [0.0] * project_years
    else:
        if isinstance(maintenance_capex_schedule, (str, bytes)) or not isinstance(maintenance_capex_schedule, (list, tuple)):
            raise ValueError("maintenance_capex_schedule must be a list or tuple")
        if len(maintenance_capex_schedule) != project_years:
            raise ValueError("maintenance_capex_schedule must contain one value per project year")
        maintenance_capex_values = []
        for index, value in enumerate(maintenance_capex_schedule, start=1):
            _require_finite(f"maintenance_capex_schedule[{index}]", value)
            if value < 0:
                raise ValueError(f"maintenance_capex_schedule[{index}] cannot be negative")
            maintenance_capex_values.append(float(value))
    if depreciation_years is not None:
        _require_positive_years("depreciation_years", depreciation_years)
    effective_depreciation_years = (
        project_years if depreciation_years is None else depreciation_years
    )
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
    if annual_operating_cost_growth <= -1:
        raise ValueError("annual_operating_cost_growth must be greater than -100%")

    first_year_revenue = annual_revenue
    initial_working_capital = _require_finite_result(
        "initial working capital", first_year_revenue * working_capital_pct_revenue
    )
    cash_flows = [-_require_finite_result(
        "initial project outflow", initial_investment + initial_working_capital
    )]
    rows = []
    previous_working_capital = initial_working_capital
    tax_loss_balance = 0.0

    for year in range(1, project_years + 1):
        try:
            revenue = annual_revenue * ((1 + annual_revenue_growth) ** (year - 1))
        except OverflowError as exc:
            raise ValueError("project revenue exceeds the supported numeric range") from exc
        _require_finite_result("project revenue", revenue)
        try:
            operating_costs = annual_operating_costs * (
                (1 + annual_operating_cost_growth) ** (year - 1)
            )
        except OverflowError as exc:
            raise ValueError("project operating costs exceed the supported numeric range") from exc
        _require_finite_result("project operating costs", operating_costs)
        year_depreciation = (
            annual_depreciation if year <= effective_depreciation_years else 0.0
        )
        ebit = _require_finite_result(
            "earnings before interest and taxes",
            revenue - operating_costs - year_depreciation,
        )
        tax_loss_used = 0.0
        if tax_loss_carryforward:
            if ebit < 0:
                tax_loss_balance = _require_finite_result(
                    "tax loss balance", tax_loss_balance - ebit
                )
                taxable_income = 0.0
            else:
                tax_loss_used = min(tax_loss_balance, ebit)
                tax_loss_balance -= tax_loss_used
                taxable_income = ebit - tax_loss_used
        else:
            taxable_income = ebit
        tax = _require_finite_result("operating tax", max(0.0, taxable_income * tax_rate))
        nopat = ebit - tax
        working_capital = _require_finite_result(
            "working capital", revenue * working_capital_pct_revenue
        )
        change_in_working_capital = working_capital - previous_working_capital
        maintenance_capex = maintenance_capex_values[year - 1]
        cash_flow = (
            nopat + year_depreciation - change_in_working_capital
            - maintenance_capex
        )
        salvage_proceeds = salvage_value if year == project_years else 0.0
        working_capital_release = working_capital if year == project_years else 0.0
        cash_flow = _require_finite_result(
            "annual project cash flow", cash_flow + salvage_proceeds + working_capital_release
        )

        row = {
            "year": year,
            "revenue": revenue,
            "operating_costs": operating_costs,
            "depreciation": year_depreciation,
            "ebit": ebit,
            "tax": tax,
            "nopat": nopat,
            "working_capital": working_capital,
            "change_in_working_capital": change_in_working_capital,
            "maintenance_capex": maintenance_capex,
            "salvage_proceeds": salvage_proceeds,
            "working_capital_release": working_capital_release,
            "free_cash_flow": cash_flow,
        }
        if tax_loss_carryforward:
            row["tax_loss_used"] = tax_loss_used
            row["tax_loss_balance"] = tax_loss_balance
        rows.append(row)
        cash_flows.append(cash_flow)
        previous_working_capital = working_capital

    return {"cash_flows": cash_flows, "annual_rows": rows}



def reconcile_tax_loss_carryforward(annual_rows: Sequence[Dict[str, float]]) -> Dict[str, float]:
    """Validate and summarize a complete, ordered annual tax-loss roll-forward."""
    if isinstance(annual_rows, (str, bytes)) or not isinstance(annual_rows, (list, tuple)):
        raise ValueError("annual_rows must be a list or tuple")
    if not 1 <= len(annual_rows) <= 100:
        raise ValueError("annual_rows must contain 1 to 100 operating years")
    opening_balance = 0.0
    total_generated = 0.0
    total_used = 0.0
    for year, row in enumerate(annual_rows, start=1):
        if not isinstance(row, dict):
            raise ValueError(f"annual_rows[{year}] must be a mapping")
        if "year" not in row:
            raise ValueError(f"annual_rows[{year}] is missing year")
        if isinstance(row["year"], bool) or not isinstance(row["year"], int) or row["year"] != year:
            raise ValueError(f"annual_rows[{year}] year must be the sequential integer {year}")
        for field in ("ebit", "tax_loss_used", "tax_loss_balance"):
            if field not in row:
                raise ValueError(f"annual_rows[{year}] is missing {field}")
            _require_finite(f"annual_rows[{year}].{field}", row[field])
        ebit, used, closing = (float(row[k]) for k in ("ebit", "tax_loss_used", "tax_loss_balance"))
        if used < 0 or closing < 0:
            raise ValueError(f"annual_rows[{year}] tax-loss values cannot be negative")
        generated = max(0.0, -ebit)
        available = opening_balance + generated
        if used > min(opening_balance, max(0.0, ebit)) + 1e-9:
            raise ValueError(f"annual_rows[{year}] uses more tax losses than available")
        expected = available - used
        if not isclose(closing, expected, rel_tol=1e-9, abs_tol=1e-8):
            raise ValueError(f"annual_rows[{year}] tax-loss balance does not reconcile")
        total_generated = _require_finite_result("total tax losses generated", total_generated + generated)
        total_used = _require_finite_result("total tax losses used", total_used + used)
        opening_balance = closing
    return {
        "opening_balance": 0.0,
        "total_losses_generated": total_generated,
        "total_losses_used": total_used,
        "closing_balance": opening_balance,
    }
