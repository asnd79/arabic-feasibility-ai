
from core.financial_engine import (
    calculate_profit,
    calculate_roi,
    calculate_payback,
)


def calculate_scenario(
    initial_investment,
    monthly_revenue,
    monthly_costs,
    revenue_change=0,
    cost_change=0,
):
    adjusted_revenue = monthly_revenue * (1 + revenue_change)
    adjusted_costs = monthly_costs * (1 + cost_change)

    profit = calculate_profit(
        adjusted_revenue,
        adjusted_costs,
    )

    roi = calculate_roi(
        profit["annual_profit"],
        initial_investment,
    )

    payback = calculate_payback(
        initial_investment,
        profit["monthly_profit"],
    )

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
    return {
        "optimistic": calculate_scenario(
            initial_investment,
            monthly_revenue,
            monthly_costs,
            revenue_change=0.20,
            cost_change=-0.10,
        ),

        "base": calculate_scenario(
            initial_investment,
            monthly_revenue,
            monthly_costs,
        ),

        "pessimistic": calculate_scenario(
            initial_investment,
            monthly_revenue,
            monthly_costs,
            revenue_change=-0.20,
            cost_change=0.15,
        ),
    }
