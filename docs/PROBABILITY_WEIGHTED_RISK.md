# Probability-weighted risk analysis

The risk-analysis engine evaluates user-defined project cash-flow scenarios
using the shared, validated NPV calculation.

## Inputs

Each scenario contains:
- A unique, non-empty name.
- A probability between 0 and 1.
- A cash-flow series beginning with a strictly negative initial investment,
  followed by 1 to 100 operating-year cash flows. All scenarios must use the
  same number of periods.

Scenario probabilities must sum to 1 within a configurable numeric tolerance.
When the total differs from 1 only within that tolerance, the engine normalizes
the accepted weights before calculating expected NPV, dispersion, and downside
probability. Each result preserves both the original `entered_probability`
and the normalized `probability` used in the calculations. The reported
`probability_total` remains the sum of the originally entered weights for
auditability. The discount rate must be greater than -100%.

## Outputs

- **Expected NPV:** sum of each scenario NPV multiplied by its probability.
- **Probability of negative NPV:** sum of probabilities for scenarios whose NPV
  is strictly below zero.
- **NPV standard deviation:** probability-weighted dispersion of scenario NPVs.
- **Best- and worst-case NPV:** extrema among the supplied scenarios.
- **Scenario NPVs:** auditable values for each named case.

## Interpretation and limitations

Probabilities are explicit user assumptions, not model-generated forecasts.
Expected NPV is conditional on the supplied scenarios and probabilities; it is
not a guarantee, a risk-adjusted discount rate, or a statistical confidence
interval. Scenario construction, cash-flow evidence, discount-rate selection,
correlation between assumptions, and tail risks remain the analyst's
responsibility. The module does not fetch market data or estimate scenario
probabilities.

Use a sufficient set of plausible, mutually exclusive outcomes. Do not assign
probabilities merely to make the expected NPV positive. Compare this output
with sensitivity analysis, financing constraints, and the underlying evidence
quality before making an investment decision.


## Client report inclusion

When the advanced financial model produces a valid report, the PDF and Excel exports include the probability-weighted expected NPV, probability of negative NPV, NPV dispersion, and a scenario-level table. The report labels scenario probabilities as user inputs, not forecasts. If the probability controls do not total 100%, the probability-weighted section is omitted rather than calculated from invalid weights.
