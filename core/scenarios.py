"""Scenario analysis built on the validated core financial calculations."""

from math import isfinite

from core.financial_engine import (
    calculate_profit,
    calculate_roi,
    calculate_payback,
)


def _validate_scenario_inputs(initial_investment, monthly_revenue, monthly_costs,
                              revenue_change, cost_change):
    values = {
        "initial_investment": initial_investment,
        "monthly_revenue": monthly_revenue,
        "monthly_costs": monthly_costs,
        "revenue_change": revenue_change,
        "cost_change": cost_change,
    }
    for name, value in values.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a finite number")
        try:
            finite = isfinite(float(value))
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"{name} must be a finite number") from exc
        if not finite:
            raise ValueError(f"{name} must be a finite number")

    if initial_investment < 0:
        raise ValueError("initial_investment cannot be negative")
    if revenue_change < -1 or cost_change < -1:
        raise ValueError("Scenario changes cannot reduce revenue or costs below zero")


def calculate_scenario(
    initial_investment,
    monthly_revenue,
    monthly_costs,
    revenue_change=0,
    cost_change=0,
):
    _validate_scenario_inputs(
        initial_investment, monthly_revenue, monthly_costs,
        revenue_change, cost_change,
    )
    adjusted_revenue = monthly_revenue * (1 + revenue_change)
    adjusted_costs = monthly_costs * (1 + cost_change)

    profit = calculate_profit(adjusted_revenue, adjusted_costs)
    roi = calculate_roi(profit["annual_profit"], initial_investment)
    payback = calculate_payback(initial_investment, profit["monthly_profit"])

    return {
        "monthly_revenue": adjusted_revenue,
        "monthly_costs": adjusted_costs,
        "monthly_profit": profit["monthly_profit"],
        "annual_profit": profit["annual_profit"],
        "roi": roi,
        "payback_months": payback,
    }


def compare_scenarios(
    initial_investment,
    monthly_revenue,
    monthly_costs,
):
    # Validate once before constructing the standard scenario set.
    _validate_scenario_inputs(initial_investment, monthly_revenue, monthly_costs, 0, 0)
    return {
        "optimistic": calculate_scenario(
            initial_investment, monthly_revenue, monthly_costs,
            revenue_change=0.20, cost_change=-0.10,
        ),
        "base": calculate_scenario(
            initial_investment, monthly_revenue, monthly_costs,
        ),
        "pessimistic": calculate_scenario(
            initial_investment, monthly_revenue, monthly_costs,
            revenue_change=-0.20, cost_change=0.15,
        ),
    }
