# Changelog

## Unreleased

- Include scheduled maintenance CAPEX in unlevered project cash flows, NPV/IRR/payback, NPV sensitivity, and operating CFADS/DSCR; older calls default to zero.
- Accept comma-, semicolon-, and newline-separated maintenance CAPEX schedules, consistent with project schema documentation.


Notable project changes are documented here. This file follows a lightweight Keep a Changelog structure; entries remain under **Unreleased** until a version is formally published.

## [Unreleased]

### Added
- Seeded randomized invariant tests (IRR is an NPV root, loans amortize to zero, monthly totals reconcile, sensitivity centre equals base NPV, carryforward never raises tax).
- Optional tax-loss carryforward (`tax_loss_carryforward`) in the advanced annual project model, NPV sensitivity matrix, bilingual advanced-model selector, report summary and project profiles (`adv_tax_loss_cf`), reporting `tax_loss_used` and `tax_loss_balance`; disabled by default so existing results are unchanged.
- Arabic PDF font discovery across Linux, macOS and Windows locations, with an `ARABIC_FEASIBILITY_FONT` environment override.
- Persist multi-crop assumptions in versioned project files and export crop economics to PDF and Excel, with backward-compatible version 1 imports.
- Bilingual multi-crop agriculture tab supporting up to 12 crop plans, consolidated farm KPIs, crop-level results, and available-land validation.
- Multi-crop annual farm economics engine with crop-level production and variable costs, shared fixed costs counted once, available-land validation, and consolidated farm contribution margin and break-even revenue.
- Annual project-financing analysis with separate project and equity IRR/NPV, loan amortization, debt-service coverage (DSCR), and post-project debt obligations.
- Monthly cash-flow schedules in downloadable PDF and Excel reports when a monthly operating schedule has been configured.
- Sector-specific supporting tables in PDF and Excel exports, including manufacturing capacity, unit economics, break-even, and margin-of-safety results.
- Custom month-by-month revenue and operating-cost schedules for the monthly cash-flow tab, with strict length and numeric validation and project-profile persistence.
- Monthly operating-cycle working-capital method using receivables, inventory, and payables days, with mutually exclusive percentage-of-revenue mode and JSON project-profile persistence.
- Manufacturing capacity and unit-economics model with utilization, break-even utilization, margin of safety, and project-profile persistence.
- Advanced project NPV sensitivity matrix that recalculates the validated annual project cash flows across revenue and operating-cost shocks.
- Advanced annual project cash-flow model with depreciation, operating tax, working capital, revenue growth, salvage value, and a separate loan schedule.
- Optional monthly unlevered project cash-flow engine with explicit month-0 investment and working-capital timing.
- Single-crop agriculture operating model with user-supplied area, yield, crop cycles, variable costs, fixed costs, and break-even calculations.
- Bilingual Streamlit tabs for monthly cash flows and agriculture operating economics.
- PDF summary and Excel workbook exports.
- Versioned JSON project profiles with field allow-listing, type/range validation, bounded file size, duplicate-key rejection, and safe handling of deeply nested JSON.
- Fictional importable examples for Egyptian factory, Egyptian agriculture, and Saudi services projects.
- Architecture guide, contributor issue and pull-request templates, and financial formula reference.
- Automated tests for financial calculations, independent NPV/IRR/payback/break-even reference cases, monthly and agriculture models, scenarios, sensitivity analysis, report generation, JSON profiles, and bilingual Streamlit startup.
- Continuous integration across Python 3.11, 3.12, and 3.13.
- Automated runtime and development dependency vulnerability auditing with pip-audit.
- DejaVu Sans system-font installation for hosted Arabic PDF reports, with a font-embedding regression test.
- Explicitly require the patched Pillow 13.x line for PDF/report dependencies.
- Dropped end-of-life Python 3.10 after runtime dependency auditing identified 42 known Pillow advisories on that interpreter; supported interpreters resolve the patched Pillow 13.0.0 release.

### Improved
- Split the 1,100-line `app.py` script into a small application shell plus one renderer module per tab in `app_ui/`; behavior is unchanged and verified by comparing the full sequence of interface calls before and after across eight input scenarios in both languages.
- Fixed literal `\n` sequences that rendered as text in the architecture and financial-model documents.
- Excel formula-injection protection now also neutralises text beginning with a tab or carriage return.
- PDF reports render missing (`None`) cells as empty instead of the text "None".
- The advanced Streamlit financing view now calculates and displays equity IRR and DSCR alongside the separate debt schedule, and includes equity/debt coverage rows in PDF and Excel reports.
- PDF and Excel financial summaries now disclose the main model basis and operating assumptions, including annual revenue/cost growth, working capital, tax, salvage, and financing inputs.
- Financial-model input validation for scenarios and sensitivity analysis.
- NPV discounting and loan-payment calculations for improved numeric stability, with explicit overflow checks and safe model-horizon limits.
- IRR screening with a conservative sign-change guard to avoid reporting potentially ambiguous roots; added independent reference and tangent-root regression cases.
- Advanced annual project cash flows with independently configurable operating-cost escalation, separate from revenue growth, including validation and overflow checks.
- Excel report exports with formula-injection protection for untrusted text, including formula-like strings after leading whitespace.
- Excel report usability with right-to-left layout, filters, frozen panes, wrapping, and print settings.
- Financial-model explanations clarifying unlevered project cash flows, tax assumptions, and the separate loan schedule.
- Dependency update policy to preserve compatibility with the supported Python matrix.
