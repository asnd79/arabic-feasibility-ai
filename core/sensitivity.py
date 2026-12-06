"""Sensitivity analysis using the shared validated financial engine."""

from core.financial_engine import calculate_profit, calculate_roi


def calculate_sensitivity(
    initial_investment,
    monthly_revenue,
    monthly_costs,
):
    # Validate the base assumptions before applying scenario multipliers.
    calculate_profit(monthly_revenue, monthly_costs)
    if isinstance(initial_investment, bool) or not isinstance(initial_investment, (int, float)):
        raise ValueError("initial_investment must be a finite number")
    from math import isfinite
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
