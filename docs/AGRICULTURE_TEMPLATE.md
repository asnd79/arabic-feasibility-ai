# Agriculture feasibility template (single crop)

The first sector-specific template is a transparent annual operating model for
a single crop. The calculation function is
`core.agriculture_model.calculate_agriculture_economics`.

## User-supplied inputs

| Input | Unit / convention |
|---|---|
| Cultivated area | Hectares; must be greater than zero |
| Yield | Tonnes per hectare per crop cycle |
| Crop cycles | Integer number of cycles per year (1–12) |
| Selling price | Currency units per tonne |
| Seeds, fertilizer, crop protection, irrigation/energy, labor, harvest/post-harvest, other | Currency units per hectare per crop cycle |
| Annual fixed costs | Currency units per year |

All omitted variable-cost components default to zero. Unknown component names
are rejected so spelling mistakes do not silently understate costs.

## Formulas

- Annual production = cultivated hectares × yield per hectare per cycle × crop cycles.
- Annual revenue = annual production × selling price per tonne.
- Annual variable costs = sum of per-hectare, per-cycle variable costs × hectares × crop cycles.
- Total operating costs = annual variable costs + annual fixed costs.
- Annual operating profit = annual revenue − total operating costs.
- Break-even production = total operating costs ÷ selling price per tonne (when price is positive).
- Break-even yield per hectare per cycle = break-even production ÷ (hectares × crop cycles).
- Break-even selling price = total operating costs ÷ annual production (when production is positive).

## Scope and limitations

This is an operating unit-economics template, not a complete farm investment
model. It excludes land purchase/lease cash timing, irrigation infrastructure,
machinery capex, depreciation, financing, taxes, working capital, crop failure,
yield variability, quality grades, storage losses, price seasonality, rotation,
soil suitability, water rights, and logistics beyond the cost categories the
user enters. Multiple crops and mixed rotations require separate crop schedules
rather than treating one average yield as a universal farm assumption.

No market prices, yields, water requirements, taxes, or country-specific
regulatory assumptions are embedded. Source and date external agronomic and
market assumptions before using a real feasibility study. The JSON example is
explicitly fictional and exists only as a test fixture.
