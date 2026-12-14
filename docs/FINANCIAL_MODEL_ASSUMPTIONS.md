# Financial model assumptions and formula reference

This document describes the calculations currently implemented in the application. It is a transparency and testing reference, not an accounting standard, tax opinion, valuation opinion, or investment recommendation.

## 1. Core operating model

The starter model assumes monthly revenue and operating costs remain constant over the modeled period:

- Monthly operating profit = monthly revenue − monthly operating costs.
- Annual operating profit = monthly operating profit × 12.
- Year 0 cash flow = − initial investment.
- Each modeled operating year receives the same annual operating profit.

The core model does not separately model working capital, depreciation, financing, taxes, inflation, changing prices, or replacement capital expenditure.

## 2. Discounted cash flow

For cash flows indexed from year 0:

`NPV = Σ(CF_t / (1 + r)^t)`

where `CF_t` is the cash flow at year `t`, and `r` is the annual discount rate as a decimal. Year 0 is not discounted.

The IRR is the discount rate that makes NPV equal to zero. The implementation searches a broad range in log-discount-factor space and returns a value only when it detects one root. It returns no value when it detects no root or multiple roots. As an additional conservative guard, it returns no IRR whenever the cash-flow sequence has more than one sign change. This follows the sign-change bound for positive roots and prevents a sampled scan from presenting a tangent or closely spaced root as a unique result. This may withhold an IRR even where a particular non-conventional series has one economically relevant root; review NPV and the full cash-flow profile instead. A finite sampling scan still cannot mathematically guarantee uniqueness for all possible cash flows.

## 3. Return and payback indicators

- Annual ROI (%) = annual operating profit ÷ initial investment × 100.
- Starter payback (months) = initial investment ÷ positive monthly operating profit.
- Advanced simple payback (years) is interpolated in the year when cumulative, undiscounted project cash flow first reaches zero. It is not discounted payback and returns no value if recovery does not occur during the modeled period.

ROI is a simple operating-profit ratio; it is not a complete equity return or project IRR.

## 4. Break-even

`Break-even units = fixed costs ÷ (selling price per unit − variable cost per unit)`

The calculation is unavailable when fixed costs are negative or the unit contribution margin is zero or negative. Users enter break-even assumptions separately, so they must reconcile them with the operating model.

## 5. Advanced annual project cash flow

The advanced model uses the following simplified sequence:

1. Initial working capital = Year 1 revenue × working-capital percentage.
2. Year 0 outflow = − (initial investment + initial working capital).
3. Revenue in year `t` = Year 1 revenue × (1 + annual growth)^(t−1).
4. EBIT = revenue − operating costs − annual depreciation.
5. Operating tax = max(0, EBIT × tax rate), calculated separately each year.
6. NOPAT = EBIT − operating tax.

Annual depreciation is applied only through the entered asset useful life. If the project horizon is longer, depreciation is zero in subsequent years; if the project ends earlier, only modeled project years receive depreciation. The Streamlit application passes the asset useful life to both the base annual model and every NPV sensitivity scenario. The calculation API keeps its prior behavior when `depreciation_years` is omitted, treating the supplied annual depreciation as applicable throughout the project horizon for backward compatibility.
7. Change in working capital = current-year working capital − prior-year working capital.
8. Annual free cash flow = NOPAT + depreciation − change in working capital − maintenance CAPEX.

Maintenance CAPEX is an optional annual schedule. It reduces unlevered project free cash flow (and therefore project NPV, IRR, and payback) and is also deducted once from operating CFADS for DSCR. The CFADS calculation is independently derived from NOPAT, depreciation, working-capital movement, and the same maintenance CAPEX amount; it does not subtract project free cash flow again. A missing schedule defaults to zero for backward compatibility. The interface accepts one non-negative finite amount per project year; comma, semicolon, or newline separators are supported. Maintenance CAPEX is treated as a cash outflow and is not assigned a separate tax-depreciation shield by this simplified model; tax treatment of maintenance assets must be supplied or reviewed separately.
9. In the final year, add salvage proceeds and release the remaining working capital.

Annual operating costs may now be escalated using a separate annual cost-growth assumption; the default is 0%, which preserves constant nominal costs. Revenue and cost growth are compounded independently. By default tax losses are not carried forward and do not create tax refunds. Setting `tax_loss_carryforward=True` in `build_project_cash_flows` (and in the NPV sensitivity matrix) accumulates operating losses (negative EBIT) in a loss pool that offsets later positive EBIT before tax is applied; annual rows then also report `tax_loss_used` and `tax_loss_balance`. The pool has no expiry period and no cap on the share of taxable income it may offset, and losses never create refunds, so jurisdictions with expiry or offset limits (for example a maximum number of carry-forward years or a percentage cap) must be reviewed separately. In the Streamlit interface it is the "Tax-loss carryforward" selector on the advanced model tab (off by default) and is saved in project files as `adv_tax_loss_cf`. Tax treatment of asset disposals, tax depreciation rules, jurisdiction-specific rules, inflation, price escalation beyond the entered growth assumptions, and replacement capex are not modeled. Salvage proceeds are added as cash proceeds without a tax adjustment.

## 6. Depreciation and loan schedule

Straight-line depreciation:

`Annual depreciation = (asset cost − salvage value) ÷ useful life`

The loan schedule uses annual level payments. Advanced loan and project durations are limited to 100 years at the calculation API boundary to avoid unbounded resource use. Numeric overflow in payment, project growth, and NPV calculations is rejected explicitly rather than returned as an infinite result. For principal `P`, annual interest rate `i`, and term `n`:

`Payment = P × i × (1+i)^n ÷ ((1+i)^n − 1)`

For a zero-interest loan, payment = `P ÷ n`. Each year's interest is opening balance × rate; principal repayment is payment less interest, with the final period adjusted to clear the remaining balance.

The loan schedule is deliberately separate from unlevered project cash flows. It must not be subtracted from project free cash flows and then presented as project IRR. A separate equity cash-flow model is required for equity returns, debt service coverage, and financing covenants.

## 7. Validation and use

Inputs are checked for type, range, and finite numeric values. JSON project files are bounded in size, versioned, allow-listed, and reject duplicate object keys. These checks improve input safety; they do not prove that user assumptions are commercially realistic.

Before using outputs for financing or investment decisions, reconcile the model against independently prepared cash-flow schedules and have the assumptions reviewed by qualified finance, accounting, and tax professionals.


## 8. Model review checklist

Before issuing a client-facing report:

- Reconcile investment uses and sources to supporting quotations or documents.
- Validate sales volume, price, utilization, seasonality, collection periods, and customer concentration.
- Validate variable and fixed costs separately, including escalation and capacity constraints.
- Review working capital for receivables, inventory, and payables rather than relying only on a revenue percentage.
- Check jurisdiction-specific taxes, duties, licensing, depreciation lives, financing terms, and asset-disposal treatment.
- Run downside, base, and upside scenarios and identify the variables that drive the investment decision.
- Reconcile annual and monthly models where both are used.
- Have a qualified reviewer sign off on material assumptions and calculations.

Use wording such as "preliminary estimate based on stated assumptions" until evidence has been collected and the model has been reviewed. Clearly label user-entered defaults and never present example inputs as market research.


## 9. Advanced NPV sensitivity matrix

The advanced sensitivity matrix recalculates the complete annual unlevered project cash-flow model for each combination of year-one revenue and base operating-cost shocks. The entered maintenance CAPEX schedule is held constant across the grid and deducted in every scenario. The default grid is -20%, -10%, 0%, +10%, and +20% for each variable. The entered revenue-growth and operating-cost-growth assumptions, tax rate, depreciation, working-capital percentage, salvage proceeds, project duration, and discount rate remain unchanged across the matrix. Working capital is recalculated from the shocked revenue. The 0% revenue / 0% cost cell must equal the base-case NPV. This is a deterministic two-variable sensitivity matrix, not a probability-weighted forecast or a Monte Carlo risk model.


## 10. Manufacturing capacity model

The manufacturing operating model calculates annual production = installed annual capacity × utilization rate. Revenue = production × selling price per unit. Variable operating costs = production × variable cost per unit. Operating profit = revenue − variable costs − annual fixed costs. Break-even units = annual fixed costs ÷ (selling price per unit − variable cost per unit), when unit contribution is positive. Break-even utilization = break-even units ÷ installed annual capacity. A break-even utilization above 100% means the stated unit economics and fixed costs cannot be covered within installed capacity. Margin of safety = (actual production − break-even units) ÷ actual production × 100. This operating model excludes taxes, financing, depreciation, working capital, production downtime, yield losses, and replacement capex; these require separate model inputs and review.


## 11. Monthly working-capital operating cycle

The monthly model can estimate net working capital using either a percentage of revenue or an operating-cycle method. In operating-cycle mode: receivables = monthly revenue × receivables days ÷ 30; inventory = monthly operating costs × inventory days ÷ 30; payables = monthly operating costs × payable days ÷ 30; net working capital = receivables + inventory − payables. The two methods cannot be combined in the same calculation. The first month's net working-capital balance is funded at month 0, monthly increases reduce free cash flow, decreases release cash, and the remaining balance is released in the final modeled month. The operating-cycle approximation assumes a 30-day month and does not model aging buckets, bad debts, inventory obsolescence, supplier credit limits, or intra-month timing.


## 12. Custom monthly operating schedules

The monthly interface supports either repeating flat monthly revenue and cost assumptions or entering a custom amount for each modeled month. Custom series must contain exactly one finite, non-negative value per month; comma, semicolon, and newline separators are accepted. The monthly engine calculates working-capital movements from each month's actual revenue and operating costs. The interface still does not infer seasonality, sales forecasts, or collection patterns; users must supply the monthly series from project-specific evidence.


## 13. Project financing, equity returns, and DSCR

The financing model receives annual unlevered project cash flows, with the initial investment at year 0, and a separate level-payment amortizing loan:

- Initial equity cash flow = year-0 project outflow + loan proceeds.
- Annual debt service = scheduled principal repayment + interest.
- Annual equity cash flow = project cash flow − debt service.
- Project IRR and NPV are calculated from unlevered project cash flows.
- Equity IRR is calculated from the levered equity cash-flow series.
- DSCR = annual project cash flow available for debt service (CFADS input/proxy) ÷ scheduled principal and interest.
- Minimum and average DSCR are calculated only over years with positive scheduled debt service.

The current Streamlit integration supplies the advanced model's annual operating cash flow after simplified operating tax, working-capital movements, and scheduled maintenance CAPEX as the CFADS proxy. Maintenance CAPEX is also deducted from unlevered project cash flow, so project NPV/IRR and equity cash flows reflect the capital spending. It intentionally excludes final-year salvage proceeds and the terminal release of working capital from the DSCR numerator, while those proceeds remain in project cash flow and equity cash flow. The same maintenance amount is deducted once in project free cash flow and once in the separately derived CFADS measure; these are parallel measures, not sequential deductions. This proxy is not automatically equivalent to every lender's CFADS definition. Before using DSCR for a financing application, adjust the cash-flow definition for the lender's treatment of maintenance capex, lease payments, cash taxes, reserves, extraordinary items, and other debt obligations.

The calculation API accepts `cfads_cash_flows` explicitly, with exactly one finite operating CFADS value for each project operating year. When this argument is omitted, the API retains a backward-compatible legacy fallback that uses project operating cash flows as a CFADS proxy and labels the result `project_cash_flows_legacy`. That fallback cannot distinguish recurring operating cash from terminal salvage or working-capital release. Do not use legacy-basis DSCR in client-facing financing conclusions unless the supplied project cash flows have been independently confirmed to match the lender's CFADS definition. The application integration supplies explicit operating CFADS and labels its basis in the result.

If the loan term extends beyond the project operating horizon, post-project debt-service years are explicitly included with zero project cash flow; this exposes the remaining debt obligation instead of hiding it. A negative DSCR indicates negative cash available for debt service. A DSCR of zero means no cash flow is available in a year with debt service. No DSCR is reported for years without scheduled debt service.

The initial model assumes annual level-payment debt and one loan. It does not model arrangement fees, commitment fees, grace periods, balloon payments, multiple tranches, variable interest rates, refinancing, covenant headroom, debt sculpting, taxes on financing, or country-specific lender rules. Equity IRR may be unavailable when no unique supported root is found; do not replace an unavailable IRR with a guessed value.


## 14. Multi-crop agriculture operating model

The multi-crop model accepts up to 30 crop plans. Each crop has a distinct cultivated area, yield per hectare per cycle, number of cycles per year, selling price, and variable costs per hectare per cycle. Crop cycles scale annual output and variable costs but do not multiply the physical land area. The sum of crop areas is checked against available land when that constraint is supplied.

Shared annual farm fixed costs are counted once at consolidated farm level and are not arbitrarily allocated to individual crops. The model reports crop-level annual production, revenue, variable costs, and contribution margin, then consolidates farm revenue, variable costs, fixed costs, operating profit, contribution margin ratio, and break-even revenue. Break-even revenue is unavailable when total contribution margin is zero or negative. Crop-level variable-cost break-even prices exclude shared fixed costs and must not be mistaken for fully loaded crop break-even prices.

The model does not infer crop rotation compatibility, planting calendars, water availability, soil suitability, yield interactions, shared machinery capacity, storage constraints, post-harvest losses, market price seasonality, taxes, financing, or farm capital expenditure. These require project-specific agronomic and commercial evidence.


## 15. Multi-crop Streamlit interface

The bilingual interface exposes up to 12 crop plans from the validated engine. Each plan accepts crop name, physical hectares, yield per hectare per cycle, cycles per year, selling price per tonne, and total variable cost per hectare per cycle. The variable-cost input is mapped to a generic cost bucket and is not an itemized cost breakdown. Shared annual fixed costs are entered once for the farm. Available land is an optional constraint: entering zero disables the constraint; otherwise the sum of crop areas cannot exceed available land. Crop cycles scale annual output and variable costs, not physical area. Crop-level variable-cost break-even prices exclude shared fixed costs. The interface reports annual production, revenue, operating costs, operating profit, land utilization when constrained, contribution margin ratio, farm break-even revenue, and crop-level results. The same agronomic, seasonal, tax, financing, and capex limitations described in section 14 remain applicable.


## 16. Multi-crop persistence and exports

Project schema version 2 stores the multi-crop inputs as a validated JSON list, including crop names, physical area, yield per hectare per cycle, annual cycles, selling price, and total variable cost per hectare per cycle. Version 1 project files remain importable and receive default multi-crop settings. Import validates crop plans through the same multi-crop engine and rejects inconsistent counts, invalid plans, or land over-allocation. The multi-crop tab generates dedicated PDF and Excel reports containing consolidated annual farm metrics and crop-level operating rows. Reports are generated from the current visible inputs; they do not add agronomic, seasonal, tax, financing, or capex assumptions.
