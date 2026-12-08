# Changelog

Notable project changes are documented here. This file follows a lightweight Keep a Changelog structure; entries remain under **Unreleased** until a version is formally published.

## [Unreleased]

### Added
- Evidence provenance and study-quality gates covering market, technical, operational, legal, and financial review status, evidence freshness, source-access/methodology attestations, reuse-permission status, and dated Egypt/Saudi tax-profile metadata; automated investment approval remains disabled.
- Top-down and bottom-up TAM/SAM/SOM calculations with explicit sourced, client-input, and analyst-assumption classifications and evidence lineage.
- Analyst-defined, probability-free stress scenarios for revenue, operating-cost, and replacement-capex shocks, including a complete revenue-loss case.
- Annual replacement-capex cash-flow schedules with horizon-aware project-profile defaults and validation.
- Official-source discovery registry for 13 Egyptian and Saudi institutions; entries explicitly remain discovery metadata, not verified live feeds or blanket reuse permissions.
- Strict JSON parsing that rejects duplicate object keys and non-standard NaN/Infinity constants in quality, stress, and project-backup inputs.
- Persistence and validation of evidence records, study-section narratives, market-sizing inputs, tax-profile metadata, and financial-review attestations in portable project profiles.
- Study-quality PDF/Excel exports with evidence and section traceability, plus safe serialization of nested metadata.
- Validation and launch acceptance checklist separating unit-test success from security, country-specific legal/tax review, hosted Arabic PDF QA, and multi-customer production readiness.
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


## Unreleased — evidence and reliability foundation

- Added canonical evidence provenance validation and claim-level market, technical, operational, and legal study sections.
- Added Egypt/Saudi official-source discovery registry with explicit dataset-level access and license-review caveats.
- Added evidence-classified TAM/SAM/SOM calculations and probability-free stress scenarios.
- Added annual replacement capital expenditure to the project cash-flow and NPV sensitivity models.
- Added country tax-profile validation and a study-quality gate that never auto-approves an investment.
- Added app UI for evidence register, structured study sections, market sizing, and quality review exports.
- Added documentation for hosted customer-account, data-protection, and production-readiness gaps; these remain launch blockers.
