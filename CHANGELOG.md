## Unreleased
- Filter the official-source picker to the selected project country and clear any previously prefilled foreign source when the country changes.
- Add distinct sourced evidence types for technical specifications and official legal/regulatory references so engineering documents and legislation are not mislabeled as market observations.
- Preserve the curated source registry ID on sourced evidence records and carry it into the claim-level PDF/Excel evidence trail.
- Require current (not stale) source records to satisfy each study-topic evidence coverage check; stale citations remain visible but trigger a source gap.
- Add an official-source picker to guided evidence entry; selecting a registered institution prefills its publisher, source page, update-frequency note, and conservative reuse-review status.
- Persist structured study narratives, linked evidence IDs, and project country in validated versioned JSON project profiles, including import/restore support.
- Label the manufacturing economics worksheet as a standalone illustrative module, list its own inputs, and disclose that it is not automatically reconciled into core project NPV.
- Separate the report's executive financial outputs from the user-input register, and classify calculated depreciation as an output rather than an assumption.
- Explicitly label the standard export as a preliminary financial assessment and disclose that market, technical, operational, legal, and regulatory studies must be separately documented.
- Make validated HTTP(S) source URLs clickable in PDF and Excel evidence registers while rejecting unsafe schemes, credential-bearing URLs, and malformed links.
- Include a model-scope and limitations register in advanced customer exports covering simplified tax treatment, undiscounted payback, user-assumed scenario probabilities, source verification/licensing boundaries, and non-certification.
- Add bounded interpretations for NPV, IRR, simple payback, and DSCR, explicitly documenting the limits of each interpretation.
- Add report metadata to Excel workbooks and make worksheet names, labels, and reading direction follow the selected Arabic/English report language.
- Add a branded preliminary-report cover, document status/version metadata, confidentiality labeling, and consistent page headers/footers with page numbering to PDF exports.
- Add a dedicated assumptions register to advanced customer reports, clearly classifying model inputs and scenario probabilities as user-entered assumptions rather than independently verified facts.
- Detect and shape Arabic customer-provided text in English-language PDFs, including evidence-register cells; English-only PDFs retain the lightweight Helvetica path, with regression tests for both paths.
- Add a validated, size-bounded evidence/source register to advanced customer PDF and Excel exports, preserving claim, value, geography, publisher, source URL, publication/retrieval dates, update frequency, confidence, and license-review status; explicitly disclose when the export cap omits additional records.
- Correct evidence freshness classification to use the source publication date rather than the retrieval timestamp; re-downloading old information no longer makes it appear current. Reject future publication dates and add regression coverage.
- Align decision-readiness and end-to-end customer fixtures with the stricter evidence schema by explicitly recording dataset update frequency and reuse-license review status; use `unknown` / `not_reviewed` rather than implying verified licensing.
- Add independent high-precision Decimal reference checks, scale-invariance tests, discount-rate monotonicity checks, and IRR-to-NPV root verification for the financial engine.
- Make Arabic PDF export fail safely with an actionable error when a Unicode font or shaping pipeline is unavailable; isolate advanced PDF and Excel downloads so one format's failure does not block the other.
- Add regression tests for missing Arabic fonts and shaping failures.
- Hardened PDF generation against Arabic shaping-library failures and removed forced page breaks between report sections; added short/long pagination coverage.
- Expanded GitHub Actions push triggers to include `feature/**` development branches.

# Changelog

## Unreleased

- Added risk-analysis and decision-readiness sections to advanced PDF/Excel client exports, with explicit caveats for user-supplied probabilities and human-review-only readiness.
- Added a fictional end-to-end customer journey test covering core financial metrics, downside scenarios, evidence readiness, and PDF/Excel exports.
- Published an evidence-bounded customer-journey evaluation and prototype-readiness assessment; the fictional scenario is explicitly not market research.

- Added an explainable bilingual decision-readiness panel with evidence coverage, freshness checks, explicit user attestations, and human-review-only status boundaries.

Notable project changes are documented here. This file follows a lightweight Keep a Changelog structure; entries remain under **Unreleased** until a version is formally published.

## [Unreleased]

### Added
- Integrate probability-weighted scenario risk analysis into the Arabic/English scenario tab, with user-entered probability controls, a strict 100% total check, expected NPV, downside probability, NPV standard deviation, and per-scenario NPV results.
- Add Streamlit smoke coverage for the probability controls and invalid probability-total warning; stabilize NPV dispersion calculations for large finite values.
- Probability-weighted project risk analysis using explicit user-defined scenario probabilities, reporting expected NPV, probability of negative NPV, NPV dispersion, and best/worst outcomes with strict validation and interpretation limits.
- Evidence provenance validation distinguishing sourced observations, source estimates, user inputs, assumptions, and AI interpretations, with configurable freshness classification.
- Curated official-source registry seed for Egypt and Saudi Arabia, with domain-validated metadata and explicit endpoint/license verification states.
- Source catalog helpers for validated loading, country/topic discovery, stable-ID lookup, and conservative ingestion-readiness reporting.
- Unit tests for source metadata validation, filtering, lookup, loading failures, and ingestion eligibility gates.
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
