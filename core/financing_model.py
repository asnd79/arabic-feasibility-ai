"""Project and equity return metrics with a separate debt-service schedule.

Cash flows are annual and expressed in one consistent project currency.
Project IRR is calculated on unlevered project cash flows. Equity IRR is
calculated after loan proceeds and scheduled debt service. DSCR is CFADS
divided by scheduled principal plus interest; years without debt service have
no DSCR value.
"""
from math import fsum, isfinite
import re
from typing import Dict, List, Optional, Sequence

from core.advanced_model import calculate_loan_schedule
from core.financial_engine import calculate_irr, calculate_npv


def _finite(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        valid = isfinite(float(value))
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not valid:
        raise ValueError(f"{name} must be a finite number")


def parse_maintenance_capex_schedule(raw_value: str, project_years: int, fallback_amount: float = 0.0) -> List[float]:
    """Parse an optional annual maintenance CAPEX schedule.

    Blank input preserves the legacy fixed annual amount. A populated
    schedule must contain exactly one finite, non-negative value per year.
    """
    if isinstance(project_years, bool) or not isinstance(project_years, int) or not 1 <= project_years <= 100:
        raise ValueError("project_years must be an integer between 1 and 100")
    _finite("fallback_amount", fallback_amount)
    if fallback_amount < 0:
        raise ValueError("fallback_amount cannot be negative")
    if not isinstance(raw_value, str):
        raise ValueError("maintenance schedule must be text")
    if not raw_value.strip():
        return [float(fallback_amount)] * project_years
    parts = re.split(r"[,;\r\n]", raw_value.strip())
    if len(parts) != project_years:
        raise ValueError("maintenance schedule must contain exactly one value per project year")
    values = []
    for year, part in enumerate(parts, start=1):
        token = part.strip()
        if not token:
            raise ValueError(f"maintenance schedule year {year} is empty")
        try:
            value = float(token)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"maintenance schedule year {year} must be a number") from exc
        _finite(f"maintenance schedule year {year}", value)
        if value < 0:
            raise ValueError(f"maintenance schedule year {year} cannot be negative")
        values.append(value)
    return values


def derive_operating_cfads(annual_rows: Sequence[Dict[str, float]]) -> List[float]:
    """Derive operating CFADS without terminal salvage or working-capital release.

    The annual model's NOPAT already reflects its simplified operating-tax
    treatment. CFADS is NOPAT + depreciation - change in working capital -
    maintenance capex. Maintenance capex is optional for backward
    compatibility and defaults to zero; financing analyses should supply it
    whenever a credible estimate is available. Terminal asset-sale proceeds
    and terminal working-capital release are deliberately excluded.
    """
    if isinstance(annual_rows, (str, bytes)) or not isinstance(annual_rows, (list, tuple)):
        raise ValueError("annual_rows must be a list or tuple")
    if not 1 <= len(annual_rows) <= 100:
        raise ValueError("annual_rows must contain 1 to 100 operating years")

    cfads_values = []
    required_fields = ("nopat", "depreciation", "change_in_working_capital")
    for year, row in enumerate(annual_rows, start=1):
        if not isinstance(row, dict):
            raise ValueError(f"annual_rows[{year}] must be a mapping")
        for field in required_fields:
            if field not in row:
                raise ValueError(f"annual_rows[{year}] is missing {field}")
            _finite(f"annual_rows[{year}].{field}", row[field])
        maintenance_capex = row.get("maintenance_capex", 0.0)
        _finite(f"annual_rows[{year}].maintenance_capex", maintenance_capex)
        if maintenance_capex < 0:
            raise ValueError(f"annual_rows[{year}].maintenance_capex cannot be negative")
        cfads = (
            row["nopat"] + row["depreciation"]
            - row["change_in_working_capital"] - maintenance_capex
        )
        if not isfinite(cfads):
            raise ValueError(f"annual_rows[{year}] CFADS exceeds the supported numeric range")
        cfads_values.append(cfads)
    return cfads_values


def _finite_sum(name: str, values) -> float:
    """Sum finite values without returning an infinite aggregate."""
    try:
        result = fsum(values)
    except OverflowError as exc:
        raise ValueError(f"{name} exceeds the supported numeric range") from exc
    if not isfinite(result):
        raise ValueError(f"{name} exceeds the supported numeric range")
    return result


def _cash_flow_series(values: Sequence[float]) -> List[float]:
    if isinstance(values, (str, bytes)) or not isinstance(values, (list, tuple)):
        raise ValueError("project_cash_flows must be a list or tuple")
    if not 2 <= len(values) <= 101:
        raise ValueError("project_cash_flows must contain year 0 and 1 to 100 operating years")
    result = []
    for index, value in enumerate(values):
        _finite(f"project_cash_flows[{index}]", value)
        result.append(float(value))
    if result[0] >= 0:
        raise ValueError("Year-0 project cash flow must be a negative investment")
    return result


def calculate_financing_metrics(
    project_cash_flows: Sequence[float],
    loan_principal: float,
    annual_interest_rate: float,
    loan_term_years: int,
    discount_rate: float = 0.0,
    cfads_cash_flows: Optional[Sequence[float]] = None,
) -> Dict[str, object]:
    """Return unlevered project metrics and levered equity/debt metrics.

    The supplied project cash flows must be unlevered, after-tax project cash
    flows before financing, with the initial project investment at index zero.
    Optional cfads_cash_flows supplies operating cash available for debt service
    for each operating year. It must exclude non-operating terminal proceeds
    such as salvage value and working-capital release unless a lender explicitly
    permits their inclusion. For backward compatibility, omitted CFADS defaults
    to project operating cash flows. This function does not estimate taxes,
    fees, balloon payments, grace periods, or refinancing. Debt is level-payment
    amortizing.
    """
    flows = _cash_flow_series(project_cash_flows)
    for name, value in (
        ("loan_principal", loan_principal),
        ("annual_interest_rate", annual_interest_rate),
        ("discount_rate", discount_rate),
    ):
        _finite(name, value)
    if loan_principal < 0:
        raise ValueError("loan_principal cannot be negative")
    if loan_principal > -flows[0]:
        raise ValueError("loan_principal cannot exceed the initial project investment")
    if annual_interest_rate < 0:
        raise ValueError("annual_interest_rate cannot be negative")
    if discount_rate <= -1:
        raise ValueError("discount_rate must be greater than -100%")
    if isinstance(loan_term_years, bool) or not isinstance(loan_term_years, int) or not 1 <= loan_term_years <= 100:
        raise ValueError("loan_term_years must be an integer between 1 and 100")

    loan_schedule = calculate_loan_schedule(
        loan_principal, annual_interest_rate, loan_term_years
    )
    equity_cash_flows = [flows[0] + loan_principal]
    annual_rows = []
    dscr_values = []

    project_years = len(flows) - 1
    if cfads_cash_flows is None:
        cfads = flows[1:]
        dscr_basis = "project_cash_flows_legacy"
    else:
        if isinstance(cfads_cash_flows, (str, bytes)) or not isinstance(cfads_cash_flows, (list, tuple)):
            raise ValueError("cfads_cash_flows must be a list or tuple")
        if len(cfads_cash_flows) != project_years:
            raise ValueError("cfads_cash_flows must contain one value per project operating year")
        cfads = []
        for index, value in enumerate(cfads_cash_flows, start=1):
            _finite(f"cfads_cash_flows[{index}]", value)
            cfads.append(float(value))
        dscr_basis = "explicit_operating_cfads"
    financing_horizon = max(project_years, loan_term_years)
    for year in range(1, financing_horizon + 1):
        # A loan that outlives the operating project still creates real
        # post-project debt service. Model those years with zero project CFADS
        # rather than silently omitting the remaining liability.
        project_cf = flows[year] if year <= project_years else 0.0
        cfads_value = cfads[year - 1] if year <= project_years else 0.0
        if year <= loan_term_years:
            debt = loan_schedule[year - 1]
            principal = debt["principal"]
            interest = debt["interest"]
            debt_service = debt["payment"]
        else:
            principal = interest = debt_service = 0.0

        if not all(isfinite(value) for value in (principal, interest, debt_service)):
            raise ValueError("Debt-service schedule exceeds the supported numeric range")
        equity_cf = project_cf - debt_service
        if not isfinite(equity_cf):
            raise ValueError("Equity cash flow exceeds the supported numeric range")
        equity_cash_flows.append(equity_cf)

        dscr = cfads_value / debt_service if debt_service > 0 else None
        if dscr is not None:
            if not isfinite(dscr):
                raise ValueError("DSCR exceeds the supported numeric range")
            dscr_values.append(dscr)

        annual_rows.append({
            "year": year,
            "project_cash_flow": project_cf,
            "cfads": cfads_value,
            "principal": principal,
            "interest": interest,
            "debt_service": debt_service,
            "dscr": dscr,
            "equity_cash_flow": equity_cf,
        })

    total_debt_service = _finite_sum(
        "total debt service", (row["debt_service"] for row in annual_rows)
    )
    total_interest = _finite_sum(
        "total interest", (row["interest"] for row in annual_rows)
    )
    average_dscr = (
        _finite_sum(
            "average DSCR", (value / len(dscr_values) for value in dscr_values)
        )
        if dscr_values else None
    )
    total_cfads_for_debt_service = _finite_sum(
        "total CFADS for debt service",
        (row["cfads"] for row in annual_rows if row["debt_service"] > 0),
    )
    aggregate_dscr = (
        total_cfads_for_debt_service / total_debt_service
        if total_debt_service > 0 else None
    )
    if aggregate_dscr is not None and not isfinite(aggregate_dscr):
        raise ValueError("Aggregate DSCR exceeds the supported numeric range")

    return {
        "project_irr": calculate_irr(flows),
        "project_npv": calculate_npv(flows, discount_rate),
        "equity_irr": calculate_irr(equity_cash_flows),
        "equity_cash_flows": equity_cash_flows,
        "loan_schedule": loan_schedule,
        "annual_rows": annual_rows,
        "minimum_dscr": min(dscr_values) if dscr_values else None,
        # Arithmetic mean of annual ratios; distinct from the period-wide
        # aggregate ratio, which weights years by their debt-service amounts.
        "average_dscr": average_dscr,
        "average_dscr_method": "arithmetic_mean_of_annual_ratios",
        "aggregate_dscr": aggregate_dscr,
        "debt_service_years": len(dscr_values),
        "total_debt_service": total_debt_service,
        "total_interest": total_interest,
        "dscr_basis": dscr_basis,
    }
