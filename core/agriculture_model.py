"""Transparent annual unit-economics model for a single-crop agriculture project.

All prices and costs are user-supplied. The model does not supply market
benchmarks, yield forecasts, country tax rules, financing, or irrigation design.
"""

from math import fsum, isfinite
from typing import Dict


COST_COMPONENTS = (
    "seeds",
    "fertilizer",
    "crop_protection",
    "irrigation_energy",
    "labor",
    "harvest_postharvest",
    "other",
)


def _number(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not isfinite(result):
        raise ValueError(f"{name} must be a finite number")
    return result


def calculate_agriculture_economics(
    cultivated_area_hectares: float,
    yield_tonnes_per_hectare_per_cycle: float,
    crop_cycles_per_year: int,
    selling_price_per_tonne: float,
    variable_costs_per_hectare_per_cycle: Dict[str, float],
    annual_fixed_costs: float = 0.0,
) -> Dict[str, object]:
    """Calculate annual production, revenue, costs, profit, and break-even.

    Variable cost entries are amounts per cultivated hectare per crop cycle.
    Omitted known cost components are treated as zero; unknown component names
    are rejected to prevent silent omission or misspelling.
    """
    area = _number("cultivated_area_hectares", cultivated_area_hectares)
    yield_rate = _number(
        "yield_tonnes_per_hectare_per_cycle",
        yield_tonnes_per_hectare_per_cycle,
    )
    price = _number("selling_price_per_tonne", selling_price_per_tonne)
    fixed_costs = _number("annual_fixed_costs", annual_fixed_costs)

    if area <= 0:
        raise ValueError("cultivated_area_hectares must be greater than zero")
    if yield_rate < 0 or price < 0 or fixed_costs < 0:
        raise ValueError("Yield, selling price, and fixed costs cannot be negative")
    if (
        isinstance(crop_cycles_per_year, bool)
        or not isinstance(crop_cycles_per_year, int)
        or not 1 <= crop_cycles_per_year <= 12
    ):
        raise ValueError("crop_cycles_per_year must be an integer between 1 and 12")
    if not isinstance(variable_costs_per_hectare_per_cycle, dict):
        raise ValueError("variable_costs_per_hectare_per_cycle must be a dictionary")

    unknown = set(variable_costs_per_hectare_per_cycle) - set(COST_COMPONENTS)
    if unknown:
        raise ValueError(f"Unknown variable cost components: {', '.join(sorted(unknown))}")

    cost_breakdown = {}
    for component in COST_COMPONENTS:
        amount = _number(
            f"variable_costs_per_hectare_per_cycle.{component}",
            variable_costs_per_hectare_per_cycle.get(component, 0.0),
        )
        if amount < 0:
            raise ValueError(f"{component} cannot be negative")
        cost_breakdown[component] = amount

    production = area * yield_rate * crop_cycles_per_year
    revenue = production * price
    try:
        variable_cost_per_hectare_cycle = fsum(cost_breakdown.values())
    except OverflowError as exc:
        raise ValueError("variable cost total is outside the supported numeric range") from exc
    annual_variable_costs = (
        variable_cost_per_hectare_cycle * area * crop_cycles_per_year
    )
    total_operating_costs = annual_variable_costs + fixed_costs
    operating_profit = revenue - total_operating_costs

    derived = {
        "annual_production_tonnes": production,
        "annual_revenue": revenue,
        "annual_variable_costs": annual_variable_costs,
        "total_operating_costs": total_operating_costs,
        "annual_operating_profit": operating_profit,
    }
    for name, value in derived.items():
        if not isfinite(value):
            raise ValueError(f"{name} is outside the supported numeric range")

    # Solve contribution margin, not total cost / selling price.
    # Variable costs scale with output, so subtract variable cost per tonne
    # before calculating the production required to cover fixed costs.
    variable_cost_per_tonne = (
        annual_variable_costs / production if production > 0 else None
    )
    contribution_per_tonne = (
        price - variable_cost_per_tonne
        if variable_cost_per_tonne is not None else None
    )
    break_even_production = (
        fixed_costs / contribution_per_tonne
        if contribution_per_tonne is not None and contribution_per_tonne > 0
        else None
    )
    annual_hectare_cycles = area * crop_cycles_per_year
    break_even_yield = (
        break_even_production / annual_hectare_cycles
        if break_even_production is not None else None
    )
    break_even_price = (
        total_operating_costs / production if production > 0 else None
    )
    for name, value in (
        ("break-even production", break_even_production),
        ("break-even yield", break_even_yield),
        ("break-even selling price", break_even_price),
    ):
        if value is not None and not isfinite(value):
            raise ValueError(f"{name} is outside the supported numeric range")

    return {
        **derived,
        "cultivated_area_hectares": area,
        "crop_cycles_per_year": crop_cycles_per_year,
        "yield_tonnes_per_hectare_per_cycle": yield_rate,
        "selling_price_per_tonne": price,
        "variable_costs_per_hectare_per_cycle": cost_breakdown,
        "variable_cost_per_hectare_per_cycle": variable_cost_per_hectare_cycle,
        "annual_fixed_costs": fixed_costs,
        "break_even_production_tonnes": break_even_production,
        "break_even_yield_tonnes_per_hectare_per_cycle": break_even_yield,
        "break_even_selling_price_per_tonne": break_even_price,
    }
