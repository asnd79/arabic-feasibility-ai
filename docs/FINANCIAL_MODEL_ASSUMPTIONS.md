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

The IRR is the discount rate that makes NPV equal to zero. The implementation searches a broad range in log-discount-factor space and returns a value only when it detects one root. It returns no value when it detects no root or multiple roots. A finite sampling scan cannot mathematically guarantee detection of extremely close roots or tangent roots; non-conventional cash flows require an independent financial calculator or spreadsheet review.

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
7. Change in working capital = current-year working capital − prior-year working capital.
8. Annual free cash flow = NOPAT + depreciation − change in working capital.
9. In the final year, add salvage proceeds and release the remaining working capital.

The model assumes annual operating costs stay constant even when revenue grows. Tax losses are not carried forward and do not create tax refunds. Tax treatment of asset disposals, tax depreciation rules, jurisdiction-specific rules, inflation, price escalation, and replacement capex are not modeled. Salvage proceeds are added as cash proceeds without a tax adjustment.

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
