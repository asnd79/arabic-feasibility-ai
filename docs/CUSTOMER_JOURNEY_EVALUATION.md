# Customer journey evaluation | تقييم تجربة العميل

**Evaluation date:** 2026-12-07  
**Build under test:** evidence-provenance development branch, PR #91  
**Test type:** automated end-to-end simulation using a fictional customer case; not a live commercial project or market study.

## 1. Fictional customer brief

A customer asks whether a small food-packaging factory in Egypt is financially attractive. The customer supplies these illustrative assumptions:

| Input | Value |
|---|---:|
| Initial investment | EGP 500,000 |
| Monthly revenue | EGP 180,000 |
| Monthly operating costs | EGP 135,000 |
| Project horizon | 5 years |
| Discount rate | 15% |
| Currency | EGP |

These figures are invented for software testing. They are not market quotations, verified Egyptian industry data, tax assumptions, or an investment recommendation.

## 2. Core financial calculation results

| Metric | Calculated result |
|---|---:|
| Monthly operating profit | EGP 45,000 |
| Annual operating profit | EGP 540,000 |
| Simple annual operating ROI | 108.00% |
| Simple payback | 11.11 months |
| NPV at 15% | EGP 1,310,163.75 |
| IRR | 105.02% |

The values are consistent with the model's documented starter-model formulas: constant annual operating profit, year-zero initial investment, and annual discounting. They do not include tax, financing, depreciation, inflation, working capital, replacement capex, or salvage proceeds. The payback is undiscounted.

## 3. Downside and probability-weighted scenarios

The scenario engine applies its documented standard shocks to the supplied base case:

| Scenario | Monthly revenue | Monthly costs | Annual operating profit | NPV at 15% |
|---|---:|---:|---:|---:|
| Optimistic | EGP 216,000 | EGP 121,500 | EGP 1,134,000 | EGP 3,301,343.88 |
| Base | EGP 180,000 | EGP 135,000 | EGP 540,000 | EGP 1,310,163.75 |
| Pessimistic | EGP 144,000 | EGP 155,250 | -EGP 135,000 | -EGP 952,540.94 |

With user-entered probabilities of 25% / 50% / 25%, respectively:

- Probability-weighted expected NPV: EGP 1,242,282.61.
- Probability of negative NPV: 25%.
- NPV standard deviation: approximately EGP 1,505,506.51.

The probability values are customer assumptions, not probabilities estimated from historical data. The result is conditional on the scenario shocks, cash flows, discount rate, and probabilities. It is not a forecast or guarantee.

The pessimistic case correctly produces an operating loss, negative NPV, and no payback result. This is a key safety behavior: the model does not present every scenario as profitable.

## 4. Evidence and decision-readiness journey

Two evidence states were tested:

1. All review attestations checked, but no source records: the evaluator correctly returns `insufficient_evidence`.
2. All review attestations checked and one valid source-dated evidence record with a recent publication date supplied: the evaluator returns `ready_for_human_review`.

The second status is deliberately limited to file organization for qualified human review. It does not certify the source's authority, the claim's truth, evidence sufficiency, regulatory compliance, or investment merit. The source record in the automated test is a synthetic placeholder, not a real Egyptian market source.

## 5. Report export checks

The customer-journey test creates both report formats and verifies:

- Excel file signature and workbook readability.
- Financial summary values in the summary sheet.
- Separate risk-scenario and decision-readiness worksheets.
- PDF file signature and non-empty generated output.

The application also includes risk metrics and scenario details in its advanced-model PDF/Excel exports, together with decision-readiness status, evidence freshness counts, review attestations, and a validated evidence/source register containing claim, value, publisher, URL, publication/retrieval dates, update frequency, confidence, and license-review status. The report register is capped at 25 evidence records and discloses when additional records are omitted. Invalid probability totals are not used to calculate weighted risk. Invalid evidence JSON is labelled as not evaluated.

This automated validation does not replace visual inspection of Arabic shaping, page breaks, right-to-left table layout, or the hosted deployment.

## 6. Automated quality gate

The latest completed full test-matrix run recorded in this evaluation was for commit `4034deed3db4d79093f48833448cf1cd2e747b06` (before the subsequent publication-freshness and evidence-register changes):

- 241 tests passed on Python 3.11.
- 241 tests passed on Python 3.12.
- 241 tests passed on Python 3.13.
- Core branch coverage was 87% on all three Python versions (above the 85% gate).
- CodeQL analysis passed on the earlier source-code head; a new scan is required after the publication-freshness logic change.

A later run (#479270) executed 247 tests and exposed three failures on Python 3.11/3.12: one test still treated retrieval time as evidence freshness, one expected the previous Arabic-font error wording, and one exposed incorrect Arabic Unicode-range detection for Arabic text embedded in English reports. The test fixture and PDF detection/error behavior have since been corrected on the branch. These fixes, the dedicated user-assumption register, and the mixed-language PDF regression tests still require a fresh full CI run; do not treat them as validated until then. CodeQL completed successfully for the source head associated with run #479270.

The tests include an end-to-end fictional customer journey and a downside case. This verifies tested code paths, not the correctness of real-world market assumptions or every possible user journey.

## 6A. Report delivery improvements

The report export layer now adds a branded preliminary cover page, issue timestamp, document status/version, confidentiality label, and page numbering. Excel exports include a document-metadata worksheet and respect the selected language for worksheet labels and reading direction. Advanced reports add a bounded interpretation of NPV, IRR, simple payback, and DSCR, plus an explicit limitations register.

These are presentation and interpretation improvements, not independent validation of market data or a substitute for professional review. The report remains a preliminary financial assessment unless complete sector, market, technical, legal, and jurisdiction-specific evidence is collected and reviewed.

## 7. Product evaluation

These are engineering and product-readiness judgements, not statistical measurements.

| Dimension | Score / 10 | Assessment |
|---|---:|---|
| Core financial calculations and validation | 8.5 | Good foundation, documented formulas and meaningful automated tests |
| Scenario and downside analysis | 8.0 | Useful transparent scenarios; probabilities remain user-supplied |
| Evidence provenance and source governance | 6.0 | Structure and guardrails exist; live ingestion, source licensing and authority checks remain incomplete |
| PDF/Excel report capability | 6.5 | Exports now distinguish user assumptions from sourced evidence and include provenance, risk, and readiness; mixed-language rendering fixes await CI and hosted Arabic visual QA |
| Customer workflow and ease of use | 6.0 | Useful breadth, but many tabs and manual JSON evidence entry create friction |
| Commercial / institutional readiness | 4.5 | No persistent customer accounts, live verified market-data feeds, jurisdiction-specific tax/regulatory engine, or external validation yet |

**Overall current prototype rating: 6.6 / 10.**

The calculation engine is ahead of the customer experience and data layer. The project is a promising analytical prototype, but it is not yet a premium institutional feasibility platform and should not be marketed as a bankable study generator.

## 8. Highest-priority improvements

1. Replace manual evidence JSON entry with guided evidence forms, source links, upload/import, and validation feedback.
2. Create a single guided customer workflow: project intake → sector model → evidence collection → financial analysis → downside/risk → human review → branded report.
3. Improve financial-model reconciliation so starter, advanced, monthly, and sector-specific outputs cannot be confused or silently diverge.
4. Add licensed, tested, country-specific datasets and dated evidence capture before presenting market benchmarks.
5. Complete Arabic PDF visual QA on the hosted environment and add representative report samples using clearly synthetic data.
6. Validate outputs with qualified finance professionals and real customer feedback before increasing commercial claims or prices.

## 9. Release boundary

The feature branch and PR #91 remain separate from `main`. This evaluation does not authorize merging, public release, or claims that the platform provides bank-approved or investment-certified studies.
