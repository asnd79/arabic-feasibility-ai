"""Sensitivity analysis using the shared validated financial engine."""

from math import isfinite

from core.advanced_model import build_project_cash_flows
from core.financial_engine import calculate_npv, calculate_profit, calculate_roi


def calculate_sensitivity(
    initial_investment,
    monthly_revenue,
    monthly_costs,
):
    # Validate the base assumptions before applying scenario multipliers.
    calculate_profit(monthly_revenue, monthly_costs)
    if isinstance(initial_investment, bool) or not isinstance(initial_investment, (int, float)):
        raise ValueError("initial_investment must be a finite number")
    try:
        if not isfinite(float(initial_investment)):
            raise ValueError("initial_investment must be a finite number")
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("initial_investment must be a finite number") from exc
    if initial_investment < 0:
        raise ValueError("initial_investment cannot be negative")

    revenue_changes = [-0.20, -0.10, 0, 0.10, 0.20]
    cost_changes = [-0.20, -0.10, 0, 0.10, 0.20]
    results = []

    for revenue_change in revenue_changes:
        row = []
        for cost_change in cost_changes:
            adjusted_revenue = monthly_revenue * (1 + revenue_change)
            adjusted_costs = monthly_costs * (1 + cost_change)
            profit = calculate_profit(adjusted_revenue, adjusted_costs)
            annual_profit = profit["annual_profit"]
            roi = calculate_roi(annual_profit, initial_investment)
            row.append({
                "monthly_profit": profit["monthly_profit"],
                "annual_profit": annual_profit,
                "roi": roi,
            })
        results.append({
            "revenue_change": revenue_change,
            "results": row,
        })

    return {
        "cost_changes": cost_changes,
        "scenarios": results,
    }



def calculate_project_npv_sensitivity(
    initial_investment,
    annual_revenue,
    annual_operating_costs,
    project_years,
    tax_rate,
    discount_rate,
    annual_depreciation=0.0,
    working_capital_pct_revenue=0.0,
    annual_revenue_growth=0.0,
    salvage_value=0.0,
    annual_operating_cost_growth=0.0,
    revenue_changes=(-0.20, -0.10, 0.0, 0.10, 0.20),
    cost_changes=(-0.20, -0.10, 0.0, 0.10, 0.20),
    depreciation_years=None,
    tax_loss_carryforward=False,
    maintenance_capex_schedule=None,
):
    """Return a revenue/cost shock matrix of advanced-model project NPVs.

    Percentage shocks adjust year-one revenue and operating costs. The
    underlying annual growth assumptions, tax, depreciation, working capital,
    maintenance CAPEX schedule, salvage, and discount rate remain unchanged
    across the grid.
    """
    def validate_changes(name, changes):
        if not isinstance(changes, (list, tuple)) or not 1 <= len(changes) <= 9:
            raise ValueError(f"{name} must contain between 1 and 9 percentage changes")
        validated = []
        for index, change in enumerate(changes):
            if isinstance(change, bool) or not isinstance(change, (int, float)):
                raise ValueError(f"{name}[{index}] must be a finite number")
            try:
                finite = isfinite(float(change))
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(f"{name}[{index}] must be a finite number") from exc
            if not finite or change <= -1:
                raise ValueError(f"{name}[{index}] must be finite and greater than -100%")
            validated.append(float(change))
        return validated

    revenue_grid = validate_changes("revenue_changes", revenue_changes)
    cost_grid = validate_changes("cost_changes", cost_changes)
    scenarios = []
    for revenue_change in revenue_grid:
        row = []
        for cost_change in cost_grid:
            adjusted_revenue = annual_revenue * (1 + revenue_change)
            adjusted_costs = annual_operating_costs * (1 + cost_change)
            project = build_project_cash_flows(
                initial_investment=initial_investment,
                annual_revenue=adjusted_revenue,
                annual_operating_costs=adjusted_costs,
                project_years=project_years,
                tax_rate=tax_rate,
                annual_depreciation=annual_depreciation,
                working_capital_pct_revenue=working_capital_pct_revenue,
                annual_revenue_growth=annual_revenue_growth,
                salvage_value=salvage_value,
                annual_operating_cost_growth=annual_operating_cost_growth,
                depreciation_years=depreciation_years,
                tax_loss_carryforward=tax_loss_carryforward,
                maintenance_capex_schedule=maintenance_capex_schedule,
            )
            row.append(calculate_npv(project["cash_flows"], discount_rate))
        scenarios.append({
            "revenue_change": revenue_change,
            "npvs": row,
        })

    base_project = build_project_cash_flows(
        initial_investment=initial_investment,
        annual_revenue=annual_revenue,
        annual_operating_costs=annual_operating_costs,
        project_years=project_years,
        tax_rate=tax_rate,
        annual_depreciation=annual_depreciation,
        working_capital_pct_revenue=working_capital_pct_revenue,
        annual_revenue_growth=annual_revenue_growth,
        salvage_value=salvage_value,
        annual_operating_cost_growth=annual_operating_cost_growth,
        depreciation_years=depreciation_years,
        tax_loss_carryforward=tax_loss_carryforward,
        maintenance_capex_schedule=maintenance_capex_schedule,
    )
    return {
        "revenue_changes": revenue_grid,
        "cost_changes": cost_grid,
        "scenarios": scenarios,
        "base_npv": calculate_npv(base_project["cash_flows"], discount_rate),
    }
