# Project JSON schema (versions 1 and 2)

This document describes the user-input fields accepted by `core/project_io.py`. It is a file-format reference, not a recommendation for project assumptions.

## Document envelope

A valid file contains exactly these top-level keys:

- `format`: `arabic-feasibility-ai-project`
- `schema_version`: integer `1` or `2` (new exports use `2`; version `1` remains importable)
- `project`: object containing only the allow-listed fields below

The importer accepts UTF-8 JSON text or bytes, rejects files larger than 256,000 bytes, duplicate JSON keys, non-string field names, invalid Unicode surrogates, control characters in text fields, unknown fields, and unsupported schema versions. Missing project fields receive the documented defaults. Booleans are not accepted as numbers. Version 1 files are migrated by supplying default multi-crop fields during import; exports always use version 2.

## Fields

| Field | Meaning / unit | Default | Accepted range |
|---|---|---:|---:|
| `currency` | Currency label (free text; not ISO-code validated) | `USD` | 1–12 characters |
| `initial_investment` | Initial project investment | 50,000 | 0–1e15 |
| `monthly_revenue` | Starter-model monthly revenue | 12,000 | 0–1e15 |
| `monthly_costs` | Starter-model monthly operating costs | 8,000 | 0–1e15 |
| `project_years` | Starter-model duration, years | 5 | 1–30 |
| `discount_rate_pct` | Discount rate, percent (e.g. 15 = 15%) | 15 | 0–100 |
| `fixed_costs` | Break-even fixed costs | 5,000 | 0–1e15 |
| `selling_price` | Break-even selling price per unit | 100 | 0–1e15 |
| `variable_cost` | Break-even variable cost per unit | 60 | 0–1e15 |
| `adv_revenue` | Advanced-model annual revenue in year 1 | 144,000 | 0–1e15 |
| `adv_costs` | Advanced-model annual operating costs | 96,000 | 0–1e15 |
| `adv_tax` | Operating tax rate, percent | 20 | 0–100 |
| `adv_growth` | Annual revenue growth, percent | 5 | -99–300 |
| `adv_cost_growth` | Annual operating-cost growth, percent | 0 | -99–300 |
| `adv_asset` | Depreciable asset cost | 50,000 | 0–1e15 |
| `adv_salvage` | Asset residual value for straight-line depreciation and final-year salvage proceeds | 0 | 0–1e15 |
| `adv_life` | Depreciation useful life, years | 5 | 1–50 |
| `adv_wc` | Working capital as a percentage of revenue | 10 | 0–100 |
| `adv_replacement_capex` | Comma-separated annual replacement-capex schedule text | Zero for each `project_years` year | 1–600 characters |
| `adv_stress_scenarios_json` | Analyst-defined, probability-free stress scenario JSON | `[]` | 2–6,000 characters |
| `quality_evidence_json` | Canonical evidence record list | `[]` | 2–100,000 characters |
| `quality_sections_json` | Structured market/technical/operational/legal narratives and evidence links | `{}` | 2–120,000 characters |
| `quality_market_sizing_json` | TAM/SAM/SOM calculation inputs and classifications | `{}` | 2–20,000 characters |
| `quality_tax_profile_json` | Country tax profile with source and reviewer metadata | `{}` | 2–10,000 characters |
| `quality_financial_reviewed` | Analyst attestation that material financial assumptions were reviewed | `false` | Boolean |
| `adv_loan` | Loan principal | 0 | 0–1e15 |
| `adv_rate` | Annual loan interest rate, percent | 10 | 0–100 |
| `adv_term` | Loan term, years | 5 | 1–30 |
| `mfg_capacity` | Manufacturing installed annual capacity, units | 10,000 | 1–1e15 |
| `mfg_utilization` | Manufacturing capacity utilization, percent | 75 | 0–100 |
| `mfg_price` | Manufacturing selling price per unit | 100 | 0–1e15 |
| `mfg_variable_cost` | Manufacturing variable cost per unit | 60 | 0–1e15 |
| `mfg_fixed_costs` | Manufacturing annual fixed costs | 200,000 | 0–1e15 |
| `mcf_months` | Monthly model horizon, months | 12 | 1–60 |
| `mcf_schedule_mode` | Monthly schedule mode (0 = flat, 1 = custom) | 0 | 0–1 |
| `mcf_revenue_series` | Custom monthly revenue values, comma/semicolon/newline separated | empty | 0–6,000 characters |
| `mcf_cost_series` | Custom monthly operating-cost values, comma/semicolon/newline separated | empty | 0–6,000 characters |
| `mcf_revenue` | Monthly model revenue | 12,000 | 0–1e15 |
| `mcf_costs` | Monthly model operating costs | 8,000 | 0–1e15 |
| `mcf_wc_method` | Working-capital method (0 = revenue percentage, 1 = operating cycle) | 0 | 0–1 |
| `mcf_wc` | Working capital as percentage of monthly revenue | 10 | 0–100 |
| `mcf_receivables_days` | Receivables collection days | 30 | 0–365 |
| `mcf_inventory_days` | Inventory holding days | 30 | 0–365 |
| `mcf_payable_days` | Supplier payable days | 15 | 0–365 |
| `report_project_name` | Project name displayed in reports | `مشروعي` | 1–120 characters |
| `mc_crop_count` | Number of crop plans in the multi-crop model | 2 | 1–12 |
| `mc_available_land` | Available farm land (hectares); zero disables the land constraint | 100 | 0–1e15 |
| `mc_shared_fixed` | Annual shared farm fixed costs | 20,000 | 0–1e15 |
| `mc_crop_plans_json` | JSON list of crop plans; empty list uses interface defaults | `[]` | 2–24,000 characters; list length must be 0 or match `mc_crop_count` |

## Important interpretation notes

- Percentage fields are stored as percentage points, not decimal fractions: `15` means 15%, not 0.15.
- The advanced model is annual. `adv_revenue` is year-1 revenue; `adv_growth` applies to later years. `adv_cost_growth` independently escalates operating costs from year 2; its default of 0 preserves constant nominal costs.
- `adv_replacement_capex` must contain exactly one non-negative finite amount for each project operating year. Values are deducted in the matching year; the model does not automatically depreciate replacement assets.
- `adv_stress_scenarios_json` contains analyst-entered shock cases. These are conditional what-if scenarios, not probability-weighted forecasts.
- Quality/evidence fields preserve study narratives, source records, market-sizing inputs, tax-profile metadata, and the financial-review attestation in project backups. These records are not automatically approved or legally/tax certified.
- `adv_salvage` is used as the straight-line depreciation residual value and is also added as final-year cash proceeds. The model does not calculate tax on asset disposal.
- The loan schedule is separate from unlevered project cash flows. This file format does not define equity cash flows or debt-service coverage.
- The schema allows a salvage value up to 1e15, but the depreciation calculation separately rejects a residual value greater than the asset cost.
- The schema limits imported project duration and loan term to 30 years. The advanced calculation functions have a defensive API limit of 100 years for direct callers.
- A currency label is free text. The application does not verify exchange rates, currency conversion, or country-specific tax rules.

## Compatibility policy

Do not silently repurpose or remove an existing field. A breaking change to field names, meanings, or units requires a new schema version and an explicit migration path. Version 2 adds validated multi-crop project inputs; version 1 files remain importable with default multi-crop settings. Add tests for both the new version and the migration of older valid project files.


The manufacturing model uses annual installed capacity, utilization, unit selling price, unit variable cost, and annual fixed costs to calculate production, operating profit, break-even units, break-even utilization, and margin of safety. Break-even utilization above 100% indicates the project cannot cover the entered fixed costs within installed capacity under the supplied unit economics. The manufacturing model is an operating model and does not itself calculate tax, financing, depreciation, or working capital.


The monthly cash-flow model supports either a working-capital percentage of revenue or an operating-cycle method: accounts receivable = monthly revenue × receivables days ÷ 30; inventory = monthly operating costs × inventory days ÷ 30; accounts payable = monthly operating costs × payable days ÷ 30; net working capital = receivables + inventory − payables. Do not combine both methods in one calculation. The initial balance is funded at month 0 and the remaining balance is released in the final modeled month.


When `mcf_schedule_mode` is 1, the app parses the custom monthly revenue and cost series and requires exactly `mcf_months` non-negative finite values in each series. Otherwise, the flat monthly inputs are repeated for the selected horizon. Custom series are stored as text in the project profile and validated again when used.
