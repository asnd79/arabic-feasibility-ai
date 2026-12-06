"""Manufacturing operating economics and capacity break-even model."""

from math import isfinite


def _finite_nonnegative(name, value, *, allow_zero=True):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        valid = isfinite(float(value))
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not valid or value < 0 or (not allow_zero and value == 0):
        qualifier = "positive" if not allow_zero else "non-negative"
        raise ValueError(f"{name} must be finite and {qualifier}")


def calculate_manufacturing_economics(
    installed_annual_capacity_units,
    utilization_rate,
    selling_price_per_unit,
    variable_cost_per_unit,
    annual_fixed_costs,
):
    """Calculate annual manufacturing economics from capacity and unit costs.

    utilization_rate is a decimal between 0 and 1. Break-even utilization may
    exceed 100%, which indicates that the entered fixed costs cannot be
    covered within the installed capacity at the entered unit contribution.
    """
    _finite_nonnegative(
        "installed_annual_capacity_units", installed_annual_capacity_units,
        allow_zero=False,
    )
    for name, value in (
        ("utilization_rate", utilization_rate),
        ("selling_price_per_unit", selling_price_per_unit),
        ("variable_cost_per_unit", variable_cost_per_unit),
        ("annual_fixed_costs", annual_fixed_costs),
    ):
        _finite_nonnegative(name, value)

    if utilization_rate > 1:
        raise ValueError("utilization_rate must be between 0 and 1")

    try:
        annual_production_units = installed_annual_capacity_units * utilization_rate
        annual_revenue = annual_production_units * selling_price_per_unit
        annual_variable_costs = annual_production_units * variable_cost_per_unit
        total_operating_costs = annual_variable_costs + annual_fixed_costs
        annual_operating_profit = annual_revenue - total_operating_costs
    except OverflowError as exc:
        raise ValueError("manufacturing result exceeds the supported numeric range") from exc

    results = {
        "annual_production_units": annual_production_units,
        "unused_capacity_units": installed_annual_capacity_units - annual_production_units,
        "annual_revenue": annual_revenue,
        "annual_variable_costs": annual_variable_costs,
        "annual_fixed_costs": float(annual_fixed_costs),
        "total_operating_costs": total_operating_costs,
        "annual_operating_profit": annual_operating_profit,
        "unit_contribution_margin": selling_price_per_unit - variable_cost_per_unit,
    }
    for name, value in results.items():
        if not isfinite(float(value)):
            raise ValueError(f"{name} exceeds the supported numeric range")

    contribution = selling_price_per_unit - variable_cost_per_unit
    if contribution > 0:
        break_even_units = annual_fixed_costs / contribution
        if not isfinite(float(break_even_units)):
            raise ValueError("break-even units exceed the supported numeric range")
        break_even_utilization = break_even_units / installed_annual_capacity_units
        if not isfinite(float(break_even_utilization)):
            raise ValueError("break-even utilization exceeds the supported numeric range")
    else:
        break_even_units = None
        break_even_utilization = None

    margin_of_safety = None
    if break_even_units is not None and annual_production_units > 0:
        margin_of_safety = (
            (annual_production_units - break_even_units) / annual_production_units
        ) * 100
        if not isfinite(float(margin_of_safety)):
            raise ValueError("margin of safety exceeds the supported numeric range")

    results.update({
        "break_even_units": break_even_units,
        "break_even_utilization_rate": break_even_utilization,
        "margin_of_safety_pct": margin_of_safety,
        "break_even_within_installed_capacity": (
            break_even_units is not None
            and break_even_units <= installed_annual_capacity_units
        ),
    })
    return results
