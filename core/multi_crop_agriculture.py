"""Multi-crop annual farm operating model.

Each crop has its own area, yield, annual crop cycles, selling price and
variable cost assumptions. Shared annual fixed costs are applied once at farm
level; no arbitrary crop-level allocation is invented.
"""
from math import fsum, isfinite
from typing import Dict, List, Optional

from core.agriculture_model import calculate_agriculture_economics


_REQUIRED_CROP_FIELDS = {
    "crop_name",
    "cultivated_area_hectares",
    "yield_tonnes_per_hectare_per_cycle",
    "crop_cycles_per_year",
    "selling_price_per_tonne",
    "variable_costs_per_hectare_per_cycle",
}


def _finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be a finite number") from exc
    if not isfinite(result):
        raise ValueError(f"{name} must be a finite number")
    return result


def calculate_multi_crop_economics(
    crop_plans: List[Dict[str, object]],
    annual_shared_fixed_costs: float = 0.0,
    available_land_hectares: Optional[float] = None,
) -> Dict[str, object]:
    """Calculate crop-level economics and consolidated annual farm results.

    Crop areas are physical cultivated hectares; crop cycles affect annual
    output and variable costs, not the physical land-use sum. Shared fixed
    costs are counted once at farm level and are not allocated arbitrarily.
    """
    if not isinstance(crop_plans, list) or not 1 <= len(crop_plans) <= 30:
        raise ValueError("crop_plans must contain between 1 and 30 crop plans")

    fixed_costs = _finite("annual_shared_fixed_costs", annual_shared_fixed_costs)
    if fixed_costs < 0:
        raise ValueError("annual_shared_fixed_costs cannot be negative")

    land = None
    if available_land_hectares is not None:
        land = _finite("available_land_hectares", available_land_hectares)
        if land <= 0:
            raise ValueError("available_land_hectares must be greater than zero")

    seen_names = set()
    crop_rows = []
    areas = []
    productions = []
    revenues = []
    variable_costs = []

    for index, plan in enumerate(crop_plans):
        if not isinstance(plan, dict):
            raise ValueError(f"crop_plans[{index}] must be a dictionary")
        missing = _REQUIRED_CROP_FIELDS - set(plan)
        unknown = set(plan) - _REQUIRED_CROP_FIELDS
        if missing:
            raise ValueError(f"crop_plans[{index}] is missing fields: {', '.join(sorted(missing))}")
        if unknown:
            raise ValueError(f"crop_plans[{index}] has unknown fields: {', '.join(sorted(unknown))}")

        name = plan["crop_name"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"crop_plans[{index}].crop_name must be a non-empty string")
        clean_name = name.strip()
        normalized_name = clean_name.casefold()
        if normalized_name in seen_names:
            raise ValueError(f"Duplicate crop name: {clean_name}")
        seen_names.add(normalized_name)

        result = calculate_agriculture_economics(
            cultivated_area_hectares=plan["cultivated_area_hectares"],
            yield_tonnes_per_hectare_per_cycle=plan["yield_tonnes_per_hectare_per_cycle"],
            crop_cycles_per_year=plan["crop_cycles_per_year"],
            selling_price_per_tonne=plan["selling_price_per_tonne"],
            variable_costs_per_hectare_per_cycle=plan["variable_costs_per_hectare_per_cycle"],
            annual_fixed_costs=0.0,
        )
        areas.append(result["cultivated_area_hectares"])
        productions.append(result["annual_production_tonnes"])
        revenues.append(result["annual_revenue"])
        variable_costs.append(result["annual_variable_costs"])
        crop_rows.append({
            "crop_name": clean_name,
            "cultivated_area_hectares": result["cultivated_area_hectares"],
            "crop_cycles_per_year": result["crop_cycles_per_year"],
            "annual_production_tonnes": result["annual_production_tonnes"],
            "selling_price_per_tonne": result["selling_price_per_tonne"],
            "annual_revenue": result["annual_revenue"],
            "annual_variable_costs": result["annual_variable_costs"],
            "contribution_margin": result["annual_revenue"] - result["annual_variable_costs"],
            "variable_cost_break_even_price_per_tonne": result["break_even_selling_price_per_tonne"],
        })

    try:
        total_area = fsum(areas)
        total_production = fsum(productions)
        total_revenue = fsum(revenues)
        total_variable_costs = fsum(variable_costs)
        total_operating_costs = total_variable_costs + fixed_costs
        operating_profit = total_revenue - total_operating_costs
    except OverflowError as exc:
        raise ValueError("Consolidated farm totals exceed the supported numeric range") from exc

    totals = (total_area, total_production, total_revenue, total_variable_costs, total_operating_costs, operating_profit)
    if not all(isfinite(value) for value in totals):
        raise ValueError("Consolidated farm totals exceed the supported numeric range")
    if land is not None and total_area > land + max(1e-9, land * 1e-12):
        raise ValueError("Total crop area cannot exceed available land")

    contribution = total_revenue - total_variable_costs
    contribution_margin_ratio = contribution / total_revenue if total_revenue > 0 else None
    break_even_revenue = (
        fixed_costs / contribution_margin_ratio
        if contribution_margin_ratio is not None and contribution_margin_ratio > 0
        else None
    )
    if break_even_revenue is not None and not isfinite(break_even_revenue):
        raise ValueError("Break-even revenue exceeds the supported numeric range")

    return {
        "crop_rows": crop_rows,
        "crop_count": len(crop_rows),
        "cultivated_area_hectares": total_area,
        "available_land_hectares": land,
        "remaining_land_hectares": land - total_area if land is not None else None,
        "land_utilization_rate": total_area / land if land is not None else None,
        "annual_production_tonnes": total_production,
        "annual_revenue": total_revenue,
        "annual_variable_costs": total_variable_costs,
        "annual_shared_fixed_costs": fixed_costs,
        "total_operating_costs": total_operating_costs,
        "annual_operating_profit": operating_profit,
        "contribution_margin": contribution,
        "contribution_margin_ratio": contribution_margin_ratio,
        "break_even_revenue": break_even_revenue,
    }
