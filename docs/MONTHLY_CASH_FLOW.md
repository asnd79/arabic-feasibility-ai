# Monthly project cash-flow model

The optional monthly model lives in `core/monthly_cash_flow.py`. It is kept
separate from the existing annual model until the monthly calculations have
been independently validated and integrated deliberately.

## Timing convention

- Month 0 is the investment date; no operating revenue or cost is recognized.
- The initial investment and initial working capital are cash outflows in
  month 0.
- Initial working capital equals the working-capital percentage multiplied by
  month 1 revenue.
- At each operating month, the change in working capital is deducted from
  operating cash flow. A decrease in required working capital is therefore a
  cash inflow.
- All working capital remaining after the final operating month is released
  in that final month's cash flow.

## Inputs and outputs

The function accepts an initial investment, equal-length lists of monthly
revenue and operating costs, and an optional working-capital percentage of
revenue. It returns a cash-flow vector beginning with month 0, monthly detail
rows, initial working capital, and the number of operating months. The model
supports 1–600 months.

## Deliberate exclusions

This is an unlevered, pre-tax operating cash-flow model. It does not infer
taxes, depreciation, debt, equity contributions/distributions, inflation,
receivables/payables timing, inventory days, or salvage proceeds. Monthly
working capital is a simplified revenue-percentage proxy, not a substitute
for a balance-sheet working-capital schedule. Do not combine loan payments
with these project cash flows or present outputs as a jurisdiction-specific
tax or financing forecast.

## Validation

Reference tests cover month-0 funding, working-capital changes and final
release, zero-working-capital behavior, declining revenue, input validation,
and explicit reference calculations for NPV, IRR, payback, and break-even.
All sample amounts in tests are synthetic arithmetic fixtures, not market
quotes or investment recommendations.
