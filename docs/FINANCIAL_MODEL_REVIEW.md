# Financial Model Review Guide

This guide defines the interpretation boundaries for the current feasibility-model calculations. It is a review checklist, not a substitute for jurisdiction-specific accounting or tax advice.

## 1. Keep project and equity cash flows separate

- The advanced project cash-flow builder produces unlevered project cash flows. Do not subtract loan principal or interest from those flows.
- The loan amortization schedule is a separate financing schedule. To calculate equity IRR or equity NPV, build a dedicated equity cash-flow series that includes equity contributions, debt drawdowns, debt service, and distributions.
- Do not compare an unlevered project IRR with an equity hurdle rate without reconciling the cash-flow basis.

## 2. Discount-rate and period consistency

- Annual cash flows require an effective annual discount rate.
- Monthly cash flows require an effective monthly rate. Convert an effective annual rate using: monthly rate = (1 + annual rate)^(1/12) - 1.
- Do not divide a nominal annual rate by 12 unless the rate convention explicitly permits that conversion.
- Nominal cash flows should be discounted with nominal rates; real cash flows should be discounted with real rates.

## 3. Current advanced annual model boundaries

The current annual project model:
- Applies operating tax to positive EBIT in each year and does not carry tax losses forward.
- Uses a constant annual operating-cost input while revenue may grow. This is a simplifying assumption, not a forecast of inflation or cost escalation.
- Funds working capital from first-year revenue, adjusts it as revenue changes, and releases the balance in the final year.
- Adds the entered salvage proceeds at the end of the project but does not calculate disposal tax from asset book value.
- Treats depreciation as a non-cash operating deduction and adds it back to free cash flow.

These assumptions must be replaced or explicitly accepted in a client-grade model when material.

## 4. IRR interpretation

- IRR is a rate that makes NPV equal to zero for the supplied cash-flow series.
- IRR may be absent or non-unique for non-conventional cash flows.
- The implementation returns no IRR when the cash-flow sequence has more than one sign change. This is deliberately conservative: it avoids presenting a sampled root as unique when tangent or closely spaced roots may exist.
- A missing IRR is not proof that the project is infeasible. Review NPV at the required return, the complete cash-flow timeline, and alternative return measures.
- Never report IRR without stating the cash-flow basis, period, and search/interpretation limitations.

## 5. Minimum review before issuing a client report

- Reconcile investment uses and sources to supporting quotations or documents.
- Validate sales volume, price, utilization, seasonality, collection periods, and customer concentration.
- Validate variable and fixed costs separately, including escalation and capacity constraints.
- Review working-capital assumptions for receivables, inventory, and payables rather than relying only on a revenue percentage.
- Check taxes, duties, licensing, depreciation lives, financing terms, and asset-disposal treatment for the project jurisdiction.
- Run downside, base, and upside scenarios and identify the variables that drive the investment decision.
- Reconcile annual and monthly models where both are used.
- Have a qualified reviewer sign off on material assumptions and calculations.

## 6. Reporting language

Use wording such as "preliminary estimate based on stated assumptions" until evidence has been collected and the model has been reviewed. Clearly label user-entered defaults and never present example inputs as market research.
