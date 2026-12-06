
def calculate_sensitivity(
    initial_investment,
    monthly_revenue,
    monthly_costs,
):
    revenue_changes = [-0.20, -0.10, 0, 0.10, 0.20]
    cost_changes = [-0.20, -0.10, 0, 0.10, 0.20]

    results = []

    for revenue_change in revenue_changes:
        row = []

        for cost_change in cost_changes:
            adjusted_revenue = monthly_revenue * (
                1 + revenue_change
            )

            adjusted_costs = monthly_costs * (
                1 + cost_change
            )

            monthly_profit = (
                adjusted_revenue - adjusted_costs
            )

            annual_profit = monthly_profit * 12

            roi = (
                annual_profit / initial_investment * 100
                if initial_investment > 0
                else None
            )

            row.append({
                "monthly_profit": monthly_profit,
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
